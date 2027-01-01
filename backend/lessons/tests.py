from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from modules.models import Module
from progress.models import CourseProgress, LessonProgress, ModuleProgress
from progress.services import (
    course_lesson_locks,
    mark_lesson_complete,
    mark_lesson_video_watched,
)
from quizzes.models import Quiz, QuizAttempt, QuizResult

from .models import Lesson

UserModel = get_user_model()


def _make_user(username, role):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=role,
    )


class LessonCompleteViewTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Programming")
        self.course = Course.objects.create(title="Intro to Python", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1")
        self.lesson = Lesson.objects.create(
            module=self.module, title="Lesson 1", content_type="TEXT"
        )

        self.student = _make_user("completionstudent", UserModel.Roles.STUDENT)
        self.teacher = _make_user("completionteacher", UserModel.Roles.TEACHER)

        self.url = reverse("lesson-complete", kwargs={"pk": self.lesson.id})

    def test_requires_authentication(self):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_forbidden_for_non_student(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_forbidden_when_not_enrolled(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_marks_lesson_complete_and_rolls_up_progress(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_authenticate(user=self.student)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["data"]["is_completed"])

        lesson_progress = LessonProgress.objects.get(student=self.student, lesson=self.lesson)
        self.assertTrue(lesson_progress.is_completed)
        self.assertIsNotNone(lesson_progress.completed_at)

        module_progress = ModuleProgress.objects.get(student=self.student, module=self.module)
        self.assertEqual(module_progress.completion_percentage, 100)
        self.assertTrue(module_progress.is_completed)

        course_progress = CourseProgress.objects.get(student=self.student, course=self.course)
        self.assertEqual(course_progress.completion_percentage, 100)
        self.assertTrue(course_progress.is_completed)

    def test_returns_404_for_missing_lesson(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_authenticate(user=self.student)
        url = reverse("lesson-complete", kwargs={"pk": 999999})

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ModuleLockLessonAccessTests(APITestCase):
    """Task 18 (Phase 5) — a locked module (2 failures on a prior module's
    quiz) blocks both viewing lesson detail and marking it complete."""

    def setUp(self):
        self.category = Category.objects.create(name="Programming")
        self.course = Course.objects.create(title="Intro to Python", category=self.category)
        self.module_1 = Module.objects.create(course=self.course, title="Module 1", order=1)
        self.module_2 = Module.objects.create(course=self.course, title="Module 2", order=2)
        self.blocking_quiz = Quiz.objects.create(
            course=self.course,
            module=self.module_1,
            title="Quiz 1",
            passing_score=40,
            status=Status.PUBLISHED,
        )
        self.lesson = Lesson.objects.create(
            module=self.module_2, title="Lesson in module 2", content_type="TEXT"
        )
        self.student = _make_user("lockedlessonstudent", UserModel.Roles.STUDENT)
        Enrollment.objects.create(student=self.student, course=self.course)

        for attempt_number in (1, 2):
            attempt = QuizAttempt.objects.create(
                quiz=self.blocking_quiz,
                student=self.student,
                attempt_number=attempt_number,
                status=QuizAttempt.AttemptStatus.GRADED,
                ended_at=timezone.now(),
            )
            QuizResult.objects.create(
                attempt=attempt, score=Decimal("0"), percentage=Decimal("0.00"), is_passed=False
            )

        self.client.force_authenticate(user=self.student)

    def test_lesson_detail_is_blocked_when_module_is_locked(self):
        response = self.client.get(reverse("lesson-detail", kwargs={"pk": self.lesson.id}))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("blocking_quiz_id", response.data["data"])

    def test_lesson_complete_is_blocked_when_module_is_locked(self):
        response = self.client.post(reverse("lesson-complete", kwargs={"pk": self.lesson.id}))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            LessonProgress.objects.filter(student=self.student, lesson=self.lesson).exists()
        )


class TextLessonHtmlSanitizationTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Programming")
        self.course = Course.objects.create(title="Intro to Python", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1")
        self.admin = _make_user("sanitizationadmin", UserModel.Roles.ADMIN)
        self.url = reverse("lesson-list-create")
        self.client.force_authenticate(user=self.admin)

    def _create_html_lesson(self, content_data, order=1):
        return self.client.post(
            self.url,
            {
                "module": self.module.id,
                "title": "Rich text lesson",
                "description": "",
                "content_type": "TEXT",
                "content_format": "HTML",
                "content_data": content_data,
                "order": order,
            },
            format="multipart",
        )

    def test_script_tag_is_stripped(self):
        response = self._create_html_lesson("<p>Hello</p><script>alert(1)</script>")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("<script", response.data["data"]["content_data"])
        self.assertNotIn("alert(1)", response.data["data"]["content_data"])

    def test_javascript_href_is_neutralized(self):
        response = self._create_html_lesson('<p><a href="javascript:alert(1)">click</a></p>')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("javascript:", response.data["data"]["content_data"])

    def test_blank_paragraph_is_rejected_as_empty(self):
        response = self._create_html_lesson("<p></p>")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("content_data", response.data["data"])


class VideoLessonNotesTests(APITestCase):
    """A video lesson's optional written half.

    A video lesson is a video *and*, where one was authored, the lesson written
    out under the player. It shares the `content_data` column a TEXT lesson
    keeps its body in, so the only thing that has to be proved here is that it
    is cleaned the same way (sanitized markup, an empty editor read as nothing)
    while staying optional, which a TEXT lesson's body is not.
    """

    def setUp(self):
        self.category = Category.objects.create(name="Athletics")
        self.course = Course.objects.create(title="Brand building", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1")
        self.admin = _make_user("videonotesadmin", UserModel.Roles.ADMIN)
        self.url = reverse("lesson-list-create")
        self.client.force_authenticate(user=self.admin)

    def _create_video_lesson(self, order=1, **extra):
        payload = {
            "module": self.module.id,
            "title": "Watch and read",
            "description": "",
            "content_type": "VIDEO",
            "video_url": "https://example.com/lesson.mp4",
            "order": order,
        }
        payload.update(extra)
        return self.client.post(self.url, payload, format="multipart")

    def test_video_lesson_keeps_its_written_notes(self):
        response = self._create_video_lesson(
            content_format="HTML",
            content_data="<p>What the film covers</p>",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("What the film covers", response.data["data"]["content_data"])
        self.assertEqual(response.data["data"]["content_format"], "HTML")

    def test_notes_are_sanitized_like_a_text_lesson(self):
        response = self._create_video_lesson(
            content_format="HTML",
            content_data='<p>Hi</p><script>alert(1)</script>',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        content = response.data["data"]["content_data"]
        self.assertNotIn("<script", content)
        self.assertNotIn("alert(1)", content)

    def test_an_empty_editor_stores_nothing(self):
        response = self._create_video_lesson(content_format="HTML", content_data="<p></p>")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["content_data"], "")

    def test_notes_stay_optional(self):
        response = self._create_video_lesson()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["content_data"], "")

    def test_video_is_still_required(self):
        response = self.client.post(
            self.url,
            {
                "module": self.module.id,
                "title": "Notes with no film",
                "content_type": "VIDEO",
                "content_format": "HTML",
                "content_data": "<p>Notes</p>",
                "order": 1,
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_a_patch_that_does_not_mention_notes_leaves_them_alone(self):
        created = self._create_video_lesson(
            content_format="HTML",
            content_data="<p>Keep me</p>",
        )
        lesson_id = created.data["data"]["id"]

        response = self.client.patch(
            reverse("lesson-detail", args=[lesson_id]),
            {"title": "Renamed"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("Keep me", Lesson.objects.get(pk=lesson_id).content_data)


class SequentialVideoLockTests(APITestCase):
    """Locked sequential playback: a lesson's video holds the next lesson
    until it has been watched, and the player reports that a few seconds
    before the video ends."""

    def setUp(self):
        self.category = Category.objects.create(name="Athletics")
        self.course = Course.objects.create(title="Brand building", category=self.category)
        self.module = Module.objects.create(course=self.course, title="Module 1")
        self.student = _make_user("lockstudent", UserModel.Roles.STUDENT)
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.EnrollmentStatus.ACTIVE,
        )

    def _video(self, order, *, uploaded=True, title=None):
        return Lesson.objects.create(
            module=self.module,
            title=title or f"Video {order}",
            content_type=Lesson.ContentType.VIDEO,
            file=f"lessons/{order}.mp4" if uploaded else "",
            video_url=None if uploaded else "https://youtube.com/watch?v=abc",
            order=order,
        )

    def _text(self, order):
        return Lesson.objects.create(
            module=self.module,
            title=f"Text {order}",
            content_type=Lesson.ContentType.TEXT,
            content_data="## Something",
            order=order,
        )

    def _locks(self):
        return course_lesson_locks(self.student, self.course)

    def test_the_first_lesson_is_always_open_and_the_next_is_held(self):
        first, second = self._video(1), self._video(2)

        locks = self._locks()

        self.assertIsNone(locks[first.id])
        self.assertIsNotNone(locks[second.id])
        self.assertEqual(locks[second.id]["blocked_by_lesson_id"], first.id)
        self.assertIn("90% of it has played", locks[second.id]["reason"])
        self.assertIn("reach the end", locks[second.id]["reason"])

    def test_watching_opens_the_next_one_and_only_the_next_one(self):
        first, second, third = self._video(1), self._video(2), self._video(3)
        mark_lesson_video_watched(self.student, first)

        locks = self._locks()

        self.assertIsNone(locks[second.id])
        self.assertIsNotNone(locks[third.id])

    def test_marking_complete_also_opens_it(self):
        first, second = self._video(1), self._video(2)
        mark_lesson_complete(self.student, first)

        self.assertIsNone(self._locks()[second.id])

    def test_a_linked_video_holds_nothing_because_we_cannot_watch_it(self):
        # A YouTube embed plays in an iframe this app cannot see into, so
        # locking a student behind it would be a trap with no way out.
        self._video(1, uploaded=False)
        second = self._video(2)

        self.assertIsNone(self._locks()[second.id])

    def test_a_text_lesson_holds_nothing(self):
        self._text(1)
        second = self._video(2)

        self.assertIsNone(self._locks()[second.id])

    def test_ground_already_covered_stays_open(self):
        # Somebody mid-module before this existed: they finished lesson 3
        # without the watch ever being recorded, so 1 to 3 are behind them.
        first, second, third, fourth = (
            self._video(1),
            self._video(2),
            self._video(3),
            self._video(4),
        )
        mark_lesson_complete(self.student, third)

        locks = self._locks()

        self.assertIsNone(locks[first.id])
        self.assertIsNone(locks[second.id])
        self.assertIsNone(locks[third.id])
        self.assertIsNone(locks[fourth.id])

    def test_failing_a_quiz_never_re_locks_a_watched_lesson(self):
        # `reset_lessons_for_quiz_retry` clears completion to make somebody
        # rewatch. The watch record is not cleared, so the lessons after it
        # stay open.
        first, second = self._video(1), self._video(2)
        mark_lesson_video_watched(self.student, first)
        LessonProgress.objects.filter(student=self.student, lesson=first).update(
            is_completed=False, completed_at=None
        )

        self.assertIsNone(self._locks()[second.id])

    def test_the_chain_runs_on_into_the_next_module(self):
        """A module's first lesson waits on the last lesson of the one before
        it — the chain does not restart at a module boundary."""
        first = self._video(1)
        self._video(2)
        second_module = Module.objects.create(
            course=self.course, title="Module 2", order=2
        )
        opener = Lesson.objects.create(
            module=second_module,
            title="Module 2 opener",
            content_type=Lesson.ContentType.VIDEO,
            file="lessons/m2.mp4",
            order=1,
        )

        locks = self._locks()

        self.assertIsNone(locks[first.id])
        self.assertIsNotNone(locks[opener.id])
        self.assertEqual(locks[opener.id]["blocked_by_lesson_id"], first.id)

    def test_watching_a_video_completes_the_lesson(self):
        lesson = self._video(1)

        mark_lesson_video_watched(self.student, lesson)

        row = LessonProgress.objects.get(student=self.student, lesson=lesson)
        self.assertTrue(row.is_completed)
        self.assertIsNotNone(row.completed_at)
        self.assertIsNotNone(row.video_watched_at)

    def test_a_locked_lesson_is_served_with_no_video_and_no_content(self):
        """Enforced, not only drawn: the next lesson's video must not be one
        API call away from a student who has not reached it."""
        self._video(1)
        locked = self._video(2)
        locked.content_data = "## The notes"
        locked.save()
        self.client.force_authenticate(user=self.student)

        response = self.client.get(reverse("lesson-list-create"), {"module": self.module.id})

        rows = {row["id"]: row for row in response.data["data"]["results"]}
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(rows[locked.id]["is_locked"])
        self.assertIsNone(rows[locked.id]["file"])
        self.assertIsNone(rows[locked.id]["video_url"])
        self.assertEqual(rows[locked.id]["content_data"], "")
        # Its title still travels, because the rail draws it.
        self.assertEqual(rows[locked.id]["title"], locked.title)

    def test_a_locked_lesson_cannot_be_fetched_on_its_own(self):
        self._video(1)
        locked = self._video(2)
        self.client.force_authenticate(user=self.student)

        response = self.client.get(reverse("lesson-detail", args=[locked.id]))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_an_open_lesson_is_served_whole(self):
        first = self._video(1)
        self.client.force_authenticate(user=self.student)

        response = self.client.get(reverse("lesson-list-create"), {"module": self.module.id})

        row = next(r for r in response.data["data"]["results"] if r["id"] == first.id)
        self.assertFalse(row["is_locked"])
        self.assertTrue(row["file"])

    def test_a_teacher_sees_every_lesson_whole(self):
        self._video(1)
        locked = self._video(2)
        teacher = _make_user("locksteacher", UserModel.Roles.TEACHER)
        CourseInstructor.objects.create(course=self.course, instructor=teacher)
        self.client.force_authenticate(user=teacher)

        response = self.client.get(reverse("lesson-list-create"), {"module": self.module.id})

        row = next(r for r in response.data["data"]["results"] if r["id"] == locked.id)
        self.assertTrue(row["file"])
        self.assertNotIn("is_locked", row)

    def test_the_watched_endpoint_records_it_once(self):
        lesson = self._video(1)
        self.client.force_authenticate(user=self.student)
        url = reverse("lesson-video-watched", args=[lesson.id])

        first = self.client.post(url)
        second = self.client.post(url)

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        row = LessonProgress.objects.get(student=self.student, lesson=lesson)
        self.assertIsNotNone(row.video_watched_at)
        self.assertEqual(first.data["data"]["video_watched_at"], row.video_watched_at)
        # Watching a video lesson is what completes it — there is no button.
        self.assertTrue(row.is_completed)

    def test_a_student_who_is_not_enrolled_cannot_record_a_watch(self):
        lesson = self._video(1)
        outsider = _make_user("lockoutsider", UserModel.Roles.STUDENT)
        self.client.force_authenticate(user=outsider)

        response = self.client.post(reverse("lesson-video-watched", args=[lesson.id]))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(LessonProgress.objects.filter(student=outsider).exists())
