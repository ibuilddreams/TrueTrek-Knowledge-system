"""Who gets handed a course nobody teaches.

The bug these exist for: `seed_pathways` created the client's sheets without
assigning anybody, so seven published pathways sold a fifty-course bundle and
opened none of it — `pathways.services._enroll_user_in_pathway_courses` steps
silently over a course with no instructor, so the student paid and received
the bundle empty.
"""

from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from courses.staffing import (
    assign_missing_instructors,
    plan_assignments,
    staff_courses,
    teaching_faculty,
    unstaffed_courses,
)

UserModel = get_user_model()


def make_teacher(name, **extra):
    return UserModel.objects.create_user(
        username=name.lower().replace(" ", ""),
        email=f"{name.lower().replace(' ', '')}@example.com",
        password="StrongPass123!",
        role=UserModel.Roles.TEACHER,
        first_name=name,
        **extra,
    )


class StaffingTestCase(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Staffing")
        # Three teachers who already carry a course: the catalog's faculty.
        self.faculty = [make_teacher(f"Staff {index}") for index in range(3)]
        for index, teacher in enumerate(self.faculty):
            course = self.make_course(f"SEED-{index}")
            CourseInstructor.objects.create(course=course, instructor=teacher, is_lead=True)

    def make_course(self, code, status=Status.PUBLISHED):
        return Course.objects.create(
            title=f"Course {code}",
            code=code,
            category=self.category,
            status=status,
            amount=Decimal("10.00"),
        )


class FacultyTests(StaffingTestCase):
    def test_a_teacher_who_carries_nothing_is_not_part_of_the_faculty(self):
        """An advisory-council member, an applicant under review and somebody
        who signed up yesterday are all teachers carrying no courses, and none
        of them should wake up owning fifty."""
        make_teacher("Newcomer")

        names = {teacher.first_name for teacher in teaching_faculty()}

        self.assertEqual(names, {"Staff 0", "Staff 1", "Staff 2"})

    def test_a_suspended_teacher_is_not_handed_anything(self):
        suspended = make_teacher("Suspended")
        CourseInstructor.objects.create(
            course=self.make_course("SUS-1"), instructor=suspended, is_lead=True
        )
        suspended.account_status = UserModel.AccountStatus.SUSPENDED
        suspended.save(update_fields=["account_status"])

        self.assertNotIn(suspended, teaching_faculty())

    def test_a_named_pool_is_used_as_given(self):
        newcomer = make_teacher("Newcomer")

        pool = teaching_faculty([newcomer.email])

        self.assertEqual(pool, [newcomer])

    def test_an_address_nobody_holds_is_an_error_rather_than_a_quiet_omission(self):
        with self.assertRaises(ValueError):
            teaching_faculty(["nobody@example.com"])


class PlanTests(StaffingTestCase):
    def test_the_least_loaded_teacher_takes_the_next_course(self):
        # Staff 0 already carries two, the others one each.
        CourseInstructor.objects.create(
            course=self.make_course("EXTRA-1"), instructor=self.faculty[0], is_lead=True
        )
        courses = [self.make_course(f"NEW-{index}") for index in range(3)]

        plan = plan_assignments(courses, teaching_faculty())
        taken = [teacher.first_name for _course, teacher in plan]

        # The two on one course each are filled first, then everybody is level.
        self.assertEqual(taken, ["Staff 1", "Staff 2", "Staff 0"])

    def test_the_spread_stays_even_over_many_courses(self):
        courses = [self.make_course(f"NEW-{index}") for index in range(30)]

        plan = plan_assignments(courses, teaching_faculty())

        per_teacher = {}
        for _course, teacher in plan:
            per_teacher[teacher.id] = per_teacher.get(teacher.id, 0) + 1
        self.assertEqual(sorted(per_teacher.values()), [10, 10, 10])

    def test_it_is_deterministic(self):
        courses = [self.make_course(f"NEW-{index}") for index in range(7)]
        faculty = teaching_faculty()

        first = [t.id for _c, t in plan_assignments(courses, faculty)]
        second = [t.id for _c, t in plan_assignments(courses, faculty)]

        self.assertEqual(first, second)

    def test_no_faculty_means_no_plan_rather_than_a_crash(self):
        self.assertEqual(plan_assignments([self.make_course("NEW-1")], []), [])


class AssignTests(StaffingTestCase):
    def test_it_staffs_every_published_course_that_has_nobody(self):
        for index in range(5):
            self.make_course(f"NEW-{index}")

        result = assign_missing_instructors()

        self.assertEqual(result["assigned"], 5)
        self.assertEqual(unstaffed_courses().count(), 0)

    def test_a_course_that_already_has_a_teacher_is_never_touched(self):
        """An admin's own staffing is the one thing this must not overwrite."""
        course = self.make_course("OWNED")
        chosen = make_teacher("Chosen")
        CourseInstructor.objects.create(course=course, instructor=chosen, is_lead=True)

        assign_missing_instructors()

        rows = CourseInstructor.objects.filter(course=course)
        self.assertEqual(rows.count(), 1)
        self.assertEqual(rows.first().instructor, chosen)

    def test_running_it_twice_changes_nothing_the_second_time(self):
        for index in range(4):
            self.make_course(f"NEW-{index}")

        assign_missing_instructors()
        before = CourseInstructor.objects.count()
        second = assign_missing_instructors()

        self.assertEqual(second["assigned"], 0)
        self.assertEqual(CourseInstructor.objects.count(), before)

    def test_drafts_are_left_alone_unless_asked_for(self):
        draft = self.make_course("DRAFT-1", status=Status.DRAFT)

        assign_missing_instructors()
        self.assertFalse(CourseInstructor.objects.filter(course=draft).exists())

        assign_missing_instructors(published_only=False)
        self.assertTrue(CourseInstructor.objects.filter(course=draft).exists())

    def test_the_one_instructor_is_the_lead(self):
        course = self.make_course("NEW-1")

        assign_missing_instructors()

        self.assertTrue(CourseInstructor.objects.get(course=course).is_lead)

    def test_staffing_an_explicit_list_skips_what_is_already_staffed(self):
        owned = self.make_course("OWNED")
        CourseInstructor.objects.create(
            course=owned, instructor=self.faculty[0], is_lead=True
        )
        fresh = self.make_course("FRESH")

        plan = staff_courses([owned, fresh])

        self.assertEqual([course for course, _t in plan], [fresh])

    def test_staffing_with_no_faculty_is_a_quiet_no_op(self):
        """A database with no teachers yet is an ordinary state during setup;
        refusing to seed a catalog over it would be the wrong way round."""
        CourseInstructor.objects.all().delete()
        fresh = self.make_course("FRESH")

        self.assertEqual(staff_courses([fresh]), [])


class CommandTests(StaffingTestCase):
    def test_the_command_staffs_and_says_so(self):
        for index in range(3):
            self.make_course(f"NEW-{index}")
        out = StringIO()

        call_command("assign_instructors", stdout=out)

        self.assertIn("Assigned an instructor to 3 course(s)", out.getvalue())
        self.assertEqual(unstaffed_courses().count(), 0)

    def test_a_dry_run_writes_nothing(self):
        self.make_course("NEW-1")
        before = CourseInstructor.objects.count()
        out = StringIO()

        call_command("assign_instructors", "--dry-run", stdout=out)

        self.assertIn("Dry run", out.getvalue())
        self.assertEqual(CourseInstructor.objects.count(), before)

    def test_the_report_counts_from_before_the_write(self):
        """It read the load after writing once, so a run that took a teacher
        from 1 to 3 printed "3 -> 5"."""
        for index in range(3):
            self.make_course(f"NEW-{index}")
        out = StringIO()

        call_command("assign_instructors", stdout=out)

        # Each teacher starts on one course and takes exactly one more.
        self.assertIn("1 ->    2", out.getvalue())
        self.assertNotIn("2 ->    3", out.getvalue())

    def test_it_refuses_rather_than_guessing_when_there_is_no_faculty(self):
        CourseInstructor.objects.all().delete()
        self.make_course("NEW-1")

        with self.assertRaises(CommandError):
            call_command("assign_instructors", stdout=StringIO())


class WhatStaffingIsForTests(StaffingTestCase):
    """The consequence, end to end: an unstaffed pathway takes the money and
    opens nothing."""

    def setUp(self):
        super().setUp()
        from pathways.models import Pathway, PathwayCourse

        self.student = UserModel.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.pathway = Pathway.objects.create(
            name="An Unstaffed Bundle", status=Status.PUBLISHED, base_price=Decimal("499.00")
        )
        self.courses = [self.make_course(f"BUNDLE-{index}") for index in range(3)]
        for order, course in enumerate(self.courses, start=1):
            PathwayCourse.objects.create(
                pathway=self.pathway, course=course, order=order
            )

    def _buy(self, user):
        from pathways.services import checkout_pathways

        return checkout_pathways(user, [self.pathway.id])

    def test_an_unstaffed_bundle_charges_and_opens_nothing(self):
        from enrollments.models import Enrollment

        result = self._buy(self.student)

        # The bundle is granted and paid for...
        self.assertEqual(len(result["enrolled_pathways"]), 1)
        self.assertEqual(result["enrolled_pathways"][0]["price_paid"], "499.00")
        # ...and every one of its courses is refused for want of a teacher.
        self.assertEqual(
            len(result["enrolled_pathways"][0]["courses_without_instructor"]), 3
        )
        self.assertEqual(Enrollment.objects.filter(student=self.student).count(), 0)

    def test_once_staffed_the_same_purchase_opens_every_course(self):
        from enrollments.models import Enrollment

        assign_missing_instructors()
        result = self._buy(self.student)

        self.assertEqual(result["enrolled_pathways"][0]["courses_without_instructor"], [])
        self.assertEqual(Enrollment.objects.filter(student=self.student).count(), 3)
        self.assertEqual(
            set(Enrollment.objects.filter(student=self.student).values_list("course_id", flat=True)),
            {course.id for course in self.courses},
        )

    def test_every_enrolment_names_the_teacher_who_was_assigned(self):
        """`assign_teacher_for_course` reads the same rows this writes, so a
        student's course card and the teacher's roster cannot disagree."""
        from enrollments.models import Enrollment

        assign_missing_instructors()
        self._buy(self.student)

        for enrolment in Enrollment.objects.filter(student=self.student):
            self.assertIsNotNone(enrolment.teacher)
            self.assertTrue(
                CourseInstructor.objects.filter(
                    course=enrolment.course, instructor=enrolment.teacher
                ).exists()
            )
