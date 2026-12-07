from django.contrib import admin

from .models import AdvisorCredential, AdvisorOnboarding, AdvisorPractice


class AdvisorPracticeInline(admin.TabularInline):
    model = AdvisorPractice
    extra = 0
    fields = (
        "practice_type",
        "organization",
        "role",
        "profile_url",
        "registration_number",
        "regulator",
        "is_current",
    )


class AdvisorCredentialInline(admin.TabularInline):
    model = AdvisorCredential
    extra = 0
    readonly_fields = ("original_name", "file_size", "created_at")


@admin.register(AdvisorOnboarding)
class AdvisorOnboardingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "advisory_category",
        "status",
        "step",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
    )
    list_filter = (
        "status",
        "step",
        "advisory_category",
        "availability",
        "identity_declaration_accepted",
        "safeguarding_declaration_accepted",
    )
    search_fields = (
        "user__email",
        "user__name",
        "user__username",
        "headline",
        "current_organization",
    )
    # The verification code is evidence rather than a setting: it is what the
    # applicant read out on camera, so editing it here would break the one
    # thing tying their recording to this application. The two declaration
    # stamps are read-only for the same reason — they record a moment.
    readonly_fields = (
        "created_at",
        "updated_at",
        "submitted_at",
        "reviewed_at",
        "verification_code",
        "identity_declaration_accepted_at",
        "safeguarding_declaration_accepted_at",
    )
    inlines = [AdvisorPracticeInline, AdvisorCredentialInline]


@admin.register(AdvisorPractice)
class AdvisorPracticeAdmin(admin.ModelAdmin):
    list_display = ("id", "display_name", "role", "practice_type", "is_current", "onboarding")
    list_filter = ("practice_type", "is_current")
    search_fields = ("organization", "role", "profile_url", "onboarding__user__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(AdvisorCredential)
class AdvisorCredentialAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "credential_type", "institution", "year_awarded", "onboarding")
    list_filter = ("credential_type",)
    search_fields = ("title", "institution", "onboarding__user__email")
    readonly_fields = ("created_at", "updated_at", "original_name", "file_size")
