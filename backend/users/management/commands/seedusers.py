"""`manage.py seedusers` — the six named demo accounts.

Two people (Oumar and Matt), three accounts each, one per role: a student, a
teacher and an admin. Separate from `seeddata` on purpose — that command owns
the *catalog* (courses, pathways, tiers, drills, products) and is a long run
with a confirmation prompt in front of it, while this one owns a handful of
accounts somebody needs to log in with and should be runnable on its own, on
any server, at any time.

**Nothing here ever deletes and nothing here ever overwrites.** That is the
whole rule of the file, and it is stricter than `seeddata`'s: an account is
matched by email, and one that already exists keeps its password, its name,
its profile, its enrolments and its progress. The only fields this command
will write onto an existing account are the ones that decide *what the
account is* — the role, the staff/superuser flags on an admin, and
`is_verified` — and only when they are actually wrong, with every such
correction printed. Re-running is therefore safe on a server holding real
data: a second run reports "unchanged" and writes nothing.

The three roles are set up as far as each one needs to be usable:

* **Student** — created the way an admin creating a student creates one
  (`users.serializers.CreateStudentSerializer`): verified, and holding **no**
  `StudentOnboarding` row. Holding that row is what makes an account one
  nobody has vouched for yet, so an account without one is past the
  application the public signup form opens — it is never gated by
  `StudentOnboardingGate`, and `student_onboarding.services.can_learn` lets it
  buy. It is then enrolled in **The Entrepreneur Pathway** through the real
  checkout (`pathways.services.checkout_pathways`), which writes the
  `PathwayEnrollment` *and* a course `Enrollment` per published course in the
  bundle, exactly as a purchase in the portal would. That enrolment is also
  what keeps the student out of the pathway questionnaire on their way into
  the portal: `onboarding.views` answers "onboarding required" on whether an
  ACTIVE `PathwayEnrollment` exists.
* **Teacher** — verified, holding **no** `TeacherOnboarding` row, which is
  what `teacher_onboarding.services.can_teach` reads, so the portal opens
  unlocked and courses can be created. Deliberately **no courses and no
  `CourseInstructor` rows**: these teachers start empty.
* **Admin** — `role=ADMIN` plus `is_staff`/`is_superuser`, so the portal and
  Django's own `/admin/` both open and nothing in the codebase refuses them.

Run it with::

    python manage.py seedusers

and pass `--password <value>` to choose the password new accounts are given
(existing accounts keep theirs unless `--reset-passwords` is also passed).
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from enrollments.models import Enrollment
from instructors.models import InstructorProfile
from pathways.models import Pathway
from pathways.services import checkout_pathways
from student_onboarding.services import can_learn
from teacher_onboarding.services import can_teach
from users.models import CustomUser as User, UserProfile

#: The password every account created by this command is given. Only ever
#: applied at creation — see `_upsert_account` — so a re-run can never reset
#: the password of somebody already using one of these accounts. It is
#: checked against Django's own validators before anything is written
#: (`_validate_password`), so a value the signup form would reject is a
#: one-line error here rather than six accounts nobody can sign in to.
DEFAULT_PASSWORD = "123456a-"

#: The domain the six addresses sit on. These are real deliverable addresses
#: rather than a sink: several features mail the people holding these accounts
#: (a class is scheduled, notes are published, a recording is ready), so mail
#: for them lands in a real inbox. Change this one constant to move the whole
#: set.
EMAIL_DOMAIN = "gmail.com"

#: The pathway the seeded students are enrolled in, matched by slug first and
#: by name second — the pair `seeddata._upsert_pathway` matches on, so an
#: environment where the pathway was renamed in the admin portal is still
#: found.
STUDENT_PATHWAY_SLUG = "the-entrepreneur-pathway"
STUDENT_PATHWAY_NAME = "The Entrepreneur Pathway"

#: The two people who get an account each per role. The spelling is the
#: address: `oumar` + the role suffix below is `oumarlearning@gmail.com`.
PEOPLE = ["Oumar", "Matt"]

#: One entry per role, giving the surname the account is shown under and the
#: suffix its address carries. The surname is what tells the three accounts of
#: one person apart on screen — "Matt Learning" is the student, "Matt
#: Teaching" the teacher, "Matt Admin" the admin — because every surface in
#: this product shows a name rather than an address.
class _DryRun(Exception):
    """Raised at the end of the transaction under `--dry-run`, to roll it back.

    A dry run is the real run, undone: the accounts are created, the checkout
    is called and everything is reported, then this unwinds the transaction so
    nothing is left behind. A parallel "what would happen" code path would be
    a second implementation to keep in step with the first, and the moment the
    two drifted the dry run would be reassuring about something that no longer
    matches what the command does.
    """


ROLE_DEFS = [
    {
        "last_name": "Learning",
        "email_suffix": "learning",
        "role": User.Roles.STUDENT,
        "headline": "",
    },
    {
        "last_name": "Teaching",
        "email_suffix": "teaching",
        "role": User.Roles.TEACHER,
        "headline": "Cool Nerds instructor",
    },
    {
        "last_name": "Admin",
        "email_suffix": "admin",
        "role": User.Roles.ADMIN,
        "headline": "",
    },
]


def account_defs():
    """The six accounts, in a stable order: all of Oumar's, then all of Matt's."""
    for first_name in PEOPLE:
        for role_def in ROLE_DEFS:
            yield {
                "first_name": first_name,
                "last_name": role_def["last_name"],
                "email": f"{first_name.lower()}{role_def['email_suffix']}@{EMAIL_DOMAIN}",
                "role": role_def["role"],
                "headline": role_def["headline"],
            }


class Command(BaseCommand):
    help = (
        "Creates six named demo accounts — a student, a teacher and an admin for each of "
        "Oumar and Matt — and enrols the two students in The Entrepreneur Pathway through "
        "the real checkout, so they hold the pathway purchase and a course enrolment for "
        "every published course in it. Admins are full superusers; teachers start with no "
        "courses. Nothing is ever deleted and no existing account's password, name, "
        "profile, enrolments or progress is overwritten, so this is safe to re-run against "
        "a server holding real data: a second run reports what it found and writes nothing."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=DEFAULT_PASSWORD,
            help=(
                "The password to give accounts this run creates. Existing accounts keep "
                f"theirs. Default: {DEFAULT_PASSWORD}"
            ),
        )
        parser.add_argument(
            "--reset-passwords",
            action="store_true",
            help=(
                "Also set the password on accounts that already exist. Off by default, "
                "because one of these may be in use by somebody who has since changed it."
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help=(
                "Do the whole run and then roll it back, reporting exactly what it "
                "would have changed without writing anything. Use it first on a server "
                "holding real data."
            ),
        )
        parser.add_argument(
            "--skip-pathway",
            action="store_true",
            help=(
                "Create the accounts but don't enrol the students in "
                f"{STUDENT_PATHWAY_NAME} (e.g. on a server whose catalog has not been "
                "seeded yet)."
            ),
        )

    def handle(self, *args, **options):
        password = options["password"]
        self._validate_password(password)

        dry_run = options["dry_run"]

        # One transaction: six accounts and two pathway purchases either all
        # land or none do, so a failure halfway through can't leave a student
        # holding an account with half a bundle attached to it. It is also
        # what `--dry-run` unwinds — see `_DryRun`.
        try:
            with transaction.atomic():
                accounts = [
                    self._upsert_account(
                        account_def,
                        password=password,
                        reset_passwords=options["reset_passwords"],
                    )
                    for account_def in account_defs()
                ]

                if not options["skip_pathway"]:
                    students = [
                        user
                        for user, account_def in accounts
                        if account_def["role"] == User.Roles.STUDENT
                    ]
                    self._enroll_students(students)

                if dry_run:
                    raise _DryRun()
        except _DryRun:
            pass

        self._report(accounts, password=password, dry_run=dry_run)

    # ------------------------------------------------------------------
    # Accounts
    # ------------------------------------------------------------------

    def _validate_password(self, password):
        """Checked against the same validators the signup form uses, before
        anything is written — a password Django would reject is a set of
        accounts nobody can sign in to, and it is far cheaper to read as one
        error here than to discover at a login screen."""
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError(
                "That password would be rejected by the signup form: "
                + " ".join(exc.messages)
            )

    def _upsert_account(self, account_def, password, reset_passwords):
        """One account, matched on its email address.

        A new account is created the way `CreateStudentSerializer` /
        `CreateTeacherSerializer` create one: `is_verified=True`, because no
        confirmation link is ever mailed to these addresses and an unverified
        account cannot submit an application, and **no onboarding row**, which
        is what marks an account as already vouched for (see the module
        docstring).

        An existing account keeps everything it has. Only the three fields
        that decide what the account *is* are re-asserted, and only when they
        are wrong: the role, the staff/superuser pair on an admin, and
        `is_verified`. Names, passwords, profiles, enrolments and progress are
        never touched.
        """
        email = User.objects.normalize_email(account_def["email"])
        is_admin = account_def["role"] == User.Roles.ADMIN

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            user = User.objects.create_user(
                email=email,
                password=password,
                username=email,
                first_name=account_def["first_name"],
                last_name=account_def["last_name"],
                role=account_def["role"],
                is_verified=True,
                is_staff=is_admin,
                is_superuser=is_admin,
            )
            self._ensure_profiles(user, account_def)
            return user, {**account_def, "created": True, "corrected": [], "gated": None}

        corrected = []
        if user.role != account_def["role"]:
            # The account exists under the wrong role, which would be read as
            # a different kind of user by every permission class in the
            # codebase. Named in the output so it is never a silent change.
            corrected.append(f"role {user.role} -> {account_def['role']}")
            user.role = account_def["role"]
        if user.is_staff != is_admin or user.is_superuser != is_admin:
            corrected.append(f"is_staff/is_superuser -> {is_admin}")
            user.is_staff = is_admin
            user.is_superuser = is_admin
        if not user.is_verified:
            corrected.append("is_verified -> True")
            user.is_verified = True

        update_fields = ["role", "is_staff", "is_superuser", "is_verified"]
        if reset_passwords:
            user.set_password(password)
            corrected.append("password reset")
            update_fields.append("password")

        if corrected:
            user.save(update_fields=update_fields)

        self._ensure_profiles(user, account_def)
        return user, {
            **account_def,
            "created": False,
            "corrected": corrected,
            "gated": self._gating_note(user),
        }

    def _gating_note(self, user):
        """An account that already existed may hold an application — somebody
        signed up at this address through the public form before the command
        was ever run — and holding one is what keeps an account gated. This
        command deliberately will not approve it on an admin's behalf, so the
        one thing it can do is say so rather than leave somebody wondering why
        a demo account is stuck on a wizard.
        """
        if user.is_student and not can_learn(user):
            return "holds an undecided student application — approve it in Admin -> Student Applications"
        if user.is_teacher and not can_teach(user):
            return "holds an undecided teacher/advisor application — approve it in Admin -> Teacher Applications"
        return None

    def _ensure_profiles(self, user, account_def):
        """The two profile rows the portals read, created empty if missing and
        never overwritten — a headline somebody typed is theirs, and these are
        demo accounts rather than a source of copy."""
        UserProfile.objects.get_or_create(user=user)

        if account_def["role"] == User.Roles.TEACHER:
            InstructorProfile.objects.get_or_create(
                user=user, defaults={"headline": account_def["headline"]}
            )

    # ------------------------------------------------------------------
    # The students' pathway
    # ------------------------------------------------------------------

    def _enroll_students(self, students):
        """Puts each seeded student through the real pathway checkout.

        `checkout_pathways` is what the portal's own Enrol button calls, so
        the student ends up with exactly what a buyer has: a
        `PathwayEnrollment` and a course `Enrollment` for every published
        course in the bundle, with an instructor assigned by the same
        least-loaded rule. It is idempotent — a student who already holds the
        pathway is reported as already enrolled and the call then only fills
        in enrolments for courses attached since — so a re-run adds nothing
        and removes nothing.
        """
        pathway = (
            Pathway.objects.filter(is_custom=False, slug=STUDENT_PATHWAY_SLUG).first()
            or Pathway.objects.filter(is_custom=False, name=STUDENT_PATHWAY_NAME).first()
        )
        if pathway is None:
            self.stdout.write(
                self.style.WARNING(
                    f'"{STUDENT_PATHWAY_NAME}" is not in this database, so the students '
                    "were created without it. Run `manage.py seeddata` to seed the "
                    "catalog, then run this command again — it will enrol them and "
                    "leave everything else alone."
                )
            )
            self.pathway_results = None
            return

        results = []
        for student in students:
            outcome = checkout_pathways(student, [pathway.id])
            if outcome["enrolled_pathways"]:
                # Scoped to this pathway's own courses: a student may hold
                # enrolments from elsewhere and the line is reporting what
                # this purchase gave them.
                courses = Enrollment.objects.filter(
                    student=student, course__pathway_courses__pathway=pathway
                ).count()
                results.append((student, f"enrolled ({courses} course enrolment(s))"))
            elif outcome["already_enrolled_pathways"]:
                results.append((student, "already enrolled"))
            else:
                reason = (
                    outcome["failed_pathways"][0]["reason"]
                    if outcome["failed_pathways"]
                    else "refused by checkout"
                )
                results.append((student, f"not enrolled — {reason}"))

        self.pathway_results = (pathway, results)

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def _report(self, accounts, password, dry_run=False):
        created = sum(1 for _, info in accounts if info["created"])
        self.stdout.write("")
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "--dry-run: NOTHING WAS WRITTEN. Below is what a real run would do."
                )
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"{created} account(s) would be created, "
                    f"{len(accounts) - created} already exist."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"{created} account(s) created, {len(accounts) - created} already existed."
                )
            )
        self.stdout.write("")

        for user, info in accounts:
            if info["created"]:
                state = self.style.SUCCESS("would be created" if dry_run else "created")
            elif info["corrected"]:
                state = self.style.WARNING(
                    ("would be corrected: " if dry_run else "corrected: ")
                    + ", ".join(info["corrected"])
                )
            else:
                state = "unchanged"
            self.stdout.write(
                f"  {user.email:<32} {info['role']:<8} {user.name:<16} {state}"
            )
            if info.get("gated"):
                self.stdout.write(self.style.WARNING(f"      {info['gated']}"))

        if created:
            self.stdout.write("")
            verb = "would be given" if dry_run else "created now has"
            self.stdout.write(f"  Password the account(s) {verb}: {password}")
            self.stdout.write(
                "  Accounts that already exist keep the password they had."
            )

        results = getattr(self, "pathway_results", None)
        if results:
            pathway, rows = results
            self.stdout.write("")
            self.stdout.write(f'  "{pathway.name}":')
            for student, outcome in rows:
                self.stdout.write(f"    {student.email:<32} {outcome}")
        self.stdout.write("")
