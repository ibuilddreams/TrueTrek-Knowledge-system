from django.urls import path

from .views import (
    ModuleDetailView,
    ModuleListCreateView,
    ModuleOrderView,
    ModuleRecapReviewedView,
    ModuleRecapView,
)

urlpatterns = [
    path("", ModuleListCreateView.as_view(), name="module-list-create"),
    path("<int:pk>/", ModuleDetailView.as_view(), name="module-detail"),
    path("order/<int:course_id>/", ModuleOrderView.as_view(), name="module-order"),
    # The module recap — every lesson summarised plus the cheat sheet — and
    # the student's "I've read it", which is what re-opens a spent quiz
    # cycle (progress.services.get_quiz_retake_gate).
    path("<int:pk>/recap/", ModuleRecapView.as_view(), name="module-recap"),
    path(
        "<int:pk>/recap/reviewed/",
        ModuleRecapReviewedView.as_view(),
        name="module-recap-reviewed",
    ),
]
