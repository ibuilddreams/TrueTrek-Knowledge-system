from django.contrib import admin

from .models import (
    Pathway,
    PathwayBundleRule,
    PathwayCourse,
    PathwayEnrollment,
    PathwayTier,
)


class PathwayTierInline(admin.TabularInline):
    model = PathwayTier
    extra = 1
    fields = ("name", "focus_area", "order")


class PathwayCourseInline(admin.TabularInline):
    model = PathwayCourse
    extra = 1
    fields = ("course", "tier", "order")
    autocomplete_fields = ("course",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Only this pathway's own bands are offerable — the dropdown would
        otherwise list every tier in the catalog and let an admin file a
        course under another pathway's band, which `PathwayCourse.clean`
        would then refuse with no hint why."""
        if db_field.name == "tier":
            pathway_id = request.resolver_match.kwargs.get("object_id")
            kwargs["queryset"] = (
                PathwayTier.objects.filter(pathway_id=pathway_id)
                if pathway_id
                else PathwayTier.objects.none()
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Pathway)
class PathwayAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "base_price", "is_custom", "created_by", "created_at")
    list_filter = ("status", "is_custom", "audiences")
    filter_horizontal = ("audiences",)
    search_fields = ("name",)
    inlines = (PathwayTierInline, PathwayCourseInline)


@admin.register(PathwayBundleRule)
class PathwayBundleRuleAdmin(admin.ModelAdmin):
    list_display = ("pathway_count", "discount_percent")


@admin.register(PathwayEnrollment)
class PathwayEnrollmentAdmin(admin.ModelAdmin):
    list_display = ("user", "pathway", "status", "price_paid", "enrolled_at")
    list_filter = ("status",)
    search_fields = ("user__email", "pathway__name")
    autocomplete_fields = ("user", "pathway")


@admin.register(PathwayTier)
class PathwayTierAdmin(admin.ModelAdmin):
    list_display = ("name", "pathway", "focus_area", "order")
    list_filter = ("pathway",)
    search_fields = ("name", "focus_area", "pathway__name")
