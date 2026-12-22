from django.urls import path

from lessons import views

urlpatterns = [
    path("", views.LessonList.as_view(), name="home"),
    path("lessons/new/", views.LessonCreate.as_view(), name="lesson-new"),
    path("lessons/<int:pk>/", views.LessonDetail.as_view(), name="lesson"),
    path("lessons/<int:pk>/edit/", views.LessonUpdate.as_view(), name="lesson-edit"),
    path(
        "lessons/<int:pk>/delete/", views.LessonDelete.as_view(), name="lesson-delete"
    ),
    path("pages/<int:pk>/", views.page_image, name="page"),
    path("pages/<int:pk>/delete/", views.PageDelete.as_view(), name="page-delete"),
]
