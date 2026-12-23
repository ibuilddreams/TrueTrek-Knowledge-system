from django.conf import settings
from django.db import models

from common.models import BaseModel
from memberships.models import Membership
from pathways.models import Pathway


class MarketingSetting(BaseModel):
    """One row of figures the client named, plus the one they did not.

    Finish-to-Unlock is 80% complete and a 50% voucher. The referral friend
    pass is $20. The referrer's account credit has no amount in the brief, so
    `referrer_credit_amount` stays empty until an admin sets it — checkout
    never invents a credit figure.
    """

    completion_threshold = models.DecimalField(max_digits=5, decimal_places=2, default=80)
    completion_voucher_percent = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    referral_course_pass_amount = models.DecimalField(max_digits=10, decimal_places=2, default=20)
    referrer_credit_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    reactivation_after_days = models.PositiveIntegerField(default=60)
    last_followup_on = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Marketing setting"

    def __str__(self):
        return "Marketing settings"

    @classmethod
    def load(cls):
        row, _ = cls.objects.get_or_create(pk=1)
        return row


class ReferralCode(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="referral_code",
    )
    code = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return self.code


class ReferralAttribution(BaseModel):
    """A friend who arrived on someone else's referral code."""

    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="referrals_made",
    )
    referred = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="referred_by",
    )
    code = models.CharField(max_length=32)
    course_pass_redeemed_at = models.DateTimeField(null=True, blank=True)
    course_pass_course_id = models.PositiveIntegerField(null=True, blank=True)
    converted_at = models.DateTimeField(null=True, blank=True)
    conversion_kind = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.referred} via {self.code}"


class AccountCredit(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_credits",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    remaining = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.CharField(max_length=40)
    referral = models.ForeignKey(
        ReferralAttribution,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="credits",
    )

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.user} {self.remaining}"


class SponsorCode(BaseModel):
    """A partner-issued seat.

    Gold and Legacy are the school-licence names the client used. Gold covers
    Tiers 1–4, which is the Personal plan; Legacy covers every tier, which is
    All Access. The code still opens one of those existing plans. The subsidy
    is the discount the issuer sets; nothing here assumes 100%.
    """

    class Seat(models.TextChoices):
        GOLD = "GOLD", "Gold"
        LEGACY = "LEGACY", "Legacy"

    code = models.CharField(max_length=40, unique=True)
    label = models.CharField(max_length=120, blank=True)
    seat = models.CharField(max_length=20, choices=Seat.choices, blank=True)
    plan = models.CharField(max_length=20, choices=Membership.Plan.choices)
    interval = models.CharField(max_length=20, choices=Membership.Interval.choices)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2)
    max_redemptions = models.PositiveIntegerField(default=1)
    redemption_count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sponsor_codes_created",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.code


class SponsorRedemption(BaseModel):
    sponsor_code = models.ForeignKey(
        SponsorCode, on_delete=models.CASCADE, related_name="redemptions"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sponsor_redemptions",
    )
    price_paid = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ("sponsor_code", "user")


class PathwayCompletionVoucher(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pathway_vouchers",
    )
    source_pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="completion_vouchers_issued"
    )
    target_pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="completion_vouchers_for"
    )
    code = models.CharField(max_length=32, unique=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2)
    redeemed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("user", "source_pathway")

    def __str__(self):
        return self.code


class PathwayMilestoneNotice(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pathway_milestone_notices",
    )
    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="milestone_notices"
    )
    milestone = models.PositiveSmallIntegerField()
    sent_at = models.DateTimeField()

    class Meta:
        unique_together = ("user", "pathway", "milestone")


class PathwayCredential(BaseModel):
    """Printable pathway credential issued with the 80% Finish-to-Unlock offer."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pathway_credentials",
    )
    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="credentials"
    )
    code = models.CharField(max_length=32, unique=True)
    completion_percent = models.DecimalField(max_digits=5, decimal_places=2)
    issued_at = models.DateTimeField()

    class Meta:
        unique_together = ("user", "pathway")

    def __str__(self):
        return self.code


class MilestoneSms(BaseModel):
    """A milestone text recorded for the phone on file.

    This codebase has branded email and no SMS gateway, so the row is the
    follow-up itself: the same 20/50/80/100 message, addressed to the stored
    number. It is not marked delivered.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="milestone_sms",
    )
    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="milestone_sms"
    )
    milestone = models.PositiveSmallIntegerField()
    phone_number = models.CharField(max_length=20)
    body = models.TextField()

    class Meta:
        unique_together = ("user", "pathway", "milestone")


class PathwayCart(BaseModel):
    """A signed-in student's current pathway selection, kept so an unfinished
    checkout can be followed up."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pathway_cart",
    )
    pathway_ids = models.JSONField(default=list, blank=True)
    reminder_count = models.PositiveSmallIntegerField(default=0)
    last_reminded_at = models.DateTimeField(null=True, blank=True)
    recovered_at = models.DateTimeField(null=True, blank=True)


class TrialLessonAccess(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trial_lessons",
    )
    lesson_id = models.PositiveIntegerField()
    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="trial_grants"
    )

    class Meta:
        unique_together = ("user", "lesson_id")


class MentorAddOn(BaseModel):
    """Founding Advisor Review or live Q&A seat granted with a 2–5 pathway cart."""

    class Kind(models.TextChoices):
        ADVISOR_REVIEW = "ADVISOR_REVIEW", "Founding Advisor Review"
        LIVE_QA = "LIVE_QA", "Live Q&A seat"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mentor_addons",
    )
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.ADVISOR_REVIEW)
    pathway_count = models.PositiveSmallIntegerField()
    expires_at = models.DateTimeField(null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)


class SeasonalSprint(BaseModel):
    """A 30-day cohort sold at the same sticker price."""

    class Season(models.TextChoices):
        SIGNING = "SIGNING", "Signing period"
        OFFSEASON = "OFFSEASON", "Offseason transition"
        Q1 = "Q1", "Q1 reset"

    class Bundle(models.TextChoices):
        ACCOUNTABILITY = "ACCOUNTABILITY", "Live accountability sprint"
        OFFICE_HOURS = "OFFICE_HOURS", "Office hours"
        PORTFOLIO = "PORTFOLIO", "Resume or portfolio audit"

    name = models.CharField(max_length=160)
    season = models.CharField(max_length=20, choices=Season.choices)
    bundle = models.CharField(max_length=20, choices=Bundle.choices)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    live_session_id = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-starts_at"]

    def __str__(self):
        return self.name


class SprintEnrollment(BaseModel):
    sprint = models.ForeignKey(
        SeasonalSprint, on_delete=models.CASCADE, related_name="enrollments"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sprint_enrollments",
    )

    class Meta:
        unique_together = ("sprint", "user")


class ActivationPlan(BaseModel):
    """Days 0–7: diagnostic, Day 1 drill, weekly target, calendar reminder."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="activation_plan",
    )
    pathway = models.ForeignKey(
        Pathway, on_delete=models.SET_NULL, null=True, blank=True, related_name="activation_plans"
    )
    day1_drill_on = models.DateField(null=True, blank=True)
    weekly_target = models.CharField(max_length=160, blank=True)
    # Hours the student sets for the week. Empty until they save a number.
    weekly_hours = models.PositiveSmallIntegerField(null=True, blank=True)
    reminder_set_at = models.DateTimeField(null=True, blank=True)
    diagnostic_question_id = models.PositiveIntegerField(null=True, blank=True)
    diagnostic_option_id = models.PositiveIntegerField(null=True, blank=True)
    diagnostic_completed_at = models.DateTimeField(null=True, blank=True)


class CourseUpgradeOffer(BaseModel):
    """Days 14–30: credit the single-course purchase toward its parent pathway."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="course_upgrade_offers",
    )
    course_id = models.PositiveIntegerField()
    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="course_upgrade_offers"
    )
    credit_amount = models.DecimalField(max_digits=10, decimal_places=2)
    redeemed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("user", "course_id")


class RetentionNotice(BaseModel):
    class Kind(models.TextChoices):
        MID_WINS = "MID_WINS", "Mid-pathway wins"
        UPGRADE = "UPGRADE", "Course upgrade"
        TERM_DIGEST = "TERM_DIGEST", "End-of-term digest"
        SPRINT_DIGEST = "SPRINT_DIGEST", "Sprint digest"
        ABANDONED_CART = "ABANDONED_CART", "Abandoned cart"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="retention_notices",
    )
    kind = models.CharField(max_length=32, choices=Kind.choices)
    reference = models.CharField(max_length=64, blank=True)
    sent_at = models.DateTimeField()

    class Meta:
        unique_together = ("user", "kind", "reference")


class LearnerContact(BaseModel):
    """Coach inbox for the end-of-term digest. Guardians already live on the application."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learner_contact",
    )
    coach_name = models.CharField(max_length=160, blank=True)
    coach_email = models.EmailField(blank=True)


class RefresherAttempt(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="refresher_attempts",
    )
    question_id = models.PositiveIntegerField()
    option_id = models.PositiveIntegerField()
    completed_at = models.DateTimeField()


class AllAccessInvite(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="all_access_invites",
    )
    sent_at = models.DateTimeField()
    recipient = models.EmailField()


class ReactivationNotice(BaseModel):
    class Kind(models.TextChoices):
        DORMANT = "DORMANT", "Dormant learner"
        LAPSED_MEMBERSHIP = "LAPSED_MEMBERSHIP", "Lapsed membership"
        DORMANT_DAY_90 = "DORMANT_DAY_90", "Dormant learner day 90"
        LAPSED_DAY_90 = "LAPSED_DAY_90", "Lapsed membership day 90"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reactivation_notices",
    )
    kind = models.CharField(max_length=32, choices=Kind.choices)
    sent_at = models.DateTimeField()

    class Meta:
        unique_together = ("user", "kind")
