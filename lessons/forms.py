import uuid

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from lessons import photos
from lessons.models import MAX_PAGES, MAX_POINTS, MIN_POINTS, Lesson


class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ["kind", "source", "title", "key_points"]
        help_texts = {
            "key_points": f"What matters most in your notes, in your own words. "
            f"One point per line, {MIN_POINTS} to {MAX_POINTS} points. "
            f"You can leave this empty and come back later."
        }

    def clean_key_points(self) -> str:
        lines = [line.strip() for line in self.cleaned_data["key_points"].splitlines()]
        points = [line for line in lines if line]
        if points and not MIN_POINTS <= len(points) <= MAX_POINTS:
            raise ValidationError(
                f"Write {MIN_POINTS} to {MAX_POINTS} key points, one per line, "
                f"or none for now. You have {len(points)}."
            )
        seen = set()
        for point in points:
            if point.casefold() in seen:
                raise ValidationError(f"This key point is there twice: {point}")
            seen.add(point.casefold())
        return "\n".join(points)


class NewLessonForm(LessonForm):
    token = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)


class PageForm(forms.Form):
    photo = forms.FileField()

    def clean_photo(self) -> bytes:
        if len(self.files) != 1 or len(self.files.getlist("photo")) != 1:
            raise ValidationError("Choose only one photo at a time.")
        return photos.fresh_jpeg(self.cleaned_data["photo"])

    def add_to(self, lesson: Lesson) -> bool:
        """Save the page. False: the lesson is full."""
        with transaction.atomic():
            if lesson.pages.count() < MAX_PAGES:
                lesson.pages.create(image=self.cleaned_data["photo"])
                return True
        return False
