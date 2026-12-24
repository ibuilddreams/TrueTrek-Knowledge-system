from django.urls import path

from .views import (
    AdminStudentOnboardingDetailView,
    AdminStudentOnboardingListView,
    AdminStudentOnboardingSummaryView,
    DiditWebhookView,
    MyStudentDiditSessionView,
    MyStudentDiditStatusView,
    MyStudentDocumentDetailView,
    MyStudentDocumentListCreateView,
    MyStudentGuardianDetailView,
    MyStudentGuardianListCreateView,
    MyStudentIdentityVerifyView,
    MyStudentOnboardingView,
    StudentOnboardingAccessView,
    StudentOnboardingOptionsView,
    StudentOnboardingSubmitView,
)

urlpatterns = [
    path("status/", StudentOnboardingAccessView.as_view(), name="student-onboarding-status"),
    path(
        "options/",
        StudentOnboardingOptionsView.as_view(),
        name="student-onboarding-options",
    ),
    path("me/", MyStudentOnboardingView.as_view(), name="student-onboarding-me"),
    path("me/submit/", StudentOnboardingSubmitView.as_view(), name="student-onboarding-submit"),
    path(
        "me/verify-identity/",
        MyStudentIdentityVerifyView.as_view(),
        name="student-onboarding-verify-identity",
    ),
    path(
        "me/didit/session/",
        MyStudentDiditSessionView.as_view(),
        name="student-onboarding-didit-session",
    ),
    path(
        "me/didit/status/",
        MyStudentDiditStatusView.as_view(),
        name="student-onboarding-didit-status",
    ),
    path(
        "didit/webhook/",
        DiditWebhookView.as_view(),
        name="student-onboarding-didit-webhook",
    ),
    path(
        "me/guardians/",
        MyStudentGuardianListCreateView.as_view(),
        name="student-onboarding-guardians",
    ),
    path(
        "me/guardians/<int:pk>/",
        MyStudentGuardianDetailView.as_view(),
        name="student-onboarding-guardian-detail",
    ),
    path(
        "me/documents/",
        MyStudentDocumentListCreateView.as_view(),
        name="student-onboarding-documents",
    ),
    path(
        "me/documents/<int:pk>/",
        MyStudentDocumentDetailView.as_view(),
        name="student-onboarding-document-detail",
    ),
    path("admin/", AdminStudentOnboardingListView.as_view(), name="student-onboarding-admin-list"),
    path(
        "admin/summary/",
        AdminStudentOnboardingSummaryView.as_view(),
        name="student-onboarding-admin-summary",
    ),
    path(
        "admin/<int:pk>/",
        AdminStudentOnboardingDetailView.as_view(),
        name="student-onboarding-admin-detail",
    ),
]
