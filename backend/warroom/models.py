from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import BaseModel
from courses.models import Course
from pathways.models import Pathway

from .rooms import RoomScope


class RoomMessage(BaseModel):
    """A message in a War Room — a group chat hanging off one subject.

    There are two kinds of subject and one message table. A **course** room
    has every ACTIVE-enrolled student and every instructor of that course in
    it; a **pathway** room has everybody who bought that pathway plus the
    instructors of the courses inside it, which is the cohort a pathway
    purchase creates and the one a course room is too narrow to hold.

    There is deliberately no `Room` model: a room *is* its `Course` or its
    `Pathway` (a fixed 1:1 with each, not an independently created/renamed
    thing), and membership is resolved live from Enrollment/PathwayEnrollment/
    CourseInstructor rather than stored (see warroom.services), so there is
    nothing else to persist about a "room" itself.

    `course` and `pathway` are therefore one nullable FK per scope with a
    check constraint keeping exactly one of them set, rather than a generic
    relation: there are two kinds, both are real tables, and a FK is what
    makes a deleted course take its room's messages with it.
    """

    class AttachmentType(models.TextChoices):
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"
        DOCUMENT = "DOCUMENT", "Document"

    # Exactly one of these is set — see `one_room_per_message` below. `course`
    # is nullable only because of that: every row written before pathway rooms
    # existed carries one.
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="room_messages", null=True, blank=True
    )
    pathway = models.ForeignKey(
        Pathway, on_delete=models.CASCADE, related_name="room_messages", null=True, blank=True
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_room_messages"
    )
    # Blank is allowed because a message can carry only an attachment with no
    # caption text — mirrors messaging.Message.
    body = models.TextField(blank=True)

    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)

    # Soft delete: the row is kept (so thread ordering stays intact) but
    # body/attachment are cleared — mirrors messaging.Message.
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    attachment = models.FileField(upload_to="warroom/attachments/%Y/%m/", blank=True, null=True)
    attachment_original_name = models.CharField(max_length=255, blank=True)
    attachment_type = models.CharField(max_length=20, choices=AttachmentType.choices, blank=True)
    attachment_size = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["course", "-created_at"]),
            models.Index(fields=["pathway", "-created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(course__isnull=False, pathway__isnull=True)
                    | Q(course__isnull=True, pathway__isnull=False)
                ),
                name="warroom_message_belongs_to_exactly_one_room",
            )
        ]

    @property
    def scope(self):
        """Which kind of room this message is in — see warroom.rooms."""
        return RoomScope.COURSE if self.course_id else RoomScope.PATHWAY

    @property
    def room_id(self):
        """The id of this message's room, read against `scope` and never alone
        (a course and a pathway can share a primary key)."""
        return self.course_id or self.pathway_id

    def __str__(self):
        return f"{self.sender} @ {self.created_at}: {self.body[:30]}"
