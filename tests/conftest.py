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
