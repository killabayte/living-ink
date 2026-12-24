"""Deleting several things at once: ticked, shown once more, then gone."""

from django.db.models import Prefetch

from lessons.experience import same_source
from lessons.forms import fingerprint
from lessons.models import Lesson, NotePage, Retelling


def source_key(lesson: Lesson) -> str:
    """Names a source by what makes lessons belong together, not by one of them."""
    return fingerprint(same_source(lesson))


class Group:
    """A book, a course or a channel with everything that can go with it."""

    def __init__(self, key: str, lessons: list[Lesson], ticked: bool):
        self.key = key
        self.lessons = lessons  # the oldest first
        self.ticked = ticked

    @property
    def lesson(self) -> Lesson:
        """The newest lesson gives the name, as on the shelf."""
        return self.lessons[-1]

    @property
    def is_touched(self) -> bool:
        return any(lesson.gone or lesson.parts_gone for lesson in self.lessons)


class Choice:
    """What a reader ticked among their own records, with all that belongs to it.

    A ticked source stands for its lessons, a ticked lesson for its retellings and
    photos. Everything else in the data is ignored.
    """

    def __init__(self, user, data):
        ticked = {
            name: set(data.getlist(name))
            for name in ("source", "lesson", "retelling", "page")
        }

        self.ticks = []  # what the reader ticked and still exists, for the next page

        def is_ticked(name, value: str) -> bool:
            if value not in ticked[name]:
                return False
            self.ticks.append((name, value))
            return True

        def look(name, record, parent_is_gone: bool) -> bool:
            """Note on a record whether it was ticked itself and whether it goes."""
            record.ticked = is_ticked(name, str(record.pk))
            record.gone = parent_is_gone or record.ticked
            return record.gone

        retellings = Retelling.objects.defer("text", "understanding")
        lessons = user.lessons.order_by("pk").prefetch_related(
            Prefetch("retellings", retellings),
            Prefetch("pages", NotePage.objects.defer("image")),
        )
        groups = {}
        for lesson in lessons:
            groups.setdefault(source_key(lesson), []).append(lesson)
        self.sources = []
        self.lessons, self.retellings, self.pages = [], [], []
        for key, group in reversed(groups.items()):
            whole = is_ticked("source", key)
            self.sources.append(Group(key, group, whole))
            for lesson in group:
                gone = look("lesson", lesson, whole)
                self.lessons += [lesson] * gone
                told, pages = lesson.retellings.all(), lesson.pages.all()
                told = [one for one in told if look("retelling", one, gone)]
                pages = [page for page in pages if look("page", page, gone)]
                lesson.parts_gone = told + pages
                self.retellings += told
                self.pages += pages

    def __bool__(self) -> bool:
        return bool(self.lessons or self.retellings or self.pages)

    @property
    def mark(self) -> str:
        """Changes with everything that the confirmation shows."""

        def shown(one) -> tuple:
            if isinstance(one, NotePage) or one.lesson.gone or not one.score:
                return type(one).__name__, one.pk
            return type(one).__name__, one.pk, one.score.coverage

        return fingerprint(
            [
                (source.key, source.lesson.source, lesson.source, lesson.title)
                + (lesson.pk, lesson.gone, *map(shown, lesson.parts_gone))
                for source in self.sources
                for lesson in source.lessons
                if lesson.gone or lesson.parts_gone
            ]
        )

    def delete(self) -> None:
        for model, records in (
            (Lesson, self.lessons),
            (Retelling, self.retellings),
            (NotePage, self.pages),
        ):
            model.objects.filter(pk__in=[one.pk for one in records]).delete()
