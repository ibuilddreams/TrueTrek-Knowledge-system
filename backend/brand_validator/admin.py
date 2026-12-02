from django.contrib import admin

from .models import BrandKit, MediaKitReview, SponsorMatchRun


@admin.register(MediaKitReview)
class MediaKitReviewAdmin(admin.ModelAdmin):
    list_display = ("student", "original_name", "status", "overall_score", "created_at")
    list_filter = ("status",)
    search_fields = ("student__email", "original_name")
    readonly_fields = ("created_at", "updated_at", "started_at", "completed_at")


@admin.register(BrandKit)
class BrandKitAdmin(admin.ModelAdmin):
    list_display = ("student", "athlete_name", "status", "intro_status", "created_at")
    list_filter = ("status", "intro_status")
    search_fields = ("student__email", "athlete_name")
    readonly_fields = ("created_at", "updated_at", "started_at", "completed_at", "shared_at")


@admin.register(SponsorMatchRun)
class SponsorMatchRunAdmin(admin.ModelAdmin):
    list_display = ("brand_kit", "status", "created_at")
    list_filter = ("status",)
    readonly_fields = ("created_at", "updated_at", "started_at", "completed_at")
