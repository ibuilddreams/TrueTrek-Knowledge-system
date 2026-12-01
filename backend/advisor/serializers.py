from django.utils import timezone
from rest_framework import serializers

from .meetings import (
    BOOKING_HORIZON_DAYS,
    SLOT_MINUTES,
    available_slots,
    can_join_now,
    live_state,
    meeting_window,
)
from .models import AdvisorAvailability, AdvisorMeeting

# Generous but bounded — this is a single chat turn (persona system prompt +
# user query), not a document upload. Keeps a malicious/broken client from
# sending an unbounded payload straight through to the Gemini API.
MAX_SCENARIO_LENGTH = 4000
MAX_SYSTEM_PROMPT_LENGTH = 4000
MAX_ADVISOR_NAME_LENGTH = 200


class AdvisorChatRequestSerializer(serializers.Serializer):
    scenario = serializers.CharField(max_length=MAX_SCENARIO_LENGTH, trim_whitespace=True)
    systemPrompt = serializers.CharField(max_length=MAX_SYSTEM_PROMPT_LENGTH, trim_whitespace=True)
    advisorName = serializers.CharField(
        max_length=MAX_ADVISOR_NAME_LENGTH, required=False, allow_blank=True, default=""
    )

    def validate_scenario(self, value):
        if not value.strip():
            raise serializers.ValidationError("scenario must not be blank.")
        return value

    def validate_systemPrompt(self, value):
        if not value.strip():
            raise serializers.ValidationError("systemPrompt must not be blank.")
        return value


# ---------------------------------------------------------------------------
# The advisor roster
# ---------------------------------------------------------------------------


def _display_name(user):
    full = (user.get_full_name() or "").strip()
    return full or user.username or user.email


class AdvisorSummarySerializer(serializers.Serializer):
    """One human advisor, as the picker shows them.

    Read-only and deliberately thin: a name, how to recognise them and what
    they are good for. No email, no account status, nothing a student has no
    business reading about a member of staff.
    """

    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()
    headline = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    accepts_meetings = serializers.SerializerMethodField()

    def get_name(self, user):
        return _display_name(user)

    def get_headline(self, user):
        profile = getattr(user, "instructor_profile", None)
        return getattr(profile, "headline", "") or ""

    def get_skills(self, user):
        profile = getattr(user, "instructor_profile", None)
        skills = getattr(profile, "skills", None) or []
        return [str(skill) for skill in skills][:6]

    def get_avatar(self, user):
        profile = getattr(user, "profile", None)
        avatar = getattr(profile, "avatar", None)
        if not avatar:
            return None
        request = self.context.get("request")
        url = avatar.url
        return request.build_absolute_uri(url) if request else url

    def get_accepts_meetings(self, user):
        """Whether this advisor has any bookable slot at all.

        A picker that offers "Book a meeting" against somebody who has never
        set their availability sends the student to an empty calendar, so the
        card says so up front instead.
        """
        return bool(available_slots(user, days=BOOKING_HORIZON_DAYS)[:1])


# ---------------------------------------------------------------------------
# Availability
# ---------------------------------------------------------------------------


class AvailabilityWindowSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdvisorAvailability
        fields = ["id", "weekday", "start_time", "end_time", "is_active"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        start = attrs.get("start_time")
        end = attrs.get("end_time")
        if start and end and end <= start:
            raise serializers.ValidationError(
                {"end_time": "The window must end after it starts."}
            )
        return attrs


class AvailabilityWriteSerializer(serializers.Serializer):
    """The advisor's whole weekly pattern, replaced in one request.

    A list rather than per-row CRUD because the screen edits the pattern as a
    whole; see `meetings.set_availability` for why replacing beats merging.
    """

    windows = AvailabilityWindowSerializer(many=True)

    def validate_windows(self, windows):
        seen = set()
        for window in windows:
            key = (window["weekday"], window["start_time"])
            if key in seen:
                raise serializers.ValidationError(
                    "Two windows start at the same time on the same day."
                )
            seen.add(key)
        return windows


# ---------------------------------------------------------------------------
# Meetings
# ---------------------------------------------------------------------------


class MeetingParticipantSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()

    def get_name(self, user):
        return _display_name(user)


class AdvisorMeetingSerializer(serializers.ModelSerializer):
    """One meeting, as either party sees it.

    `channel_name` is **never** here. A channel is joinable by anybody
    holding a token for it, so it travels only with the token minted for one
    person at that moment — the rule `live_sessions` and `class_sessions`
    both keep, and the reason there is a separate room endpoint at all.
    """

    student = MeetingParticipantSerializer(read_only=True)
    advisor = MeetingParticipantSerializer(read_only=True)
    state = serializers.SerializerMethodField()
    ends_at = serializers.SerializerMethodField()
    opens_at = serializers.SerializerMethodField()
    can_join = serializers.SerializerMethodField()
    viewer_role = serializers.SerializerMethodField()
    cancelled_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AdvisorMeeting
        fields = [
            "id",
            "student",
            "advisor",
            "topic",
            "details",
            "scheduled_at",
            "duration_minutes",
            "status",
            "state",
            "opens_at",
            "ends_at",
            "can_join",
            "viewer_role",
            "response_note",
            "responded_at",
            "cancelled_at",
            "cancelled_by_name",
            "created_at",
        ]
        read_only_fields = fields

    def _viewer(self):
        request = self.context.get("request")
        return getattr(request, "user", None)

    def get_state(self, meeting):
        return live_state(meeting)

    def get_opens_at(self, meeting):
        return meeting_window(meeting)[0]

    def get_ends_at(self, meeting):
        return meeting_window(meeting)[2]

    def get_can_join(self, meeting):
        viewer = self._viewer()
        if viewer is None or not viewer.is_authenticated:
            return False
        return can_join_now(meeting, user=viewer)

    def get_viewer_role(self, meeting):
        viewer = self._viewer()
        if viewer is None or not viewer.is_authenticated:
            return None
        return "advisor" if viewer.pk == meeting.advisor_id else "student"

    def get_cancelled_by_name(self, meeting):
        if not meeting.cancelled_by_id:
            return None
        return _display_name(meeting.cancelled_by)


class MeetingCreateSerializer(serializers.Serializer):
    advisor_id = serializers.IntegerField()
    topic = serializers.CharField(max_length=200, trim_whitespace=True)
    details = serializers.CharField(
        max_length=2000, required=False, allow_blank=True, default="", trim_whitespace=True
    )
    scheduled_at = serializers.DateTimeField()

    def validate_topic(self, value):
        if not value.strip():
            raise serializers.ValidationError("Say what the meeting is about.")
        return value.strip()

    def validate_scheduled_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Pick a time in the future.")
        return value


class MeetingRespondSerializer(serializers.Serializer):
    accept = serializers.BooleanField()
    note = serializers.CharField(
        max_length=1000, required=False, allow_blank=True, default="", trim_whitespace=True
    )


class MeetingCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(
        max_length=1000, required=False, allow_blank=True, default="", trim_whitespace=True
    )


class SlotListSerializer(serializers.Serializer):
    """Bookable instants, plus the length they each represent.

    The duration travels with the list so the booking screen can say "30
    minutes" without hard-coding a number the server owns.
    """

    slot_minutes = serializers.IntegerField(default=SLOT_MINUTES)
    slots = serializers.ListField(child=serializers.DateTimeField())
