from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from accounts.models import LoginAttempt


class LimitedLoginForm(AuthenticationForm):
    """Django's login form that refuses a username after repeated failures."""

    def clean(self):
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        if username and password and not LoginAttempt.objects.reserve(username):
            raise ValidationError(
                _("Too many failed attempts. Try again in 15 minutes."), code="limited"
            )
        cleaned = super().clean()  # raises when the password is wrong
        if self.get_user():
            LoginAttempt.objects.clear(username)
        return cleaned
