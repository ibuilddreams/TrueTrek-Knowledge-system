from django.utils import timezone

from courses.models import Course, CourseInstructor
from courses.services import is_course_instructor
from enrollments.models import Enrollment
from pathways.models import Pathway, PathwayEnrollment
from pathways.services import catalog_pathways

from .models import RoomMessage
from .rooms import RoomScope, course_room, pathway_room


class RoomMessageEditError(Exception):
    pass


class RoomMessageDeleteError(Exception):
    pass


# ---------------------------------------------------------------------------
# Who is in a room
#
# Membership is resolved live rather than stored, and each scope answers it
# from the rows that already record the purchase: an Enrollment for a course,
# a PathwayEnrollment for a pathway. Nothing is written when somebody buys —
# the room simply starts listing them.
# ---------------------------------------------------------------------------


def can_access_room(user, course):
    """Admin: always. Teacher: instructs the course. Student: ACTIVE enrollment."""
    if user.is_admin:
        return True
    if user.is_teacher:
        return is_course_instructor(user, course)
    if user.is_student:
        return Enrollment.objects.filter(
            student=user, course=course, status=Enrollment.EnrollmentStatus.ACTIVE
        ).exists()
    return False


def can_access_pathway_room(user, pathway):
    """Admin: always. Teacher: instructs a course inside the pathway.
    Student: ACTIVE PathwayEnrollment — i.e. they bought it.

    A student's own `is_custom` bundle never has a room, however it was
    reached: it is a private basket with exactly one member, and the courses
    inside it already carry rooms of their own.
    """
    if pathway.is_custom:
        return False
    if user.is_admin:
        return True
    if user.is_teacher:
        return CourseInstructor.objects.filter(
            instructor=user, course__pathway_courses__pathway=pathway
        ).exists()
    if user.is_student:
        return PathwayEnrollment.objects.filter(
            user=user, pathway=pathway, status=PathwayEnrollment.EnrollmentStatus.ACTIVE
        ).exists()
    return False


def can_access(user, room):
    """The membership rule for either kind of room — see warroom.rooms."""
    if room.scope == RoomScope.COURSE:
        return can_access_room(user, room.subject)
    return can_access_pathway_room(user, room.subject)


# ---------------------------------------------------------------------------
# Finding rooms
# ---------------------------------------------------------------------------


def get_room(scope, room_id):
    """The Room a request names, or None for the view to 404 on."""
    if scope == RoomScope.COURSE:
        course = Course.objects.filter(pk=room_id).first()
        return course_room(course) if course else None

    # `catalog_pathways()` rather than `Pathway.objects`, so a student's own
    # bundle is a 404 here rather than a room nobody else can be in — the
    # rule every pathway-listing surface follows (pathways.services).
    pathway = catalog_pathways().filter(pk=room_id).first()
    return pathway_room(pathway) if pathway else None


def get_my_course_rooms(user):
    """Courses whose War Room `user` may access, as a queryset of Course."""
    if user.is_admin:
        return Course.objects.all()
    if user.is_teacher:
        return Course.objects.filter(instructors__instructor=user).distinct()
    if user.is_student:
        return Course.objects.filter(
            enrollments__student=user, enrollments__status=Enrollment.EnrollmentStatus.ACTIVE
        ).distinct()
    return Course.objects.none()


def get_my_pathway_rooms(user):
    """Pathways whose War Room `user` may access, as a queryset of Pathway.

    A student keeps their room for as long as the purchase stands, so this
    reads the enrollment and never the pathway's `status` — unpublishing a
    pathway takes it out of the catalog, not out of the cohort's chat.
    """
    pathways = catalog_pathways()
    if user.is_admin:
        return pathways
    if user.is_teacher:
        return pathways.filter(pathway_courses__course__instructors__instructor=user).distinct()
    if user.is_student:
        return pathways.filter(
            enrollments__user=user, enrollments__status=PathwayEnrollment.EnrollmentStatus.ACTIVE
        ).distinct()
    return Pathway.objects.none()


def get_my_rooms(user):
    """Every War Room `user` may open, as a list of Room.

    Pathway rooms lead: a pathway purchase is what puts a student in several
    course rooms at once, so its own room is the wider cohort and the one a
    student who just bought a bundle is looking for.
    """
    rooms = [pathway_room(pathway) for pathway in get_my_pathway_rooms(user).order_by("name")]
    rooms += [course_room(course) for course in get_my_course_rooms(user).order_by("title")]
    return rooms


def count_room_participants(room):
    """How many people are in a room — the number its row advertises.

    A pathway counts distinct people on both halves: one student may hold
    several of its courses' enrollments and one teacher may instruct several
    of its courses, and either would otherwise be counted once per course.
    """
    if room.scope == RoomScope.COURSE:
        students = Enrollment.objects.filter(
            course=room.subject, status=Enrollment.EnrollmentStatus.ACTIVE
        ).count()
        return students + room.subject.instructors.count()

    students = (
        PathwayEnrollment.objects.filter(
            pathway=room.subject, status=PathwayEnrollment.EnrollmentStatus.ACTIVE
        )
        .values("user")
        .distinct()
        .count()
    )
    instructors = (
        CourseInstructor.objects.filter(course__pathway_courses__pathway=room.subject)
        .values("instructor")
        .distinct()
        .count()
    )
    return students + instructors


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------


def get_room_messages(room):
    return RoomMessage.objects.filter(**room.message_filter).select_related(
        "sender", "sender__profile"
    )


def get_last_room_message(room):
    return RoomMessage.objects.filter(**room.message_filter).order_by("-created_at").first()


def send_room_message(room, sender, body="", attachment=None, attachment_category=None):
    return RoomMessage.objects.create(
        **room.message_filter,
        sender=sender,
        body=body or "",
        attachment=attachment,
        attachment_original_name=attachment.name if attachment else "",
        attachment_type=attachment_category or "",
        attachment_size=attachment.size if attachment else None,
    )


def edit_room_message(message, user, new_body):
    if message.sender_id != user.pk:
        raise RoomMessageEditError("You can only edit your own messages.")
    if message.is_deleted:
        raise RoomMessageEditError("A deleted message cannot be edited.")

    message.body = new_body
    message.is_edited = True
    message.edited_at = timezone.now()
    message.save(update_fields=["body", "is_edited", "edited_at"])
    return message


def delete_room_message(message, user):
    if message.sender_id != user.pk:
        raise RoomMessageDeleteError("You can only delete your own messages.")
    if message.is_deleted:
        return message

    if message.attachment:
        message.attachment.delete(save=False)

    message.is_deleted = True
    message.deleted_at = timezone.now()
    message.body = ""
    message.attachment_original_name = ""
    message.attachment_type = ""
    message.attachment_size = None
    message.save()
    return message
