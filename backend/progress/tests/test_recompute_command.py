"""`manage.py recompute_progress` — the repair for figures already stored
wrong, which nothing a student does would correct on its own.
"""

from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from common.models import Status
from courses.models import Category, Course
from enrollments.models import Enrollment
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Quiz, QuizAttempt, QuizResult

from ..models import CourseProgress, ModuleProgress

UserModel = get_user_model()


class RecomputeProgressCommandTests(TestCase):
    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="stranded",
            email="stranded@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.course = Course.objects.create(
            title="Stranded course",
            code="STR-101-T",
            category=Category.objects.get_or_create(name="Athletic")[0],
            status=Status.PUBLISHED,
        )
        self.module = Module.objects.create(course=self.course, title="Only module", order=0)
        Lesson.objects.create(
            module=self.module,
            title="Only lesson",
            content_type=Lesson.ContentType.TEXT,
            order=0,
        )
        self.quiz = Quiz.objects.create(
            course=self.course,
            module=self.module,
            title="Only quiz",
            status=Status.PUBLISHED,
            passing_score=70,
            order=0,
        )
        Enrollment.objects.create(student=self.student, course=self.course)

    def _strand_a_half_finished_figure(self):
        """The shape a server reseeded before the quiz receivers existed is
        in: real lesson and quiz work done, a stored figure that never saw
        the quiz half."""
        from progress.models import LessonProgress

        LessonProgress.objects.create(
            student=self.student,
            lesson=Lesson.objects.get(module=self.module),
            is_completed=True,
            completed_at=timezone.now(),
        )
        attempt = QuizAttempt.objects.create(
            quiz=self.quiz,
            student=self.student,
            attempt_number=1,
            status=QuizAttempt.AttemptStatus.GRADED,
            ended_at=timezone.now(),
        )
        # bulk_create, so the post_save receiver in progress/signals.py does
        # not fire — this is reproducing the state of a row written before
        # that receiver existed.
        QuizResult.objects.bulk_create(
            [
                QuizResult(
                    attempt=attempt,
                    score=Decimal("100"),
                    percentage=Decimal("100.00"),
                    is_passed=True,
                )
            ]
        )
        CourseProgress.objects.create(
            student=self.student,
            course=self.course,
            completion_percentage=Decimal("50.00"),
            is_completed=False,
        )

    def test_it_repairs_a_stranded_figure(self):
        self._strand_a_half_finished_figure()

        call_command("recompute_progress", stdout=StringIO())

        progress = CourseProgress.objects.get(student=self.student, course=self.course)
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)
        self.assertIsNotNone(progress.completed_at)
        module_row = ModuleProgress.objects.get(student=self.student, module=self.module)
        self.assertTrue(module_row.is_completed)

    def test_a_dry_run_reports_without_writing(self):
        self._strand_a_half_finished_figure()
        out = StringIO()

        call_command("recompute_progress", "--dry-run", stdout=out)

        self.assertIn("50%", out.getvalue())
        self.assertIn("100% complete", out.getvalue())
        self.assertEqual(
            CourseProgress.objects.get(
                student=self.student, course=self.course
            ).completion_percentage,
            Decimal("50.00"),
        )

    def test_running_it_twice_changes_nothing_the_second_time(self):
        self._strand_a_half_finished_figure()
        call_command("recompute_progress", stdout=StringIO())

        out = StringIO()
        call_command("recompute_progress", stdout=out)

        self.assertIn("0 changed", out.getvalue())

    def test_it_can_be_pointed_at_one_course(self):
        self._strand_a_half_finished_figure()
        other = Course.objects.create(
            title="Untouched",
            code="UNT-101-T",
            category=Category.objects.get_or_create(name="Athletic")[0],
            status=Status.PUBLISHED,
        )
        Enrollment.objects.create(student=self.student, course=other)

        out = StringIO()
        call_command("recompute_progress", "--course", "STR-101-T", stdout=out)

        self.assertIn("Checked 1 enrolment(s)", out.getvalue())
        self.assertFalse(
            CourseProgress.objects.filter(student=self.student, course=other).exists()
        )

    def test_it_skips_an_enrolment_the_student_never_opened(self):
        """Nothing to recompute, and writing a 0% row would churn every tier
        recalculation on the server to say what no row already said."""
        other_student = UserModel.objects.create_user(
            username="browser",
            email="browser@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        Enrollment.objects.create(student=other_student, course=self.course)
        self._strand_a_half_finished_figure()

        out = StringIO()
        call_command("recompute_progress", stdout=out)

        self.assertIn("Checked 1 enrolment(s)", out.getvalue())
        self.assertFalse(
            CourseProgress.objects.filter(student=other_student, course=self.course).exists()
        )

    def test_all_visits_the_untouched_enrolment_too(self):
        other_student = UserModel.objects.create_user(
            username="browser2",
            email="browser2@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        Enrollment.objects.create(student=other_student, course=self.course)
        self._strand_a_half_finished_figure()

        call_command("recompute_progress", "--all", stdout=StringIO())

        row = CourseProgress.objects.get(student=other_student, course=self.course)
        self.assertEqual(row.completion_percentage, Decimal("0.00"))
        self.assertFalse(row.is_completed)

    def test_it_sends_no_milestone_mail_by_default(self):
        from django.core import mail

        self._strand_a_half_finished_figure()
        call_command("recompute_progress", stdout=StringIO())

        self.assertEqual(len(mail.outbox), 0)
