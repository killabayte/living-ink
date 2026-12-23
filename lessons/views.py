from itertools import pairwise

from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from lessons import astra
from lessons.forms import (
    Changed,
    EditLessonForm,
    LabelForm,
    NewLessonForm,
    PageForm,
    RetellingForm,
)
from lessons.ink import reward
from lessons.models import MAX_PAGES, Lesson, NotePage, Retelling


class OwnLessons:
    """Another reader's lesson is not found, exactly like one that does not exist."""

    def get_queryset(self):
        return Lesson.objects.filter(owner=self.request.user)


class LessonList(OwnLessons, ListView):
    template_name = "home.html"


def point_texts(retelling: Retelling) -> set[str]:
    return {point["text"] for point in retelling.points}


class LessonDetail(OwnLessons, DetailView):
    def get_context_data(self, **kwargs):
        pages = self.object.pages.defer("image")
        retellings = list(self.object.retellings.defer("text"))
        for newer, older in pairwise(retellings):
            newer.has_other_points = point_texts(newer) != point_texts(older)
        context = {
            "pages": pages,
            "full": len(pages) >= MAX_PAGES,
            "form": PageForm(),
            "retellings": retellings,
            "can_ask": settings.CODEX and pages,
        }
        return super().get_context_data(**context | kwargs)

    def post(self, request, *args, **kwargs):
        """Add a photographed page, or let Astra read all of them."""
        self.object = self.get_object()
        if "astra" in request.POST:
            return self.read_notes()
        form = PageForm(request.POST, request.FILES)
        if form.is_valid() and form.add_to(self.object):
            return HttpResponseRedirect(self.object.get_absolute_url())
        return self.render_to_response(self.get_context_data(form=form))

    def read_notes(self):
        """Show the edit page with Astra's key points in it. Nothing is saved."""
        lesson = self.object
        photos = [bytes(page.image) for page in lesson.pages.all()]
        if not settings.CODEX or not photos:
            return redirect(lesson)
        try:
            additions, doubts = astra.read_notes(lesson.points, photos)
        except astra.AstraError as error:
            context = self.get_context_data(astra_error=error)
            return self.render_to_response(context)
        draft = {"key_points": "\n".join(lesson.points + additions)}
        context = {
            "lesson": lesson,
            "form": EditLessonForm(instance=lesson, initial=draft),
            "from_astra": True,
            "additions": additions,
            "doubts": doubts,
        }
        return render(self.request, "lessons/lesson_form.html", context)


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
                _(
                    "This form has already saved a lesson. Nothing was changed. "
                    "Open the saved lesson from the home page and choose Edit."
                ),
            )
            return self.form_invalid(form)
        return HttpResponseRedirect(lesson.get_absolute_url())


class LessonUpdate(OwnLessons, UpdateView):
    form_class = EditLessonForm

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except Changed:
            form.add_error(
                None,
                _(
                    "This lesson was changed after you opened this page. Nothing was "
                    "saved. Your text is still here. Copy what you need, open the "
                    "lesson in another tab and edit it there."
                ),
            )
            return self.form_invalid(form)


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


def retell(request, pk):
    """The writing page. It must not show notes, key points or earlier retellings."""
    lesson = get_object_or_404(Lesson, pk=pk, owner=request.user)
    if request.method != "POST":
        if not lesson.can_be_retold:
            return redirect(lesson)
        form = RetellingForm()
        return render(request, "lessons/retell.html", {"lesson": lesson, "form": form})

    form = RetellingForm(request.POST)
    saved = form.save_for(lesson) if form.is_valid() else None
    # The page's script asks for JSON and keeps the text until it gets this answer.
    if request.get_preferred_type(["text/html", "application/json"]) != "text/html":
        if saved:
            return JsonResponse({"saved": saved.get_absolute_url()})
        reasons = [reason for reasons in form.errors.values() for reason in reasons]
        return JsonResponse({"refused": " ".join(reasons)}, status=400)
    if saved:
        return redirect(saved)
    return render(request, "lessons/retell.html", {"lesson": lesson, "form": form})


def retelling(request, pk):
    """Label the key points and read the result."""
    retelling = get_object_or_404(
        Retelling.objects.select_related("lesson"), pk=pk, lesson__owner=request.user
    )
    form = LabelForm(retelling, request.POST if request.method == "POST" else None)
    astra_error = None
    if form.is_valid():
        form.save()
        try:
            if settings.CODEX and "astra" in request.POST and not retelling.is_checked:
                astra.check_retelling(retelling)
            return redirect(retelling)
        except astra.AstraError as error:
            astra_error = error
            form = LabelForm(retelling)  # with the labels that were just saved
    context = {
        "can_ask": settings.CODEX and not retelling.is_checked,
        "astra_error": astra_error,
        "retelling": retelling,
        "reward": reward(retelling) if retelling.score else None,
        "lesson": retelling.lesson,
        "pages": retelling.lesson.pages.defer("image"),
        "form": form,
    }
    return render(request, "lessons/retelling.html", context)


class RetellingDelete(DeleteView):
    def get_queryset(self):
        return Retelling.objects.filter(lesson__owner=self.request.user).defer("text")

    def get_success_url(self):
        return self.object.lesson.get_absolute_url()
