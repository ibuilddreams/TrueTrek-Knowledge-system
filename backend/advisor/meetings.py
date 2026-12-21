"""Booking and running a 1:1 advisor meeting.

This is the advisor app's second subsystem. `services.py` is the stateless
Gemini chat that backs every AI-persona surface; everything here is the
*human* half — a student books a slot in a real advisor's calendar, the
advisor confirms it, and the two of them meet in a video room.

Three things are deliberate and worth keeping.

**The room runs on the same Agora RTC product as a live class, and the token
is signed by `class_sessions.agora`, imported rather than copied.** There is
one AccessToken2 implementation in this codebase, pinned against Agora's own
published vectors in `class_sessions/tests/test_agora.py`. A second copy of
that wire format first shows up as a browser that silently cannot join.

**A meeting is a request, not a self-service booking.** An advisor's calendar
is their own: a student proposes a slot and the advisor confirms, declines or
cancels it. That is also the seam payment will attach to when it is specified
— a confirmed meeting is the thing with a price on it — which is why confirm
is a distinct, deliberate step rather than something the booking does itself.

**UPCOMING / LIVE / ENDED is derived from the clock, never stored.** Only a
decision somebody made is stored in `status`. This codebase has no scheduler,
the same constraint that shapes `class_sessions.live_state` and
`live_sessions.live_state`, and a stored "LIVE" flag would need one.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from class_sessions.agora import (
    MAX_EXPIRE_SECONDS,
    ROLE_PUBLISHER,
    AgoraTokenError,
    build_rtc_token,
)
from common.dates import (
    DEFAULT_DISPLAY_TIME_ZONE,
    combine_in_display_tz,
    to_display,
    zone_label,
)
from notifications.services import create_notifications_for_users

from .exceptions import (
    AdvisorVideoNotConfiguredError,
    MeetingAccessDeniedError,
    MeetingNotBookableError,
    MeetingNotJoinableError,
    MeetingTransitionError,
)
from .models import AdvisorAvailability, AdvisorMeeting

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# The numbers
# ---------------------------------------------------------------------------

#: Every bookable slot is this long, and it is also a meeting's default
#: duration. One constant rather than two, because a 30-minute slot that
#: produced a 45-minute meeting would overlap the next booking.
SLOT_MINUTES = 30

#: How far ahead the picker offers slots. Beyond this an advisor's plans are
#: guesswork, and a student booking three months out mostly books a no-show.
BOOKING_HORIZON_DAYS = 28

#: A slot must be at least this far away to be bookable. An advisor needs
#: notice; a meeting requested for four minutes' time is not a meeting.
MIN_LEAD_MINUTES = 60

#: Both sides may enter the room a few minutes early. Unlike a class — where
#: the door opens exactly on the hour because a roster is waiting — two people
#: meeting one to one benefit from arriving before the clock.
JOIN_WINDOW_MINUTES_BEFORE = 5

#: And it stays open a little past the end, so a conversation that overruns
#: isn't cut off mid-sentence.
GRACE_MINUTES_AFTER = 10

#: Token lifetime floor and tail, mirroring `class_sessions.services` — a
#: token minted in the last minute of a meeting still has to be usable.
MIN_TOKEN_SECONDS = 5 * 60
TOKEN_TAIL_BUFFER_SECONDS = 10 * 60

UPCOMING = "UPCOMING"
LIVE = "LIVE"
ENDED = "ENDED"
CANCELLED = "CANCELLED"
DECLINED = "DECLINED"
REQUESTED = "REQUESTED"


# ---------------------------------------------------------------------------
# The roster
# ---------------------------------------------------------------------------


def human_advisors():
    """The real people a student may pick.

    Delegates to `messaging.services.advisor_queryset`, which is the single
    definition of who counts as an advisor — a flagged, active teacher. The
    picker here and the Q&A thread over in `messaging` therefore cannot
    disagree about who is on the roster, and a suspended advisor leaves both
    at the same moment.
    """
    from messaging.services import advisor_queryset

    return (
        advisor_queryset()
        .select_related("instructor_profile", "profile")
        .order_by("first_name", "last_name", "id")
    )


def get_advisor(advisor_id):
    """One bookable advisor, or None. Never `CustomUser.objects.get` — a
    teacher who is not flagged, or whose account was suspended, must be
    indistinguishable from one who does not exist.
    """
    return human_advisors().filter(pk=advisor_id).first()


# ---------------------------------------------------------------------------
# Availability
# ---------------------------------------------------------------------------


def availability_for(advisor):
    return AdvisorAvailability.objects.filter(advisor=advisor).order_by("weekday", "start_time")


def availability_timezone():
    """The clock an advisor's windows are written on, named for the screen.

    Sent with every availability and slot payload so the two screens that
    print those times — the advisor's own editor and the student's picker —
    name the zone from the server rather than hard-coding one. They are a
    single pair of values, not a per-advisor setting: this is a US programme
    on one clock (`common.dates`), so an advisor and the student they are
    meeting always read the same number for the same appointment.
    """
    return {
        "name": getattr(settings, "APP_DISPLAY_TIME_ZONE", DEFAULT_DISPLAY_TIME_ZONE),
        "label": zone_label(),
    }


@transaction.atomic
def set_availability(advisor, windows):
    """Replace an advisor's whole weekly pattern in one transaction.

    Replace rather than merge: the advisor's screen edits the pattern as a
    whole, and a partial update would leave a window they deleted still
    taking bookings. Meetings already requested or confirmed are untouched —
    withdrawing availability frees *future* slots, it does not cancel
    appointments somebody is already expecting to attend.
    """
    AdvisorAvailability.objects.filter(advisor=advisor).delete()
    rows = [
        AdvisorAvailability(
            advisor=advisor,
            weekday=window["weekday"],
            start_time=window["start_time"],
            end_time=window["end_time"],
            is_active=window.get("is_active", True),
        )
        for window in windows
    ]
    return AdvisorAvailability.objects.bulk_create(rows)


def _blocked_slot_times(advisor, *, since):
    """The instants in this advisor's calendar that are already spoken for.

    Both REQUESTED and CONFIRMED block. A requested slot has to hold its
    place, or two students book the same half hour and only one of them can
    ever be confirmed.
    """
    return set(
        AdvisorMeeting.objects.filter(
            advisor=advisor,
            status__in=AdvisorMeeting.BLOCKING_STATUSES,
            scheduled_at__gte=since,
        ).values_list("scheduled_at", flat=True)
    )


def available_slots(advisor, *, days=BOOKING_HORIZON_DAYS, now=None):
    """Bookable instants for one advisor, soonest first.

    Walks each day in the horizon, lays the advisor's windows for that
    weekday over it, cuts them into `SLOT_MINUTES` pieces, and drops anything
    too soon or already taken.

    **The windows are wall-clock times on the programme's clock**, so each day
    is built from its own date in that zone through
    `common.dates.combine_in_display_tz` — the conversion a repeating live
    class already goes through (`class_sessions.recurrence`). Reading them in
    the *server's* timezone was a real bug: `settings.TIME_ZONE` is UTC, so an
    advisor's 9:00 AM window was offered to students as 4:00 AM ET, every
    window five hours early all year. Nothing flagged it, because the student
    side has always rendered Eastern from the instant the server sent.
    """
    now = now or timezone.now()
    windows = [w for w in availability_for(advisor) if w.is_active]
    if not windows:
        return []

    earliest = now + timedelta(minutes=MIN_LEAD_MINUTES)
    taken = _blocked_slot_times(advisor, since=now)
    # The horizon starts on *today's* date on the programme's clock, not the
    # server's: after 7 PM Eastern the two are already different days, and
    # walking from the UTC date would skip this evening's remaining slots.
    first_day = to_display(now).date()

    by_weekday = {}
    for window in windows:
        by_weekday.setdefault(window.weekday, []).append(window)

    slots = []
    for offset in range(max(0, days)):
        day = first_day + timedelta(days=offset)
        for window in by_weekday.get(day.weekday(), ()):
            try:
                cursor = combine_in_display_tz(day, window.start_time)
                window_end = combine_in_display_tz(day, window.end_time)
            except Exception:
                # A clock change can make a local time ambiguous or
                # non-existent. One skipped window on one day a year beats a
                # 500 on the booking screen.
                logger.warning(
                    "advisor: skipping availability window %s on %s — unrepresentable local time",
                    window.pk,
                    day,
                )
                continue

            step = timedelta(minutes=SLOT_MINUTES)
            while cursor + step <= window_end:
                if cursor >= earliest and cursor not in taken:
                    slots.append(cursor)
                cursor += step

    return sorted(set(slots))


def slot_is_bookable(advisor, scheduled_at, *, now=None):
    return scheduled_at in set(available_slots(advisor, now=now))


# ---------------------------------------------------------------------------
# The booking lifecycle
# ---------------------------------------------------------------------------


def visible_meetings(user):
    """Every meeting this person is a party to.

    Scoped by identity rather than by role, so one endpoint serves both
    portals and neither can see a meeting that is not theirs. Admins are
    deliberately *not* given a blanket view here: an advisor meeting is a
    private conversation between a student and their advisor, and the admin
    surface for this feature is the advisor roster, not the transcript of who
    is talking to whom.
    """
    from django.db.models import Q

    return (
        AdvisorMeeting.objects.filter(Q(student=user) | Q(advisor=user))
        .select_related("student", "advisor", "advisor__instructor_profile")
        .order_by("scheduled_at")
    )


def get_meeting_for(user, pk):
    meeting = visible_meetings(user).filter(pk=pk).first()
    if meeting is None:
        raise MeetingAccessDeniedError("This meeting could not be found.")
    return meeting


def is_participant(user, meeting):
    return user.pk in (meeting.student_id, meeting.advisor_id)


def request_meeting(*, student, advisor, topic, details="", scheduled_at):
    """A student asks for one slot in one advisor's calendar."""
    if advisor.pk == student.pk:
        raise MeetingNotBookableError("You cannot book a meeting with yourself.")

    if not slot_is_bookable(advisor, scheduled_at):
        raise MeetingNotBookableError(
            "That time is no longer available. Pick another slot from the list."
        )

    try:
        with transaction.atomic():
            meeting = AdvisorMeeting.objects.create(
                student=student,
                advisor=advisor,
                topic=topic,
                details=details or "",
                scheduled_at=scheduled_at,
                duration_minutes=SLOT_MINUTES,
            )
            from marketing.retention import consume_mentor_addon

            consume_mentor_addon(student)
    except IntegrityError:
        # Two students submitted the same slot at the same moment. The
        # database constraint is what actually decides; this is the loser
        # being told so in words they can act on.
        raise MeetingNotBookableError(
            "Somebody just booked that time. Pick another slot from the list."
        )

    _notify(
        [advisor.pk],
        verb="advisor_meeting_requested",
        title="New meeting request",
        message=f"{_display_name(student)} asked to meet about “{topic}”.",
        meeting=meeting,
    )
    return meeting


def respond_to_meeting(meeting, *, advisor, accept, note=""):
    """The advisor confirms or declines a request."""
    if meeting.advisor_id != advisor.pk:
        raise MeetingAccessDeniedError("Only this meeting's advisor can respond to it.")
    if meeting.status != AdvisorMeeting.Status.REQUESTED:
        raise MeetingTransitionError(
            f"This meeting is already {meeting.get_status_display().lower()}."
        )

    note = (note or "").strip()
    if not accept and not note:
        # A refusal with no reason reads to a student as being ignored.
        raise MeetingTransitionError("Give a short reason so the student knows why.")

    meeting.status = (
        AdvisorMeeting.Status.CONFIRMED if accept else AdvisorMeeting.Status.DECLINED
    )
    meeting.response_note = note
    meeting.responded_at = timezone.now()
    meeting.save(update_fields=["status", "response_note", "responded_at", "updated_at"])

    if accept:
        title = "Meeting confirmed"
        message = f"{_display_name(advisor)} confirmed your meeting about “{meeting.topic}”."
    else:
        title = "Meeting declined"
        message = f"{_display_name(advisor)} could not take that time: {note}"

    _notify(
        [meeting.student_id],
        verb="advisor_meeting_response",
        title=title,
        message=message,
        meeting=meeting,
    )
    return meeting


def cancel_meeting(meeting, *, user, reason=""):
    """Either party calls it off.

    A cancelled meeting is never deleted: the other person was told to be
    somewhere, and the record of that — and of who withdrew it — is the point.
    """
    if not is_participant(user, meeting):
        raise MeetingAccessDeniedError("This meeting could not be found.")
    if meeting.status in (AdvisorMeeting.Status.CANCELLED, AdvisorMeeting.Status.DECLINED):
        raise MeetingTransitionError("This meeting is already off the calendar.")

    meeting.status = AdvisorMeeting.Status.CANCELLED
    meeting.cancelled_by = user
    meeting.cancelled_at = timezone.now()
    reason = (reason or "").strip()
    if reason:
        meeting.response_note = reason
    meeting.save(
        update_fields=["status", "cancelled_by", "cancelled_at", "response_note", "updated_at"]
    )

    other_id = meeting.advisor_id if user.pk == meeting.student_id else meeting.student_id
    tail = f" Reason: {reason}" if reason else ""
    _notify(
        [other_id],
        verb="advisor_meeting_cancelled",
        title="Meeting cancelled",
        message=f"{_display_name(user)} cancelled the meeting about “{meeting.topic}”.{tail}",
        meeting=meeting,
    )
    return meeting


def _display_name(user):
    full = (user.get_full_name() or "").strip()
    return full or user.username or user.email


def _notify(user_ids, *, verb, title, message, meeting):
    """In-app notification only, matching `class_sessions._notify_students`.

    `related_object_type` is what `notificationRoutes.js` keys on to open the
    right screen for the right role — add a row there alongside any new verb
    here, or the bell lands on nothing when tapped.
    """
    create_notifications_for_users(
        user_ids,
        verb=verb,
        title=title,
        message=message,
        related_object_type="advisor_meeting",
        related_object_id=meeting.pk,
    )


# ---------------------------------------------------------------------------
# The room
# ---------------------------------------------------------------------------


def meeting_window(meeting):
    """(opens_at, starts_at, ends_at) — the same shape `class_sessions`
    uses, so the two features cannot drift on what "open" means."""
    starts_at = meeting.scheduled_at
    ends_at = starts_at + timedelta(minutes=meeting.duration_minutes or SLOT_MINUTES)
    opens_at = starts_at - timedelta(minutes=JOIN_WINDOW_MINUTES_BEFORE)
    return opens_at, starts_at, ends_at


def live_state(meeting, now=None):
    """Derived, never stored. A meeting nobody confirmed has no room at all,
    so REQUESTED and DECLINED are reported as themselves rather than being
    squeezed into the clock's vocabulary."""
    if meeting.status == AdvisorMeeting.Status.CANCELLED:
        return CANCELLED
    if meeting.status == AdvisorMeeting.Status.DECLINED:
        return DECLINED
    if meeting.status == AdvisorMeeting.Status.REQUESTED:
        return REQUESTED

    now = now or timezone.now()
    opens_at, _, ends_at = meeting_window(meeting)
    if now < opens_at:
        return UPCOMING
    if now <= ends_at + timedelta(minutes=GRACE_MINUTES_AFTER):
        return LIVE
    return ENDED


def can_join_now(meeting, user=None, now=None):
    """Whether the room would open right now.

    Answered server-side and sent to the client rather than re-derived there,
    for the reason `class_sessions` gives: the server owns the clock the door
    is measured against, and a card that computed this itself would be wrong
    the day one of these constants changes.
    """
    if meeting.status != AdvisorMeeting.Status.CONFIRMED:
        return False
    if user is not None and not is_participant(user, meeting):
        return False
    return live_state(meeting, now=now) == LIVE


def _agora_credentials():
    app_id = (getattr(settings, "AGORA_APP_ID", "") or "").strip()
    app_certificate = (getattr(settings, "AGORA_APP_CERTIFICATE", "") or "").strip()
    if not app_id or not app_certificate:
        logger.error(
            "advisor: AGORA_APP_ID / AGORA_APP_CERTIFICATE are not set — no advisor "
            "meeting can be joined until both are configured in the backend environment."
        )
        raise AdvisorVideoNotConfiguredError(
            "Video meetings are not configured on this server yet."
        )
    return app_id, app_certificate


def _token_lifetime(meeting, now):
    _, _, ends_at = meeting_window(meeting)
    remaining = (ends_at - now).total_seconds()
    lifetime = int(remaining) + GRACE_MINUTES_AFTER * 60 + TOKEN_TAIL_BUFFER_SECONDS
    return max(MIN_TOKEN_SECONDS, min(lifetime, MAX_EXPIRE_SECONDS))


def _assert_room_open(meeting, user, now):
    """The single gate. It lives here rather than in the view so there is no
    route to a credential that skips it."""
    if not is_participant(user, meeting):
        raise MeetingAccessDeniedError("This meeting could not be found.")

    state = live_state(meeting, now=now)
    if state == CANCELLED:
        raise MeetingNotJoinableError("This meeting was cancelled.")
    if state == DECLINED:
        raise MeetingNotJoinableError("This meeting was declined.")
    if state == REQUESTED:
        raise MeetingNotJoinableError("This meeting has not been confirmed yet.")
    if state == UPCOMING:
        # Deliberately quotes no timestamp. The server knows only UTC while
        # every time the frontend renders is in the viewer's own timezone —
        # the mistake `live_sessions` already made and documented.
        raise MeetingNotJoinableError("This meeting room is not open yet.")
    if state == ENDED:
        raise MeetingNotJoinableError("This meeting has ended.")


def meeting_roster(meeting):
    """Who is expected in the room, for labelling the two video tiles.

    A list of `{uid, name, role}` — the exact shape `class_sessions.get_roster`
    returns, because `useAgoraCall` is shared and reads `credentials.roster`
    the same way for both. Agora identifies a remote participant only by the
    numeric uid their token was minted with, so without this the meeting is
    two anonymous squares. Names and roles only: nothing here a participant
    has no business reading about the other.
    """
    return [
        {"uid": meeting.advisor_id, "name": _display_name(meeting.advisor), "role": "advisor"},
        {"uid": meeting.student_id, "name": _display_name(meeting.student), "role": "student"},
    ]


def participant_role(user, meeting):
    return "advisor" if user.pk == meeting.advisor_id else "student"


def _record_join(meeting, user, now):
    field = "advisor_joined_at" if user.pk == meeting.advisor_id else "student_joined_at"
    if getattr(meeting, field) is None:
        setattr(meeting, field, now)
        meeting.save(update_fields=[field, "updated_at"])


def issue_meeting_credentials(*, meeting, user, now=None):
    """Mints the Agora token for one person entering one meeting.

    The only place an RTC token is created for this feature. The token is
    bound to the channel *and* to this user's uid, so it cannot be handed to
    somebody who is not a party to the meeting.
    """
    now = now or timezone.now()
    _assert_room_open(meeting, user, now)

    app_id, app_certificate = _agora_credentials()
    expire_seconds = _token_lifetime(meeting, now)

    try:
        token = build_rtc_token(
            app_id=app_id,
            app_certificate=app_certificate,
            channel_name=meeting.channel_name,
            # The uid *is* the user id, as in `class_sessions` — stable
            # across reconnects and what the roster maps back to a name.
            uid=user.pk,
            expire_seconds=expire_seconds,
            role=ROLE_PUBLISHER,
        )
    except AgoraTokenError:
        logger.exception("advisor: failed to sign an Agora token for meeting %s", meeting.pk)
        raise AdvisorVideoNotConfiguredError(
            "Video meetings are not configured correctly on this server."
        )

    _record_join(meeting, user, now)

    return {
        "channel_name": meeting.channel_name,
        "token": token,
        "uid": user.pk,
        "role": participant_role(user, meeting),
        "expires_at": now + timedelta(seconds=expire_seconds),
        "expires_in": expire_seconds,
        "roster": meeting_roster(meeting),
        # So the room can close itself on the moment the server shuts its
        # door, rather than re-deriving a grace period it does not hold.
        "room_closes_at": meeting_window(meeting)[2]
        + timedelta(minutes=GRACE_MINUTES_AFTER),
    }


# ---------------------------------------------------------------------------
# Questions sent from the public homepage
# ---------------------------------------------------------------------------


def advisor_for_slug(slug):
    """The account behind one of the homepage's advisor slugs, or None.

    Resolves through `human_advisors()` rather than `CustomUser.objects`, so
    an advisor an admin un-flagged or suspended is indistinguishable from one
    who never existed — the rule `get_advisor` above already follows, and the
    reason the public form answers a removed advisor exactly as it answers a
    made-up slug.

    The slug is matched to the seeded account by the address
    `advisor.council` keys the roster on. That is the one link between the
    static homepage and the database, which is why the roster lives in the
    live app rather than beside the seed command: a slug must mean the same
    person on both sides.
    """
    from .council import definition_for, advisor_email

    if definition_for(slug) is None:
        return None
    return human_advisors().filter(email__iexact=advisor_email(slug)).first()


def record_inquiry(
    *,
    advisor,
    asker_name,
    asker_email,
    question,
    topic="",
    advisor_name="",
    kind=None,
    preferred_at=None,
):
    """Store a homepage question or meeting request and tell the advisor.

    The notification is sent on commit, so an advisor is never told about a
    question a rolled-back transaction did not keep — the rule the recording
    and notes fan-outs in `class_sessions` follow. It is in-app only: the
    advisor's own address may still be the seeded placeholder (see
    `advisor.council`), and a mail that silently goes nowhere is worse than a
    bell they will see when they open the portal.
    """
    from django.db import transaction

    from common.dates import format_datetime
    from notifications.services import create_notifications_for_users
    from .models import AdvisorInquiry

    kind = kind or AdvisorInquiry.Kind.QUESTION
    is_meeting = kind == AdvisorInquiry.Kind.MEETING

    inquiry = AdvisorInquiry.objects.create(
        advisor=advisor,
        asker_name=asker_name,
        asker_email=asker_email,
        question=question,
        topic=topic or "",
        advisor_name=advisor_name or "",
        kind=kind,
        preferred_at=preferred_at if is_meeting else None,
    )

    def _notify():
        # The two kinds are named apart in the bell, because one needs reading
        # and the other needs a decision about a particular hour. The time
        # itself is written on the programme's clock (`common/dates.py`) — a
        # UTC string in a notification would contradict every other time the
        # advisor is shown.
        if is_meeting:
            title = "New meeting request from the website"
            message = (
                f"{asker_name} asked to meet you on "
                f"{format_datetime(preferred_at)}."
            )
        else:
            title = "New question from the website"
            message = f"{asker_name} asked you a question about {topic or 'Cool Nerdz'}."

        create_notifications_for_users(
            [advisor.pk],
            verb="advisor_inquiry",
            title=title,
            message=message,
            related_object_type="advisor_inquiry",
            related_object_id=inquiry.pk,
        )

    transaction.on_commit(_notify)
    return inquiry


def inquiries_for(advisor):
    """One advisor's own inbox, newest first (the model's own ordering)."""
    from .models import AdvisorInquiry

    return AdvisorInquiry.objects.filter(advisor=advisor)


def set_inquiry_status(inquiry, new_status):
    """Mark a question read or answered, stamping the matching timestamp once.

    The stamps record when each state was *first* reached, so going back to
    READ after ANSWERED does not erase when it was answered and re-reading a
    question does not move its read time. Both are the advisor's own
    bookkeeping; nothing is derived from either.
    """
    from django.utils import timezone

    from .models import AdvisorInquiry

    fields = ["status", "updated_at"]
    inquiry.status = new_status

    now = timezone.now()
    if new_status in (AdvisorInquiry.Status.READ, AdvisorInquiry.Status.ANSWERED):
        if inquiry.read_at is None:
            inquiry.read_at = now
            fields.append("read_at")
    if new_status == AdvisorInquiry.Status.ANSWERED and inquiry.answered_at is None:
        inquiry.answered_at = now
        fields.append("answered_at")

    inquiry.save(update_fields=fields)
    return inquiry


# ---------------------------------------------------------------------------
# The admin's view of the roster
# ---------------------------------------------------------------------------
#
# Admin → Advisors. Read-only throughout, the rule `quests`' submissions feed
# and `wargamer`'s session feed already follow: an advisor's workload is
# already being acted on by the advisor, and the one thing an admin changes
# about them — the `is_advisor` flag itself — belongs where every other
# account field is edited, in Admin → Teachers.
#
# `visible_meetings` above stays scoped by identity and is deliberately not
# widened: it is the endpoint both portals share, and an advisor's diary is
# not something every signed-in person may ask for. What is served here is a
# distinct, admin-only read of one named advisor's own queue.


def admin_advisor_queryset(now=None):
    """Every teacher an admin has flagged as an advisor, with their workload.

    Deliberately **not** `human_advisors()`. That queryset answers "who may a
    student pick", so it drops anybody suspended or deactivated — which is
    exactly the advisor an admin most needs to be able to open. This is the
    roster as the person who maintains it sees it: the flag is what puts
    somebody on the list and `account_status` is a column rather than a
    filter.

    The counts are annotated rather than counted per row, and every one of
    them carries `distinct=True`: several counts over several joins multiply
    each other's rows otherwise, which is the bug `teacher_onboarding`'s
    evidence counts already hit.
    """
    from django.contrib.auth import get_user_model
    from django.db.models import Count, Max, Q

    from .models import AdvisorInquiry

    now = now or timezone.now()
    user_model = get_user_model()

    return (
        user_model.objects.filter(role=user_model.Roles.TEACHER, is_advisor=True)
        # `advisor_onboarding` is selected because the roster shows how each
        # advisor reached it — approved through the queue, or appointed.
        .select_related("instructor_profile", "profile", "advisor_onboarding")
        .annotate(
            inquiry_count=Count("advisor_inquiries", distinct=True),
            new_inquiry_count=Count(
                "advisor_inquiries",
                filter=Q(advisor_inquiries__status=AdvisorInquiry.Status.NEW),
                distinct=True,
            ),
            last_inquiry_at=Max("advisor_inquiries__created_at"),
            meeting_count=Count("advisor_meetings_as_advisor", distinct=True),
            pending_meeting_count=Count(
                "advisor_meetings_as_advisor",
                filter=Q(
                    advisor_meetings_as_advisor__status=AdvisorMeeting.Status.REQUESTED
                ),
                distinct=True,
            ),
            upcoming_meeting_count=Count(
                "advisor_meetings_as_advisor",
                filter=Q(
                    advisor_meetings_as_advisor__status__in=AdvisorMeeting.BLOCKING_STATUSES,
                    advisor_meetings_as_advisor__scheduled_at__gte=now,
                ),
                distinct=True,
            ),
            availability_window_count=Count(
                "advisor_availability",
                filter=Q(advisor_availability__is_active=True),
                distinct=True,
            ),
        )
        .order_by("first_name", "last_name", "id")
    )


def get_admin_advisor(advisor_id, now=None):
    """One flagged advisor as an admin reads them, or None.

    A teacher who was never flagged is None rather than an account with empty
    counts beside it — the admin asked for an advisor, and answering with
    somebody who is not one would put a page of zeroes under their name.
    """
    return admin_advisor_queryset(now=now).filter(pk=advisor_id).first()


def meetings_for_advisor(advisor):
    """One advisor's whole diary, soonest first.

    Separate from `visible_meetings` because the question is different: that
    one asks "what am I a party to", this one asks "what is on this person's
    calendar", and only an admin may ask it.
    """
    return (
        AdvisorMeeting.objects.filter(advisor=advisor)
        .select_related("student", "advisor", "cancelled_by")
        .order_by("-scheduled_at")
    )


def advisor_conversations(advisor):
    """One advisor's Q&A threads with signed-in students, newest activity first.

    These are `messaging.Conversation` rows of type ADVISOR, which is a
    different thing from the `AdvisorInquiry` inbox beside it: an inquiry comes
    from a visitor with no account and is answered by email, while this is a
    thread between two accounts inside the portal. The advisor's own portal
    shows them as its "Questions" tab; this is the same set, read by an admin.

    `student` is resolved as "the participant who is not this advisor" rather
    than through `Conversation.other_participant(request.user)` — the admin is
    not a participant, so that method would hand back whichever of the two
    happens to sit in `participant_one` and label a thread with the advisor's
    own name half the time.

    Both counts carry `distinct=True` for the reason the roster's do: two
    aggregates over one join still multiply each other's rows without it.
    `awaiting_advisor_count` is the figure that means something to an admin —
    messages the student sent that the advisor has not opened — rather than
    "unread by me", which for a non-participant is every message in the thread.
    """
    from django.db.models import Count, Q

    from messaging.models import Conversation

    return (
        Conversation.objects.filter(
            Q(participant_one=advisor) | Q(participant_two=advisor),
            conversation_type=Conversation.ConversationType.ADVISOR,
        )
        .select_related(
            "participant_one",
            "participant_two",
            "participant_one__profile",
            "participant_two__profile",
        )
        .annotate(
            message_count=Count("messages", distinct=True),
            awaiting_advisor_count=Count(
                "messages",
                filter=Q(messages__is_read=False) & ~Q(messages__sender=advisor),
                distinct=True,
            ),
        )
        .order_by("-last_message_at", "-created_at")
    )


def get_advisor_conversation(advisor, conversation_id):
    """One of this advisor's own threads, or None.

    Scoped through `advisor_conversations` rather than fetched by id, so a
    conversation belonging to somebody else — or a DIRECT thread, which is
    ordinary messaging and none of this feature's business — is a 404 rather
    than something an admin can reach by changing a number in the path.
    """
    return advisor_conversations(advisor).filter(pk=conversation_id).first()


def conversation_messages(conversation):
    """One thread, oldest first — the order it is read in.

    `Message.Meta.ordering` is newest-first, which is what a chat client wants
    so it can take the most recent page; this screen renders the whole thread
    top to bottom, so it is ordered here instead of reversed in the browser.

    Reading changes nothing: marking a conversation read is its own endpoint
    (`messaging.ConversationReadView`), so an admin looking at a thread cannot
    clear the advisor's unread badge out from under them.
    """
    return (
        conversation.messages.select_related("sender", "course")
        .prefetch_related("reactions")
        .order_by("created_at", "id")
    )


def advisor_messaging_summary(advisor):
    """How many student threads this advisor holds, and how many are waiting.

    Answered for one named advisor rather than annotated onto the whole
    roster: the thread counts hang off two more reverse relations
    (`conversations_as_one`/`_two`), and adding them to
    `admin_advisor_queryset` would put six joins under one row of a list that
    does not show the figure.
    """
    rows = list(advisor_conversations(advisor).values_list("awaiting_advisor_count", flat=True))
    return {
        "conversation_count": len(rows),
        "awaiting_advisor_count": sum(rows),
    }
