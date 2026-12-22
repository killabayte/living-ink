import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse

MIN_POINTS = 3
MAX_POINTS = 12
MAX_PAGES = 10


class Lesson(models.Model):
    """A chapter of a book, a part of a course or a video that a reader studies."""

    class Kind(models.TextChoices):
        BOOK = "book", "Book"
        COURSE = "course", "Course"
        VIDEO = "video", "Video"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lessons"
    )
    # Names the form the lesson came from, so that sending it twice saves one lesson.
    token = models.UUIDField(default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=10, choices=Kind)
    source = models.CharField("title of the book, course or video", max_length=200)
    title = models.CharField("chapter or lesson", max_length=200)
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
