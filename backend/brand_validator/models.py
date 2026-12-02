from django.conf import settings
from django.db import models

from common.models import BaseModel


class MediaKitReview(BaseModel):
    """One AI critique of one uploaded athlete media kit.

    The row is created immediately (status PENDING) and filled in by a
    background thread, exactly like `ai_courses.AICourseGeneration` — there
    is still no Celery/Redis in this codebase, so the frontend polls this row
    rather than holding a request open for the length of a model call.

    The structured findings are stored as JSON lists rather than as separate
    related tables because nothing ever queries *into* them: they are written
    once by the provider mapping and read back wholesale to render the
    results screen. Shape is enforced on write by `validators.py`, never
    trusted straight from the provider.
    """

    class ReviewStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="media_kit_reviews"
    )
    file = models.FileField(upload_to="brand_validator/media_kits/%Y/%m/")
    original_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)

    # Optional free-text the student adds before submitting ("I'm a junior
    # point guard looking for local sponsors") — passed to the model as
    # context so the critique is specific rather than generic.
    athlete_context = models.TextField(blank=True)

    status = models.CharField(max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.PENDING)

    # --- Findings, all populated together when status becomes COMPLETED ---
    # False when the upload turned out not to be a media kit at all (a random
    # photo, a blank page). The review still COMPLETES — nothing failed — but
    # the UI shows "that isn't a media kit" instead of a misleading 0/100.
    is_media_kit = models.BooleanField(default=True)
    overall_score = models.PositiveSmallIntegerField(null=True, blank=True)  # 0-100
    verdict = models.CharField(max_length=255, blank=True)
    summary = models.TextField(blank=True)
    # [{"title": str, "detail": str}]
    strengths = models.JSONField(default=list, blank=True)
    # [{"title": str, "detail": str, "severity": "HIGH"|"MEDIUM"|"LOW"}]
    weaknesses = models.JSONField(default=list, blank=True)
    # [{"title": str, "detail": str, "priority": int}]
    recommendations = models.JSONField(default=list, blank=True)
    # ["Engagement statistics", "Clear value proposition", ...]
    missing_elements = models.JSONField(default=list, blank=True)
    # What a sponsor would literally say — the "local business owner" voice
    # the brief asks for, kept separate from `summary` so the UI can quote it.
    sponsor_verdict = models.TextField(blank=True)

    provider = models.CharField(max_length=50, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["student", "-created_at"])]

    def __str__(self):
        return f"{self.student} - media kit review #{self.pk} ({self.status})"


class BrandKit(BaseModel):
    """One AI-written media kit, built from a student's questionnaire answers.

    The other half of this app. `MediaKitReview` judges a kit the athlete
    already made; this *writes* one from a guided set of questions and then
    hands it straight to that judge — `review` is the critique of this kit's
    own rendered PDF, started automatically the moment the PDF exists, so a
    student who has never made a media kit still ends up on the same scorecard
    as one who uploaded theirs.

    Shaped exactly like `MediaKitReview`: the row is created PENDING, a daemon
    thread fills it in (there is still no Celery/Redis here) and the browser
    polls. The generated sections are JSON lists for the same reason the
    findings are — nothing ever queries *into* them; they are written once and
    read back wholesale to render a page and a PDF.

    **No field on this row may contain a fact the student did not supply.**
    That is the whole safety rule of the feature and it is enforced in the
    prompt (`kit_prompts.py`) and re-checked on the way in
    (`kit_validators.normalize_kit_payload`): a follower count, an award, a
    GPA or a past partnership invented here would be sent to a real business
    under a real teenager's name. Anything a sponsor expects and the answers
    do not cover is listed in `gaps_to_fill` instead of being filled.
    """

    class KitStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    class IntroStatus(models.TextChoices):
        """Where the *team's* side of an introduction request has got to.

        Separate from `status`, which is only ever about the generation job.
        A kit nobody asked us to pass on sits at NOT_SHARED forever.
        """

        NOT_SHARED = "NOT_SHARED", "Not shared"
        REQUESTED = "REQUESTED", "Introduction requested"
        IN_REVIEW = "IN_REVIEW", "With the team"
        INTRODUCED = "INTRODUCED", "Introductions made"
        DECLINED = "DECLINED", "Not taken forward"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="brand_kits"
    )
    # The questionnaire exactly as it was answered, keyed by the field keys in
    # `questionnaire.QUESTION_STEPS`. Kept whole rather than split into columns
    # because it is the *input* to a generation — it is replayed when a student
    # edits and regenerates, and never queried.
    answers = models.JSONField(default=dict, blank=True)

    status = models.CharField(max_length=20, choices=KitStatus.choices, default=KitStatus.PENDING)

    # --- The generated kit, all written together when status becomes COMPLETED ---
    athlete_name = models.CharField(max_length=160, blank=True)
    tagline = models.CharField(max_length=255, blank=True)
    # "Point Guard · Class of 2027 · Atlanta, GA" — the line under the name.
    sport_line = models.CharField(max_length=255, blank=True)
    bio = models.TextField(blank=True)
    # [{"title": str, "detail": str}] — what the athlete stands for.
    brand_pillars = models.JSONField(default=list, blank=True)
    brand_voice = models.TextField(blank=True)
    # [{"name": str, "hex": "#RRGGBB"}] — a suggestion, and the one part of
    # this row that is invention rather than fact, because a colour is a
    # design choice and not a claim about the athlete.
    color_palette = models.JSONField(default=list, blank=True)
    achievements = models.JSONField(default=list, blank=True)  # [str]
    academics = models.JSONField(default=list, blank=True)  # [str]
    audience_summary = models.TextField(blank=True)
    audience_demographics = models.TextField(blank=True)
    # [{"platform", "handle", "followers", "engagement"}] — copied from the
    # answers, never estimated.
    social_platforms = models.JSONField(default=list, blank=True)
    value_proposition = models.TextField(blank=True)
    # [{"title": str, "detail": str}]
    deliverables = models.JSONField(default=list, blank=True)
    # [{"name", "description", "includes": [str]}] — no price anywhere, see
    # kit_prompts.NO_PRICING_RULE.
    packages = models.JSONField(default=list, blank=True)
    call_to_action = models.TextField(blank=True)
    # {"email", "phone", "website", "socials": [str]}
    contact = models.JSONField(default=dict, blank=True)
    # What a sponsor expects that the answers could not supply. The honest
    # alternative to inventing it.
    gaps_to_fill = models.JSONField(default=list, blank=True)

    # The rendered one-page PDF — the artifact the student downloads, sends,
    # and the exact bytes `review` was run against.
    pdf = models.FileField(upload_to="brand_validator/brand_kits/%Y/%m/", blank=True)
    review = models.OneToOneField(
        "brand_validator.MediaKitReview",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="brand_kit",
    )
    # Why validation did not start by itself, if it didn't — a review already
    # in flight, or no PDF renderer on this machine. Shown to the student
    # beside a button that starts it by hand, so the gap is never silent.
    validation_note = models.CharField(max_length=255, blank=True)

    intro_status = models.CharField(
        max_length=20, choices=IntroStatus.choices, default=IntroStatus.NOT_SHARED
    )
    shared_at = models.DateTimeField(null=True, blank=True)
    # What the student said when they asked to be introduced.
    share_message = models.TextField(blank=True)
    # The team's own reply, shown back to the student.
    team_notes = models.TextField(blank=True)

    provider = models.CharField(max_length=50, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["student", "-created_at"]),
            models.Index(fields=["intro_status", "-shared_at"]),
        ]

    def __str__(self):
        return f"{self.student} - brand kit #{self.pk} ({self.status})"


class SponsorMatchRun(BaseModel):
    """One AI pass over a validated kit, returning the kinds of business that
    would sponsor this athlete and a draft approach to each.

    Its own row rather than a second status field on `BrandKit` because it is
    its own model call with its own lifecycle — the rule every other AI
    feature here follows (`AICourseGeneration`, `MediaKitReview`,
    `ClassSessionNotes`): one row, one job, one status. A student may run it
    again after improving their kit, so a kit has many runs and the newest is
    the one shown.

    **It names no real business, person, address, phone number or URL.** It
    describes business *types* and the profile of a good fit. Two reasons, and
    both are the feature rather than a caveat on it: a contact detail invented
    by a model is a real teenager emailing a stranger at an address nobody
    checked, and no model can know that a named local business sponsors
    athletes, has a budget, or wants to be contacted at all.
    """

    class RunStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    brand_kit = models.ForeignKey(BrandKit, on_delete=models.CASCADE, related_name="match_runs")
    status = models.CharField(max_length=20, choices=RunStatus.choices, default=RunStatus.PENDING)

    # One honest sentence about where this athlete stands with sponsors today.
    headline = models.TextField(blank=True)
    # [{"business_type", "why_fit", "pitch_angle", "deliverables": [str],
    #   "where_to_find", "outreach_subject", "outreach_body"}]
    matches = models.JSONField(default=list, blank=True)
    # The standing advice that goes with any approach — a guardian in the
    # room, and the athlete's own compliance office before anything is signed.
    # Written by `kit_validators`, not by the model, so it cannot be dropped.
    safety_notes = models.JSONField(default=list, blank=True)

    provider = models.CharField(max_length=50, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["brand_kit", "-created_at"])]

    def __str__(self):
        return f"sponsor matches for brand kit #{self.brand_kit_id} ({self.status})"
