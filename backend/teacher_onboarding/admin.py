from django.contrib import admin

from .models import TeacherCredential, TeacherOnboarding, TeachingPlatform


class TeachingPlatformInline(admin.TabularInline):
    model = TeachingPlatform
    extra = 0
    fields = ("platform", "organization", "profile_url", "role", "learners_taught", "is_current")


class TeacherCredentialInline(admin.TabularInline):
    model = TeacherCredential
    extra = 0
    readonly_fields = ("original_name", "file_size", "created_at")


@admin.register(TeacherOnboarding)
class TeacherOnboardingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "step", "submitted_at", "reviewed_by", "reviewed_at")
    list_filter = ("status", "step", "highest_qualification", "identity_declaration_accepted")
    search_fields = ("user__email", "user__name", "user__username", "headline")
    # The verification code is evidence rather than a setting: it is what the
    # applicant read out on camera, so editing it here would break the one
    # thing tying their recording to this application.
    readonly_fields = (
        "created_at",
        "updated_at",
        "submitted_at",
        "reviewed_at",
        "verification_code",
        "identity_declaration_accepted_at",
    )
    inlines = [TeachingPlatformInline, TeacherCredentialInline]


@admin.register(TeachingPlatform)
class TeachingPlatformAdmin(admin.ModelAdmin):
    list_display = ("id", "display_name", "platform", "is_current", "profile_url", "onboarding")
    list_filter = ("platform", "is_current")
    search_fields = ("organization", "profile_url", "onboarding__user__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(TeacherCredential)
class TeacherCredentialAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "credential_type", "institution", "year_awarded", "onboarding")
    list_filter = ("credential_type",)
    search_fields = ("title", "institution", "onboarding__user__email")
    readonly_fields = ("created_at", "updated_at", "original_name", "file_size")
