"""Give every unstaffed course a teacher, so what people buy actually opens.

    python manage.py assign_instructors                 # published courses
    python manage.py assign_instructors --dry-run       # say what would change
    python manage.py assign_instructors --include-drafts
    python manage.py assign_instructors --teacher a@x.com --teacher b@x.com

A course nobody teaches cannot be enrolled, so a pathway built out of such
courses sells a bundle that opens nothing — see `courses.staffing`, which
holds the rules and is where to read why the faculty is chosen the way it is.

Safe to run as often as you like and safe against real data: a course that
already has an instructor is never touched, so a second run in a row does
nothing.
"""

from django.core.management.base import BaseCommand, CommandError

from courses.staffing import (
    assign_missing_instructors,
    current_load,
    plan_assignments,
    teaching_faculty,
    unstaffed_courses,
)


class Command(BaseCommand):
    help = "Assign an instructor to every course that has none."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would be assigned and write nothing.",
        )
        parser.add_argument(
            "--include-drafts",
            action="store_true",
            help=(
                "Staff draft and archived courses too. Off by default: only a "
                "published course can be bought, so only one of those can "
                "strand a buyer."
            ),
        )
        parser.add_argument(
            "--teacher",
            action="append",
            dest="teachers",
            metavar="EMAIL",
            help=(
                "Hand the courses to these accounts instead of to whoever "
                "already teaches. Repeatable."
            ),
        )

    def handle(self, *args, **options):
        published_only = not options["include_drafts"]
        emails = options.get("teachers")

        try:
            faculty = teaching_faculty(emails)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc

        if not faculty:
            raise CommandError(
                "No teacher accounts are carrying courses, so there is nobody to "
                "hand these to. Name a pool with --teacher, or create the faculty "
                "first."
            )

        courses = list(unstaffed_courses(published_only=published_only))
        if not courses:
            self.stdout.write(
                self.style.SUCCESS("Every course already has an instructor. Nothing to do.")
            )
            return

        self.stdout.write(
            f"{len(courses)} course(s) with no instructor; "
            f"{len(faculty)} teacher(s) to share them between."
        )

        # Read before anything is written: `current_load` counts rows, so
        # asking it after the write reported each teacher's new total as their
        # old one and printed the addition twice ("82 -> 126" for a run that
        # had just taken them from 38 to 82).
        before = current_load(faculty)

        if options["dry_run"]:
            plan = plan_assignments(courses, faculty)
            self._report(plan, faculty, before)
            self.stdout.write(self.style.WARNING("Dry run — nothing was written."))
            return

        result = assign_missing_instructors(
            published_only=published_only, emails=emails
        )
        self._report(result["plan"], result["faculty"], before)
        self.stdout.write(
            self.style.SUCCESS(
                f"Assigned an instructor to {result['assigned']} course(s)."
            )
        )

    def _report(self, plan, faculty, before):
        """Per teacher: what they are being handed, and what they end up with.

        `before` is passed in rather than read here, because by the time this
        runs the rows may already exist — see `handle`.
        """
        taken = {}
        for _course, teacher in plan:
            taken[teacher.id] = taken.get(teacher.id, 0) + 1

        for teacher in faculty:
            added = taken.get(teacher.id, 0)
            self.stdout.write(
                f"  {teacher.name or teacher.email:28s} "
                f"{before[teacher.id]:4d} -> {before[teacher.id] + added:4d} "
                f"(+{added})"
            )
