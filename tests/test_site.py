"""The website is written by hand, so its links and the names of buttons are checked."""

import re
from gettext import GNUTranslations

import pytest

from config.settings import BASE_DIR

SITE = BASE_DIR / "site"
PAGES = ["index.html", "guide.html", "en/index.html", "en/guide.html"]
HOME = "https://killabayte.github.io/living-ink/"
SOURCE = "https://github.com/killabayte/living-ink"


@pytest.mark.parametrize("name", PAGES)
def test_every_link_and_picture_exists(name):
    page = (SITE / name).read_text()
    ids = re.findall(r'\sid="([^"]+)"', page)
    assert len(ids) == len(set(ids))
    targets = re.findall(r'\s(?:href|src)="([^"]+)"', page)
    targets += re.findall(r'"og:(?:url|image)" content="([^"]+)"', page)
    assert len(targets) > 20
    for target in targets:
        url, _, part = target.partition("#")
        url = url.partition("?")[0]
        if url.startswith(HOME):
            path = SITE / url.removeprefix(HOME)
        elif any(
            url == base or url.startswith(base + "/")
            for base in (SOURCE, "http://localhost:8000")
        ):
            continue
        elif url.startswith(("http://", "https://", "//")):
            pytest.fail(f"{target} is loaded from or leads to another site")
        else:
            path = (SITE / name).parent / url if url else SITE / name
        path = path / "index.html" if path.is_dir() else path
        assert path.resolve().is_relative_to(SITE.resolve()), target
        assert path.is_file(), target
        if part:
            assert f'id="{part}"' in path.read_text(), target


def test_both_languages_have_the_same_parts():
    for name in PAGES[:2]:
        russian, english = (
            re.findall(r'<(\w+)(?: (?:id|class)="([^"]*)")?', page.read_text())
            for page in (SITE / name, SITE / "en" / name)
        )
        assert russian == english


@pytest.mark.parametrize("name", ["guide.html", "en/guide.html"])
def test_the_guide_names_the_buttons_as_the_application_does(name):
    folder = BASE_DIR / "config" / "locale" / "ru" / "LC_MESSAGES"
    with (folder / "django.mo").open("rb") as file:
        texts = GNUTranslations(file)._catalog
    known = texts if name.startswith("en/") else texts.values()
    page = (SITE / name).read_text()
    named = re.findall(r"<strong>[«“]([^»”]+)[»”]</strong>", page)
    assert len(named) > 9 and not set(named) - set(known)
