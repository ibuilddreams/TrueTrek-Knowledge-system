from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from common.pagination import Pagination
from common.response import success_response
from users.permissions import IsAdmin
from users.views import PUBLIC_AUTH_AUTHENTICATION_CLASSES

from .models import TeamEnquiry
from .serializers import TeamEnquiryCreateSerializer, TeamEnquirySerializer
from .services import record_team_enquiry
from .social import SOCIAL_PLATFORMS
from .throttling import JoinTeamThrottle


class JoinTeamOptionsView(APIView):
    """The two tracks and the social platforms the form offers.

    Served rather than held in the browser, the rule
    `advisor_onboarding.categories` set: the picker, the validation that
    refuses an unknown platform and the label the admin's email prints are
    three things that must not drift, and `social.py` is where they are
    written. `frontend/src/data/joinTeam.js` carries the page's own copy and
    falls back to a matching list only so the form still renders if this
    request fails — it is never the authority on what will be accepted.
    """

    permission_classes = [AllowAny]
    authentication_classes = PUBLIC_AUTH_AUTHENTICATION_CLASSES

    def get(self, request):
        return success_response(
            {
                "tracks": [
                    {"value": value, "label": label}
                    for value, label in TeamEnquiry.Track.choices
                ],
                "social_platforms": [
                    {"value": value, "label": label}
                    for value, label in SOCIAL_PLATFORMS
                ],
            },
            message="Join our team options fetched successfully",
        )


class TeamEnquiryCreateView(APIView):
    """The enquiry sent from the bottom of `/join-our-team`.

    `AllowAny`, because the whole point is that the sender has no account
    here yet — a signup in front of "I might like to teach for you" loses the
    people who were only asking. `authentication_classes` is cleared for the
    reason `users`' four public endpoints, `advisor`'s inquiry endpoint and
    `partnerships`' briefing form clear theirs: a developer signed into
    `/admin/` carries a `sessionid`, `apiClient` sends cookies cross-origin,
    and DRF would otherwise authenticate this anonymous POST as that admin
    and enforce CSRF on it, which fails from the SPA's origin.

    The throttle is the abuse guard standing in for authentication.
    """

    permission_classes = [AllowAny]
    authentication_classes = PUBLIC_AUTH_AUTHENTICATION_CLASSES
    throttle_classes = [JoinTeamThrottle]
    throttle_scope = "join-team"
    serializer_class = TeamEnquiryCreateSerializer  # schema only

    def post(self, request):
        serializer = TeamEnquiryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record_team_enquiry(**serializer.validated_data)
        # Deliberately nothing about the row comes back, exactly as
        # `partnerships.LicensingBriefingCreateView` answers: the sender is
        # anonymous, there is no page for them to open, and an id would be a
        # handle on somebody else's enquiry if it were ever echoed back.
        return success_response(
            None,
            message="Thanks — your note is with our faculty team.",
            status_code=201,
        )


class AdminTeamEnquiryListView(generics.ListAPIView):
    """The enquiries, for an admin.

    Read-only for the reason `partnerships.AdminLicensingBriefingListView` is:
    the reply is an email somebody writes, and a status workflow nobody asked
    for would be a queue nobody works. `status` is moved in Django admin.
    """

    permission_classes = [IsAdmin]
    pagination_class = Pagination
    serializer_class = TeamEnquirySerializer

    def get_queryset(self):
        queryset = TeamEnquiry.objects.all()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter.strip().upper())
        track_filter = self.request.query_params.get("track")
        if track_filter:
            queryset = queryset.filter(track=track_filter.strip().upper())
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return success_response(
            self.paginator.get_paginated_response(serializer.data).data,
            message="Team enquiries fetched successfully",
        )
