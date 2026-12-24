from django.urls import path

from lessons import views

urlpatterns = [
    path("", views.Home.as_view(), name="home"),
    path("study/", views.study, name="study"),
    path("lessons/new/", views.LessonCreate.as_view(), name="lesson-new"),
    path("sources/<int:pk>/", views.source, name="source"),
    path("lessons/<int:pk>/", views.LessonDetail.as_view(), name="lesson"),
    path("lessons/<int:pk>/edit/", views.LessonUpdate.as_view(), name="lesson-edit"),
    path(
        "lessons/<int:pk>/delete/", views.LessonDelete.as_view(), name="lesson-delete"
    ),
    path("lessons/<int:pk>/retell/", views.retell, name="retell"),
    path("retellings/<int:pk>/", views.retelling, name="retelling"),
    path(
        "retellings/<int:pk>/delete/",
        views.RetellingDelete.as_view(),
        name="retelling-delete",
    ),
    path("delete/", views.cleanup, name="cleanup"),
    path("pages/<int:pk>/", views.page_image, name="page"),
    path("pages/<int:pk>/delete/", views.PageDelete.as_view(), name="page-delete"),
]
