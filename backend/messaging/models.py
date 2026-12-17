from django.conf import settings
from django.db import models

from common.models import BaseModel


class Conversation(BaseModel):
    """A 1:1 thread between two users. participant_one is always the lower-pk user
    (enforced in services.get_or_create_conversation) so (a, b) and (b, a) collapse
    to the same row and unique_together can do its job."""

    class ConversationType(models.TextChoices):
        DIRECT = "DIRECT", "Direct"
        ADVISOR = "ADVISOR", "Advisor"

    participant_one = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations_as_one"
    )
    participant_two = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations_as_two"
    )
    conversation_type = models.CharField(
        max_length=20, choices=ConversationType.choices, default=ConversationType.DIRECT
    )
    last_message_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        # conversation_type is part of the uniqueness key (not just
        # participant_one/two) so a student's regular class-related DM thread
        # with a teacher stays a separate row from a formal advisor thread
        # with that same person, if they're also auto-assigned as advisor.
        unique_together = ("participant_one", "participant_two", "conversation_type")
        ordering = ["-last_message_at", "-created_at"]

    def __str__(self):
        return f"{self.participant_one} <-> {self.participant_two}"

    def other_participant(self, user):
        return self.participant_two if user.pk == self.participant_one_id else self.participant_one


class Message(BaseModel):
    class AttachmentType(models.TextChoices):
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"
        DOCUMENT = "DOCUMENT", "Document"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages"
    )
    # Blank is allowed because a message can carry only an attachment with no
    # caption text — see services.send_message / SendMessageSerializer.validate.
    body = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)

    # Soft delete: the row is kept (so conversation history/ordering stays intact)
    # but body/attachment are cleared and the API reports it as deleted rather
    # than exposing stale content — see services.delete_message.
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    attachment = models.FileField(upload_to="messaging/attachments/%Y/%m/", blank=True, null=True)
    attachment_original_name = models.CharField(max_length=255, blank=True)
    attachment_type = models.CharField(max_length=20, choices=AttachmentType.choices, blank=True)
    attachment_size = models.PositiveIntegerField(null=True, blank=True)

    # A teacher can attach a "course card" (see services.send_message /
    # SendMessageSerializer) when messaging a student about a specific
    # course — e.g. from the Enrollment & Scores "Student Dossier". Progress
    # is snapshotted at send time rather than looked up live, since it keeps
    # changing and the card should reflect the student's standing at the
    # moment the teacher reached out.
    course = models.ForeignKey(
        "courses.Course", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    course_progress_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )

    # When an admin replies inside an advisor–student thread they pick whether
    # the student should read the line as from the advisor or from Cool Nerdz
    # admin. The row's `sender` stays the advisor either way so both parties'
    # left/right layout keeps working; this field is what the UI labels.
    class SentAs(models.TextChoices):
        ADVISOR = "ADVISOR", "Advisor"
        ADMIN = "ADMIN", "Admin"

    sent_as = models.CharField(
        max_length=20, choices=SentAs.choices, blank=True, default=""
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["conversation", "-created_at"]),
            models.Index(fields=["conversation", "is_read"]),
        ]

    def __str__(self):
        return f"{self.sender} @ {self.created_at}: {self.body[:30]}"


class MessageReaction(BaseModel):
    """One reaction per user per message — picking a new emoji replaces the
    previous one rather than stacking, matching WhatsApp's reaction model."""

    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="message_reactions"
    )
    emoji = models.CharField(max_length=8)

    class Meta:
        unique_together = ("message", "user")

    def __str__(self):
        return f"{self.user} reacted {self.emoji} to message {self.message_id}"
