from django.urls import path

from .views import (
    LessonCompleteView,
    LessonDetailView,
    LessonListCreateView,
    LessonOrderView,
    LessonVideoWatchedView,
)

urlpatterns = [
    path("", LessonListCreateView.as_view(), name="lesson-list-create"),
    path("<int:pk>/", LessonDetailView.as_view(), name="lesson-detail"),
    path("order/<int:module_id>/", LessonOrderView.as_view(), name="lesson-order"),
    path("<int:pk>/complete/", LessonCompleteView.as_view(), name="lesson-complete"),
    # Reported by the player a few seconds before the video ends, which is
    # what opens the next lesson (progress.services.lesson_lock_map).
    path(
        "<int:pk>/watched/",
        LessonVideoWatchedView.as_view(),
        name="lesson-video-watched",
    ),
]
