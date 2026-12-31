"""The course's final exam — one paper sampled from its modules' quizzes.

What these pin is the handful of properties `quizzes/final_exam.py` exists
for: the paper covers the modules rather than emptying one of them, it is a
sample of the pool rather than a reprint of it, each sitting owns its own
copy of the questions so editing a module quiz afterwards cannot rewrite a
sat exam, and a retake is a different paper. The rest of the quiz machinery
— grading, review, progress, rewards — is deliberately untouched by the
feature, so the tests that matter there are the ones proving an exam goes
through it unchanged.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from assignments.models import Assignment, AssignmentSubmission
from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from lessons.models import Lesson
from modules.models import Module
from progress.models import LessonProgress
from progress.services import get_final_exam_gate

from .. import final_exam
from ..constants import (
    FINAL_EXAM_DEFAULT_QUESTIONS,
    FINAL_EXAM_MAX_QUESTIONS,
    FINAL_EXAM_MIN_QUESTIONS,
)
from ..models import Choice, Question, Quiz, QuizAttempt
from ..services import (
    QuizAttemptError,
    QuizPublishError,
    get_attempt_question_set,
    get_quiz_attempt_detail,
    get_student_quizzes,
    publish_quiz,
    start_quiz_attempt,
    submit_quiz_attempt,
)

UserModel = get_user_model()


def _make_user(username, role=UserModel.Roles.STUDENT):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=role,
    )


def _make_module_quiz(course, module, *, title, question_count, status=Status.PUBLISHED):
    quiz = Quiz.objects.create(
        course=course,
        module=module,
        title=title,
        status=status,
        passing_score=40,
        # Appended, because (module, order) is uniquely indexed and some of
        # these tests put a second quiz in a module that already has one.
        order=Quiz.objects.filter(module=module).count() + 1,
    )
    for order in range(1, question_count + 1):
        question = Question.objects.create(
            quiz=quiz, text=f"{title} Q{order}", marks=1, order=order
        )
        for index in range(4):
            Choice.objects.create(
                question=question,
                text=f"{title} Q{order} choice {index}",
                is_correct=index == 0,
            )
    return quiz


def _make_course(prefix):
    """`Course.code` is unique and has no default, so every course a test
    makes needs its own."""
    category = Category.objects.create(name=f"Category {prefix}")
    return Course.objects.create(
        title=f"Course {prefix}", code=f"FX-{prefix.upper()}", category=category
    )


def _make_course_with_modules(*, module_count=6, questions_each=10, prefix="c"):
    course = _make_course(prefix)
    quizzes = []
    for index in range(1, module_count + 1):
        module = Module.objects.create(course=course, title=f"Module {index}", order=index)
        quizzes.append(
            _make_module_quiz(
                course, module, title=f"{prefix} M{index} quiz", question_count=questions_each
            )
        )
    return course, quizzes


def _make_final_exam(course, *, number_of_questions=20, status=Status.PUBLISHED):
    return Quiz.objects.create(
        course=course,
        module=None,
        title="Final exam",
        status=status,
        passing_score=60,
        number_of_questions=number_of_questions,
        is_final_exam=True,
    )


def _complete_module_quizzes(student, course, quizzes):
    """Mark every one of `quizzes` passed for `student` — the only thing
    standing between them and a finished module when the module holds
    nothing else."""
    from ..models import QuizResult

    for quiz in quizzes:
        attempt = QuizAttempt.objects.create(
            student=student,
            quiz=quiz,
            attempt_number=1,
            status=QuizAttempt.AttemptStatus.GRADED,
        )
        QuizResult.objects.create(
            attempt=attempt, score=10, percentage=100, is_passed=True
        )


def _source_quiz_of(question, quizzes):
    """Which module quiz an exam question was copied from. The copy keeps no
    pointer home — it is a copy on purpose — so it is matched on the text,
    which `_make_module_quiz` makes unique per source quiz."""
    for quiz in quizzes:
        if question.text.startswith(quiz.title):
            return quiz
    return None


class SamplingTests(TestCase):
    """The dealing rule itself, below the attempt machinery."""

    def setUp(self):
        self.course, self.quizzes = _make_course_with_modules(prefix="sample")
        self.exam = _make_final_exam(self.course, number_of_questions=20)

    def test_deals_the_configured_number_of_questions(self):
        self.assertEqual(len(final_exam.sample_questions(self.exam, seed=1234)), 20)

    def test_covers_every_module_quiz(self):
        """The point of dealing round-robin: six quizzes and twenty questions
        means three or four from each, never ten from the first two."""
        sampled = final_exam.sample_questions(self.exam, seed=1234)

        per_quiz = {}
        for question in sampled:
            source = _source_quiz_of(question, self.quizzes)
            per_quiz[source.id] = per_quiz.get(source.id, 0) + 1

        self.assertEqual(len(per_quiz), len(self.quizzes))
        self.assertTrue(all(3 <= count <= 4 for count in per_quiz.values()), per_quiz)

    def test_is_a_sample_rather_than_the_whole_pool(self):
        sampled = final_exam.sample_questions(self.exam, seed=1234)

        self.assertLess(len(sampled), final_exam.pool_question_count(self.exam))

    def test_never_repeats_a_question_in_one_paper(self):
        sampled = final_exam.sample_questions(self.exam, seed=1234)

        self.assertEqual(len({question.pk for question in sampled}), len(sampled))

    def test_two_seeds_deal_different_papers(self):
        first = [question.pk for question in final_exam.sample_questions(self.exam, seed=1)]
        second = [question.pk for question in final_exam.sample_questions(self.exam, seed=2)]

        self.assertNotEqual(sorted(first), sorted(second))

    def test_one_seed_deals_the_same_paper_twice(self):
        first = [question.pk for question in final_exam.sample_questions(self.exam, seed=99)]
        second = [question.pk for question in final_exam.sample_questions(self.exam, seed=99)]

        self.assertEqual(first, second)

    def test_draws_only_on_published_module_quizzes(self):
        draft = Module.objects.create(course=self.course, title="Draft module", order=99)
        _make_module_quiz(
            self.course, draft, title="draft quiz", question_count=10, status=Status.DRAFT
        )

        sampled = final_exam.sample_questions(self.exam, seed=1234)

        self.assertFalse(any(question.text.startswith("draft quiz") for question in sampled))

    def test_never_draws_on_the_exam_itself_or_another_course(self):
        """Course-level quizzes are excluded, which is what stops an exam
        sampling its own earlier papers — and nothing crosses a course."""
        other_course, _ = _make_course_with_modules(prefix="other")
        other_exam = _make_final_exam(other_course)
        Question.objects.create(
            quiz=self.exam, text="exam's own question", marks=1, order=1
        )

        sampled = final_exam.sample_questions(self.exam, seed=1234)

        self.assertFalse(any(question.quiz_id == self.exam.pk for question in sampled))
        self.assertFalse(any(question.quiz_id == other_exam.pk for question in sampled))
        self.assertTrue(
            all(_source_quiz_of(question, self.quizzes) is not None for question in sampled)
        )

    def test_a_short_pool_yields_a_short_paper_rather_than_nothing(self):
        course, _ = _make_course_with_modules(module_count=1, questions_each=4, prefix="short")
        exam = _make_final_exam(course, number_of_questions=20)

        self.assertEqual(len(final_exam.sample_questions(exam, seed=1234)), 4)
        self.assertEqual(final_exam.questions_per_attempt(exam), 4)

    def test_an_empty_pool_deals_nothing(self):
        course = _make_course("empty")
        exam = _make_final_exam(course)

        self.assertEqual(final_exam.sample_questions(exam, seed=1234), [])

    def test_fewer_questions_than_quizzes_still_fills_the_paper(self):
        """Sixteen module quizzes and a fifteen-question paper: every question
        comes from a different quiz, and which quiz is left out moves with the
        seed instead of always being the last one."""
        course, quizzes = _make_course_with_modules(
            module_count=16, questions_each=5, prefix="many"
        )
        exam = _make_final_exam(course, number_of_questions=15)

        papers = []
        for seed in range(1, 25):
            sampled = final_exam.sample_questions(exam, seed=seed)
            self.assertEqual(len(sampled), 15)
            sources = {_source_quiz_of(question, quizzes).id for question in sampled}
            self.assertEqual(len(sources), 15)
            papers.append(sources)

        left_out = {frozenset({quiz.id for quiz in quizzes} - sources) for sources in papers}
        self.assertGreater(len(left_out), 1)


class AttemptTests(TestCase):
    def setUp(self):
        self.course, self.quizzes = _make_course_with_modules(prefix="attempt")
        self.exam = _make_final_exam(self.course, number_of_questions=20)
        self.student = _make_user("examstudent")
        Enrollment.objects.create(student=self.student, course=self.course)

    def test_first_attempt_is_sampled_rather_than_empty(self):
        """The branch that matters: an ordinary quiz's attempt #1 serves its
        template questions, of which an exam has none."""
        attempt, is_new = start_quiz_attempt(self.student, self.exam)

        self.assertTrue(is_new)
        self.assertEqual(attempt.attempt_number, 1)
        self.assertEqual(len(get_attempt_question_set(attempt)), 20)

    def test_the_paper_belongs_to_the_attempt(self):
        attempt, _ = start_quiz_attempt(self.student, self.exam)

        questions = Question.objects.filter(attempt=attempt)
        self.assertEqual(questions.count(), 20)
        self.assertTrue(all(question.quiz_id == self.exam.pk for question in questions))
        # Nothing was added to the exam's own template set, which is what the
        # teacher/admin "manage questions" view reads.
        self.assertEqual(
            Question.objects.filter(quiz=self.exam, attempt__isnull=True).count(), 0
        )

    def test_choices_are_copied_with_their_correct_answer(self):
        attempt, _ = start_quiz_attempt(self.student, self.exam)

        for question in Question.objects.filter(attempt=attempt):
            choices = list(question.choices.all())
            self.assertEqual(len(choices), 4)
            self.assertEqual(sum(1 for choice in choices if choice.is_correct), 1)

    def test_two_students_sit_different_papers(self):
        other = _make_user("examstudent2")
        Enrollment.objects.create(student=other, course=self.course)

        mine, _ = start_quiz_attempt(self.student, self.exam)
        theirs, _ = start_quiz_attempt(other, self.exam)

        self.assertNotEqual(
            sorted(question.text for question in get_attempt_question_set(mine)),
            sorted(question.text for question in get_attempt_question_set(theirs)),
        )

    def test_a_retake_is_a_fresh_paper_and_costs_no_ai_call(self):
        first, _ = start_quiz_attempt(self.student, self.exam)
        submit_quiz_attempt(first, [])

        # No provider is patched here on purpose: an exam retake must not reach
        # quizzes.ai_generation at all, so a real call would fail this test.
        second, is_new = start_quiz_attempt(self.student, self.exam)

        self.assertTrue(is_new)
        self.assertEqual(second.attempt_number, 2)
        self.assertNotEqual(
            sorted(question.text for question in get_attempt_question_set(first)),
            sorted(question.text for question in get_attempt_question_set(second)),
        )

    def test_an_in_progress_attempt_is_resumed_rather_than_re_dealt(self):
        first, _ = start_quiz_attempt(self.student, self.exam)
        before = [question.id for question in get_attempt_question_set(first)]

        again, is_new = start_quiz_attempt(self.student, self.exam)

        self.assertFalse(is_new)
        self.assertEqual(again.pk, first.pk)
        self.assertEqual([question.id for question in get_attempt_question_set(again)], before)

    def test_editing_a_module_quiz_afterwards_leaves_a_sat_paper_alone(self):
        """Why the questions are copied rather than pointed at."""
        attempt, _ = start_quiz_attempt(self.student, self.exam)
        before = [question.text for question in get_attempt_question_set(attempt)]

        Question.objects.filter(quiz__in=self.quizzes).delete()
        self.quizzes[0].delete()

        after = [question.text for question in get_attempt_question_set(attempt)]
        self.assertEqual(before, after)

    def test_an_empty_pool_refuses_the_sitting_and_leaves_no_attempt(self):
        course = _make_course("bare")
        exam = _make_final_exam(course)
        student = _make_user("barestudent")
        Enrollment.objects.create(student=student, course=course)

        with self.assertRaises(QuizAttemptError):
            start_quiz_attempt(student, exam)

        self.assertEqual(QuizAttempt.objects.filter(quiz=exam).count(), 0)

    def test_it_grades_and_reviews_like_any_other_quiz(self):
        attempt, _ = start_quiz_attempt(self.student, self.exam)
        questions = get_attempt_question_set(attempt)
        answers = [
            {
                "question": question.id,
                "selected_choice": next(
                    choice.id for choice in question.attempt_choices if choice.is_correct
                ),
            }
            for question in questions
        ]

        result = submit_quiz_attempt(attempt, answers)

        self.assertEqual(float(result.percentage), 100.0)
        self.assertTrue(result.is_passed)

        detail = get_quiz_attempt_detail(QuizAttempt.objects.get(pk=attempt.pk))
        self.assertTrue(detail["quiz"]["is_final_exam"])
        self.assertEqual(len(detail["questions"]), 20)
        self.assertEqual(detail["total_marks"], 20)

    def test_a_wrong_paper_scores_zero_rather_than_erroring(self):
        attempt, _ = start_quiz_attempt(self.student, self.exam)

        result = submit_quiz_attempt(attempt, [])

        self.assertEqual(float(result.percentage), 0.0)
        self.assertFalse(result.is_passed)

    def test_the_student_quiz_list_says_how_long_the_paper_is(self):
        rows = {row["id"]: row for row in get_student_quizzes(self.student)}

        exam_row = rows[self.exam.pk]
        self.assertTrue(exam_row["is_final_exam"])
        self.assertEqual(exam_row["next_attempt_question_count"], 20)
        self.assertIsNone(exam_row["module"])
        self.assertFalse(rows[self.quizzes[0].pk]["is_final_exam"])

    def test_the_quiz_list_reports_a_short_pool_honestly(self):
        Question.objects.filter(quiz__in=self.quizzes[2:]).delete()

        rows = {row["id"]: row for row in get_student_quizzes(self.student)}

        self.assertEqual(rows[self.exam.pk]["next_attempt_question_count"], 20)


class PublishTests(TestCase):
    def test_publishes_when_the_pool_can_fill_the_paper(self):
        course, _ = _make_course_with_modules(prefix="pub")
        exam = _make_final_exam(course, number_of_questions=20, status=Status.DRAFT)

        self.assertEqual(publish_quiz(exam).status, Status.PUBLISHED)

    def test_refuses_a_pool_smaller_than_the_paper(self):
        course, _ = _make_course_with_modules(
            module_count=1, questions_each=5, prefix="thin"
        )
        exam = _make_final_exam(course, number_of_questions=20, status=Status.DRAFT)

        with self.assertRaises(QuizPublishError) as caught:
            publish_quiz(exam)

        self.assertIn("20", str(caught.exception))
        self.assertIn("5", str(caught.exception))
        exam.refresh_from_db()
        self.assertEqual(exam.status, Status.DRAFT)

    def test_refuses_an_exam_with_nothing_behind_it(self):
        course = _make_course("nothing")
        exam = _make_final_exam(course, status=Status.DRAFT)

        with self.assertRaises(QuizPublishError):
            publish_quiz(exam)

    def test_a_draft_module_quiz_does_not_count_towards_publishing(self):
        course, _ = _make_course_with_modules(
            module_count=1, questions_each=10, prefix="halfdraft"
        )
        draft_module = Module.objects.create(course=course, title="Draft", order=2)
        _make_module_quiz(
            course, draft_module, title="draft", question_count=10, status=Status.DRAFT
        )
        exam = _make_final_exam(course, number_of_questions=15, status=Status.DRAFT)

        with self.assertRaises(QuizPublishError):
            publish_quiz(exam)


class ModelConstraintTests(TestCase):
    def setUp(self):
        self.course, _ = _make_course_with_modules(module_count=1, prefix="constraint")

    def test_a_course_holds_at_most_one_final_exam(self):
        _make_final_exam(self.course)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Quiz.objects.create(
                    course=self.course, title="Second exam", is_final_exam=True
                )

    def test_a_final_exam_cannot_be_filed_under_a_module(self):
        module = Module.objects.get(course=self.course)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Quiz.objects.create(
                    course=self.course,
                    module=module,
                    title="Module exam",
                    is_final_exam=True,
                )

    def test_two_courses_may_each_hold_one(self):
        other, _ = _make_course_with_modules(module_count=1, prefix="constraint2")

        _make_final_exam(self.course)
        _make_final_exam(other)

        self.assertEqual(Quiz.objects.filter(is_final_exam=True).count(), 2)


class ApiTests(APITestCase):
    def setUp(self):
        self.course, self.quizzes = _make_course_with_modules(prefix="api")
        self.admin = _make_user("examadmin", UserModel.Roles.ADMIN)
        self.teacher = _make_user("examteacher", UserModel.Roles.TEACHER)
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        self.student = _make_user("examapistudent")
        Enrollment.objects.create(student=self.student, course=self.course)

    def _create(self, payload, user=None):
        self.client.force_authenticate(user=user or self.admin)
        return self.client.post(reverse("quiz-list-create"), payload, format="json")

    def test_an_admin_can_create_one(self):
        response = self._create(
            {"course": self.course.pk, "title": "Final exam", "is_final_exam": True}
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["data"]["is_final_exam"])
        self.assertIsNone(response.data["data"]["module"])
        self.assertEqual(
            response.data["data"]["number_of_questions"], FINAL_EXAM_DEFAULT_QUESTIONS
        )

    def test_the_course_instructor_can_create_one(self):
        response = self._create(
            {"course": self.course.pk, "title": "Final exam", "is_final_exam": True},
            user=self.teacher,
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_it_reports_what_it_draws_on(self):
        response = self._create(
            {"course": self.course.pk, "title": "Final exam", "is_final_exam": True}
        )

        block = response.data["data"]["final_exam"]
        self.assertEqual(block["source_quiz_count"], len(self.quizzes))
        self.assertEqual(block["pool_question_count"], 60)
        self.assertEqual(block["questions_per_attempt"], FINAL_EXAM_DEFAULT_QUESTIONS)
        self.assertTrue(block["can_publish"])
        self.assertIsNone(response.data["data"]["total_marks"])

    def test_an_ordinary_quiz_carries_no_final_exam_block(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(
            reverse("quiz-detail", kwargs={"pk": self.quizzes[0].pk})
        )

        self.assertFalse(response.data["data"]["is_final_exam"])
        self.assertIsNone(response.data["data"]["final_exam"])

    def test_it_refuses_a_module(self):
        module = Module.objects.filter(course=self.course).first()

        response = self._create(
            {
                "course": self.course.pk,
                "module": module.pk,
                "title": "Final exam",
                "is_final_exam": True,
            }
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("module", response.data["data"])

    def test_it_refuses_a_second_one_for_the_course(self):
        _make_final_exam(self.course)

        response = self._create(
            {"course": self.course.pk, "title": "Another", "is_final_exam": True}
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("is_final_exam", response.data["data"])

    def test_it_refuses_a_paper_outside_the_exam_bounds(self):
        for count in (FINAL_EXAM_MIN_QUESTIONS - 1, FINAL_EXAM_MAX_QUESTIONS + 1):
            with self.subTest(count=count):
                response = self._create(
                    {
                        "course": self.course.pk,
                        "title": "Final exam",
                        "is_final_exam": True,
                        "number_of_questions": count,
                    }
                )

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("number_of_questions", response.data["data"])

    def test_an_ordinary_quiz_keeps_the_wider_bounds(self):
        module = Module.objects.filter(course=self.course).first()

        response = self._create(
            {
                "module": module.pk,
                "title": "Ordinary",
                "number_of_questions": FINAL_EXAM_MIN_QUESTIONS - 1,
            }
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_a_quiz_cannot_become_a_final_exam_afterwards(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse("quiz-detail", kwargs={"pk": self.quizzes[0].pk}),
            {"is_final_exam": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.quizzes[0].refresh_from_db()
        self.assertFalse(self.quizzes[0].is_final_exam)

    def test_a_final_exam_cannot_become_an_ordinary_quiz(self):
        exam = _make_final_exam(self.course)
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse("quiz-detail", kwargs={"pk": exam.pk}),
            {"is_final_exam": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_exam_can_still_be_edited(self):
        exam = _make_final_exam(self.course)
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse("quiz-detail", kwargs={"pk": exam.pk}),
            {"title": "Course final", "number_of_questions": 15, "passing_score": 70},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        exam.refresh_from_db()
        self.assertEqual(exam.title, "Course final")
        self.assertEqual(exam.number_of_questions, 15)
        self.assertTrue(exam.is_final_exam)

    def test_questions_cannot_be_authored_on_it(self):
        exam = _make_final_exam(self.course)
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("quiz-question-list-create", kwargs={"quiz_id": exam.pk}),
            {
                "text": "Hand-written",
                "question_type": "MCQ",
                "marks": 1,
                "choices": [
                    {"text": "a", "is_correct": True},
                    {"text": "b", "is_correct": False},
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Question.objects.filter(quiz=exam).count(), 0)

    def test_the_list_can_be_filtered_to_the_final_exam(self):
        exam = _make_final_exam(self.course)
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("quiz-list-create"), {"course": self.course.pk, "final_exam": "true"}
        )

        rows = response.data["data"]["results"]
        self.assertEqual([row["id"] for row in rows], [exam.pk])

    def test_a_student_can_sit_it(self):
        exam = _make_final_exam(self.course)
        # The exam opens only once the course's modules are finished — see
        # GateTests below, which is where that rule is pinned.
        _complete_module_quizzes(self.student, self.course, self.quizzes)
        self.client.force_authenticate(user=self.student)

        response = self.client.post(reverse("quiz-attempt-start", kwargs={"quiz_id": exam.pk}))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["data"]["quiz"]["is_final_exam"])
        self.assertEqual(len(response.data["data"]["questions"]), 20)
        # The student is never shown which option is the right one.
        for question in response.data["data"]["questions"]:
            for choice in question["choices"]:
                self.assertNotIn("is_correct", choice)

    def test_a_student_outside_the_course_cannot(self):
        exam = _make_final_exam(self.course)
        outsider = _make_user("examoutsider")
        self.client.force_authenticate(user=outsider)

        response = self.client.post(reverse("quiz-attempt-start", kwargs={"quiz_id": exam.pk}))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class GateTests(TestCase):
    """The final exam opens once the course's modules are finished.

    What counts as finished is the platform's own definition — a module's
    lessons completed, its published quizzes passed, its published
    assignments graded — derived live rather than read off `ModuleProgress`,
    so these go through the real counting rather than writing that row.
    """

    def setUp(self):
        self.course, self.quizzes = _make_course_with_modules(
            module_count=3, questions_each=10, prefix="gate"
        )
        self.exam = _make_final_exam(self.course, number_of_questions=20)
        self.student = _make_user("gatestudent")
        Enrollment.objects.create(student=self.student, course=self.course)

    def test_it_is_shut_before_any_module_is_finished(self):
        gate = get_final_exam_gate(self.student, self.exam)

        self.assertFalse(gate["can_start"])
        self.assertEqual(gate["modules_total"], 3)
        self.assertEqual(gate["modules_completed"], 0)
        self.assertEqual(len(gate["remaining_module_titles"]), 3)
        self.assertIn("finished 0 of 3", gate["reason"])

    def test_it_is_still_shut_part_way_through(self):
        _complete_module_quizzes(self.student, self.course, self.quizzes[:2])

        gate = get_final_exam_gate(self.student, self.exam)

        self.assertFalse(gate["can_start"])
        self.assertEqual(gate["modules_completed"], 2)
        self.assertEqual(gate["remaining_module_titles"], ["Module 3"])

    def test_it_opens_once_every_module_is_finished(self):
        _complete_module_quizzes(self.student, self.course, self.quizzes)

        gate = get_final_exam_gate(self.student, self.exam)

        self.assertTrue(gate["can_start"])
        self.assertEqual(gate["modules_completed"], 3)
        self.assertEqual(gate["remaining_module_titles"], [])
        self.assertEqual(gate["reason"], "")

    def test_a_module_needs_its_lessons_and_assignments_too(self):
        module = Module.objects.get(course=self.course, order=1)
        lesson = Lesson.objects.create(module=module, title="Watch this", order=1)
        assignment = Assignment.objects.create(
            course=self.course,
            module=module,
            title="Hand this in",
            status=Status.PUBLISHED,
            due_date=timezone.now() + timedelta(days=7),
        )
        _complete_module_quizzes(self.student, self.course, self.quizzes)

        self.assertFalse(get_final_exam_gate(self.student, self.exam)["can_start"])

        LessonProgress.objects.create(
            student=self.student, lesson=lesson, is_completed=True
        )
        self.assertFalse(get_final_exam_gate(self.student, self.exam)["can_start"])

        AssignmentSubmission.objects.create(
            student=self.student,
            assignment=assignment,
            status=AssignmentSubmission.SubmissionStatus.GRADED,
            marks=10,
        )
        self.assertTrue(get_final_exam_gate(self.student, self.exam)["can_start"])

    def test_an_empty_module_is_not_something_to_finish(self):
        """A module nobody put anything in sits at is_completed=False for
        ever, so counting it would shut the exam permanently."""
        Module.objects.create(course=self.course, title="Empty module", order=99)
        _complete_module_quizzes(self.student, self.course, self.quizzes)

        gate = get_final_exam_gate(self.student, self.exam)

        self.assertTrue(gate["can_start"])
        self.assertEqual(gate["modules_total"], 3)

    def test_a_draft_module_quiz_is_not_something_to_finish(self):
        module = Module.objects.get(course=self.course, order=1)
        _make_module_quiz(
            self.course, module, title="gate draft", question_count=5, status=Status.DRAFT
        )
        _complete_module_quizzes(self.student, self.course, self.quizzes)

        self.assertTrue(get_final_exam_gate(self.student, self.exam)["can_start"])

    def test_course_level_work_is_not_something_to_finish(self):
        """An assignment belonging to no module is part of no module to
        finish, and holding the exam on one would be a rule nobody was told."""
        Assignment.objects.create(
            course=self.course,
            module=None,
            title="Course-wide",
            status=Status.PUBLISHED,
            due_date=timezone.now() + timedelta(days=7),
        )
        _complete_module_quizzes(self.student, self.course, self.quizzes)

        self.assertTrue(get_final_exam_gate(self.student, self.exam)["can_start"])

    def test_it_names_at_most_three_modules_and_counts_the_rest(self):
        course, _ = _make_course_with_modules(
            module_count=11, questions_each=10, prefix="many-gate"
        )
        exam = _make_final_exam(course)
        student = _make_user("manygatestudent")
        Enrollment.objects.create(student=student, course=course)

        reason = get_final_exam_gate(student, exam)["reason"]

        self.assertIn("and 8 more", reason)
        self.assertIn("Module 1", reason)
        self.assertNotIn("Module 4", reason)

    def test_an_ordinary_quiz_has_no_gate(self):
        self.assertIsNone(get_final_exam_gate(self.student, self.quizzes[0]))

    def test_a_course_with_no_modules_at_all_is_not_gated(self):
        course = _make_course("nomodules")
        exam = _make_final_exam(course)
        student = _make_user("nomodulestudent")

        self.assertTrue(get_final_exam_gate(student, exam)["can_start"])


class GateApiTests(APITestCase):
    def setUp(self):
        self.course, self.quizzes = _make_course_with_modules(
            module_count=3, questions_each=10, prefix="gateapi"
        )
        self.exam = _make_final_exam(self.course, number_of_questions=20)
        self.student = _make_user("gateapistudent")
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_authenticate(user=self.student)
        self.url = reverse("quiz-attempt-start", kwargs={"quiz_id": self.exam.pk})

    def test_sitting_it_early_is_refused_and_says_what_is_left(self):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("finished 0 of 3", response.data["message"])
        gate = response.data["data"]["final_exam_gate"]
        self.assertFalse(gate["can_start"])
        self.assertEqual(len(gate["remaining_module_titles"]), 3)
        self.assertEqual(QuizAttempt.objects.filter(quiz=self.exam).count(), 0)

    def test_it_opens_once_the_modules_are_finished(self):
        _complete_module_quizzes(self.student, self.course, self.quizzes)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data["data"]["questions"]), 20)

    def test_an_attempt_in_progress_is_never_locked_out_half_way(self):
        """A module unpublished, or a new one added, while somebody is sitting
        the exam must not strand them on a paper they cannot submit."""
        _complete_module_quizzes(self.student, self.course, self.quizzes)
        started = self.client.post(self.url)
        self.assertEqual(started.status_code, status.HTTP_201_CREATED)

        new_module = Module.objects.create(course=self.course, title="Added later", order=98)
        _make_module_quiz(self.course, new_module, title="gateapi late", question_count=5)

        resumed = self.client.post(self.url)

        self.assertEqual(resumed.status_code, status.HTTP_200_OK)
        self.assertEqual(
            resumed.data["data"]["attempt_id"], started.data["data"]["attempt_id"]
        )

    def test_an_ordinary_module_quiz_is_not_gated_by_it(self):
        response = self.client.post(
            reverse("quiz-attempt-start", kwargs={"quiz_id": self.quizzes[0].pk})
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_the_student_quiz_list_carries_the_gate(self):
        response = self.client.get(reverse("quiz-student-list"))

        rows = {row["id"]: row for row in response.data["data"]}
        self.assertFalse(rows[self.exam.pk]["final_exam_gate"]["can_start"])
        self.assertIsNone(rows[self.quizzes[0].pk]["final_exam_gate"])
