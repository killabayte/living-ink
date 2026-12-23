"""Start the project in a separate process, with production settings."""

import os
import secrets
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def manage(tmp_path, *command, answers="", **changes):
    ours = ("LIVING_INK_", "DJANGO_")
    env = {k: v for k, v in os.environ.items() if not k.startswith(ours)}
    env |= {
        "LIVING_INK_SECRET_KEY": secrets.token_urlsafe(50),
        "LIVING_INK_HOSTS": "living-ink.example",
        "LIVING_INK_DATABASE": str(tmp_path / "ink.sqlite3"),
    } | changes
    return subprocess.run(
        [sys.executable, "manage.py", *command],
        cwd=ROOT,
        env=env,
        input=answers,
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize(
    "name", ["LIVING_INK_SECRET_KEY", "LIVING_INK_HOSTS", "LIVING_INK_DATABASE"]
)
@pytest.mark.parametrize("value", ["", " "])
def test_production_does_not_start_without_a_required_setting(tmp_path, name, value):
    result = manage(tmp_path, "check", **{name: value})
    assert result.returncode != 0
    assert f"{name} is required" in result.stderr


def test_production_passes_the_deployment_check(tmp_path):
    # W005 and W021 are about other subdomains, which may belong to somebody else.
    result = manage(tmp_path, "check", "--deploy")
    assert result.returncode == 0, result.stderr
    codes = {
        word.strip("()?:") for word in result.stderr.split() if "security." in word
    }
    assert codes <= {"security.W005", "security.W021"}, result.stderr


def test_database_is_created_at_the_given_path_in_wal_mode(tmp_path):
    result = manage(tmp_path, "migrate", "--no-input")
    assert result.returncode == 0, result.stderr
    with sqlite3.connect(tmp_path / "ink.sqlite3") as database:
        assert database.execute("PRAGMA journal_mode").fetchone() == ("wal",)
