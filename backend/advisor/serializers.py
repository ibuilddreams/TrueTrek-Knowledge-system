from django.utils import timezone
from rest_framework import serializers

from messaging.models import Conversation
from messaging.serializers import LastMessageSerializer, ParticipantSerializer

from .meetings import (
    BOOKING_HORIZON_DAYS,
    SLOT_MINUTES,
    available_slots,
    can_join_now,
    live_state,
    meeting_window,
)
from .models import AdvisorAvailability, AdvisorInquiry, AdvisorMeeting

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


# The three things an advisor's card shows that do not live on the account
# itself. Read in one place because two serializers now print them — the
# student's picker and the admin's roster — and a headline that said one
# thing on one screen and another on the other would be a drift nobody
# notices until a client does.


def _headline(user):
    profile = getattr(user, "instructor_profile", None)
    return getattr(profile, "headline", "") or ""


def _skills(user):
    """The advisor's category chips, capped the way the card renders them."""
    profile = getattr(user, "instructor_profile", None)
    skills = getattr(profile, "skills", None) or []
    return [str(skill) for skill in skills][:6]


def _avatar_url(user, request=None):
    profile = getattr(user, "profile", None)
    avatar = getattr(profile, "avatar", None)
    if not avatar:
        return None
    url = avatar.url
    return request.build_absolute_uri(url) if request else url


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
        return _headline(user)

    def get_skills(self, user):
        return _skills(user)

    def get_avatar(self, user):
        return _avatar_url(user, self.context.get("request"))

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


# ---------------------------------------------------------------------------
# Questions sent from the public homepage
# ---------------------------------------------------------------------------

#: A question, not a document. Long enough for somebody to explain a real
#: situation and short enough that a form cannot be used to post a payload at
#: an advisor's inbox.
MAX_QUESTION_LENGTH = 2000


class AdvisorInquiryCreateSerializer(serializers.Serializer):
    """What the homepage's advisory card sends.

    The advisor is named by **slug**, never by primary key: the homepage is a
    static page that knows the roster by the same slugs `advisor/council.py`
    holds, and an id would have to be fetched before the form could be drawn.
    The view resolves the slug against the live roster, so a slug for somebody
    who is not a bookable advisor is rejected rather than stored.

    `topic` and `advisorName` are what the card was showing when the visitor
    wrote. They are snapshotted onto the row rather than trusted as facts —
    see `AdvisorInquiry`'s docstring — which is also why neither is used to
    decide anything.
    """

    advisorSlug = serializers.SlugField(max_length=60)
    name = serializers.CharField(max_length=120, trim_whitespace=True)
    email = serializers.EmailField()
    question = serializers.CharField(max_length=MAX_QUESTION_LENGTH, trim_whitespace=True)
    kind = serializers.ChoiceField(
        choices=AdvisorInquiry.Kind.choices,
        required=False,
        default=AdvisorInquiry.Kind.QUESTION,
    )
    preferredAt = serializers.DateTimeField(required=False, allow_null=True)
    topic = serializers.CharField(
        max_length=120, required=False, allow_blank=True, trim_whitespace=True
    )
    advisorName = serializers.CharField(
        max_length=160, required=False, allow_blank=True, trim_whitespace=True
    )

    def validate_question(self, value):
        # `trim_whitespace` already stripped it; this catches the all-spaces
        # submit that would otherwise store an empty question.
        if not value.strip():
            raise serializers.ValidationError("Please write your question.")
        return value

    def validate(self, attrs):
        """A meeting request needs a time, and it has to be in the future.

        The model's own check constraint holds the first half (it is the
        shape the inbox renders from), and this is where it becomes a
        sentence the visitor can act on rather than a database error. The
        second half is only enforceable here: "in the future" depends on when
        the request arrives, which a constraint cannot know.
        """
        kind = attrs.get("kind", AdvisorInquiry.Kind.QUESTION)
        preferred_at = attrs.get("preferredAt")

        if kind == AdvisorInquiry.Kind.MEETING:
            if preferred_at is None:
                raise serializers.ValidationError(
                    {"preferredAt": "Please choose when you'd like to meet."}
                )
            if preferred_at <= timezone.now():
                raise serializers.ValidationError(
                    {"preferredAt": "Please choose a time in the future."}
                )
        else:
            # A time on a plain question is a field nothing reads, and storing
            # one would violate the model's constraint. Dropped rather than
            # rejected: the caller asked for a question and gets one.
            attrs["preferredAt"] = None

        return attrs


class AdvisorInquirySerializer(serializers.ModelSerializer):
    """One question, as the advisor reads it in their portal.

    Carries the asker's email, because answering is emailing them — this is
    the advisor's own inbox and nobody else can read it (`AdvisorInquiryView`
    filters on `request.user`).
    """

    class Meta:
        model = AdvisorInquiry
        fields = [
            "id",
            "kind",
            "preferred_at",
            "asker_name",
            "asker_email",
            "question",
            "topic",
            "advisor_name",
            "status",
            "read_at",
            "answered_at",
            "created_at",
        ]
        read_only_fields = fields


class AdvisorInquiryStatusSerializer(serializers.Serializer):
    """The advisor's own bookkeeping, and the only thing they may write.

    The question, the asker and the timestamps are a record of something
    somebody really sent; marking it read or answered is the whole of what
    this inbox supports.
    """

    status = serializers.ChoiceField(choices=AdvisorInquiry.Status.choices)


# ---------------------------------------------------------------------------
# Admin → Advisors
# ---------------------------------------------------------------------------
#
# Read-only, all of it. The admin's write surface for an advisor is the
# `is_advisor` flag on their account in Admin → Teachers; nothing on these
# screens edits a question somebody really sent or a meeting somebody is
# expecting to attend.


class AdminAdvisorReplySerializer(serializers.Serializer):
    """Body + whose name the student should see on the reply.

    `as_role` is required: the admin is not a party to the thread, so every
    send must say whether it should read as the advisor speaking or as Cool
    Nerdz admin speaking for them. The message still lands with the advisor
    as `sender` either way (see `AdminAdvisorConversationMessagesView.post`).
    """

    body = serializers.CharField(required=True, allow_blank=False, trim_whitespace=True)
    as_role = serializers.ChoiceField(choices=["admin", "advisor"])


class AdminAdvisorSerializer(serializers.Serializer):
    """One advisor, as the admin roster lists them.

    Carries what the student's picker shows (`AdvisorSummarySerializer`) plus
    the two things only an admin needs: the account's own state, and how much
    is waiting on this person. The counts are read off the annotations
    `meetings.admin_advisor_queryset` adds rather than recounted here — a
    serializer that queried per row would issue six queries per advisor.

    `accepts_meetings` is deliberately absent, although the picker has it:
    answering it runs the whole slot calculation per advisor, and
    `availability_window_count` says the same thing for a roster at a glance.

    `application_status` is the `advisor_onboarding` decision, and it answers
    **how this person reached the roster** rather than whether they belong on
    it — the flag is what puts them here and only an approval ever sets it, so
    an applicant who was rejected is not on this list at all. It is null for
    every advisor an admin appointed, invited or seeded, which is the whole
    council roster: null means "no application", never "not approved".
    """

    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    email = serializers.EmailField()
    headline = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    account_status = serializers.CharField()
    application_status = serializers.SerializerMethodField()
    application_status_display = serializers.SerializerMethodField()
    date_joined = serializers.DateTimeField()

    inquiry_count = serializers.IntegerField(read_only=True, default=0)
    new_inquiry_count = serializers.IntegerField(read_only=True, default=0)
    last_inquiry_at = serializers.DateTimeField(read_only=True, allow_null=True)
    meeting_count = serializers.IntegerField(read_only=True, default=0)
    pending_meeting_count = serializers.IntegerField(read_only=True, default=0)
    upcoming_meeting_count = serializers.IntegerField(read_only=True, default=0)
    availability_window_count = serializers.IntegerField(read_only=True, default=0)

    def get_name(self, user):
        return _display_name(user)

    def get_headline(self, user):
        return _headline(user)

    def get_skills(self, user):
        return _skills(user)

    def get_avatar(self, user):
        return _avatar_url(user, self.context.get("request"))

    def _application(self, user):
        # The reverse side of a OneToOne, so free on the queryset
        # `meetings.admin_advisor_queryset` builds, which selects it.
        return getattr(user, "advisor_onboarding", None)

    def get_application_status(self, user):
        application = self._application(user)
        return application.status if application else None

    def get_application_status_display(self, user):
        application = self._application(user)
        return application.get_status_display() if application else None


class AdminMeetingParticipantSerializer(MeetingParticipantSerializer):
    """The other party, as an admin reads them.

    Adds the address the picker's version withholds: a student's email is
    something an admin already reads on every other screen in their portal,
    and it is how they reach somebody about a meeting that went wrong.
    """

    email = serializers.EmailField()


class AdminAdvisorMeetingSerializer(serializers.ModelSerializer):
    """One meeting on one advisor's calendar, for an admin.

    Shaped like `AdvisorMeetingSerializer` so one set of labels serves both,
    minus the two fields that only mean something to a participant:
    `can_join` (an admin is not a party and will never be let in) and
    `viewer_role` (neither side). `channel_name` is absent here for the same
    reason it is absent there — a channel is joinable by anybody holding a
    token for it, and an admin has no business holding one.
    """

    student = AdminMeetingParticipantSerializer(read_only=True)
    state = serializers.SerializerMethodField()
    ends_at = serializers.SerializerMethodField()
    cancelled_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AdvisorMeeting
        fields = [
            "id",
            "student",
            "topic",
            "details",
            "scheduled_at",
            "duration_minutes",
            "ends_at",
            "status",
            "state",
            "response_note",
            "responded_at",
            "cancelled_at",
            "cancelled_by_name",
            "student_joined_at",
            "advisor_joined_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_state(self, meeting):
        return live_state(meeting)

    def get_ends_at(self, meeting):
        return meeting_window(meeting)[2]

    def get_cancelled_by_name(self, meeting):
        if not meeting.cancelled_by_id:
            return None
        return _display_name(meeting.cancelled_by)


class AdminAdvisorConversationSerializer(serializers.ModelSerializer):
    """One Q&A thread between this advisor and a signed-in student.

    The student half is rendered by `messaging`'s own `ParticipantSerializer`
    and the preview by its `LastMessageSerializer`, imported rather than
    restated: this is the same row the advisor reads in their portal, and two
    descriptions of one conversation would drift the first time either was
    edited.

    It is **not** `messaging.ConversationSerializer`, and the difference is the
    whole reason this exists. That one answers "what does this conversation
    look like to one of its two participants": `other_participant` is resolved
    against `request.user`, and `unread_count` means "unread by me". An admin
    is neither participant, so both answers would be wrong here — the first
    would name whichever party happens to sit in `participant_one`, and the
    second would count every message in the thread.
    """

    student = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    message_count = serializers.IntegerField(read_only=True, default=0)
    awaiting_advisor_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Conversation
        fields = [
            "id",
            "conversation_type",
            "student",
            "last_message",
            "last_message_at",
            "message_count",
            "awaiting_advisor_count",
            "created_at",
        ]
        read_only_fields = fields

    def _advisor(self):
        """The advisor whose screen this is, handed in by the view.

        Required rather than inferred: it is what makes "the other
        participant" mean the student, see the class docstring.
        """
        return self.context["advisor"]

    def get_student(self, conversation):
        student = conversation.other_participant(self._advisor())
        return ParticipantSerializer(student, context=self.context).data

    def get_last_message(self, conversation):
        last_message = conversation.messages.order_by("-created_at").first()
        if last_message is None:
            return None
        return LastMessageSerializer(last_message, context=self.context).data
