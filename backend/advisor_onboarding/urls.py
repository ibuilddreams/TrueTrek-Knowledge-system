from django.urls import path

from .views import (
    AdminAdvisorOnboardingDetailView,
    AdminAdvisorOnboardingListView,
    AdminAdvisorOnboardingSummaryView,
    AdvisorOnboardingAccessView,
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
