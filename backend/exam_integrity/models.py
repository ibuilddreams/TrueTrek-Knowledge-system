from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import BaseModel
from quizzes.models import Quiz, QuizAttempt

from .constants import (
    DEFAULT_AUTO_SUBMIT_THRESHOLD,
    DEFAULT_WARNING_THRESHOLD,
)


class ExamIntegrityPolicy(BaseModel):
    """What a given quiz asks of the room it is sat in.

    **A quiz with no policy row is not proctored at all**, which is the rule
    `teacher_onboarding` already sets with its application rows: holding one
    is what makes something subject to review, so every quiz that existed
    before this feature stays exactly as it was and nothing had to be
    backfilled. `is_enabled` is a second switch on top of that so a teacher
    can turn proctoring off for one sitting without destroying the settings
    they spent time on — `services.policy_for` is the single place those two
    are read together, and nothing else should ask.

    The individual switches are separate columns rather than one "strictness"
    level because they are not a ladder: blocking copy/paste costs the
    student nothing, while requiring a screen recording asks a teenager to
    hand over a video of their desktop, and a teacher may very reasonably
    want the first without the second.
    """

    quiz = models.OneToOneField(
        Quiz, on_delete=models.CASCADE, related_name="integrity_policy"
    )

    is_enabled = models.BooleanField(default=True)

    # --- What the browser is asked to do -------------------------------
    require_screen_recording = models.BooleanField(default=True)
    block_copy_paste = models.BooleanField(default=True)
    #: Screenshots **cannot be blocked by a web page** — no browser exposes
    #: that, and a phone camera pointed at the screen defeats anything that
    #: could. What this switch turns on is detection of the shortcuts the
    #: page *can* see, plus the warning and the log entry. It is named
    #: `detect_` and not `block_` so nobody reading this later believes the
    #: product makes a promise it cannot keep; the student-facing copy says
    #: the same thing in words.
    detect_screenshots = models.BooleanField(default=True)
    #: Hide the paper whenever the tab loses focus. This is the one measure
    #: that genuinely frustrates the commonest screenshot — switch away,
    #: capture, come back — because what gets captured is a blank panel.
    blur_on_focus_loss = models.BooleanField(default=True)

    # --- Who has to agree before it starts ------------------------------
    require_student_consent = models.BooleanField(default=True)
    #: Only ever bites for an applicant under `student_onboarding
    #: .AGE_OF_MAJORITY`. An adult student consents for themselves.
    require_guardian_consent = models.BooleanField(default=True)

    # --- What happens when somebody trips it ----------------------------
    warning_threshold = models.PositiveIntegerField(default=DEFAULT_WARNING_THRESHOLD)
    #: 0 means never. See `constants.DEFAULT_AUTO_SUBMIT_THRESHOLD` for why
    #: that is the default rather than a number.
    auto_submit_threshold = models.PositiveIntegerField(
        default=DEFAULT_AUTO_SUBMIT_THRESHOLD
    )
    notify_student = models.BooleanField(default=True)
    notify_guardians = models.BooleanField(default=True)
    notify_instructors = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "exam integrity policies"

    def __str__(self):
        return f"Integrity policy for {self.quiz_id}"


class ExamProctoringConsent(BaseModel):
    """One standing agreement, per student, to be proctored.

    **Per student rather than per exam, and that is the point.** A parent
    asked to click a link before every paper their child sits stops reading
    the link and starts clicking it, which is the opposite of consent; a
    parent asked once, properly, with a plain description of what is
    recorded and a way to withdraw, has actually been asked. The per-attempt
    half is the student's own acknowledgement on `ExamSession`, which is a
    reminder of something already agreed rather than a second decision.

    The guardian's half is **never a box the student ticks.** It is a link
    mailed to the address on their application and clicked from that inbox,
    for precisely the reason `student_onboarding.StudentGuardian` requires a
    guardian email that is not the applicant's: an inbox the applicant does
    not control is the only part of this a child cannot simply assert.

    `revoked_at` exists because consent that cannot be withdrawn is not
    consent. Withdrawing it does not erase recordings already made — those
    are a record of an exam that has been sat and may be the evidence behind
    a mark — it stops new ones.
    """

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exam_proctoring_consent",
    )

    student_accepted_at = models.DateTimeField(null=True, blank=True)
    #: What the student was actually shown when they agreed. Stored rather
    #: than re-derived, because the wording will change and consent is to
    #: the words that were on the screen at the time.
    student_terms_version = models.CharField(max_length=40, blank=True)

    # --- The adult's half -----------------------------------------------
    guardian_name = models.CharField(max_length=200, blank=True)
    guardian_email = models.EmailField(blank=True)
    guardian_accepted_at = models.DateTimeField(null=True, blank=True)
    #: Bumped every time a fresh link is mailed, and part of the token's
    #: hash — so asking for a new link retires the old one. The same counter
    #: `users.CustomUser.verification_token_version` keeps, for the same
    #: reason: without it, a parent who asked for a replacement because they
    #: thought the first had gone astray would be left with both live.
    guardian_token_version = models.PositiveIntegerField(default=0)
    guardian_last_sent_at = models.DateTimeField(null=True, blank=True)

    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "exam proctoring consent"
        verbose_name_plural = "exam proctoring consents"

    def __str__(self):
        return f"Proctoring consent for {self.student_id}"

    @property
    def is_student_granted(self):
        return bool(self.student_accepted_at) and not self.revoked_at

    @property
    def is_guardian_granted(self):
        return bool(self.guardian_accepted_at) and not self.revoked_at


class ExamSession(BaseModel):
    """One sitting of one proctored paper: the attempt, plus everything the
    room did while it was open.

    One per `QuizAttempt`, created when the attempt is, so the log and the
    recording hang off the thing they are evidence about. `student` and
    `quiz` are denormalised onto it because every screen that reads this
    reads it *by student* or *by quiz* — an admin looking for a pattern, a
    teacher looking at one paper — and walking the attempt for both on every
    row is the join nobody needs.

    `violation_count` is a cached figure written **inside the same
    transaction as the event that explains it**, the shape
    `rewards.StudentPointsAccount.balance` already uses: the events are the
    record, this is what the thresholds are compared against without
    counting rows on every keystroke.
    """

    class SessionStatus(models.TextChoices):
        AWAITING_CONSENT = "AWAITING_CONSENT", "Awaiting consent"
        ACTIVE = "ACTIVE", "Active"
        ENDED = "ENDED", "Ended"

    class RecordingStatus(models.TextChoices):
        NOT_REQUIRED = "NOT_REQUIRED", "Not required"
        PENDING = "PENDING", "Waiting for the student to share their screen"
        RECORDING = "RECORDING", "Recording"
        COMPLETE = "COMPLETE", "Complete"
        REFUSED = "REFUSED", "Refused by the student"
        FAILED = "FAILED", "Failed"

    attempt = models.OneToOneField(
        QuizAttempt, on_delete=models.CASCADE, related_name="exam_session"
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exam_sessions"
    )
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="exam_sessions")

    status = models.CharField(
        max_length=20,
        choices=SessionStatus.choices,
        default=SessionStatus.AWAITING_CONSENT,
    )
    recording_status = models.CharField(
        max_length=20,
        choices=RecordingStatus.choices,
        default=RecordingStatus.NOT_REQUIRED,
    )

    #: A snapshot of the policy as it stood when this paper was sat. A
    #: teacher editing the policy next week must not change what this
    #: student was told they had agreed to.
    policy_snapshot = models.JSONField(default=dict, blank=True)

    student_acknowledged_at = models.DateTimeField(null=True, blank=True)
    violation_count = models.PositiveIntegerField(default=0)
    #: Written once, under a lock, by whichever threshold crossing gets
    #: there first — so a student who trips five rules in four seconds
    #: generates one message home rather than five.
    guardian_notified_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["student", "-created_at"]),
            models.Index(fields=["quiz", "-created_at"]),
        ]

    def __str__(self):
        return f"Exam session for attempt {self.attempt_id}"


class ExamIntegrityEvent(BaseModel):
    """One thing that happened in the room, logged.

    Append-only by convention, like `rewards.PointsTransaction`: a row here
    may be what a mark is defended with, and a log somebody can edit is not
    a log. Nothing in this app updates or deletes one.

    `severity` is what separates "the exam started" from "they pasted
    something", because both belong in the same timeline — a reviewer
    reading this needs the ordinary events to make sense of the suspicious
    ones, and only the violations count towards a threshold.
    """

    class EventType(models.TextChoices):
        SESSION_STARTED = "SESSION_STARTED", "Exam opened"
        SESSION_ENDED = "SESSION_ENDED", "Exam closed"
        CONSENT_GRANTED = "CONSENT_GRANTED", "Consent acknowledged"
        RECORDING_STARTED = "RECORDING_STARTED", "Screen recording started"
        RECORDING_STOPPED = "RECORDING_STOPPED", "Screen recording stopped"
        RECORDING_REFUSED = "RECORDING_REFUSED", "Screen sharing refused"
        COPY_BLOCKED = "COPY_BLOCKED", "Copy blocked"
        CUT_BLOCKED = "CUT_BLOCKED", "Cut blocked"
        PASTE_BLOCKED = "PASTE_BLOCKED", "Paste blocked"
        CONTEXT_MENU_BLOCKED = "CONTEXT_MENU_BLOCKED", "Right-click blocked"
        SCREENSHOT_SUSPECTED = "SCREENSHOT_SUSPECTED", "Screenshot shortcut detected"
        TAB_HIDDEN = "TAB_HIDDEN", "Left the exam tab"
        WINDOW_BLURRED = "WINDOW_BLURRED", "Exam window lost focus"
        DEVTOOLS_SUSPECTED = "DEVTOOLS_SUSPECTED", "Developer tools suspected"
        PRINT_BLOCKED = "PRINT_BLOCKED", "Print blocked"

    class Severity(models.TextChoices):
        INFO = "INFO", "Information"
        WARNING = "WARNING", "Warning"
        VIOLATION = "VIOLATION", "Violation"

    #: Which types count against the thresholds. Everything else is context
    #: in the timeline. Kept here beside the choices so adding a type forces
    #: a decision about which it is.
    VIOLATION_TYPES = {
        EventType.COPY_BLOCKED,
        EventType.CUT_BLOCKED,
        EventType.PASTE_BLOCKED,
        EventType.SCREENSHOT_SUSPECTED,
        EventType.TAB_HIDDEN,
        EventType.DEVTOOLS_SUSPECTED,
        EventType.PRINT_BLOCKED,
        EventType.RECORDING_REFUSED,
    }

    session = models.ForeignKey(
        ExamSession, on_delete=models.CASCADE, related_name="events"
    )
    event_type = models.CharField(max_length=32, choices=EventType.choices)
    severity = models.CharField(
        max_length=10, choices=Severity.choices, default=Severity.VIOLATION
    )
    detail = models.CharField(max_length=255, blank=True)
    #: What the browser said the time was. Kept beside `created_at` rather
    #: than instead of it, because a clock on a student's laptop is theirs
    #: to set — the server's time is the record and this is a cross-check.
    client_timestamp = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["session", "created_at"])]

    def __str__(self):
        return f"{self.event_type} on session {self.session_id}"


class ExamRecordingSegment(BaseModel):
    """One slice of the screen recording of a sitting.

    Shaped exactly like `class_sessions.ClassSessionNotesAudio` and for the
    same reasons: segments rather than one file at the end, so a crashed tab
    loses a minute instead of the hour; `index` assigned **by the server in
    arrival order** rather than taken from the client, because a recorder
    that restarted would otherwise renumber from zero and overwrite the
    first half of the paper; and `client_key` to make a retried upload one
    row rather than two copies of the same minute.

    These are ordinary Django files under `MEDIA_ROOT/exam-recordings/`, so
    there is no bucket in the path and moving them into one later is a
    storage change rather than a rewrite. They are served **only** through
    `views.ExamRecordingSegmentView`, behind a staff check, never from a
    MEDIA URL — this is video of a child's desktop.
    """

    session = models.ForeignKey(
        ExamSession, on_delete=models.CASCADE, related_name="recording_segments"
    )
    index = models.PositiveIntegerField()
    client_key = models.CharField(max_length=64)
    file = models.FileField(upload_to="exam-recordings/")
    content_type = models.CharField(max_length=100, blank=True, default="")
    size_bytes = models.PositiveBigIntegerField(default=0)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["session", "index"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "index"], name="unique_exam_segment_index"
            ),
            models.UniqueConstraint(
                fields=["session", "client_key"],
                condition=~Q(client_key=""),
                name="unique_exam_segment_client_key",
            ),
        ]

    def __str__(self):
        return f"Segment {self.index} of session {self.session_id}"
