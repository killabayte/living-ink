"""Settings come from the environment.

LIVING_INK_DEBUG=1 is for development, LIVING_INK_HOME=1 for one reader at home
over plain HTTP. Without either of them this is production.
"""

import os
import shutil
from dataclasses import replace
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from config.ai import DEFAULT, MODELS

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get("LIVING_INK_DEBUG") == "1"
HOME = os.environ.get("LIVING_INK_HOME") == "1"
if DEBUG and HOME:
    raise ImproperlyConfigured("Use LIVING_INK_DEBUG or LIVING_INK_HOME, not both.")


def setting(name: str, debug_default: str) -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value
    if DEBUG:
        return debug_default
    raise ImproperlyConfigured(f"{name} is required unless LIVING_INK_DEBUG=1.")


SECRET_KEY = setting("LIVING_INK_SECRET_KEY", "for-local-development-only")
ALLOWED_HOSTS = [
    host.strip()
    for host in setting("LIVING_INK_HOSTS", "localhost,127.0.0.1").split(",")
]

# The model answers through the owner's own login, so only at home. None: no AI.
AI = MODELS.get(os.environ.get("LIVING_INK_MODEL", "").strip() or DEFAULT)
if AI is None:
    raise ImproperlyConfigured(f"LIVING_INK_MODEL is one of: {', '.join(MODELS)}.")
program = shutil.which(AI.program) if DEBUG or HOME else None
AI = replace(AI, program=program) if program else None

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "accounts",
    "lessons",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "config.language.chosen_language",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Every page needs a login unless its view says otherwise.
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "config.ai.chosen",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": setting("LIVING_INK_DATABASE", str(BASE_DIR / "db.sqlite3")),
        "OPTIONS": {
            "init_command": "PRAGMA journal_mode=WAL;",
            # A transaction that writes waits for its turn instead of failing.
            "transaction_mode": "IMMEDIATE",
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation."
        "UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"

# The reader's choice at the foot of a page, then the browser, otherwise English.
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("uk", "Українська"), ("ru", "Русский")]
LANGUAGE_COOKIE_AGE = 365 * 24 * 60 * 60
LOCALE_PATHS = [BASE_DIR / "config" / "locale"]
TIME_ZONE = os.environ.get("LIVING_INK_TIME_ZONE") or "UTC"
USE_TZ = True

# Errors go to the container's output. Django's default would try to send email.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False}
    },
}

if not DEBUG and not HOME:
    # The hosting proxy ends HTTPS and tells us so in this header. The container
    # must not be reachable except through that proxy.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
