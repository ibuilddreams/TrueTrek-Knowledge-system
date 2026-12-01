from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from common.response import error_response, success_response

from . import meetings as meeting_services
from .exceptions import (
    AdvisorVideoNotConfiguredError,
    MeetingAccessDeniedError,
    MeetingNotBookableError,
    MeetingNotJoinableError,
    MeetingTransitionError,
)
from .permissions import IsActiveAdvisor
from .serializers import (
    AdvisorChatRequestSerializer,
    AdvisorMeetingSerializer,
    AdvisorSummarySerializer,
    AvailabilityWindowSerializer,
    AvailabilityWriteSerializer,
    MeetingCancelSerializer,
    MeetingCreateSerializer,
    MeetingRespondSerializer,
)
from .services import AdvisorReplyError, get_advisor_reply
from .throttling import AdvisorChatThrottle


class AdvisorChatView(APIView):
    """Single Gemini-backed chat endpoint shared by every advisor-persona feature
    on the frontend: the homepage's public floating Concierge chat and inline
    consultation board (frontend/src/components/features/home/Home.jsx), the
    student portal's War Room (WarRoomTab.jsx), the teacher dashboard's AI class
    report (DashboardTab.jsx), the (currently disabled) store advisor
    (StoreAdvisorSuite.jsx), and the two AI advisors in the portal's "Ask an
    advisor" picker. All of them build their own persona/system prompt
    client-side and send it verbatim as `systemPrompt` — this view keeps that
    exact contract (scenario, systemPrompt, advisorName).

    AllowAny because the homepage widget is used by anonymous visitors; the
    scoped throttle below is the abuse guard in place of authentication."""

    permission_classes = [AllowAny]
    throttle_classes = [AdvisorChatThrottle]
    throttle_scope = "advisor-chat"

    def post(self, request, *args, **kwargs):
        serializer = AdvisorChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            reply = get_advisor_reply(**serializer.validated_data)
        except AdvisorReplyError as exc:
            return error_response(message=str(exc), status_code=502)

        return success_response(reply, message="Advisor reply generated successfully")


# ---------------------------------------------------------------------------
# Picking an advisor
# ---------------------------------------------------------------------------


class AdvisorRosterView(APIView):
    """The human half of the picker.

    The AI advisors are not here: they are frontend personas with no server
    state (see `data/advisors.js`), answered by `AdvisorChatView`. Mixing
    them into this list would invent rows that no database table backs.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        advisors = meeting_services.human_advisors()
        data = AdvisorSummarySerializer(advisors, many=True, context={"request": request}).data
        return success_response(data, message="Advisors fetched successfully")


class AdvisorSlotsView(APIView):
    """Bookable slots for one advisor."""

    permission_classes = [IsAuthenticated]

    def get(self, request, advisor_id, *args, **kwargs):
        advisor = meeting_services.get_advisor(advisor_id)
        if advisor is None:
            return error_response(message="This advisor could not be found.", status_code=404)

        try:
            days = int(request.query_params.get("days", meeting_services.BOOKING_HORIZON_DAYS))
        except (TypeError, ValueError):
            days = meeting_services.BOOKING_HORIZON_DAYS
        days = max(1, min(days, meeting_services.BOOKING_HORIZON_DAYS))

        slots = meeting_services.available_slots(advisor, days=days)
        return success_response(
            {"slot_minutes": meeting_services.SLOT_MINUTES, "slots": slots},
            message="Advisor availability fetched successfully",
        )


# ---------------------------------------------------------------------------
# Meetings
# ---------------------------------------------------------------------------


class AdvisorMeetingListCreateView(APIView):
    """Every meeting the caller is a party to, and the way to ask for one.

    One endpoint for both portals: `visible_meetings` scopes by identity, so
    a student sees their bookings and an advisor sees their diary without
    either needing a role check here.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        queryset = meeting_services.visible_meetings(request.user)
        data = AdvisorMeetingSerializer(queryset, many=True, context={"request": request}).data
        return success_response(data, message="Meetings fetched successfully")

    def post(self, request, *args, **kwargs):
        serializer = MeetingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        advisor = meeting_services.get_advisor(payload["advisor_id"])
        if advisor is None:
            return error_response(message="This advisor could not be found.", status_code=404)

        try:
            meeting = meeting_services.request_meeting(
                student=request.user,
                advisor=advisor,
                topic=payload["topic"],
                details=payload.get("details", ""),
                scheduled_at=payload["scheduled_at"],
            )
        except MeetingNotBookableError as exc:
            return error_response(message=str(exc), status_code=409)

        data = AdvisorMeetingSerializer(meeting, context={"request": request}).data
        return success_response(data, message="Meeting requested successfully", status_code=201)


class AdvisorMeetingRespondView(APIView):
    """The advisor confirms or declines a request."""

    permission_classes = [IsAuthenticated, IsActiveAdvisor]

    def post(self, request, pk, *args, **kwargs):
        serializer = MeetingRespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            meeting = meeting_services.get_meeting_for(request.user, pk)
            meeting = meeting_services.respond_to_meeting(
                meeting,
                advisor=request.user,
                accept=serializer.validated_data["accept"],
                note=serializer.validated_data.get("note", ""),
            )
        except MeetingAccessDeniedError as exc:
            return error_response(message=str(exc), status_code=404)
        except MeetingTransitionError as exc:
            return error_response(message=str(exc), status_code=409)

        data = AdvisorMeetingSerializer(meeting, context={"request": request}).data
        return success_response(data, message="Response recorded successfully")


class AdvisorMeetingCancelView(APIView):
    """Either party calls the meeting off."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk, *args, **kwargs):
        serializer = MeetingCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            meeting = meeting_services.get_meeting_for(request.user, pk)
            meeting = meeting_services.cancel_meeting(
                meeting, user=request.user, reason=serializer.validated_data.get("reason", "")
            )
        except MeetingAccessDeniedError as exc:
            return error_response(message=str(exc), status_code=404)
        except MeetingTransitionError as exc:
            return error_response(message=str(exc), status_code=409)

        data = AdvisorMeetingSerializer(meeting, context={"request": request}).data
        return success_response(data, message="Meeting cancelled successfully")


class AdvisorMeetingRoomView(APIView):
    """Mints the Agora credentials for one person entering one meeting.

    A POST rather than a GET because it is not a read: it records the
    arrival and hands out a signed credential. The gate lives in
    `meetings._assert_room_open`, never here.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk, *args, **kwargs):
        try:
            meeting = meeting_services.get_meeting_for(request.user, pk)
            credentials = meeting_services.issue_meeting_credentials(
                meeting=meeting, user=request.user
            )
        except MeetingAccessDeniedError as exc:
            return error_response(message=str(exc), status_code=404)
        except MeetingNotJoinableError as exc:
            return error_response(message=str(exc), status_code=409)
        except AdvisorVideoNotConfiguredError as exc:
            return error_response(message=str(exc), status_code=503)

        return success_response(credentials, message="Meeting room opened successfully")


# ---------------------------------------------------------------------------
# The advisor's own availability
# ---------------------------------------------------------------------------


class AdvisorAvailabilityView(APIView):
    """An advisor reads and replaces their own weekly pattern.

    Scoped to `request.user` with no id in the URL, so there is no shape of
    request that edits somebody else's calendar.
    """

    permission_classes = [IsAuthenticated, IsActiveAdvisor]

    def get(self, request, *args, **kwargs):
        windows = meeting_services.availability_for(request.user)
        return success_response(
            {
                "slot_minutes": meeting_services.SLOT_MINUTES,
                "windows": AvailabilityWindowSerializer(windows, many=True).data,
            },
            message="Availability fetched successfully",
        )

    def put(self, request, *args, **kwargs):
        serializer = AvailabilityWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        meeting_services.set_availability(request.user, serializer.validated_data["windows"])
        windows = meeting_services.availability_for(request.user)
        return success_response(
            {
                "slot_minutes": meeting_services.SLOT_MINUTES,
                "windows": AvailabilityWindowSerializer(windows, many=True).data,
            },
            message="Availability saved successfully",
        )
