from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path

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
]
