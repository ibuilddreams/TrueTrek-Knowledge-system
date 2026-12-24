from datetime import timedelta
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
from lessons.models import Lesson
from marketing.models import (
    CourseUpgradeOffer,
    MentorAddOn,
    PathwayCredential,
    SeasonalSprint,
    TrialLessonAccess,
)
from marketing.retention import (
    grant_trial_lesson,
    note_single_course_purchase,
    send_abandoned_cart_notices,
    start_activation,
)
from marketing.services import recommend_next_pathway
from memberships.models import Membership
from modules.models import Module
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment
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
class RetentionOfferTests(APITestCase):
    def setUp(self):
        self.teacher = make_user("coach@example.com", UserModel.Roles.TEACHER)
        self.student = make_user("buyer@example.com", UserModel.Roles.STUDENT, name="Sam")
        self.admin = make_user("boss@example.com", UserModel.Roles.ADMIN)
        self.category = Category.objects.create(name="Athletics")
        self.course = Course.objects.create(
            title="Recruiting Basics",
            code="NIL101",
            category=self.category,
            status=Status.PUBLISHED,
            amount=Decimal("40.00"),
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher, is_lead=True)
        module = Module.objects.create(course=self.course, title="Start", order=1)
        self.lesson = Lesson.objects.create(
            module=module,
            title="First lesson",
            content_type=Lesson.ContentType.TEXT,
            content_data="Open with the recruiting checklist.",
            order=1,
        )
        self.recruiting = Pathway.objects.create(
            name="The Athletic Recruiting, NIL & Agent Literacy Pathway",
            status=Status.PUBLISHED,
            base_price=Decimal("499.00"),
        )
        self.money = Pathway.objects.create(
            name="The Financial Literacy, Taxes & Wealth Protection Pathway",
            status=Status.PUBLISHED,
            base_price=Decimal("349.00"),
        )
        PathwayCourse.objects.create(pathway=self.recruiting, course=self.course, order=1)
        PathwayCourse.objects.create(pathway=self.money, course=self.course, order=1)

    def test_recruiting_recommends_financial_literacy(self):
        nxt = recommend_next_pathway(self.student, self.recruiting)
        self.assertEqual(nxt.id, self.money.id)

    def test_completion_issues_printable_credential(self):
        PathwayEnrollment.objects.create(
            user=self.student,
            pathway=self.recruiting,
            source=PathwayEnrollment.AccessSource.PURCHASE,
            price_paid=self.recruiting.base_price,
        )
        Enrollment.objects.create(
            student=self.student, course=self.course, teacher=self.teacher
        )
        CourseProgress.objects.create(
            student=self.student,
            course=self.course,
            completion_percentage=Decimal("80.00"),
        )
        from marketing.services import evaluate_pathway_progress

        evaluate_pathway_progress(self.student, self.course)
        credential = PathwayCredential.objects.get(user=self.student, pathway=self.recruiting)
        self.assertTrue(credential.code.startswith("CRED"))
        self.recruiting.refresh_from_db()
        self.assertEqual(self.recruiting.base_price, Decimal("499.00"))

    def test_multi_pathway_cart_grants_mentor_addon_without_cutting_price(self):
        second = Pathway.objects.create(
            name="Second Pathway",
            status=Status.PUBLISHED,
            base_price=Decimal("299.00"),
        )
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.recruiting.id, second.id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(MentorAddOn.objects.filter(user=self.student, pathway_count=2).exists())
        self.recruiting.refresh_from_db()
        self.assertEqual(self.recruiting.base_price, Decimal("499.00"))

    def test_abandoned_cart_offers_savings_and_trial(self):
        self.client.force_authenticate(user=self.student)
        saved = self.client.post(
            reverse("marketing-cart"),
            {"pathway_ids": [self.recruiting.id]},
            format="json",
        )
        self.assertEqual(saved.status_code, status.HTTP_200_OK)
        send_abandoned_cart_notices()
        send_abandoned_cart_notices()
        self.assertTrue(TrialLessonAccess.objects.filter(user=self.student, lesson_id=self.lesson.id).exists())
        trial = self.client.get(reverse("marketing-trial"))
        self.assertEqual(trial.status_code, status.HTTP_200_OK)
        self.assertEqual(trial.data["data"]["title"], "First lesson")
        snapshot = self.client.get(reverse("marketing-me"))
        self.assertEqual(snapshot.data["data"]["trial_lesson"]["pathway"], self.recruiting.name)
        PathwayEnrollment.objects.create(
            user=self.student,
            pathway=self.money,
            source=PathwayEnrollment.AccessSource.PURCHASE,
            price_paid=self.money.base_price,
        )
        with_pathway = self.client.get(reverse("marketing-me"))
        self.assertIsNone(with_pathway.data["data"]["trial_lesson"])
        PathwayEnrollment.objects.filter(user=self.student, pathway=self.money).delete()
        bought = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.recruiting.id]},
            format="json",
        )
        self.assertEqual(bought.status_code, status.HTTP_200_OK)
        after_buy = self.client.get(reverse("marketing-me"))
        self.assertIsNone(after_buy.data["data"]["trial_lesson"])
        self.assertTrue(any("Buying the courses one by one" in message.body for message in mail.outbox))

    def test_gold_and_legacy_seats_open_existing_plans(self):
        self.client.force_authenticate(user=self.admin)
        gold = self.client.post(
            reverse("marketing-sponsor-codes"),
            {
                "code": "GOLDSEAT",
                "seat": "GOLD",
                "interval": "MONTHLY",
                "discount_percent": "25.00",
                "max_redemptions": 1,
            },
            format="json",
        )
        self.assertEqual(gold.status_code, status.HTTP_201_CREATED)
        self.assertEqual(gold.data["data"]["plan"], "PERSONAL")
        legacy = self.client.post(
            reverse("marketing-sponsor-codes"),
            {
                "code": "LEGACYSEAT",
                "seat": "LEGACY",
                "interval": "MONTHLY",
                "discount_percent": "10.00",
                "max_redemptions": 1,
            },
            format="json",
        )
        self.assertEqual(legacy.status_code, status.HTTP_201_CREATED)
        self.assertEqual(legacy.data["data"]["plan"], "ALL_ACCESS")

    def test_single_course_credit_upgrades_to_parent_pathway(self):
        note_single_course_purchase(self.student, self.course)
        offer = CourseUpgradeOffer.objects.get(user=self.student, course_id=self.course.id)
        self.assertEqual(offer.credit_amount, Decimal("40.00"))
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [offer.pathway_id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        paid = Decimal(response.data["data"]["enrolled_pathways"][0]["price_paid"])
        offer.pathway.refresh_from_db()
        self.assertEqual(paid, offer.pathway.base_price - Decimal("40.00"))
        self.assertEqual(offer.pathway.base_price, Pathway.objects.get(pk=offer.pathway_id).base_price)

    def test_membership_can_pause_and_resume(self):
        self.client.force_authenticate(user=self.student)
        self.client.post(
            reverse("membership-checkout"),
            {"plan": "ALL_ACCESS", "interval": "MONTHLY"},
            format="json",
        )
        paused = self.client.post(reverse("membership-pause"))
        self.assertEqual(paused.status_code, status.HTTP_200_OK)
        self.assertEqual(paused.data["data"]["status"], "PAUSED")
        self.assertTrue(paused.data["data"]["is_current"])
        resumed = self.client.post(reverse("membership-resume"))
        self.assertEqual(resumed.status_code, status.HTTP_200_OK)
        self.assertEqual(Membership.objects.get(user=self.student).status, "ACTIVE")

    def test_activation_sets_day_one_drill_and_calendar(self):
        start_activation(self.student, self.recruiting)
        self.client.force_authenticate(user=self.student)
        snapshot = self.client.get(reverse("marketing-me"))
        self.assertEqual(snapshot.status_code, status.HTTP_200_OK)
        self.assertIsNone(snapshot.data["data"]["activation"]["day1_drill_on"])
        self.assertFalse(snapshot.data["data"]["activation"]["diagnostic_complete"])
        calendar = self.client.get(reverse("marketing-calendar"))
        ics = calendar.data["data"]["ics"]
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("SUMMARY:Cool Nerds Daily Drill", ics)
        self.assertIn("RRULE:FREQ=WEEKLY", ics)
        self.assertIn("DTSTART;TZID=", ics)
        self.assertIn("calendar.google.com/calendar/render", calendar.data["data"]["google_url"])

    def test_sprint_keeps_sticker_price_and_admin_sees_impact(self):
        now = timezone.now()
        SeasonalSprint.objects.create(
            name="Signing sprint",
            season=SeasonalSprint.Season.SIGNING,
            bundle=SeasonalSprint.Bundle.ACCOUNTABILITY,
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(days=30),
        )
        self.client.force_authenticate(user=self.student)
        self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.recruiting.id]},
            format="json",
        )
        self.recruiting.refresh_from_db()
        self.assertEqual(self.recruiting.base_price, Decimal("499.00"))
        snapshot = self.client.get(reverse("marketing-me"))
        self.assertTrue(snapshot.data["data"]["seasonal_sprint"]["enrolled"])

        self.client.force_authenticate(user=self.admin)
        impact = self.client.get(reverse("marketing-impact"))
        self.assertEqual(impact.status_code, status.HTTP_200_OK)
        self.assertIn("average_completion", impact.data["data"])
        self.assertIn("course_readiness_badges", impact.data["data"])
        sprint = SeasonalSprint.objects.get(name="Signing sprint")
        self.assertTrue(sprint.live_session_id)

    def test_diagnostic_coach_and_unset_referrer_credit(self):
        from daily_drill.models import DrillOption, DrillQuestion
        from marketing.models import LearnerContact, MarketingSetting

        question = DrillQuestion.objects.create(
            scenario="A recruiter asks for your highlight film tonight.",
            guidelines="Pick the next honest step.",
            status=Status.PUBLISHED,
        )
        option = DrillOption.objects.create(
            question=question,
            key="A",
            text="Send the film and ask what they still need.",
            impact="Clear next step.",
            rationale="The recruiter can act on it.",
            score=80,
        )
        self.client.force_authenticate(user=self.student)
        diagnostic = self.client.get(reverse("marketing-diagnostic"))
        self.assertEqual(diagnostic.status_code, status.HTTP_200_OK)
        chosen = diagnostic.data["data"]["options"][0]["id"]
        saved = self.client.post(
            reverse("marketing-diagnostic"),
            {"option_id": chosen},
            format="json",
        )
        self.assertEqual(saved.status_code, status.HTTP_200_OK)
        self.assertTrue(saved.data["data"]["day1_drill_on"])
        self.assertEqual(saved.data["data"]["selected_option_id"], chosen)
        again = self.client.get(reverse("marketing-diagnostic"))
        self.assertEqual(again.data["data"]["selected_option_id"], chosen)
        self.assertNotIn("score", again.data["data"]["options"][0])
        after_quiz = self.client.get(reverse("marketing-me"))
        self.assertTrue(after_quiz.data["data"]["activation"]["diagnostic_complete"])
        self.assertFalse(after_quiz.data["data"]["activation"]["day1_drill_complete"])
        weekly = self.client.post(
            reverse("marketing-weekly-target"),
            {"weekly_hours": 4},
            format="json",
        )
        self.assertEqual(weekly.status_code, status.HTTP_200_OK)
        self.assertEqual(weekly.data["data"]["weekly_hours"], 4)
        coach = self.client.post(
            reverse("marketing-coach"),
            {"coach_name": "Coach Lee", "coach_email": "coach.lee@example.com"},
            format="json",
        )
        self.assertEqual(coach.status_code, status.HTTP_200_OK)
        self.assertEqual(
            LearnerContact.objects.get(user=self.student).coach_email,
            "coach.lee@example.com",
        )
        refresher = self.client.get(reverse("marketing-refresher"))
        self.assertEqual(refresher.status_code, status.HTTP_200_OK)
        self.assertEqual(refresher.data["data"]["minutes"], 10)

        self.client.force_authenticate(user=self.admin)
        credit = self.client.get(reverse("marketing-referrer-credit"))
        self.assertEqual(credit.status_code, status.HTTP_200_OK)
        self.assertIsNone(MarketingSetting.load().referrer_credit_amount)
        self.assertIsNone(credit.data["data"]["referrer_credit_amount"])

    def test_day_90_repeats_the_existing_reactivation_mail(self):
        from marketing.models import MarketingSetting, ReactivationNotice
        from marketing.services import send_reactivation_notices
        from progress.models import LearningActivity

        MarketingSetting.load()
        PathwayEnrollment.objects.create(
            user=self.student,
            pathway=self.recruiting,
            source=PathwayEnrollment.AccessSource.PURCHASE,
            price_paid=self.recruiting.base_price,
        )
        activity = LearningActivity.objects.create(
            student=self.student,
            activity_type=LearningActivity.ActivityType.LESSON_VIEW,
            course=self.course,
        )
        LearningActivity.objects.filter(pk=activity.pk).update(
            created_at=timezone.now() - timedelta(days=91)
        )

        send_reactivation_notices()
        self.assertTrue(
            ReactivationNotice.objects.filter(
                user=self.student, kind=ReactivationNotice.Kind.DORMANT
            ).exists()
        )
        self.assertTrue(
            ReactivationNotice.objects.filter(
                user=self.student, kind=ReactivationNotice.Kind.DORMANT_DAY_90
            ).exists()
        )
        subjects = [message.subject for message in mail.outbox]
        self.assertEqual(subjects.count("Pick up your Cool Nerds pathway"), 2)

        send_reactivation_notices()
        self.assertEqual(
            [message.subject for message in mail.outbox].count(
                "Pick up your Cool Nerds pathway"
            ),
            2,
        )
