import os

os.environ["LIVING_INK_DEBUG"] = "1"

from config.settings import *  # noqa: E402, F403

CODEX = None  # a test never calls the real one
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # fast
