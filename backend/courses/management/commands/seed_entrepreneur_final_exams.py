"""Give the thirteen finished Entrepreneur Level 1–2 courses their final exam.

    python manage.py seed_entrepreneur_final_exams
    python manage.py seed_entrepreneur_final_exams --dry-run

ENT-101 through ENT-106 and ENT-201 through ENT-207 are complete: eight
modules each, twenty-four filmed lessons that each carry their written notes
as well (which is what the module recap's cheat sheet is drawn from), and
eight published module quizzes holding the thirty-two questions an exam is
sampled out of. They are the courses a student can finish, so they are the
ones that need the thing you sit at the end.

**This writes exactly one row per course and nothing else.** No module, no
lesson, no quiz question, no video, no thumbnail, no price — `Quiz` rows with
`is_final_exam=True` are the only thing it creates, and it never edits a
lesson or a module quiz that is already there. A final exam has no questions
of its own: it is *sampled* from the course's module quizzes on every sitting
(`quizzes/final_exam.py`), so there is no question bank to seed and no content
here to drift from what the modules teach.

**The cheat sheet is not seeded, because it is not stored.** The module recap
and its cheat sheet are derived from the lessons' own written content every
time somebody opens the page (`modules/recap.py`) — there is no row to write,
and a stored copy would go stale the first time a lesson was edited. What this
command does about it is *guarantee* it: it counts the points each course's
recap would produce, **refuses the whole run** if any of these courses would
end up with an exam and nothing to revise from, and names any single module
whose lessons carry no written content. So a successful run means both halves
are there — the exam, and the cheat sheet behind it.

**It never touches a lesson.** Not its video, not its upload, not its notes,
not its order — no lesson, module or module quiz is written to at all, which
is pinned by `courses/tests/test_final_exam_seed.py`. The filmed lessons on
these courses are the product; this command has no business editing them.

**Every exam it writes is PUBLISHED**, which is what puts it in front of a
student — it is created as a DRAFT and published through `publish_quiz` in the
same breath, so it is live the moment the command finishes. Live is not the
same as open: a final exam unlocks for a student once they have finished the
course's modules (`progress.services.get_final_exam_gate`), which is the
product's rule and not something this command decides.

**Safe to re-run, and safe against real data.** A course that already has a
final exam is left exactly as it is — the one exception is an exam still in
DRAFT, which is published, since an unpublished exam is the job half done. An
ARCHIVED one is left alone: an admin archived it on purpose. Nothing is
written at all unless every course passes the checks first, so the command
either does the whole job or tells you what is missing and does nothing.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from common.models import Status
from common.ordering import get_next_order
from courses.models import Course
from lessons.models import Lesson
from modules.models import Module
from modules.recap import build_module_recap
from quizzes import final_exam
from quizzes.constants import FINAL_EXAM_DEFAULT_QUESTIONS
from quizzes.models import Quiz
from quizzes.services import QuizPublishError, publish_quiz

#: The courses this command is for, in the order the client listed them.
#: Deliberately an explicit list rather than "every finished course": the rest
#: of the catalog is still being written, and a final exam on a course whose
#: modules are half authored would advertise an ending that is not there yet.
COURSE_CODES = [
    "ENT-101",  # The Founder's Mentality
    "ENT-102",  # Idea Generation & Validation
    "ENT-103",  # Embracing Risk & Failure
    "ENT-104",  # Time Capital
    "ENT-105",  # Lean Startup Methodology
    "ENT-106",  # Market Research 101
    "ENT-201",  # Architecting a Brand Identity
    "ENT-202",  # Storytelling for Founders
    "ENT-203",  # Social Media for Business
    "ENT-204",  # Content Marketing Ecosystems
    "ENT-205",  # Sales Psychology
    "ENT-206",  # B2B vs. B2C Strategies
    "ENT-207",  # Pricing Strategies
]

#: The shape of the paper. One set of numbers for all thirteen, so a student
#: moving between two of these courses meets the same exam rather than a
#: different one per course — and the same numbers as any exam an admin has
#: already built by hand here. `FINAL_EXAM_DEFAULT_QUESTIONS` is the 20 the
#: admin form itself offers, read from `quizzes.constants` rather than typed
#: again so a change to the product's own bounds cannot leave this command
#: writing a paper the serializer would reject.
EXAM_TITLE = "Final exam"
EXAM_QUESTIONS = FINAL_EXAM_DEFAULT_QUESTIONS
EXAM_PASSING_SCORE = 60
EXAM_TIME_LIMIT_MINUTES = 30

#: Spelled out in words, because the sentence is read by a student rather than
#: counted by one. Only the counts these courses actually have are needed;
#: anything else falls back to the digits.
_NUMBER_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
}


def _spell(count):
    return _NUMBER_WORDS.get(count, str(count))


def exam_description(module_count):
    """What the student is told the exam is, before they start it.

    Generated from the course's real module count rather than written out,
    because the sentence makes a promise about where the questions come from
    and a hard-coded "eight" would quietly become a lie on a course that
    gained a ninth module.
    """
    return (
        "The course's final exam. Its questions are drawn from the quizzes in the "
        f"{_spell(module_count)} modules you have worked through — a few from each, "
        "and a different paper every time you sit it."
    )


#: `action: (dry-run wording, done wording)`.
_VERBS = {
    "create": ("would add", "added"),
    "publish": ("would publish", "published"),
    "keep": ("would keep", "kept"),
}


class CoursePlan:
    """What this command found for one course, and what it means to do about
    it. Built for every course before anything is written, so a shortfall on
    the last one stops the first one being touched."""

    def __init__(self, course):
        self.course = course
        self.code = course.code
        self.module_count = Module.objects.filter(course=course).count()
        self.exam = Quiz.objects.filter(course=course, is_final_exam=True).first()
        self.pool = final_exam.pool_counts_by_course([course.id]).get(course.id, 0)
        self.source_quizzes = Quiz.objects.filter(
            course=course, module__isnull=False, status=Status.PUBLISHED
        ).count()
        self.cheat_sheet_points, self.modules_without_content = _recap_check(course)

    @property
    def action(self):
        if self.exam is None:
            return "create"
        if self.exam.status == Status.DRAFT:
            return "publish"
        return "keep"

    @property
    def required_questions(self):
        """How many questions the paper this run would leave behind asks for,
        or None when the run is not going to write one.

        Not always `EXAM_QUESTIONS`: an exam somebody left in DRAFT carries
        whatever count they chose, and that is the number `publish_quiz`
        holds it to.
        """
        action = self.action
        if action == "create":
            return EXAM_QUESTIONS
        if action == "publish":
            return self.exam.number_of_questions
        return None

    @property
    def cheat_sheet_gap(self):
        """Why this course has no cheat sheet, or None.

        A final exam drawn from eight modules, with nothing to revise from, is
        the one outcome this command must not hand a student quietly — so a
        course whose lessons produce no points at all stops the run instead.
        A *module* that contributes none is only a warning: the rest of the
        course still gives the student something to read.
        """
        if self.cheat_sheet_points:
            return None
        return (
            f"{self.code}: its {self.module_count} module(s) produce no cheat-sheet "
            "points, so there would be nothing to revise from. Its lessons carry no "
            "written content — add the notes, then run this again."
        )

    @property
    def shortfall(self):
        """Why this course cannot carry the paper yet, or None.

        Asked only of the courses this run would actually write an exam for.
        A course whose exam is already published is not this command's
        business — refusing the whole run because somebody unpublished a
        module quiz there would block every other course for one that
        needed nothing done to it.
        """
        required = self.required_questions
        if required is None:
            return None
        if self.pool < required:
            return (
                f"{self.code}: its {self.source_quizzes} published module quiz(zes) hold "
                f"{self.pool} question(s) between them, and the exam draws {required}."
            )
        return None


def _recap_check(course):
    """How many cheat-sheet points this course's recap would produce, and the
    modules that would contribute none.

    Read rather than written: the recap is derived on every read
    (`modules/recap.py`), so the only useful thing to do here is look at what
    a student would actually see.
    """
    points = 0
    empty = []
    for module in Module.objects.filter(course=course).order_by("order", "id"):
        if not Lesson.objects.filter(module=module).exists():
            continue
        recap = build_module_recap(module)
        module_points = sum(len(group["points"]) for group in recap["cheat_sheet"])
        points += module_points
        if not recap["has_written_content"]:
            empty.append(module.title)
    return points, empty


class Command(BaseCommand):
    help = "Add the final exam to the thirteen finished Entrepreneur courses."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would be written, and write nothing.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        courses = {course.code: course for course in Course.objects.filter(code__in=COURSE_CODES)}
        missing = [code for code in COURSE_CODES if code not in courses]
        if missing:
            raise CommandError(
                "These courses are not in the catalog: " + ", ".join(missing) + ". "
                "Seed the Entrepreneur Pathway before its exams."
            )

        plans = [CoursePlan(courses[code]) for code in COURSE_CODES]

        # Everything is checked before anything is written. A course whose
        # pool is too small would be refused by `publish_quiz` anyway — the
        # point of checking here is that it is refused *before* the courses
        # beside it have been given an exam each.
        shortfalls = [plan.shortfall for plan in plans if plan.shortfall]
        if shortfalls:
            raise CommandError(
                "No final exam was written. These courses cannot fill the paper yet:\n  "
                + "\n  ".join(shortfalls)
            )

        # The other half of what this command promises. An exam and a cheat
        # sheet arrive together or not at all.
        gaps = [plan.cheat_sheet_gap for plan in plans if plan.cheat_sheet_gap]
        if gaps:
            raise CommandError(
                "No final exam was written. These courses have no cheat sheet behind "
                "them:\n  " + "\n  ".join(gaps)
            )

        for plan in plans:
            if plan.modules_without_content:
                # A warning rather than a refusal: the exam is still sittable,
                # but the revision page behind it has a hole in it and
                # somebody should know which module.
                self.stdout.write(
                    self.style.WARNING(
                        f"{plan.code}: no written content in "
                        + ", ".join(f'"{title}"' for title in plan.modules_without_content)
                        + " — the cheat sheet will skip it."
                    )
                )

        if dry_run:
            for plan in plans:
                self.stdout.write(self._describe(plan, plan.action, dry_run=True))
            self.stdout.write(self.style.SUCCESS("Dry run — nothing was written."))
            return

        created = published = kept = 0
        with transaction.atomic():
            for plan in plans:
                # Read before acting: creating the exam is what makes
                # `plan.action` answer "keep", so a line printed afterwards
                # would report every course as untouched.
                action = plan.action
                if action == "create":
                    plan.exam = self._create_exam(plan)
                    created += 1
                elif action == "publish":
                    publish_quiz(plan.exam)
                    published += 1
                else:
                    kept += 1
                self.stdout.write(self._describe(plan, action))

        self.stdout.write(
            self.style.SUCCESS(
                f"Final exams ready. {created} added and published, "
                f"{published} existing draft(s) published, {kept} left as they were."
            )
        )

    def _create_exam(self, plan):
        """One DRAFT row, then the product's own publish check.

        Published through `publish_quiz` rather than by setting the status
        here, because that function is what knows an exam's pool has to be
        able to fill the paper it advertises — writing PUBLISHED directly
        would be this command quietly holding itself to a lower bar than the
        admin portal does.
        """
        exam = Quiz.objects.create(
            course=plan.course,
            module=None,
            title=EXAM_TITLE,
            description=exam_description(plan.module_count),
            passing_score=EXAM_PASSING_SCORE,
            time_limit_minutes=EXAM_TIME_LIMIT_MINUTES,
            number_of_questions=EXAM_QUESTIONS,
            is_final_exam=True,
            status=Status.DRAFT,
            order=get_next_order(Quiz.objects.filter(course=plan.course, module__isnull=True)),
        )
        try:
            publish_quiz(exam)
        except QuizPublishError as error:
            # Reached only if the pool changed between the check above and
            # here. The transaction is rolled back, so nothing is half done.
            raise CommandError(f"{plan.code}: {error}") from error
        return exam

    def _describe(self, plan, action, dry_run=False):
        """One line per course: what was done to it, and what it now has.

        The tense is the point — a dry run says what it *would* do, a real run
        says what it *did*, and neither may be read off `plan.action` after
        the write, which by then answers "keep" for every course.
        """
        verb = _VERBS[action][0 if dry_run else 1]
        if action == "create":
            what = f"a {EXAM_QUESTIONS}-question final exam and publish it"
            if not dry_run:
                what = f"a {EXAM_QUESTIONS}-question final exam and published it"
        elif action == "publish":
            what = "the final exam it already had"
        else:
            what = f"the final exam it already has ({plan.exam.status.lower()})"
        return (
            f"{plan.code}: {verb} {what} — pool {plan.pool} question(s) "
            f"across {plan.source_quizzes} module quiz(zes), "
            f"cheat sheet {plan.cheat_sheet_points} point(s)."
        )
