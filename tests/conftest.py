import re
from datetime import timedelta
from uuid import uuid4

import pytest
import requests
from django.contrib.auth import get_user_model
from django.utils import timezone

from lessons.models import Lesson, Retelling

LABELS = {"": "", "r": "recalled", "p": "partial", "m": "missing", "c": "contradicted"}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*_, **__):
        raise requests.ConnectionError("A test never leaves this computer.")

    monkeypatch.setattr(requests.Session, "request", refuse)


@pytest.fixture
def reader(client, db):
    user = get_user_model().objects.create_user("reader")
    client.force_login(user)
    return user


@pytest.fixture
def foreign(reader):
    other = get_user_model().objects.create_user("other")
    return Lesson.objects.create(
        owner=other, kind="book", source="Private source", title="Private title"
    )


@pytest.fixture
def tell(reader):
    """Save a retelling: tell("rrpm", day=3, title="One"). Day 100 is today."""
    start = timezone.now() - timedelta(days=100)

    def tell(labels, day=0.0, title="One", corrections=(), owner=reader, **lesson):
        values = {"kind": "book", "source": "S", "title": title} | lesson
        lesson, _ = Lesson.objects.get_or_create(owner=owner, **values)
        view = {"knowledge": "well", "corrections": list(corrections)}
        points = [{"text": str(n), "label": LABELS[x]} for n, x in enumerate(labels)]
        saved = lesson.retellings.create(
            token=uuid4(), text="T", points=points, understanding=view
        )
        when = start + timedelta(days=day)
        Retelling.objects.filter(pk=saved.pk).update(submitted=when)
        return Retelling.objects.get(pk=saved.pk)

    return tell


def seen(client, url):
    """What the form on this page remembers of the record it was made from."""
    found = re.search(r'name="seen"(?: value="([^"]+)")?', client.get(url).text)
    return found[1] or ""


def hidden(page):
    """The hidden fields of a confirmation, as a browser would send them."""
    found = re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"', page.text)
    data = {}
    for name, value in found:
        if name not in ("csrfmiddlewaretoken", "next"):
            data.setdefault(name, []).append(value)
    return data
