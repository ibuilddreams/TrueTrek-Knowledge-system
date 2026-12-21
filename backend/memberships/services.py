from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from common.models import Status
from enrollments.models import Enrollment
from pathways.models import PathwayCourse, PathwayEnrollment
from pathways.services import _enroll_user_in_pathway_courses, catalog_pathways
from tiers.models import TierPathway

from .catalog import PLAN_CATALOG, plan_price
from .models import Membership


class MembershipCheckoutError(Exception):
    """A membership couldn't be started as asked (surfaced as a 400)."""


def period_end_for(interval, start=None):
    start = start or timezone.now()
    if interval == Membership.Interval.YEARLY:
        return start + timedelta(days=365)
    return start + timedelta(days=30)


def pathways_for_plan(plan):
    """Published catalog pathways this plan opens.

    Personal is the first four rungs of the 9-tier ladder. All Access is
    every published catalog pathway, including ones not filed under a tier.
    Custom student bundles stay outside both — those are bought on their own.
    """
    qs = catalog_pathways().filter(status=Status.PUBLISHED)
    max_level = PLAN_CATALOG[plan]["max_tier_level"]
    if max_level is None:
        return qs
    pathway_ids = TierPathway.objects.filter(
        tier__level__lte=max_level,
        tier__status=Status.PUBLISHED,
    ).values_list("pathway_id", flat=True)
    return qs.filter(id__in=pathway_ids)


def _grant_plan_access(user, plan):
    for pathway in pathways_for_plan(plan):
        enrollment, created = PathwayEnrollment.objects.get_or_create(
            user=user,
            pathway=pathway,
            defaults={
                "status": PathwayEnrollment.EnrollmentStatus.ACTIVE,
                "source": PathwayEnrollment.AccessSource.MEMBERSHIP,
                "price_paid": 0,
            },
        )
        if not created:
            # A lifetime purchase stays a purchase. Membership only fills
            # gaps and reopens rows it closed when a previous period ended.
            if not (
                enrollment.status == PathwayEnrollment.EnrollmentStatus.ACTIVE
                and enrollment.source == PathwayEnrollment.AccessSource.PURCHASE
            ):
                enrollment.status = PathwayEnrollment.EnrollmentStatus.ACTIVE
                enrollment.source = PathwayEnrollment.AccessSource.MEMBERSHIP
                enrollment.price_paid = 0
                enrollment.save(
                    update_fields=["status", "source", "price_paid", "updated_at"]
                )
        _enroll_user_in_pathway_courses(user, pathway, from_membership=True)


def _revoke_membership_access(user):
    PathwayEnrollment.objects.filter(
        user=user,
        source=PathwayEnrollment.AccessSource.MEMBERSHIP,
        status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
    ).update(status=PathwayEnrollment.EnrollmentStatus.CANCELLED)

    kept_course_ids = PathwayCourse.objects.filter(
        pathway__enrollments__user=user,
        pathway__enrollments__status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
        pathway__enrollments__source=PathwayEnrollment.AccessSource.PURCHASE,
    ).values_list("course_id", flat=True)

    Enrollment.objects.filter(
        student=user,
        granted_by_membership=True,
        status=Enrollment.EnrollmentStatus.ACTIVE,
    ).exclude(course_id__in=kept_course_ids).update(
        status=Enrollment.EnrollmentStatus.CANCELLED
    )


def sync_membership_access(user, membership=None):
    """Keep pathway and course rows in step with the membership window.

    Called on every membership read and checkout so a period that ended
    overnight cannot keep teaching, and a live plan picks up pathways an
    admin published after the student subscribed.
    """
    membership = membership or Membership.objects.filter(user=user).first()
    if membership is None:
        return None

    if membership.current_period_end <= timezone.now():
        if membership.status != Membership.Status.EXPIRED:
            membership.status = Membership.Status.EXPIRED
            membership.save(update_fields=["status", "updated_at"])
        _revoke_membership_access(user)
        return membership

    if membership.status in {
        Membership.Status.ACTIVE,
        Membership.Status.PAUSED,
        Membership.Status.CANCELLED,
    }:
        _grant_plan_access(user, membership.plan)
    return membership


def checkout_membership(user, plan, interval, sponsor_code=None):
    if plan not in PLAN_CATALOG:
        raise MembershipCheckoutError("That membership plan is not available.")
    if interval not in Membership.Interval.values:
        raise MembershipCheckoutError("Choose monthly or yearly billing.")

    from marketing.services import (
        MarketingError,
        apply_account_credit,
        note_paid_conversion,
        record_sponsor_redemption,
        sponsor_code_for_checkout,
        sponsor_price,
    )

    price = plan_price(plan, interval)
    sponsor = None
    if sponsor_code:
        try:
            sponsor = sponsor_code_for_checkout(user, plan, interval, sponsor_code)
        except MarketingError as exc:
            raise MembershipCheckoutError(str(exc)) from exc
        price = sponsor_price(sponsor, plan, interval)
    credit_used = apply_account_credit(user, price)
    price = (price - credit_used).quantize(Decimal("0.01"))
    now = timezone.now()

    with transaction.atomic():
        membership = Membership.objects.select_for_update().filter(user=user).first()
        if membership is None:
            membership = Membership.objects.create(
                user=user,
                plan=plan,
                interval=interval,
                status=Membership.Status.ACTIVE,
                price_paid=price,
                started_at=now,
                current_period_end=period_end_for(interval, now),
            )
        elif membership.is_current and membership.plan == plan and membership.interval == interval:
            # Same plan again: extend from the unused remainder rather than
            # throwing away days the student already paid for.
            start = max(membership.current_period_end, now)
            membership.current_period_end = period_end_for(interval, start)
            membership.status = Membership.Status.ACTIVE
            membership.cancelled_at = None
            membership.price_paid = price
            membership.save(
                update_fields=[
                    "current_period_end",
                    "status",
                    "cancelled_at",
                    "price_paid",
                    "updated_at",
                ]
            )
        else:
            membership.plan = plan
            membership.interval = interval
            membership.status = Membership.Status.ACTIVE
            membership.price_paid = price
            membership.started_at = now
            membership.current_period_end = period_end_for(interval, now)
            membership.cancelled_at = None
            membership.save()

        # Switching from All Access down to Personal must drop pathways the
        # cheaper plan does not cover, then grant what the new plan opens.
        _revoke_membership_access(user)
        _grant_plan_access(user, plan)

    record_sponsor_redemption(user, sponsor, price)
    note_paid_conversion(user, "MEMBERSHIP")
    from marketing.retention import enroll_active_sprint, start_activation

    enroll_active_sprint(user)
    start_activation(user, None)
    return membership


def pause_membership(user):
    membership = Membership.objects.filter(user=user).first()
    if membership is None or not membership.is_current:
        raise MembershipCheckoutError("There is no active membership to pause.")
    if membership.status == Membership.Status.PAUSED:
        return membership
    membership.status = Membership.Status.PAUSED
    membership.paused_at = timezone.now()
    membership.save(update_fields=["status", "paused_at", "updated_at"])
    return membership


def resume_membership(user):
    membership = Membership.objects.filter(user=user).first()
    if membership is None or membership.status != Membership.Status.PAUSED:
        raise MembershipCheckoutError("There is no paused membership to resume.")
    if membership.current_period_end <= timezone.now():
        raise MembershipCheckoutError("That membership period has ended. Reactivate it from pricing.")
    membership.status = Membership.Status.ACTIVE
    membership.paused_at = None
    membership.save(update_fields=["status", "paused_at", "updated_at"])
    return membership


def cancel_membership(user):
    membership = Membership.objects.filter(user=user).first()
    if membership is None or not membership.is_current:
        raise MembershipCheckoutError("There is no active membership to cancel.")
    if membership.status == Membership.Status.CANCELLED:
        return membership
    membership.status = Membership.Status.CANCELLED
    membership.cancelled_at = timezone.now()
    membership.save(update_fields=["status", "cancelled_at", "updated_at"])
    return membership
