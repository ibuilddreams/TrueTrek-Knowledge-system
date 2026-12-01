from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment

from ..models import RoomMessage
from ..rooms import RoomScope, course_room, pathway_room
from ..services import can_access_pathway_room, count_room_participants, get_my_rooms

UserModel = get_user_model()


def make_user(email, role, **extra):
    return UserModel.objects.create_user(
        username=email.split("@")[0],
        email=email,
        password="StrongPass123!",
        role=role,
        **extra,
    )


class WarRoomTestCase(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", UserModel.Roles.ADMIN)
        self.teacher = make_user("teacher@example.com", UserModel.Roles.TEACHER)
        self.other_teacher = make_user("other.teacher@example.com", UserModel.Roles.TEACHER)
        self.buyer = make_user("buyer@example.com", UserModel.Roles.STUDENT)
        self.outsider = make_user("outsider@example.com", UserModel.Roles.STUDENT)

        category = Category.objects.create(name="Academics")
        self.course = Course.objects.create(
            title="Course A", code="CA101", category=category, status=Status.PUBLISHED
        )
        self.other_course = Course.objects.create(
            title="Course B", code="CB101", category=category, status=Status.PUBLISHED
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        CourseInstructor.objects.create(course=self.other_course, instructor=self.other_teacher)

        self.pathway = Pathway.objects.create(name="The Athlete CEO", status=Status.PUBLISHED)
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course, order=0)

        # What buying a pathway leaves behind: the pathway enrollment plus a
        # course enrollment per course inside it (pathways.services).
        PathwayEnrollment.objects.create(user=self.buyer, pathway=self.pathway)
        Enrollment.objects.create(student=self.buyer, course=self.course, teacher=self.teacher)

    def pathway_messages_url(self, pathway=None):
        return reverse(
            "warroom-pathway-message-list-create",
            kwargs={"room_id": (pathway or self.pathway).pk},
        )

    def course_messages_url(self, course=None):
        return reverse(
            "warroom-course-message-list-create", kwargs={"room_id": (course or self.course).pk}
        )


class RoomListTests(WarRoomTestCase):
    def test_buying_a_pathway_puts_its_room_in_the_students_list(self):
        self.client.force_authenticate(user=self.buyer)
        response = self.client.get(reverse("warroom-room-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rooms = response.data["data"]["results"]
        self.assertEqual(
            [room["key"] for room in rooms],
            [f"pathway-{self.pathway.pk}", f"course-{self.course.pk}"],
        )
        self.assertEqual(rooms[0]["title"], "The Athlete CEO")
        self.assertEqual(rooms[0]["scope"], RoomScope.PATHWAY)

    def test_a_student_without_the_pathway_gets_neither_room(self):
        self.client.force_authenticate(user=self.outsider)
        response = self.client.get(reverse("warroom-room-list"))

        self.assertEqual(response.data["data"]["results"], [])

    def test_a_cancelled_pathway_enrollment_takes_the_room_away(self):
        PathwayEnrollment.objects.filter(user=self.buyer).update(
            status=PathwayEnrollment.EnrollmentStatus.CANCELLED
        )
        self.client.force_authenticate(user=self.buyer)
        response = self.client.get(reverse("warroom-room-list"))

        keys = {room["key"] for room in response.data["data"]["results"]}
        self.assertNotIn(f"pathway-{self.pathway.pk}", keys)

    def test_a_teacher_gets_the_pathway_room_for_a_course_they_instruct(self):
        self.client.force_authenticate(user=self.teacher)
        keys = {
            room["key"]
            for room in self.client.get(reverse("warroom-room-list")).data["data"]["results"]
        }
        self.assertEqual(keys, {f"pathway-{self.pathway.pk}", f"course-{self.course.pk}"})

    def test_a_teacher_outside_the_pathway_does_not_get_its_room(self):
        self.client.force_authenticate(user=self.other_teacher)
        keys = {
            room["key"]
            for room in self.client.get(reverse("warroom-room-list")).data["data"]["results"]
        }
        self.assertEqual(keys, {f"course-{self.other_course.pk}"})

    def test_a_students_own_custom_bundle_is_never_a_room(self):
        bundle = Pathway.objects.create(
            name="My bundle", status=Status.PUBLISHED, is_custom=True, created_by=self.buyer
        )
        PathwayEnrollment.objects.create(user=self.buyer, pathway=bundle)

        self.client.force_authenticate(user=self.buyer)
        keys = {
            room["key"]
            for room in self.client.get(reverse("warroom-room-list")).data["data"]["results"]
        }
        self.assertNotIn(f"pathway-{bundle.pk}", keys)
        # ...and not for the admin who sees every other pathway's room either.
        self.assertFalse(can_access_pathway_room(self.admin, bundle))

    def test_participant_count_counts_a_person_once(self):
        # The buyer holds both of the pathway's courses and one teacher
        # instructs both — neither may be counted twice.
        PathwayCourse.objects.create(pathway=self.pathway, course=self.other_course, order=1)
        CourseInstructor.objects.create(course=self.other_course, instructor=self.teacher)
        Enrollment.objects.create(
            student=self.buyer, course=self.other_course, teacher=self.teacher
        )

        # buyer + teacher + other_teacher (instructs other_course)
        self.assertEqual(count_room_participants(pathway_room(self.pathway)), 3)

    def test_anonymous_cannot_list_rooms(self):
        self.assertEqual(
            self.client.get(reverse("warroom-room-list")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class PathwayRoomMessageTests(WarRoomTestCase):
    def test_a_buyer_can_post_and_read_the_pathway_room(self):
        self.client.force_authenticate(user=self.buyer)
        created = self.client.post(self.pathway_messages_url(), {"body": "Hello cohort"})

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["data"]["scope"], RoomScope.PATHWAY)
        self.assertEqual(created.data["data"]["pathway_id"], self.pathway.pk)
        self.assertIsNone(created.data["data"]["course_id"])

        listed = self.client.get(self.pathway_messages_url())
        self.assertEqual([m["body"] for m in listed.data["data"]["results"]], ["Hello cohort"])

    def test_a_student_without_the_pathway_is_refused(self):
        self.client.force_authenticate(user=self.outsider)
        response = self.client.post(self.pathway_messages_url(), {"body": "Let me in"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_a_custom_bundle_room_is_a_404_even_for_its_owner(self):
        bundle = Pathway.objects.create(
            name="My bundle", status=Status.PUBLISHED, is_custom=True, created_by=self.buyer
        )
        PathwayEnrollment.objects.create(user=self.buyer, pathway=bundle)

        self.client.force_authenticate(user=self.buyer)
        response = self.client.get(self.pathway_messages_url(bundle))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def _pathway_sharing_id_with(self, course):
        """A pathway whose primary key equals a course's — the collision
        `Room.key` and the scoped URLs exist for. The two tables number
        themselves independently, so one has to be forced."""
        existing = Pathway.objects.filter(pk=course.pk).first()
        if existing is not None:
            return existing
        pathway = Pathway.objects.create(name="Collider", status=Status.PUBLISHED)
        Pathway.objects.filter(pk=pathway.pk).update(id=course.pk)
        return Pathway.objects.get(pk=course.pk)

    def test_the_two_scopes_are_separate_rooms_sharing_an_id(self):
        pathway = self._pathway_sharing_id_with(self.course)
        PathwayEnrollment.objects.get_or_create(user=self.buyer, pathway=pathway)

        self.client.force_authenticate(user=self.buyer)
        self.client.post(self.course_messages_url(), {"body": "course talk"})
        self.client.post(self.pathway_messages_url(pathway), {"body": "pathway talk"})

        course_bodies = [
            m["body"]
            for m in self.client.get(self.course_messages_url()).data["data"]["results"]
        ]
        pathway_bodies = [
            m["body"]
            for m in self.client.get(self.pathway_messages_url(pathway)).data["data"]["results"]
        ]
        self.assertEqual(course_bodies, ["course talk"])
        self.assertEqual(pathway_bodies, ["pathway talk"])

    def test_a_sender_can_delete_their_own_pathway_message(self):
        self.client.force_authenticate(user=self.buyer)
        message_id = self.client.post(self.pathway_messages_url(), {"body": "oops"}).data["data"][
            "id"
        ]

        response = self.client.delete(
            reverse(
                "warroom-pathway-message-detail",
                kwargs={"room_id": self.pathway.pk, "message_id": message_id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(RoomMessage.objects.get(pk=message_id).is_deleted)

    def test_a_member_cannot_delete_someone_elses_message(self):
        self.client.force_authenticate(user=self.buyer)
        message_id = self.client.post(self.pathway_messages_url(), {"body": "mine"}).data["data"][
            "id"
        ]

        self.client.force_authenticate(user=self.teacher)
        response = self.client.delete(
            reverse(
                "warroom-pathway-message-detail",
                kwargs={"room_id": self.pathway.pk, "message_id": message_id},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class CourseRoomRegressionTests(WarRoomTestCase):
    def test_the_pre_pathway_course_urls_still_work(self):
        self.client.force_authenticate(user=self.buyer)
        legacy_url = reverse("warroom-message-list-create", kwargs={"room_id": self.course.pk})

        created = self.client.post(legacy_url, {"body": "still here"})
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["data"]["scope"], RoomScope.COURSE)
        self.assertEqual(created.data["data"]["course_id"], self.course.pk)

        listed = self.client.get(legacy_url)
        self.assertEqual([m["body"] for m in listed.data["data"]["results"]], ["still here"])

    def test_course_room_membership_is_unchanged(self):
        self.client.force_authenticate(user=self.outsider)
        self.assertEqual(
            self.client.get(self.course_messages_url()).status_code, status.HTTP_403_FORBIDDEN
        )

    def test_course_participant_count_is_unchanged(self):
        self.assertEqual(count_room_participants(course_room(self.course)), 2)

    def test_an_admin_sees_every_room(self):
        keys = {room.key for room in get_my_rooms(self.admin)}
        self.assertEqual(
            keys,
            {
                f"pathway-{self.pathway.pk}",
                f"course-{self.course.pk}",
                f"course-{self.other_course.pk}",
            },
        )


class RoomMessageConstraintTests(WarRoomTestCase):
    def test_a_message_must_belong_to_exactly_one_room(self):
        with self.assertRaises(IntegrityError):
            RoomMessage.objects.create(sender=self.buyer, body="nowhere")

    def test_a_message_cannot_belong_to_both(self):
        with self.assertRaises(IntegrityError):
            RoomMessage.objects.create(
                sender=self.buyer, course=self.course, pathway=self.pathway, body="both"
            )
