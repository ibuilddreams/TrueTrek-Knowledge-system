from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from courses.models import Category, Course
from enrollments.models import Enrollment
from progress.models import CourseProgress

from .services import get_student_dashboard

UserModel = get_user_model()


class StudentDashboardCourseCountsTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Dashboard counts")
        self.student = UserModel.objects.create_user(
            username="dashboardcounts",
            email="dashboardcounts@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.done = Course.objects.create(
            title="Finished course", code="DN-101", category=self.category
        )
        self.open_course = Course.objects.create(
            title="Open course", code="OP-101", category=self.category
        )
        Enrollment.objects.create(student=self.student, course=self.done)
        Enrollment.objects.create(student=self.student, course=self.open_course)
        CourseProgress.objects.create(
            student=self.student,
            course=self.done,
            completion_percentage=Decimal("100.00"),
            is_completed=True,
        )
        CourseProgress.objects.create(
            student=self.student,
            course=self.open_course,
            completion_percentage=Decimal("40.00"),
            is_completed=False,
        )

    def test_completed_course_is_not_also_counted_in_progress(self):
        stats = get_student_dashboard(self.student)["statistics"]

        self.assertEqual(stats["enrolled_courses"], 2)
        self.assertEqual(stats["completed_courses"], 1)
        self.assertEqual(stats["active_courses"], 1)
