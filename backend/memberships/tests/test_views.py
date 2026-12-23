from django.test import override_settings
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from memberships.models import Membership
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment
from tiers.models import Tier, TierPathway

UserModel = get_user_model()


def make_user(email, role, **extra):
    return UserModel.objects.create_user(
        username=email.split("@")[0],
        email=email,
        password="StrongPass123!",
        role=role,
        **extra,
    )


# The pre-Stripe checkout endpoints these exercise now refuse while a
# payment gateway is configured (`payments.gating`), because they grant
# outright. The services behind them are unchanged and are what
# `payments.services.fulfil_payment` calls once the money has arrived, so
# the gate is switched off here and these go on proving that fulfilment.
# `payments/tests/test_payments.py::LegacyCheckoutGateTests` proves the gate.
@override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
class MembershipCheckoutTests(APITestCase):
    def setUp(self):
        self.teacher = make_user("teacher@example.com", UserModel.Roles.TEACHER)
        self.student = make_user("student@example.com", UserModel.Roles.STUDENT)
        self.category = Category.objects.create(name="Academics")

        self.early_course = Course.objects.create(
            title="Early Course",
            code="T1C01",
            category=self.category,
            status=Status.PUBLISHED,
            amount=20,
        )
        self.late_course = Course.objects.create(
            title="Late Course",
            code="T9C01",
            category=self.category,
            status=Status.PUBLISHED,
            amount=20,
        )
        CourseInstructor.objects.create(
            course=self.early_course, instructor=self.teacher, is_lead=True
        )
        CourseInstructor.objects.create(
            course=self.late_course, instructor=self.teacher, is_lead=True
        )

        self.early_pathway = Pathway.objects.create(
            name="Tier One Pathway", status=Status.PUBLISHED, base_price=199
        )
        self.late_pathway = Pathway.objects.create(
            name="Tier Nine Pathway", status=Status.PUBLISHED, base_price=549
        )
        PathwayCourse.objects.create(
            pathway=self.early_pathway, course=self.early_course, order=1
        )
        PathwayCourse.objects.create(
            pathway=self.late_pathway, course=self.late_course, order=1
        )

        self.tier_one = Tier.objects.create(
            name="Tier 1", level=1, status=Status.PUBLISHED
        )
        self.tier_nine = Tier.objects.create(
            name="Tier 9", level=9, status=Status.PUBLISHED
        )
        TierPathway.objects.create(tier=self.tier_one, pathway=self.early_pathway, order=1)
        TierPathway.objects.create(tier=self.tier_nine, pathway=self.late_pathway, order=1)

    def test_guest_cannot_checkout(self):
        response = self.client.post(
            reverse("membership-checkout"),
            {"plan": "PERSONAL", "interval": "MONTHLY"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_personal_monthly_opens_tier_one_not_tier_nine(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("membership-checkout"),
            {"plan": "PERSONAL", "interval": "MONTHLY"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["plan"], "PERSONAL")
        self.assertEqual(data["interval"], "MONTHLY")
        self.assertEqual(data["price_paid"], "59.00")
        self.assertTrue(data["is_current"])

        self.assertTrue(
            PathwayEnrollment.objects.filter(
                user=self.student,
                pathway=self.early_pathway,
                status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
            ).exists()
        )
        self.assertFalse(
            PathwayEnrollment.objects.filter(
                user=self.student,
                pathway=self.late_pathway,
                status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
            ).exists()
        )
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.early_course,
                status=Enrollment.EnrollmentStatus.ACTIVE,
            ).exists()
        )
        self.assertFalse(
            Enrollment.objects.filter(
                student=self.student,
                course=self.late_course,
                status=Enrollment.EnrollmentStatus.ACTIVE,
            ).exists()
        )

    def test_all_access_yearly_opens_every_published_pathway(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("membership-checkout"),
            {"plan": "ALL_ACCESS", "interval": "YEARLY"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["price_paid"], "1190.00")
        self.assertEqual(
            PathwayEnrollment.objects.filter(
                user=self.student, status=PathwayEnrollment.EnrollmentStatus.ACTIVE
            ).count(),
            2,
        )
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.late_course,
                status=Enrollment.EnrollmentStatus.ACTIVE,
            ).exists()
        )

    def test_expired_membership_closes_membership_pathways(self):
        self.client.force_authenticate(user=self.student)
        self.client.post(
            reverse("membership-checkout"),
            {"plan": "ALL_ACCESS", "interval": "MONTHLY"},
            format="json",
        )
        membership = Membership.objects.get(user=self.student)
        membership.current_period_end = timezone.now() - timedelta(minutes=1)
        membership.save(update_fields=["current_period_end"])

        response = self.client.get(reverse("membership-me"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["status"], "EXPIRED")
        self.assertFalse(response.data["data"]["is_current"])
        self.assertFalse(
            PathwayEnrollment.objects.filter(
                user=self.student, status=PathwayEnrollment.EnrollmentStatus.ACTIVE
            ).exists()
        )
        self.assertFalse(
            Enrollment.objects.filter(
                student=self.student, status=Enrollment.EnrollmentStatus.ACTIVE
            ).exists()
        )

    def test_buying_a_pathway_keeps_it_after_membership_ends(self):
        self.client.force_authenticate(user=self.student)
        self.client.post(
            reverse("membership-checkout"),
            {"plan": "PERSONAL", "interval": "MONTHLY"},
            format="json",
        )
        buy = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.early_pathway.id]},
            format="json",
        )
        self.assertEqual(buy.status_code, status.HTTP_200_OK)

        membership = Membership.objects.get(user=self.student)
        membership.current_period_end = timezone.now() - timedelta(minutes=1)
        membership.save(update_fields=["current_period_end"])
        self.client.get(reverse("membership-me"))

        enrollment = PathwayEnrollment.objects.get(
            user=self.student, pathway=self.early_pathway
        )
        self.assertEqual(enrollment.status, PathwayEnrollment.EnrollmentStatus.ACTIVE)
        self.assertEqual(enrollment.source, PathwayEnrollment.AccessSource.PURCHASE)
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                course=self.early_course,
                status=Enrollment.EnrollmentStatus.ACTIVE,
            ).exists()
        )
