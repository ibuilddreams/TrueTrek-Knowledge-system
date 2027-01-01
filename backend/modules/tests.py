from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from courses.models import Category, Course
from enrollments.models import Enrollment
from lessons.models import Lesson
from modules.models import Module
from modules.recap import build_module_recap
from progress.models import ModuleRecapReview

UserModel = get_user_model()


def _make_user(username, role):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=role,
    )


class ModuleRecapBuilderTests(APITestCase):
    """What the cheat sheet is made of.

    The recap is *derived* — nothing in it is authored a second time and
    nothing in it is written by a model — so what it contains is exactly what
    the lessons' own headings, bullets and callouts say.
    """

    def setUp(self):
        self.category = Category.objects.create(name="Athletics")
        self.course = Course.objects.create(title="Brand building", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1")

    def _lesson(self, order, **extra):
        payload = {
            "module": self.module,
            "title": f"Lesson {order}",
            "content_type": Lesson.ContentType.TEXT,
            "order": order,
        }
        payload.update(extra)
        return Lesson.objects.create(**payload)

    def test_markdown_headings_bullets_and_callouts_become_points(self):
        self._lesson(
            1,
            content_data=(
                "## What a brand is\n\n"
                "Some prose nobody needs on a cheat sheet.\n\n"
                "- Show up the same way twice\n"
                "* Say what you actually do\n\n"
                "> One sentence they remember you by\n"
            ),
        )

        recap = build_module_recap(self.module)
        points = recap["cheat_sheet"][0]["points"]

        self.assertEqual(
            points,
            [
                "What a brand is",
                "Show up the same way twice",
                "Say what you actually do",
                "One sentence they remember you by",
            ],
        )

    def test_prose_alone_contributes_nothing(self):
        self._lesson(1, content_data="Just a paragraph with no structure at all.")

        recap = build_module_recap(self.module)

        self.assertEqual(recap["cheat_sheet"], [])
        self.assertTrue(recap["has_written_content"])

    def test_a_wrapped_bullet_is_gathered_into_one_point(self):
        # The catalog's lessons are hard-wrapped at about seventy columns, so
        # this is the ordinary shape of its bullets rather than an edge case.
        self._lesson(
            1,
            content_data=(
                "- Comparing to a salary. An hourly rate must cover unpaid time,\n"
                "  holidays, tools, tax and a buffer; it is not comparable to\n"
                "  employed pay.\n"
                "\n"
                "- A second point\n"
            ),
        )

        points = build_module_recap(self.module)["cheat_sheet"][0]["points"]

        self.assertEqual(
            points,
            [
                "Comparing to a salary. An hourly rate must cover unpaid time, "
                "holidays, tools, tax and a buffer; it is not comparable to employed pay.",
                "A second point",
            ],
        )

    def test_prose_under_a_heading_is_not_gathered_into_it(self):
        self._lesson(
            1,
            content_data="## The pattern\nFirst-time founders price too low.\n\n- A bullet\n",
        )

        points = build_module_recap(self.module)["cheat_sheet"][0]["points"]

        self.assertEqual(points, ["The pattern", "A bullet"])

    def test_code_fences_are_not_read_as_headings(self):
        self._lesson(1, content_data="```\n# not a heading\n```\n\n## A heading\n")

        points = build_module_recap(self.module)["cheat_sheet"][0]["points"]

        self.assertEqual(points, ["A heading"])

    def test_html_lessons_are_read_through_their_tags(self):
        self._lesson(
            1,
            content_format=Lesson.ContentFormat.HTML,
            content_data="<h2>Know your <strong>numbers</strong></h2><ul><li>Reach is not revenue</li></ul>",
        )

        points = build_module_recap(self.module)["cheat_sheet"][0]["points"]

        self.assertEqual(points, ["Know your numbers", "Reach is not revenue"])

    def test_a_video_lessons_notes_are_part_of_the_recap(self):
        self._lesson(
            1,
            content_type=Lesson.ContentType.VIDEO,
            video_url="https://example.com/a.mp4",
            content_data="- Watch the first ten seconds of your own film\n",
        )

        recap = build_module_recap(self.module)

        self.assertEqual(recap["lessons"][0]["content_type"], "VIDEO")
        self.assertEqual(
            recap["cheat_sheet"][0]["points"],
            ["Watch the first ten seconds of your own film"],
        )

    def test_a_module_with_nothing_written_says_so(self):
        self._lesson(
            1,
            content_type=Lesson.ContentType.VIDEO,
            video_url="https://example.com/a.mp4",
        )

        recap = build_module_recap(self.module)

        self.assertFalse(recap["has_written_content"])
        self.assertEqual(len(recap["lessons"]), 1)
        self.assertEqual(recap["cheat_sheet"], [])

    def test_lessons_are_in_the_order_the_student_meets_them(self):
        self._lesson(2, title="Second", content_data="## Second\n")
        self._lesson(1, title="First", content_data="## First\n")

        recap = build_module_recap(self.module)

        self.assertEqual([row["title"] for row in recap["lessons"]], ["First", "Second"])


class ModuleRecapViewTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Athletics")
        self.course = Course.objects.create(title="Brand building", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1")
        Lesson.objects.create(
            module=self.module,
            title="Lesson 1",
            content_type=Lesson.ContentType.TEXT,
            content_data="## A point worth keeping\n",
            order=1,
        )
        self.student = _make_user("recapstudent", UserModel.Roles.STUDENT)
        self.outsider = _make_user("recapoutsider", UserModel.Roles.STUDENT)
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.EnrollmentStatus.ACTIVE,
        )
        self.url = reverse("module-recap", args=[self.module.id])
        self.reviewed_url = reverse("module-recap-reviewed", args=[self.module.id])

    def test_enrolled_student_reads_the_recap(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["data"]["lessons"]), 1)
        self.assertIsNone(response.data["data"]["reviewed_at"])

    def test_a_student_who_is_not_enrolled_gets_a_404(self):
        self.client.force_authenticate(user=self.outsider)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_marking_it_read_records_one_row_and_rewrites_it(self):
        self.client.force_authenticate(user=self.student)

        first = self.client.post(self.reviewed_url)
        second = self.client.post(self.reviewed_url)

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(
            ModuleRecapReview.objects.filter(student=self.student, module=self.module).count(),
            1,
        )
        self.assertGreaterEqual(
            second.data["data"]["reviewed_at"], first.data["data"]["reviewed_at"]
        )

    def test_a_student_who_is_not_enrolled_cannot_mark_it_read(self):
        self.client.force_authenticate(user=self.outsider)

        response = self.client.post(self.reviewed_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(ModuleRecapReview.objects.exists())

    def test_a_student_sees_only_the_lessons_they_have_reached(self):
        """The recap prints the lessons' own writing, so a locked lesson left
        in it would be a way to read ahead from the page built for looking
        back."""
        Lesson.objects.create(
            module=self.module,
            title="Lesson 2",
            content_type=Lesson.ContentType.VIDEO,
            file="lessons/2.mp4",
            content_data="## Not reached yet",
            order=2,
        )
        # Lesson 1 becomes a gating video, so lesson 2 is locked behind it.
        first = Lesson.objects.get(module=self.module, order=1)
        first.content_type = Lesson.ContentType.VIDEO
        first.file = "lessons/1.mp4"
        first.save()
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.url)

        titles = [row["title"] for row in response.data["data"]["lessons"]]
        self.assertEqual(titles, ["Lesson 1"])
        self.assertNotIn(
            "Not reached yet",
            str(response.data["data"]["cheat_sheet"]),
        )

    def test_staff_see_the_module_whole(self):
        Lesson.objects.create(
            module=self.module,
            title="Lesson 2",
            content_type=Lesson.ContentType.TEXT,
            content_data="## Later",
            order=2,
        )
        admin = _make_user("recapadmin", UserModel.Roles.ADMIN)
        self.client.force_authenticate(user=admin)

        response = self.client.get(self.url)

        self.assertEqual(len(response.data["data"]["lessons"]), 2)

    def test_requires_authentication(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
