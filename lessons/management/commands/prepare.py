import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils.translation import gettext as _

from config.language import terminal_language

KEEP = 5


def back_up(database: Path, folder: Path) -> None:
    """Add a checked copy of a database that may be in use, then drop old copies."""
    unfinished = folder / "unfinished"
    unfinished.unlink(missing_ok=True)
    with (
        closing(sqlite3.connect(database)) as source,
        closing(sqlite3.connect(unfinished)) as copy,
    ):
        source.backup(copy)
        copy.execute("PRAGMA journal_mode=DELETE")  # everything in one file
        if copy.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise sqlite3.DatabaseError("The copy of the database is damaged.")
    unfinished.rename(folder / f"{datetime.now():%Y-%m-%d-%H%M%S-%f}.sqlite3")
    for old in sorted(folder.glob("*.sqlite3"))[:-KEEP]:
        old.unlink()


class Command(BaseCommand):
    help = "Back up and update the database before a start, and create the reader."

    @terminal_language()
    def handle(self, *args, **options):
        database = Path(settings.DATABASES["default"]["NAME"])
        backups = database.parent / "backups"
        executor = MigrationExecutor(connection)
        if executor.loader.applied_migrations:  # not the very first start
            pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
            if pending or not list(backups.glob(f"{datetime.now():%Y-%m-%d}-*")):
                back_up(database, backups)
        call_command("migrate", verbosity=0)
        if not get_user_model().objects.exists():
            self.stdout.write(
                _("Create your account. The password needs at least 12 characters.")
            )
            call_command("create_reader", input(_("Username: ")))
