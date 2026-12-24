"""The pages in Ukrainian and Russian. The texts in the code are English."""

import ast
import html
import re
from dataclasses import replace
from gettext import GNUTranslations

import pytest
from django.conf import settings as project
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext, ngettext, override

from config import settings as real
from config.ai import MODELS
from lessons import views
from lessons.cleanup import source_key
from lessons.forms import RetellingForm
from lessons.library import Goal, Library, library
from lessons.models import Lesson, NotePage
from tests.conftest import seen

pytestmark = pytest.mark.django_db
POINTS = ["Первая мысль", "Вторая мысль", "Третья мысль", "Четвёртая мысль"]
LABELS = ["recalled", "partial", "missing", "contradicted"]
VIEW = {
    "source": "Книга",
    "part": "Глава",
    "knowledge": "roughly",
    "author": "Мысль.",
    "verdict": "Почти.",
    "corrections": [{"said": "сказано", "meant": "имелось в виду"}],
    "question": "Почему?",
}
NAMES = "Living Ink Claude Anthropic Opus YouTube JavaScript JPEG Mac Windows H English anna"


@pytest.fixture(params=["uk", "ru"])
def language(settings, request):
    settings.LANGUAGE_CODE = request.param
    return request.param


@pytest.fixture
def lesson(reader):
    reader.username = "anna"
    reader.save()
    return Lesson.objects.create(
        owner=reader,
        kind="book",
        source="Книга",
        title="Глава",
        key_points="\n".join(POINTS),
    )


def retold(lesson, labels, **values):
    points = [
        {"text": text, "label": label}
        | ({"quote": "цитата", "reason": "причина"} if label else {})
        for text, label in zip(POINTS, labels, strict=True)
    ]
    token = RetellingForm().fields["token"].initial()
    return lesson.retellings.create(token=token, text="Текст", points=points, **values)


def latin(page):
    """The words in Latin letters that a reader can see or hear on this page."""
    text = re.sub(r"<style>.*?</style>", " ", page.text, flags=re.S)
    script = " ".join(re.findall(r"<script>(.*?)</script>", text, flags=re.S))
    strings = map(ast.literal_eval, re.findall(r'"[^"\n]*"', script))
    text = re.sub(r"<script>.*?</script>", " ", text, flags=re.S)
    heard = re.findall(r'(?:alt|aria-label|title|placeholder)="([^"]*)"', text)
    text = html.unescape(re.sub(r"<[^>]*>", " ", text) + " ".join(heard))
    text += " " + " ".join(s for s in strings if " " in s or "…" in s)
    return set(re.findall(r"[A-Za-z]+", text)) - set(NAMES.split())


def test_every_page_is_translated(client, lesson, language, settings):
    empty = Lesson.objects.create(
        owner=lesson.owner, kind="video", source="Видео", title="Часть"
    )
    page = NotePage.objects.create(lesson=lesson, image=b"x")
    open_, partly = retold(lesson, [""] * 4), retold(lesson, ["recalled", "", "", ""])
    partly.points[1]["reason"] = "stored in English"
    partly.save()
    results = [
        retold(lesson, labels, understanding=view)
        for labels in (LABELS, ["recalled"] * 4, ["recalled", *LABELS[:3]])
        for view in (VIEW, VIEW | {"knowledge": "well"}, VIEW | {"knowledge": "not"})
    ]
    things = [lesson, empty, open_, partly, *results]
    urls = [thing.get_absolute_url() for thing in things]
    urls += [reverse("home"), reverse("lesson-new")]
    urls += [reverse("source", args=[one.pk]) for one in (lesson, empty)]
    urls += [reverse("retell", args=[lesson.pk])]
    urls += [reverse("lesson-edit", args=[lesson.pk])]
    urls += [reverse("lesson-delete", args=[lesson.pk])]
    urls += [reverse("retelling-delete", args=[open_.pk])]
    urls += [reverse("page-delete", args=[page.pk])]
    urls += [reverse("cleanup") + f"?lesson={lesson.pk}"]
    for model in (None, MODELS["opus"]):
        settings.AI = model
        for url in urls:
            answer = client.get(url)
            assert answer.status_code == 200
            assert f'<html lang="{language}">' in answer.text
            assert not latin(answer), url

    clean = reverse("cleanup")
    whole, parts = (
        {"source": source_key(lesson)},
        {"retelling": open_.pk, "page": page.pk},
    )
    for ticked in (whole, parts, parts | {"confirm": "old"}, {}, {"confirm": "old"}):
        assert not latin(client.post(clean, ticked)), ticked
    Lesson.objects.all().delete()
    assert not latin(client.get(reverse("home"))) and not latin(client.get(clean))
    client.logout()
    login = reverse("login")
    assert not latin(client.get(login))
    for _ in range(6):
        answer = client.post(login, {"username": "anna", "password": "x"})
        assert not latin(answer) and "errorlist" in answer.text


def test_every_message_is_translated(client, lesson, language, monkeypatch, settings):
    new, edit = reverse("lesson-new"), reverse("lesson-edit", args=[lesson.pk])
    values = {"kind": "book", "source": "Книга", "title": "Глава"}
    token = RetellingForm().fields["token"].initial()
    old = seen(client, edit)
    Lesson.objects.filter(pk=lesson.pk).update(title="Новая")
    bare = Lesson.objects.create(owner=lesson.owner, kind="book", source="К", title="Г")
    answers = [
        client.post(new, {"token": token}),
        client.post(new, values | {"token": token, "title": "а" * 201}),
        client.post(new, values | {"token": token, "key_points": "Одна"}),
        client.post(new, values | {"token": token, "key_points": "Да\nда\nНет"}),
        client.post(edit, values | {"seen": old, "key_points": ""}),
        client.post(reverse("retell", args=[lesson.pk]), {"token": token}),
        client.post(
            reverse("retell", args=[lesson.pk]), {"token": token, "text": "а" * 20001}
        ),
        client.post(reverse("retell", args=[bare.pk]), {"token": token, "text": "а"}),
        client.post(lesson.get_absolute_url(), {}),
    ]
    client.post(new, values | {"token": token, "key_points": ""})
    answers.append(client.post(new, values | {"token": token, "title": "Другая"}))
    for number, answer in enumerate(answers):
        assert "errorlist" in answer.text, number
        assert not latin(answer), number

    lesson.pages.create(image=b"x")
    settings.AI = replace(MODELS["opus"], program="/no/such/program")
    for thing in (lesson, retold(lesson, [""] * 4)):
        url = thing.get_absolute_url()
        answer = client.post(url, {"ai": "1", "seen": ",,,"})
        assert {"uk": "ШІ не зміг", "ru": "ИИ не смог"}[
            language
        ] in answer.text and not latin(answer)
    draft = [{"page": 1, "statement": "Сказано", "reason": "Причина"}]
    for additions, doubts in ((["Ещё мысль"], draft), ([], [])):
        monkeypatch.setattr(
            views.ai, "read_notes", lambda *_, a=additions, d=doubts: (a, d)
        )
        answer = client.post(lesson.get_absolute_url(), {"ai": "1"})
        words = {"uk": "Звір|не знайшов", "ru": "Сверь|не нашёл"}[language]
        assert re.search(words, answer.text)
        assert not latin(answer)


@pytest.mark.parametrize("language", ["uk", "ru"])
def test_every_marked_text_has_a_translation(language):
    text = r'"(?:[^"\\]|\\.)*"'
    marked = set()
    for path in real.BASE_DIR.glob("[acl]*/**/*.py"):
        found = re.findall(
            rf"\b(?:_|gettext_lazy|gettext_noop)\(\s*((?:{text}\s*)+)\)",
            path.read_text(),
        )
        marked |= {ast.literal_eval(f"({one})") for one in found}
    for path in (real.BASE_DIR / "templates").rglob("*.html"):
        page = path.read_text()
        marked |= set(re.findall(r'(?:translate |_\()"([^"]+)"', page))
        for block in re.findall(r"{% blocktranslate[^%]*%}(.*?){% end", page):
            block = block.split("{% plural %}")[0]
            marked.add(re.sub(r"{{ (\w+) }}", r"%(\1)s", block.replace("%", "%%")))
    assert len(marked) > 140
    with override(language):
        assert not [one for one in marked if gettext(one) == one]


@pytest.mark.parametrize("language, foreign", [("uk", "[ыэъё]"), ("ru", "[іїєґ]")])
def test_compiled_texts_are_current(language, foreign):
    folder = real.BASE_DIR / "config" / "locale" / language / "LC_MESSAGES"
    entries = (folder / "django.po").read_text().split("\n\n")[1:]
    written = {}
    for entry in entries:
        assert "fuzzy" not in entry
        found = re.findall(r'^(msg\w+(?:\[\d\])?) ((?:".*"\s*)+)', entry, re.M)
        texts = {name: ast.literal_eval(f"({one})") for name, one in found}
        if "msgid_plural" in texts:
            forms = {(texts["msgid"], n): texts[f"msgstr[{n}]"] for n in range(4)}
            written |= forms
        else:
            written[texts["msgid"]] = texts["msgstr"]
    with (folder / "django.mo").open("rb") as file:
        compiled = {k: v for k, v in GNUTranslations(file)._catalog.items() if k}
    assert compiled == written
    assert not re.findall(foreign, " ".join(written.values()), re.I)


@pytest.mark.parametrize(
    "action", ["check", "material", "mistakes", "repeat", "start", "rest"]
)
def test_every_goal_is_translated(client, lesson, language, monkeypatch, action):
    retold(lesson, LABELS)
    entry = None if action == "rest" else library(lesson.owner).entries[0]
    source = entry and library(lesson.owner).sources[0]
    goal = Goal(action, entry, source, timezone.now())
    monkeypatch.setattr(Library, "goal", goal)
    page = client.get(reverse("home"))
    assert page.context["library"].goal.action == action and not latin(page)


def test_dates_are_translated(client, lesson, language):
    months = {
        "uk": "січ|лют|бере|квіт|трав|черв|лип|серп|верес|жовт|листоп|груд",
        "ru": "янва|февра|марта|апре|мая|ию|авгу|сент|октя|нояб|дека",
    }
    page = client.get(retold(lesson, LABELS).get_absolute_url()).text
    assert re.search(rf"\d+ ({months[language]})", page)


@pytest.mark.parametrize(
    "language, one, few, many",
    [("uk", "день", "дні", "днів"), ("ru", "день", "дня", "дней")],
)
def test_words_follow_their_number(language, one, few, many):
    text = "For retelling after %(days)s day"
    with override(language):
        for word, numbers in (
            (one, (1, 21)),
            (few, (2, 22)),
            (many, (0, 5, 11, 12, 14)),
        ):
            for days in numbers:
                said = ngettext(text, text + "s", days) % {"days": days}
                assert said.endswith(f"{days}\u00a0{word}")


def test_the_page_follows_the_choice_then_the_browser(client, lesson):
    home, choose = reverse("home"), reverse("set_language")

    def language(accepted=""):
        page = client.get(home, HTTP_ACCEPT_LANGUAGE=accepted)
        assert f'<html lang="{page["Content-Language"]}">' in page.text
        assert "Accept-Language" in page["Vary"] and "Cookie" in page["Vary"]
        return page["Content-Language"]

    assert language() == "en" and language("pl") == "en"
    assert language("pl, uk-UA;q=0.9, ru;q=0.8") == "uk" and language("ru") == "ru"
    client.logout()
    login = reverse("login")
    for code, word in (("uk", "Увійти"), ("ru", "Войти"), ("en", "Sign in")):
        page = client.post(choose, {"language": code, "next": login}, follow=True)
        assert page.redirect_chain == [(login, 302)] and word in page.text
        others = re.findall(r'<button name="language" value="(\w+)"', page.text)
        assert others == [one for one in ("en", "uk", "ru") if one != code]
    assert client.cookies[project.LANGUAGE_COOKIE_NAME]["max-age"] > 300 * 24 * 3600
    client.force_login(lesson.owner)
    assert language("ru") == "en"
    page = client.post(choose, {"language": "ru", "next": "https://example.com/"})
    assert page["Location"] == "/" and language("uk") == "ru"
    client.cookies[project.LANGUAGE_COOKIE_NAME] = "xx"
    assert language("uk") == "uk"
