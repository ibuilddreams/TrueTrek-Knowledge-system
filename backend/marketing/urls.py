from django.urls import path

from .views import (
    ActiveSprintView,
    ActivationCalendarView,
    AllAccessInviteView,
    AttachReferralView,
    CheckReferralView,
    CoachContactView,
    DiagnosticView,
    ReferrerCreditView,
    RefresherView,
    ImpactSnapshotView,
    MyMarketingView,
    PathwayCartView,
    SeasonalSprintListCreateView,
    SponsorCodeListCreateView,
    TrialLessonView,
    WeeklyTargetView,
)

urlpatterns = [
    path("me/", MyMarketingView.as_view(), name="marketing-me"),
    path("referral/", AttachReferralView.as_view(), name="marketing-referral-attach"),
    path("referral/check/", CheckReferralView.as_view(), name="marketing-referral-check"),
    path("cart/", PathwayCartView.as_view(), name="marketing-cart"),
    path("trial/", TrialLessonView.as_view(), name="marketing-trial"),
    path("calendar/", ActivationCalendarView.as_view(), name="marketing-calendar"),
    path("sprint/", ActiveSprintView.as_view(), name="marketing-active-sprint"),
    path("sponsor-codes/", SponsorCodeListCreateView.as_view(), name="marketing-sponsor-codes"),
    path("sprints/", SeasonalSprintListCreateView.as_view(), name="marketing-sprints"),
    path("impact/", ImpactSnapshotView.as_view(), name="marketing-impact"),
    path("all-access-invites/", AllAccessInviteView.as_view(), name="marketing-all-access-invites"),
    path("coach/", CoachContactView.as_view(), name="marketing-coach"),
    path("diagnostic/", DiagnosticView.as_view(), name="marketing-diagnostic"),
    path("weekly-target/", WeeklyTargetView.as_view(), name="marketing-weekly-target"),
    path("refresher/", RefresherView.as_view(), name="marketing-refresher"),
    path("referrer-credit/", ReferrerCreditView.as_view(), name="marketing-referrer-credit"),
]
