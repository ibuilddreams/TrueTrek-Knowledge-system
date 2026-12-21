from rest_framework import serializers

from .catalog import PLAN_CATALOG, serialize_catalog
from .models import Membership


class MembershipCheckoutSerializer(serializers.Serializer):
    plan = serializers.ChoiceField(choices=Membership.Plan.choices)
    interval = serializers.ChoiceField(choices=Membership.Interval.choices)
    sponsor_code = serializers.CharField(required=False, allow_blank=True)


class MembershipSerializer(serializers.ModelSerializer):
    plan_name = serializers.SerializerMethodField()
    is_current = serializers.BooleanField(read_only=True)
    pathway_ids = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = [
            "id",
            "plan",
            "plan_name",
            "interval",
            "status",
            "price_paid",
            "started_at",
            "current_period_end",
            "cancelled_at",
            "paused_at",
            "is_current",
            "pathway_ids",
        ]
        read_only_fields = fields

    def get_plan_name(self, obj):
        return PLAN_CATALOG.get(obj.plan, {}).get("name", obj.plan)

    def get_pathway_ids(self, obj):
        if not obj.is_current:
            return []
        from .services import pathways_for_plan

        return list(pathways_for_plan(obj.plan).values_list("id", flat=True))


class MembershipCatalogSerializer(serializers.Serializer):
    def to_representation(self, instance):
        return serialize_catalog()
