from rest_framework import serializers

from common.image import build_absolute_image_url
from users.presence import is_user_online

from .models import Conversation, Message
from .validators import validate_message_attachment


class ParticipantSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    role = serializers.CharField()
    is_advisor = serializers.BooleanField()
    # Same field admin Teachers/Students already show — ACTIVE / SUSPENDED /
    # DEACTIVATED. Kept for callers that need the admin status; the avatar
    # dot reads `is_online` (recent activity + active account).
    account_status = serializers.CharField()
    is_online = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    def get_avatar(self, instance):
        profile = getattr(instance, "profile", None)
        if profile is None:
            return None
        return build_absolute_image_url(self.context.get("request"), profile.avatar)

    def get_is_online(self, instance):
        return is_user_online(instance)


class ReactionSummarySerializer(serializers.Serializer):
    emoji = serializers.CharField()
    count = serializers.IntegerField()
    reacted_by_me = serializers.BooleanField()


class MessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.IntegerField(read_only=True)
    attachment = serializers.SerializerMethodField()
    reactions = serializers.SerializerMethodField()
    course = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            "id",
            "sender_id",
            "body",
            "sent_as",
            "is_read",
            "read_at",
            "created_at",
            "is_edited",
            "edited_at",
            "is_deleted",
            "attachment",
            "attachment_original_name",
            "attachment_type",
            "attachment_size",
            "course",
            "reactions",
        ]
        read_only_fields = fields

    def get_attachment(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.attachment)

    def get_course(self, obj):
        if obj.is_deleted or obj.course_id is None:
            return None
        return {
            "id": obj.course_id,
            "title": obj.course.title,
            "image": build_absolute_image_url(self.context.get("request"), obj.course.thumbnail),
            "progress_percentage": obj.course_progress_percentage,
        }

    def get_reactions(self, obj):
        request = self.context.get("request")
        current_user_id = request.user.id if request and request.user.is_authenticated else None

        summaries = {}
        for reaction in obj.reactions.all():
            summary = summaries.setdefault(
                reaction.emoji, {"emoji": reaction.emoji, "count": 0, "reacted_by_me": False}
            )
            summary["count"] += 1
            if reaction.user_id == current_user_id:
                summary["reacted_by_me"] = True

        return list(summaries.values())


class LastMessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Message
        fields = ["id", "sender_id", "body", "is_deleted", "attachment_type", "created_at"]
        read_only_fields = fields


class ConversationSerializer(serializers.ModelSerializer):
    other_participant = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "conversation_type",
            "other_participant",
            "last_message",
            "unread_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_other_participant(self, obj):
        request = self.context.get("request")
        other = obj.other_participant(request.user)
        return ParticipantSerializer(other, context=self.context).data

    def get_last_message(self, obj):
        last_message = obj.messages.order_by("-created_at").first()
        if last_message is None:
            return None
        return LastMessageSerializer(last_message, context=self.context).data

    def get_unread_count(self, obj):
        request = self.context.get("request")
        return obj.messages.filter(is_read=False).exclude(sender=request.user).count()


class StartConversationSerializer(serializers.Serializer):
    recipient_id = serializers.IntegerField()


class SendMessageSerializer(serializers.Serializer):
    body = serializers.CharField(required=False, allow_blank=True, default="")
    attachment = serializers.FileField(required=False, allow_null=True)
    # Attaches a "course card" to the message — see Message.course on the model.
    # Permission (sender must teach this course to this recipient) is checked
    # in the view, not here, since it needs the conversation/recipient.
    course_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_body(self, value):
        value = (value or "").strip()
        if len(value) > 5000:
            raise serializers.ValidationError("Message body cannot exceed 5000 characters.")
        return value

    def validate_attachment(self, value):
        if not value:
            return value
        # Raises on failure; the category it returns is recomputed where it's
        # actually needed (view/service), matching assignments' validator convention.
        validate_message_attachment(value)
        return value

    def validate(self, attrs):
        body = (attrs.get("body") or "").strip()
        attachment = attrs.get("attachment")
        course_id = attrs.get("course_id")
        if not body and not attachment and not course_id:
            raise serializers.ValidationError("Message must include text or an attachment.")
        return attrs


class AskAdvisorSerializer(serializers.Serializer):
    body = serializers.CharField()
    # Optional so the public FAQ entry point, which has no picker, keeps
    # working exactly as it did: no advisor named means auto-assign by load.
    advisor_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Please enter your question.")
        if len(value) > 5000:
            raise serializers.ValidationError("Message body cannot exceed 5000 characters.")
        return value


class EditMessageSerializer(serializers.Serializer):
    body = serializers.CharField()

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Message body cannot be empty.")
        if len(value) > 5000:
            raise serializers.ValidationError("Message body cannot exceed 5000 characters.")
        return value


class ReactionInputSerializer(serializers.Serializer):
    emoji = serializers.CharField(max_length=8)

    def validate_emoji(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Emoji is required.")
        return value
