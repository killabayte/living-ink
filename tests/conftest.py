import re

import pytest
import requests
from django.contrib.auth import get_user_model

from lessons.models import Lesson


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


def seen(client, url):
    """What the form on this page remembers of the record it was made from."""
    found = re.search(r'name="seen"(?: value="([^"]+)")?', client.get(url).text)
    return found[1] or ""
