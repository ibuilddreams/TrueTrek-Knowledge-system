"""Re-derive every student's stored module and course progress.

    python manage.py recompute_progress                      # every started course
    python manage.py recompute_progress --dry-run            # report only
    python manage.py recompute_progress --student a@x.com
    python manage.py recompute_progress --course MT-101
    python manage.py recompute_progress --all
    python manage.py recompute_progress --notify

`ModuleProgress`/`CourseProgress` hold a figure written at the moment one of
its inputs moved, so a row can be left behind by anything that changed an
input without recomputing. Two of those are worth knowing about. Until the
receivers in `progress/signals.py` existed, nothing recomputed when a quiz
was scored or an assignment marked, so a student who finished every lesson
and then passed every quiz was stranded on the lessons-only figure — 75% on
a course with eighteen lessons and six quizzes — with no action left that
would correct it. And adding or removing a lesson or publishing a quiz
changes the denominator for everybody already enrolled, which no student
action undoes.

This is the repair for both: it recomputes from the live lesson, quiz and
result rows, so it is idempotent and safe to run against real data — it
writes a figure only where the stored one was wrong.

It visits only the enrolments a student has actually *started* — one that
already carries a progress row, or has a completed lesson, a scored quiz or
a submitted assignment behind it. An enrolment with none of those has nothing to recompute, and
writing it a 0% row would churn every tier recalculation on the server to
say what the absence of the row already said. `--all` visits every
enrolment anyway.

Milestone emails are **off** by default (`--notify` turns them on). A figure
that was already true months ago must not post a backlog of "you are 50%
through" mail the day the arithmetic is corrected.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from assignments.models import AssignmentSubmission
from enrollments.models import Enrollment
from progress.models import CourseProgress, LessonProgress, ModuleProgress
from progress.services import recompute_student_course_progress
from quizzes.models import QuizResult
from users.models import CustomUser


class Command(BaseCommand):
    help = "Recompute stored module and course progress from live lesson and quiz data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report which figures would change and write nothing.",
        )
        parser.add_argument(
            "--student",
            metavar="EMAIL",
            help="Only this student's enrolments.",
        )
        parser.add_argument(
            "--course",
            metavar="CODE_OR_ID",
            help="Only this course, by course code or primary key.",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help=(
                "Visit every enrolment, including ones the student has never "
                "opened. Writes a 0% row for each of those."
            ),
        )
        parser.add_argument(
            "--notify",
            action="store_true",
            help=(
                "Also run the pathway milestone emails this normally "
                "suppresses. Off by default: correcting an old figure is not "
                "a reason to mail somebody about a milestone they passed "
                "months ago."
            ),
        )

    def handle(self, *args, **options):
        enrollments = Enrollment.objects.select_related("student", "course").order_by(
            "course__code", "student__email", "id"
        )

        email = options.get("student")
        if email:
            student = CustomUser.objects.filter(email__iexact=email).first()
            if student is None:
                raise CommandError(f"No account with the email {email}.")
            enrollments = enrollments.filter(student=student)

        course_ref = options.get("course")
        if course_ref:
            lookup = (
                {"course_id": int(course_ref)}
                if course_ref.isdigit()
                else {"course__code__iexact": course_ref}
            )
            enrollments = enrollments.filter(**lookup)
            if not enrollments.exists():
                raise CommandError(f"No enrolments found for the course {course_ref}.")

        if options["all"]:
            enrollments = enrollments.iterator()
        else:
            started = self._started_pairs()
            enrollments = [
                enrollment
                for enrollment in enrollments
                if (enrollment.student_id, enrollment.course_id) in started
            ]

        dry_run = options["dry_run"]
        notify = options["notify"]

        before = {
            (row.student_id, row.course_id): (
                float(row.completion_percentage),
                row.is_completed,
            )
            for row in CourseProgress.objects.all()
        }

        checked = 0
        changed = 0
        for enrollment in enrollments:
            checked += 1
            key = (enrollment.student_id, enrollment.course_id)
            was = before.get(key)

            if dry_run:
                # Recompute inside a rolled-back savepoint so a dry run can
                # report the real new figure without keeping it.
                now = self._preview(enrollment)
            else:
                recompute_student_course_progress(
                    enrollment.student, enrollment.course, notify=notify
                )
                row = CourseProgress.objects.filter(
                    student_id=enrollment.student_id, course_id=enrollment.course_id
                ).first()
                now = (float(row.completion_percentage), row.is_completed) if row else None

            if was == now:
                continue
            changed += 1
            self.stdout.write(
                f"  {enrollment.course.code or enrollment.course_id} "
                f"· {enrollment.student.email}: "
                f"{self._describe(was)} -> {self._describe(now)}"
            )

        verb = "would change" if dry_run else "changed"
        self.stdout.write(
            self.style.SUCCESS(
                f"Checked {checked} enrolment(s); {changed} {verb}."
            )
        )

    @staticmethod
    def _started_pairs():
        """(student id, course id) for every enrolment with something to
        recompute: a stored figure, a completed lesson, a scored quiz or a
        submitted assignment."""
        pairs = set()
        pairs.update(CourseProgress.objects.values_list("student_id", "course_id"))
        pairs.update(
            ModuleProgress.objects.values_list("student_id", "module__course_id")
        )
        pairs.update(
            LessonProgress.objects.filter(is_completed=True).values_list(
                "student_id", "lesson__module__course_id"
            )
        )
        pairs.update(
            QuizResult.objects.values_list(
                "attempt__student_id", "attempt__quiz__course_id"
            )
        )
        pairs.update(
            AssignmentSubmission.objects.values_list(
                "student_id", "assignment__course_id"
            )
        )
        return pairs

    def _preview(self, enrollment):
        try:
            with transaction.atomic():
                recompute_student_course_progress(
                    enrollment.student, enrollment.course, notify=False
                )
                row = CourseProgress.objects.filter(
                    student_id=enrollment.student_id, course_id=enrollment.course_id
                ).first()
                value = (float(row.completion_percentage), row.is_completed) if row else None
                raise _Rollback(value)
        except _Rollback as rollback:
            return rollback.value

    @staticmethod
    def _describe(value):
        if value is None:
            return "no row"
        percentage, is_completed = value
        return f"{percentage:g}%{' complete' if is_completed else ''}"


class _Rollback(Exception):
    """Carries the previewed figure out of the savepoint it is discarded with."""

    def __init__(self, value):
        super().__init__("dry run")
        self.value = value
