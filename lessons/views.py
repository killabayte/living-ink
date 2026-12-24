from itertools import pairwise

from django.conf import settings
from django.db import transaction
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.datastructures import MultiValueDict
from django.utils.translation import gettext as _
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    TemplateView,
    UpdateView,
)

from lessons import ai
from lessons.cleanup import Choice, source_key
from lessons.experience import reward
from lessons.forms import (
    Changed,
    EditLessonForm,
    LabelForm,
    NewLessonForm,
    PageForm,
    RetellingForm,
)
from lessons.library import library
from lessons.models import MAX_PAGES, Lesson, NotePage, Retelling


class OwnLessons:
    """Another reader's lesson is not found, exactly like one that does not exist."""

    def get_queryset(self):
        return Lesson.objects.filter(owner=self.request.user)


class Home(TemplateView):
    """The shelf, the level and one goal."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        shelf = library(self.request.user)
        context = {"library": shelf, "reward": shelf.experience}
        return super().get_context_data(**context | kwargs)


def study(request):
    """The reader at the desk with the things collected so far."""
    context = {"reward": library(request.user).experience, "study": True}
    return render(request, "lessons/study.html", context)


def source(request, pk):
    """All chapters of the book, course or channel that this lesson belongs to."""
    lesson = get_object_or_404(Lesson, pk=pk, owner=request.user)
    found = library(request.user).source_of(lesson)
    context = {"source": found, "key": source_key(lesson)}
    return render(request, "lessons/source.html", context)


class LessonDetail(OwnLessons, DetailView):
    def get_context_data(self, **kwargs):
        pages = self.object.pages.defer("image")
        retellings = list(self.object.retellings.defer("text"))
        for newer, older in pairwise(retellings):
            both = newer.points and older.points
            newer.has_other_points = both and newer.point_texts != older.point_texts
        context = {
            "pages": pages,
            "full": len(pages) >= MAX_PAGES,
            "form": PageForm(),
            "retellings": retellings,
            "can_ask": settings.AI and pages,
        }
        return super().get_context_data(**context | kwargs)

    def post(self, request, *args, **kwargs):
        """Add a photographed page, or let the AI read all of them."""
        self.object = self.get_object()
        if "ai" in request.POST:
            return self.read_notes()
        form = PageForm(request.POST, request.FILES)
        if form.is_valid() and form.add_to(self.object):
            return HttpResponseRedirect(self.object.get_absolute_url())
        return self.render_to_response(self.get_context_data(form=form))

    def read_notes(self):
        """Show the edit page with the AI's key points in it. Nothing is saved."""
        lesson = self.object
        photos = [bytes(page.image) for page in lesson.pages.all()]
        if not settings.AI or not photos:
            return redirect(lesson)
        try:
            additions, doubts = ai.read_notes(lesson.points, photos)
        except ai.AIError as error:
            context = self.get_context_data(ai_error=error)
            return self.render_to_response(context)
        draft = {"key_points": "\n".join(lesson.points + additions)}
        context = {
            "lesson": lesson,
            "form": EditLessonForm(instance=lesson, initial=draft),
            "from_ai": True,
            "additions": additions,
            "doubts": doubts,
        }
        return render(self.request, "lessons/lesson_form.html", context)


class LessonCreate(CreateView):
    model = Lesson
    form_class = NewLessonForm

    def get_initial(self):
        """One more chapter of a source starts with its name filled in."""
        pk = self.request.GET.get("source", "")
        own = Lesson.objects.filter(owner=self.request.user)
        lesson = own.filter(pk=pk).first() if pk.isdecimal() else None
        if not lesson:
            return {}
        # The link names the channel of a video, and it can be another one.
        is_video = lesson.kind == Lesson.Kind.VIDEO
        return {"kind": lesson.kind} | ({} if is_video else {"source": lesson.source})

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


class LessonDelete(View):
    """Asks like the page for several things, which then deletes the lesson."""

    def get(self, request, pk):
        choice = Choice(request.user, MultiValueDict({"lesson": [str(pk)]}))
        if not choice:
            raise Http404
        # The page shows the lesson that the mark was made from, not a second reading.
        context = {"choice": choice, "lesson": choice.lessons[0]}
        return render(request, "lessons/lesson_confirm_delete.html", context)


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
    found = Retelling.objects.select_related("lesson").filter(
        lesson__owner=request.user
    )
    retelling = get_object_or_404(found, pk=pk)
    form = LabelForm(retelling, request.POST if request.method == "POST" else None)
    ai_error = None
    if form.is_valid():
        form.save()
        try:
            if settings.AI and "ai" in request.POST and not retelling.is_checked:
                ai.check_retelling(retelling)
            return redirect(retelling)
        except ai.AIError as error:
            ai_error = error
            retelling = get_object_or_404(found, pk=pk)
            form = LabelForm(retelling)  # with the labels that were just saved
    context = {
        "can_ask": settings.AI and not retelling.is_checked,
        "ai_error": ai_error,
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


def cleanup(request):
    """Tick what is not needed, see all of it once more, then delete it."""
    if request.method != "POST":
        choice = Choice(request.user, request.GET)
        return render(request, "lessons/cleanup.html", {"choice": choice})
    mark = request.POST.get("confirm")
    with transaction.atomic():
        choice = Choice(request.user, request.POST)
        if choice and mark == choice.mark:
            choice.delete()
            return redirect("home")
    context = {"choice": choice, "nothing": not choice, "changed": mark is not None}
    page = "lessons/cleanup_confirm.html" if choice else "lessons/cleanup.html"
    return render(request, page, context)
