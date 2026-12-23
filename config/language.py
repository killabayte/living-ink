from django.conf import settings
from django.utils import translation
from django.utils.cache import patch_vary_headers
from django.utils.translation import gettext_noop

# Django's own texts. Our catalogue says them in the voice of the other pages.
gettext_noop("- Select an option -")
gettext_noop(
    "Please enter a correct %(username)s and password. Note that both fields may be "
    "case-sensitive."
)


def chosen_language(get_response):
    """Show pages in the language the reader chose, otherwise in the main one.

    Django's own middleware would follow the language of the browser instead.
    """

    def respond(request):
        language = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
        if language not in dict(settings.LANGUAGES):
            language = settings.LANGUAGE_CODE
        request.LANGUAGE_CODE = language
        with translation.override(language):
            response = get_response(request)
        response.headers.setdefault("Content-Language", language)
        patch_vary_headers(response, ["Cookie"])
        return response

    return respond
