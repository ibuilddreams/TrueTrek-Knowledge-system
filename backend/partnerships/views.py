from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from common.pagination import Pagination
from common.response import success_response
from users.permissions import IsAdmin
from users.views import PUBLIC_AUTH_AUTHENTICATION_CLASSES

from .models import LicensingBriefingRequest
from .serializers import (
    LicensingBriefingRequestCreateSerializer,
    LicensingBriefingRequestSerializer,
)
from .services import record_briefing_request
from .throttling import LicensingBriefingThrottle


class LicensingBriefingCreateView(APIView):
    """The briefing request sent from the bottom of `/partnerships`.

    `AllowAny`, because the people who send this have no account here and
    never will — a signup in front of a sales enquiry would lose every one of
    them. `authentication_classes` is cleared for the reason `users`' four
    public endpoints and `advisor`'s inquiry endpoint clear theirs: a
    developer signed into `/admin/` carries a `sessionid`, `apiClient` sends
    cookies cross-origin, and DRF would otherwise authenticate this anonymous
    POST as that admin and enforce CSRF on it, which fails from the SPA's
    origin.

    The throttle is the abuse guard standing in for authentication.
    """

    permission_classes = [AllowAny]
    authentication_classes = PUBLIC_AUTH_AUTHENTICATION_CLASSES
    throttle_classes = [LicensingBriefingThrottle]
    throttle_scope = "licensing-briefing"
    serializer_class = LicensingBriefingRequestCreateSerializer  # schema only

    def post(self, request):
        serializer = LicensingBriefingRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record_briefing_request(**serializer.validated_data)
        # Deliberately nothing about the row comes back. The sender is
        # anonymous, there is no page for them to open, and an id would be a
        # handle on somebody else's enquiry if it were ever echoed back.
        return success_response(
            None,
            message="Thanks — your request is with our partnerships team.",
            status_code=201,
        )


class AdminLicensingBriefingListView(generics.ListAPIView):
    """The enquiries, for an admin. Read-only: the reply is an email somebody
    writes, and a status workflow nobody asked for would be a queue nobody
    works — `status` is moved in Django admin."""

    permission_classes = [IsAdmin]
    pagination_class = Pagination
    serializer_class = LicensingBriefingRequestSerializer

    def get_queryset(self):
        queryset = LicensingBriefingRequest.objects.all()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter.strip().upper())
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return success_response(
            self.paginator.get_paginated_response(serializer.data).data,
            message="Licensing requests fetched successfully",
        )
