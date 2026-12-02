"""Brand Kit builder — answers in, a validated media kit and a sponsor list out.

Three jobs live here, each its own background thread and its own row, exactly
as `services.start_review` runs the critique (there is still no Celery/Redis
in this codebase, so every one of them is a daemon thread the browser polls):

1. **Generating the kit** from the questionnaire, then rendering it to PDF.
2. **Validating it** — which is not a third system but the existing
   `MediaKitReview`, started automatically on the kit's own PDF the moment it
   exists. That is the brief's "brand validation will start after it", and
   doing it by reusing the uploader's path rather than writing a second critique
   is what keeps one scorecard in the product instead of two.
3. **Matching it to sponsors**, once the review says the kit is good enough to
   send. Gated rather than always offered: pointing an athlete at businesses
   with a kit that is not ready wastes the one introduction they get.

The generation thread does (1) and (2) in order, because the validation needs
the PDF and the student should not have to press a second button for a step
they were promised. If validation cannot start — another review of theirs is
already running, or this machine has no PDF renderer — the kit still completes
and `validation_note` says why, with the portal offering the button by hand.
A missing extra must never cost the thing it was attached to.
"""

import datetime
import io
import json
import logging
import secrets
import threading

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db import close_old_connections, transaction
from django.utils import timezone

from ai_courses.providers import get_provider
from ai_courses.providers.base import ProviderError, ProviderQuotaError, ProviderTransportError
from notifications.services import create_notifications_for_users

from . import kit_document, kit_prompts, kit_validators, sponsor_prompts
from .models import BrandKit, MediaKitReview, SponsorMatchRun
from .services import (
    MAX_TRANSPORT_ATTEMPTS,
    TRANSPORT_BACKOFF_SECONDS,
    MediaKitReviewError,
    call_provider_with_retry,
    ensure_review_not_stale,
    start_review,
)

logger = logging.getLogger("brand_validator")

UserModel = get_user_model()

# Writing a full media kit is a longer answer than critiquing one, and the
# student is watching a polled progress panel rather than a held-open request,
# so this is more generous than REVIEW_TIMEOUT_SECONDS and still far below
# course generation's budget.
KIT_TIMEOUT_SECONDS = 120
MATCH_TIMEOUT_SECONDS = 90

# One running generation per student, for the same reason `MediaKitReview` has
# one running review: nothing breaks if two run at once, but a student holding
# the button must not be able to fan out N model calls. Checked against the DB,
# so it holds across gunicorn workers in a way a throttle cannot.
MAX_IN_FLIGHT_PER_STUDENT = 1

#: A kit has to be genuinely sendable before anyone is pointed at a business
#: with it. Below this the student is told what to fix instead — the brief's
#: "if it is good" is a gate, not a figure of speech.
SPONSOR_MATCH_MIN_SCORE = 70

_ACTIVE_KIT_STATUSES = (BrandKit.KitStatus.PENDING, BrandKit.KitStatus.PROCESSING)
_ACTIVE_RUN_STATUSES = (SponsorMatchRun.RunStatus.PENDING, SponsorMatchRun.RunStatus.PROCESSING)

#: How long each job can legitimately be running, derived from the work it is
#: watching rather than chosen — see `services.REVIEW_DEADLINE_SECONDS`, which
#: this mirrors. The kit's allowance is the larger of the two because a build
#: also renders a PDF and hands the review over before it finishes.
_RETRY_OVERHEAD = sum(TRANSPORT_BACKOFF_SECONDS) + 60
KIT_DEADLINE_SECONDS = MAX_TRANSPORT_ATTEMPTS * KIT_TIMEOUT_SECONDS + _RETRY_OVERHEAD
MATCH_DEADLINE_SECONDS = MAX_TRANSPORT_ATTEMPTS * MATCH_TIMEOUT_SECONDS + _RETRY_OVERHEAD

STALE_JOB_MESSAGE = (
    "This stopped before it finished — the server restarted while it was running. "
    "Please try again."
)


class BrandKitError(Exception):
    """Message is safe to show the student."""


# ---------------------------------------------------------------------------
# Generating the kit
# ---------------------------------------------------------------------------

def _reap(queryset, deadline_seconds, label):
    """Fails any row in `queryset` whose worker has gone.

    **There is no scheduler in this codebase**, so the backstop is the next
    request that asks — the arrangement `services.reap_stale_reviews`,
    `class_sessions._ensure_notes_progress` and `ai_courses.reap_stale_jobs`
    all use. A daemon thread does not run its `finally` when the process goes,
    and a deploy, a recycled gunicorn worker, an OOM kill or the dev server's
    autoreload all leave a row running for ever otherwise — which, because
    both of these are one-at-a-time gates, locks the student out of the
    feature rather than merely spinning.

    Keyed on `created_at`, because a row killed while still PENDING never got
    a `started_at`.
    """
    cutoff = timezone.now() - datetime.timedelta(seconds=deadline_seconds)
    reaped = queryset.filter(created_at__lt=cutoff).update(
        status="FAILED", error_message=STALE_JOB_MESSAGE, completed_at=timezone.now()
    )
    if reaped:
        logger.warning("Failed %s %s whose worker had gone", reaped, label)
    return reaped


def reap_stale_kits(student=None):
    queryset = BrandKit.objects.filter(status__in=_ACTIVE_KIT_STATUSES)
    if student is not None:
        queryset = queryset.filter(student=student)
    return _reap(queryset, KIT_DEADLINE_SECONDS, "brand kit(s)")


def reap_stale_match_runs(kit=None):
    queryset = SponsorMatchRun.objects.filter(status__in=_ACTIVE_RUN_STATUSES)
    if kit is not None:
        queryset = queryset.filter(brand_kit=kit)
    return _reap(queryset, MATCH_DEADLINE_SECONDS, "sponsor match run(s)")


def ensure_kit_not_stale(kit):
    """Everything on one kit's screen, checked on the poll that holds it.

    The kit, the review hanging off it and its latest shortlist are three rows
    with three workers, and any of them can be the one the restart took — so
    the poll that asks about the kit settles all three rather than clearing
    one spinner and leaving the next.
    """
    if kit is None:
        return kit

    if kit.status in _ACTIVE_KIT_STATUSES:
        reap_stale_kits(kit.student)
        kit.refresh_from_db()

    ensure_review_not_stale(kit.review)
    reap_stale_match_runs(kit)
    return kit


def has_kit_in_flight(student):
    # Reaped first, or one dead thread is a permanent lockout rather than a
    # one-at-a-time rule.
    reap_stale_kits(student)
    return BrandKit.objects.filter(student=student, status__in=_ACTIVE_KIT_STATUSES).exists()


def start_kit_generation(*, student, answers):
    """Creates the kit row from validated answers and starts the thread.

    A regeneration is a **new row**, never an overwrite: the answers are an
    edit of a draft, but the kit built from them is an artifact a student may
    already have sent to somebody, and the review hanging off it is the record
    of what that artifact scored.
    """
    if has_kit_in_flight(student):
        raise BrandKitError(
            "You already have a brand kit being built. Wait for it to finish before starting another."
        )

    kit = BrandKit.objects.create(
        student=student,
        answers=answers,
        status=BrandKit.KitStatus.PENDING,
    )

    threading.Thread(target=_run_generation_safe, args=(kit.id,), daemon=True).start()
    return kit


def _run_generation_safe(kit_id):
    """Thread entrypoint. Every exit path must leave the row terminal — a kit
    stuck on PROCESSING would poll forever in the browser — so the bare
    `except` is deliberate and always writes FAILED."""
    close_old_connections()
    try:
        _run_generation(kit_id)
    except Exception as exc:  # noqa: BLE001 - see docstring
        logger.exception("Brand kit %s crashed", kit_id)
        BrandKit.objects.filter(pk=kit_id).update(
            status=BrandKit.KitStatus.FAILED,
            error_message=str(exc)[:500],
            completed_at=timezone.now(),
        )
    finally:
        close_old_connections()


def _run_generation(kit_id):
    kit = BrandKit.objects.get(pk=kit_id)
    kit.status = BrandKit.KitStatus.PROCESSING
    kit.started_at = timezone.now()
    kit.save(update_fields=["status", "started_at", "updated_at"])

    provider = get_provider()
    prompt = kit_prompts.build_kit_prompt(kit.answers or {})

    try:
        result = call_provider_with_retry(
            provider,
            prompt,
            kit_prompts.RESPONSE_SCHEMA,
            timeout=KIT_TIMEOUT_SECONDS,
            label=f"Brand kit {kit_id}",
        )
    except ProviderQuotaError:
        _fail_kit(kit, "The kit builder is at capacity right now. Please try again a little later.")
        return
    except ProviderTransportError as exc:
        logger.warning("Brand kit %s gave up after transport errors: %s", kit_id, exc)
        _fail_kit(kit, "We couldn't reach the kit builder. Please try again in a moment.")
        return
    except ProviderError as exc:
        logger.error("Brand kit %s provider error: %s", kit_id, exc)
        _fail_kit(kit, "The kit builder couldn't work with those answers. Please try again.")
        return

    try:
        payload = json.loads(result.text)
    except (TypeError, ValueError) as exc:
        logger.error("Brand kit %s returned non-JSON: %s", kit_id, exc)
        _fail_kit(kit, "Your kit came back in an unreadable format. Please try again.")
        return

    try:
        fields = kit_validators.normalize_kit_payload(payload, answers=kit.answers or {})
    except ValueError as exc:
        _fail_kit(kit, str(exc))
        return

    for key, value in fields.items():
        setattr(kit, key, value)
    kit.provider = settings.AI_PROVIDER
    kit.model_name = settings.AI_MODEL
    kit.error_message = ""
    kit.validation_note = ""
    # Saved while still PROCESSING, so a failure in the rendering below cannot
    # lose a kit the model has already written.
    kit.save()

    # The PDF and the review are extras hanging off a kit that is already
    # written, so neither is allowed to fail it — each records why instead.
    note = render_kit_pdf(kit) or start_kit_validation(kit)

    # COMPLETED is written **last**, after the PDF exists and the review has
    # been handed over. The browser stops polling the moment this row and its
    # review are both terminal (`BrandKitSerializer.get_is_working`), so
    # finishing here before the review was linked would leave a student
    # looking at a kit with no PDF and no score until they reloaded.
    kit.validation_note = note
    kit.status = BrandKit.KitStatus.COMPLETED
    kit.completed_at = timezone.now()
    kit.save(update_fields=["validation_note", "status", "completed_at", "updated_at"])

    return kit


def _fail_kit(kit, message):
    kit.status = BrandKit.KitStatus.FAILED
    kit.error_message = message
    kit.completed_at = timezone.now()
    kit.save(update_fields=["status", "error_message", "completed_at", "updated_at"])


# ---------------------------------------------------------------------------
# The PDF
# ---------------------------------------------------------------------------

def _slug(value, fallback="athlete"):
    return "".join(ch if ch.isalnum() else "-" for ch in str(value or "").lower()).strip("-") or fallback


def kit_pdf_filename(kit):
    """What the file is called when somebody downloads it.

    A clean, human name, because this one ends up in a sponsor's inbox — it is
    deliberately *not* the name the file is stored under (see `_stored_pdf_name`).
    """
    return f"{_slug(kit.athlete_name)}-media-kit.pdf"


def _stored_pdf_name(kit):
    """What the file is called on disk.

    A random tail, for the reason `class_sessions` gives its notes documents
    one: the file lives in MEDIA_ROOT, which serves whatever it is asked for,
    so a guessable path would be a second way in that checks nothing while
    `BrandKitDocumentView` checks who is asking. This document carries a
    possibly-underage athlete's name, city, email and sometimes a phone
    number, so the path must not be derivable from any of them.
    """
    return f"{_slug(kit.athlete_name)}-media-kit-{secrets.token_hex(8)}.pdf"


def can_read_kit(user, kit):
    """Who may download this kit's PDF.

    Its owner, always — and an admin only once the student has asked us to
    pass it on, which is exactly the scope the introductions queue already
    enforces. One function so the queue and the download cannot disagree about
    what an admin is entitled to see.
    """
    if kit.student_id == user.id:
        return True
    return bool(
        getattr(user, "is_admin", False) and kit.intro_status != BrandKit.IntroStatus.NOT_SHARED
    )


def render_kit_pdf(kit):
    """Renders the kit and stores it on the row.

    Returns an empty string on success, or the sentence to show the student
    when there is no PDF — a renderer that is absent or that fell over costs
    a download and the automatic review, never the kit itself, which is on
    the screen either way.
    """
    if not kit_document.PDF_AVAILABLE:
        logger.warning("Brand kit %s has no PDF: reportlab is not installed", kit.pk)
        return "We couldn't build the PDF on this server, so the review didn't start automatically."

    buffer = io.BytesIO()
    try:
        kit_document.build_kit_pdf(kit, buffer)
    except Exception as exc:  # noqa: BLE001 - a layout failure must not fail the kit
        logger.exception("Brand kit %s PDF render failed: %s", kit.pk, exc)
        return "We couldn't build the PDF for this kit, so the review didn't start automatically."

    # A re-render replaces the file rather than leaving the old one in
    # MEDIA_ROOT: the row stops pointing at it, so nothing would ever clean it
    # up, and it is a document about a minor.
    if kit.pdf:
        kit.pdf.delete(save=False)
    kit.pdf.save(_stored_pdf_name(kit), ContentFile(buffer.getvalue()), save=True)
    return ""


# ---------------------------------------------------------------------------
# Validating it — the existing Brand Validator, pointed at our own PDF
# ---------------------------------------------------------------------------

def _review_context(kit):
    """The "about me" note the sponsor persona is given with the page.

    Built from the athlete's own answers rather than from the generated kit,
    so the critique is grounded in what they said about themselves even where
    the page failed to carry it across.
    """
    answers = kit.answers or {}
    header = " · ".join(
        part
        for part in (
            str(answers.get("sport") or "").strip(),
            str(answers.get("position") or "").strip(),
            f"Class of {str(answers.get('graduation_year')).strip()}"
            if str(answers.get("graduation_year") or "").strip()
            else "",
            str(answers.get("location") or "").strip(),
        )
        if part
    )
    why = str(answers.get("why_you") or "").strip()
    return "\n".join(part for part in (header, why) if part)[:1000]


def start_kit_validation(kit):
    """Starts a `MediaKitReview` on this kit's PDF and links it to the kit.

    Returns an empty string on success, or the sentence to show the student.
    The only expected failure is the one-review-at-a-time rule in
    `services.start_review`, which a student can hit by uploading a kit of
    their own while this one was generating — so it is reported rather than
    raised, and the portal offers the button again.
    """
    if not kit.pdf:
        return "This kit has no PDF yet, so there is nothing to review."

    try:
        with kit.pdf.open("rb") as handle:
            data = handle.read()
    except (OSError, ValueError) as exc:
        logger.warning("Brand kit %s could not read its own PDF: %s", kit.pk, exc)
        return "We couldn't read this kit's PDF, so the review didn't start."

    try:
        review = start_review(
            student=kit.student,
            file=ContentFile(data, name=kit_pdf_filename(kit)),
            original_name=kit_pdf_filename(kit),
            mime_type="application/pdf",
            athlete_context=_review_context(kit),
        )
    except MediaKitReviewError as exc:
        return str(exc)[:255]

    kit.review = review
    kit.validation_note = ""
    kit.save(update_fields=["review", "validation_note", "updated_at"])
    return ""


def revalidate_kit(kit):
    """The manual "review this kit" button.

    Re-renders the PDF first when there isn't one, so a kit generated on a
    machine that had no renderer — or before one was installed — becomes
    reviewable without being generated again.
    """
    if kit.status != BrandKit.KitStatus.COMPLETED:
        raise BrandKitError("This kit isn't finished yet.")

    if not kit.pdf:
        note = render_kit_pdf(kit)
        if note:
            raise BrandKitError(note)

    note = start_kit_validation(kit)
    if note:
        raise BrandKitError(note)
    return kit.review


# ---------------------------------------------------------------------------
# Matching it to sponsors
# ---------------------------------------------------------------------------

def match_readiness(kit):
    """`(is_ready, reason)` — whether this kit is good enough to take to a
    business, and the sentence to show when it is not.

    One function so the gate, the serializer's `can_match_sponsors` flag and
    the endpoint's refusal cannot disagree about what "good" means.
    """
    if kit.status != BrandKit.KitStatus.COMPLETED:
        return False, "Finish building your kit first."

    review = kit.review
    if review is None:
        return False, "Run the brand review on this kit first."
    if review.status == MediaKitReview.ReviewStatus.FAILED:
        # Distinct from "still running": a failed review is a button to press,
        # not something to wait for, and telling a student to wait for a run
        # that already ended leaves them watching a screen that never changes.
        return False, "Your brand review didn't finish. Run it again."
    if review.status != MediaKitReview.ReviewStatus.COMPLETED:
        return False, "Your brand review is still running."
    if review.is_media_kit is False:
        return False, "This kit didn't come out as a media kit. Rebuild it and review it again."
    if (review.overall_score or 0) < SPONSOR_MATCH_MIN_SCORE:
        return False, (
            f"Your kit scores {review.overall_score or 0}/100. Work through the fixes in your "
            f"review and get it to {SPONSOR_MATCH_MIN_SCORE} before taking it to a business."
        )
    return True, ""


def latest_match_run(kit):
    return kit.match_runs.first()


def start_sponsor_matching(kit):
    """Starts the matching job for a kit that has earned it."""
    is_ready, reason = match_readiness(kit)
    if not is_ready:
        raise BrandKitError(reason)

    reap_stale_match_runs(kit)
    if kit.match_runs.filter(status__in=_ACTIVE_RUN_STATUSES).exists():
        raise BrandKitError("We're already finding sponsor matches for this kit.")

    run = SponsorMatchRun.objects.create(brand_kit=kit, status=SponsorMatchRun.RunStatus.PENDING)
    threading.Thread(target=_run_matching_safe, args=(run.id,), daemon=True).start()
    return run


def _run_matching_safe(run_id):
    close_old_connections()
    try:
        _run_matching(run_id)
    except Exception as exc:  # noqa: BLE001 - same terminal-state rule as above
        logger.exception("Sponsor match run %s crashed", run_id)
        SponsorMatchRun.objects.filter(pk=run_id).update(
            status=SponsorMatchRun.RunStatus.FAILED,
            error_message=str(exc)[:500],
            completed_at=timezone.now(),
        )
    finally:
        close_old_connections()


def _run_matching(run_id):
    run = SponsorMatchRun.objects.select_related("brand_kit", "brand_kit__review").get(pk=run_id)
    run.status = SponsorMatchRun.RunStatus.PROCESSING
    run.started_at = timezone.now()
    run.save(update_fields=["status", "started_at", "updated_at"])

    kit = run.brand_kit
    provider = get_provider()
    prompt = sponsor_prompts.build_matches_prompt(kit, kit.review)

    try:
        result = call_provider_with_retry(
            provider,
            prompt,
            sponsor_prompts.RESPONSE_SCHEMA,
            timeout=MATCH_TIMEOUT_SECONDS,
            label=f"Sponsor match run {run_id}",
        )
    except ProviderQuotaError:
        _fail_run(run, "Sponsor matching is at capacity right now. Please try again a little later.")
        return
    except ProviderTransportError as exc:
        logger.warning("Sponsor match run %s gave up after transport errors: %s", run_id, exc)
        _fail_run(run, "We couldn't reach the matching service. Please try again in a moment.")
        return
    except ProviderError as exc:
        logger.error("Sponsor match run %s provider error: %s", run_id, exc)
        _fail_run(run, "The matching service couldn't work with this kit. Please try again.")
        return

    try:
        payload = json.loads(result.text)
    except (TypeError, ValueError) as exc:
        logger.error("Sponsor match run %s returned non-JSON: %s", run_id, exc)
        _fail_run(run, "The matches came back in an unreadable format. Please try again.")
        return

    try:
        fields = kit_validators.normalize_matches_payload(payload, kit=kit)
    except ValueError as exc:
        _fail_run(run, str(exc))
        return

    if not fields["matches"]:
        _fail_run(run, "We couldn't put together a shortlist for this kit. Please try again.")
        return

    for key, value in fields.items():
        setattr(run, key, value)
    run.status = SponsorMatchRun.RunStatus.COMPLETED
    run.provider = settings.AI_PROVIDER
    run.model_name = settings.AI_MODEL
    run.completed_at = timezone.now()
    run.error_message = ""
    run.save()
    return run


def _fail_run(run, message):
    run.status = SponsorMatchRun.RunStatus.FAILED
    run.error_message = message
    run.completed_at = timezone.now()
    run.save(update_fields=["status", "error_message", "completed_at", "updated_at"])


# ---------------------------------------------------------------------------
# Asking the team for an introduction
# ---------------------------------------------------------------------------

def share_with_team(kit, message=""):
    """Puts a good kit in front of the team so they can make introductions.

    The half of "we will connect them with the right companies" no model can
    do: the shortlist tells the athlete which doors to knock on, and this asks
    a person to open one. Idempotent — asking twice is a double-tap, not a
    second request — and notifying admins happens on commit so nobody is told
    about a share that rolled back.
    """
    is_ready, reason = match_readiness(kit)
    if not is_ready:
        raise BrandKitError(reason)

    if kit.intro_status != BrandKit.IntroStatus.NOT_SHARED:
        return kit

    with transaction.atomic():
        kit.intro_status = BrandKit.IntroStatus.REQUESTED
        kit.shared_at = timezone.now()
        kit.share_message = (message or "").strip()[:2000]
        kit.save(update_fields=["intro_status", "shared_at", "share_message", "updated_at"])
        transaction.on_commit(lambda: _notify_admins_of_share(kit))

    return kit


def _notify_admins_of_share(kit):
    admin_ids = UserModel.objects.filter(
        role=UserModel.Roles.ADMIN, account_status=UserModel.AccountStatus.ACTIVE
    ).values_list("id", flat=True)

    who = kit.student.name or kit.student.email
    score = kit.review.overall_score if kit.review else None

    create_notifications_for_users(
        admin_ids,
        verb="BRAND_KIT_SHARED",
        title=f"{who} asked to be introduced to sponsors",
        message=(
            f"{who}'s media kit scored {score}/100 and they've asked to be connected with "
            "businesses." if score is not None else f"{who} asked to be connected with businesses."
        ),
        related_object_type="brand_kit",
        related_object_id=kit.id,
    )


def set_intro_status(kit, *, status, team_notes=None):
    """The admin side: where an introduction request has got to.

    `team_notes` is shown back to the student, which is why it is the one
    thing an admin can write here — a request that is refused with silence is
    worse than one that is refused.
    """
    if status not in BrandKit.IntroStatus.values:
        raise BrandKitError("That isn't a valid status.")
    if kit.intro_status == BrandKit.IntroStatus.NOT_SHARED:
        raise BrandKitError("This student hasn't asked to be introduced.")

    kit.intro_status = status
    fields = ["intro_status", "updated_at"]
    if team_notes is not None:
        kit.team_notes = team_notes.strip()[:4000]
        fields.append("team_notes")
    kit.save(update_fields=fields)

    create_notifications_for_users(
        [kit.student_id],
        verb="BRAND_KIT_INTRO_UPDATED",
        title="Update on your sponsor introductions",
        message=kit.team_notes or kit.get_intro_status_display(),
        related_object_type="brand_kit",
        related_object_id=kit.id,
    )
    return kit
