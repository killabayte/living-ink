import io
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import Client
from django.urls import reverse

from accounts.models import LIMIT, WINDOW, LoginAttempt

PASSWORD = "correct horse battery"
pytestmark = pytest.mark.django_db


@pytest.fixture
def reader():
    return get_user_model().objects.create_user("reader", password=PASSWORD)


def sign_in(client, username="reader", password=PASSWORD):
    return client.post(
        reverse("login"), {"username": username, "password": password}, follow=True
    )


def fail(client, times, username="reader"):
    for _ in range(times):
        response = sign_in(client, username, "wrong")
        assert "Too many failed attempts" not in response.text


def signed_in(client):
    return client.get(reverse("home")).status_code == 200


def test_anonymous_visitor_is_sent_to_the_login_page(client):
    response = client.get(reverse("home"))
    assert response.status_code == 302
    assert response.url == f"{reverse('login')}?next=/"


def test_reader_signs_in_and_out(client, reader):
    assert "Hello, reader" in sign_in(client).text
    response = client.post(reverse("logout"), follow=True)
    assert "<h1>Sign in</h1>" in response.text
    assert not signed_in(client)


def test_login_form_needs_a_csrf_token(reader):
    client = Client(enforce_csrf_checks=True)
    assert sign_in(client).status_code == 403


def test_right_password_is_refused_after_too_many_failures(client, reader):
    fail(client, LIMIT)
    assert "Too many failed attempts" in sign_in(client).text
    assert not signed_in(client)


def test_limit_ends_after_the_window(client, reader):
    fail(client, LIMIT)
    for attempt in LoginAttempt.objects.all():
        attempt.at -= WINDOW + timedelta(seconds=1)
        attempt.save()
    sign_in(client)
    assert signed_in(client)
    assert not LoginAttempt.objects.exists()


def test_refused_attempts_do_not_extend_the_wait(client, reader):
    fail(client, LIMIT)
    sign_in(client)
    assert LoginAttempt.objects.count() == LIMIT


def test_success_resets_the_count(client, reader):
    fail(client, LIMIT - 1)
    sign_in(client)
    client.post(reverse("logout"))
    fail(client, LIMIT - 1)
    sign_in(client)
    assert signed_in(client)


def test_limit_is_per_username_and_ignores_case(client, reader):
    get_user_model().objects.create_user("other", password=PASSWORD)
    fail(client, LIMIT - 1)
    fail(client, 1, "READER")
    assert "Too many failed attempts" in sign_in(client).text
    sign_in(client, "other")
    assert signed_in(client)


def test_unknown_username_is_limited_the_same_way(client):
    fail(client, LIMIT, "nobody")
    assert "Too many failed attempts" in sign_in(client, "nobody").text


def test_typed_username_is_not_stored(client):
    fail(client, 1, "my-secret-password")
    assert "my-secret-password" not in str(LoginAttempt.objects.values().get())


def create_reader(monkeypatch, username, password):
    monkeypatch.setattr("sys.stdin", io.StringIO(password + "\n"))
    call_command("create_reader", username, stdout=io.StringIO())


def test_operator_creates_a_reader(client, monkeypatch):
    create_reader(monkeypatch, "reader", PASSWORD)
    user = get_user_model().objects.get()
    assert not user.is_staff and not user.is_superuser
    sign_in(client)
    assert signed_in(client)


@pytest.mark.parametrize(
    ("username", "password"),
    [("reader", PASSWORD), ("new", "short"), ("new", ""), ("two words", PASSWORD)],
)
def test_unusable_reader_is_refused(reader, monkeypatch, username, password):
    with pytest.raises(CommandError):
        create_reader(monkeypatch, username, password)
    assert get_user_model().objects.count() == 1
