from django.urls import path

from .views import (
    AdminAdvisorOnboardingDetailView,
    AdminAdvisorOnboardingListView,
    AdminAdvisorOnboardingSummaryView,
    AdvisorOnboardingAccessView,
    AdvisorOnboardingStartView,
    AdvisorOnboardingSubmitView,
    AdvisoryCategoryListView,
    MyAdvisorCredentialDetailView,
    MyAdvisorCredentialListCreateView,
    MyAdvisorOnboardingView,
    MyAdvisorPracticeDetailView,
    MyAdvisorPracticeListCreateView,
)

urlpatterns = [
    path("status/", AdvisorOnboardingAccessView.as_view(), name="advisor-onboarding-status"),
    path(
        "categories/",
        AdvisoryCategoryListView.as_view(),
        name="advisor-onboarding-categories",
    ),
    path("me/", MyAdvisorOnboardingView.as_view(), name="advisor-onboarding-me"),
    # The Faculty Portal's door in, for a teacher who is already here. The
    # signup form's equivalent is `users.SignupSerializer`, which creates the
    # row itself — these are the only two ways an application begins.
    path(
        "me/start/",
        AdvisorOnboardingStartView.as_view(),
        name="advisor-onboarding-start",
    ),
    path("me/submit/", AdvisorOnboardingSubmitView.as_view(), name="advisor-onboarding-submit"),
    path(
        "me/practice/",
        MyAdvisorPracticeListCreateView.as_view(),
        name="advisor-onboarding-practice",
    ),
    path(
        "me/practice/<int:pk>/",
        MyAdvisorPracticeDetailView.as_view(),
        name="advisor-onboarding-practice-detail",
    ),
    path(
        "me/credentials/",
        MyAdvisorCredentialListCreateView.as_view(),
        name="advisor-onboarding-credentials",
    ),
    path(
        "me/credentials/<int:pk>/",
        MyAdvisorCredentialDetailView.as_view(),
        name="advisor-onboarding-credential-detail",
    ),
    path("admin/", AdminAdvisorOnboardingListView.as_view(), name="advisor-onboarding-admin-list"),
    path(
        "admin/summary/",
        AdminAdvisorOnboardingSummaryView.as_view(),
        name="advisor-onboarding-admin-summary",
    ),
    path(
        "admin/<int:pk>/",
        AdminAdvisorOnboardingDetailView.as_view(),
        name="advisor-onboarding-admin-detail",
    ),
]
