"""A lesson about a video. YouTube itself is never asked here."""

import re
from types import SimpleNamespace

import pytest
import requests

from config.ai import MODELS
from lessons import ai, youtube
from lessons.models import Lesson
from tests.conftest import seen

pytestmark = pytest.mark.django_db
ID = "v5Uqw_HnVL4"
LINK = f"https://www.youtube.com/watch?v={ID}"
POINTS = ["One idea", "Two ideas", "Three ideas"]
VIEW = {"author": "A.", "verdict": "V.", "corrections": [], "question": "Q?"}


@pytest.mark.parametrize(
    "text",
    [
        LINK,
        f"youtu.be/{ID}",
        f"https://youtu.be/{ID}?si=Ab_c-1&t=10",
        f"https://m.youtube.com/watch?app=desktop&v={ID}&list=PL1#x",
        f"http://youtube.com/shorts/{ID}?feature=share",
        f"https://www.youtube.com/live/{ID}/",
    ],
)
def test_every_kind_of_link_becomes_the_plain_one(text):
    assert youtube.plain_link(text) == LINK


@pytest.mark.parametrize(
    "text",
    [
        "What is harness engineering",
        ID,
        "https://www.youtube.com/@ByteByteGo",
        "https://youtu.be/short",
        f"https://youtu.be/{ID}x",
        f"https://evil.example/youtu.be/{ID}",
        f"https://youtube.com.evil.example/watch?v={ID}",
        f"file:///watch?v={ID}",
        f"{LINK} and more",
    ],
)
def test_anything_else_is_no_link(text):
    assert youtube.plain_link(text) is None


def transcript(language, is_generated, *parts):
    texts = [SimpleNamespace(text=part) for part in parts]
    return SimpleNamespace(
        language_code=language, is_generated=is_generated, fetch=lambda: texts
    )


@pytest.mark.parametrize(
    ("found", "expected"),
    [
        ([("sq", False, "sq"), ("en-US", False, "a\nb", " c ")], "a b c"),
        ([("en", True, "machine"), ("ru", False, "people")], "people"),
        ([("de", True, "de"), ("ru", True, "ru"), ("uk", True, "uk")], "uk"),
        ([("ja", True, "ja")], "ja"),
        ([], None),
        ([("en", False, " ")], None),
        ([("en", False, "x" * 150_001)], None),
    ],
)
def test_the_best_subtitles_are_taken(monkeypatch, found, expected):
    asked = []

    class Api:
        def __init__(self, http_client):
            assert isinstance(http_client, youtube.Session)

        def list(self, video):
            asked.append(video)
            return [transcript(*one) for one in found]

    monkeypatch.setattr(youtube, "YouTubeTranscriptApi", Api)
    assert youtube.subtitles(LINK) == expected and asked == [ID]


def test_a_failure_of_youtube_means_no_subtitles_and_no_names():
    assert youtube.subtitles(LINK) is None and youtube.names(LINK) is None


def test_names_come_from_youtube(monkeypatch):
    calls = []

    def request(self, method, url, **options):
        calls.append((method, url, options["params"]))
        answer = requests.Response()
        answer.status_code = 200
        answer._content = b'{"title": "A <talk>", "author_name": "Channel"}'
        return answer

    monkeypatch.setattr(requests.Session, "request", request)
    assert youtube.names(LINK) == ("Channel", "A <talk>")
    params = {"format": "json", "url": LINK}
    assert calls == [("GET", "https://www.youtube.com/oembed", params)]


def new(client, **values):
    page = client.get("/lessons/new/").text
    token = re.search(r'name="token" value="([^"]+)"', page)[1]
    return client.post("/lessons/new/", {"token": token} | values, follow=True)


def test_a_link_is_enough_for_a_lesson(client, reader, monkeypatch):
    monkeypatch.setattr(youtube, "names", lambda link: ("Channel", "Title"))
    phone = f"https://m.youtube.com/watch?app=desktop&v={ID}&list=PL{'x' * 34}"
    new(client, link=phone)
    lesson = Lesson.objects.get()
    assert (lesson.kind, lesson.source, lesson.title) == ("video", "Channel", "Title")
    assert lesson.link == LINK
    new(client, link=LINK, kind="course", title="Part 2")
    lesson = Lesson.objects.first()
    assert (lesson.kind, lesson.source, lesson.title) == ("course", "Channel", "Part 2")


def test_without_the_names_the_reader_types_them(client, reader):
    page = new(client, link=LINK)
    errors = page.context["form"].errors
    assert set(errors) == {"source", "title"} and not Lesson.objects.exists()
    page = new(client, link="https://example.com/", kind="book", source="S", title="T")
    assert set(page.context["form"].errors) == {"link"}
    assert set(new(client).context["form"].errors) == {"kind", "source", "title"}


@pytest.fixture
def video(reader):
    return Lesson.objects.create(
        owner=reader, kind="video", source="Channel", title="Title", link=LINK
    )


@pytest.fixture
def ask(monkeypatch, settings):
    """Set the subtitles and the answer, read what the AI was asked."""
    settings.AI = MODELS["opus"]
    asked = []

    def ask(content, answer):
        monkeypatch.setattr(youtube, "subtitles", lambda link: content)

        def reply(prompt, data, *_, **__):
            asked.append(data)
            return answer

        monkeypatch.setattr(ai, "ask", reply)
        return asked

    return ask


def test_both_calls_get_the_subtitles(client, video, ask):
    told = video.retellings.create(token=video.token, text="Words", points=[])
    url = told.get_absolute_url()
    asked = ask("All the words", {"knowledge": "not", "points": []})
    client.post(url, {"ai": "1", "seen": ""})
    page = client.get(url).text
    assert "subtitles don’t give the AI enough" in page and "All the words" not in page
    ask(None, {"knowledge": "not", "points": []})
    client.post(url, {"ai": "1", "seen": ""})
    assert "couldn’t get subtitles from YouTube" in client.get(url).text
    ask("All the words", {"knowledge": "well", "points": POINTS})
    client.post(url, {"ai": "1", "seen": ""})
    video.refresh_from_db()
    assert video.points == POINTS
    assert [data["content"] for data in asked] == [
        "All the words",
        None,
        "All the words",
        "All the words",
    ]
    assert "retelling" not in asked[2] and "retelling" in asked[3]


def test_an_old_retelling_can_be_checked_once_the_link_is_there(client, video, ask):
    """The owner's case: the AI did not know the video, then the link was added."""
    Lesson.objects.update(link="")
    points = [{"text": text, "label": "recalled"} for text in POINTS]
    told = video.retellings.create(token=video.token, text="Words", points=points)
    url = told.get_absolute_url()

    def check():
        client.post(url, {"ai": "1", "seen": seen(client, url)})
        told.refresh_from_db()
        return client.get(url)

    asked = ask("All the words", {"assessments": [], "view": {"knowledge": "not"}})
    page = check()
    assert asked[-1]["content"] is None and page.context["can_ask"]
    assert "If it’s on YouTube, add the video link." in page.text

    edit = f"{video.get_absolute_url()}edit/"
    values = {"kind": "video", "source": "Channel", "title": "Title", "link": LINK}
    client.post(edit, values | {"key_points": "", "seen": seen(client, edit)})
    asked = ask(None, {"assessments": [], "view": {"knowledge": "not"}})
    assert "couldn’t get subtitles from YouTube" in check().text

    view = VIEW | {"knowledge": "well"}
    asked = ask("All the words", {"assessments": [], "view": view})
    page = check()
    assert asked[-1]["content"] == "All the words" and not page.context["can_ask"]
    assert told.understanding["from_video"] and "video’s subtitles" in page.text
    assert "All the words" not in page.text


def test_an_answer_for_another_video_is_discarded(client, video, ask, monkeypatch):
    def change(*_, **__):
        Lesson.objects.update(link="")
        return {"knowledge": "well", "points": POINTS}

    ask("Words", {})
    monkeypatch.setattr(ai, "ask", change)
    told = video.retellings.create(token=video.token, text="Words", points=[])
    page = client.post(told.get_absolute_url(), {"ai": "1", "seen": ""})
    assert "The lesson was changed" in page.text and not Lesson.objects.get().points
