"""`seed_entrepreneur_final_exams`: one row per course and nothing else.

The command exists because thirteen Entrepreneur courses are finished — eight
modules, twenty-four filmed lessons that each carry written notes as well (what
the cheat sheet is drawn from), eight published module quizzes — and had no
exam to end on. What these
pin is the part that would be expensive to get wrong: that it adds the exam
and touches nothing else, that it refuses rather than half-writes when a
course cannot fill the paper, and that running it twice changes nothing.
"""

from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase

from django.contrib.auth import get_user_model

from common.models import Status
from enrollments.models import Enrollment
from progress.services import get_final_exam_gate
from quizzes.services import get_student_quizzes
from courses.management.commands.seed_entrepreneur_final_exams import (
    COURSE_CODES,
    EXAM_QUESTIONS,
    exam_description,
)
from courses.models import Category, Course
from lessons.models import Lesson
from modules.models import Module
from quizzes.models import Choice, Question, Quiz


def build_course(code, *, modules=8, questions_per_quiz=4, with_content=True):
    """A course in the shape the thirteen really have."""
    course = Course.objects.create(
        title=f"Course {code}",
        code=code,
        category=Category.objects.get_or_create(name="Entrepreneurship")[0],
        status=Status.PUBLISHED,
    )
    for index in range(1, modules + 1):
        module = Module.objects.create(
            course=course, title=f"Module {index}", order=index
        )
        for lesson_order in range(1, 4):
            Lesson.objects.create(
                module=module,
                title=f"M{index} lesson {lesson_order}",
                content_type=Lesson.ContentType.TEXT,
                content_data=(
                    f"## Point {index}.{lesson_order}\n\n- Something worth keeping\n"
                    if with_content
                    else ""
                ),
                order=lesson_order,
            )
        quiz = Quiz.objects.create(
            course=course,
            module=module,
            title=f"Module {index} — Knowledge Check",
            status=Status.PUBLISHED,
            passing_score=70,
            number_of_questions=questions_per_quiz,
            order=1,
        )
        for question_order in range(1, questions_per_quiz + 1):
            question = Question.objects.create(
                quiz=quiz, text=f"Q{index}.{question_order}", marks=1, order=question_order
            )
            Choice.objects.create(question=question, text="Right", is_correct=True)
            Choice.objects.create(question=question, text="Wrong", is_correct=False)
    return course


UserModel = get_user_model()


def run(*args):
    out = StringIO()
    call_command("seed_entrepreneur_final_exams", *args, stdout=out)
    return out.getvalue()


class SeedFinalExamsTests(TestCase):
    def setUp(self):
        self.courses = {code: build_course(code) for code in COURSE_CODES}

    def test_every_listed_course_gets_one_published_exam(self):
        run()

        for code, course in self.courses.items():
            exams = Quiz.objects.filter(course=course, is_final_exam=True)
            self.assertEqual(exams.count(), 1, code)
            exam = exams.get()
            self.assertEqual(exam.status, Status.PUBLISHED, code)
            self.assertEqual(exam.number_of_questions, EXAM_QUESTIONS, code)
            self.assertIsNone(exam.module_id, code)
            # An exam owns no questions: every paper is sampled from the
            # module quizzes at the moment it is sat.
            self.assertEqual(exam.questions.count(), 0, code)

    def test_an_enrolled_student_is_served_the_exam(self):
        """Published is only worth anything if it reaches a student.

        `get_student_quizzes` serves PUBLISHED quizzes of the courses somebody
        is enrolled on, so an exam left in DRAFT would simply not be there.
        """
        student = UserModel.objects.create_user(
            username="examstudent",
            email="examstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        course = self.courses["ENT-201"]
        Enrollment.objects.create(
            student=student, course=course, status=Enrollment.EnrollmentStatus.ACTIVE
        )

        run()

        served = [row for row in get_student_quizzes(student) if row["course"]["id"] == course.id]
        exams = [row for row in served if row["is_final_exam"]]
        # Being in this list *is* the proof that it is published: the query
        # behind it serves PUBLISHED quizzes only, so a draft exam would
        # simply not be here.
        self.assertEqual(len(exams), 1)
        self.assertEqual(exams[0]["title"], "Final exam")
        self.assertEqual(exams[0]["next_attempt_question_count"], EXAM_QUESTIONS)
        # It is live, and still gated until the modules are finished — the
        # product's rule, not this command's. The gate is annotated by the
        # view rather than by `get_student_quizzes`, so it is asked of the
        # place that owns it.
        gate = get_final_exam_gate(student, Quiz.objects.get(pk=exams[0]["id"]))
        self.assertIsNotNone(gate)
        self.assertFalse(gate["can_start"])

    def test_the_report_says_the_exams_were_published(self):
        output = run()

        self.assertIn("and published it", output)
        self.assertIn(f"{len(COURSE_CODES)} added and published", output)

    def test_the_description_counts_the_modules_it_actually_draws_on(self):
        run()

        exam = Quiz.objects.get(course=self.courses["ENT-101"], is_final_exam=True)
        self.assertIn("eight modules", exam.description)
        self.assertEqual(exam.description, exam_description(8))

    def test_it_adds_nothing_but_the_exam(self):
        before = {
            "modules": Module.objects.count(),
            "lessons": Lesson.objects.count(),
            "module_quizzes": Quiz.objects.filter(module__isnull=False).count(),
            "questions": Question.objects.count(),
            "choices": Choice.objects.count(),
        }

        run()

        self.assertEqual(Module.objects.count(), before["modules"])
        self.assertEqual(Lesson.objects.count(), before["lessons"])
        self.assertEqual(
            Quiz.objects.filter(module__isnull=False).count(), before["module_quizzes"]
        )
        self.assertEqual(Question.objects.count(), before["questions"])
        self.assertEqual(Choice.objects.count(), before["choices"])

    def test_not_one_field_of_one_lesson_changes(self):
        """The filmed lessons are the product. This command has no business
        editing them, and on the real catalog every one of these courses'
        twenty-four lessons is a video with its notes beside it — so what is
        pinned here is every column, not just the video."""
        # Shaped like the real ones: a filmed lesson carrying its notes.
        for index, lesson in enumerate(
            Lesson.objects.filter(module__course=self.courses["ENT-102"]).order_by("id")
        ):
            lesson.content_type = Lesson.ContentType.VIDEO
            lesson.video_url = None if index % 2 else f"https://example.com/{lesson.id}.mp4"
            lesson.file = "" if index % 2 == 0 else f"lessons/{lesson.id}.mp4"
            lesson.duration_minutes = 9
            lesson.save()

        fields = [
            "id",
            "module_id",
            "title",
            "description",
            "content_type",
            "content_data",
            "content_format",
            "video_url",
            "file",
            "duration_minutes",
            "order",
            "updated_at",
        ]
        before = list(Lesson.objects.order_by("id").values(*fields))

        run()

        self.assertEqual(list(Lesson.objects.order_by("id").values(*fields)), before)

    def test_it_writes_to_no_module_and_no_module_quiz_either(self):
        module_fields = ["id", "course_id", "title", "description", "order", "updated_at"]
        quiz_fields = [
            "id",
            "course_id",
            "module_id",
            "title",
            "description",
            "status",
            "number_of_questions",
            "passing_score",
            "order",
            "updated_at",
        ]
        modules_before = list(Module.objects.order_by("id").values(*module_fields))
        quizzes_before = list(
            Quiz.objects.filter(module__isnull=False).order_by("id").values(*quiz_fields)
        )

        run()

        self.assertEqual(list(Module.objects.order_by("id").values(*module_fields)), modules_before)
        self.assertEqual(
            list(Quiz.objects.filter(module__isnull=False).order_by("id").values(*quiz_fields)),
            quizzes_before,
        )

    def test_running_it_twice_changes_nothing(self):
        run()
        exam = Quiz.objects.get(course=self.courses["ENT-204"], is_final_exam=True)
        exam_id, updated_at = exam.id, exam.updated_at

        output = run()

        self.assertEqual(Quiz.objects.filter(is_final_exam=True).count(), len(COURSE_CODES))
        exam.refresh_from_db()
        self.assertEqual(exam.id, exam_id)
        self.assertEqual(exam.updated_at, updated_at)
        self.assertIn("0 added and published", output)
        self.assertIn(f"{len(COURSE_CODES)} left as they were", output)

    def test_an_exam_an_admin_already_wrote_is_left_as_it_is(self):
        course = self.courses["ENT-103"]
        theirs = Quiz.objects.create(
            course=course,
            title="Their own exam",
            description="Written by hand.",
            is_final_exam=True,
            number_of_questions=15,
            passing_score=80,
            status=Status.PUBLISHED,
        )

        run()

        theirs.refresh_from_db()
        self.assertEqual(theirs.title, "Their own exam")
        self.assertEqual(theirs.number_of_questions, 15)
        self.assertEqual(theirs.passing_score, 80)
        self.assertEqual(Quiz.objects.filter(course=course, is_final_exam=True).count(), 1)

    def test_an_exam_left_in_draft_is_published(self):
        course = self.courses["ENT-105"]
        draft = Quiz.objects.create(
            course=course,
            title="Final exam",
            is_final_exam=True,
            number_of_questions=EXAM_QUESTIONS,
            status=Status.DRAFT,
        )

        output = run()

        draft.refresh_from_db()
        self.assertEqual(draft.status, Status.PUBLISHED)
        self.assertIn("published the final exam it already had", output)

    def test_an_archived_exam_stays_archived(self):
        course = self.courses["ENT-201"]
        archived = Quiz.objects.create(
            course=course,
            title="Final exam",
            is_final_exam=True,
            number_of_questions=EXAM_QUESTIONS,
            status=Status.ARCHIVED,
        )

        run()

        archived.refresh_from_db()
        self.assertEqual(archived.status, Status.ARCHIVED)

    def test_a_dry_run_writes_nothing(self):
        output = run("--dry-run")

        self.assertFalse(Quiz.objects.filter(is_final_exam=True).exists())
        self.assertIn("would add", output)
        self.assertIn("nothing was written", output)

    def test_a_course_that_cannot_fill_the_paper_stops_the_whole_run(self):
        # Two questions per quiz over eight quizzes is 16 — under the 20 the
        # paper advertises.
        self.courses["ENT-202"].delete()
        build_course("ENT-202", questions_per_quiz=2)

        with self.assertRaises(CommandError) as raised:
            run()

        self.assertIn("ENT-202", str(raised.exception))
        self.assertFalse(Quiz.objects.filter(is_final_exam=True).exists())

    def test_a_thin_pool_under_an_exam_that_is_already_published_is_not_our_business(self):
        # ENT-202 keeps the exam it has; the other eight still get theirs.
        course = self.courses["ENT-202"]
        Quiz.objects.create(
            course=course,
            title="Final exam",
            is_final_exam=True,
            number_of_questions=EXAM_QUESTIONS,
            status=Status.PUBLISHED,
        )
        Quiz.objects.filter(course=course, module__isnull=False).update(status=Status.DRAFT)

        run()

        self.assertEqual(Quiz.objects.filter(is_final_exam=True).count(), len(COURSE_CODES))

    def test_a_draft_exam_is_held_to_its_own_question_count(self):
        # 16 questions in the pool is short of the standard 20 but covers the
        # 15 this draft advertises, so it publishes.
        course = self.courses["ENT-105"]
        course.delete()
        course = build_course("ENT-105", questions_per_quiz=2)
        draft = Quiz.objects.create(
            course=course,
            title="Final exam",
            is_final_exam=True,
            number_of_questions=15,
            status=Status.DRAFT,
        )

        run()

        draft.refresh_from_db()
        self.assertEqual(draft.status, Status.PUBLISHED)

    def test_a_course_with_no_cheat_sheet_stops_the_whole_run(self):
        # An exam drawn from eight modules with nothing to revise from is the
        # one outcome this command must not hand a student quietly.
        Lesson.objects.filter(module__course=self.courses["ENT-206"]).update(content_data="")

        with self.assertRaises(CommandError) as raised:
            run()

        self.assertIn("ENT-206", str(raised.exception))
        self.assertIn("nothing to revise", str(raised.exception))
        self.assertFalse(Quiz.objects.filter(is_final_exam=True).exists())

    def test_a_missing_course_is_named_rather_than_skipped(self):
        Course.objects.filter(code="ENT-204").delete()

        with self.assertRaises(CommandError) as raised:
            run()

        self.assertIn("ENT-204", str(raised.exception))
        self.assertFalse(Quiz.objects.filter(is_final_exam=True).exists())

    def test_one_module_with_no_written_content_is_a_warning_not_a_refusal(self):
        # One empty module out of eight: the rest of the course still gives
        # the student something to read, so the exam is still written and the
        # gap is named.
        module = Module.objects.filter(course=self.courses["ENT-104"]).order_by("order").first()
        Lesson.objects.filter(module=module).update(content_data="")

        output = run()

        self.assertIn("no written content", output)
        self.assertIn("ENT-104", output)
        self.assertIn(module.title, output)
        self.assertTrue(
            Quiz.objects.filter(course=self.courses["ENT-104"], is_final_exam=True).exists()
        )

    def test_the_report_counts_the_cheat_sheet_behind_each_exam(self):
        output = run()

        # Three lessons a module, two points each, eight modules.
        self.assertIn("cheat sheet 48 point(s)", output)

    def test_it_covers_every_course_the_client_listed(self):
        # The list is the command's whole scope, so a code dropped from it by
        # a careless edit should fail here rather than quietly stop being
        # seeded.
        self.assertEqual(
            COURSE_CODES,
            [
                "ENT-101",
                "ENT-102",
                "ENT-103",
                "ENT-104",
                "ENT-105",
                "ENT-106",
                "ENT-201",
                "ENT-202",
                "ENT-203",
                "ENT-204",
                "ENT-205",
                "ENT-206",
                "ENT-207",
            ],
        )
