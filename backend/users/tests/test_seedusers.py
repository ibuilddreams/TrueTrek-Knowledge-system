"""`manage.py seedusers` — the six named demo accounts.

What these pin is the command's one promise: it creates what is missing and
**never overwrites or deletes anything else**, so it is safe to re-run against
a server holding real data.
"""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from instructors.models import InstructorProfile
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment
from student_onboarding.models import StudentOnboarding
from student_onboarding.services import can_learn
from teacher_onboarding.services import can_teach
from users.management.commands.seedusers import (
    DEFAULT_PASSWORD,
    STUDENT_PATHWAY_NAME,
    STUDENT_PATHWAY_SLUG,
    account_defs,
)

UserModel = get_user_model()


class SeedUsersTests(TestCase):
    def setUp(self):
        # The pathway the students are enrolled in, with one published course
        # carrying an instructor — `checkout_pathways` only enrols on courses
        # that have one.
        self.pathway = Pathway.objects.create(
            name=STUDENT_PATHWAY_NAME,
            slug=STUDENT_PATHWAY_SLUG,
            status=Status.PUBLISHED,
            base_price=100,
        )
        category, _ = Category.objects.get_or_create(name="Professional")
        self.course = Course.objects.create(
            title="ENT-101: Test", code="ENT-101", category=category, status=Status.PUBLISHED
        )
        self.instructor = UserModel.objects.create_user(
            email="instructor@example.com",
            password="Password@123",
            username="instructor@example.com",
            role=UserModel.Roles.TEACHER,
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.instructor)
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course, order=1)

    def _run(self, **kwargs):
        out = StringIO()
        call_command("seedusers", stdout=out, **kwargs)
        return out.getvalue()

    # -- what it creates ------------------------------------------------

    def test_the_six_addresses_and_the_password_are_exactly_what_was_asked_for(self):
        # Pinned rather than derived: these addresses and this password were
        # given by the client, so a tidy-up that re-spells one is six people
        # unable to sign in, which nothing else here would catch.
        self.assertEqual(DEFAULT_PASSWORD, "123456a-")
        self.assertEqual(
            [(d["email"], d["role"], f"{d['first_name']} {d['last_name']}") for d in account_defs()],
            [
                ("oumarlearning@gmail.com", UserModel.Roles.STUDENT, "Oumar Learning"),
                ("oumarteaching@gmail.com", UserModel.Roles.TEACHER, "Oumar Teaching"),
                ("oumaradmin@gmail.com", UserModel.Roles.ADMIN, "Oumar Admin"),
                ("mattlearning@gmail.com", UserModel.Roles.STUDENT, "Matt Learning"),
                ("mattteaching@gmail.com", UserModel.Roles.TEACHER, "Matt Teaching"),
                ("mattadmin@gmail.com", UserModel.Roles.ADMIN, "Matt Admin"),
            ],
        )

    def test_creates_six_accounts_with_the_right_roles(self):
        self._run()

        expected = {d["email"]: d["role"] for d in account_defs()}
        self.assertEqual(len(expected), 6)
        for email, role in expected.items():
            user = UserModel.objects.get(email=email)
            self.assertEqual(user.role, role)
            self.assertTrue(user.is_verified)
            self.assertTrue(user.check_password(DEFAULT_PASSWORD))

    def test_admins_are_superusers_and_nobody_else_is(self):
        self._run()

        for account_def in account_defs():
            user = UserModel.objects.get(email=account_def["email"])
            is_admin = account_def["role"] == UserModel.Roles.ADMIN
            self.assertEqual(user.is_staff, is_admin, account_def["email"])
            self.assertEqual(user.is_superuser, is_admin, account_def["email"])

    def test_students_and_teachers_hold_no_application_so_nothing_gates_them(self):
        self._run()

        for account_def in account_defs():
            user = UserModel.objects.get(email=account_def["email"])
            if account_def["role"] == UserModel.Roles.STUDENT:
                self.assertFalse(StudentOnboarding.objects.filter(user=user).exists())
                self.assertTrue(can_learn(user))
            if account_def["role"] == UserModel.Roles.TEACHER:
                self.assertTrue(can_teach(user))

    def test_students_hold_the_pathway_and_its_course_enrollments(self):
        self._run()

        students = UserModel.objects.filter(role=UserModel.Roles.STUDENT)
        self.assertEqual(students.count(), 2)
        for student in students:
            self.assertTrue(
                PathwayEnrollment.objects.filter(
                    user=student,
                    pathway=self.pathway,
                    status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
                ).exists()
            )
            self.assertTrue(
                Enrollment.objects.filter(student=student, course=self.course).exists()
            )

    def test_teachers_get_no_courses(self):
        self._run()

        for teacher in UserModel.objects.filter(
            role=UserModel.Roles.TEACHER, last_name="Teaching"
        ):
            self.assertFalse(CourseInstructor.objects.filter(instructor=teacher).exists())
            self.assertFalse(Enrollment.objects.filter(teacher=teacher).exists())
            self.assertTrue(InstructorProfile.objects.filter(user=teacher).exists())

    def test_skip_pathway_creates_the_accounts_without_enrolling_anybody(self):
        self._run(skip_pathway=True)

        self.assertEqual(UserModel.objects.filter(last_name="Learning").count(), 2)
        self.assertFalse(PathwayEnrollment.objects.exists())

    def test_missing_pathway_is_a_warning_rather_than_a_failure(self):
        self.pathway.delete()

        output = self._run()

        self.assertEqual(UserModel.objects.filter(last_name="Learning").count(), 2)
        self.assertIn(STUDENT_PATHWAY_NAME, output)

    # -- what it must never do -----------------------------------------

    def test_is_idempotent(self):
        self._run()
        before = {
            user.email: (user.role, user.is_staff, user.is_superuser, user.password)
            for user in UserModel.objects.all()
        }
        enrollments = Enrollment.objects.count()
        pathway_enrollments = PathwayEnrollment.objects.count()

        output = self._run()

        after = {
            user.email: (user.role, user.is_staff, user.is_superuser, user.password)
            for user in UserModel.objects.all()
        }
        self.assertEqual(before, after)
        self.assertEqual(Enrollment.objects.count(), enrollments)
        self.assertEqual(PathwayEnrollment.objects.count(), pathway_enrollments)
        self.assertIn("unchanged", output)

    def test_an_existing_account_keeps_its_password_name_and_profile(self):
        email = next(account_defs())["email"]
        user = UserModel.objects.create_user(
            email=email,
            password="TheirOwnPassword@9",
            username=email,
            first_name="Renamed",
            last_name="ByHand",
            role=UserModel.Roles.STUDENT,
            is_verified=True,
        )

        self._run()

        user.refresh_from_db()
        self.assertTrue(user.check_password("TheirOwnPassword@9"))
        self.assertEqual(user.first_name, "Renamed")
        self.assertEqual(user.last_name, "ByHand")

    def test_reset_passwords_is_opt_in(self):
        email = next(account_defs())["email"]
        UserModel.objects.create_user(
            email=email,
            password="TheirOwnPassword@9",
            username=email,
            role=UserModel.Roles.STUDENT,
            is_verified=True,
        )

        self._run(reset_passwords=True)

        user = UserModel.objects.get(email=email)
        self.assertTrue(user.check_password(DEFAULT_PASSWORD))

    def test_preserves_every_other_account_and_their_data(self):
        other = UserModel.objects.create_user(
            email="real.student@example.com",
            password="Password@123",
            username="real.student@example.com",
            role=UserModel.Roles.STUDENT,
        )
        Enrollment.objects.create(
            student=other, course=self.course, teacher=self.instructor
        )

        self._run()

        self.assertTrue(UserModel.objects.filter(pk=other.pk).exists())
        self.assertTrue(Enrollment.objects.filter(student=other).exists())

    def test_a_wrong_role_is_corrected_and_said_out_loud(self):
        # An admin account standing at the wrong role would be read as a
        # different kind of user by every permission class there is.
        admin_def = [d for d in account_defs() if d["role"] == UserModel.Roles.ADMIN][0]
        UserModel.objects.create_user(
            email=admin_def["email"],
            password="Password@123",
            username=admin_def["email"],
            role=UserModel.Roles.STUDENT,
        )

        output = self._run()

        user = UserModel.objects.get(email=admin_def["email"])
        self.assertEqual(user.role, UserModel.Roles.ADMIN)
        self.assertTrue(user.is_superuser)
        self.assertIn("corrected", output)

    def test_dry_run_reports_everything_and_writes_nothing(self):
        output = self._run(dry_run=True)

        self.assertIn("NOTHING WAS WRITTEN", output)
        self.assertIn("would be created", output)
        for account_def in account_defs():
            self.assertFalse(
                UserModel.objects.filter(email=account_def["email"]).exists(),
                account_def["email"],
            )
        self.assertFalse(PathwayEnrollment.objects.exists())
        self.assertFalse(Enrollment.objects.exists())

    def test_dry_run_then_a_real_run_still_creates_everything(self):
        # The rollback must leave no trace that makes the real run behave
        # differently — the two are run back to back in exactly this order on
        # a server, which is the whole point of the flag.
        self._run(dry_run=True)
        self._run()

        self.assertEqual(UserModel.objects.filter(last_name="Learning").count(), 2)
        self.assertEqual(PathwayEnrollment.objects.count(), 2)

    def test_a_bad_password_stops_the_command_before_it_writes(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            self._run(password="123")

        self.assertFalse(UserModel.objects.filter(last_name="Learning").exists())

    def test_an_existing_account_holding_an_application_is_reported(self):
        # Somebody signed up at this address through the public form before
        # the command was ever run. The row is what gates them, and this
        # command will not approve one on an admin's behalf — so it says so.
        student_def = [d for d in account_defs() if d["role"] == UserModel.Roles.STUDENT][0]
        user = UserModel.objects.create_user(
            email=student_def["email"],
            password="Password@123",
            username=student_def["email"],
            role=UserModel.Roles.STUDENT,
        )
        StudentOnboarding.objects.create(user=user)

        output = self._run()

        self.assertIn("undecided student application", output)
        self.assertTrue(StudentOnboarding.objects.filter(user=user).exists())
