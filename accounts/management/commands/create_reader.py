import sys
from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils.translation import gettext as _

from config.language import terminal_language


class Command(BaseCommand):
    help = "Create a reader. The password is asked for, or read from standard input."

    def add_arguments(self, parser):
        parser.add_argument("username")

    @terminal_language()
    def handle(self, *args, username, **options):
        user = get_user_model()(username=username)
        if sys.stdin.isatty():
            password = getpass(_("Password: "))
            if getpass(_("Confirm password: ")) != password:
                raise CommandError(_("The passwords don’t match."))
        else:
            password = sys.stdin.readline().rstrip("\r\n")
        try:
            validate_password(password, user)
            user.set_password(password)
            user.full_clean()
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        user.save()
        self.stdout.write(_("Account %(name)s created.") % {"name": username})
