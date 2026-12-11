from rest_framework import serializers

from .models import LicensingBriefingRequest


class LicensingBriefingRequestSerializer(serializers.ModelSerializer):
    """What an admin reads back."""

    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = LicensingBriefingRequest
        fields = [
            "id",
            "name",
            "role",
            "school",
            "email",
            "student_count",
            "notes",
            "estimate_summary",
            "status",
            "status_display",
            "created_at",
        ]
        read_only_fields = fields


class LicensingBriefingRequestCreateSerializer(serializers.ModelSerializer):
    """The public form at the bottom of the For schools page.

    `status` is not writable: an enquiry arrives NEW and an admin moves it,
    which is the same rule `products.ProductOrder` follows about the status of
    an order a visitor placed.
    """

    class Meta:
        model = LicensingBriefingRequest
        fields = [
            "name",
            "role",
            "school",
            "email",
            "student_count",
            "notes",
            "estimate_summary",
        ]
        extra_kwargs = {
            "role": {"required": False, "allow_blank": True},
            "student_count": {"required": False, "allow_null": True},
            "notes": {"required": False, "allow_blank": True},
            "estimate_summary": {"required": False, "allow_blank": True},
        }

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Tell us your name.")
        return value

    def validate_school(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Tell us which school or academy.")
        return value

    def to_representation(self, instance):
        return LicensingBriefingRequestSerializer(instance, context=self.context).data
