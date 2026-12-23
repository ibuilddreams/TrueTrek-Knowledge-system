"""What a stored module/course progress figure is, and when it is re-derived.

A course is its lessons, its published quizzes and its published assignments:
a lesson counts when it is completed, a quiz when it has ever been passed, an
assignment when it has been graded.

The bug these pin: nothing recomputed progress when a quiz was scored or an
assignment marked, so a student who finished every lesson and then passed
every quiz stayed on the figure the last lesson wrote — all lessons and no
quizzes, 18/24 = 75% on a course they had actually finished, with no action
left that would move it.
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from common.models import Status
from assignments.models import Assignment, AssignmentSubmission
from assignments.services import grade_submission
from courses.models import Category, Course
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Choice, Question, Quiz, QuizAttempt, QuizResult
from quizzes.services import grade_quiz_answer, start_quiz_attempt, submit_quiz_attempt

from ..models import CourseProgress, ModuleProgress
from ..services import mark_lesson_complete

UserModel = get_user_model()


class ProgressRecomputeTests(TestCase):
    """A six-module course shaped like the one this was found on: three
    lessons, one published quiz and one published assignment per module —
    18 + 6 + 6 = 30 items."""

    MODULES = 6
    LESSONS_PER_MODULE = 3
    TOTAL_ITEMS = 30

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="runner",
            email="runner@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.category = Category.objects.get_or_create(name="Athletic")[0]
        self.course = Course.objects.create(
            title="Identity Beyond the Jersey",
            code="MT-101-T",
            category=self.category,
            status=Status.PUBLISHED,
        )
        self.modules = []
        self.lessons = []
        self.quizzes = []
        self.assignments = []
        for index in range(self.MODULES):
            module = Module.objects.create(
                course=self.course, title=f"Module {index + 1}", order=index
            )
            self.modules.append(module)
            for lesson_index in range(self.LESSONS_PER_MODULE):
                self.lessons.append(
                    Lesson.objects.create(
                        module=module,
                        title=f"Lesson {index + 1}.{lesson_index + 1}",
                        content_type=Lesson.ContentType.TEXT,
                        order=lesson_index,
                    )
                )
            self.quizzes.append(
                Quiz.objects.create(
                    course=self.course,
                    module=module,
                    title=f"Knowledge Check {index + 1}",
                    status=Status.PUBLISHED,
                    passing_score=70,
                    order=index,
                )
            )
            self.assignments.append(
                Assignment.objects.create(
                    course=self.course,
                    module=module,
                    title=f"Workbook {index + 1}",
                    status=Status.PUBLISHED,
                    due_date=timezone.now() + timedelta(days=7),
                    total_marks=100,
                    order=index,
                )
            )

    # -- helpers ---------------------------------------------------------

    def _finish_every_lesson(self):
        for lesson in self.lessons:
            mark_lesson_complete(self.student, lesson)

    def _record_result(self, quiz, is_passed, attempt_number=1):
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            student=self.student,
            attempt_number=attempt_number,
            status=QuizAttempt.AttemptStatus.GRADED,
            ended_at=timezone.now(),
        )
        return QuizResult.objects.create(
            attempt=attempt,
            score=Decimal("100") if is_passed else Decimal("0"),
            percentage=Decimal("100.00") if is_passed else Decimal("0.00"),
            is_passed=is_passed,
        )

    def _submit(self, assignment):
        return AssignmentSubmission.objects.create(
            assignment=assignment,
            student=self.student,
            status=AssignmentSubmission.SubmissionStatus.SUBMITTED,
            submitted_at=timezone.now(),
        )

    def _grade(self, assignment, marks=80):
        submission = AssignmentSubmission.objects.filter(
            assignment=assignment, student=self.student
        ).first() or self._submit(assignment)
        return grade_submission(submission, grader=None, marks=marks)

    def _course_progress(self):
        return CourseProgress.objects.get(student=self.student, course=self.course)

    # -- the bug ---------------------------------------------------------

    def test_lessons_alone_are_three_fifths_of_this_course(self):
        """18 lessons of 18 lessons + 6 quizzes + 6 assignments."""
        self._finish_every_lesson()

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("60.00"))
        self.assertFalse(progress.is_completed)

    def test_lessons_and_quizzes_are_not_the_whole_course(self):
        """The figure the bug froze at was 18/24, because assignments were
        not in the formula at all. 24 of 30 now."""
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=True)

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("80.00"))
        self.assertFalse(progress.is_completed)

    def test_finishing_everything_completes_the_course(self):
        """The reported bug. Lessons, then quizzes, then assignments — the
        order a student actually works in, and the one where nothing was
        left to recompute the figure."""
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=True)
        for assignment in self.assignments:
            self._grade(assignment)

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)
        self.assertIsNotNone(progress.completed_at)

    def _finish_everything(self):
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=True)
        for assignment in self.assignments:
            self._grade(assignment)

    def test_every_module_is_completed_too(self):
        self._finish_everything()

        rows = ModuleProgress.objects.filter(student=self.student, module__course=self.course)
        self.assertEqual(rows.count(), self.MODULES)
        self.assertTrue(all(row.is_completed for row in rows))
        self.assertTrue(all(row.completion_percentage == Decimal("100.00") for row in rows))

    def test_one_passed_quiz_moves_the_figure_on_its_own(self):
        """No lesson is completed afterwards — the quiz result is the only
        thing that happened, and it has to be enough."""
        self._finish_every_lesson()
        self._record_result(self.quizzes[0], is_passed=True)

        # 19 of 30.
        self.assertEqual(self._course_progress().completion_percentage, Decimal("63.33"))

    def test_one_graded_assignment_moves_the_figure_on_its_own(self):
        self._finish_every_lesson()
        self._grade(self.assignments[0])

        # 19 of 30.
        self.assertEqual(self._course_progress().completion_percentage, Decimal("63.33"))

    # -- a pass, not an attempt ------------------------------------------

    def test_failing_every_quiz_never_completes_the_course(self):
        """Counting any settled attempt would have handed this student a
        certificate for a course they failed every quiz in."""
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=False)
        for assignment in self.assignments:
            self._grade(assignment)

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("80.00"))
        self.assertFalse(progress.is_completed)

    def test_a_pass_is_remembered_after_a_failed_retake(self):
        """Attempts are unlimited: a student who clears a quiz and then
        retakes it for a better mark has still cleared it."""
        self._finish_everything()
        self._record_result(self.quizzes[0], is_passed=False, attempt_number=2)

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)

    def test_an_unpublished_quiz_cannot_push_the_figure_past_one_hundred(self):
        self._finish_everything()
        extra = Quiz.objects.create(
            course=self.course, title="Draft check", status=Status.DRAFT, passing_score=70
        )
        self._record_result(extra, is_passed=True)

        self.assertEqual(self._course_progress().completion_percentage, Decimal("100.00"))

    def test_a_course_level_quiz_counts_without_a_module(self):
        """A quiz with no module is in the course total, so the course is not
        finished until it is passed — but it is in no module's total, so
        every module still reads 100%."""
        course_quiz = Quiz.objects.create(
            course=self.course, title="Final", status=Status.PUBLISHED, passing_score=70
        )
        self._finish_everything()

        # 30 of 31 — the final is outstanding.
        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("96.77"))
        self.assertFalse(progress.is_completed)
        self.assertTrue(
            all(
                row.is_completed
                for row in ModuleProgress.objects.filter(
                    student=self.student, module__course=self.course
                )
            )
        )

        self._record_result(course_quiz, is_passed=True)
        self.assertEqual(self._course_progress().completion_percentage, Decimal("100.00"))
        self.assertTrue(self._course_progress().is_completed)

    def test_completed_at_is_not_moved_by_a_later_recompute(self):
        self._finish_everything()
        first = self._course_progress().completed_at

        self._record_result(self.quizzes[0], is_passed=True, attempt_number=2)

        self.assertEqual(self._course_progress().completed_at, first)

    # -- graded, not merely handed in ------------------------------------

    def test_an_ungraded_submission_does_not_complete_the_course(self):
        """Handing work in is half of it: a course is finished when its work
        has been done *and* assessed."""
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=True)
        for assignment in self.assignments:
            self._submit(assignment)

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("80.00"))
        self.assertFalse(progress.is_completed)

    def test_grading_the_last_assignment_is_what_finishes_the_course(self):
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=True)
        for assignment in self.assignments:
            self._submit(assignment)
        for assignment in self.assignments[:-1]:
            self._grade(assignment)

        self.assertFalse(self._course_progress().is_completed)

        self._grade(self.assignments[-1])

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)

    def test_a_graded_assignment_counts_whatever_the_mark_was(self):
        """An assignment carries no pass mark, so there is nothing to clear
        — GRADED is the whole of what "assessed" can mean."""
        self._finish_every_lesson()
        for quiz in self.quizzes:
            self._record_result(quiz, is_passed=True)
        for assignment in self.assignments:
            self._grade(assignment, marks=0)

        self.assertTrue(self._course_progress().is_completed)

    def test_resubmitting_takes_the_assignment_back_out_of_the_count(self):
        """Resubmission clears the grade, so the course stops being finished
        until it is marked again."""
        self._finish_everything()
        self.assertTrue(self._course_progress().is_completed)

        resubmitted = AssignmentSubmission.objects.get(
            assignment=self.assignments[0], student=self.student
        )
        resubmitted.status = AssignmentSubmission.SubmissionStatus.RESUBMITTED
        resubmitted.marks = None
        resubmitted.graded_at = None
        resubmitted.save()

        progress = self._course_progress()
        self.assertEqual(progress.completion_percentage, Decimal("96.67"))
        self.assertFalse(progress.is_completed)
        self.assertIsNone(progress.completed_at)

    def test_a_draft_assignment_is_in_nobody_s_total(self):
        Assignment.objects.create(
            course=self.course,
            module=self.modules[0],
            title="Not published yet",
            status=Status.DRAFT,
            due_date=timezone.now() + timedelta(days=7),
            total_marks=100,
            order=99,
        )
        self._finish_everything()

        self.assertEqual(self._course_progress().completion_percentage, Decimal("100.00"))


class QuizSubmissionUpdatesProgressTests(TestCase):
    """The same thing through the real submit and grading paths, rather than
    by writing a QuizResult directly."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="sitter",
            email="sitter@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.teacher = UserModel.objects.create_user(
            username="marker",
            email="marker@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        self.course = Course.objects.create(
            title="One module course",
            code="ONE-101-T",
            category=Category.objects.get_or_create(name="Mindset")[0],
            status=Status.PUBLISHED,
        )
        self.module = Module.objects.create(course=self.course, title="Only module", order=0)
        self.lesson = Lesson.objects.create(
            module=self.module,
            title="The only lesson",
            content_type=Lesson.ContentType.TEXT,
            order=0,
        )
        self.quiz = Quiz.objects.create(
            course=self.course,
            module=self.module,
            title="The only quiz",
            status=Status.PUBLISHED,
            passing_score=50,
            order=0,
        )

    def test_submitting_a_passing_quiz_completes_the_course(self):
        question = Question.objects.create(
            quiz=self.quiz, text="2 + 2?", question_type=Question.QuestionType.MCQ, marks=1
        )
        right = Choice.objects.create(question=question, text="4", is_correct=True)
        Choice.objects.create(question=question, text="5", is_correct=False)

        mark_lesson_complete(self.student, self.lesson)
        self.assertEqual(
            CourseProgress.objects.get(
                student=self.student, course=self.course
            ).completion_percentage,
            Decimal("50.00"),
        )

        attempt, _ = start_quiz_attempt(self.student, self.quiz)
        submit_quiz_attempt(attempt, [{"question": question.id, "selected_choice": right.id}])

        progress = CourseProgress.objects.get(student=self.student, course=self.course)
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)

    def test_a_teacher_grading_a_short_answer_days_later_completes_the_course(self):
        """A quiz with a short answer has no final score when it is handed
        in, so the figure has to move when the teacher marks it, not when the
        student submits."""
        question = Question.objects.create(
            quiz=self.quiz,
            text="Say something true.",
            question_type=Question.QuestionType.SHORT_ANSWER,
            marks=10,
        )

        mark_lesson_complete(self.student, self.lesson)
        attempt, _ = start_quiz_attempt(self.student, self.quiz)
        submit_quiz_attempt(attempt, [{"question": question.id, "text_answer": "Something true."}])

        self.assertEqual(
            CourseProgress.objects.get(
                student=self.student, course=self.course
            ).completion_percentage,
            Decimal("50.00"),
        )

        answer = attempt.answers.get(question=question)
        grade_quiz_answer(answer, marks_awarded=Decimal("10"), feedback="Good.")

        progress = CourseProgress.objects.get(student=self.student, course=self.course)
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)


class AssignmentSubmissionUpdatesProgressTests(TestCase):
    """The assignment half through the real submit and grade services,
    files and all, rather than by writing a submission row directly."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="handing-in",
            email="handing-in@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.teacher = UserModel.objects.create_user(
            username="marking",
            email="marking@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        self.course = Course.objects.create(
            title="One assignment course",
            code="ASG-101-T",
            category=Category.objects.get_or_create(name="Mindset")[0],
            status=Status.PUBLISHED,
        )
        self.module = Module.objects.create(course=self.course, title="Only module", order=0)
        self.lesson = Lesson.objects.create(
            module=self.module,
            title="The only lesson",
            content_type=Lesson.ContentType.TEXT,
            order=0,
        )
        self.assignment = Assignment.objects.create(
            course=self.course,
            module=self.module,
            title="The only assignment",
            status=Status.PUBLISHED,
            due_date=timezone.now() + timedelta(days=7),
            total_marks=100,
            order=0,
        )

    def _progress(self):
        return CourseProgress.objects.get(student=self.student, course=self.course)

    def test_the_grade_is_what_finishes_the_course_not_the_submit(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from assignments.services import submit_assignment

        mark_lesson_complete(self.student, self.lesson)
        self.assertEqual(self._progress().completion_percentage, Decimal("50.00"))

        submission = submit_assignment(
            self.student,
            self.assignment,
            files=[SimpleUploadedFile("answer.txt", b"my answer")],
        )
        self.assertEqual(self._progress().completion_percentage, Decimal("50.00"))
        self.assertFalse(self._progress().is_completed)

        grade_submission(submission, grader=self.teacher, marks=72)

        progress = self._progress()
        self.assertEqual(progress.completion_percentage, Decimal("100.00"))
        self.assertTrue(progress.is_completed)
        self.assertTrue(
            ModuleProgress.objects.get(student=self.student, module=self.module).is_completed
        )
