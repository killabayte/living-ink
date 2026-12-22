from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from lessons.forms import LessonForm, NewLessonForm
from lessons.models import Lesson


class OwnLessons:
    """Another reader's lesson is not found, exactly like one that does not exist."""

    def get_queryset(self):
        return Lesson.objects.filter(owner=self.request.user)


class LessonList(OwnLessons, ListView):
    template_name = "home.html"


class LessonDetail(OwnLessons, DetailView):
    pass


class LessonCreate(CreateView):
    model = Lesson
    form_class = NewLessonForm

    def form_valid(self, form):
        values = dict(form.cleaned_data)
        lesson, created = Lesson.objects.get_or_create(
            owner=self.request.user, token=values.pop("token"), defaults=values
        )
        if not created and any(
            getattr(lesson, field) != value for field, value in values.items()
        ):
            form.add_error(
                None,
                "This form has already saved a lesson. Nothing was changed. "
                "Open the saved lesson from the home page and choose Edit.",
            )
            return self.form_invalid(form)
        return HttpResponseRedirect(lesson.get_absolute_url())


class LessonUpdate(OwnLessons, UpdateView):
    form_class = LessonForm


class LessonDelete(OwnLessons, DeleteView):
    success_url = reverse_lazy("home")
