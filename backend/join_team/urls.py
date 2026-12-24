from django.urls import path

from .views import (
    AdminTeamEnquiryListView,
    JoinTeamOptionsView,
    TeamEnquiryCreateView,
)

urlpatterns = [
    # The two routes an anonymous caller may reach.
    path("options/", JoinTeamOptionsView.as_view(), name="join-team-options"),
    path("enquiries/", TeamEnquiryCreateView.as_view(), name="join-team-enquiry-create"),
    path(
        "admin/enquiries/",
        AdminTeamEnquiryListView.as_view(),
        name="join-team-enquiry-admin-list",
    ),
]
