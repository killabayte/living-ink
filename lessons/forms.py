import uuid

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from lessons import photos
from lessons.models import MAX_PAGES, MAX_POINTS, MIN_POINTS, Lesson, Retelling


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


class RetellingForm(forms.Form):
    MAX_LENGTH = 20_000

    token = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)
    text = forms.CharField(
        label="Your retelling",
        widget=forms.Textarea(attrs={"rows": 14}),
        error_messages={"required": "Write or dictate your retelling first."},
    )

    def clean_text(self) -> str:
        text = self.cleaned_data["text"].replace("\r\n", "\n")
        # A maxlength in the page would cut a long dictation without a word.
        if len(text) > self.MAX_LENGTH:
            raise ValidationError(
                "Write up to 20,000 characters. Your text is still here. "
                "Shorten it before submitting."
            )
        return text

    def save_for(self, lesson: Lesson) -> Retelling | None:
        """Return the saved retelling, or None when the lesson lacks key points."""
        text = self.cleaned_data["text"]
        token = uuid.uuid5(self.cleaned_data["token"], text)
        with transaction.atomic():
            lesson.refresh_from_db()
            saved = lesson.retellings.filter(token=token).first()
            if saved is None and lesson.can_be_retold:
                points = [{"text": point, "label": ""} for point in lesson.points]
                saved = lesson.retellings.create(token=token, text=text, points=points)
        if saved is None:
            self.add_error(
                None,
                "Your retelling hasn’t been saved. This lesson needs 3 to 12 key "
                "points. Keep this page open while you add them in another tab.",
            )
        return saved


class LabelForm(forms.Form):
    """One choice for each key point saved with the retelling."""

    def __init__(self, retelling: Retelling, data=None):
        super().__init__(data, label_suffix="")
        self.retelling = retelling
        for number, point in enumerate(retelling.points):
            self.fields[f"label-{number}"] = forms.ChoiceField(
                label=point["text"],
                choices=Retelling.Label,
                initial=point["label"],
                required=False,
                widget=forms.RadioSelect,
            )

    def save(self) -> None:
        for number, point in enumerate(self.retelling.points):
            point["label"] = self.cleaned_data[f"label-{number}"]
        self.retelling.save(update_fields=["points"])
