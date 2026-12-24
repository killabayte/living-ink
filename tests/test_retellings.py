import logging
import re
import uuid

import pytest
from django.urls import reverse

from lessons.models import Lesson, NotePage, Retelling
from lessons.score import LABELS, score
from tests.conftest import seen

pytestmark = pytest.mark.django_db
POINTS = ["Pods share an address", "Labels select Pods", "Pods are replaced"]
TEXT = "Every Pod gets an address of its own."
JSON = {"Accept": "application/json"}
LOW = "Go through the whole lesson again"


@pytest.fixture
def lesson(reader):
    return Lesson.objects.create(
        owner=reader, kind="book", source="S", title="T", key_points="\n".join(POINTS)
    )


def write_page(lesson):
    return reverse("retell", args=[lesson.pk])


def submit(client, lesson, text=TEXT, token=None, **options):
    data = {"token": token or uuid.uuid4(), "text": text}
    return client.post(write_page(lesson), data, **options)


def label(client, retelling, labels):
    data = {f"label-{number}": name for number, name in enumerate(labels)}
    url = retelling.get_absolute_url()
    return client.post(url, data | {"seen": seen(client, url)}, follow=True)


def text_of(page):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page.text))


@pytest.mark.parametrize("count", [0, 2, 3, 12, 13])
def test_a_retelling_needs_three_to_twelve_key_points(client, lesson, count):
    lesson.key_points = "\n".join(f"point {n}" for n in range(count))
    lesson.save()
    allowed = 3 <= count <= 12
    assert client.get(write_page(lesson)).status_code == (200 if allowed else 302)
    assert ("Retell from memory" in client.get(lesson.get_absolute_url()).text) == (
        allowed
    )
    page = submit(client, lesson)
    assert Retelling.objects.count() == allowed
    if not allowed:
        assert "Your retelling hasn’t been saved." in page.text and TEXT in page.text


def test_the_writing_page_gives_nothing_away(client, lesson):
    photo = NotePage.objects.create(lesson=lesson, image=b"")
    submit(client, lesson, "An earlier retelling")
    pages = [client.get(write_page(lesson)), submit(client, lesson, " ")]
    for page in pages:
        assert page.status_code == 200 and "<textarea" in page.text
        hidden = [*POINTS, "An earlier retelling", photo.get_absolute_url()]
        hidden += [Retelling.objects.get().get_absolute_url(), "View result"]
        assert not [secret for secret in hidden if secret in page.text]


def test_a_text_is_saved_once_and_never_lost(client, lesson):
    token = uuid.uuid4()
    first = submit(client, lesson, token=token)
    lesson.key_points = "\n".join(["one", "two", "three"])
    lesson.save()
    changed = submit(client, lesson, TEXT + " More.", token)
    fresh = submit(client, lesson)
    lesson.key_points = ""
    lesson.save()
    assert submit(client, lesson, token=token).url == first.url
    assert len({first.url, changed.url, fresh.url}) == Retelling.objects.count() == 3

    saved = Retelling.objects.order_by("pk")
    assert [r.text for r in saved] == [TEXT, TEXT + " More.", TEXT]
    assert [p["text"] for p in saved[0].points] == POINTS
    assert [p["text"] for p in saved[1].points] == ["one", "two", "three"]


def test_length_is_limited_without_cutting_the_text(client, lesson):
    assert "maxlength" not in client.get(write_page(lesson)).text
    page = submit(client, lesson, "a\r\n" * 10_000 + "b")
    assert "Write up to 20,000 characters." in page.text
    assert page.context["form"]["text"].value().endswith("b")
    assert "Write or dictate your retelling first." in submit(client, lesson, " ").text
    assert not Retelling.objects.exists()
    submit(client, lesson, "a\r\n" * 9_999 + "bc")
    assert len(Retelling.objects.get().text) == 20_000


def test_the_script_gets_a_plain_answer(client, lesson):
    answer = submit(client, lesson, headers=JSON)
    assert answer.json() == {"saved": Retelling.objects.get().get_absolute_url()}
    answer = submit(client, lesson, "", headers=JSON)
    assert answer.status_code == 400
    assert answer.json() == {"refused": "Write or dictate your retelling first."}
    client.logout()
    answer = submit(client, lesson, headers=JSON)
    assert answer.url.startswith(reverse("login"))


@pytest.mark.parametrize(
    ("counts", "coverage", "low", "again", "source"),
    [
        ((1, 1, 1, 1), 38, True, True, True),
        ((2, 2, 0, 1), 60, False, True, True),
        ((2, 0, 0, 1), 67, False, False, True),
        ((0, 0, 3, 0), 0, True, True, False),
        ((3, 0, 0, 0), 100, False, False, False),
    ],
)
def test_score(client, lesson, counts, coverage, low, again, source):
    names = [name for name, n in zip(LABELS, counts, strict=True) for _ in range(n)]
    lesson.key_points = "\n".join(f"point {n}" for n in range(len(names)))
    lesson.save()
    submit(client, lesson)
    page = label(client, Retelling.objects.get(), names)
    assert f'"Recall score: {coverage}%"' in page.text  # said by a screen reader
    page = text_of(page)
    assert f" {coverage}% " in page
    for name, count in zip(LABELS, counts, strict=True):
        assert f"{count} {name}" in page
    assert (LOW in page) == low
    assert ("What to review" in page) == again
    assert ("Check against the source" in page) == source
    assert ("You recalled all your key points." in page) == (coverage == 100)


def test_donut_shows_the_counts():
    names = ["recalled", "recalled", "missing", "contradicted"]
    result = score([{"text": "x", "label": name} for name in names])
    assert result.donut == (
        "var(--recalled) 0.0deg 180.0deg, var(--missing) 180.0deg 270.0deg, "
        "var(--contradicted) 270.0deg 360.0deg"
    )


def test_labels_can_be_finished_and_corrected_later(client, lesson):
    submit(client, lesson)
    retelling = Retelling.objects.get()
    page = label(client, retelling, ["recalled", "", "missing"])
    assert "Not finished." in page.text and "Recall score" not in page.text
    assert page.text.count(" checked>") == 2
    lesson_page = text_of(client.get(lesson.get_absolute_url()))
    assert "Not finished · Continue labelling" in lesson_page

    page = label(client, retelling, ["recalled", "partial", "missing"])
    assert "Recall score: 50%" in page.text
    assert "It doesn’t tell you how much of the whole chapter you remember" in page.text
    page = label(client, retelling, ["recalled", "recalled", "partial"])
    assert "Recall score: 83%" in page.text
    assert "83% · View result" in text_of(client.get(lesson.get_absolute_url()))

    page = label(client, retelling, ["recalled", "wrong", "missing"])
    assert "Select a valid choice" in page.text
    retelling.refresh_from_db()
    assert [p["label"] for p in retelling.points] == ["recalled", "recalled", "partial"]
    assert retelling.text == TEXT


def test_an_old_page_changes_only_what_was_chosen_on_it(client, lesson):
    submit(client, lesson)
    retelling = Retelling.objects.get()
    url = retelling.get_absolute_url()
    old = {"label-0": "recalled", "seen": seen(client, url)}
    label(client, retelling, ["partial", "partial", "missing"])
    for _ in range(2):
        client.post(url, old)
        retelling.refresh_from_db()
        labels = [point["label"] for point in retelling.points]
        assert labels == ["recalled", "partial", "missing"]


def test_history_is_newest_first_and_marks_changed_points(client, lesson):
    for points in (POINTS, POINTS[::-1], [*POINTS, "A fourth"]):
        lesson.key_points = "\n".join(points)
        lesson.save()
        submit(client, lesson)
    page = client.get(lesson.get_absolute_url())
    newest, reordered, first = Retelling.objects.order_by("-pk")
    places = [page.text.index(r.get_absolute_url()) for r in (newest, reordered, first)]
    marker = "Key points changed since the previous retelling"
    assert places == sorted(places) and page.text.count(marker) == 2
    assert places[0] < page.text.index(marker) < places[1]
    assert page.text.rindex(marker) < places[2]  # percentages are not compared


def test_retellings_are_private_and_can_be_deleted(client, lesson, foreign, caplog):
    caplog.set_level(logging.DEBUG)
    foreign.key_points = lesson.key_points
    foreign.save()
    theirs = Retelling.objects.create(
        lesson=foreign, token=uuid.uuid4(), text="Private text", points=[]
    )
    for name, own, missing in [
        ("retell", foreign.pk, foreign.pk + 100),
        ("retelling", theirs.pk, theirs.pk + 100),
        ("retelling-delete", theirs.pk, theirs.pk + 100),
    ]:
        for send in (client.get, client.post):
            answers = [send(reverse(name, args=[pk])) for pk in (own, missing)]
            assert [a.status_code for a in answers] == [404, 404]
            assert answers[0].content == answers[1].content
    assert Retelling.objects.get() == theirs

    token = uuid.uuid4()
    for text in (TEXT, TEXT, TEXT * 1000):
        submit(client, lesson, text, token)
    mine = lesson.retellings.get()
    assert TEXT not in caplog.text
    delete = reverse("retelling-delete", args=[mine.pk])
    assert "Delete this retelling?" in client.get(delete).text
    assert lesson.retellings.exists()
    assert client.post(delete).url == lesson.get_absolute_url()
    assert Retelling.objects.get() == theirs
    client.logout()
    assert client.get(theirs.get_absolute_url()).status_code == 302
