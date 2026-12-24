"""The application on the owner's Mac: settings, ./start, backup and restore."""

import os
import shutil
import sqlite3
import subprocess
from contextlib import closing
from datetime import date

import pytest

from tests.test_production import ROOT, manage

HOME = {"LIVING_INK_HOME": "1"}
SHOW = (
    "from django.conf import settings as s; print(s.DEBUG, bool(s.AI), "
    "*[getattr(s, name) for name in ('SECURE_SSL_REDIRECT', 'SECURE_HSTS_SECONDS', "
    "'SESSION_COOKIE_SECURE', 'CSRF_COOKIE_SECURE', 'SECURE_PROXY_SSL_HEADER')])"
)


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ({"LIVING_INK_DEBUG": "1"}, "True True False 0 False False None"),
        (HOME, "False True False 0 False False None"),
        (
            {},
            "False False True 31536000 True True ('HTTP_X_FORWARDED_PROTO', 'https')",
        ),
    ],
    ids=["development", "home", "production"],
)
def test_only_production_expects_https_and_has_no_ai(tmp_path, mode, expected):
    (tmp_path / "claude").touch(mode=0o755)
    path = f"{tmp_path}:{os.environ['PATH']}"
    result = manage(tmp_path, "shell", "-v0", "-c", SHOW, PATH=path, **mode)
    assert result.stdout.strip() == expected, result.stderr


@pytest.mark.parametrize(
    ("name", "expected"),
    [("", "Opus 5.6"), ("sonnet", "Sonnet 5.6"), ("luna", "Luna 6")],
)
def test_the_model_can_be_chosen(tmp_path, name, expected):
    for program in ("claude", "codex"):
        (tmp_path / program).touch(mode=0o755)
    path = f"{tmp_path}:{os.environ['PATH']}"
    show = "from django.conf import settings as s; print(s.AI.name, s.AI.program)"
    chosen = {"PATH": path, "LIVING_INK_MODEL": name} | HOME
    result = manage(tmp_path, "shell", "-v0", "-c", show, **chosen)
    assert result.stdout.startswith(f"{expected} {tmp_path}/"), result.stderr


def test_home_mode_needs_its_settings_and_excludes_debug(tmp_path):
    result = manage(tmp_path, "check", LIVING_INK_MODEL="gemini", **HOME)
    assert "LIVING_INK_MODEL is one of: opus, sonnet, " in result.stderr
    result = manage(tmp_path, "check", LIVING_INK_SECRET_KEY="", **HOME)
    assert "LIVING_INK_SECRET_KEY is required" in result.stderr
    result = manage(tmp_path, "check", LIVING_INK_DEBUG="1", **HOME)
    assert "not both" in result.stderr


@pytest.fixture
def start(tmp_path):
    """Run ./start with a home folder of its own and commands that only take notes."""
    commands = tmp_path / "bin"
    commands.mkdir()
    fakes = {
        "uv": 'echo "$LIVING_INK_HOSTS|$LIVING_INK_HOME$LIVING_INK_DEBUG|$*" >>"$NOTES"; '
        'echo "$LIVING_INK_TIME_ZONE" >"$HOME/zone"; '
        'echo "$LIVING_INK_CLI_LANGUAGE" >"$HOME/language"',
        "readlink": "echo /var/db/timezone/zoneinfo/Europe/Berlin",
        "defaults": 'printf "(\\n    \\"$LANGUAGE\\",\\n    \\"ru-PL\\"\\n)\\n"',
        "caffeinate": 'echo "caffeinate $1" >>"$NOTES"',
        "networksetup": 'printf "Hardware Port: Wi-Fi\\nDevice: en7\\n"',
        "ipconfig": '[ "$2" = en7 ] && [ -n "$ADDRESS" ] && echo "$ADDRESS"',
    }
    for name, body in fakes.items():
        (commands / name).write_text(f"#!/bin/sh\n{body}\n")
        (commands / name).chmod(0o755)

    def run(*arguments, address="192.0.2.7", language="en-PL"):
        notes = tmp_path / "notes"
        notes.write_text("")
        result = subprocess.run(
            [ROOT / "start", *arguments],
            env={
                "HOME": str(tmp_path),
                "PATH": f"{commands}:{os.environ['PATH']}",
                "NOTES": str(notes),
                "ADDRESS": address,
                "LANGUAGE": language,
                "LIVING_INK_DEBUG": "1",
            },
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result, notes.read_text()

    return run


def test_start_listens_on_the_mac_only_and_keeps_its_key(start, tmp_path):
    folder = tmp_path / "Library/Application Support/Living Ink"
    result, notes = start()
    assert result.returncode == 0, result.stderr
    assert "|1|run --locked python manage.py prepare" in notes
    assert notes.count("--bind") == 1 and "--bind 127.0.0.1:8000" in notes
    assert "localhost,127.0.0.1|" in notes and "caffeinate" not in notes
    assert (tmp_path / "zone").read_text() == "Europe/Berlin\n"
    key = (folder / "secret-key").read_text()
    assert len(key.strip()) == 64
    assert folder.stat().st_mode & 0o777 == 0o700
    assert (folder / "secret-key").stat().st_mode & 0o777 == 0o600
    start()
    assert (folder / "secret-key").read_text() == key


def test_phone_mode_adds_the_wifi_address(start):
    result, notes = start("phone")
    assert "http://192.0.2.7:8000" in result.stdout
    assert "not encrypted" in result.stdout
    assert "--bind 127.0.0.1:8000 --bind 192.0.2.7:8000" in notes
    assert "localhost,127.0.0.1,192.0.2.7|" in notes and "caffeinate -i" in notes


@pytest.mark.parametrize(
    ("first", "code", "words"),
    [("en-PL", "en", "On this Mac"), ("uk-UA", "uk", "На цьому Mac")]
    + [("ru", "ru", "На этом Mac"), ("pl-PL", "ru", "На этом Mac")],
)
def test_the_terminal_speaks_the_language_of_the_mac(
    start, tmp_path, first, code, words
):
    result, _ = start("phone", language=first)
    assert words in result.stdout and "http://192.0.2.7:8000" in result.stdout
    assert (tmp_path / "language").read_text() == code + "\n"


@pytest.mark.parametrize("arguments", [("phone",), ("else",)])
def test_nothing_starts_without_wifi_or_with_a_wrong_word(start, arguments):
    result, notes = start(*arguments, address="")
    assert result.returncode == 1 and result.stderr and not notes


def test_the_first_start_speaks_ukrainian(tmp_path):
    (tmp_path / "backups").mkdir()
    chosen = HOME | {"LIVING_INK_CLI_LANGUAGE": "uk"}
    result = manage(tmp_path, "prepare", answers="anna\nshort\n", **chosen)
    assert (
        "Створи обліковий запис." in result.stdout
        and "Ім’я користувача: " in result.stdout
    )
    assert "Пароль" in result.stderr and "password" not in result.stderr


@pytest.fixture
def prepare(tmp_path):
    folder = tmp_path / "backups"
    folder.mkdir()

    def run(answers=""):
        result = manage(tmp_path, "prepare", answers=answers, **HOME)
        return result, sorted(path.name for path in folder.iterdir())

    result, names = run("anna\ncorrect horse battery\n")
    assert "Account anna created." in result.stdout and names == [], result.stderr
    return run


def names_in(database):
    with closing(sqlite3.connect(database)) as opened:
        return [name for (name,) in opened.execute("SELECT username FROM auth_user")]


def test_one_backup_a_day_and_one_before_a_migration(tmp_path, prepare):
    result, first = prepare()
    assert result.returncode == 0, result.stderr
    assert len(first) == 1 and first[0].startswith(f"{date.today()}-")
    assert prepare()[1] == first

    manage(tmp_path, "migrate", "lessons", "0002", **HOME)
    for day in range(1, 5):
        shutil.copy(
            tmp_path / "backups" / first[0],
            tmp_path / f"backups/2020-01-0{day}.sqlite3",
        )
    result, names = prepare()
    assert result.returncode == 0, result.stderr
    assert len(names) == 5 and names[:3] == [f"2020-01-0{d}.sqlite3" for d in (2, 3, 4)]
    assert names[3] == first[0]
    with closing(sqlite3.connect(tmp_path / "backups" / names[4])) as copy:
        tables = {name for (name,) in copy.execute("SELECT name FROM sqlite_master")}
    assert "lessons_notepage" in tables and "lessons_retelling" not in tables


def test_a_failed_backup_stops_before_the_migration(tmp_path, prepare):
    before = prepare()[1]
    manage(tmp_path, "migrate", "lessons", "0002", **HOME)
    (tmp_path / "backups/unfinished").mkdir()  # the copy cannot be written
    result, names = prepare()
    assert result.returncode != 0
    assert names == [*before, "unfinished"]
    plan = manage(tmp_path, "showmigrations", "lessons", **HOME).stdout
    assert "[X] 0002" in plan and "[ ] 0003" in plan


def test_a_backup_alone_brings_the_data_back(tmp_path, prepare):
    database = tmp_path / "ink.sqlite3"
    # Another program has the database open, so its last change is still in the WAL.
    with closing(sqlite3.connect(database)) as busy:
        busy.execute("UPDATE auth_user SET username = 'berta'")
        busy.commit()
        assert (tmp_path / "ink.sqlite3-wal").stat().st_size
        [backup] = prepare()[1]
    aside = tmp_path / "before-restore"
    aside.mkdir()
    for path in tmp_path.glob("ink.sqlite3*"):
        path.rename(aside / path.name)
    shutil.copy(tmp_path / "backups" / backup, database)
    assert prepare()[0].returncode == 0
    assert names_in(database) == ["berta"]
