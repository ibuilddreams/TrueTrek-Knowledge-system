"""The client's three course types — see `courses.Course.DeliveryMode`.

What these pin, in order: the default that makes the existing catalog correct
without a backfill, the rules in `CourseWriteSerializer.validate` (every type
may carry an introductory video, a course holds only one of the link/upload
pair, and only a teacher-led course needs its video before it is published),
the filter and facet the store's Format rail reads, and the line between what a
visitor is shown (the mode) and what only an enrolled student is (the videos).
"""

import shutil
import tempfile

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course
from enrollments.models import Enrollment
from modules.models import Module

UserModel = get_user_model()


# Saving a FileField writes to the real MEDIA_ROOT unless it is redirected,
# so the upload tests below would otherwise drop fixture files into the
# developer's own media directory and leave them there.
@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="course-intro-video-tests-"))
class CourseDeliveryModeWriteTests(APITestCase):
    """Creating and editing a course through the admin/teacher portal."""

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.category = Category.objects.create(name="Mindset")
        self.admin = UserModel.objects.create_user(
            username="deliveryadmin",
            email="deliveryadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )
        self.client.force_authenticate(user=self.admin)
        self.list_url = reverse("course-list-create")

    def _payload(self, **overrides):
        payload = {
            "title": "Mental Toughness",
            "code": "MT-101",
            "category": self.category.id,
            "status": Status.DRAFT,
        }
        payload.update(overrides)
        return payload

    def test_defaults_to_self_paced(self):
        response = self.client.post(self.list_url, self._payload())

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        course = Course.objects.get(code="MT-101")
        self.assertEqual(course.delivery_mode, Course.DeliveryMode.SELF_PACED)
        self.assertEqual(course.intro_video_url, "")

    def test_teacher_led_draft_may_be_saved_before_its_video_exists(self):
        response = self.client.post(
            self.list_url,
            self._payload(delivery_mode=Course.DeliveryMode.TEACHER_LED),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Course.objects.get(code="MT-101").delivery_mode,
            Course.DeliveryMode.TEACHER_LED,
        )

    def test_publishing_teacher_led_without_a_video_is_rejected(self):
        response = self.client.post(
            self.list_url,
            self._payload(
                delivery_mode=Course.DeliveryMode.TEACHER_LED, status=Status.PUBLISHED
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("intro_video_url", response.data["data"])
        self.assertFalse(Course.objects.filter(code="MT-101").exists())

    def test_publishing_teacher_led_with_a_video_is_allowed(self):
        response = self.client.post(
            self.list_url,
            self._payload(
                delivery_mode=Course.DeliveryMode.TEACHER_LED,
                status=Status.PUBLISHED,
                intro_video_url="https://www.youtube.com/watch?v=abc123",
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Course.objects.get(code="MT-101").intro_video_url,
            "https://www.youtube.com/watch?v=abc123",
        )

    def test_publishing_a_draft_teacher_led_course_by_patch_is_rejected(self):
        """The PATCH carries only `status`, so the rule has to read the mode
        off the instance — the usual way a course is published."""
        course = Course.objects.create(
            title="Mental Toughness",
            code="MT-101",
            category=self.category,
            delivery_mode=Course.DeliveryMode.TEACHER_LED,
        )

        response = self.client.patch(
            reverse("course-detail", kwargs={"pk": course.pk}),
            {"status": Status.PUBLISHED},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        course.refresh_from_db()
        self.assertEqual(course.status, Status.DRAFT)

    def test_read_and_watch_may_be_published_without_a_video(self):
        """Its explainer may live on the modules instead, so the course-level
        video is optional — unlike a teacher-led course, which *is* its video."""
        response = self.client.post(
            self.list_url,
            self._payload(
                delivery_mode=Course.DeliveryMode.READ_AND_WATCH,
                status=Status.PUBLISHED,
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_self_paced_may_be_published_with_an_intro_video(self):
        """Every course type carries an introduction; only a teacher-led one
        needs it before it is published."""
        response = self.client.post(
            self.list_url,
            self._payload(
                delivery_mode=Course.DeliveryMode.SELF_PACED,
                status=Status.PUBLISHED,
                intro_video_url="https://www.youtube.com/watch?v=abc123",
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        course = Course.objects.get(code="MT-101")
        self.assertEqual(course.delivery_mode, Course.DeliveryMode.SELF_PACED)
        self.assertEqual(
            course.intro_video_url, "https://www.youtube.com/watch?v=abc123"
        )

    def test_self_paced_may_be_published_without_one(self):
        response = self.client.post(
            self.list_url,
            self._payload(
                delivery_mode=Course.DeliveryMode.SELF_PACED, status=Status.PUBLISHED
            ),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Course.objects.get(code="MT-101").intro_video_url, "")

    def test_moving_back_to_self_paced_keeps_the_intro_video(self):
        """A type change re-labels the video, it does not throw it away — the
        admin who picked the wrong type and corrected it keeps their upload."""
        course = Course.objects.create(
            title="Mental Toughness",
            code="MT-101",
            category=self.category,
            delivery_mode=Course.DeliveryMode.TEACHER_LED,
            intro_video_url="https://www.youtube.com/watch?v=abc123",
        )

        response = self.client.patch(
            reverse("course-detail", kwargs={"pk": course.pk}),
            {"delivery_mode": Course.DeliveryMode.SELF_PACED},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        course.refresh_from_db()
        self.assertEqual(course.delivery_mode, Course.DeliveryMode.SELF_PACED)
        self.assertEqual(
            course.intro_video_url, "https://www.youtube.com/watch?v=abc123"
        )

    def test_a_self_paced_course_may_not_send_both_a_link_and_an_upload(self):
        """The "one of the two" rule is the same whichever type a course is."""
        upload = SimpleUploadedFile(
            "intro.mp4", b"not really a video", content_type="video/mp4"
        )

        response = self.client.post(
            self.list_url,
            self._payload(
                delivery_mode=Course.DeliveryMode.SELF_PACED,
                intro_video_url="https://www.youtube.com/watch?v=abc123",
                intro_video_file=upload,
            ),
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("intro_video_url", response.data["data"])
        self.assertFalse(Course.objects.filter(code="MT-101").exists())

    def test_uploading_a_video_to_a_self_paced_course_replaces_its_link(self):
        course = Course.objects.create(
            title="Mental Toughness",
            code="MT-101",
            category=self.category,
            intro_video_url="https://www.youtube.com/watch?v=abc123",
        )
        upload = SimpleUploadedFile(
            "intro.mp4", b"not really a video", content_type="video/mp4"
        )

        response = self.client.patch(
            reverse("course-detail", kwargs={"pk": course.pk}),
            {"intro_video_file": upload},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        course.refresh_from_db()
        self.assertEqual(course.intro_video_url, "")
        self.assertTrue(course.intro_video_file)


class CourseDeliveryModePublicTests(APITestCase):
    """What the store and the curriculum pages are allowed to see."""

    def setUp(self):
        self.category = Category.objects.create(name="Mindset")
        self.self_paced = Course.objects.create(
            title="Self Paced Course",
            code="SP-101",
            category=self.category,
            status=Status.PUBLISHED,
        )
        self.teacher_led = Course.objects.create(
            title="Teacher Led Course",
            code="TL-101",
            category=self.category,
            status=Status.PUBLISHED,
            delivery_mode=Course.DeliveryMode.TEACHER_LED,
            intro_video_url="https://www.youtube.com/watch?v=abc123",
        )
        self.module = Module.objects.create(
            course=self.teacher_led,
            title="Module 1",
            order=1,
            overview_video_url="https://www.youtube.com/watch?v=def456",
        )

    def test_list_filters_by_delivery_mode(self):
        response = self.client.get(
            reverse("course-public-list"),
            {"delivery_mode": Course.DeliveryMode.TEACHER_LED},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        codes = [row["code"] for row in response.data["data"]["results"]]
        self.assertEqual(codes, ["TL-101"])

    def test_unknown_delivery_mode_matches_nothing(self):
        response = self.client.get(
            reverse("course-public-list"), {"delivery_mode": "NONSENSE"}
        )

        self.assertEqual(response.data["data"]["results"], [])

    def test_filters_endpoint_lists_only_modes_the_catalog_carries(self):
        response = self.client.get(reverse("course-public-filters"))

        values = [row["value"] for row in response.data["data"]["delivery_modes"]]
        self.assertEqual(
            values,
            [Course.DeliveryMode.SELF_PACED, Course.DeliveryMode.TEACHER_LED],
        )

    def test_card_carries_the_mode_but_never_the_video(self):
        response = self.client.get(reverse("course-public-list"))

        row = next(
            item for item in response.data["data"]["results"] if item["code"] == "TL-101"
        )
        self.assertEqual(row["delivery_mode"], Course.DeliveryMode.TEACHER_LED)
        self.assertNotIn("intro_video_url", row)

    def test_public_detail_hides_both_videos(self):
        response = self.client.get(
            reverse("course-public-detail", kwargs={"slug": self.teacher_led.slug})
        )

        data = response.data["data"]
        self.assertEqual(data["delivery_mode"], Course.DeliveryMode.TEACHER_LED)
        self.assertNotIn("intro_video_url", data)
        self.assertNotIn("overview_video_url", data["modules"][0])


class ModuleOverviewVideoTests(APITestCase):
    """The per-module half of a read-and-watch course."""

    def setUp(self):
        self.category = Category.objects.create(name="Mindset")
        self.course = Course.objects.create(
            title="Read And Watch Course",
            code="RW-101",
            category=self.category,
            status=Status.PUBLISHED,
            delivery_mode=Course.DeliveryMode.READ_AND_WATCH,
        )
        self.admin = UserModel.objects.create_user(
            username="moduleadmin",
            email="moduleadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )

    def test_module_can_be_created_with_an_overview_video(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("module-list-create"),
            {
                "course": self.course.id,
                "title": "Module 1",
                "order": 1,
                "overview_video_url": "https://www.youtube.com/watch?v=def456",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Module.objects.get(course=self.course).overview_video_url,
            "https://www.youtube.com/watch?v=def456",
        )

    def test_enrolled_course_detail_carries_the_module_video(self):
        Module.objects.create(
            course=self.course,
            title="Module 1",
            order=1,
            overview_video_url="https://www.youtube.com/watch?v=def456",
        )
        student = UserModel.objects.create_user(
            username="modulestudent",
            email="modulestudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        Enrollment.objects.create(student=student, course=self.course)
        self.client.force_authenticate(user=student)

        response = self.client.get(
            reverse(
                "enrollment-student-course-detail", kwargs={"course_id": self.course.id}
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(
            data["course"]["delivery_mode"], Course.DeliveryMode.READ_AND_WATCH
        )
        self.assertEqual(
            data["modules"][0]["overview_video_url"],
            "https://www.youtube.com/watch?v=def456",
        )
