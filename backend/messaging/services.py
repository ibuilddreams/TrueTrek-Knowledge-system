from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models, transaction
from django.utils import timezone

from common.mail import send_branded_mail
from courses.models import CourseInstructor
from enrollments.models import Enrollment

from . import broadcasting
from .models import Conversation, Message, MessageReaction

UserModel = get_user_model()
Roles = UserModel.Roles


class MessagingPermissionError(Exception):
    pass


class MessageEditError(Exception):
    pass


class MessageDeleteError(Exception):
    pass


class NoAdvisorsAvailableError(Exception):
    pass


def get_eligible_recipients(user):
    """Users `user` is allowed to start a NEW conversation with.

    - Admin <-> any Teacher or Student.
    - Teacher <-> Admin, plus only Students enrolled in a course this Teacher instructs.
    - Student <-> Admin, plus only Teachers who instruct a course this Student is enrolled in.
    """
    if user.is_admin:
        return UserModel.objects.filter(role__in=[Roles.TEACHER, Roles.STUDENT]).exclude(pk=user.pk)

    if user.is_teacher:
        student_ids = Enrollment.objects.filter(
            course__instructors__instructor=user
        ).values_list("student_id", flat=True).distinct()
        return UserModel.objects.filter(
            models.Q(role=Roles.ADMIN) | models.Q(role=Roles.STUDENT, pk__in=student_ids)
        ).distinct()

    if user.is_student:
        teacher_ids = CourseInstructor.objects.filter(
            course__enrollments__student=user
        ).values_list("instructor_id", flat=True).distinct()
        return UserModel.objects.filter(
            models.Q(role=Roles.ADMIN) | models.Q(role=Roles.TEACHER, pk__in=teacher_ids)
        ).distinct()

    return UserModel.objects.none()


def can_message(sender, recipient):
    if sender.pk == recipient.pk:
        return False
    return get_eligible_recipients(sender).filter(pk=recipient.pk).exists()


def get_or_create_conversation(user_a, user_b, conversation_type=Conversation.ConversationType.DIRECT):
    lo, hi = sorted([user_a, user_b], key=lambda u: u.pk)
    conversation, _ = Conversation.objects.get_or_create(
        participant_one=lo, participant_two=hi, conversation_type=conversation_type
    )
    return conversation


def start_conversation(sender, recipient):
    if not can_message(sender, recipient):
        raise MessagingPermissionError("You are not allowed to message this user.")
    return get_or_create_conversation(sender, recipient)


def advisor_queryset():
    """Who counts as an advisor, defined once.

    An advisor is a teacher an admin flagged `is_advisor` whose account still
    works. `advisor.meetings.human_advisors` (the portal's picker) and
    `assign_advisor` below both read this, so the list a student chooses from
    and the list auto-assignment draws on can never disagree — and a
    suspended advisor disappears from both at the same moment.
    """
    return UserModel.objects.filter(
        role=Roles.TEACHER, is_advisor=True, account_status=UserModel.AccountStatus.ACTIVE
    )


def get_selectable_advisor(advisor_id):
    """One advisor a student is allowed to pick, or None.

    Never `UserModel.objects.get`: a teacher who is not flagged, or whose
    account was suspended, has to be indistinguishable from one who does not
    exist.
    """
    if advisor_id in (None, ""):
        return None
    return advisor_queryset().filter(pk=advisor_id).first()


def assign_advisor():
    """Pick the advisor-flagged, active teacher with the fewest open advisor
    conversations (simple load-balancing). Returns None if no advisor is
    available to take on a new student."""
    advisors = list(advisor_queryset())
    if not advisors:
        return None

    def open_advisor_conversation_count(advisor):
        return Conversation.objects.filter(
            models.Q(participant_one=advisor) | models.Q(participant_two=advisor),
            conversation_type=Conversation.ConversationType.ADVISOR,
        ).count()

    return min(advisors, key=open_advisor_conversation_count)


def get_advisor_conversation(student, advisor=None):
    """The student's existing advisor conversation, if any.

    With `advisor`, the thread with that specific person. Since the portal
    added an advisor picker a student may hold one thread per advisor —
    `Conversation`'s uniqueness is (participant_one, participant_two, type),
    so two advisors are two rows — and without `advisor` this still answers
    "their most recent advisor thread", which is what the older callers
    (the public FAQ entry point) mean by it.
    """
    conversations = Conversation.objects.filter(
        models.Q(participant_one=student) | models.Q(participant_two=student),
        conversation_type=Conversation.ConversationType.ADVISOR,
    )
    if advisor is not None:
        conversations = conversations.filter(
            models.Q(participant_one=advisor) | models.Q(participant_two=advisor)
        )
    return conversations.order_by("-last_message_at", "-created_at").first()


def start_advisor_conversation(student, advisor=None):
    """Get the student's existing advisor conversation, or start a new one.
    Bypasses can_message/get_eligible_recipients entirely — advisor contact
    doesn't require a prior course enrollment, unlike the regular messaging
    picker.

    `advisor` is the student's own choice from the portal's advisor picker.
    Passing none keeps the original behaviour — auto-assign the least loaded
    advisor — which is what the public FAQ entry point still wants, since a
    visitor there has not chosen anybody.
    """
    existing = get_advisor_conversation(student, advisor=advisor)
    if existing is not None:
        return existing

    if advisor is None:
        advisor = assign_advisor()
    if advisor is None:
        raise NoAdvisorsAvailableError("No advisors are currently available. Please try again later.")

    return get_or_create_conversation(
        student, advisor, conversation_type=Conversation.ConversationType.ADVISOR
    )


def notify_student_of_advisor_question(student, _question):
    """Confirmation mail after FAQ / portal "Contact Administrator" succeeds.

    Same receipt shape as `_confirm_submission_to_student` / advisor onboarding:
    subject, opening, portal link — nothing else. Copy matches the FAQ success
    modal so inbox and screen say the same thing. Sent on commit the way those
    receipts are mailed; `fail_silently` keeps a broken mailer from failing the
    ask itself. The question text stays on the portal thread only — receipt
    mails elsewhere do not echo the submitted body either.
    """
    email = (getattr(student, "email", "") or "").strip()
    if not email:
        return

    subject = "We've received your Cool Nerdz question"
    opening = (
        "Thank you for your question, we have received it and someone will "
        "get back to you within 24 hours. You'll find the reply in your "
        "Cool Nerdz Portal."
    )
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=[email],
            heading="Question received",
            paragraphs=[opening],
            action_url=f"{settings.FRONTEND_URL}/studentportal",
            action_label="Go to my portal",
            fail_silently=True,
        )
    )


def send_message(
    conversation,
    sender,
    body="",
    attachment=None,
    attachment_category=None,
    course=None,
    course_progress_percentage=None,
    sent_as="",
):
    message = Message.objects.create(
        conversation=conversation,
        sender=sender,
        body=body or "",
        attachment=attachment,
        attachment_original_name=attachment.name if attachment else "",
        attachment_type=attachment_category or "",
        attachment_size=attachment.size if attachment else None,
        course=course,
        course_progress_percentage=course_progress_percentage,
        sent_as=sent_as or "",
    )
    conversation.last_message_at = message.created_at
    conversation.save(update_fields=["last_message_at"])
    broadcasting.notify_new_message(message)
    return message


def edit_message(message, user, new_body):
    if message.sender_id != user.pk:
        raise MessageEditError("You can only edit your own messages.")
    if message.is_deleted:
        raise MessageEditError("A deleted message cannot be edited.")

    message.body = new_body
    message.is_edited = True
    message.edited_at = timezone.now()
    message.save(update_fields=["body", "is_edited", "edited_at"])
    broadcasting.notify_message_edited(message)
    return message


def delete_message(message, user):
    if message.sender_id != user.pk:
        raise MessageDeleteError("You can only delete your own messages.")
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
    broadcasting.notify_message_deleted(message)
    return message


def toggle_reaction(message, user, emoji):
    """Add/replace the user's reaction, or remove it if they re-pick the same
    emoji they already reacted with — matches WhatsApp's tap-to-toggle model."""
    existing = MessageReaction.objects.filter(message=message, user=user).first()

    if existing and existing.emoji == emoji:
        existing.delete()
    elif existing:
        existing.emoji = emoji
        existing.save(update_fields=["emoji"])
    else:
        MessageReaction.objects.create(message=message, user=user, emoji=emoji)

    broadcasting.notify_reaction_changed(message)
    return message


def mark_conversation_read(conversation, user):
    conversation.messages.filter(is_read=False).exclude(sender=user).update(
        is_read=True, read_at=timezone.now()
    )


def get_unread_counts(user):
    unread_messages = Message.objects.filter(
        conversation__in=Conversation.objects.filter(
            models.Q(participant_one=user) | models.Q(participant_two=user)
        ),
        is_read=False,
    ).exclude(sender=user)

    return {
        "unread_messages": unread_messages.count(),
        "unread_conversations": unread_messages.values("conversation_id").distinct().count(),
    }
