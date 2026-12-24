import re

import pytest
from django.urls import reverse

from lessons.models import Lesson
from tests.conftest import hidden, seen

pytestmark = pytest.mark.django_db
PAGES = ["lesson", "lesson-edit", "lesson-delete"]
POINTS = [
    "A Pod shares one address",
    "A Service finds Pods by label",
    "Pods are replaced",
]


def values(**changes):
    return {
        "kind": "course",
        "source": "A course about clusters",
        "title": "Networking",
        "key_points": "",
    } | changes


def open_new_form(client):
    page = client.get(reverse("lesson-new")).text
    return re.search(r'name="token" value="([^"]+)"', page)[1]


def create(client, **changes):
    data = values(token=open_new_form(client), **changes)
    return client.post(reverse("lesson-new"), data, follow=True)


def test_reader_creates_opens_edits_and_deletes_a_lesson(client, reader):
    page = create(client)
    lesson = Lesson.objects.get()
    assert lesson.owner == reader and lesson.points == []
    assert page.redirect_chain == [(lesson.get_absolute_url(), 302)]
    assert "Networking" in page.text and "A course about clusters" in page.text
    assert lesson.get_absolute_url() in client.get(reverse("home")).text

    edit = reverse("lesson-edit", args=[lesson.pk])
    assert "A course about clusters" in client.get(edit).text
    changed = values(title="Services", key_points="\n".join(POINTS))
    changed["seen"] = seen(client, edit)
    page = client.post(edit, changed, follow=True)
    assert "Services" in page.text and all(point in page.text for point in POINTS)

    delete = reverse("lesson-delete", args=[lesson.pk])
    page = client.get(delete)
    assert "Services" in page.text and client.post(delete).status_code == 405
    assert Lesson.objects.exists()
    page = client.post(reverse("cleanup"), hidden(page), follow=True)
    assert page.redirect_chain == [(reverse("home"), 302)]
    assert not Lesson.objects.exists()


@pytest.mark.parametrize(
    ("typed", "saved"),
    [
        ("", []),
        (" \n\n ", []),
        ("\n  one \r\n\r\ntwo\t\n three\n", ["one", "two", "three"]),
        ("\n".join("abcdefghijkl"), list("abcdefghijkl")),
    ],
)
def test_key_points_are_cleaned(client, reader, typed, saved):
    create(client, key_points=typed)
    assert Lesson.objects.get().points == saved


@pytest.mark.parametrize(
    ("typed", "message"),
    [
        ("one", "You have 1."),
        ("one\n\ntwo", "You have 2."),
        ("\n".join("abcdefghijklm"), "You have 13."),
        ("one\ntwo\n ONE ", "This key point appears more than once: ONE"),
    ],
)
def test_unusable_key_points_are_refused_and_kept(client, reader, typed, message):
    page = create(client, key_points=typed)
    assert message in page.text
    assert page.context["form"]["key_points"].value() == typed
    assert not Lesson.objects.exists()


def test_refused_edit_leaves_the_lesson_alone(client, reader):
    create(client, key_points="\n".join(POINTS))
    lesson = Lesson.objects.get()
    edit = reverse("lesson-edit", args=[lesson.pk])
    data = values(key_points="only one", seen=seen(client, edit))
    page = client.post(edit, data)
    assert "You have 1." in page.text and "only one" in page.text
    lesson.refresh_from_db()
    assert lesson.points == POINTS


def test_an_old_page_cannot_erase_a_newer_edit(client, reader):
    create(client, key_points="\n".join(POINTS))
    lesson = Lesson.objects.get()
    edit = reverse("lesson-edit", args=[lesson.pk])
    old = values(title="Old", seen=seen(client, edit))
    new = values(title="New", seen=seen(client, edit))
    for _ in range(2):  # the same form twice is no conflict
        assert client.post(edit, new).status_code == 302
    page = client.post(edit, old)
    assert "Your text is still here." in page.text and 'value="Old"' in page.text
    assert f'value="{old["seen"]}"' in page.text  # sending it again is refused too
    lesson.refresh_from_db()
    assert lesson.title == "New"


def test_sending_a_form_twice_saves_one_lesson(client, reader):
    data = values(token=open_new_form(client))
    first = client.post(reverse("lesson-new"), data)
    second = client.post(reverse("lesson-new"), data)
    assert first.url == second.url
    assert Lesson.objects.count() == 1
    create(client)
    assert Lesson.objects.count() == 2


def test_repeated_creation_form_cannot_erase_a_later_edit(client, reader):
    data = values(token=open_new_form(client))
    client.post(reverse("lesson-new"), data)
    lesson = Lesson.objects.get()
    edit = reverse("lesson-edit", args=[lesson.pk])
    client.post(edit, values(key_points="\n".join(POINTS), seen=seen(client, edit)))
    replay = client.post(reverse("lesson-new"), data | {"title": "Corrected"})
    assert "Nothing was changed." in replay.text
    assert replay.context["form"]["title"].value() == "Corrected"
    lesson = Lesson.objects.get()
    assert lesson.title == "Networking"
    assert lesson.points == POINTS


def test_a_foreign_lesson_looks_like_a_missing_one(client, foreign):
    assert "Private" not in client.get(reverse("home")).text
    for page in PAGES:
        own = reverse(page, args=[foreign.pk])
        missing = reverse(page, args=[foreign.pk + 1])
        for send in (client.get, client.post):
            answers = [send(url, values()) for url in (own, missing)]
            # The page that asks before deleting takes no answer itself.
            code = 405 if (page, send) == ("lesson-delete", client.post) else 404
            assert [a.status_code for a in answers] == [code, code]
            assert answers[0].content == answers[1].content
    foreign.refresh_from_db()
    assert foreign.title == "Private title"


def test_a_foreign_token_does_not_reach_the_lesson(client, reader, foreign):
    client.post(reverse("lesson-new"), values(token=foreign.token))
    foreign.refresh_from_db()
    assert foreign.title == "Private title"
    assert reader.lessons.get().title == "Networking"


def test_lesson_pages_need_a_login(client, foreign):
    client.logout()
    urls = [reverse(page, args=[foreign.pk]) for page in PAGES]
    for url in [*urls, reverse("lesson-new")]:
        for answer in (client.get(url), client.post(url, values())):
            assert answer.status_code == 302
            assert answer.url.startswith(reverse("login"))
    assert Lesson.objects.count() == 1
