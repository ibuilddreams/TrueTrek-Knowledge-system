from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from common.models import Status
from courses.levels import parse_level_label
from courses.models import Category, Course, CourseInstructor
from pathways.models import Pathway, PathwayCourse
from progress.models import CourseProgress

from ..models import Enrollment

UserModel = get_user_model()


class ParseLevelLabelTests(SimpleTestCase):
    def test_reads_the_structured_segment(self):
        description = (
            "Establishing the transition from athlete to CEO.\n\n"
            "Provider: Cool Nerds · 1 credit · Grades 9–12 · "
            "Level 1: Foundational Executive Readiness · Format: Online"
        )

        # Older copy says "Level"; the student-facing label is always "Tier".
        self.assertEqual(
            parse_level_label(description),
            "Tier 1: Foundational Executive Readiness",
        )

    def test_stops_at_the_next_segment(self):
        self.assertEqual(
            parse_level_label("x · Level 4: Scaling & Legacy · Format: Online"),
            "Tier 4: Scaling & Legacy",
        )

    def test_reads_the_tier_spelling_too(self):
        # Coaching's sheet (and the rest of the catalog after reband) uses
        # "Tier"; older rows may still say "Level" — both are the same band.
        self.assertEqual(
            parse_level_label(
                "x · Tier 1: Foundations · Format: Online"
            ),
            "Tier 1: Foundations",
        )

    def test_a_course_without_a_level_gets_nothing(self):
        self.assertEqual(parse_level_label("A course with no level segment."), "")
        self.assertEqual(parse_level_label(""), "")
        self.assertEqual(parse_level_label(None), "")


class StudentCertificatesViewTests(APITestCase):
    def setUp(self):
        self.url = reverse("enrollment-student-certificates")
        self.category, _ = Category.objects.get_or_create(name="Professional")
        self.course = Course.objects.create(
            title="CEO-101: The Athlete CEO Mindset",
            code="CEO-101",
            category=self.category,
            status=Status.PUBLISHED,
            description=(
                "Provider: Cool Nerds · 1 credit · Grades 9–12 · "
                "Level 1: Foundational Executive Readiness · Format: Online"
            ),
        )
        self.student = UserModel.objects.create_user(
            username="certstudent",
            email="certstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.teacher = UserModel.objects.create_user(
            username="certteacher",
            email="certteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
            name="Dana Okafor",
        )
        Enrollment.objects.create(
            student=self.student, course=self.course, teacher=self.teacher
        )
        self.pathway, _ = Pathway.objects.get_or_create(
            name="The Athlete CEO Pathway", defaults={"status": Status.PUBLISHED}
        )
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course, order=1)
        self.completed_at = timezone.now() - timedelta(days=30)
        self.progress = CourseProgress.objects.create(
            student=self.student,
            course=self.course,
            completion_percentage=100,
            is_completed=True,
            completed_at=self.completed_at,
        )

    def _fetch(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["data"]

    def test_carries_everything_the_certificate_prints(self):
        row = self._fetch()[0]

        self.assertEqual(row["course"]["code"], "CEO-101")
        self.assertEqual(row["course"]["pathway"], "The Athlete CEO Pathway")
        self.assertEqual(
            row["course"]["level"], "Tier 1: Foundational Executive Readiness"
        )
        self.assertEqual(row["instructor"], "Dana Okafor")

    def test_dates_the_certificate_when_the_course_was_finished(self):
        """`completed_at`, which is stamped once, not `updated_at`, which moves.

        A certificate's date of completion is the day it was earned; saving
        the progress row again for any reason must not re-date it.
        """
        self.progress.completion_percentage = 100
        self.progress.save()

        self.assertEqual(self._fetch()[0]["completed_at"], self.completed_at)

    def test_falls_back_to_the_courses_lead_instructor(self):
        Enrollment.objects.filter(student=self.student).update(teacher=None)
        lead = UserModel.objects.create_user(
            username="leadteacher",
            email="leadteacher@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
            name="Sam Rivera",
        )
        CourseInstructor.objects.create(
            course=self.course, instructor=lead, is_lead=True
        )

        self.assertEqual(self._fetch()[0]["instructor"], "Sam Rivera")

    def test_a_course_with_no_teacher_names_nobody(self):
        Enrollment.objects.filter(student=self.student).update(teacher=None)

        self.assertEqual(self._fetch()[0]["instructor"], "")

    def test_a_students_own_bundle_is_never_printed_as_a_pathway(self):
        """A custom bundle is the student's own shopping list, not an award.

        `catalog_pathways()` is what keeps it off the certificate; without it
        a student could name their own certificate by building a bundle.
        """
        PathwayCourse.objects.all().delete()
        mine = Pathway.objects.create(
            name="My Own Bundle",
            status=Status.PUBLISHED,
            is_custom=True,
            created_by=self.student,
        )
        PathwayCourse.objects.create(pathway=mine, course=self.course, order=1)

        self.assertEqual(self._fetch()[0]["course"]["pathway"], "")

    def test_a_course_outside_a_pathway_carries_no_level_or_pathway(self):
        PathwayCourse.objects.all().delete()
        self.course.description = "A course with no structured segment."
        self.course.save()

        row = self._fetch()[0]
        self.assertEqual(row["course"]["pathway"], "")
        self.assertEqual(row["course"]["level"], "")

    def test_another_students_certificates_are_not_listed(self):
        other = UserModel.objects.create_user(
            username="othercert",
            email="othercert@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.client.force_authenticate(user=other)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"], [])
