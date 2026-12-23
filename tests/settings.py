import os

os.environ["LIVING_INK_DEBUG"] = "1"

from config.settings import *  # noqa: E402, F403

LANGUAGE_CODE = "en"  # the texts in the code; test_language.py checks Russian
CODEX = None  # a test never calls the real one
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # fast
