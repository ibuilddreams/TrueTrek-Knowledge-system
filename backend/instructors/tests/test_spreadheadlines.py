"""`manage.py spreadheadlines` — one headline per instructor, each naming a
different pathway.

What these pin is the reason the command exists: `seeddata` deals teachers to
courses by list index, so every teacher holds the same near-identical slice of
every pathway and "the two they teach most" is a tie broken the same way for
all of them. The fixture below reproduces that exactly — three teachers, each
instructing one course in all three pathways — so a regression that went back
to reading the ranking off the top would put one sentence under all three
names here, just as it did on the homepage.
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from pathways.models import Pathway, PathwayCourse

from ..models import InstructorProfile

UserModel = get_user_model()


class SpreadHeadlinesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Programming")
        cls.pathway_names = ["Alpha Pathway", "Beta Pathway", "Gamma Pathway"]
        pathways = [
            Pathway.objects.create(name=name, status=Status.PUBLISHED)
            for name in cls.pathway_names
        ]

        cls.teachers = []
        for index in range(3):
            teacher = UserModel.objects.create_user(
                username=f"teach{index}",
                # Sorted by email is the order the rotation indexes, so these
                # are written to sort the same way they are created.
                email=f"teacher{index}@example.com",
                password="StrongPass123!",
                role=UserModel.Roles.TEACHER,
                first_name=f"Teacher{index}",
                last_name="Example",
            )
            cls.teachers.append(teacher)
            InstructorProfile.objects.create(user=teacher)

            # One course in each pathway, for every teacher: the flat
            # distribution that makes "most taught" meaningless.
            for order, pathway in enumerate(pathways):
                course = Course.objects.create(
                    title=f"Course {index}-{order}",
                    code=f"C{index}{order}",
                    category=category,
                    status=Status.PUBLISHED,
                )
                CourseInstructor.objects.create(
                    course=course, instructor=teacher, is_lead=True
                )
                PathwayCourse.objects.create(
                    pathway=pathway, course=course, order=index
                )

    def headlines(self):
        return [
            InstructorProfile.objects.get(user=teacher).headline
            for teacher in self.teachers
        ]

    def test_every_instructor_leads_with_a_different_pathway(self):
        call_command("spreadheadlines", verbosity=0)

        headlines = self.headlines()
        self.assertEqual(len(set(headlines)), len(headlines), headlines)
        leads = [headline.split(" and ")[0] for headline in headlines]
        self.assertEqual(len(set(leads)), len(leads), leads)

    def test_it_only_ever_names_a_pathway_that_instructor_teaches(self):
        call_command("spreadheadlines", verbosity=0)

        for headline in self.headlines():
            named = headline.removeprefix("Teaches ").split(" and ")
            for name in named:
                self.assertIn(name, self.pathway_names)

    def test_running_it_twice_changes_nothing(self):
        call_command("spreadheadlines", verbosity=0)
        first = self.headlines()

        call_command("spreadheadlines", verbosity=0)

        self.assertEqual(self.headlines(), first)

    def test_a_headline_somebody_wrote_is_kept_unless_forced(self):
        profile = InstructorProfile.objects.get(user=self.teachers[1])
        profile.headline = "Former D1 coach, now teaching the boring parts."
        profile.save()

        call_command("spreadheadlines", verbosity=0)

        profile.refresh_from_db()
        self.assertEqual(profile.headline, "Former D1 coach, now teaching the boring parts.")

        call_command("spreadheadlines", "--force", verbosity=0)

        profile.refresh_from_db()
        self.assertTrue(profile.headline.startswith("Teaches "))

    def test_a_dry_run_writes_nothing(self):
        before = self.headlines()

        call_command("spreadheadlines", "--dry-run", verbosity=0)

        self.assertEqual(self.headlines(), before)

    def test_a_students_own_bundle_and_a_draft_pathway_are_never_named(self):
        """A custom bundle is private and a draft is unpublished — neither
        belongs in a sentence printed on a public card
        (`pathways.services.catalog_pathways`)."""
        category = Category.objects.get(name="Programming")
        hidden = [
            Pathway.objects.create(
                name="Private Bundle", status=Status.PUBLISHED, is_custom=True
            ),
            Pathway.objects.create(name="Draft Pathway", status=Status.DRAFT),
        ]
        for order, pathway in enumerate(hidden):
            course = Course.objects.create(
                title=f"Hidden {order}",
                code=f"H{order}",
                category=category,
                status=Status.PUBLISHED,
            )
            CourseInstructor.objects.create(
                course=course, instructor=self.teachers[0], is_lead=True
            )
            PathwayCourse.objects.create(pathway=pathway, course=course, order=order)

        call_command("spreadheadlines", "--force", verbosity=0)

        profile = InstructorProfile.objects.get(user=self.teachers[0])
        self.assertNotIn("Private Bundle", profile.headline)
        self.assertNotIn("Draft Pathway", profile.headline)
        self.assertNotIn("Private Bundle", profile.skills)
        self.assertNotIn("Draft Pathway", profile.skills)

    def test_a_teacher_in_no_pathway_is_left_alone(self):
        category = Category.objects.get(name="Programming")
        loner = UserModel.objects.create_user(
            username="loner",
            email="teacher9@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        InstructorProfile.objects.create(user=loner, headline="")
        course = Course.objects.create(
            title="Unbundled", code="UB1", category=category, status=Status.PUBLISHED
        )
        CourseInstructor.objects.create(course=course, instructor=loner, is_lead=True)

        call_command("spreadheadlines", verbosity=0)

        self.assertEqual(InstructorProfile.objects.get(user=loner).headline, "")
