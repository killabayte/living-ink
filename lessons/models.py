import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from lessons.score import Score, score

MIN_POINTS = 3
MAX_POINTS = 12
MAX_PAGES = 10


class Lesson(models.Model):
    """A chapter of a book, a part of a course or a video that a reader studies."""

    class Kind(models.TextChoices):
        BOOK = "book", _("Book")
        COURSE = "course", _("Course")
        VIDEO = "video", _("Video")

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lessons"
    )
    # Names the form the lesson came from, so that sending it twice saves one lesson.
    token = models.UUIDField(default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=10, choices=Kind)
    source = models.CharField("title of the book, course or video", max_length=200)
    title = models.CharField("chapter or lesson", max_length=200)
    # The plain address of a YouTube video, see lessons.youtube.
    link = models.CharField(max_length=60, blank=True)
    # One point per line: none, or MIN_POINTS to MAX_POINTS different ones.
    key_points = models.TextField(blank=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "token"], name="one_lesson_per_form"
            )
        ]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("lesson", args=[self.pk])

    @property
    def points(self) -> list[str]:
        return self.key_points.splitlines()

    @property
    def can_be_retold(self) -> bool:
        """Without saved points only the AI can say what a retelling lacks."""
        return bool(settings.AI) or MIN_POINTS <= len(self.points) <= MAX_POINTS


class NotePage(models.Model):
    """A photographed page of the reader's handwritten notes."""

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="pages")
    # A JPEG made by lessons.photos, kept here so that one backup covers everything.
    image = models.BinaryField()

    class Meta:
        ordering = ["pk"]

    def __str__(self) -> str:
        return f"Page {self.pk}"

    def get_absolute_url(self) -> str:
        return reverse("page", args=[self.pk])


class Retelling(models.Model):
    """What the reader remembered of a lesson, compared with its key points."""

    class Label(models.TextChoices):
        RECALLED = "recalled", _("Recalled")
        PARTIAL = "partial", _("Partial")
        MISSING = "missing", _("Missing")
        CONTRADICTED = "contradicted", _("Contradicted")

    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="retellings"
    )
    # Made from the form and the text, so that sending both again saves nothing new.
    token = models.UUIDField(editable=False)
    text = models.TextField()
    submitted = models.DateTimeField(auto_now_add=True)
    # The key points at that moment: [{"text": "...", "label": ""}, ...]
    # Empty until the AI wrote them for the first retelling, see lessons.ai.
    points = models.JSONField()
    # What the AI said about the author's meaning, see lessons.ai. It never counts
    # for the score.
    understanding = models.JSONField(null=True)

    class Meta:
        ordering = ["-submitted", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["lesson", "token"], name="one_retelling_per_form_and_text"
            )
        ]

    def __str__(self) -> str:
        return f"Retelling {self.pk}"

    def get_absolute_url(self) -> str:
        return reverse("retelling", args=[self.pk])

    @property
    def point_texts(self) -> tuple[str, ...]:
        return tuple(point["text"] for point in self.points)

    @property
    def score(self) -> Score | None:
        return score(self.points)

    @property
    def current_understanding(self) -> dict | None:
        """Show a judgement only for the source, part and video the AI was asked about."""
        view, lesson = self.understanding or {}, self.lesson
        about = view.get("source"), view.get("part"), view.get("link", "")
        same = about == (lesson.source, lesson.title, lesson.link)
        return view if same and view.get("kind", lesson.kind) == lesson.kind else None

    @property
    def is_checked(self) -> bool:
        """Every point has a label and the AI has judged the current source and part."""
        knowledge = (self.current_understanding or {}).get("knowledge", "not")
        return bool(self.score) and knowledge != "not"
