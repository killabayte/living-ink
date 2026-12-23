"""Astra's help, with a small program in place of Codex."""

import json
import logging
import re
import sys
from pathlib import Path

import pytest

from lessons import astra
from lessons.models import Lesson, NotePage, Retelling
from tests.conftest import seen

pytestmark = pytest.mark.django_db
POINTS = ["Pods have addresses", "Services use labels", "Pods are replaced", "DNS"]
TEXT = "Every Pod  has an\naddress. A Service finds Pods by name. Private words."
CODEX = f"""#!{sys.executable}
import json, os, pathlib, sys, time
here = pathlib.Path(__file__).parent
answer = json.loads((here / "answer.json").read_text())
files = {{p.name: p.stat().st_size for p in pathlib.Path(".").iterdir()}}
call = {{"arguments": sys.argv[1:], "input": sys.stdin.read(), "files": files}}
call |= {{"environment": dict(os.environ), "folder": os.getcwd()}}
call["mode"] = oct(os.stat(".").st_mode)[-3:]
(here / "call.json").write_text(json.dumps(call))
with (here / "calls").open("a") as calls:
    calls.write("x")
time.sleep(answer["seconds"])
print(answer["output"])
print(answer["error"], file=sys.stderr)
sys.exit(answer["code"])
"""


@pytest.fixture
def codex(tmp_path, settings):
    """Set the next answer with codex(...), read the last call with codex.call()."""
    program = tmp_path / "codex"
    program.write_text(CODEX)
    program.chmod(0o700)
    settings.CODEX = str(program)

    def answer(output="", error="", code=0, seconds=0):
        if not isinstance(output, str):
            output = json.dumps(output)
        values = {"output": output, "error": error, "code": code, "seconds": seconds}
        (tmp_path / "answer.json").write_text(json.dumps(values))
        (tmp_path / "call.json").unlink(missing_ok=True)
        (tmp_path / "calls").write_text("")

    def call():
        path = tmp_path / "call.json"
        if not path.exists():
            return None
        call = json.loads(path.read_text())
        assert not Path(call["folder"]).exists()  # removed after every call
        call["count"] = len((tmp_path / "calls").read_text())
        return call | {"data": json.loads(call["input"].split("follows.\n")[1])}

    answer.call = call
    answer()
    return answer


@pytest.fixture
def lesson(reader):
    lesson = Lesson.objects.create(
        owner=reader, kind="book", source="S", title="T", key_points="\n".join(POINTS)
    )
    for size in (3, 5):
        NotePage.objects.create(lesson=lesson, image=b"x" * size)
    return lesson


@pytest.fixture
def retelling(lesson):
    points = [{"text": text, "label": ""} for text in POINTS]
    return lesson.retellings.create(token=lesson.token, text=TEXT, points=points)


def ask(client, thing, **data):
    url = thing.get_absolute_url()
    if isinstance(thing, Retelling):
        data = {"seen": seen(client, url)} | data
    return client.post(url, {"astra": "1"} | data)


def verdict(id, label, quote="", reason="Because."):
    return {"id": id, "label": label, "quote": quote, "reason": reason}


VIEW = {
    "knowledge": "well",
    "author": "Labels <matter>.",
    "verdict": "Almost.",
    "corrections": [
        {"said": "finds PODS by  name", "meant": "By labels."},
        {"said": "services use labels", "meant": "From a point."},
        {"said": "Never said", "meant": "Invented."},
        {"said": " ", "meant": "Nothing quoted."},
    ],
    "question": "Why labels?",
}
UNKNOWN = {"knowledge": "not", "author": "", "verdict": "", "question": ""}
UNKNOWN |= {"corrections": []}


def checked(*assessments, view=VIEW):
    return {"assessments": assessments, "view": view}


def labels(retelling):
    retelling.refresh_from_db()
    return [point["label"] for point in retelling.points]


@pytest.mark.parametrize("count", [0, 4, 12])
def test_notes_become_a_draft(client, lesson, codex, count):
    old = [f"Old {number}" for number in range(count)]
    Lesson.objects.update(key_points="\n".join(old))
    new = ["old  0", "New\n1", "new 1", " "] + [f"New {n}" for n in range(2, 14)]
    doubt = {"page": 2, "statement": "<b>80-90</b>", "reason": "Ports differ."}
    codex({"additions": new, "doubts": [doubt | {"page": 3}, doubt]})
    page = ask(client, lesson)
    draft = page.context["form"]["key_points"].value().splitlines()
    assert draft[:count] == old and len(draft) == 12
    assert ("New 1" in draft) == (count < 12)
    assert ("No new key points were added." in page.text) == (count == 12)
    assert "Page 2" in page.text and "Page 3" not in page.text
    assert "&lt;b&gt;80-90&lt;/b&gt;" in page.text
    lesson.refresh_from_db()
    assert lesson.points == old

    call = codex.call()
    assert call["data"] == {"existing_points": old, "available_slots": 12 - count}
    images = [a for a in call["arguments"] if a.startswith("--image=")]
    assert [Path(image).name for image in images] == ["page-1.jpg", "page-2.jpg"]
    assert (call["files"]["page-1.jpg"], call["files"]["page-2.jpg"]) == (3, 5)

    action = f'action="/lessons/{lesson.pk}/edit/"'
    assert action in page.text
    old_page = re.search(r'name="seen" value="([^"]+)"', page.text)[1]
    values = {"kind": "book", "source": "S", "title": "T", "seen": old_page}
    client.post(
        f"/lessons/{lesson.pk}/edit/", values | {"key_points": "\n".join(draft)}
    )
    lesson.refresh_from_db()
    assert lesson.points == draft


def test_astra_labels_what_the_reader_left_open(client, retelling, codex):
    retelling.points[0]["label"] = "recalled"
    retelling.save()
    quote = "a service FINDS pods by name."
    answers = [verdict(3, "missing"), verdict(1, "contradicted", quote, "By <label>.")]
    codex(checked(*answers))
    # The first label is saved, the third one is only chosen on the page.
    chosen = {"label-0": "recalled", "label-2": "partial"}
    page = client.get(ask(client, retelling, **chosen).url)
    asked = codex.call()["data"]
    assert asked["points"] == [{"id": n, "text": t} for n, t in enumerate(POINTS)]
    assert asked["to_label"] == [1, 3] and asked["retelling"] == TEXT
    assert (asked["source"], asked["part"]) == ("S", "T")
    assert labels(retelling) == ["recalled", "contradicted", "partial", "missing"]
    assert "38% recall coverage" in page.text and "Check with Astra" not in page.text
    assert "“a service FINDS pods by name.”" in page.text
    assert "<strong>Astra:</strong> By &lt;label&gt;." in page.text

    chosen = {f"label-{n}": label for n, label in enumerate(labels(retelling))}
    url = retelling.get_absolute_url()
    chosen |= {"label-1": "partial", "seen": seen(client, url)}
    client.post(url, chosen)
    assert labels(retelling) == ["recalled", "partial", "partial", "missing"]
    assert "reason" not in retelling.points[1] and "reason" in retelling.points[3]


GOOD = [verdict(id, "missing") for id in (0, 1, 2)]


@pytest.mark.parametrize("quote", ["", "Services use labels"])
def test_an_invented_quote_leaves_the_point_open(client, retelling, codex, quote):
    codex(checked(*GOOD, verdict(3, "recalled", quote)))
    page = client.get(ask(client, retelling).url)
    assert labels(retelling) == ["missing"] * 3 + [""]
    assert "evidence could not be verified" in page.text
    assert "Not finished." in page.text and "Check with Astra" in page.text


ALL = [*GOOD, verdict(3, "missing")]


def test_astra_judges_the_understanding_apart_from_the_score(client, retelling, codex):
    """Also when every point has a label already. The score does not change."""
    retelling.points = [p | {"label": "recalled"} for p in retelling.points]
    retelling.save()
    codex(checked())
    page = client.get(ask(client, retelling).url).text
    assert codex.call()["data"]["to_label"] == [] and codex.call()["count"] == 1
    assert "100% recall coverage" in page and "Labels &lt;matter&gt;." in page
    assert "“finds PODS by  name”" in page and "“services use labels”" in page
    assert "Invented." not in page and "Nothing quoted." not in page
    assert "Why labels?" in page and "answers from memory" in page
    assert "Check with Astra" not in page
    ask(client, retelling)  # from an old page
    assert codex.call()["count"] == 1


def test_astra_can_be_asked_again_about_a_source_it_did_not_know(
    client, retelling, codex
):
    codex(checked(*ALL, view=UNKNOWN))
    page = client.get(ask(client, retelling).url).text
    retelling.refresh_from_db()
    assert retelling.understanding == {
        "knowledge": "not",
        "source": retelling.lesson.source,
        "part": retelling.lesson.title,
    }
    assert "doesn’t know this part" in page and "author’s main idea" not in page
    assert "0% recall coverage" in page and "Check with Astra" in page
    codex(checked(view=VIEW | {"knowledge": "roughly", "corrections": []}))
    page = client.get(ask(client, retelling).url).text
    assert "unsure exactly what this part covers" in page
    assert "What to reconsider" not in page and "Check with Astra" not in page


@pytest.mark.parametrize("field", ["source", "title"])
def test_a_judgement_belongs_to_the_titles_sent_to_astra(
    client, retelling, codex, field
):
    codex(checked(*ALL))
    url = ask(client, retelling).url
    assert "Check with Astra" not in client.get(url).text
    before = labels(retelling)

    Lesson.objects.filter(pk=retelling.lesson_id).update(**{field: "Another title"})
    page = client.get(url).text
    assert "Labels &lt;matter&gt;." not in page
    assert "Check with Astra" in page
    assert labels(retelling) == before


@pytest.mark.parametrize(
    "answer",
    [
        checked(*GOOD),
        checked(*ALL, GOOD[0]),
        checked(*ALL, verdict(4, "missing")),
        checked(*GOOD, {"id": 3}),
        {"assessments": ALL},
        checked(*ALL, view=VIEW | {"knowledge": "perfectly"}),
        checked(*ALL, view=VIEW | {"question": " "}),
        checked(*ALL, view=VIEW | {"corrections": [{"said": "Pods"}]}),
    ],
    ids="missing twice unknown incomplete no-view knowledge empty correction".split(),
)
def test_an_answer_of_the_wrong_shape_is_refused(client, retelling, codex, answer):
    # Point 1 is labelled by the reader, so the others are 0, 2 and 3.
    wanted = [one for one in answer["assessments"] if one["id"] != 1]
    codex(answer | {"assessments": wanted})
    page = ask(client, retelling, **{"label-1": "partial"})
    assert "Astra could not check your retelling." in page.text
    assert page.text.count(" checked") == 1  # the reader's own label is saved
    assert labels(retelling) == ["", "partial", "", ""]
    assert retelling.understanding is None


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ({"output": "Private words"}, "Astra could not"),
        ({"output": "[]"}, "Astra could not"),
        ({"code": 1, "error": "Private words"}, "Astra could not"),
        ({"seconds": 9}, "Astra could not"),
        ({"code": 1, "error": "You've hit your usage limit."}, "Codex usage limit"),
        ({"code": 1, "error": "status 401 Unauthorized"}, "Sign in to Codex"),
    ],
)
def test_no_answer_changes_nothing(
    client, lesson, retelling, codex, answer, message, monkeypatch, caplog
):
    monkeypatch.setattr(astra, "SECONDS", 1 if "seconds" in answer else 30)
    logging.getLogger("django").addHandler(caplog.handler)
    codex(**answer)
    for count, thing in enumerate((lesson, retelling), 1):
        page = ask(client, thing)
        assert message in page.text
        assert codex.call()["count"] == count  # one press, one call, no repeat
    logging.getLogger("django").removeHandler(caplog.handler)
    assert "Private" not in caplog.text
    lesson.refresh_from_db()
    assert lesson.points == POINTS and labels(retelling) == [""] * 4
    assert not astra.one_call.locked()


def test_only_one_call_at_a_time(client, retelling, codex):
    with astra.one_call:
        assert "Astra is already working." in ask(client, retelling).text
    assert codex.call() is None


def test_a_late_answer_and_the_reader_both_keep_their_labels(
    client, retelling, codex, monkeypatch
):
    url = retelling.get_absolute_url()
    page = {"seen": seen(client, url)}
    answer = {"label": "missing", "quote": "", "reason": "Late."}

    def slow(retelling):
        # The reader stopped waiting, chose again and saved.
        client.post(url, page | {"label-0": "partial", "label-3": "contradicted"})
        return dict.fromkeys(range(3), answer), {"knowledge": "not"}

    monkeypatch.setattr(astra, "check", slow)
    ask(client, retelling, **{"label-3": "recalled"})
    assert labels(retelling) == ["partial", "missing", "missing", "contradicted"]
    # Another choice on the same old page, saved after the answer.
    client.post(url, page | {"label-0": "partial", "label-1": "contradicted"})
    assert labels(retelling) == ["partial", "contradicted", "missing", "contradicted"]
    # A touched label is saved, also when the old page showed the same one.
    client.post(url, {"seen": "?,,,", "label-0": "missing"})
    assert labels(retelling)[0] == "missing"
    assert "reason" not in retelling.points[1] and "reason" in retelling.points[2]


def test_an_answer_about_an_older_lesson_is_discarded(
    client, retelling, codex, monkeypatch
):
    def slow(retelling):
        Lesson.objects.update(title="Another chapter")
        return {0: verdict(0, "missing")}, UNKNOWN

    monkeypatch.setattr(astra, "check", slow)
    page = ask(client, retelling, **{"label-1": "partial"})
    assert "The lesson was changed while Astra was working." in page.text
    assert labels(retelling) == ["", "partial", "", ""]
    assert retelling.understanding is None


@pytest.mark.parametrize("page", [None, 0, 1, 3])
def test_the_page_says_whether_the_notes_look_right(client, lesson, codex, page):
    doubt = {"page": page, "statement": "80-90", "reason": "Ports differ."}
    codex({"additions": [], "doubts": [] if page is None else [doubt]})
    text = ask(client, lesson).text
    assert ("nothing in the notes that looks clearly wrong" in text) == (page is None)
    assert ("Ports differ." in text) == (page is not None)
    assert ("<strong>Page" in text) == (page == 1)
    codex("broken")
    assert "nothing in the notes" not in ask(client, lesson).text
    assert "nothing in the notes" not in client.get(lesson.get_absolute_url()).text


def test_the_call_gets_only_what_it_needs(client, lesson, codex, monkeypatch):
    monkeypatch.setenv("LIVING_INK_SECRET_KEY", "secret")
    codex({"additions": [], "doubts": []})
    ask(client, lesson)
    call = codex.call()
    assert call["mode"] == "700"
    assert not [name for name in call["environment"] if name.startswith("LIVING")]
    assert "--model=gpt-6.3-astra" in call["arguments"]
    assert "--config=model_reasoning_effort=high" in call["arguments"]
    assert "--config=features.fast_mode=false" in call["arguments"]
    assert "--ephemeral" in call["arguments"]
    [path] = [a for a in call["arguments"] if "model_instructions_file" in a]
    assert Path(path.rpartition("=")[2]).read_text().startswith("You check study")


def test_without_codex_there_are_no_buttons(client, lesson, retelling, settings):
    assert settings.CODEX is None
    for thing in (lesson, retelling):
        assert "Astra" not in client.get(thing.get_absolute_url()).text
        assert ask(client, thing).status_code == 302
    assert labels(retelling) == [""] * 4


def test_foreign_notes_are_not_read(client, foreign, codex):
    NotePage.objects.create(lesson=foreign, image=b"x")
    assert ask(client, foreign).status_code == 404 and codex.call() is None
