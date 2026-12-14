import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from common.models import BaseModel


def generate_channel_name():
    """The Agora channel one advisor meeting runs in.

    Prefixed `adv-` the way `class_sessions` prefixes `cls-`, so a channel
    seen in an Agora console or a log line says which product opened it. It
    is random rather than derived from the row's ids: a channel is joinable
    by anybody holding a token for it, and a predictable name invites someone
    to ask for a token on a meeting that is not theirs.
    """
    return f"adv-{uuid.uuid4().hex}"


class AdvisorAvailability(BaseModel):
    """One recurring weekly window in which an advisor takes meetings.

    Stored as a weekday plus a local start/end time rather than as explicit
    dated slots, because an advisor states "Tuesday afternoons", not two
    hundred individual appointments. `services.available_slots` is what turns
    these windows into bookable slots for a given date range, subtracting
    whatever is already taken.

    **The times are naive wall-clock times on the programme's clock**
    (`settings.APP_DISPLAY_TIME_ZONE`, US Eastern), not on the server's. They
    are stored exactly as the advisor typed them and made aware by
    `common.dates.combine_in_display_tz` in `meetings.available_slots`, which
    is the same conversion a repeating live class goes through
    (`class_sessions.recurrence`) and for the same reason: "Tuesday at 9 AM"
    is a promise about a clock on a wall, not about an instant.

    Reading them in the server's timezone instead is the bug this comment
    exists to stop coming back (Dec 2026). `settings.TIME_ZONE` is UTC, so an
    advisor who set 9:00 AM was offering students a 4:00 AM ET slot — every
    window silently five hours early, with nothing on either screen to say
    so, because the student's side has always rendered Eastern.

    There is deliberately **no per-advisor timezone field**. This is a US
    programme on one clock, the decision `common.dates` documents for the
    whole platform: every advisor, teacher and student reads and writes the
    same "9:00 AM ET", so an advisor and the student they are meeting can
    never be looking at two different numbers for one appointment.
    """

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    advisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="advisor_availability",
        limit_choices_to={"role": "TEACHER"},
    )
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["advisor", "weekday", "start_time"],
                name="advisor_availability_unique_window_start",
            ),
        ]

    def __str__(self):
        return f"{self.advisor} {self.get_weekday_display()} {self.start_time}-{self.end_time}"

    def clean(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "The window must end after it starts."})


class AdvisorMeeting(BaseModel):
    """One 1:1 video meeting between a student and a human advisor.

    The lifecycle is deliberately a *request*, not a booking that takes
    itself: a student asks for a slot, and the advisor confirms, declines or
    cancels. An advisor's calendar is their own, and a student who could take
    a slot unilaterally would be scheduling a colleague's day.

    `status` stores only a decision somebody made. UPCOMING / LIVE / ENDED is
    derived from the clock by `services.live_state`, exactly as
    `class_sessions` and `live_sessions` derive theirs and for the same
    reason — there is no scheduler in this codebase to flip a stored flag.

    `channel_name` exists from creation but is never serialized into a
    listing. A channel is joinable by anybody holding a token for it, so it
    travels only inside the token minted for one person at one moment, the
    rule `live_sessions` and `class_sessions` both follow.
    """

    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CONFIRMED = "CONFIRMED", "Confirmed"
        DECLINED = "DECLINED", "Declined"
        CANCELLED = "CANCELLED", "Cancelled"

    #: Statuses that still hold a slot in the advisor's calendar. A declined
    #: or cancelled meeting releases its slot back to the picker.
    BLOCKING_STATUSES = (Status.REQUESTED, Status.CONFIRMED)

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="advisor_meetings_as_student",
    )
    advisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="advisor_meetings_as_advisor",
        limit_choices_to={"role": "TEACHER"},
    )

    topic = models.CharField(max_length=200)
    details = models.TextField(blank=True, default="")

    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=30)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)

    #: The advisor's words when they confirm, decline or cancel. Required for
    #: a decline (`services.respond_to_meeting`), because a refusal with no
    #: reason reads to a student as being ignored.
    response_note = models.TextField(blank=True, default="")
    responded_at = models.DateTimeField(null=True, blank=True)

    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cancelled_advisor_meetings",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)

    channel_name = models.CharField(max_length=64, unique=True, default=generate_channel_name)

    #: Arrival evidence, not duration — a browser that crashes never reports
    #: leaving. Named the way `class_sessions.ClassSessionAttendance` and
    #: `live_sessions.SessionRSVP.attended` are, for the same honesty.
    student_joined_at = models.DateTimeField(null=True, blank=True)
    advisor_joined_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-scheduled_at"]
        constraints = [
            # One advisor cannot hold two live bookings at the same instant.
            # Enforced in the database rather than only in `request_meeting`,
            # because two students can submit the same slot at the same
            # moment and a check-then-insert would let both through.
            models.UniqueConstraint(
                fields=["advisor", "scheduled_at"],
                condition=models.Q(status__in=("REQUESTED", "CONFIRMED")),
                name="advisor_meeting_one_live_booking_per_slot",
            ),
        ]

    def __str__(self):
        return f"{self.student} with {self.advisor} at {self.scheduled_at:%Y-%m-%d %H:%M}"


class AdvisorInquiry(BaseModel):
    """A question somebody sent an advisor from the public homepage.

    **This is the one surface on the advisory council that is not AI.** The
    homepage's advisory section used to hand the question to a model and print
    an answer under the advisor's name and photograph; it now stores the
    question here and the advisor answers it themselves, in their portal. The
    AI desk still exists as the floating widget, which is labelled as an AI in
    its own first line and claims nobody's name.

    It is deliberately **not** a `messaging.Conversation`. That model is a
    thread between two *accounts*, and the people this serves have none — the
    homepage is public, asking is the first thing a visitor does, and requiring
    a signup before a question would lose most of them. So the asker is a name
    and a reply address rather than a row in `users`, and the reply leaves the
    platform by email.

    `advisor` is PROTECT for the reason `products.ProductOrderItem`'s FKs are:
    a question somebody really asked is a record, and an advisor who leaves is
    deactivated rather than deleted (`users` has no delete path that would take
    their inbox with them). `topic` and `advisor_name` are **snapshots**, like
    an order line's price — the roster's categories are still being confirmed
    with the client, and what the visitor was looking at when they wrote is
    what the advisor needs to read the question, not what the roster says
    months later.

    `status` is the advisor's own bookkeeping and nothing is derived from it.
    NEW is unread, READ is seen, ANSWERED is dealt with; there is no "replied"
    the server can verify, because the reply goes by email and this platform
    never sees it. Saying so plainly is better than a state that pretends.
    """

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        READ = "READ", "Read"
        ANSWERED = "ANSWERED", "Answered"

    class Kind(models.TextChoices):
        QUESTION = "QUESTION", "Question"
        MEETING = "MEETING", "Meeting request"

    #: What the visitor asked for. A meeting request is a question with a
    #: proposed time attached, so it is a `kind` here rather than a second
    #: table: it reaches the same advisor, through the same notification, into
    #: the same inbox, and is answered the same way — by email.
    #:
    #: It is deliberately **not** an `AdvisorMeeting`. That model books a real
    #: video room between two *accounts* and holds a slot in the advisor's
    #: calendar under a database constraint; the person asking here has no
    #: account, so there is no student to put on it and no room they could be
    #: let into. The advisor arranges the actual meeting with them by email,
    #: and the portal says so rather than implying a booking was made.
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.QUESTION)

    #: When they asked to meet, for a MEETING. Stored in UTC like every other
    #: instant here and shown on the programme's clock (`common/dates.py`), so
    #: a visitor in Karachi and an advisor in Atlanta read the same hour. It
    #: is a **preference, not a booking** — nothing is reserved by it.
    preferred_at = models.DateTimeField(null=True, blank=True)

    advisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="advisor_inquiries",
        limit_choices_to={"role": "TEACHER"},
    )

    #: Who asked. A visitor with no account, so this is what they typed.
    asker_name = models.CharField(max_length=120)
    asker_email = models.EmailField()

    question = models.TextField()

    #: What the card said when they wrote, not what it says now. See the
    #: class docstring.
    topic = models.CharField(max_length=120, blank=True, default="")
    advisor_name = models.CharField(max_length=160, blank=True, default="")

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    read_at = models.DateTimeField(null=True, blank=True)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            # The advisor's inbox, which is the only way this table is read.
            models.Index(fields=["advisor", "status", "-created_at"]),
        ]
        constraints = [
            # A meeting request with no time is not a meeting request, and a
            # time on a plain question is a field nothing reads. Enforced here
            # as well as in the serializer, because the serializer is one
            # caller and this is the shape the inbox renders from.
            models.CheckConstraint(
                condition=(
                    models.Q(kind="MEETING", preferred_at__isnull=False)
                    | models.Q(kind="QUESTION", preferred_at__isnull=True)
                ),
                name="advisor_inquiry_meeting_has_a_time",
            ),
        ]
        verbose_name_plural = "advisor inquiries"

    def __str__(self):
        return f"{self.asker_name} → {self.advisor} ({self.status})"
