from datetime import timedelta

from django.db import models, transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

LIMIT = 5
WINDOW = timedelta(minutes=15)


class LoginAttemptManager(models.Manager):
    def reserve(self, username: str) -> bool:
        """Count one attempt before the password is checked. False: over the limit.

        Counting first keeps parallel requests from getting extra guesses.
        """
        account = self.key(username)
        with transaction.atomic():
            self.filter(at__lte=timezone.now() - WINDOW).delete()
            if self.filter(account=account).count() >= LIMIT:
                return False
            self.create(account=account)
            return True

    def clear(self, username: str) -> None:
        self.filter(account=self.key(username)).delete()

    @staticmethod
    def key(username: str) -> str:
        # People type passwords into the wrong field, so the name is not stored.
        digest = salted_hmac(
            "accounts.LoginAttempt", username.casefold(), algorithm="sha256"
        )
        return digest.hexdigest()


class LoginAttempt(models.Model):
    """An unsuccessful sign-in within the last WINDOW, for one typed username."""

    account = models.CharField(max_length=64, db_index=True)
    at = models.DateTimeField(default=timezone.now)

    objects = LoginAttemptManager()

    def __str__(self) -> str:
        return f"{self.at:%Y-%m-%d %H:%M}"
