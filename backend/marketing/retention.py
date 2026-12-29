"""Lifecycle follow-ups the client named, on the existing mail and catalog.

Pathway sticker prices are not changed. A seasonal sprint adds a 30-day
bundle at that same price. Timings the client named are 0–7, 14–30, 60–90,
and a 30-day sprint. The abandoned-cart follow-up runs on the same daily
command as the other notices, because this codebase has no separate scheduler.
"""

import functools
import logging
from datetime import timedelta
from decimal import Decimal
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from common.mail import send_branded_mail_in_background
from common.models import Status
from courses.models import Course
from lessons.models import Lesson
from live_sessions.models import LiveSession
from memberships.models import Membership
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment
from pathways.services import compute_bundle_total
from progress.models import CourseProgress
from student_onboarding.models import StudentOnboarding

from daily_drill.models import DrillOption, DrillQuestion

from .models import (
    ActivationPlan,
    AllAccessInvite,
    CourseUpgradeOffer,
    LearnerContact,
    MentorAddOn,
    PathwayCart,
    PathwayCredential,
    RefresherAttempt,
    RetentionNotice,
    SeasonalSprint,
    SprintEnrollment,
    TrialLessonAccess,
)
from .services import (
    _send,
    _student_name,
    learner_role,
    pathway_completion_percent,
    recommend_next_pathway,
)

logger = logging.getLogger(__name__)

SPRINT_DAYS = 30
MID_WINDOW_START = 14
MID_WINDOW_END = 30


def active_sprint(now=None):
    now = now or timezone.now()
    return (
        SeasonalSprint.objects.filter(is_active=True, starts_at__lte=now, ends_at__gte=now)
        .order_by("-starts_at")
        .first()
    )


def save_pathway_cart(user, pathway_ids):
    ids = []
    for value in pathway_ids or []:
        try:
            ids.append(int(value))
        except (TypeError, ValueError):
            continue
    cart, _ = PathwayCart.objects.update_or_create(
        user=user,
        defaults={
            "pathway_ids": ids,
            "recovered_at": None if ids else timezone.now(),
        },
    )
    if ids:
        cart.reminder_count = 0
        cart.last_reminded_at = None
        cart.recovered_at = None
        cart.save(update_fields=["reminder_count", "last_reminded_at", "recovered_at", "updated_at"])
    return cart


def mark_cart_recovered(user):
    PathwayCart.objects.filter(user=user, recovered_at__isnull=True).update(
        recovered_at=timezone.now()
    )


def _course_sum(pathways):
    total = Decimal("0.00")
    for pathway in pathways:
        amounts = PathwayCourse.objects.filter(
            pathway=pathway, course__status=Status.PUBLISHED
        ).values_list("course__amount", flat=True)
        total += sum((amount or Decimal("0") for amount in amounts), Decimal("0.00"))
    return total.quantize(Decimal("0.01"))


def _first_lesson(pathway):
    course_ids = list(
        PathwayCourse.objects.filter(pathway=pathway, course__status=Status.PUBLISHED)
        .order_by("order", "id")
        .values_list("course_id", flat=True)
    )
    if not course_ids:
        return None
    return (
        Lesson.objects.filter(module__course_id__in=course_ids)
        .select_related("module", "module__course")
        .order_by("module__order", "order", "id")
        .first()
    )


def grant_trial_lesson(user, pathway):
    lesson = _first_lesson(pathway)
    if lesson is None:
        return None
    grant, _ = TrialLessonAccess.objects.get_or_create(
        user=user,
        lesson_id=lesson.id,
        defaults={"pathway": pathway},
    )
    return grant


def trial_lesson_payload(user):
    grant = TrialLessonAccess.objects.filter(user=user).select_related("pathway").order_by("-created_at").first()
    if grant is None:
        return None
    lesson = Lesson.objects.filter(pk=grant.lesson_id).select_related("module", "module__course").first()
    if lesson is None:
        return None
    return {
        "lesson_id": lesson.id,
        "title": lesson.title,
        "description": lesson.description,
        "content_type": lesson.content_type,
        "content_data": lesson.content_data,
        "course": lesson.module.course.title,
        "pathway": grant.pathway.name,
        "pathway_slug": grant.pathway.slug,
    }


def consume_mentor_addon(user):
    now = timezone.now()
    from django.db.models import Q

    MentorAddOn.objects.filter(user=user, used_at__isnull=True).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gte=now)
    ).update(used_at=now)


def grant_mentor_addon(user, pathway_count):
    if pathway_count < 2 or pathway_count > 5:
        return None
    sprint = active_sprint()
    membership = Membership.objects.filter(user=user).first()
    expires_at = None
    if sprint:
        expires_at = sprint.ends_at
    elif membership and membership.is_current:
        expires_at = membership.current_period_end
    addon = MentorAddOn.objects.create(
        user=user,
        kind=MentorAddOn.Kind.ADVISOR_REVIEW,
        pathway_count=pathway_count,
        expires_at=expires_at,
    )
    frontend = settings.FRONTEND_URL.rstrip("/")
    _send(
        user,
        subject="Your Founding Advisor Review or live Q&A seat",
        heading="Your multi-pathway cart includes a mentor add-on",
        paragraphs=[
            f"Hi {_student_name(user)},",
            (
                "This cart keeps the pathway sticker prices and adds a Founding Advisor Review "
                "or a live Q&A seat. Book the advisor review, or join the next live session."
            ),
        ],
        action_url=f"{frontend}/studentportal/advisor",
        action_label="Book the advisor review",
    )
    return addon


def schedule_sprint_session(sprint):
    """Open the live seat the sprint bundles, on the existing War Room session."""
    if sprint.live_session_id:
        return sprint.live_session_id
    titles = {
        SeasonalSprint.Bundle.ACCOUNTABILITY: "Live accountability sprint",
        SeasonalSprint.Bundle.OFFICE_HOURS: "Sprint office hours",
        SeasonalSprint.Bundle.PORTFOLIO: "Resume and portfolio audit",
    }
    session = LiveSession.objects.create(
        title=f"{sprint.name}: {titles.get(sprint.bundle, sprint.name)}",
        description="Included with this seasonal sprint. Pathway sticker prices stay the same.",
        topic=sprint.get_bundle_display(),
        scheduled_at=sprint.starts_at if sprint.starts_at > timezone.now() else timezone.now(),
        status=LiveSession.SessionStatus.SCHEDULED,
    )
    sprint.live_session_id = session.id
    sprint.save(update_fields=["live_session_id", "updated_at"])
    return session.id


def enroll_active_sprint(user):
    sprint = active_sprint()
    if sprint is None:
        return None
    schedule_sprint_session(sprint)
    SprintEnrollment.objects.get_or_create(sprint=sprint, user=user)
    return sprint


def _drill_payload(question):
    if question is None:
        return None
    return {
        "id": question.id,
        "scenario": question.scenario,
        "guidelines": question.guidelines,
        "options": [
            {"id": option.id, "key": option.key, "text": option.text}
            for option in question.options.all()
        ],
    }


def diagnostic_question():
    return DrillQuestion.objects.filter(status=Status.PUBLISHED).order_by("id").first()


def diagnostic_payload(user):
    """The diagnostic question, plus this student's saved answer once they have one.

    Scores stay off the unanswered question, the same way a drill keeps its
    answer key until the attempt is in. After that the selected option and
    the strongest option travel with the question, so a reload still shows
    which move was picked.
    """
    from .models import ActivationPlan

    question = diagnostic_question()
    payload = _drill_payload(question)
    if payload is None or user is None or not getattr(user, "is_authenticated", False):
        return payload

    plan = ActivationPlan.objects.filter(user=user).first()
    if (
        plan is None
        or not plan.diagnostic_completed_at
        or not plan.diagnostic_option_id
        or plan.diagnostic_question_id != question.id
    ):
        return payload

    options = list(question.options.all())
    selected = next((option for option in options if option.id == plan.diagnostic_option_id), None)
    best = max(options, key=lambda option: option.score) if options else None
    payload["selected_option_id"] = plan.diagnostic_option_id
    payload["day1_drill_on"] = plan.day1_drill_on
    if best is not None:
        payload["best_option_id"] = best.id
    if selected is not None:
        payload["selected_score"] = selected.score
        payload["selected_impact"] = selected.impact
        payload["selected_rationale"] = selected.rationale
    return payload


def refresher_question():
    questions = list(DrillQuestion.objects.filter(status=Status.PUBLISHED).order_by("id"))
    if not questions:
        return None
    return questions[-1]


def submit_diagnostic(user, option_id):
    question = diagnostic_question()
    option = DrillOption.objects.filter(pk=option_id, question=question).first() if question else None
    if option is None:
        return None
    plan, _ = ActivationPlan.objects.get_or_create(user=user)
    plan.diagnostic_question_id = question.id
    plan.diagnostic_option_id = option.id
    plan.diagnostic_completed_at = timezone.now()
    # The diagnostic is what assigns Day 1. Purchase only opens the plan.
    plan.day1_drill_on = timezone.localdate()
    plan.save()
    return plan


def submit_refresher(user, option_id):
    question = refresher_question()
    option = DrillOption.objects.filter(pk=option_id, question=question).first() if question else None
    if option is None:
        return None
    return RefresherAttempt.objects.create(
        user=user,
        question_id=question.id,
        option_id=option.id,
        completed_at=timezone.now(),
    )


def save_weekly_hours(user, weekly_hours):
    try:
        hours = int(weekly_hours)
    except (TypeError, ValueError):
        return None
    # A week has 168 hours. The student picks the number; nothing here invents one.
    if hours < 1 or hours > 168:
        return None
    plan, _ = ActivationPlan.objects.get_or_create(user=user)
    plan.weekly_hours = hours
    plan.weekly_target = f"{hours} hour{'s' if hours != 1 else ''} a week"
    plan.save(update_fields=["weekly_hours", "weekly_target", "updated_at"])
    return plan


def save_coach_contact(user, coach_name, coach_email):
    contact, _ = LearnerContact.objects.update_or_create(
        user=user,
        defaults={
            "coach_name": (coach_name or "").strip(),
            "coach_email": (coach_email or "").strip(),
        },
    )
    return contact


def run_daily_followups():
    from .models import MarketingSetting
    from .services import catch_up_pathway_progress, send_reactivation_notices

    setting = MarketingSetting.load()
    today = timezone.localdate()
    if setting.last_followup_on == today:
        return False
    catch_up_pathway_progress()
    send_abandoned_cart_notices()
    send_mid_window_notices()
    send_sprint_digests()
    send_reactivation_notices()
    setting.last_followup_on = today
    setting.save(update_fields=["last_followup_on", "updated_at"])
    return True


def start_activation(user, pathway):
    plan = ActivationPlan.objects.filter(user=user).first()
    created = plan is None
    if created:
        plan = ActivationPlan.objects.create(
            user=user,
            pathway=pathway,
        )
    elif pathway and plan.pathway_id != pathway.id:
        plan.pathway = pathway
        plan.save(update_fields=["pathway", "updated_at"])
    if not created:
        return plan
    frontend = settings.FRONTEND_URL.rstrip("/")
    _send(
        user,
        subject="Your first week on Cool Nerds",
        heading="Start with a short diagnostic",
        paragraphs=[
            f"Hi {_student_name(user)},",
            (
                "Take the diagnostic quiz first. Your answer assigns the Day 1 Daily Drill. "
                "Then set your weekly hours and add the calendar reminder from your portal."
            ),
        ],
        action_url=f"{frontend}/pathways/diagnostic",
        action_label="Open the diagnostic",
    )
    return plan


def _calendar_start(user):
    plan = ActivationPlan.objects.filter(user=user).first()
    if plan and plan.reminder_set_at is None:
        plan.reminder_set_at = timezone.now()
        plan.save(update_fields=["reminder_set_at", "updated_at"])
    day = plan.day1_drill_on if plan and plan.day1_drill_on else timezone.localdate()
    clock = timezone.localtime(plan.reminder_set_at) if plan and plan.reminder_set_at else timezone.localtime()
    start = clock.replace(year=day.year, month=day.month, day=day.day, second=0, microsecond=0)
    return plan, start


def calendar_payload(user):
    """Weekly Daily Drill reminder: title, start date and time, weekly repeat."""
    plan, start = _calendar_start(user)
    end = start + timedelta(minutes=30)
    hours = plan.weekly_hours if plan else None
    detail = "Weekly reminder for your Daily Drill."
    if hours:
        detail = f"Weekly reminder for your Daily Drill. Weekly target: {hours} hours."
    stamp_start = start.strftime("%Y%m%dT%H%M%S")
    stamp_end = end.strftime("%Y%m%dT%H%M%S")
    zone = timezone.get_current_timezone_name()
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Cool Nerds//Activation//EN",
        "BEGIN:VEVENT",
        f"UID:drill-{user.id}@coolnerds",
        f"DTSTART;TZID={zone}:{stamp_start}",
        f"DTEND;TZID={zone}:{stamp_end}",
        "RRULE:FREQ=WEEKLY",
        "SUMMARY:Cool Nerds Daily Drill",
        f"DESCRIPTION:{detail}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    google = (
        "https://calendar.google.com/calendar/render?action=TEMPLATE"
        f"&text={quote('Cool Nerds Daily Drill')}"
        f"&dates={stamp_start}/{stamp_end}"
        f"&ctz={quote(zone)}"
        "&recur=RRULE:FREQ=WEEKLY"
        f"&details={quote(detail)}"
    )
    return {
        "ics": "\r\n".join(lines) + "\r\n",
        "google_url": google,
        "title": "Cool Nerds Daily Drill",
        "starts_at": start.isoformat(),
        "repeat": "WEEKLY",
    }


def calendar_ics(user):
    return calendar_payload(user)["ics"]


def parent_pathway_for_course(course):
    link = (
        PathwayCourse.objects.filter(course=course, pathway__is_custom=False, pathway__status=Status.PUBLISHED)
        .select_related("pathway")
        .order_by("pathway_id")
        .first()
    )
    return link.pathway if link else None


def note_single_course_purchase(user, course):
    owns_pathway = PathwayEnrollment.objects.filter(
        user=user,
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
        source=PathwayEnrollment.AccessSource.PURCHASE,
        pathway__pathway_courses__course=course,
    ).exists()
    if owns_pathway:
        return None
    pathway = parent_pathway_for_course(course)
    if pathway is None:
        return None
    offer, _ = CourseUpgradeOffer.objects.get_or_create(
        user=user,
        course_id=course.id,
        defaults={"pathway": pathway, "credit_amount": course.amount},
    )
    return offer


def apply_upgrade_credit(offer, price):
    if offer is None:
        return price, Decimal("0.00")
    credit = min(offer.credit_amount, price)
    return (price - credit).quantize(Decimal("0.01")), credit


def mark_upgrade_redeemed(offer):
    if offer is None:
        return
    offer.redeemed_at = timezone.now()
    offer.save(update_fields=["redeemed_at", "updated_at"])


def digest_recipients(user):
    addresses = [user.email] if user.email else []
    onboarding = StudentOnboarding.objects.filter(user=user).first()
    if onboarding:
        addresses.extend(onboarding.guardians.exclude(email="").values_list("email", flat=True))
    contact = LearnerContact.objects.filter(user=user).first()
    if contact and contact.coach_email:
        addresses.append(contact.coach_email)
    seen = set()
    unique = []
    for address in addresses:
        key = (address or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(address.strip())
    return unique


def send_term_digest(user, pathway):
    notice, created = RetentionNotice.objects.get_or_create(
        user=user,
        kind=RetentionNotice.Kind.TERM_DIGEST,
        reference=str(pathway.id),
        defaults={"sent_at": timezone.now()},
    )
    if not created:
        return False
    percent = pathway_completion_percent(user, pathway)
    nxt = recommend_next_pathway(user, pathway)
    role = learner_role(user, pathway)
    recommendation = (
        f"Recommended next pathway for a {role}: {nxt.name}."
        if nxt
        else "No further catalog pathway is open right now."
    )
    frontend = settings.FRONTEND_URL.rstrip("/")
    for address in digest_recipients(user):
        send_branded_mail_in_background(
            subject=f"Progress digest: {pathway.name}",
            recipient_list=[address],
            heading="End-of-term progress",
            paragraphs=[
                f"{_student_name(user)} is {percent:.0f}% through {pathway.name}.",
                recommendation,
            ],
            action_url=f"{frontend}/pathways/{nxt.slug}" if nxt else f"{frontend}/pathways",
            action_label="Open the recommended pathway" if nxt else "View pathways",
            fail_silently=True,
        )
    return True


def _never_undoes_a_purchase(follow_up):
    """Make a post-purchase follow-up unable to cost somebody what they bought.

    These three hooks run **inside the transaction that grants a purchase** —
    `payments.services.fulfil_payment` calls the checkout service, which calls
    one of these on its way out — and what they do is the lifecycle work around
    a sale rather than the sale itself: a cart marked recovered, a mentor
    add-on, a sprint enrolment, an activation plan and the welcome mail. None
    of it is what the buyer paid for.

    Left to raise, any of them takes the enrolment down with it. The buyer is
    charged by Stripe, the grant is rolled back, and the payment is filed as a
    fulfilment failure waiting on an admin — the most expensive possible
    outcome for a mentor add-on that could not be written. So a failure here is
    logged and swallowed, the rule `rewards.points.maybe_award_quiz_score_points`
    already follows for the same reason: a rewards outage must not be what
    makes a student's marks fail.

    The savepoint is what makes swallowing *safe* rather than merely quiet.
    Inside an outer `atomic()` block a database error marks the whole
    transaction as unusable, so catching the exception without one would leave
    the grant unable to commit anyway and raise `TransactionManagementError` on
    the next query — the enrolment would still be lost, just further from the
    cause.
    """

    @functools.wraps(follow_up)
    def _guarded(*args, **kwargs):
        try:
            with transaction.atomic():
                return follow_up(*args, **kwargs)
        except Exception:  # noqa: BLE001 - never the reason a purchase is lost
            logger.exception(
                "The %s follow-up failed. The purchase itself stands.",
                follow_up.__name__,
            )
            return None

    return _guarded


@_never_undoes_a_purchase
def after_pathway_checkout(user, enrolled_pathways):
    if not enrolled_pathways:
        return
    mark_cart_recovered(user)
    count = len(enrolled_pathways)
    grant_mentor_addon(user, count)
    enroll_active_sprint(user)
    first_id = enrolled_pathways[0]["pathway_id"]
    pathway = Pathway.objects.filter(pk=first_id).first()
    start_activation(user, pathway)


@_never_undoes_a_purchase
def after_course_checkout(user, enrolled):
    if not enrolled:
        return
    course = Course.objects.filter(pk=enrolled[0]["course_id"]).first()
    if course is None:
        return
    note_single_course_purchase(user, course)
    pathway = parent_pathway_for_course(course)
    start_activation(user, pathway)


@_never_undoes_a_purchase
def after_membership_checkout(user):
    """The membership half of the pair above.

    It exists so `memberships.services.checkout_membership` reaches its
    follow-up through the same guard its two siblings do, rather than calling
    `enroll_active_sprint` and `start_activation` itself and being the one
    checkout a failed welcome mail can still roll back.
    """
    enroll_active_sprint(user)
    start_activation(user, None)


def send_abandoned_cart_notices():
    sent = 0
    frontend = settings.FRONTEND_URL.rstrip("/")
    carts = PathwayCart.objects.filter(recovered_at__isnull=True).exclude(pathway_ids=[]).select_related("user")
    for cart in carts:
        if cart.reminder_count >= 2:
            continue
        pathways = list(
            Pathway.objects.filter(id__in=cart.pathway_ids, status=Status.PUBLISHED, is_custom=False)
        )
        if not pathways:
            continue
        course_sum = _course_sum(pathways)
        bundle_total, discount = compute_bundle_total(pathways)
        step = cart.reminder_count + 1
        trial_line = ""
        if step == 2:
            grant = grant_trial_lesson(cart.user, pathways[0])
            if grant:
                trial_line = " A 1-lesson trial is open on your account."
        _send(
            cart.user,
            subject="Your pathway cart is still saved",
            heading="Single courses compared with the pathway",
            paragraphs=[
                f"Hi {_student_name(cart.user)},",
                (
                    f"Buying the courses one by one is ${course_sum:.2f}. "
                    f"The pathway cart is ${bundle_total:.2f}"
                    + (f" after the {discount:.0f}% bundle ladder." if discount else ".")
                    + " Pathway sticker prices are unchanged."
                    + trial_line
                ),
            ],
            action_url=(
                f"{frontend}/pathways/trial" if step == 2 else f"{frontend}/pathways"
            ),
            action_label="Open the trial lesson" if step == 2 else "Return to your cart",
        )
        cart.reminder_count = step
        cart.last_reminded_at = timezone.now()
        cart.save(update_fields=["reminder_count", "last_reminded_at", "updated_at"])
        sent += 1
    return sent


def send_mid_window_notices():
    now = timezone.now()
    start = now - timedelta(days=MID_WINDOW_END)
    end = now - timedelta(days=MID_WINDOW_START)
    sent = 0
    enrollments = PathwayEnrollment.objects.filter(
        source=PathwayEnrollment.AccessSource.PURCHASE,
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
        enrolled_at__gte=start,
        enrolled_at__lte=end,
        pathway__is_custom=False,
    ).select_related("user", "pathway")
    frontend = settings.FRONTEND_URL.rstrip("/")
    for enrollment in enrollments:
        percent = pathway_completion_percent(enrollment.user, enrollment.pathway)
        _, created = RetentionNotice.objects.get_or_create(
            user=enrollment.user,
            kind=RetentionNotice.Kind.MID_WINS,
            reference=str(enrollment.pathway_id),
            defaults={"sent_at": now},
        )
        if created:
            _send(
                enrollment.user,
                subject=f"Your wins so far in {enrollment.pathway.name}",
                heading="Mid-pathway wins",
                paragraphs=[
                    f"Hi {_student_name(enrollment.user)},",
                    f"You are {percent:.0f}% through {enrollment.pathway.name}.",
                ],
                action_url=f"{frontend}/studentportal/courses",
                action_label="Continue learning",
            )
            sent += 1

    offers = CourseUpgradeOffer.objects.filter(
        redeemed_at__isnull=True,
        created_at__gte=start,
        created_at__lte=end,
    ).select_related("user", "pathway")
    for offer in offers:
        _, created = RetentionNotice.objects.get_or_create(
            user=offer.user,
            kind=RetentionNotice.Kind.UPGRADE,
            reference=str(offer.course_id),
            defaults={"sent_at": now},
        )
        if not created:
            continue
        due = (offer.pathway.base_price - offer.credit_amount).quantize(Decimal("0.01"))
        _send(
            offer.user,
            subject=f"Upgrade to {offer.pathway.name}",
            heading="Your course credit can open the parent pathway",
            paragraphs=[
                f"Hi {_student_name(offer.user)},",
                (
                    f"The ${offer.credit_amount:.2f} you paid for the single course applies to "
                    f"{offer.pathway.name}. The pathway sticker stays ${offer.pathway.base_price:.2f}; "
                    f"the amount due is ${due:.2f}."
                ),
            ],
            action_url=f"{frontend}/pathways/{offer.pathway.slug}",
            action_label="Upgrade with course credit",
        )
        sent += 1
    return sent


def send_sprint_digests():
    now = timezone.now()
    sent = 0
    ended = SeasonalSprint.objects.filter(ends_at__lte=now)
    for sprint in ended:
        for row in SprintEnrollment.objects.filter(sprint=sprint).select_related("user"):
            enrollment = (
                PathwayEnrollment.objects.filter(
                    user=row.user,
                    status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
                    pathway__is_custom=False,
                )
                .select_related("pathway")
                .first()
            )
            if enrollment is None:
                continue
            if send_term_digest(row.user, enrollment.pathway):
                sent += 1
    return sent


def next_live_session():
    return (
        LiveSession.objects.filter(
            status=LiveSession.SessionStatus.SCHEDULED,
            scheduled_at__gte=timezone.now(),
        )
        .order_by("scheduled_at")
        .first()
    )


def impact_snapshot():
    students = get_user_model().objects.filter(role="STUDENT")
    enrollments = PathwayEnrollment.objects.filter(
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
        pathway__is_custom=False,
    )
    percents = []
    for enrollment in enrollments.select_related("user", "pathway")[:500]:
        percents.append(pathway_completion_percent(enrollment.user, enrollment.pathway))
    average = (
        (sum(percents, Decimal("0")) / Decimal(len(percents))).quantize(Decimal("0.01"))
        if percents
        else Decimal("0.00")
    )
    seniors = StudentOnboarding.objects.filter(grade_level=12).count()
    return {
        "students": students.count(),
        "active_pathway_enrollments": enrollments.count(),
        "average_completion": str(average),
        "course_readiness_badges": CourseProgress.objects.filter(is_completed=True).count(),
        "pathway_credentials": PathwayCredential.objects.count(),
        "graduating_seniors": seniors,
    }


def invite_graduating_families():
    frontend = settings.FRONTEND_URL.rstrip("/")
    year = timezone.now().year
    rows = StudentOnboarding.objects.filter(grade_level=12).select_related("user")
    rows = list(rows) + list(
        StudentOnboarding.objects.filter(expected_graduation_year=year)
        .exclude(grade_level=12)
        .select_related("user")
    )
    sent = 0
    seen = set()
    for onboarding in rows:
        user = onboarding.user
        if user.id in seen:
            continue
        seen.add(user.id)
        if AllAccessInvite.objects.filter(user=user).exists():
            continue
        for address in digest_recipients(user):
            send_branded_mail_in_background(
                subject="Continue with Cool Nerds Team Access",
                recipient_list=[address],
                heading="Team Access for the next step",
                paragraphs=[
                    (
                        f"{_student_name(user)} can continue after this season on consumer Team Access. "
                        "Pathway sticker prices stay the same."
                    )
                ],
                action_url=f"{frontend}/pricing",
                action_label="View Team Access",
                fail_silently=True,
            )
            AllAccessInvite.objects.create(user=user, sent_at=timezone.now(), recipient=address)
            sent += 1
    return sent
