"""The shelf, the page of a source and the one goal."""

import re
from datetime import timedelta

import pytest
from django.utils import timezone

from config.ai import MODELS
from lessons import ai
from lessons.library import COLOURS, PATTERNS, full_minute, library
from lessons.models import Lesson

pytestmark = pytest.mark.django_db
TODAY = 100  # as in the fixture tell


@pytest.fixture
def add(reader):
    def add(title="One", source="S", kind="book", points="", owner=reader, **rest):
        return Lesson.objects.create(
            owner=owner,
            kind=kind,
            source=source,
            title=title,
            key_points=points,
            **rest,
        )

    return add


def goal(reader):
    found = library(reader).goal
    return found.action, found.entry and found.entry.lesson.title


def test_lessons_of_one_source_stand_together(reader, add, tell):
    add("Two", "a  book")
    tell("rrrrm", source="A Book", title="Three")
    add("three", "A book")
    add("One", "A book", kind="course")
    add("Other", "Channel", kind="video")
    add("Another", "Channel", kind="video")
    found = library(reader)
    assert [s.lesson.source for s in found.sources] == ["Channel", "A book", "A book"]
    book = found.sources[-1]
    assert [entry.lesson.title for entry in book.entries] == ["Two", "three"]
    assert (book.mastered, book.is_complete) == (1, False)
    assert found.counts == {"book": 1, "course": 1, "video": 2}


def test_a_cover_stays_the_same(reader, add):
    for number in range(40):
        add(source=f"Book {number}")
    looks = {s.lesson.source: (s.pattern, s.colours) for s in library(reader).sources}
    assert len(set(looks.values())) == len(PATTERNS) * len(COLOURS)
    add("Two", source=" book  7")
    [again] = [s for s in library(reader).sources if s.lesson.source == " book  7"]
    assert (again.pattern, again.colours) == looks["Book 7"]


def test_a_percentage_belongs_to_the_points_of_the_lesson(reader, tell):
    tell("rrrpm")
    lesson = tell("rrrrm", day=1).lesson
    [entry] = library(reader).entries
    assert entry.best is None and entry.last_result is None and entry.done.is_mastered
    lesson.key_points = "0\n1\n2\n3\n4"
    lesson.save()
    tell("rrmmm", day=2)
    [entry] = library(reader).entries
    assert (entry.best, entry.last_result) == (80, 40)


def test_a_book_shows_how_many_chapters_are_mastered(client, tell):
    def check_plate(mastered, total, *, tick):
        page = client.get("/").text
        book = page.split('class="tally"', 1)[1].split("</a>", 1)[0]
        plate, label = book.split('class="sr-only"', 1)
        assert f"{mastered}<span>/</span>{total}" in plate
        assert ("<svg" in plate) == tick
        assert f"Mastered {mastered} of {total}" in label

    tell("rrrrr", title="One")
    check_plate(1, 1, tick=True)
    tell("rmmmm", title="Two")
    check_plate(1, 2, tick=False)


def test_a_mastered_chapter_stays_mastered(reader, tell):
    tell("rrrrr")
    tell("mmmmm", day=1)
    assert library(reader).sources[0].is_complete


@pytest.mark.parametrize(
    ("told", "wait"),
    [
        ([("rrmmm", 0)], 1),  # too little for a pause to count
        ([("rmp", 0)], 7),
        ([("rrr", 0)], 7),
        ([("rrr", 0), ("rrr", 7)], 30),
        ([("rrr", 0), ("rmp", 7)], 7),
        ([("rrr", 0), ("rrr", 30)], None),
        ([("rrr", 0), ("rrr", 30), ("rmp", 40)], 1),
    ],
)
def test_when_a_chapter_is_due(reader, tell, told, wait):
    for labels, day in told:
        last = tell(labels, day=day)
    [entry] = library(reader).entries
    assert entry.due == (wait and last.submitted + timedelta(days=wait))


def test_one_goal_at_a_time(reader, add, tell, settings):
    settings.AI = MODELS["opus"]
    assert library(reader).goal is None
    add("New")
    add("Newer")
    assert goal(reader) == ("start", "New")
    tell("rrr", title="Fresh", day=TODAY - 1)
    assert goal(reader) == ("start", "New")
    tell("rmp", title="Known", day=TODAY - 7)
    assert goal(reader) == ("repeat", "Known")
    tell("rmm", title="Weak", day=TODAY - 8)
    assert goal(reader) == ("mistakes", "Weak")
    tell(" ".strip(), title="Unchecked", day=TODAY - 2)
    tell("rm", title="Earlier", day=TODAY - 3)
    assert goal(reader) == ("check", "Unchecked")


def test_nothing_to_do_before_the_pause_is_over(reader, tell):
    last = tell("rrr", day=TODAY - 6.5)
    found = library(reader).goal
    due = last.submitted + timedelta(days=7)
    assert found.action == "rest" and timezone.now() < due <= found.due
    assert found.due.second == found.due.microsecond == 0
    assert found.due - due < timedelta(minutes=1)
    assert full_minute(found.due) == found.due


def test_a_retelling_that_nobody_can_check_is_no_goal(reader, tell, settings):
    settings.AI = MODELS["opus"]
    one = tell("", day=TODAY - 9)
    lesson = one.lesson
    one.understanding = {
        "knowledge": "not",
        "source": lesson.source,
        "part": lesson.title,
        "link": "",
    }
    one.save()
    assert goal(reader) == ("material", "One")
    lesson.link = "https://www.youtube.com/watch?v=v5Uqw_HnVL4"
    lesson.save()
    assert goal(reader) == ("check", "One")
    with ai.one_call:
        assert goal(reader) == ("rest", None)
    settings.AI = None
    assert goal(reader) == ("rest", None)


def test_points_from_the_notes_make_a_retelling_checkable(reader, tell, settings):
    settings.AI = MODELS["opus"]
    one = tell("", day=TODAY - 9)
    lesson = one.lesson
    one.understanding = {
        "knowledge": "not",
        "source": lesson.source,
        "part": lesson.title,
        "link": "",
    }
    one.save()
    assert goal(reader) == ("material", "One")
    lesson.key_points = "a\nb\nc"
    lesson.save()
    assert goal(reader) == ("check", "One")


def test_every_lesson_of_a_chapter_can_be_opened(client, reader, add):
    first, other, again = add("One"), add("Two"), add("one", source="s")
    [source] = library(reader).sources
    assert [entry.lessons for entry in source.entries] == [[first, again], [other]]
    assert goal(reader) == ("start", "one")  # as old as its first lesson
    page = client.get(f"/sources/{first.pk}/").text
    for lesson in (first, other, again):
        assert page.count(f'href="/lessons/{lesson.pk}/"') == 1
    assert page.count("Earlier lesson: One") == 1


def test_the_goal_names_the_source_like_the_shelf(client, add, tell):
    tell("rmp", day=TODAY - 8, source="old name")
    add("New", source="Old Name")
    goal = client.get("/").text.split('class="card goal"')[1]
    assert "Old Name" in goal and "old name" not in goal


def test_a_finished_retelling_before_an_open_one_is_not_due(reader, tell, settings):
    settings.AI = None
    tell("rrr", day=TODAY - 20)
    open_ = tell("rrr", day=TODAY - 10)
    open_.points[0]["label"] = ""
    open_.save()
    assert goal(reader) == ("check", "One")


def test_home_reads_every_table_once(
    client, reader, add, tell, django_assert_num_queries
):
    for number in range(5):
        tell("rrr", title=f"{number}", day=number)
        tell("rrr", title=f"{number}", day=number + 40)
    with django_assert_num_queries(4):  # session, reader, lessons, retellings
        page = client.get("/").text
    assert "Text of a retelling" not in page


def test_home_without_lessons_invites_the_first(client, reader):
    page = client.get("/").text
    assert "Add to the library" in page and "Level" not in page


@pytest.mark.parametrize(
    ("labels", "day", "words"),
    [
        ("rrr", TODAY - 1, "Nothing to review right now"),
        ("rmp", TODAY - 7, "Retell the chapter"),
        ("rmm", TODAY - 1, "Go through the mistakes"),
        ("", TODAY, "Check the retelling"),
    ],
)
def test_home_shows_the_goal(client, tell, settings, labels, day, words):
    settings.AI = MODELS["opus"]
    lesson = tell(labels, day=day, source="A <b>book</b>").lesson
    page = client.get("/").text
    assert words in page and "A &lt;b&gt;book&lt;/b&gt;" in page
    assert f'href="/sources/{lesson.pk}/"' in page and "1 book" in page
    assert "Mastered" in page and "My study" in page
    assert ("0 of 12 things" in page) == (labels == "")


def test_the_page_of_a_source(client, add, tell):
    first = tell("rrrrm", title="Told").lesson
    first.key_points = "0\n1\n2\n3\n4"
    first.save()
    tell("rmm", title="Other points", day=1)
    new = add("New")
    page = client.get(f"/sources/{first.pk}/").text.split("</style>")[1]
    same = client.get(f"/sources/{new.pk}/").context["source"]
    assert [entry.lesson for entry in same.entries][::2] == [first, new]
    told, other, untouched = (page.index(t) for t in ("Told", "Other points", "New"))
    assert told < page.index("80%") < other < page.index("Retold") < untouched
    assert "Mastered 1 of 3" in page and f'href="/lessons/new/?source={new.pk}"' in page
    assert f'href="/sources/{first.pk}/"' in client.get(f"/lessons/{first.pk}/").text


def test_one_more_chapter_starts_with_the_name_of_its_source(client, add, foreign):
    book, video = add(), add(source="Channel", kind="video")
    form = client.get(f"/lessons/new/?source={book.pk}").context["form"]
    assert (form["kind"].value(), form["source"].value()) == ("book", "S")
    form = client.get(f"/lessons/new/?source={video.pk}").context["form"]
    assert (form["kind"].value(), form["source"].value()) == ("video", None)
    for wrong in (foreign.pk, "x", "9" * 30, "²"):
        page = client.get("/lessons/new/", {"source": wrong})
        assert (
            page.status_code == 200 and page.context["form"]["source"].value() is None
        )


def test_foreign_lessons_are_not_on_the_shelf(client, foreign, tell):
    tell("rrr", owner=foreign.owner, title="Private two", source="Private source")
    assert client.get(f"/sources/{foreign.pk}/").status_code == 404
    page = client.get("/")
    assert "Private" not in page.text and not page.context["library"].sources


def test_the_result_page_shows_new_things_and_thanks_for_practice(client, tell):
    first, again = tell("rrr"), tell("rmm", day=1)
    page = client.get(first.get_absolute_url()).text
    assert "New things" in page and "Retelling complete!" not in page
    assert re.findall(r'href="#thing-(\w+)"', page) == ["book", "quill", "machine"]
    page = client.get(again.get_absolute_url()).text
    assert "Retelling complete!" in page and "New thing" not in page


def test_the_study_says_how_to_get_the_others(client, tell):
    tell("mmm")
    page = client.get("/study/").text
    assert "How to get things" in page and 'class="owned"' not in page
    assert len(re.findall(r'href="#line-\w+"', page)) == 12
    tell("rmm", day=1)
    page = client.get("/study/").text
    assert "1 of 12" in page and "Level 6 · 300 XP" in page
    assert re.findall(r'href="#thing-(\w+)"', page) == ["quill"]
    assert len(re.findall(r'href="#line-\w+"', page)) == 11
    page = client.get("/").text
    assert 'href="/study/"' in page and "1 of 12 things" in page


def test_all_things_leave_nothing_to_get(client, tell):
    for day in range(30):
        tell("rrr", title=str(day), day=day)
    tell("rrr", kind="course", day=30)
    tell("rmm", kind="video", day=30)
    tell("rrr", kind="video", day=31)
    tell("rrr", kind="video", day=61)
    page = client.get("/study/").text
    assert "All 12 in place" in page and "How to get" not in page


def test_the_study_is_private(client, foreign, tell):
    tell("rrr", owner=foreign.owner)
    assert "0 of 12" in client.get("/study/").text
    client.logout()
    assert client.get("/study/").status_code == 302
