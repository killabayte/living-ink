from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path
from django.views.i18n import set_language

from accounts.forms import LimitedLoginForm

urlpatterns = [
    path("", include("lessons.urls")),
    path(
        "login/",
        LoginView.as_view(
            authentication_form=LimitedLoginForm, redirect_authenticated_user=True
        ),
        name="login",
    ),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("language/", login_not_required(set_language), name="set_language"),
]
