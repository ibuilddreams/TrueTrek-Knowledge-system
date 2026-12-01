from rest_framework import serializers

from common.image import build_absolute_image_url
from messaging.validators import validate_message_attachment

from .models import RoomMessage
from .services import count_room_participants, get_last_room_message


class RoomSenderSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    role = serializers.CharField()
    avatar = serializers.SerializerMethodField()

    def get_avatar(self, instance):
        profile = getattr(instance, "profile", None)
        if profile is None:
            return None
        return build_absolute_image_url(self.context.get("request"), profile.avatar)


class RoomMessageSerializer(serializers.ModelSerializer):
    sender = RoomSenderSerializer(read_only=True)
    attachment = serializers.SerializerMethodField()
    # Which room this message is in. `course_id`/`pathway_id` are kept beside
    # it because exactly one of them is set and clients written before pathway
    # rooms existed read `course_id`.
    scope = serializers.CharField(read_only=True)

    class Meta:
        model = RoomMessage
        fields = [
            "id",
            "scope",
            "course_id",
            "pathway_id",
            "sender",
            "body",
            "created_at",
            "is_edited",
            "edited_at",
            "is_deleted",
            "attachment",
            "attachment_original_name",
            "attachment_type",
            "attachment_size",
        ]
        read_only_fields = fields

    def get_attachment(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.attachment)


class LastRoomMessageSerializer(serializers.ModelSerializer):
    sender_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = RoomMessage
        fields = ["id", "sender_id", "body", "is_deleted", "attachment_type", "created_at"]
        read_only_fields = fields


class RoomSerializer(serializers.Serializer):
    """A `warroom.rooms.Room` — a course or a bought pathway, presented as a
    chat room. There is no Room model (see warroom.models.RoomMessage).

    `key` rather than `id` is a room's identity to anybody holding both kinds
    at once: a course and a pathway can share a primary key.
    """

    id = serializers.IntegerField(read_only=True)
    key = serializers.CharField(read_only=True)
    scope = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    thumbnail = serializers.SerializerMethodField()
    participant_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    def get_thumbnail(self, room):
        return build_absolute_image_url(self.context.get("request"), room.thumbnail)

    def get_participant_count(self, room):
        return count_room_participants(room)

    def get_last_message(self, room):
        last_message = get_last_room_message(room)
        if last_message is None:
            return None
        return LastRoomMessageSerializer(last_message, context=self.context).data


class SendRoomMessageSerializer(serializers.Serializer):
    body = serializers.CharField(required=False, allow_blank=True, default="")
    attachment = serializers.FileField(required=False, allow_null=True)

    def validate_body(self, value):
        value = (value or "").strip()
        if len(value) > 5000:
            raise serializers.ValidationError("Message body cannot exceed 5000 characters.")
        return value

    def validate_attachment(self, value):
        if not value:
            return value
        # Raises on failure; the category it returns is recomputed where it's
        # actually needed (the view) — reuses messaging's validator directly.
        validate_message_attachment(value)
        return value

    def validate(self, attrs):
        body = (attrs.get("body") or "").strip()
        attachment = attrs.get("attachment")
        if not body and not attachment:
            raise serializers.ValidationError("Message must include text or an attachment.")
        return attrs


class EditRoomMessageSerializer(serializers.Serializer):
    body = serializers.CharField()

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Message body cannot be empty.")
        if len(value) > 5000:
            raise serializers.ValidationError("Message body cannot exceed 5000 characters.")
        return value
