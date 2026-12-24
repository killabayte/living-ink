"""Deleting several things at once, always after one more look."""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from lessons.cleanup import source_key
from lessons.models import Lesson, NotePage, Retelling
from tests.conftest import hidden

pytestmark = pytest.mark.django_db
URL = "/delete/"


@pytest.fixture
def shelf(tell):
    """Two chapters of a book and a course, with retellings and photos."""
    first, again = tell("rrr", title="One"), tell("rmm", title="One", day=1)
    second = tell("rrr", title="Two", source="s ")
    course = tell("rrr", title="Part", kind="course", source="Course")
    pages = [first.lesson.pages.create(image=b"x") for _ in range(2)]
    return {
        "one": first.lesson,
        "two": second.lesson,
        "course": course.lesson,
        "told": [first, again],
        "pages": pages,
    }


def ticked_boxes(page):
    return len(re.findall(r'type="checkbox"[^>]* checked', page.text))


def words(page):
    """What the page says, without its markup."""
    text = re.sub(r"<[^>]*>", " ", page.text.split("<main>")[1])
    return " ".join(text.split())


def left():
    return (
        sorted(Lesson.objects.values_list("title", flat=True)),
        Retelling.objects.count(),
        NotePage.objects.count(),
    )


def test_a_whole_book_goes_after_one_more_look(client, shelf):
    page = client.get(URL, {"source": source_key(shelf["two"])})
    # What belongs to the book isn't ticked itself, or it would stay so without it.
    assert ticked_boxes(page) == 1
    before = left()
    page = client.post(URL, {"source": source_key(shelf["one"])})
    assert "Delete these items?" in page.text and left() == before
    assert "2 retellings · 2 photos" in words(page) and "Course" not in words(page)
    sent = hidden(page)
    assert set(sent) == {"confirm", "source"} and len(sent["source"]) == 1
    assert client.post(URL, sent).url == "/"
    assert left() == (["Part"], 1, 0)


def test_single_things_go_and_their_lesson_stays(client, shelf):
    ticked = {"retelling": shelf["told"][0].pk, "page": shelf["pages"][1].pk}
    page = client.post(URL, ticked)
    assert "The lesson stays" in page.text and "Page 2" in page.text
    assert "Page 1" not in page.text and "33%" not in page.text
    client.post(URL, hidden(page))
    assert left() == (["One", "Part", "Two"], 3, 1)
    assert Retelling.objects.filter(pk=shelf["told"][1].pk).exists()


def test_what_was_added_meanwhile_is_never_deleted_silently(client, shelf, tell):
    sent = hidden(client.post(URL, {"source": source_key(shelf["one"])}))
    tell("rrr", title="Three")
    before = left()
    page = client.post(URL, sent)
    assert "The list has changed" in words(page) and "Three" in words(page)
    assert left() == before
    client.post(URL, hidden(page))
    assert left() == (["Part"], 1, 0)


@pytest.mark.parametrize("one_page", [True, False])
@pytest.mark.parametrize("added", ["retelling", "photo"])
def test_a_ticked_lesson_is_shown_again_with_what_was_added(
    client, tell, added, one_page
):
    """Both on the page for one lesson and on the page for several things."""
    lesson = tell("rrr", title="One").lesson
    tell("rrr", title="Two")
    if one_page:
        page = client.get(reverse("lesson-delete", args=[lesson.pk]))
    else:
        page = client.post(URL, {"lesson": lesson.pk})
    assert "1 retelling" in words(page) and left()[0] == ["One", "Two"]
    if added == "photo":
        lesson.pages.create(image=b"x")
    else:
        tell("rrr", title="Three")
        Retelling.objects.filter(lesson__title="Three").update(lesson=lesson)
    page = client.post(URL, hidden(page))
    now = "1 retelling · 1 photo" if added == "photo" else "2 retellings"
    assert "The list has changed" in words(page) and now in words(page)
    assert "One" in left()[0]
    client.post(URL, hidden(page))
    assert "One" not in left()[0] and "Two" in left()[0]


def test_a_changed_name_or_result_is_shown_again(client, shelf):
    one, two, told = shelf["one"], shelf["two"], shelf["told"][0]
    whole = {"lesson": [one.pk, two.pk]}
    for change in ({"title": "Renamed"}, {"source": "Another"}):
        sent = hidden(client.post(URL, whole))
        Lesson.objects.filter(pk=one.pk).update(**change)
        page = client.post(URL, sent)
        assert "The list has changed" in words(page)
        assert next(iter(change.values())) in words(page)

    sent = hidden(client.post(URL, {"retelling": told.pk}))
    told.points[0]["label"] = "missing"
    told.save()
    page = client.post(URL, sent)
    assert "The list has changed" in words(page) and "67%" in words(page)

    # A book under another name is another book. Nothing in it was ticked.
    sent = hidden(client.post(URL, {"source": source_key(two)}))
    before = left()
    Lesson.objects.filter(pk=two.pk).update(source="Another")
    page = client.post(URL, sent)
    assert "They were deleted, moved or renamed" in words(page) and left() == before


def test_the_page_for_one_lesson_reads_and_marks_it_once(client, tell):
    """Otherwise a rename between two readings would be approved unseen."""
    older = tell("rrr", title="One", source="Book").lesson
    tell("rrr", title="Two", source="Book")
    page_of_older = reverse("lesson-delete", args=[older.pk])
    with CaptureQueriesContext(connection) as queries:
        page = client.get(page_of_older)
    assert sum('FROM "lessons_lesson"' in q["sql"] for q in queries) == 1
    # Another spelling of the same source, which only this page shows.
    Lesson.objects.filter(pk=older.pk).update(source="BOOK")
    page = client.post(URL, hidden(page))
    assert "The list has changed" in words(page)
    assert Lesson.objects.count() == 2


def test_the_same_confirmation_twice(client, shelf):
    ticked = {"lesson": shelf["one"].pk, "retelling": shelf["told"][0].pk}
    sent = hidden(client.post(URL, ticked))
    client.post(URL, sent)
    now = left()
    page = client.post(URL, sent)
    assert "The selected items are no longer here" in words(page) and left() == now


def test_a_confirmation_needs_its_own_list(client, shelf):
    sent = hidden(client.post(URL, {"retelling": shelf["told"][0].pk}))
    before = left()
    for wrong in (
        sent | {"lesson": [shelf["two"].pk]},
        {"lesson": [shelf["one"].pk], "confirm": ""},
        {"confirm": sent["confirm"]},
        {},
        {"lesson": ["x", "-1", "9" * 30]},
    ):
        assert client.post(URL, wrong).status_code == 200 and left() == before
    assert client.get(URL, sent).status_code == 200 and left() == before


def test_nothing_foreign_is_shown_or_deleted(client, shelf, tell, foreign):
    theirs = tell("rrr", owner=foreign.owner, title="Private title", source="Private")
    page = foreign.pages.create(image=b"x")
    ticked = {
        "source": [source_key(foreign), source_key(theirs.lesson)],
        "lesson": [foreign.pk, theirs.lesson.pk],
        "retelling": theirs.pk,
        "page": page.pk,
    }
    before = left()
    for answer in (client.get(URL, ticked), client.post(URL, ticked)):
        assert "Private" not in answer.text and not ticked_boxes(answer)
    sent = hidden(client.post(URL, {"lesson": shelf["two"].pk}))
    client.post(URL, sent | {"lesson": [*sent["lesson"], theirs.lesson.pk]})
    client.post(URL, ticked | {"confirm": sent["confirm"]})
    titles = ["One", "Part", "Private title", "Private title"]
    assert left() == (titles, before[1] - 1, before[2])
    client.logout()
    assert client.post(URL, ticked).url.startswith("/login/")
    assert left()[0] == titles


def test_the_page_can_be_found(client, reader, tell, django_assert_num_queries):
    assert "There is nothing to delete" in client.get(URL).text
    assert URL not in client.get("/").text
    for number in range(4):
        lesson = tell("rrr", title=f"<b>{number}</b>").lesson
    assert f'href="{URL}"' in client.get("/").text
    page = client.get(reverse("source", args=[lesson.pk])).text
    link = re.search(r'href="(/delete/\?source=\w+)"', page)[1]
    assert "Delete the book" in page and ticked_boxes(client.get(link)) == 1
    with django_assert_num_queries(5):  # session, reader, lessons and their parts
        page = client.get(URL).text
    assert "<b>" not in page.split("<main>")[1] and "&lt;b&gt;3&lt;/b&gt;" in page


@pytest.mark.parametrize("name", ["lesson-delete", "retelling-delete"])
def test_every_confirmation_mentions_the_experience(client, tell, name):
    one = tell("rrr")
    pk = one.lesson.pk if name == "lesson-delete" else one.pk
    page = client.get(reverse(name, args=[pk])).text
    assert "Experience from deleted retellings no longer counts" in page
    assert "Earlier backups may still contain deleted data" in page
