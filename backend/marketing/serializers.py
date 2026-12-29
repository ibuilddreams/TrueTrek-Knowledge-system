from rest_framework import serializers

from memberships.models import Membership

from .models import SeasonalSprint, SponsorCode


class SponsorCodeWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SponsorCode
        fields = [
            "id",
            "code",
            "label",
            "seat",
            "plan",
            "interval",
            "discount_percent",
            "max_redemptions",
            "expires_at",
            "is_active",
        ]
        read_only_fields = ["id"]
        extra_kwargs = {"seat": {"required": False, "allow_blank": True}, "plan": {"required": False}}

    def validate_code(self, value):
        code = (value or "").strip().upper()
        if not code:
            raise serializers.ValidationError("Enter a sponsor code.")
        queryset = SponsorCode.objects.filter(code=code)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("That sponsor code already exists.")
        return code

    def validate_discount_percent(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError("Discount percent must be between 0 and 100.")
        return value

    def validate_plan(self, value):
        if value not in Membership.Plan.values:
            raise serializers.ValidationError("Choose Personal or Team Access.")
        return value

    def validate(self, attrs):
        seat = attrs.get("seat") or ""
        if seat == SponsorCode.Seat.GOLD:
            attrs["plan"] = Membership.Plan.PERSONAL
        elif seat == SponsorCode.Seat.LEGACY:
            attrs["plan"] = Membership.Plan.ALL_ACCESS
        return attrs


class SponsorCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SponsorCode
        fields = [
            "id",
            "code",
            "label",
            "seat",
            "plan",
            "interval",
            "discount_percent",
            "max_redemptions",
            "redemption_count",
            "expires_at",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields


class SeasonalSprintSerializer(serializers.ModelSerializer):
    class Meta:
        model = SeasonalSprint
        fields = [
            "id",
            "name",
            "season",
            "bundle",
            "starts_at",
            "ends_at",
            "is_active",
            "live_session_id",
        ]
        read_only_fields = ["id", "live_session_id"]
        extra_kwargs = {"ends_at": {"required": False}}

    def validate(self, attrs):
        starts = attrs.get("starts_at")
        if starts and not attrs.get("ends_at"):
            from datetime import timedelta

            attrs["ends_at"] = starts + timedelta(days=30)
        return attrs
