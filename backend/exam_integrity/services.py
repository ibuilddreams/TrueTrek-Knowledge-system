"""Every rule this feature has, in one place.

Three things are worth knowing before changing anything here.

**What a browser can and cannot do is the shape of the whole feature.**
Copy, cut, paste, right-click and print can genuinely be refused by a page.
Screenshots **cannot** — no browser exposes a way to block them, and a phone
pointed at the screen defeats anything that could — so screenshots are
*detected where the page can see the shortcut*, the paper is hidden whenever
the tab is not in front, and the attempt is written down. Nothing in this
module, and nothing in the copy the student reads, claims otherwise. A
feature that promises a block it cannot deliver is worse than one that is
honest about being a deterrent, because a teacher will trust it.

**The log is the product, not the blocking.** A violation is evidence a
person reads, so `record_event` only ever appends, nothing here updates or
deletes an event, and the cached `violation_count` is written inside the
same transaction as the row that explains it — the shape
`rewards.services.award_points` uses for a points balance.

**Nothing here may be the reason an exam fails.** A student is sat in front
of a paper with a clock running; a proctoring outage, a mail server that is
down or a full disk must not take that away from them.
`record_event` and the notification fan-out therefore swallow their own
errors, exactly as `rewards.maybe_award_quiz_score_points` does and for the
same reason.
"""

import logging
import secrets

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from common.mail import send_branded_mail
from courses.models import CourseInstructor
from notifications.services import create_notifications_for_users
from quizzes.models import QuizAttempt

from . import recording_media
from .constants import (
    MIN_SEGMENT_BYTES,
    RECORDING_FRAME_RATE,
    RECORDING_SEGMENT_MAX_MB,
    RECORDING_SEGMENT_SECONDS,
    RECORDING_VIDEO_BITRATE,
)
from .models import (
    ExamIntegrityEvent,
    ExamIntegrityPolicy,
    ExamProctoringConsent,
    ExamRecordingSegment,
    ExamSession,
)

logger = logging.getLogger(__name__)

#: Bumped when the wording a student agrees to changes materially. Stored on
#: the consent row, so an old agreement is readable as an agreement to the
#: old words rather than silently counted as agreement to the new ones.
CONSENT_TERMS_VERSION = "2026-12-1"


class ExamIntegrityError(Exception):
    """Something about the room is wrong, and the student is told why."""


# ---------------------------------------------------------------------------
# The policy
# ---------------------------------------------------------------------------


def policy_for(quiz):
    """The policy actually in force for this quiz, or None.

    **The single place the two switches are read together.** A quiz with no
    row has never been proctored and a row with `is_enabled=False` is one a
    teacher switched off without throwing their settings away; both mean the
    same thing to every caller, and asking the question in two places is how
    they start disagreeing.
    """
    # Queried rather than read off `quiz.integrity_policy`. That reverse
    # descriptor caches on the instance, so a quiz object held across an
    # edit — which is exactly what a sitting, a policy change and a second
    # sitting look like — would go on answering with the policy as it was.
    # One row by a unique index is the cheaper of the two mistakes.
    policy = ExamIntegrityPolicy.objects.filter(quiz_id=quiz.pk).first()
    if policy is None or not policy.is_enabled:
        return None
    return policy


def is_proctored(quiz):
    return policy_for(quiz) is not None


def policy_payload(policy):
    """The policy as the browser is told it.

    Deliberately a plain dict rather than the serializer, because this is
    also what gets frozen onto `ExamSession.policy_snapshot` — what a
    student was actually held to, which a later edit must not rewrite.
    """
    if policy is None:
        return {}
    return {
        "require_screen_recording": policy.require_screen_recording,
        "block_copy_paste": policy.block_copy_paste,
        "detect_screenshots": policy.detect_screenshots,
        "blur_on_focus_loss": policy.blur_on_focus_loss,
        "require_student_consent": policy.require_student_consent,
        "require_guardian_consent": policy.require_guardian_consent,
        "warning_threshold": policy.warning_threshold,
        "auto_submit_threshold": policy.auto_submit_threshold,
    }


def exam_capture_config(policy):
    """What the browser is told to record, so it cannot guess wrong.

    The server has to accept what the browser produces, so the numbers
    travel with the policy rather than being written down twice — the same
    reason `class_sessions.notes_capture_config` exists.
    """
    if policy is None or not policy.require_screen_recording:
        return None
    return {
        "segment_seconds": RECORDING_SEGMENT_SECONDS,
        "video_bitrate": RECORDING_VIDEO_BITRATE,
        "frame_rate": RECORDING_FRAME_RATE,
        "max_segment_mb": RECORDING_SEGMENT_MAX_MB,
        "mime_types": recording_media.PREFERRED_MIME_TYPES,
    }


# ---------------------------------------------------------------------------
# Consent
# ---------------------------------------------------------------------------


def get_consent(student):
    return ExamProctoringConsent.objects.filter(student=student).first()


def get_or_create_consent(student):
    consent, _ = ExamProctoringConsent.objects.get_or_create(student=student)
    return consent


def guardian_contacts(student):
    """The adults on this student's application, if they have one.

    Returns `(is_known_minor, [(name, email), ...])`.

    **An account with no application is treated as an adult here**, and that
    is a decision rather than an oversight. `student_onboarding` only ever
    creates an application for somebody who signed themselves up through the
    public form, so a student an admin created, invited, seeded or who came
    in through Google holds no row — we do not know their age *and* we have
    no adult to write to. Requiring a guardian we cannot name would make the
    exam unsittable for the whole existing roster with nothing the student
    could do about it, so the requirement only bites where there is both a
    known minor and somebody to ask.
    """
    try:
        from student_onboarding.services import get_onboarding
    except ImportError:  # pragma: no cover - the app is always installed
        return False, []

    onboarding = get_onboarding(student)
    if onboarding is None:
        return False, []

    contacts = [
        (guardian.full_name, guardian.email)
        for guardian in onboarding.guardians.exclude(email="").order_by(
            "-is_primary", "id"
        )
    ]
    return bool(onboarding.is_minor), contacts


def consent_state(student, policy):
    """What still has to happen before this student may sit this paper.

    One answer, read by the gate that refuses the attempt *and* by the
    screen that explains it, so the screen can never offer a Start the
    server is about to refuse — the rule
    `student_onboarding.missing_requirements` already sets.
    """
    consent = get_consent(student)
    is_minor, contacts = guardian_contacts(student)

    needs_student = bool(policy and policy.require_student_consent)
    needs_guardian = bool(policy and policy.require_guardian_consent and is_minor)

    student_granted = bool(consent and consent.is_student_granted)
    guardian_granted = bool(consent and consent.is_guardian_granted)

    missing = []
    if needs_student and not student_granted:
        missing.append("Read and accept the exam conditions.")
    if needs_guardian and not guardian_granted:
        if contacts:
            missing.append(
                "Ask your parent or guardian to confirm by email — we can send "
                "them the link."
            )
        else:
            missing.append(
                "There is no parent or guardian on your account for us to ask. "
                "Please contact your teacher."
            )

    return {
        "student_consent_required": needs_student,
        "student_consent_granted": student_granted,
        "guardian_consent_required": needs_guardian,
        "guardian_consent_granted": guardian_granted,
        "guardian_consent_requested_at": consent.guardian_last_sent_at if consent else None,
        "guardian_on_file": bool(contacts),
        "guardian_email_hint": _mask_email(contacts[0][1]) if contacts else "",
        "is_minor": is_minor,
        "missing": missing,
        "satisfied": not missing,
    }


def _mask_email(address):
    """Enough of an address for a student to recognise which adult it is,
    and not enough to be a way of reading one off somebody else's account."""
    name, _, domain = (address or "").partition("@")
    if not domain:
        return ""
    shown = name[:2] if len(name) > 2 else name[:1]
    return f"{shown}{'*' * max(len(name) - len(shown), 1)}@{domain}"


@transaction.atomic
def accept_student_consent(student):
    consent = get_or_create_consent(student)
    if consent.revoked_at:
        consent.revoked_at = None
    consent.student_accepted_at = timezone.now()
    consent.student_terms_version = CONSENT_TERMS_VERSION
    consent.save(
        update_fields=[
            "student_accepted_at",
            "student_terms_version",
            "revoked_at",
            "updated_at",
        ]
    )
    return consent


def request_guardian_consent(student, *, quiz=None):
    """Mails the adult on this student's application and says who it went to.

    The student asks for it and the adult answers it; nothing the student
    can do from here grants it. Raises `ExamIntegrityError` when there is
    nobody to write to, because a silent no-op would leave somebody pressing
    a button and waiting for an email that was never going to arrive.
    """
    from .consent import send_guardian_consent_email

    is_minor, contacts = guardian_contacts(student)
    if not contacts:
        raise ExamIntegrityError(
            "There is no parent or guardian on your account for us to ask. "
            "Please contact your teacher."
        )

    name, email = contacts[0]
    consent = get_or_create_consent(student)
    consent.guardian_name = name or consent.guardian_name
    consent.guardian_email = email
    consent.save(update_fields=["guardian_name", "guardian_email", "updated_at"])

    student_name = (student.get_full_name() or student.email or "").strip()
    sent = send_guardian_consent_email(
        consent,
        student_name=student_name,
        quiz_title=quiz.title if quiz else "",
    )
    if not sent:
        raise ExamIntegrityError(
            "We couldn't send that email just now. Please try again in a moment."
        )

    consent.guardian_last_sent_at = timezone.now()
    consent.save(update_fields=["guardian_last_sent_at", "updated_at"])
    return consent


@transaction.atomic
def accept_guardian_consent(consent):
    """Records the adult's agreement. Idempotent: a second click on a live
    link lands on "already agreed" rather than moving the timestamp."""
    if consent.guardian_accepted_at and not consent.revoked_at:
        return consent, True
    consent.guardian_accepted_at = timezone.now()
    consent.revoked_at = None
    consent.save(
        update_fields=["guardian_accepted_at", "revoked_at", "updated_at"]
    )
    return consent, False


# ---------------------------------------------------------------------------
# The sitting
# ---------------------------------------------------------------------------


def assert_exam_allowed(student, quiz):
    """Refuses a proctored paper nobody has agreed to.

    Reached from the **view** layer (`quizzes.views.StartQuizAttemptView`),
    never from `quizzes/services.py` — the one-way edge the final-exam gate
    and `progress.get_module_lock_info` already follow, so `quizzes` stays
    unaware this app exists.
    """
    policy = policy_for(quiz)
    if policy is None:
        return
    state = consent_state(student, policy)
    if not state["satisfied"]:
        raise ExamIntegrityError(state["missing"][0])


def session_for_attempt(attempt):
    return ExamSession.objects.filter(attempt=attempt).first()


def open_exam_session(attempt):
    """The session for this attempt, created if the paper is proctored.

    Returns None for an ordinary quiz, so a caller can call it
    unconditionally — the rule `progress.get_final_exam_gate` follows by
    answering None for anything that is not a final exam.

    Idempotent, because resuming an attempt is the ordinary way back into
    one: a reload, a dropped connection and a closed laptop all come back
    through `StartQuizAttemptView`, and each must find the session it left
    rather than start a second one beside it.
    """
    policy = policy_for(attempt.quiz)
    if policy is None:
        return None

    session = session_for_attempt(attempt)
    if session is not None:
        return session

    session = ExamSession.objects.create(
        attempt=attempt,
        student=attempt.student,
        quiz=attempt.quiz,
        status=ExamSession.SessionStatus.ACTIVE,
        recording_status=(
            ExamSession.RecordingStatus.PENDING
            if policy.require_screen_recording
            else ExamSession.RecordingStatus.NOT_REQUIRED
        ),
        policy_snapshot=policy_payload(policy),
    )
    record_event(
        session,
        ExamIntegrityEvent.EventType.SESSION_STARTED,
        severity=ExamIntegrityEvent.Severity.INFO,
        detail=f"Attempt {attempt.attempt_number}",
    )
    return session


def acknowledge_session(session):
    if session.student_acknowledged_at:
        return session
    session.student_acknowledged_at = timezone.now()
    session.save(update_fields=["student_acknowledged_at", "updated_at"])
    record_event(
        session,
        ExamIntegrityEvent.EventType.CONSENT_GRANTED,
        severity=ExamIntegrityEvent.Severity.INFO,
    )
    return session


def set_recording_status(session, status, *, detail=""):
    """Moves the recording's state and logs the move.

    Refusing to share the screen is logged as a **violation** rather than as
    information, because on a paper whose policy requires a recording it is
    the one thing a student can simply decline — and a teacher reading the
    timeline afterwards needs to see it.
    """
    session.recording_status = status
    session.save(update_fields=["recording_status", "updated_at"])

    kinds = {
        ExamSession.RecordingStatus.RECORDING: (
            ExamIntegrityEvent.EventType.RECORDING_STARTED,
            ExamIntegrityEvent.Severity.INFO,
        ),
        ExamSession.RecordingStatus.COMPLETE: (
            ExamIntegrityEvent.EventType.RECORDING_STOPPED,
            ExamIntegrityEvent.Severity.INFO,
        ),
        ExamSession.RecordingStatus.REFUSED: (
            ExamIntegrityEvent.EventType.RECORDING_REFUSED,
            ExamIntegrityEvent.Severity.VIOLATION,
        ),
        ExamSession.RecordingStatus.FAILED: (
            ExamIntegrityEvent.EventType.RECORDING_STOPPED,
            ExamIntegrityEvent.Severity.WARNING,
        ),
    }
    if status in kinds:
        event_type, severity = kinds[status]
        record_event(session, event_type, severity=severity, detail=detail)
    return session


def end_exam_session(session, *, reason=""):
    """Closes the sitting. Idempotent — the browser's own flush, the submit
    and the lazy expiry of a stale attempt all reach this."""
    if session.status == ExamSession.SessionStatus.ENDED:
        return session
    session.status = ExamSession.SessionStatus.ENDED
    session.ended_at = timezone.now()
    if session.recording_status == ExamSession.RecordingStatus.RECORDING:
        session.recording_status = ExamSession.RecordingStatus.COMPLETE
    session.save(
        update_fields=["status", "ended_at", "recording_status", "updated_at"]
    )
    record_event(
        session,
        ExamIntegrityEvent.EventType.SESSION_ENDED,
        severity=ExamIntegrityEvent.Severity.INFO,
        detail=reason,
    )
    return session


# ---------------------------------------------------------------------------
# The log
# ---------------------------------------------------------------------------


def record_event(
    session,
    event_type,
    *,
    severity=None,
    detail="",
    client_timestamp=None,
    metadata=None,
):
    """Appends one event and returns what the student should be told.

    The return value is a small dict the view hands straight back, so the
    *browser* learns about a threshold crossing from the same request that
    reported the violation — there is no second call and nothing to poll,
    which matters because the warning has to land while the student still
    has the chance to stop.

    **Never raises.** A full disk, a dead mail server or a bug in the
    fan-out below must not be the thing that ends somebody's exam, so the
    broad `except` is deliberate and logs its traceback —
    `rewards.maybe_award_quiz_score_points`' rule, for a sharper reason:
    there the cost is a missed payout, here it is a paper.
    """
    try:
        return _record_event(
            session,
            event_type,
            severity=severity,
            detail=detail,
            client_timestamp=client_timestamp,
            metadata=metadata,
        )
    except Exception:
        logger.exception(
            "exam_integrity: could not record a %s event on session %s",
            event_type,
            getattr(session, "pk", None),
        )
        return {"violation_count": getattr(session, "violation_count", 0)}


def _record_event(
    session,
    event_type,
    *,
    severity=None,
    detail="",
    client_timestamp=None,
    metadata=None,
):
    counts = event_type in ExamIntegrityEvent.VIOLATION_TYPES
    if severity is None:
        severity = (
            ExamIntegrityEvent.Severity.VIOLATION
            if counts
            else ExamIntegrityEvent.Severity.INFO
        )
    counts = counts and severity == ExamIntegrityEvent.Severity.VIOLATION

    with transaction.atomic():
        # The cached count and the row that explains it are written
        # together, so the two can never disagree about how many there were.
        locked = (
            ExamSession.objects.select_for_update().filter(pk=session.pk).first()
        )
        if locked is None:
            return {"violation_count": 0}

        ExamIntegrityEvent.objects.create(
            session=locked,
            event_type=event_type,
            severity=severity,
            detail=(detail or "")[:255],
            client_timestamp=client_timestamp,
            metadata=metadata or {},
        )
        if counts:
            locked.violation_count += 1
            locked.save(update_fields=["violation_count", "updated_at"])

        snapshot = locked.policy_snapshot or {}
        warning_threshold = int(snapshot.get("warning_threshold") or 0)
        auto_submit_threshold = int(snapshot.get("auto_submit_threshold") or 0)
        count = locked.violation_count

        should_escalate = (
            counts
            and warning_threshold
            and count >= warning_threshold
            and locked.guardian_notified_at is None
        )
        if should_escalate:
            # Stamped inside the lock so a student who trips five rules in
            # four seconds generates one message home rather than five —
            # the same `notified_at`-under-a-lock shape a class recording's
            # fan-out uses.
            locked.guardian_notified_at = timezone.now()
            locked.save(update_fields=["guardian_notified_at", "updated_at"])

    session.violation_count = count
    if should_escalate:
        transaction.on_commit(lambda: _escalate(session.pk))

    should_end = bool(
        counts and auto_submit_threshold and count >= auto_submit_threshold
    )
    return {
        "violation_count": count,
        "warning_threshold": warning_threshold,
        "auto_submit_threshold": auto_submit_threshold,
        "warned": bool(counts and warning_threshold and count >= warning_threshold),
        "must_end": should_end,
        "message": _student_warning(event_type, count, warning_threshold),
    }


#: What a student is told the moment they trip each rule. Written as
#: instructions rather than accusations: the commonest reason somebody hits
#: one of these is habit, not cheating, and a first message that treats them
#: as a suspect is one they stop reading.
WARNINGS = {
    ExamIntegrityEvent.EventType.COPY_BLOCKED: "Copying is switched off during this exam.",
    ExamIntegrityEvent.EventType.CUT_BLOCKED: "Cutting is switched off during this exam.",
    ExamIntegrityEvent.EventType.PASTE_BLOCKED: "Pasting is switched off during this exam.",
    ExamIntegrityEvent.EventType.CONTEXT_MENU_BLOCKED: "The right-click menu is switched off during this exam.",
    ExamIntegrityEvent.EventType.SCREENSHOT_SUSPECTED: "That looked like a screenshot. Screenshots of an exam aren't allowed, and this has been noted.",
    ExamIntegrityEvent.EventType.TAB_HIDDEN: "Please stay on the exam tab. Leaving it is recorded.",
    ExamIntegrityEvent.EventType.WINDOW_BLURRED: "Please keep the exam window in front.",
    ExamIntegrityEvent.EventType.PRINT_BLOCKED: "Printing is switched off during this exam.",
    ExamIntegrityEvent.EventType.DEVTOOLS_SUSPECTED: "Developer tools aren't allowed during an exam, and this has been noted.",
    ExamIntegrityEvent.EventType.RECORDING_REFUSED: "This exam has to be screen-recorded. Share your screen to carry on.",
}


def _student_warning(event_type, count, warning_threshold):
    base = WARNINGS.get(event_type, "That isn't allowed during an exam.")
    if warning_threshold and count >= warning_threshold:
        return f"{base} Your teacher has been told."
    return base


# ---------------------------------------------------------------------------
# Telling people
# ---------------------------------------------------------------------------


def _escalate(session_id):
    """Tells the people who should know, once per sitting.

    Swallows everything: this runs on commit, after the student's request
    has already been answered, and an exception here would be logged by
    Django as an unhandled error in a request that actually succeeded.
    """
    try:
        session = (
            ExamSession.objects.select_related("student", "quiz", "quiz__course")
            .filter(pk=session_id)
            .first()
        )
        if session is None:
            return
        snapshot = session.policy_snapshot or {}
        policy = ExamIntegrityPolicy.objects.filter(quiz_id=session.quiz_id).first()
        notify_student = policy.notify_student if policy else True
        notify_guardians = policy.notify_guardians if policy else True
        notify_instructors = policy.notify_instructors if policy else True

        student_name = (
            session.student.get_full_name() or session.student.email or "A student"
        ).strip()
        quiz_title = session.quiz.title
        count = session.violation_count
        reasons = _recent_reasons(session)

        if notify_student:
            create_notifications_for_users(
                [session.student_id],
                verb="exam_integrity_warning",
                title="Exam rules reminder",
                message=(
                    f"We noticed {count} thing(s) during “{quiz_title}” that "
                    "aren't allowed in an exam. Your teacher can see them."
                ),
                related_object_type="exam_integrity",
                related_object_id=session.pk,
            )

        if notify_instructors:
            instructor_ids = list(
                CourseInstructor.objects.filter(
                    course_id=session.quiz.course_id
                ).values_list("instructor_id", flat=True)
            )
            if instructor_ids:
                create_notifications_for_users(
                    instructor_ids,
                    verb="exam_integrity_flagged",
                    title=f"{student_name} — exam flagged",
                    message=(
                        f"{count} integrity event(s) during “{quiz_title}”: "
                        f"{reasons}."
                    ),
                    related_object_type="exam_integrity",
                    related_object_id=session.pk,
                )

        if notify_guardians:
            _email_home(session, student_name, quiz_title, count, reasons)
    except Exception:
        logger.exception(
            "exam_integrity: could not escalate session %s", session_id
        )


def _recent_reasons(session, limit=5):
    labels = (
        ExamIntegrityEvent.objects.filter(
            session=session, severity=ExamIntegrityEvent.Severity.VIOLATION
        )
        .order_by("-created_at")[:limit]
        .values_list("event_type", flat=True)
    )
    seen = []
    for value in labels:
        label = ExamIntegrityEvent.EventType(value).label
        if label not in seen:
            seen.append(label)
    return ", ".join(seen) or "unspecified"


def _email_home(session, student_name, quiz_title, count, reasons):
    """Writes to the student and, where there is one, the adult behind them.

    **Only for a known minor with a guardian on file** — the same rule
    `consent_state` applies, read the same way. An adult student's exam is
    between them and their teacher, and mailing a third party about it
    because a row happened to exist would be a disclosure nobody agreed to.

    The mail is deliberately not an accusation. What it says is what
    happened and who to talk to, because by far the commonest explanation
    for three of these is a child who alt-tabbed to a calculator.
    """
    is_minor, contacts = guardian_contacts(session.student)
    recipients = [session.student.email]
    if is_minor:
        recipients.extend(email for _, email in contacts)

    seen = set()
    unique = []
    for address in recipients:
        key = (address or "").strip().lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(address)
    if not unique:
        return

    send_branded_mail(
        subject=f"About {student_name}'s exam: “{quiz_title}”",
        recipient_list=unique,
        heading="Something came up during an exam",
        paragraphs=[
            f"During “{quiz_title}”, our system noted {count} thing(s) that "
            "aren't allowed while an exam is open.",
            f"What was noted: {reasons}.",
            "This is not a decision about the paper and no mark has been "
            "changed. Things like switching tabs or pressing copy out of "
            "habit trip this often, so it is worth a conversation rather "
            "than an assumption.",
            "The teacher for this course can see the full list and is the "
            "person to talk to about it.",
        ],
        preheader=f"An exam integrity note for {student_name}",
    )


# ---------------------------------------------------------------------------
# The recording
# ---------------------------------------------------------------------------


def store_recording_segment(
    *, session, user, upload, client_key="", duration_seconds=None, end=False
):
    """Takes one slice of the screen recording from the browser sitting the exam.

    Everything that could let two recordings of one paper end up interleaved
    is closed here rather than trusted to the client, exactly as
    `class_sessions.store_notes_audio` closes it: the **index is assigned by
    this server in arrival order** rather than taken from the request, so a
    recorder that crashed and came back cannot renumber from zero and
    overwrite the first half; `client_key` makes a retried upload one row;
    and only the student whose attempt it is may post.

    `end` is the browser saying the paper is finished, which is what closes
    the session — the stop button alone does not, because the last slice is
    still on its way up at that moment.
    """
    if session.student_id != user.pk:
        raise ExamIntegrityError("This isn't your exam.")

    if upload is None:
        raise ExamIntegrityError("No recording was attached to that upload.")

    try:
        media_type, extension = recording_media.resolve(
            getattr(upload, "content_type", "") or ""
        )
    except recording_media.UnsupportedRecordingType as exc:
        # Refused at the door rather than stored and found unplayable when
        # somebody is appealing a mark.
        raise ExamIntegrityError(str(exc)) from exc

    size = int(getattr(upload, "size", 0) or 0)
    max_bytes = RECORDING_SEGMENT_MAX_MB * 1024 * 1024
    if size > max_bytes:
        raise ExamIntegrityError(
            "That piece of the recording is too large to accept "
            f"({size // (1024 * 1024)} MB; the limit is {RECORDING_SEGMENT_MAX_MB} MB)."
        )
    if size < MIN_SEGMENT_BYTES:
        # An empty container and nothing else — a recorder stopped in the
        # same second it started. Not an error and not worth keeping, but a
        # closing one still has to end the sitting.
        if end:
            end_exam_session(session, reason="the recording finished")
        return None

    key = (str(client_key).strip() or secrets.token_hex(8))[:64]

    with transaction.atomic():
        # Locking the session rather than the segment table: this is what
        # serialises index assignment between two uploads arriving together.
        locked = ExamSession.objects.select_for_update().filter(pk=session.pk).first()
        if locked is None:
            raise ExamIntegrityError("This exam is no longer open.")

        segment = ExamRecordingSegment.objects.filter(
            session=locked, client_key=key
        ).first()
        if segment is None:
            highest = ExamRecordingSegment.objects.filter(session=locked).aggregate(
                top=Max("index")
            )["top"]
            segment = ExamRecordingSegment(
                session=locked,
                index=0 if highest is None else highest + 1,
                client_key=key,
                content_type=media_type,
                size_bytes=size,
                duration_seconds=duration_seconds,
            )
            filename = (
                f"exam-{locked.pk}-{segment.index:04d}-"
                f"{secrets.token_hex(6)}.{extension}"
            )
            segment.file.save(filename, upload, save=False)
            segment.save()
        else:
            logger.info(
                "exam_integrity: session %s already had segment %s — upload ignored",
                locked.pk,
                segment.index,
            )

        if locked.recording_status in (
            ExamSession.RecordingStatus.PENDING,
            ExamSession.RecordingStatus.NOT_REQUIRED,
        ):
            locked.recording_status = ExamSession.RecordingStatus.RECORDING
            locked.save(update_fields=["recording_status", "updated_at"])

    if end:
        end_exam_session(session, reason="the recording finished")
    return segment


def finalize_sessions_for_attempt(attempt_id, *, reason="the paper was handed in"):
    """Closes whatever session an attempt had, if it had one.

    Called when a paper is submitted. Safe to call for any attempt, so the
    submit view does not have to ask whether the quiz was proctored.
    """
    session = ExamSession.objects.filter(attempt_id=attempt_id).first()
    if session is None:
        return None
    return end_exam_session(session, reason=reason)


def attempt_for_student(attempt_id, student):
    return (
        QuizAttempt.objects.select_related("quiz")
        .filter(pk=attempt_id, student=student)
        .first()
    )
