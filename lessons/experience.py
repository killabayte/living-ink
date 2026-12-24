"""Experience: what the reader earns by remembering. Nothing of it is stored."""

from dataclasses import dataclass, field

from django.utils.translation import gettext_lazy as _

from lessons.models import Lesson, Retelling

MASTERED = 8  # experience of one retelling, out of 10
WITH_MISTAKES = 7  # the most for a retelling that contradicts the source or the notes
STARTED = 5  # what a retelling needs so that a pause after it can count
PAUSES = ((30, 5), (7, 3))  # full days and experience


@dataclass(frozen=True)
class Level:
    number: int
    key: str
    name: str
    start: int


LEVELS = [
    Level(1, "reader", _("Reader"), 0),
    Level(2, "learner", _("Learner"), 10),
    Level(3, "seeker", _("Seeker"), 35),
    Level(4, "scholar", _("Scholar"), 80),
    Level(5, "master", _("Master of the Pen"), 150),
    Level(6, "keeper", _("Keeper"), 300),
]


@dataclass(frozen=True)
class Thing:
    """A reader's thing. It comes with a level or with what the reader did."""

    key: str
    name: str
    action: str = ""
    level: Level | None = None

    @property
    def condition(self) -> str:
        if not self.level:
            return self.action
        level = {"number": self.level.number, "start": self.level.start}
        return _("Level %(number)s · %(start)s XP") % level


THINGS = [
    Thing("quill", _("Quill"), _("Earn XP for a retelling")),
    Thing("book", _("Notebook"), level=LEVELS[1]),
    Thing("specs", _("Round glasses"), level=LEVELS[2]),
    Thing(
        "lamp", _("Desk lamp"), _("Retell a chapter from memory after at least 7 days")
    ),
    Thing(
        "cup",
        _("Cup of tea"),
        _("Beat your personal best for a chapter by at least 3 XP"),
    ),
    Thing("machine", _("Typewriter"), _("Earn 10 XP in one retelling before bonuses")),
    Thing(
        "clock",
        _("Wall clock"),
        _("Retell a chapter from memory after at least 30 days"),
    ),
    Thing(
        "books", _("Three-volume set"), _("Master three chapters from the same source")
    ),
    Thing("globe", _("Globe"), _("Master a book chapter, a course lesson and a video")),
    Thing("plant", _("Ivy"), level=LEVELS[3]),
    Thing("bow", _("Bow tie"), level=LEVELS[4]),
    Thing("view", _("Mountain view"), level=LEVELS[5]),
]


@dataclass
class Chapter:
    """The best that the reader did with one chapter so far."""

    result: int = 0
    pause: int = 0
    last: Retelling | None = None
    # The best percentage for each set of key points. Others can't be compared.
    best: dict[tuple, int] = field(default_factory=dict)

    @property
    def is_mastered(self) -> bool:
        return self.result >= MASTERED


class Standing:
    """The level that an amount of experience gives."""

    total: int

    @property
    def level(self) -> Level:
        return level(self.total)

    @property
    def next(self) -> Level | None:
        return LEVELS[self.level.number] if self.level != LEVELS[-1] else None

    @property
    def missing(self) -> int:
        return self.next.start - self.total if self.next else 0

    @property
    def progress(self) -> int:
        """Percent of the way from this level to the next one."""
        if not self.next:
            return 100
        way = self.next.start - self.level.start
        return 100 * (self.total - self.level.start) // way


@dataclass(frozen=True)
class Reward(Standing):
    """What one retelling added to everything before it."""

    result: int
    pause: int
    days: int | None
    before: int | None
    is_record: bool
    total: int
    things: tuple[Thing, ...] = ()

    @property
    def gained(self) -> int:
        return self.result + self.pause


def level(total: int) -> Level:
    return [level for level in LEVELS if level.start <= total][-1]


def worth(retelling: Retelling) -> int:
    """One for each full 10% of a finished retelling."""
    corrected = (retelling.understanding or {}).get("corrections")
    most = WITH_MISTAKES if retelling.score.contradicted or corrected else 10
    return min(retelling.score.tenths, most)


def pause_worth(days: int, before: int, now: int) -> int:
    """For a chapter that is still remembered after a week or a month."""
    if before < STARTED or now < MASTERED:
        return 0
    return next((bonus for least, bonus in PAUSES if days >= least), 0)


def same(name: str) -> str:
    return " ".join(name.split()).casefold()


def same_source(lesson: Lesson) -> tuple:
    return lesson.kind, same(lesson.source)


def same_chapter(lesson: Lesson) -> tuple:
    """Two lessons about one chapter count once."""
    return *same_source(lesson), same(lesson.title)


class Experience(Standing):
    """All that a reader has earned, one finished retelling after another."""

    def __init__(self):
        self.total = 0
        self.chapters: dict[tuple, Chapter] = {}
        self.things: list[Thing] = []

    def chapter(self, lesson: Lesson) -> Chapter:
        return self.chapters.setdefault(same_chapter(lesson), Chapter())

    def add(self, one: Retelling) -> Reward:
        chapter, points = self.chapter(one.lesson), one.point_texts
        now, coverage, days, pause = worth(one), one.score.coverage, None, 0
        if chapter.last:
            days = (one.submitted - chapter.last.submitted).days
            pause = pause_worth(days, worth(chapter.last), now)
        before = chapter.best.get(points)
        better = before is not None and coverage > before
        added, bonus = max(now - chapter.result, 0), max(pause - chapter.pause, 0)
        self.total += added + bonus
        chapter.result += added
        chapter.pause += bonus
        chapter.last = one
        chapter.best[points] = max(coverage, before or 0)
        earned = {
            "quill": self.total > 0,
            "lamp": pause > 0,
            "cup": bool(before) and added >= 3,
            "machine": now == 10,
            "clock": pause == PAUSES[0][1],
            "books": self.mastered(same_source(one.lesson)) >= 3,
            "globe": all(self.mastered((kind,)) for kind in Lesson.Kind.values),
        }
        new = [
            thing
            for thing in self.wanted
            if (thing.level in LEVELS[: self.level.number] or earned.get(thing.key))
        ]
        new.sort(key=lambda thing: thing.level is None)  # a new level first
        self.things += new
        record = days is None or better
        return Reward(added, bonus, days, before, record, self.total, tuple(new))

    @property
    def keys(self) -> set[str]:
        return {thing.key for thing in self.things}

    @property
    def wanted(self) -> list[Thing]:
        """The things that the reader doesn't have yet."""
        return [thing for thing in THINGS if thing not in self.things]

    def mastered(self, start: tuple) -> int:
        """How many chapters are mastered of one kind or one source."""
        return sum(
            chapter.is_mastered and key[: len(start)] == start
            for key, chapter in self.chapters.items()
        )


def reward(retelling: Retelling) -> Reward:
    """Go through the reader's finished retellings up to this one."""
    history = Retelling.objects.filter(lesson__owner=retelling.lesson.owner_id)
    history = history.select_related("lesson").defer("text", "lesson__key_points")
    earlier = history.filter(submitted__lte=retelling.submitted)
    earlier = earlier.exclude(submitted=retelling.submitted, pk__gte=retelling.pk)
    experience = Experience()
    for one in earlier.order_by("submitted", "pk").iterator():
        if one.score:
            experience.add(one)
    return experience.add(retelling)
