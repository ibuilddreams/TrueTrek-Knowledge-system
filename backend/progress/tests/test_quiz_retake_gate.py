"""Quiz retake gate: 3 attempts (2 retakes), then rewatch the previous video
and read the module recap."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from common.models import Status
from courses.models import Category, Course
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Quiz, QuizAttempt, QuizResult

from ..models import LessonProgress
from ..services import (
    MAX_QUIZ_ATTEMPTS_PER_CYCLE,
    MAX_QUIZ_RETAKES_PER_CYCLE,
    MODULE_LOCK_FAILURE_THRESHOLD,
    assert_quiz_retake_allowed,
    get_module_lock_map,
    get_quiz_retake_gate,
    mark_lesson_complete,
    mark_module_recap_reviewed,
    reset_lessons_for_quiz_retry,
    _lessons_for_quiz_review,
)

UserModel = get_user_model()


def _make_student(username):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=UserModel.Roles.STUDENT,
    )


def _record_attempt(student, quiz, is_passed, attempt_number):
    attempt = QuizAttempt.objects.create(
        quiz=quiz,
        student=student,
        attempt_number=attempt_number,
        status=QuizAttempt.AttemptStatus.GRADED,
        ended_at=timezone.now(),
    )
    QuizResult.objects.create(
        attempt=attempt,
        score=Decimal("0") if not is_passed else Decimal("100"),
        percentage=Decimal("0.00") if not is_passed else Decimal("100.00"),
        is_passed=is_passed,
    )
    return attempt


class QuizRetakeGateTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Programming")
        self.course = Course.objects.create(title="Intro to Python", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1", order=1)
        self.module_2 = Module.objects.create(course=self.course, title="Module 2", order=2)
        self.earlier_lesson = Lesson.objects.create(
            module=self.module, title="Warm-up text", order=1, content_type="TEXT"
        )
        self.lesson = Lesson.objects.create(
            module=self.module, title="Lesson video", order=2, content_type="VIDEO"
        )
        self.quiz = Quiz.objects.create(
            course=self.course,
            module=self.module,
            title="Quiz 1",
            order=3,
            passing_score=40,
            status=Status.PUBLISHED,
        )
        self.student = _make_student("retakestudent")
        mark_lesson_complete(self.student, self.earlier_lesson)
        mark_lesson_complete(self.student, self.lesson)
        # The review step is the video *and* the module recap, so a student
        # sitting their first quiz has done both halves of it once.
        mark_module_recap_reviewed(self.student, self.module)

    def test_cycle_is_three_attempts_and_two_retakes(self):
        self.assertEqual(MAX_QUIZ_ATTEMPTS_PER_CYCLE, 3)
        self.assertEqual(MAX_QUIZ_RETAKES_PER_CYCLE, 2)

    def test_review_targets_previous_video_only(self):
        review = _lessons_for_quiz_review(self.quiz)
        self.assertEqual([lesson.id for lesson in review], [self.lesson.id])

    def test_no_gate_before_any_attempt(self):
        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertTrue(gate["can_retake"])
        self.assertEqual(gate["attempts_in_cycle"], 0)
        self.assertEqual(gate["retakes_remaining"], 2)
        assert_quiz_retake_allowed(self.student, self.quiz)

    def test_fresh_student_without_video_complete_is_not_exhausted(self):
        """Incomplete review video must not invent a spent 3/3 cycle."""
        student = _make_student("freshretake")
        gate = get_quiz_retake_gate(student, self.quiz)
        self.assertEqual(gate["attempts_in_cycle"], 0)
        self.assertFalse(gate["requires_lesson_review"])
        self.assertFalse(gate["blocked_after_fails"])
        self.assertEqual(gate["reason"], "")
        self.assertTrue(gate["can_retake"])
        assert_quiz_retake_allowed(student, self.quiz)

    def test_first_and_second_attempt_allow_retake(self):
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=1)
        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertEqual(gate["attempts_in_cycle"], 1)
        self.assertEqual(gate["retakes_remaining"], 2)
        self.assertTrue(gate["can_retake"])

        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=2)
        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertEqual(gate["attempts_in_cycle"], 2)
        self.assertEqual(gate["retakes_remaining"], 1)
        self.assertTrue(gate["can_retake"])
        assert_quiz_retake_allowed(self.student, self.quiz)

        # Two fails already lock later modules; retake on this quiz stays open.
        lock_map = get_module_lock_map(self.student, self.course)
        self.assertIn(self.module_2.id, lock_map)
        self.assertNotIn(self.module.id, lock_map)
        self.assertEqual(MODULE_LOCK_FAILURE_THRESHOLD, 2)

    def test_third_attempt_blocks_until_video_and_recap_are_redone(self):
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=1)
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=2)
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=3)
        reset_lessons_for_quiz_retry(self.student, self.quiz)

        # Only the previous video clears — earlier lessons stay complete.
        self.assertFalse(
            LessonProgress.objects.get(student=self.student, lesson=self.lesson).is_completed
        )
        self.assertTrue(
            LessonProgress.objects.get(
                student=self.student, lesson=self.earlier_lesson
            ).is_completed
        )

        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertEqual(gate["attempts_in_cycle"], MAX_QUIZ_ATTEMPTS_PER_CYCLE)
        self.assertFalse(gate["can_retake"])
        self.assertTrue(gate["requires_lesson_review"])
        self.assertEqual(gate["review_lesson_ids"], [self.lesson.id])
        self.assertIn("3 attempts", gate["reason"])
        self.assertIn("Lesson video", gate["reason"])
        with self.assertRaises(ValueError):
            assert_quiz_retake_allowed(self.student, self.quiz)

        # Rewatching alone is not the whole review step: the recap was read
        # before these three attempts, so it is still outstanding.
        mark_lesson_complete(self.student, self.lesson)
        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertFalse(gate["can_retake"])
        self.assertFalse(gate["requires_lesson_review"])
        self.assertTrue(gate["requires_recap_review"])
        self.assertEqual(gate["recap_module_id"], self.module.id)
        self.assertIn("recap", gate["reason"])
        self.assertNotIn("rewatch", gate["reason"])

        # Reading it opens a fresh cycle of three.
        mark_module_recap_reviewed(self.student, self.module)
        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertEqual(gate["attempts_in_cycle"], 0)
        self.assertTrue(gate["can_retake"])
        self.assertTrue(gate["recap_reviewed"])
        self.assertEqual(gate["retakes_remaining"], 2)

    def test_reading_the_recap_alone_does_not_open_a_cycle(self):
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=1)
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=2)
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=3)
        reset_lessons_for_quiz_retry(self.student, self.quiz)

        mark_module_recap_reviewed(self.student, self.module)

        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertFalse(gate["can_retake"])
        self.assertTrue(gate["requires_lesson_review"])
        self.assertFalse(gate["requires_recap_review"])
        self.assertIn("rewatch", gate["reason"])
        with self.assertRaises(ValueError):
            assert_quiz_retake_allowed(self.student, self.quiz)

    def test_a_course_level_quiz_is_never_gated_on_a_recap(self):
        course_quiz = Quiz.objects.create(
            course=self.course,
            title="Course-wide quiz",
            order=1,
            passing_score=40,
            status=Status.PUBLISHED,
        )
        _record_attempt(self.student, course_quiz, is_passed=False, attempt_number=1)

        gate = get_quiz_retake_gate(self.student, course_quiz)

        self.assertFalse(gate["requires_recap_review"])
        self.assertTrue(gate["recap_reviewed"])
        self.assertIsNone(gate["recap_module_id"])
        self.assertTrue(gate["can_retake"])

    def test_pass_clears_the_gate(self):
        _record_attempt(self.student, self.quiz, is_passed=False, attempt_number=1)
        _record_attempt(self.student, self.quiz, is_passed=True, attempt_number=2)

        gate = get_quiz_retake_gate(self.student, self.quiz)
        self.assertEqual(gate["failed_count"], 0)
        self.assertTrue(gate["can_retake"])
        self.assertEqual(get_module_lock_map(self.student, self.course), {})
