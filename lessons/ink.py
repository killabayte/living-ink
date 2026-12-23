"""Drops of ink: what the reader earns by remembering. Nothing of it is stored."""

from dataclasses import dataclass
from itertools import chain

from django.utils.translation import gettext_lazy as _

from lessons.models import Lesson, Retelling

MASTERED = 8  # drops of one retelling, out of 10
WITH_MISTAKES = 7  # the most for a retelling that contradicts the source or the notes
STARTED = 5  # what a retelling needs so that a pause after it can count
PAUSES = ((30, 5), (7, 3))  # full days and drops


@dataclass(frozen=True)
class Level:
    number: int
    key: str
    name: str
    drops: int


LEVELS = [
    Level(1, "reader", _("Reader"), 0),
    Level(2, "learner", _("Learner"), 10),
    Level(3, "seeker", _("Seeker"), 35),
    Level(4, "scholar", _("Scholar"), 80),
    Level(5, "master", _("Master of the Pen"), 150),
    Level(6, "keeper", _("Keeper"), 300),
]


@dataclass
class Chapter:
    """The best that the reader did with one chapter so far."""

    result: int = 0
    pause: int = 0
    last: Retelling | None = None


@dataclass(frozen=True)
class Reward:
    """What one retelling added to everything before it."""

    result: int
    pause: int
    days: int | None
    before: int | None
    is_record: bool
    total: int

    @property
    def gained(self) -> int:
        return self.result + self.pause

    @property
    def level(self) -> Level:
        return level(self.total)

    @property
    def is_new_level(self) -> bool:
        return self.level != level(self.total - self.gained)

    @property
    def next(self) -> Level | None:
        return LEVELS[self.level.number] if self.level != LEVELS[-1] else None

    @property
    def missing(self) -> int:
        return self.next.drops - self.total if self.next else 0

    @property
    def progress(self) -> int:
        """Percent of the way from this level to the next one."""
        if not self.next:
            return 100
        way = self.next.drops - self.level.drops
        return 100 * (self.total - self.level.drops) // way


def level(total: int) -> Level:
    return [level for level in LEVELS if level.drops <= total][-1]


def drops(retelling: Retelling) -> int:
    """One for each full 10% of a finished retelling."""
    corrected = (retelling.understanding or {}).get("corrections")
    most = WITH_MISTAKES if retelling.score.contradicted or corrected else 10
    return min(retelling.score.tenths, most)


def pause_drops(days: int, before: int, now: int) -> int:
    """For a chapter that is still remembered after a week or a month."""
    if before < STARTED or now < MASTERED:
        return 0
    return next((drops for least, drops in PAUSES if days >= least), 0)


def same_chapter(lesson: Lesson) -> tuple:
    """Two lessons about one chapter count once."""
    names = (lesson.source, lesson.title)
    return lesson.kind, *(" ".join(name.split()).casefold() for name in names)


def reward(retelling: Retelling) -> Reward:
    """Go through the reader's finished retellings up to this one."""
    history = Retelling.objects.filter(lesson__owner=retelling.lesson.owner_id)
    history = history.select_related("lesson").defer("text", "lesson__key_points")
    target = Chapter()
    chapters = {same_chapter(retelling.lesson): target}
    points = [p["text"] for p in retelling.points]
    total, before = 0, None
    earlier = history.filter(submitted__lte=retelling.submitted)
    earlier = earlier.exclude(submitted=retelling.submitted, pk__gte=retelling.pk)
    for one in chain(earlier.order_by("submitted", "pk").iterator(), (retelling,)):
        if not one.score:
            continue
        chapter = chapters.setdefault(same_chapter(one.lesson), Chapter())
        now, days, pause = drops(one), None, 0
        if chapter.last:
            days = (one.submitted - chapter.last.submitted).days
            pause = pause_drops(days, drops(chapter.last), now)
        added, bonus = max(now - chapter.result, 0), max(pause - chapter.pause, 0)
        total += added + bonus
        if one is retelling:
            record = days is None or (
                before is not None and one.score.coverage > before
            )
            return Reward(added, bonus, days, before, record, total)
        if chapter is target and [p["text"] for p in one.points] == points:
            before = max(before or 0, one.score.coverage)
        chapter.result = max(now, chapter.result)
        chapter.pause = max(pause, chapter.pause)
        chapter.last = one
    raise ValueError("The retelling is not finished.")
