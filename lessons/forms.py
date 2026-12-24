import hashlib
import json
import uuid

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import format_lazy
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from lessons import photos, youtube
from lessons.models import MAX_PAGES, MAX_POINTS, MIN_POINTS, Lesson, Retelling


class Changed(Exception):
    """The lesson was changed after the reader opened the page."""


def fingerprint(values) -> str:
    """Tells an old page from a current one without repeating the values in it."""
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


NAMES = ("kind", "source", "title")


class LessonForm(forms.ModelForm):
    use_required_attribute = False  # a link can stand in for the names
    # Longer than the plain address that is saved.
    link = forms.CharField(
        required=False,
        max_length=2000,
        label=gettext_lazy("YouTube link (optional)"),
        help_text=gettext_lazy(
            "Paste the link and select Save. Living Ink can fill in the channel name and video title from YouTube."
        ),
        widget=forms.TextInput(attrs={"inputmode": "url"}),
    )

    class Meta:
        model = Lesson
        fields = ["link", "kind", "source", "title", "key_points"]
        labels = {
            "kind": gettext_lazy("Source type"),
            "source": gettext_lazy(
                "Author and title of the book or course, or channel name"
            ),
            "title": gettext_lazy("Chapter, lesson or video title"),
            "key_points": gettext_lazy("Key points"),
        }
        error_messages = {
            name: {
                "max_length": gettext_lazy(
                    "Use at most %(limit_value)d characters. You have %(show_value)d."
                )
            }
            for name in ("source", "title")
        }
        help_texts = {
            "key_points": format_lazy(
                gettext_lazy(
                    "One point per line, {least} to {most} points. You can leave this empty."
                ),
                least=MIN_POINTS,
                most=MAX_POINTS,
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound and "key_points" not in self.data:
            # The page did not show them, so it must not clear them either.
            self.fields.pop("key_points", None)
        for name in NAMES:
            self.fields[name].required = False

    def clean_link(self) -> str:
        text = self.cleaned_data["link"]
        link = youtube.plain_link(text) if text else ""
        if link is None:
            raise ValidationError(_("This is not a link to a YouTube video."))
        return link

    def clean(self) -> dict:
        """A video names itself. Without a link the reader has to do it."""
        data = super().clean()
        if data.get("link"):
            data["kind"] = data.get("kind") or Lesson.Kind.VIDEO
            if not (data.get("source") and data.get("title")):
                channel, title = youtube.names(data["link"]) or ("", "")
                data["source"] = data.get("source") or channel[:200]
                data["title"] = data.get("title") or title[:200]
        for name in NAMES:
            if not data.get(name) and name not in self.errors:
                self.add_error(name, self.fields[name].error_messages["required"])
        return data

    def clean_key_points(self) -> str:
        lines = [line.strip() for line in self.cleaned_data["key_points"].splitlines()]
        points = [line for line in lines if line]
        if points and not MIN_POINTS <= len(points) <= MAX_POINTS:
            raise ValidationError(
                _(
                    "Write {least} to {most} key points, one per line, or none for "
                    "now. You have {count}."
                ).format(least=MIN_POINTS, most=MAX_POINTS, count=len(points))
            )
        seen = set()
        for point in points:
            if point.casefold() in seen:
                raise ValidationError(
                    _("This key point appears more than once: {point}").format(
                        point=point
                    )
                )
            seen.add(point.casefold())
        return "\n".join(points)


class NewLessonForm(LessonForm):
    token = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)


class EditLessonForm(LessonForm):
    seen = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.old = {name: getattr(self.instance, name) for name in self.Meta.fields}
        self.initial["seen"] = fingerprint(self.old)

    def save(self) -> Lesson:
        names = [name for name in self.Meta.fields if name in self.fields]
        new = {name: self.cleaned_data[name] for name in names}
        if new == {name: self.old[name] for name in names}:
            return self.instance  # nothing new, or the same form sent twice
        same = Lesson.objects.filter(pk=self.instance.pk, **self.old)
        if self.cleaned_data["seen"] != fingerprint(self.old) or not same.update(**new):
            raise Changed
        return self.instance


class PageForm(forms.Form):
    photo = forms.FileField()

    def clean_photo(self) -> bytes:
        if len(self.files) != 1 or len(self.files.getlist("photo")) != 1:
            raise ValidationError(_("Choose only one photo at a time."))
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
        label=gettext_lazy("Your retelling"),
        widget=forms.Textarea(attrs={"rows": 14}),
        error_messages={
            "required": gettext_lazy("Write or dictate your retelling first.")
        },
    )

    def clean_text(self) -> str:
        text = self.cleaned_data["text"].replace("\r\n", "\n")
        # A maxlength in the page would cut a long dictation without a word.
        if len(text) > self.MAX_LENGTH:
            raise ValidationError(
                _(
                    "Write up to 20,000 characters. Your text is still here. "
                    "Shorten it before submitting."
                )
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
                _(
                    "Your retelling hasn’t been saved. This lesson needs 3 to 12 key "
                    "points. Keep this page open while you add them in another tab."
                ),
            )
        return saved


class LabelForm(forms.Form):
    """One choice for each key point saved with the retelling."""

    def __init__(self, retelling: Retelling, data=None):
        super().__init__(data, label_suffix="")
        self.retelling = retelling
        # The saved labels on this page, to tell which ones the reader changes. The
        # page puts a "?" for every label the reader touches, see retelling.html.
        seen = ",".join(point["label"] for point in retelling.points)
        self.fields["seen"] = forms.CharField(
            widget=forms.HiddenInput, initial=seen, required=False
        )
        for number, point in enumerate(retelling.points):
            self.fields[f"label-{number}"] = forms.ChoiceField(
                label=point["text"],
                choices=Retelling.Label,
                initial=point["label"],
                required=False,
                widget=forms.RadioSelect,
            )

    @property
    def rows(self) -> list[dict]:
        """Each key point with its choice of labels, for the page."""
        return [
            {
                "text": point["text"],
                "label": point["label"],
                "name": Retelling.Label(point["label"]).label if point["label"] else "",
                "quote": point.get("quote", ""),
                "reason": point.get("reason", ""),
                "choices": self[f"label-{number}"],
            }
            for number, point in enumerate(self.retelling.points)
        ]

    def save(self) -> None:
        """Save only the labels that the reader changed on this page."""
        with transaction.atomic():
            self.retelling.refresh_from_db(fields=["points"])
            points = self.retelling.points
            page = zip(points, self.cleaned_data["seen"].split(","), strict=False)
            for number, (point, seen) in enumerate(page):
                # Without a field: the AI wrote the points a moment ago.
                label = self.cleaned_data.get(f"label-{number}")
                if label and label not in (seen, point["label"]):
                    # The AI's words were about another label, so they go.
                    points[number] = {"text": point["text"], "label": label}
            self.retelling.save(update_fields=["points"])
