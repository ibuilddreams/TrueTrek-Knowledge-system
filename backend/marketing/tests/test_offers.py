from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from marketing.models import (
    MarketingSetting,
    PathwayCompletionVoucher,
    PathwayMilestoneNotice,
    ReferralAttribution,
    SponsorCode,
)
from marketing.services import evaluate_pathway_progress, referral_code_for
from memberships.models import Membership
from pathways.models import Pathway, PathwayBundleRule, PathwayCourse, PathwayEnrollment
from progress.models import CourseProgress

UserModel = get_user_model()


def make_user(email, role, **extra):
    return UserModel.objects.create_user(
        username=email.split("@")[0],
        email=email,
        password="StrongPass123!",
        role=role,
        **extra,
    )


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
# The pre-Stripe checkout endpoints these exercise now refuse while a
# payment gateway is configured (`payments.gating`), because they grant
# outright. The services behind them are unchanged and are what
# `payments.services.fulfil_payment` calls once the money has arrived, so
# the gate is switched off here and these go on proving that fulfilment.
# `payments/tests/test_payments.py::LegacyCheckoutGateTests` proves the gate.
@override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
class MarketingOfferTests(APITestCase):
    def setUp(self):
        self.teacher = make_user("teacher@example.com", UserModel.Roles.TEACHER)
        self.student = make_user("student@example.com", UserModel.Roles.STUDENT, name="Sam")
        self.friend = make_user("friend@example.com", UserModel.Roles.STUDENT, name="Lee")
        self.category = Category.objects.create(name="Academics")
        self.course = Course.objects.create(
            title="Starter Course",
            code="ST101",
            category=self.category,
            status=Status.PUBLISHED,
            amount=Decimal("20.00"),
        )
        self.pricey = Course.objects.create(
            title="Long Course",
            code="LG101",
            category=self.category,
            status=Status.PUBLISHED,
            amount=Decimal("80.00"),
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher, is_lead=True)
        CourseInstructor.objects.create(course=self.pricey, instructor=self.teacher, is_lead=True)

        self.pathway = Pathway.objects.create(
            name="Core Pathway", status=Status.PUBLISHED, base_price=Decimal("499.00")
        )
        self.next_pathway = Pathway.objects.create(
            name="Next Pathway", status=Status.PUBLISHED, base_price=Decimal("349.00")
        )
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course, order=1)
        PathwayCourse.objects.create(pathway=self.next_pathway, course=self.pricey, order=1)
        MarketingSetting.load()

    def test_pathway_sticker_price_is_unchanged_by_offers(self):
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.base_price, Decimal("499.00"))

    def test_bundle_discount_still_applies_without_cutting_price(self):
        PathwayBundleRule.objects.create(pathway_count=2, discount_percent=15)
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.pathway.id, self.next_pathway.id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        prices = {
            row["pathway_id"]: row["price_paid"]
            for row in response.data["data"]["enrolled_pathways"]
        }
        self.assertEqual(prices[self.pathway.id], "424.15")
        self.assertEqual(prices[self.next_pathway.id], "296.65")
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.base_price, Decimal("499.00"))

    def test_progress_email_and_completion_voucher(self):
        PathwayEnrollment.objects.create(
            user=self.student,
            pathway=self.pathway,
            source=PathwayEnrollment.AccessSource.PURCHASE,
            price_paid=self.pathway.base_price,
        )
        Enrollment.objects.create(
            student=self.student, course=self.course, teacher=self.teacher
        )
        CourseProgress.objects.create(
            student=self.student,
            course=self.course,
            completion_percentage=Decimal("80.00"),
        )
        evaluate_pathway_progress(self.student, self.course)
        self.assertTrue(
            PathwayMilestoneNotice.objects.filter(
                user=self.student, pathway=self.pathway, milestone=80
            ).exists()
        )
        voucher = PathwayCompletionVoucher.objects.get(user=self.student)
        self.assertEqual(voucher.target_pathway_id, self.next_pathway.id)
        self.assertEqual(voucher.discount_percent, Decimal("50.00"))
        self.assertEqual(len(mail.outbox), 5)

        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.next_pathway.id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["enrolled_pathways"][0]["price_paid"], "174.50")
        voucher.refresh_from_db()
        self.assertIsNotNone(voucher.redeemed_at)
        self.next_pathway.refresh_from_db()
        self.assertEqual(self.next_pathway.base_price, Decimal("349.00"))

    def test_milestone_mail_uses_enrolled_courses_on_a_purchased_pathway(self):
        closed = Course.objects.create(
            title="Closed Course",
            code="CL101",
            category=self.category,
            status=Status.PUBLISHED,
            amount=Decimal("20.00"),
        )
        PathwayCourse.objects.create(pathway=self.pathway, course=closed, order=2)
        PathwayEnrollment.objects.create(
            user=self.student,
            pathway=self.pathway,
            source=PathwayEnrollment.AccessSource.PURCHASE,
            price_paid=self.pathway.base_price,
        )
        Enrollment.objects.create(
            student=self.student, course=self.course, teacher=self.teacher
        )
        CourseProgress.objects.create(
            student=self.student,
            course=self.course,
            completion_percentage=Decimal("20.00"),
        )
        evaluate_pathway_progress(self.student, self.course)
        self.assertTrue(
            PathwayMilestoneNotice.objects.filter(
                user=self.student, pathway=self.pathway, milestone=20
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("20% complete", mail.outbox[0].subject)

        CourseProgress.objects.filter(student=self.student, course=self.course).update(
            completion_percentage=Decimal("50.00")
        )
        evaluate_pathway_progress(self.student, self.course)
        self.assertTrue(
            PathwayMilestoneNotice.objects.filter(
                user=self.student, pathway=self.pathway, milestone=50
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 2)

        CourseProgress.objects.filter(student=self.student, course=self.course).update(
            completion_percentage=Decimal("80.00")
        )
        evaluate_pathway_progress(self.student, self.course)
        self.assertTrue(
            PathwayMilestoneNotice.objects.filter(
                user=self.student, pathway=self.pathway, milestone=80
            ).exists()
        )
        self.assertTrue(
            any("80% complete" in message.subject for message in mail.outbox)
        )

        CourseProgress.objects.filter(student=self.student, course=self.course).update(
            completion_percentage=Decimal("100.00")
        )
        evaluate_pathway_progress(self.student, self.course)
        self.assertTrue(
            PathwayMilestoneNotice.objects.filter(
                user=self.student, pathway=self.pathway, milestone=100
            ).exists()
        )
        self.assertTrue(
            any("100% complete" in message.subject for message in mail.outbox)
        )

    def test_referral_pass_takes_twenty_dollars_off_one_course(self):
        code = referral_code_for(self.student).code
        self.client.force_authenticate(user=self.friend)
        checked = self.client.post(
            reverse("marketing-referral-check"),
            {"code": code, "course_id": self.pricey.id},
            format="json",
        )
        self.assertEqual(checked.status_code, status.HTTP_200_OK)
        self.assertEqual(checked.data["data"]["discount_amount"], "20.00")
        self.assertEqual(checked.data["data"]["payable_amount"], "60.00")

        bad = self.client.post(
            reverse("marketing-referral-check"),
            {"code": "NOTAREALCODE", "course_id": self.pricey.id},
            format="json",
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        bought = self.client.post(
            reverse("enrollment-purchase"),
            {"course_ids": [self.pricey.id], "referral_code": code},
            format="json",
        )
        self.assertEqual(bought.status_code, status.HTTP_200_OK)
        attribution = ReferralAttribution.objects.get(referred=self.friend)
        self.assertIsNotNone(attribution.course_pass_redeemed_at)
        self.assertEqual(attribution.course_pass_course_id, self.pricey.id)

    def test_sponsor_code_discounts_membership_without_new_plan(self):
        admin = make_user("admin@example.com", UserModel.Roles.ADMIN)
        self.client.force_authenticate(user=admin)
        created = self.client.post(
            reverse("marketing-sponsor-codes"),
            {
                "code": "ACADEMY50",
                "label": "Academy seat",
                "plan": "ALL_ACCESS",
                "interval": "MONTHLY",
                "discount_percent": "50.00",
                "max_redemptions": 2,
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("membership-checkout"),
            {"plan": "ALL_ACCESS", "interval": "MONTHLY", "sponsor_code": "ACADEMY50"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["price_paid"], "59.50")
        self.assertEqual(response.data["data"]["plan"], "ALL_ACCESS")
        self.assertEqual(SponsorCode.objects.get(code="ACADEMY50").redemption_count, 1)

    def test_expired_membership_can_be_reactivated(self):
        self.client.force_authenticate(user=self.student)
        self.client.post(
            reverse("membership-checkout"),
            {"plan": "PERSONAL", "interval": "MONTHLY"},
            format="json",
        )
        membership = Membership.objects.get(user=self.student)
        membership.current_period_end = timezone.now()
        membership.status = Membership.Status.EXPIRED
        membership.save(update_fields=["current_period_end", "status"])

        again = self.client.post(
            reverse("membership-checkout"),
            {"plan": "ALL_ACCESS", "interval": "MONTHLY"},
            format="json",
        )
        self.assertEqual(again.status_code, status.HTTP_200_OK)
        self.assertTrue(again.data["data"]["is_current"])
        self.assertEqual(again.data["data"]["plan"], "ALL_ACCESS")
