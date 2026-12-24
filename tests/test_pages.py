import io
import struct

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from PIL import Image

from lessons.models import MAX_PAGES, Lesson, NotePage
from lessons.photos import MAX_BYTES, REFUSED
from tests.conftest import hidden

pytestmark = pytest.mark.django_db
FULL = "This lesson already has 10 pages."


@pytest.fixture
def lesson(reader):
    return Lesson.objects.create(
        owner=reader, kind="course", source="A course", title="Networking"
    )


@pytest.fixture
def foreign_page(foreign):
    return NotePage.objects.create(lesson=foreign, image=b"private notes")


def encode(image, kind="JPEG", **options):
    file = io.BytesIO()
    image.save(file, kind, **options)
    return file.getvalue()


def picture(width=60, height=40, color="white", kind="JPEG", mode="RGB", **options):
    return encode(Image.new(mode, (width, height), color), kind, **options)


def with_side(jpeg, width):
    """Change only the width that a JPEG file claims to have."""
    at = jpeg.index(b"\xff\xc0") + 7
    return jpeg[:at] + struct.pack(">H", width) + jpeg[at + 2 :]


def add(client, lesson, data):
    photo = SimpleUploadedFile("page.jpg", data)
    return client.post(lesson.get_absolute_url(), {"photo": photo}, follow=True)


def stored(client, lesson, data):
    add(client, lesson, data)
    page = client.get(reverse("page", args=[lesson.pages.get().pk]))
    return Image.open(io.BytesIO(page.content))


def test_photo_is_turned_upright_and_loses_its_metadata(client, lesson):
    photo = Image.new("RGB", (600, 400), "white")
    photo.paste("red", (0, 0, 200, 200))  # top left before turning
    exif = Image.Exif()
    exif[0x0112] = 6  # turn 90 degrees clockwise to view
    exif[0x010F] = "Secret camera"
    exif.get_ifd(0x8825)[1] = "N"
    exif.get_ifd(0x8825)[2] = (50.0, 27.0, 0.0)
    data = encode(photo, exif=exif, comment=b"Secret comment", dpi=(72, 72))
    assert Image.open(io.BytesIO(data)).getexif().get_ifd(0x8825)

    page = stored(client, lesson, data)
    assert (page.format, page.size) == ("JPEG", (400, 600))
    assert not page.getexif() and "comment" not in page.info
    assert b"Secret" not in bytes(lesson.pages.get().image)
    assert page.getpixel((350, 50))[1] < 50  # red is now top right
    assert page.getpixel((50, 50))[1] > 200


def test_photo_exactly_at_the_limits_is_accepted(client, lesson):
    data = picture(2000, 2000)
    data += bytes(MAX_BYTES - len(data))
    assert stored(client, lesson, data).size == (2000, 2000)
    assert len(lesson.pages.get().image) < 100_000


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"not a picture",
        picture(kind="PNG"),
        picture(600, 400)[:-500],
        picture() + bytes(MAX_BYTES),
        picture(2001, 10),
        picture(10, 2001),
        with_side(picture(), 60000),  # refused by its header, before decoding
        encode(Image.effect_noise((2000, 2000), 200).convert("RGB"), quality=40),
    ],
    ids="empty text png cut bytes wide high header result".split(),
)
def test_unusable_file_is_refused(client, lesson, data):
    page = add(client, lesson, data)
    assert str(REFUSED) in page.text or "The submitted file is empty." in page.text
    assert not NotePage.objects.exists()


@pytest.mark.parametrize("extra", ["photo", "other"])
def test_only_one_file_at_a_time(client, lesson, extra):
    data = {"photo": [SimpleUploadedFile("page.jpg", picture())]}
    data.setdefault(extra, []).append(SimpleUploadedFile("second.jpg", picture()))
    page = client.post(lesson.get_absolute_url(), data)
    assert "Choose only one photo at a time." in page.text
    assert "This field is required." in client.post(lesson.get_absolute_url()).text
    assert not NotePage.objects.exists()


def test_lesson_shows_its_pages_in_order_and_holds_ten(client, lesson):
    assert "by hand" in client.get(lesson.get_absolute_url()).text
    for _ in range(MAX_PAGES):
        page = add(client, lesson, picture())
    assert FULL in page.text and "Add the page" not in page.text
    keys = lesson.pages.values_list("pk", flat=True)
    links = [reverse("page", args=[pk]) for pk in keys]
    places = [page.text.index(f'href="{link}"') for link in links]
    assert places == sorted(places) and len(places) == MAX_PAGES

    assert FULL in add(client, lesson, picture()).text
    assert lesson.pages.count() == MAX_PAGES

    remove = reverse("page-delete", args=[keys[0]])
    assert "Delete this photo?" in client.get(remove).text
    assert lesson.pages.count() == MAX_PAGES
    page = client.post(remove, follow=True)
    assert page.redirect_chain == [(lesson.get_absolute_url(), 302)]
    assert lesson.pages.count() == MAX_PAGES - 1
    assert "Add the page" in page.text and links[0] not in page.text


def test_opening_a_lesson_does_not_read_its_photos(client, lesson):
    add(client, lesson, picture())
    with CaptureQueriesContext(connection) as queries:
        client.get(lesson.get_absolute_url())
    assert not [q for q in queries if '"image"' in q["sql"]]


def test_deleting_the_lesson_deletes_its_photos(client, lesson):
    add(client, lesson, picture())
    page = client.get(reverse("lesson-delete", args=[lesson.pk]))
    client.post(reverse("cleanup"), hidden(page))
    assert not NotePage.objects.exists()


def test_photo_is_private(client, lesson, foreign_page):
    add(client, lesson, picture())
    answer = client.get(reverse("page", args=[lesson.pages.get().pk]))
    assert answer["Content-Type"] == "image/jpeg"
    assert answer["Cache-Control"] == "private, no-store"
    assert answer["X-Content-Type-Options"] == "nosniff"

    foreign, missing = foreign_page.pk, foreign_page.pk + 100
    for name, send in [
        ("page", client.get),
        ("page-delete", client.get),
        ("page-delete", client.post),
    ]:
        answers = [send(reverse(name, args=[pk])) for pk in (foreign, missing)]
        assert [a.status_code for a in answers] == [404, 404]
        assert answers[0].content == answers[1].content
    assert add(client, foreign_page.lesson, picture()).status_code == 404
    assert foreign_page.lesson.pages.get() == foreign_page


def test_photos_need_a_login(client, foreign_page):
    client.logout()
    for name in ("page", "page-delete"):
        answer = client.get(reverse(name, args=[foreign_page.pk]))
        assert answer.status_code == 302
        assert answer.url.startswith(reverse("login"))
