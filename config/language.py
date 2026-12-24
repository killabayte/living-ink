import os

from django.utils import translation
from django.utils.cache import patch_vary_headers
from django.utils.translation import gettext_noop

# Django's own texts. Our catalogues say them in the voice of the other pages.
gettext_noop("username")
gettext_noop("This field is required.")
gettext_noop("- Select an option -")
gettext_noop(
    "Enter a valid username. This value may contain only letters, "
    "numbers, and @/./+/-/_ characters."
)
gettext_noop(
    "Please enter a correct %(username)s and password. Note that both fields may be "
    "case-sensitive."
)


def chosen_language(get_response):
    """Use the reader's choice, then the browser's preferences, then English."""

    def respond(request):
        language = translation.get_language_from_request(request)
        request.LANGUAGE_CODE = language
        with translation.override(language):
            response = get_response(request)
        response.headers.setdefault("Content-Language", language)
        patch_vary_headers(response, ["Cookie", "Accept-Language"])
        return response

    return respond


def terminal_language():
    """Use the language selected by ./start for command-line messages."""
    return translation.override(os.environ.get("LIVING_INK_CLI_LANGUAGE", "en"))
