"""The shelf, its chapters and the one goal. Everything comes from the records."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from zlib import crc32

from django.conf import settings
from django.utils import timezone

from lessons import ai
from lessons.experience import (
    MASTERED,
    PAUSES,
    STARTED,
    Chapter,
    Experience,
    same_chapter,
    same_source,
    worth,
)
from lessons.models import Lesson, Retelling

PATTERNS = ("fern", "stars", "waves")
COLOURS = ("petrol", "terracotta", "pine", "plum")


@dataclass
class Entry:
    """One chapter. Several lessons about it are one entry, the oldest first."""

    lessons: list[Lesson]
    done: Chapter
    newest: Retelling | None = None

    @property
    def lesson(self) -> Lesson:
        return self.lessons[-1]

    @property
    def best(self) -> int | None:
        """Percent, only for the key points that the lesson has now."""
        return self.done.best.get(tuple(self.lesson.points))

    @property
    def last_result(self) -> int | None:
        """The last percentage, if it is about the same key points."""
        last = self.done.last
        same = last and last.point_texts == tuple(self.lesson.points)
        return last.score.coverage if same else None

    @property
    def to_check(self) -> str | None:
        """What the newest retelling waits for: a check or something to check with."""
        one = self.newest
        if not one or one.score or not (one.points or settings.AI):
            return None
        view = one.current_understanding or {}
        known = one.points or one.lesson.points or view.get("knowledge") != "not"
        return "check" if known else "material"

    @property
    def due(self) -> datetime | None:
        """When repeating helps again. Earlier it would only restart the pause."""
        last = self.done.last
        if not last or last != self.newest:
            return None
        now, weak = worth(last), 1
        waits = [days for days, bonus in PAUSES if bonus > self.done.pause]
        if now < STARTED:
            days = weak
        elif waits:
            days = min(waits)
        elif now < MASTERED:
            days = weak
        else:
            return None
        return last.submitted + timedelta(days=days)


@dataclass
class Source:
    """A book, a course or a channel with the chapters that the reader added."""

    entries: list[Entry] = field(default_factory=list)

    @property
    def lesson(self) -> Lesson:
        """The newest lesson. It gives the name and the address of the page."""
        return max((entry.lesson for entry in self.entries), key=lambda one: one.pk)

    @property
    def mastered(self) -> int:
        return sum(entry.done.is_mastered for entry in self.entries)

    @property
    def is_complete(self) -> bool:
        return self.mastered == len(self.entries)

    @property
    def filled(self) -> int:
        """Percent of the added chapters that are mastered."""
        return 100 * self.mastered // len(self.entries)

    @property
    def number(self) -> int:
        return crc32(same_source(self.lesson)[1].encode())

    @property
    def pattern(self) -> str:
        return PATTERNS[self.number % len(PATTERNS)]

    @property
    def colours(self) -> str:
        return COLOURS[self.number // len(PATTERNS) % len(COLOURS)]


@dataclass(frozen=True)
class Goal:
    """The one thing to do next: check, material, mistakes, repeat, start or rest."""

    action: str
    entry: Entry | None = None
    source: Source | None = None
    due: datetime | None = None


def full_minute(when: datetime) -> datetime:
    """Pages show minutes. A chapter must be due at the minute they show."""
    whole = when.replace(second=0, microsecond=0)
    return whole if whole == when else whole + timedelta(minutes=1)


@dataclass
class Library:
    experience: Experience
    sources: list[Source]

    @property
    def entries(self) -> list[Entry]:
        return [entry for source in self.sources for entry in source.entries]

    @property
    def counts(self) -> dict[str, int]:
        """Books, courses and single videos."""
        counts = dict.fromkeys(Lesson.Kind.values, 0)
        for source in self.sources:
            kind = source.lesson.kind
            counts[kind] += len(source.entries) if kind == Lesson.Kind.VIDEO else 1
        return counts

    @property
    def goal(self) -> Goal | None:
        """The first rule that fits. A chapter is never due before its pause is over."""
        if not self.entries:
            return None
        waiting = [entry for entry in self.entries if entry.to_check]
        if waiting and not ai.one_call.locked():
            entry = max(waiting, key=lambda e: (e.newest.submitted, e.newest.pk))
            return Goal(entry.to_check, entry, self.source_of(entry.lesson))
        later = sorted(
            (entry for entry in self.entries if entry.due), key=lambda e: e.due
        )
        if later and later[0].due <= timezone.now():
            entry = later[0]
            action = "mistakes" if worth(entry.done.last) < STARTED else "repeat"
            return Goal(action, entry, self.source_of(entry.lesson))
        new = [entry for entry in self.entries if not entry.newest]
        if new:
            entry = min(new, key=lambda e: e.lessons[0].pk)
            return Goal("start", entry, self.source_of(entry.lesson))
        return Goal("rest", due=full_minute(later[0].due) if later else None)

    def source_of(self, lesson: Lesson) -> Source:
        return next(
            source
            for source in self.sources
            if same_source(source.lesson) == same_source(lesson)
        )


def library(user) -> Library:
    """Read the lessons and retellings of one reader, once each."""
    experience, entries, sources = Experience(), {}, {}
    lessons = {lesson.pk: lesson for lesson in user.lessons.order_by("pk")}
    for lesson in lessons.values():
        key = same_chapter(lesson)
        if key in entries:
            entries[key].lessons.append(lesson)
            continue
        entries[key] = Entry([lesson], experience.chapter(lesson))
        sources.setdefault(same_source(lesson), Source()).entries.append(entries[key])
    history = Retelling.objects.filter(lesson__in=lessons).defer("text")
    for one in history.order_by("submitted", "pk"):
        one.lesson = lessons[one.lesson_id]
        entries[same_chapter(one.lesson)].newest = one
        if one.score:
            experience.add(one)
    return Library(experience, list(reversed(sources.values())))
