"""The website is written by hand, so its links and the names of buttons are checked."""

import html
import os
import re
import subprocess
from gettext import GNUTranslations

import pytest

from config.settings import BASE_DIR

SITE = BASE_DIR / "site"
FOLDERS = {"en": "", "uk": "uk/", "ru": "ru/"}
PAGES = [folder + name for folder in FOLDERS.values() for name in ("", "guide.html")]
HOME = "https://killabayte.github.io/living-ink/"
SOURCE = "https://github.com/killabayte/living-ink"


def read(name):
    path = SITE / name
    return (path / "index.html" if path.is_dir() else path).read_text()


@pytest.mark.parametrize("name", PAGES)
def test_every_link_and_picture_exists(name):
    page = read(name)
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
            here = SITE / name
            folder = here if here.is_dir() else here.parent
            path = folder / url if url else here
        path = path / "index.html" if path.is_dir() else path
        assert path.resolve().is_relative_to(SITE.resolve()), target
        assert path.is_file(), target
        if part:
            assert f'id="{part}"' in path.read_text(), target


@pytest.mark.parametrize("name", ["", "guide.html"])
def test_all_languages_have_the_same_parts(name):
    parts = r'<(\w+)(?: (?:id|class)="([^"]*)")?'
    pages = {code: read(folder + name) for code, folder in FOLDERS.items()}
    assert len({tuple(re.findall(parts, page)) for page in pages.values()}) == 1
    versions = [(code, HOME + folder + name) for code, folder in FOLDERS.items()]
    for code, page in pages.items():
        assert f'<html lang="{code}">' in page
        assert f'rel="canonical" href="{HOME}{FOLDERS[code]}{name}"' in page
        alternate = r'rel="alternate" hreflang="([^"]+)" href="([^"]+)"'
        assert re.findall(alternate, page) == [*versions, ("x-default", HOME + name)]
        others = [other for other in FOLDERS if other != code]
        assert re.findall(r'<a [^>]*hreflang="(\w+)"', page) == others * 2
        screens = set(re.findall(r"screens/(\w+)/", page))
        assert screens == {code}


@pytest.mark.parametrize("name", ["", "guide.html"])
def test_the_old_english_addresses_lead_to_the_new_ones(name):
    page = read("en/" + name)
    assert f'content="0; url=../{name}"' in page and f'<a href="../{name}">' in page
    assert f'location.replace("../{name}" + location.hash)' in page


@pytest.mark.parametrize("language", FOLDERS)
def test_the_guide_names_the_buttons_as_the_application_does(language):
    catalogue = "ru" if language == "en" else language
    folder = BASE_DIR / "config" / "locale" / catalogue / "LC_MESSAGES"
    with (folder / "django.mo").open("rb") as file:
        texts = GNUTranslations(file)._catalog
    known = texts if language == "en" else texts.values()
    page = read(FOLDERS[language] + "guide.html")
    named = re.findall(r"<strong>[«“]([^»”]+)[»”]</strong>", page)
    assert len(named) > 9 and not set(named) - set(known)


@pytest.mark.parametrize("language", FOLDERS)
def test_the_commands_of_the_guide_restore_a_backup(language, tmp_path):
    part = (
        read(FOLDERS[language] + "guide.html")
        .split('id="restore"')[1]
        .split("</section>")[0]
    )
    show, choose, restore, _ = map(
        html.unescape, re.findall(r"<pre><code[^>]*>(.*?)</code></pre>", part, re.S)
    )
    folder = tmp_path / "Library/Application Support/Living Ink"
    (folder / "backups").mkdir(parents=True)
    (folder / "backups/old.sqlite3").write_text("backup")
    (folder / "backups/empty.sqlite3").touch()
    (folder / "backups/unfinished").write_text("half")
    present = {"living-ink.sqlite3", "living-ink.sqlite3-wal", "secret-key"}
    for file in present:
        (folder / file).write_text("present")

    def run(*lines):
        return subprocess.run(
            ["sh", "-c", "\n".join(lines)],
            env={"HOME": str(tmp_path), "PATH": os.environ["PATH"]},
            capture_output=True,
            text=True,
        )

    assert choose.startswith("copy=")
    assert run(show).stdout.split() == ["empty.sqlite3", "old.sqlite3"]
    for wrong in ("", "old", "unfinished", "empty.sqlite3"):
        assert run(f"copy={wrong}", restore).returncode == 1
        assert {path.name for path in folder.iterdir()} == {"backups", *present}
    assert run("copy=old.sqlite3", restore).returncode == 0
    assert (folder / "living-ink.sqlite3").read_text() == "backup"
    assert {path.name for path in folder.iterdir()} == {
        "backups",
        "before-restore",
        "living-ink.sqlite3",
    }
    aside = folder / "before-restore"
    assert {path.name: path.read_text() for path in aside.iterdir()} == dict.fromkeys(
        present, "present"
    )
    assert (folder / "backups/old.sqlite3").exists()
