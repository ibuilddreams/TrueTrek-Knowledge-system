"""Retention offers that sit on the existing dummy checkout and branded mail.

Pathway sticker prices are never changed here. A discount is a cart rule, a
completion voucher, a referral pass, a sponsor code, or posted account credit.
"""

import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from common.mail import send_branded_mail_in_background
from common.models import Status
from memberships.catalog import plan_price
from memberships.models import Membership
from enrollments.models import Enrollment
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment
from pathways.services import catalog_pathways
from progress.models import CourseProgress, LearningActivity

from .models import (
    AccountCredit,
    ActivationPlan,
    CourseUpgradeOffer,
    MarketingSetting,
    MentorAddOn,
    MilestoneSms,
    PathwayCart,
    PathwayCompletionVoucher,
    PathwayCredential,
    PathwayMilestoneNotice,
    ReactivationNotice,
    ReferralAttribution,
    ReferralCode,
    LearnerContact,
    SeasonalSprint,
    SponsorCode,
    SponsorRedemption,
    SprintEnrollment,
    TrialLessonAccess,
)

MILESTONES = (20, 50, 80, 100)


class MarketingError(Exception):
    """A code or offer couldn't be applied as asked (surfaced as a 400)."""


def _code(prefix):
    return f"{prefix}{secrets.token_hex(4).upper()}"


def settings_row():
    return MarketingSetting.load()


def referral_code_for(user):
    existing = ReferralCode.objects.filter(user=user).first()
    if existing:
        return existing
    for _ in range(8):
        code = _code("REF")
        if not ReferralCode.objects.filter(code=code).exists():
            return ReferralCode.objects.create(user=user, code=code)
    raise MarketingError("Couldn't issue a referral code. Please try again.")


def attach_referral(user, raw_code):
    code = (raw_code or "").strip().upper()
    if not code:
        return None
    if user.role != user.Roles.STUDENT:
        raise MarketingError("Referral codes are for student accounts.")
    referral = ReferralCode.objects.filter(code=code).select_related("user").first()
    if referral is None:
        raise MarketingError("That referral code is not valid.")
    if referral.user_id == user.id:
        raise MarketingError("You cannot use your own referral code.")
    attribution, created = ReferralAttribution.objects.get_or_create(
        referred=user,
        defaults={"referrer": referral.user, "code": referral.code},
    )
    if not created and attribution.referrer_id != referral.user_id:
        raise MarketingError("This account is already linked to a referral.")
    return attribution


def credit_balance(user):
    total = AccountCredit.objects.filter(user=user).aggregate(total=Sum("remaining"))["total"]
    return total or Decimal("0.00")


def apply_account_credit(user, amount):
    """Spend posted credit against a checkout total. Returns the amount used."""
    due = Decimal(amount).quantize(Decimal("0.01"))
    if due <= 0:
        return Decimal("0.00")
    used = Decimal("0.00")
    with transaction.atomic():
        rows = list(
            AccountCredit.objects.select_for_update()
            .filter(user=user, remaining__gt=0)
            .order_by("created_at", "id")
        )
        for row in rows:
            if used >= due:
                break
            take = min(row.remaining, due - used)
            row.remaining = (row.remaining - take).quantize(Decimal("0.01"))
            row.save(update_fields=["remaining", "updated_at"])
            used += take
    return used.quantize(Decimal("0.01"))


def pathway_completion_percent(student, pathway):
    """Mean completion of the pathway courses this student can actually open.

    Purchase enrolls published courses that have an instructor. A published
    course with no instructor stays closed, so counting it as 0% would keep a
    finished pathway below the 20/50/80/100 mail marks. The portal card uses the
    same enrolled-course average.
    """
    course_ids = list(
        PathwayCourse.objects.filter(
            pathway=pathway, course__status=Status.PUBLISHED
        ).values_list("course_id", flat=True)
    )
    if not course_ids:
        return Decimal("0.00")
    enrolled_ids = list(
        Enrollment.objects.filter(
            student=student,
            course_id__in=course_ids,
            status__in=(
                Enrollment.EnrollmentStatus.ACTIVE,
                Enrollment.EnrollmentStatus.COMPLETED,
            ),
        ).values_list("course_id", flat=True)
    )
    if not enrolled_ids:
        return Decimal("0.00")
    percents = {
        row.course_id: row.completion_percentage
        for row in CourseProgress.objects.filter(
            student=student, course_id__in=enrolled_ids
        )
    }
    total = sum((percents.get(course_id) or Decimal("0")) for course_id in enrolled_ids)
    return (total / Decimal(len(enrolled_ids))).quantize(Decimal("0.01"))


def learner_role(user, pathway=None):
    """Role the cross-sell uses: the pathway's audience, then the application."""
    slug = ""
    if pathway is not None and pathway.primary_audience_id:
        slug = pathway.primary_audience.slug
    role_by_audience = {
        "student-athletes": "student-athlete",
        "coaches": "coach",
        "parents": "parent",
        "entrepreneurs": "entrepreneur",
        "cool-nerds": "student",
    }
    if slug in role_by_audience:
        role = role_by_audience[slug]
    else:
        role = "student"
    name = (pathway.name if pathway is not None else "").lower()
    if "trade" in name:
        return "trade learner"
    onboarding = getattr(user, "student_onboarding", None)
    if onboarding is None:
        from student_onboarding.models import StudentOnboarding

        onboarding = StudentOnboarding.objects.filter(user=user).first()
    if onboarding is not None:
        interest = (onboarding.interest_pathway or "").lower()
        if "trade" in interest:
            return "trade learner"
        if onboarding.grade_level == 15:
            return "adult/post-50"
    if "post-sport" in name or "financial literacy" in name and role == "student":
        if onboarding is not None and onboarding.grade_level == 15:
            return "adult/post-50"
    return role


def _pathway_matching(available, *needles):
    for pathway in available.order_by("name", "id"):
        haystack = pathway.name.lower()
        if all(needle in haystack for needle in needles):
            return pathway
    for pathway in available.order_by("name", "id"):
        haystack = pathway.name.lower()
        if any(needle in haystack for needle in needles):
            return pathway
    return None


def recommend_next_pathway(user, source_pathway):
    owned_ids = PathwayEnrollment.objects.filter(
        user=user, status=PathwayEnrollment.EnrollmentStatus.ACTIVE
    ).values_list("pathway_id", flat=True)
    available = catalog_pathways().filter(status=Status.PUBLISHED).exclude(id__in=owned_ids)
    source_name = source_pathway.name.lower()
    # Client pairing: NIL/recruiting or career transition with financial literacy.
    if "recruit" in source_name or "nil" in source_name or "post-sport" in source_name or "career" in source_name:
        paired = _pathway_matching(available.exclude(id=source_pathway.id), "financial literacy")
        if paired:
            return paired
    if "financial literacy" in source_name:
        paired = _pathway_matching(available.exclude(id=source_pathway.id), "recruit")
        if paired is None:
            paired = _pathway_matching(available.exclude(id=source_pathway.id), "post-sport")
        if paired:
            return paired

    role = learner_role(user, source_pathway)
    role_needles = {
        "student-athlete": ("recruit", "athlete"),
        "coach": ("coach",),
        "parent": ("parent",),
        "entrepreneur": ("business", "entrepreneur", "gaming"),
        "trade learner": ("trade",),
        "adult/post-50": ("financial literacy", "post-sport", "ai fluency"),
        "student": ("college", "high school", "preparatory"),
    }
    for needle in role_needles.get(role, ()):
        matched = _pathway_matching(available.exclude(id=source_pathway.id), needle)
        if matched:
            return matched

    audience_ids = list(source_pathway.audiences.values_list("id", flat=True))
    if source_pathway.primary_audience_id:
        primary = (
            available.filter(primary_audience_id=source_pathway.primary_audience_id)
            .exclude(id=source_pathway.id)
            .order_by("name", "id")
            .first()
        )
        if primary:
            return primary
    if audience_ids:
        shared = (
            available.filter(audiences__in=audience_ids)
            .exclude(id=source_pathway.id)
            .distinct()
            .order_by("name", "id")
            .first()
        )
        if shared:
            return shared
    return available.exclude(id=source_pathway.id).order_by("name", "id").first()


def phone_on_file(user):
    profile = getattr(user, "profile", None)
    if profile is not None and profile.phone_number:
        return profile.phone_number
    from student_onboarding.models import StudentOnboarding

    onboarding = StudentOnboarding.objects.filter(user=user).first()
    if onboarding and onboarding.phone_number:
        return onboarding.phone_number
    return ""


def record_milestone_sms(user, pathway, milestone, body):
    phone = phone_on_file(user)
    if not phone:
        return None
    sms, _ = MilestoneSms.objects.get_or_create(
        user=user,
        pathway=pathway,
        milestone=milestone,
        defaults={"phone_number": phone, "body": body},
    )
    return sms


def issue_pathway_credential(user, pathway, percent):
    existing = PathwayCredential.objects.filter(user=user, pathway=pathway).first()
    if existing:
        return existing
    for _ in range(8):
        code = _code("CRED")
        if not PathwayCredential.objects.filter(code=code).exists():
            return PathwayCredential.objects.create(
                user=user,
                pathway=pathway,
                code=code,
                completion_percent=percent,
                issued_at=timezone.now(),
            )
    return None


def _student_name(user):
    return user.name or user.first_name or user.username


def _send(user, subject, heading, paragraphs, action_url, action_label):
    """One lifecycle email to one learner, and never on the caller's clock.

    Every retention and offer mail in this app goes through here, and several
    of the callers are reached from a checkout — `start_activation` is called
    by all three of `pathways.services.checkout_pathways`,
    `enrollments.services.purchase_courses` and
    `memberships.services.checkout_membership`, which in turn run inside
    `payments.services.fulfil_payment`, inside the transaction that grants
    what somebody just paid for. An SMTP round trip there is ~10 seconds of a
    buyer's own request; a worker killed in the middle of one loses the
    purchase. See `common.mail.send_branded_mail_in_background`.
    """
    if not user.email:
        return
    send_branded_mail_in_background(
        subject=subject,
        recipient_list=[user.email],
        heading=heading,
        paragraphs=paragraphs,
        action_url=action_url,
        action_label=action_label,
        fail_silently=True,
    )


def issue_completion_voucher(user, pathway):
    setting = settings_row()
    existing = PathwayCompletionVoucher.objects.filter(user=user, source_pathway=pathway).first()
    if existing:
        return existing
    target = recommend_next_pathway(user, pathway)
    if target is None:
        return None
    for _ in range(8):
        code = _code("NEXT")
        if not PathwayCompletionVoucher.objects.filter(code=code).exists():
            voucher = PathwayCompletionVoucher.objects.create(
                user=user,
                source_pathway=pathway,
                target_pathway=target,
                code=code,
                discount_percent=setting.completion_voucher_percent,
            )
            credential = issue_pathway_credential(
                user, pathway, pathway_completion_percent(user, pathway)
            )
            credential_line = (
                f" Your printable credential code is {credential.code}."
                if credential
                else ""
            )
            _send(
                user,
                subject=f"You unlocked {voucher.discount_percent:.0f}% off {target.name}",
                heading="Your next pathway is ready",
                paragraphs=[
                    f"Hi {_student_name(user)},",
                    (
                        f"You completed {setting.completion_threshold:.0f}% of {pathway.name}. "
                        f"Use code {voucher.code} for {voucher.discount_percent:.0f}% off "
                        f"{target.name}. Pathway prices stay the same — this voucher is the offer."
                        f"{credential_line}"
                    ),
                ],
                action_url=f"{settings.FRONTEND_URL.rstrip('/')}/pathways/{target.slug}",
                action_label="Open the next pathway",
            )
            from .retention import send_term_digest

            send_term_digest(user, pathway)
            return voucher
    return None


def evaluate_pathway_progress(student, course):
    """Send 20/50/80/100 emails and issue the 80% voucher for purchased pathways."""
    if student is None or not getattr(student, "is_student", False):
        return
    setting = settings_row()
    enrollments = PathwayEnrollment.objects.filter(
        user=student,
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
        source=PathwayEnrollment.AccessSource.PURCHASE,
        pathway__pathway_courses__course=course,
        pathway__is_custom=False,
    ).select_related("pathway")
    frontend = settings.FRONTEND_URL.rstrip("/")
    for enrollment in enrollments:
        pathway = enrollment.pathway
        percent = pathway_completion_percent(student, pathway)
        for milestone in MILESTONES:
            if percent < Decimal(milestone):
                continue
            notice, created = PathwayMilestoneNotice.objects.get_or_create(
                user=student,
                pathway=pathway,
                milestone=milestone,
                defaults={"sent_at": timezone.now()},
            )
            if not created:
                continue
            if milestone >= 100:
                body = f"You finished {pathway.name}."
            else:
                body = (
                    f"You are {percent:.0f}% through {pathway.name}. "
                    "Keep going — the next pathway offer unlocks at "
                    f"{setting.completion_threshold:.0f}%."
                )
            _send(
                student,
                subject=f"{pathway.name}: {milestone}% complete",
                heading=f"{milestone}% of {pathway.name}",
                paragraphs=[f"Hi {_student_name(student)},", body],
                action_url=f"{frontend}/studentportal/courses",
                action_label="Continue learning",
            )
            record_milestone_sms(student, pathway, milestone, body)
        if (
            enrollment.source == PathwayEnrollment.AccessSource.PURCHASE
            and percent >= setting.completion_threshold
        ):
            issue_completion_voucher(student, pathway)


def evaluate_course_progress(student, course):
    try:
        evaluate_pathway_progress(student, course)
    except Exception:
        # Progress itself already saved. A mail or offer failure must not
        # undo the lesson the student just finished.
        return


def upgrade_credit_for_checkout(user, pathways):
    if len(pathways) != 1:
        return None
    return CourseUpgradeOffer.objects.filter(
        user=user, pathway=pathways[0], redeemed_at__isnull=True
    ).first()


def voucher_discount_for_checkout(user, pathways, voucher_code=None):
    """50% off the complementary pathway when it is the only one in the cart.

    A multi-pathway cart already has the bundle ladder. The voucher stays
    unused in that case so the two offers are not stacked.
    """
    if len(pathways) != 1:
        if voucher_code:
            raise MarketingError(
                "The completion voucher applies when you buy the recommended pathway on its own."
            )
        return None
    pathway = pathways[0]
    voucher = PathwayCompletionVoucher.objects.filter(
        user=user, target_pathway=pathway, redeemed_at__isnull=True
    ).first()
    if voucher_code:
        code = voucher_code.strip().upper()
        voucher = PathwayCompletionVoucher.objects.filter(user=user, code=code).first()
        if voucher is None or voucher.redeemed_at:
            raise MarketingError("That completion voucher is not valid.")
        if voucher.target_pathway_id != pathway.id:
            raise MarketingError("That voucher is for a different pathway.")
    return voucher


def mark_voucher_redeemed(voucher):
    if voucher is None:
        return
    voucher.redeemed_at = timezone.now()
    voucher.save(update_fields=["redeemed_at", "updated_at"])


def referral_pass_for_purchase(user, courses, referral_code=None):
    if referral_code:
        attach_referral(user, referral_code)
    attribution = ReferralAttribution.objects.filter(referred=user).first()
    if attribution is None or attribution.course_pass_redeemed_at:
        if referral_code:
            raise MarketingError("This referral pass has already been used.")
        return None
    if len(courses) != 1:
        if referral_code:
            raise MarketingError("The referral pass covers one course.")
        return None
    # The pass takes $20 off one course, whatever that course costs.
    return attribution


def preview_referral_pass(user, course_id, raw_code=None):
    """Say whether this referral can take $20 off the course, without saving it."""
    from courses.models import Course

    course = Course.objects.filter(pk=course_id).first()
    if course is None:
        raise MarketingError("This course could not be found.")

    code = (raw_code or "").strip().upper()
    attribution = ReferralAttribution.objects.filter(referred=user).first()
    if code:
        if user.role != user.Roles.STUDENT:
            raise MarketingError("Referral codes are for student accounts.")
        referral = ReferralCode.objects.filter(code=code).select_related("user").first()
        if referral is None:
            raise MarketingError("That referral code is not valid.")
        if referral.user_id == user.id:
            raise MarketingError("You cannot use your own referral code.")
        if attribution and attribution.referrer_id != referral.user_id:
            raise MarketingError("This account is already linked to a referral.")
    elif attribution is None:
        raise MarketingError("Enter a referral code.")

    if attribution and attribution.course_pass_redeemed_at:
        raise MarketingError("This referral pass has already been used.")

    limit = settings_row().referral_course_pass_amount
    discount = min(limit, course.amount)
    payable = (course.amount - discount).quantize(Decimal("0.01"))
    return {
        "valid": True,
        "course_amount": str(course.amount),
        "discount_amount": str(discount),
        "payable_amount": str(payable),
    }


def redeem_referral_pass(attribution, course):
    if attribution is None:
        return
    attribution.course_pass_redeemed_at = timezone.now()
    attribution.course_pass_course_id = course.id
    attribution.save(
        update_fields=["course_pass_redeemed_at", "course_pass_course_id", "updated_at"]
    )


def note_paid_conversion(user, kind):
    attribution = ReferralAttribution.objects.filter(
        referred=user, converted_at__isnull=True
    ).select_related("referrer").first()
    if attribution is None:
        return
    attribution.converted_at = timezone.now()
    attribution.conversion_kind = kind
    attribution.save(update_fields=["converted_at", "conversion_kind", "updated_at"])
    amount = settings_row().referrer_credit_amount
    if amount:
        AccountCredit.objects.create(
            user=attribution.referrer,
            amount=amount,
            remaining=amount,
            reason="REFERRAL",
            referral=attribution,
        )
    _send(
        attribution.referrer,
        subject="Your referral just joined Cool Nerds",
        heading="Your friend bought a pathway or membership",
        paragraphs=[
            f"Hi {_student_name(attribution.referrer)},",
            (
                "Someone you referred bought a pathway or membership. "
                + (
                    f"${amount:.2f} account credit is now on your account for your next pathway or membership."
                    if amount
                    else "Account credit for that purchase will post once the credit amount is set."
                )
            ),
        ],
        action_url=f"{settings.FRONTEND_URL.rstrip('/')}/pricing",
        action_label="View pricing",
    )


def sponsor_code_for_checkout(user, plan, interval, raw_code):
    code = (raw_code or "").strip().upper()
    if not code:
        return None
    sponsor = SponsorCode.objects.filter(code=code).first()
    if sponsor is None or not sponsor.is_active:
        raise MarketingError("That sponsor code is not valid.")
    if sponsor.seat == SponsorCode.Seat.GOLD and plan != Membership.Plan.PERSONAL:
        raise MarketingError("A Gold seat opens the Personal plan.")
    if sponsor.seat == SponsorCode.Seat.LEGACY and plan != Membership.Plan.ALL_ACCESS:
        raise MarketingError("A Legacy seat opens Team Access.")
    if sponsor.expires_at and sponsor.expires_at <= timezone.now():
        raise MarketingError("That sponsor code has expired.")
    if sponsor.redemption_count >= sponsor.max_redemptions:
        raise MarketingError("That sponsor code has already been used.")
    if sponsor.plan != plan or sponsor.interval != interval:
        raise MarketingError("That sponsor code is for a different membership.")
    if SponsorRedemption.objects.filter(sponsor_code=sponsor, user=user).exists():
        raise MarketingError("You have already used that sponsor code.")
    return sponsor


def sponsor_price(sponsor, plan, interval):
    price = plan_price(plan, interval)
    discounted = price * (Decimal("1") - sponsor.discount_percent / Decimal("100"))
    return discounted.quantize(Decimal("0.01"))


def record_sponsor_redemption(user, sponsor, price_paid):
    if sponsor is None:
        return
    SponsorRedemption.objects.create(
        sponsor_code=sponsor, user=user, price_paid=price_paid
    )
    sponsor.redemption_count = sponsor.redemptions.count()
    sponsor.save(update_fields=["redemption_count", "updated_at"])


def _day1_drill_complete(user, day1_on):
    """Day 1 is done when the student finishes a Daily Drill on or after that day."""
    if not day1_on:
        return False
    from daily_drill.models import AIDrillGeneration, AdminDrillProgress, DrillAttempt

    if DrillAttempt.objects.filter(student=user, attempt_date__gte=day1_on).exists():
        return True
    if AIDrillGeneration.objects.filter(
        student=user, is_completed=True, drill_date__gte=day1_on
    ).exists():
        return True
    return AdminDrillProgress.objects.filter(
        student=user,
        status=AdminDrillProgress.ProgressStatus.COMPLETED,
        schedule__scheduled_date__gte=day1_on,
    ).exists()


def _visible_trial(user, trial, cart):
    """The 1-lesson trial belongs to an unrecovered abandoned cart.

    After the student buys the pathway, the dashboard stops offering it.
    """
    if trial is None:
        return None
    if cart is not None and cart.recovered_at is not None:
        return None
    # Students who already have a pathway do not see the trial card.
    has_pathway = PathwayEnrollment.objects.filter(
        user=user,
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
    ).exists()
    if has_pathway:
        return None
    return {"lesson_id": trial.lesson_id, "pathway": trial.pathway.name}


def marketing_snapshot(user):
    code = referral_code_for(user)
    attribution = ReferralAttribution.objects.filter(referred=user).first()
    vouchers = list(
        PathwayCompletionVoucher.objects.filter(user=user, redeemed_at__isnull=True)
        .select_related("target_pathway", "source_pathway")
        .order_by("-created_at")
    )
    setting = settings_row()
    membership = Membership.objects.filter(user=user).first()
    credentials = list(
        PathwayCredential.objects.filter(user=user).select_related("pathway").order_by("-issued_at")
    )
    from django.db.models import Q

    addon = (
        MentorAddOn.objects.filter(user=user, used_at__isnull=True)
        .filter(Q(expires_at__isnull=True) | Q(expires_at__gte=timezone.now()))
        .order_by("-created_at")
        .first()
    )
    sprint = (
        SeasonalSprint.objects.filter(is_active=True, starts_at__lte=timezone.now(), ends_at__gte=timezone.now())
        .order_by("-starts_at")
        .first()
    )
    activation = ActivationPlan.objects.filter(user=user).select_related("pathway").first()
    upgrade = (
        CourseUpgradeOffer.objects.filter(user=user, redeemed_at__isnull=True)
        .select_related("pathway")
        .order_by("-created_at")
        .first()
    )
    trial = TrialLessonAccess.objects.filter(user=user).select_related("pathway").order_by("-created_at").first()
    cart = PathwayCart.objects.filter(user=user).first()
    from onboarding.models import Question, QuestionnaireAnswer

    question_count = Question.objects.filter(is_active=True).count()
    answered = QuestionnaireAnswer.objects.filter(user=user).count()
    return {
        "referral_code": code.code,
        "referral_link": f"{settings.FRONTEND_URL.rstrip('/')}/signup?ref={code.code}",
        "referral_pass_amount": str(setting.referral_course_pass_amount),
        "referral_pass_available": bool(
            attribution and attribution.course_pass_redeemed_at is None
        ),
        "credit_balance": str(credit_balance(user)),
        "vouchers": [
            {
                "code": voucher.code,
                "discount_percent": str(voucher.discount_percent),
                "source_pathway": voucher.source_pathway.name,
                "target_pathway_id": voucher.target_pathway_id,
                "target_pathway": voucher.target_pathway.name,
                "target_slug": voucher.target_pathway.slug,
                "target_price": str(voucher.target_pathway.base_price),
            }
            for voucher in vouchers
        ],
        "membership_status": membership.status if membership else None,
        "membership_plan": membership.plan if membership else None,
        "membership_is_current": bool(membership and membership.is_current),
        "credentials": [
            {
                "code": row.code,
                "pathway": row.pathway.name,
                "completion_percent": str(row.completion_percent),
                "issued_at": row.issued_at,
            }
            for row in credentials
        ],
        "mentor_addon": (
            {
                "kind": addon.kind,
                "pathway_count": addon.pathway_count,
                "expires_at": addon.expires_at,
            }
            if addon
            else None
        ),
        "seasonal_sprint": (
            {
                "id": sprint.id,
                "name": sprint.name,
                "season": sprint.season,
                "bundle": sprint.bundle,
                "starts_at": sprint.starts_at,
                "ends_at": sprint.ends_at,
                "live_session_id": sprint.live_session_id,
                "enrolled": SprintEnrollment.objects.filter(sprint=sprint, user=user).exists(),
            }
            if sprint
            else None
        ),
        "activation": (
            {
                "pathway": activation.pathway.name if activation.pathway_id else "",
                "diagnostic_complete": bool(activation.diagnostic_completed_at),
                "diagnostic_available": True,
                "day1_drill_on": activation.day1_drill_on,
                "day1_drill_complete": _day1_drill_complete(user, activation.day1_drill_on),
                "weekly_hours": activation.weekly_hours,
                "weekly_target": activation.weekly_target,
                "reminder_set": bool(activation.reminder_set_at),
                "in_first_week": activation.created_at >= timezone.now() - timedelta(days=7),
            }
            if activation
            else None
        ),
        "coach_email": (
            LearnerContact.objects.filter(user=user).values_list("coach_email", flat=True).first()
            or ""
        ),
        "refresher_available": ReactivationNotice.objects.filter(
            user=user, kind=ReactivationNotice.Kind.DORMANT
        ).exists(),
        "upgrade_offer": (
            {
                "pathway_id": upgrade.pathway_id,
                "pathway": upgrade.pathway.name,
                "slug": upgrade.pathway.slug,
                "credit_amount": str(upgrade.credit_amount),
                "price": str(upgrade.pathway.base_price),
            }
            if upgrade
            else None
        ),
        "trial_lesson": _visible_trial(user, trial, cart),
        "cart_pathway_ids": cart.pathway_ids if cart and cart.recovered_at is None else [],
    }


def _send_lapsed_membership_mail(user, frontend):
    _send(
        user,
        subject="Your Cool Nerds membership can be restarted",
        heading="Come back when you are ready",
        paragraphs=[
            f"Hi {_student_name(user)},",
            (
                "Your membership has ended. You can pause instead of cancelling next time, "
                "reactivate the same plan, switch Team Access to Personal, "
                "or check in with a single course. Pathway prices are unchanged."
            ),
        ],
        action_url=f"{frontend}/pricing",
        action_label="Reactivate or change plan",
    )


def _send_dormant_mail(user, frontend):
    from .retention import next_live_session

    upcoming = next_live_session()
    live_line = (
        f" Next live session: {upcoming.title}."
        if upcoming
        else " Join the next live session from War Room Live."
    )
    _send(
        user,
        subject="Pick up your Cool Nerds pathway",
        heading="Your pathway is still here",
        paragraphs=[
            f"Hi {_student_name(user)},",
            (
                "It has been a while since your last lesson. Take the 10-minute refresher drill, "
                "then join the next live session."
                + live_line
            ),
        ],
        action_url=f"{frontend}/pathways/refresher",
        action_label="Open the refresher drill",
    )


def send_reactivation_notices():
    """Day-60 notice, then the same website mail again at day 90 if still away."""
    setting = settings_row()
    now = timezone.now()
    first_days = setting.reactivation_after_days
    second_days = max(90, first_days)
    first_cutoff = now - timedelta(days=first_days)
    second_cutoff = now - timedelta(days=second_days)
    frontend = settings.FRONTEND_URL.rstrip("/")
    dormant = 0
    lapsed = 0

    expired = Membership.objects.filter(
        status=Membership.Status.EXPIRED, current_period_end__lte=first_cutoff
    ).select_related("user")
    for membership in expired:
        user = membership.user
        if user.role != user.Roles.STUDENT:
            continue
        _, created = ReactivationNotice.objects.get_or_create(
            user=user,
            kind=ReactivationNotice.Kind.LAPSED_MEMBERSHIP,
            defaults={"sent_at": now},
        )
        if created:
            _send_lapsed_membership_mail(user, frontend)
            lapsed += 1
        if membership.current_period_end > second_cutoff:
            continue
        _, created_again = ReactivationNotice.objects.get_or_create(
            user=user,
            kind=ReactivationNotice.Kind.LAPSED_DAY_90,
            defaults={"sent_at": now},
        )
        if created_again:
            _send_lapsed_membership_mail(user, frontend)
            lapsed += 1

    buyers = (
        PathwayEnrollment.objects.filter(
            source=PathwayEnrollment.AccessSource.PURCHASE,
            status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
            user__role="STUDENT",
        )
        .select_related("user")
        .values_list("user_id", flat=True)
        .distinct()
    )
    from django.contrib.auth import get_user_model

    UserModel = get_user_model()
    for user in UserModel.objects.filter(id__in=buyers):
        last = (
            LearningActivity.objects.filter(student=user)
            .order_by("-created_at")
            .values_list("created_at", flat=True)
            .first()
        )
        if last is None or last > first_cutoff:
            continue
        _, created = ReactivationNotice.objects.get_or_create(
            user=user,
            kind=ReactivationNotice.Kind.DORMANT,
            defaults={"sent_at": now},
        )
        if created:
            _send_dormant_mail(user, frontend)
            dormant += 1
        if last > second_cutoff:
            continue
        _, created_again = ReactivationNotice.objects.get_or_create(
            user=user,
            kind=ReactivationNotice.Kind.DORMANT_DAY_90,
            defaults={"sent_at": now},
        )
        if created_again:
            _send_dormant_mail(user, frontend)
            dormant += 1

    return dormant, lapsed


def catch_up_pathway_progress():
    enrollments = PathwayEnrollment.objects.filter(
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
        pathway__is_custom=False,
    ).select_related("user", "pathway")
    seen = set()
    for enrollment in enrollments:
        key = (enrollment.user_id, enrollment.pathway_id)
        if key in seen:
            continue
        seen.add(key)
        course = (
            PathwayCourse.objects.filter(pathway=enrollment.pathway)
            .select_related("course")
            .first()
        )
        if course is None:
            continue
        evaluate_pathway_progress(enrollment.user, course.course)
