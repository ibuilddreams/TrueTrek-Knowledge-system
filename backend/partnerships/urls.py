from django.urls import path

from .views import AdminLicensingBriefingListView, LicensingBriefingCreateView

urlpatterns = [
    # The one route anonymous callers may reach.
    path(
        "briefings/",
        LicensingBriefingCreateView.as_view(),
        name="licensing-briefing-create",
    ),
    path(
        "admin/briefings/",
        AdminLicensingBriefingListView.as_view(),
        name="licensing-briefing-admin-list",
    ),
]
