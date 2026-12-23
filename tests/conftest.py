import re

import pytest
from django.contrib.auth import get_user_model

from lessons.models import Lesson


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
    return re.search(r'name="seen" value="([^"]+)"', client.get(url).text)[1]
