"""The AI's help, with a small program in place of Claude and of Codex."""

import json
import logging
import re
import sys
from base64 import b64decode
from dataclasses import replace
from pathlib import Path

import pytest

from config.ai import MODELS
from lessons import ai
from lessons.models import Lesson, NotePage, Retelling
from tests.conftest import seen

pytestmark = pytest.mark.django_db
POINTS = ["Pods have addresses", "Services use labels", "Pods are replaced", "DNS"]
TEXT = "Every Pod  has an\naddress. A Service finds Pods by name. Private words."
PROGRAM = f"""#!{sys.executable}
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
if here.name == "claude" and answer["code"]:
    print(json.dumps({{"is_error": True, "result": answer["error"]}}))
elif here.name == "claude":
    print(json.dumps({{"type": "system"}}))
    start = '{{"is_error": false, "structured_output": '
    print(start + answer["output"] + "}}")
else:
    print(answer["output"])
    print(answer["error"], file=sys.stderr)
sys.exit(answer["code"])
"""


@pytest.fixture(params=["opus", "astra"])
def model(tmp_path, settings, request):
    """Set the next answer with model(...), read the last call with model.call()."""
    chosen = MODELS[request.param]
    folder = tmp_path / chosen.program
    folder.mkdir()
    program = folder / "program"
    program.write_text(PROGRAM)
    program.chmod(0o700)
    settings.AI = replace(chosen, program=str(program))

    def answer(output="", error="", code=0, seconds=0):
        if not isinstance(output, str):
            output = json.dumps(output)
        values = {"output": output, "error": error, "code": code, "seconds": seconds}
        (folder / "answer.json").write_text(json.dumps(values))
        (folder / "call.json").unlink(missing_ok=True)
        (folder / "calls").write_text("")

    def call():
        path = folder / "call.json"
        if not path.exists():
            return None
        call = json.loads(path.read_text())
        assert not Path(call["folder"]).exists()  # removed after every call
        call["count"] = len((folder / "calls").read_text())
        text, photos = call["input"], []
        if chosen.program == "claude":
            *images, last = json.loads(text)["message"]["content"]
            text = last["text"]
            photos = [len(b64decode(image["source"]["data"])) for image in images]
        else:
            wanted = [a for a in call["arguments"] if a.startswith("--image")]
            photos = [call["files"][Path(a).name] for a in wanted]
        data = json.loads(text.split("follows.\n")[1])
        return call | {"data": data, "photos": photos}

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
    return client.post(url, {"ai": "1"} | data)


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
def test_notes_become_a_draft(client, lesson, model, count):
    old = [f"Old {number}" for number in range(count)]
    Lesson.objects.update(key_points="\n".join(old))
    new = ["old  0", "New\n1", "new 1", " "] + [f"New {n}" for n in range(2, 14)]
    doubt = {"page": 2, "statement": "<b>80-90</b>", "reason": "Ports differ."}
    model({"additions": new, "doubts": [doubt | {"page": 3}, doubt]})
    page = ask(client, lesson)
    draft = page.context["form"]["key_points"].value().splitlines()
    assert draft[:count] == old and len(draft) == 12
    assert ("New 1" in draft) == (count < 12)
    assert ("No new key points were added." in page.text) == (count == 12)
    assert "Page 2" in page.text and "Page 3" not in page.text
    assert "&lt;b&gt;80-90&lt;/b&gt;" in page.text
    lesson.refresh_from_db()
    assert lesson.points == old

    call = model.call()
    assert call["data"] == {"existing_points": old, "available_slots": 12 - count}
    assert call["photos"] == [3, 5]

    action = f'action="/lessons/{lesson.pk}/edit/"'
    assert action in page.text
    old_page = re.search(r'name="seen" value="([^"]+)"', page.text)[1]
    values = {"kind": "book", "source": "S", "title": "T", "seen": old_page}
    client.post(
        f"/lessons/{lesson.pk}/edit/", values | {"key_points": "\n".join(draft)}
    )
    lesson.refresh_from_db()
    assert lesson.points == draft


def test_ai_labels_what_the_reader_left_open(client, retelling, model):
    retelling.points[0]["label"] = "recalled"
    retelling.save()
    quote = "a service FINDS pods by name."
    answers = [verdict(3, "missing"), verdict(1, "contradicted", quote, "By <label>.")]
    model(checked(*answers))
    # The first label is saved, the third one is only chosen on the page.
    chosen = {"label-0": "recalled", "label-2": "partial"}
    page = client.get(ask(client, retelling, **chosen).url)
    asked = model.call()["data"]
    assert asked["points"] == [{"id": n, "text": t} for n, t in enumerate(POINTS)]
    assert asked["to_label"] == [1, 3] and asked["retelling"] == TEXT
    assert (asked["source"], asked["part"]) == ("S", "T")
    assert labels(retelling) == ["recalled", "contradicted", "partial", "missing"]
    assert "Recall score: 38%" in page.text and "Check with AI" not in page.text
    assert "“a service FINDS pods by name.”" in page.text
    assert "By &lt;label&gt;." in page.text

    chosen = {f"label-{n}": label for n, label in enumerate(labels(retelling))}
    url = retelling.get_absolute_url()
    chosen |= {"label-1": "partial", "seen": seen(client, url)}
    client.post(url, chosen)
    assert labels(retelling) == ["recalled", "partial", "partial", "missing"]
    assert "reason" not in retelling.points[1] and "reason" in retelling.points[3]


GOOD = [verdict(id, "missing") for id in (0, 1, 2)]


@pytest.mark.parametrize("quote", ["", "Services use labels"])
def test_an_invented_quote_leaves_the_point_open(client, retelling, model, quote):
    model(checked(*GOOD, verdict(3, "recalled", quote)))
    page = client.get(ask(client, retelling).url)
    assert labels(retelling) == ["missing"] * 3 + [""]
    assert "evidence could not be verified" in page.text
    assert "Not finished." in page.text and "Check with AI" in page.text


ALL = [*GOOD, verdict(3, "missing")]


def test_ai_judges_the_understanding_apart_from_the_score(client, retelling, model):
    """Also when every point has a label already. The score does not change."""
    retelling.points = [p | {"label": "recalled"} for p in retelling.points]
    retelling.save()
    model(checked())
    page = client.get(ask(client, retelling).url).text
    assert model.call()["data"]["to_label"] == [] and model.call()["count"] == 1
    assert "Recall score: 100%" in page and "Labels &lt;matter&gt;." in page
    assert "“finds PODS by  name”" in page and "“services use labels”" in page
    assert "Invented." not in page and "Nothing quoted." not in page
    assert "Why labels?" in page and "answers from memory" in page
    assert "Check with AI" not in page
    ask(client, retelling)  # from an old page
    assert model.call()["count"] == 1


def test_ai_can_be_asked_again_about_a_source_it_did_not_know(
    client, retelling, model, settings
):
    model(checked(*ALL, view=UNKNOWN))
    page = client.get(ask(client, retelling).url).text
    retelling.refresh_from_db()
    assert retelling.understanding == {
        "knowledge": "not",
        "kind": retelling.lesson.kind,
        "source": retelling.lesson.source,
        "part": retelling.lesson.title,
        "link": "",
        "model": settings.AI.name,
        "from_video": False,
        "no_subtitles": False,
    }
    assert "doesn’t know this part" in page and "author’s main idea" not in page
    assert "Recall score: 0%" in page and "Check with AI" in page
    model(checked(view=VIEW | {"knowledge": "roughly", "corrections": []}))
    page = client.get(ask(client, retelling).url).text
    assert "unsure exactly what this part covers" in page
    assert "What to reconsider" not in page and "Check with AI" not in page


@pytest.mark.parametrize("field", ["source", "title"])
def test_a_judgement_belongs_to_the_titles_sent_to_ai(client, retelling, model, field):
    model(checked(*ALL))
    url = ask(client, retelling).url
    assert "Check with AI" not in client.get(url).text
    before = labels(retelling)

    Lesson.objects.filter(pk=retelling.lesson_id).update(**{field: "Another title"})
    page = client.get(url).text
    assert "Labels &lt;matter&gt;." not in page
    assert "Check with AI" in page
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
def test_an_answer_of_the_wrong_shape_is_refused(client, retelling, model, answer):
    # Point 1 is labelled by the reader, so the others are 0, 2 and 3.
    wanted = [one for one in answer["assessments"] if one["id"] != 1]
    model(answer | {"assessments": wanted})
    page = ask(client, retelling, **{"label-1": "partial"})
    assert "The AI could not check your retelling." in page.text
    assert page.text.count(" checked>") == 1  # the reader's own label is saved
    assert labels(retelling) == ["", "partial", "", ""]
    assert retelling.understanding is None


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ({"output": "Private words"}, "The AI could not"),
        ({"output": "[]"}, "The AI could not"),
        ({"code": 1, "error": "Private words"}, "The AI could not"),
        ({"seconds": 9}, "The AI could not"),
        ({"code": 1, "error": "You've hit your usage limit."}, "usage limit"),
        ({"code": 1, "error": "status 401 Unauthorized"}, "Sign in to"),
    ],
)
def test_no_answer_changes_nothing(
    client, lesson, retelling, model, answer, message, monkeypatch, caplog
):
    monkeypatch.setattr(ai, "SECONDS", 1 if "seconds" in answer else 30)
    logging.getLogger("django").addHandler(caplog.handler)
    model(**answer)
    for count, thing in enumerate((lesson, retelling), 1):
        page = ask(client, thing)
        assert message in page.text
        assert model.call()["count"] == count  # one press, one call, no repeat
    logging.getLogger("django").removeHandler(caplog.handler)
    assert "Private" not in caplog.text
    lesson.refresh_from_db()
    assert lesson.points == POINTS and labels(retelling) == [""] * 4
    assert not ai.one_call.locked()


def test_only_one_call_at_a_time(client, retelling, model):
    with ai.one_call:
        assert "The AI is already working." in ask(client, retelling).text
    assert model.call() is None


def test_a_late_answer_and_the_reader_both_keep_their_labels(
    client, retelling, model, monkeypatch
):
    url = retelling.get_absolute_url()
    page = {"seen": seen(client, url)}
    answer = {"label": "missing", "quote": "", "reason": "Late."}

    def slow(retelling, content):
        # The reader stopped waiting, chose again and saved.
        client.post(url, page | {"label-0": "partial", "label-3": "contradicted"})
        return dict.fromkeys(range(3), answer), {"knowledge": "not"}

    monkeypatch.setattr(ai, "check", slow)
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
    client, retelling, model, monkeypatch
):
    def slow(retelling, content):
        Lesson.objects.update(title="Another chapter")
        return {0: verdict(0, "missing")}, UNKNOWN

    monkeypatch.setattr(ai, "check", slow)
    page = ask(client, retelling, **{"label-1": "partial"})
    assert "The lesson was changed while the AI was working." in page.text
    assert labels(retelling) == ["", "partial", "", ""]
    assert retelling.understanding is None


@pytest.mark.parametrize("page", [None, 0, 1, 3])
def test_the_page_says_whether_the_notes_look_right(client, lesson, model, page):
    doubt = {"page": page, "statement": "80-90", "reason": "Ports differ."}
    model({"additions": [], "doubts": [] if page is None else [doubt]})
    text = ask(client, lesson).text
    assert ("nothing in the notes that looks clearly wrong" in text) == (page is None)
    assert ("Ports differ." in text) == (page is not None)
    assert ("<strong>Page" in text) == (page == 1)
    model("broken")
    assert "nothing in the notes" not in ask(client, lesson).text
    assert "nothing in the notes" not in client.get(lesson.get_absolute_url()).text


def test_the_call_gets_only_what_it_needs(client, lesson, model, monkeypatch, settings):
    monkeypatch.setenv("LIVING_INK_SECRET_KEY", "secret")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a bill instead of the subscription")
    model({"additions": [], "doubts": []})
    ask(client, lesson)
    call = model.call()
    for start in ("LIVING", "ANTHROPIC", "DJANGO"):
        assert not [name for name in call["environment"] if name.startswith(start)]
    assert call["mode"] == "700"
    arguments = call["arguments"]
    assert f"--model={settings.AI.code}" in arguments
    if settings.AI.account == "Claude":
        assert arguments[arguments.index("--tools") + 1] == ""
        assert {"--effort=high", "--safe-mode", "--strict-mcp-config"} <= set(arguments)
        assert "--no-session-persistence" in arguments
        instructions = arguments[arguments.index("--system-prompt") + 1]
    else:
        assert "--config=model_reasoning_effort=high" in arguments
        assert "--config=features.fast_mode=false" in arguments
        assert "--ephemeral" in arguments
        [path] = [a for a in arguments if "model_instructions_file" in a]
        instructions = Path(path.rpartition("=")[2]).read_text()
    assert instructions.startswith("You check study")


def test_the_page_names_the_model_and_the_company(client, retelling, model, settings):
    page = client.get(retelling.get_absolute_url()).text
    company, account = settings.AI.company, settings.AI.account
    assert f"{company} receives the data through your {account} account." in page
    assert f"{settings.AI.name} responds." in page
    model(checked(*ALL))
    assert (
        f"Answered by {settings.AI.name}" in client.get(ask(client, retelling).url).text
    )


def test_without_a_model_there_are_no_buttons(client, lesson, retelling, settings):
    assert settings.AI is None
    for thing in (lesson, retelling):
        assert "The AI" not in client.get(thing.get_absolute_url()).text
        assert ask(client, thing).status_code == 302
    assert labels(retelling) == [""] * 4


def test_foreign_notes_are_not_read(client, foreign, model):
    NotePage.objects.create(lesson=foreign, image=b"x")
    assert ask(client, foreign).status_code == 404 and model.call() is None


NEW = ["First  idea", "Second idea", "first idea", " ", "Third idea"]
SAVED = ["First idea", "Second idea", "Third idea"]


@pytest.fixture
def bare(reader):
    """Nobody wrote key points for this lesson."""
    return Lesson.objects.create(owner=reader, kind="book", source="Talk", title="All")


@pytest.fixture
def told(client, bare, model):
    url = f"{bare.get_absolute_url()}retell/"
    token = re.search(r'name="token" value="([^"]+)"', client.get(url).text)[1]
    answer = client.post(url, {"token": token, "text": TEXT})
    told = Retelling.objects.get()
    assert answer.url == told.get_absolute_url() and told.points == []
    return told


@pytest.fixture
def two(monkeypatch):
    """Answer the two calls of a first check, one after the other."""
    asked = []

    def two(*answers):
        answers = list(answers)

        def reply(prompt, data, *_, failed, **__):
            asked.append((prompt, data))
            answer = answers.pop(0)
            if callable(answer):
                answer = answer()
            if answer is None:
                raise ai.AIError(failed)
            return answer

        monkeypatch.setattr(ai, "ask", reply)
        return asked

    return two


def test_nobody_has_to_write_key_points(client, bare, model):
    page = client.get("/lessons/new/").text
    assert "key_points" not in page
    page = client.get(f"{bare.get_absolute_url()}edit/").text
    assert "key_points" not in page
    page = client.get(bare.get_absolute_url()).text
    assert "Retell from memory" in page and "Key points" not in page


def test_the_ai_writes_the_points_of_the_first_retelling(client, bare, told, two):
    page = client.get(told.get_absolute_url())
    assert "first writes and saves key points" in page.text
    assert "Compare with your key points" not in page.text
    assert "Not checked yet" in client.get(bare.get_absolute_url()).text

    written = {"knowledge": "well", "points": NEW}
    verdicts = [verdict(n, "missing") for n in range(3)]
    asked = two(written, checked(*verdicts))
    assert ask(client, told).status_code == 302
    (first, about), (second, data) = asked
    assert (first, second) == ("write-points.txt", "check-retelling.txt")
    # The points must not follow what the reader said.
    assert about == {
        "kind": "book",
        "source": "Talk",
        "part": "All",
        "content": None,
        "language": "English",
    }
    assert [point["text"] for point in data["points"]] == SAVED
    bare.refresh_from_db()
    assert bare.points == SAVED and labels(told) == ["missing"] * 3
    assert "Recall score: 0%" in client.get(told.get_absolute_url()).text

    # The next retelling is compared with the same points, by one call.
    asked = two(checked(*verdicts))
    again = bare.retellings.create(token=bare.token, text=TEXT, points=[])
    ask(client, again)
    assert labels(again) == ["missing"] * 3 and len(asked) == 3
    assert "Key points changed" not in client.get(bare.get_absolute_url()).text


def test_an_unknown_part_asks_for_help_and_can_be_checked_later(
    client, bare, told, two
):
    asked = two({"knowledge": "roughly", "points": NEW})
    page = client.get(ask(client, told).url)
    assert len(asked) == 1 and page.context["can_ask"]
    assert "Help the AI identify the source" in page.text
    assert "add photos of your notes" in page.text and "Check with AI" in page.text
    bare.refresh_from_db()
    assert bare.points == [] and labels(told) == []

    # The points came from the photos of the notes meanwhile.
    Lesson.objects.update(key_points="\n".join(SAVED))
    page = client.get(told.get_absolute_url()).text
    assert "all your saved key points" in page and "add photos" not in page
    asked = two(checked(*[verdict(n, "missing") for n in range(3)]))
    ask(client, told)
    assert labels(told) == ["missing"] * 3


@pytest.mark.parametrize(
    "answer",
    [
        None,
        {"knowledge": "well", "points": ["One", "one", "Two"]},
        {"knowledge": "well", "points": [str(n) for n in range(13)]},
        {"knowledge": "well", "points": [1, 2, 3]},
        {"points": NEW},
        [],
    ],
)
def test_a_wrong_set_of_points_is_refused(client, bare, told, two, answer):
    two(answer)
    page = ask(client, told)
    assert "The retelling is saved. Try again." in page.text
    bare.refresh_from_db()
    assert bare.points == [] and labels(told) == [] and told.understanding is None


def test_the_points_stay_when_the_second_call_fails(client, bare, told, two):
    two({"knowledge": "well", "points": NEW}, None)
    page = ask(client, told)
    assert "Try again or label by hand." in page.text and "First idea" in page.text
    assert labels(told) == ["", "", ""]
    asked = two(checked(*[verdict(n, "missing") for n in range(3)]))
    ask(client, told)
    assert asked[-1][0] == "check-retelling.txt" and len(asked) == 3
    assert labels(told) == ["missing"] * 3


@pytest.mark.parametrize(
    "change", [{"title": "Part 2"}, {"source": "Book"}, {"key_points": "Mine"}]
)
def test_points_for_an_older_lesson_are_discarded(client, bare, told, two, change):
    def late():
        Lesson.objects.update(**change)
        return {"knowledge": "well", "points": NEW}

    two(late)
    assert "The lesson was changed" in ask(client, told).text
    bare.refresh_from_db()
    assert bare.key_points == change.get("key_points", "") and labels(told) == []


def test_without_ai_the_points_are_typed(client, bare, settings):
    assert settings.AI is None and not bare.can_be_retold
    assert "key_points" in client.get("/lessons/new/").text
    assert "Enter key points by hand" in client.get(bare.get_absolute_url()).text
    assert client.get(f"{bare.get_absolute_url()}retell/").status_code == 302


def test_a_check_in_another_tab_is_not_overwritten(client, bare, told, two):
    done = [{"text": point, "label": "recalled"} for point in SAVED]

    def late():
        # The other tab was faster, up to the end.
        Lesson.objects.update(key_points="\n".join(SAVED))
        Retelling.objects.update(points=done)
        return {"knowledge": "well", "points": NEW}

    two(late)
    assert "Recall score: 100%" in ask(client, told).text
    told.refresh_from_db()
    assert told.points == done

    # Both tabs read the points from the lesson, one was faster.
    Retelling.objects.update(points=[])

    def later():
        Retelling.objects.update(points=done[:2] + [{"text": "New", "label": ""}])
        return checked(*[verdict(n, "missing") for n in range(3)])

    two(later)
    assert "The lesson was changed" in ask(client, told).text
    assert labels(told) == ["recalled", "recalled", ""]


def test_an_edit_keeps_the_points_the_page_does_not_show(client, bare, model):
    Lesson.objects.update(key_points="\n".join(SAVED))
    edit = f"{bare.get_absolute_url()}edit/"
    page = client.get(edit).text
    assert "key_points" not in page and "First idea" not in page
    values = {"kind": "course", "source": "Talk", "title": "Part 2"}
    client.post(edit, values | {"seen": seen(client, edit)})
    bare.refresh_from_db()
    assert (bare.kind, bare.title, bare.points) == ("course", "Part 2", SAVED)
    # A refused suggestion from the photos stays open for correction.
    page = client.post(edit, values | {"seen": seen(client, edit), "key_points": "One"})
    assert "3 to 12 key points" in page.text and 'name="key_points"' in page.text


def test_a_judgement_is_only_for_the_same_kind_of_source(client, retelling, model):
    model(checked(*ALL))
    ask(client, retelling)
    retelling.refresh_from_db()
    assert retelling.is_checked
    Lesson.objects.update(kind="video")
    retelling.refresh_from_db()
    assert retelling.current_understanding is None


def test_a_retelling_waits_for_the_ai(client, bare, settings):
    told = bare.retellings.create(token=bare.token, text=TEXT, points=[])
    page = client.get(told.get_absolute_url()).text
    assert "Reopen it when AI is available" in page


def test_a_missing_prompt_does_not_lock_the_ai(client, retelling, model, monkeypatch):
    monkeypatch.setattr(ai, "PROMPTS", Path("/no/such/folder"))
    assert "The AI could not" in ask(client, retelling).text
    assert not ai.one_call.locked()
