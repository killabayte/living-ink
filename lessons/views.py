from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from lessons.forms import LessonForm, NewLessonForm, PageForm
from lessons.models import MAX_PAGES, Lesson, NotePage


class OwnLessons:
    """Another reader's lesson is not found, exactly like one that does not exist."""

    def get_queryset(self):
        return Lesson.objects.filter(owner=self.request.user)


class LessonList(OwnLessons, ListView):
    template_name = "home.html"


class LessonDetail(OwnLessons, DetailView):
    def get_context_data(self, **kwargs):
        pages = self.object.pages.defer("image")
        context = {"pages": pages, "full": len(pages) >= MAX_PAGES, "form": PageForm()}
        return super().get_context_data(**context | kwargs)

    def post(self, request, *args, **kwargs):
        """Add a photographed page."""
        self.object = self.get_object()
        form = PageForm(request.POST, request.FILES)
        if form.is_valid() and form.add_to(self.object):
            return HttpResponseRedirect(self.object.get_absolute_url())
        return self.render_to_response(self.get_context_data(form=form))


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


def page_image(request, pk):
    page = get_object_or_404(NotePage, pk=pk, lesson__owner=request.user)
    return HttpResponse(
        page.image,
        content_type="image/jpeg",
        headers={"Cache-Control": "private, no-store"},
    )


class PageDelete(DeleteView):
    def get_queryset(self):
        return NotePage.objects.filter(lesson__owner=self.request.user).defer("image")

    def get_success_url(self):
        return self.object.lesson.get_absolute_url()
