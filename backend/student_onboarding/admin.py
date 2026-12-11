from django.contrib import admin

from .models import StudentDocument, StudentGuardian, StudentOnboarding


class StudentGuardianInline(admin.TabularInline):
    model = StudentGuardian
    extra = 0
    fields = (
        "full_name",
        "relationship",
        "email",
        "phone_number",
        "lives_with_student",
        "is_primary",
        "identity_confirmed",
        "id_document",
        "verification_comment",
    )
    # A moment, not a setting — stamped when the adult ticks the box.
    readonly_fields = ("identity_confirmed_at",)


class StudentDocumentInline(admin.TabularInline):
    model = StudentDocument
    extra = 0
    readonly_fields = ("original_name", "file_size", "created_at")


@admin.register(StudentOnboarding)
class StudentOnboardingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "grade_level",
        "interest_pathway",
        "status",
        "step",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
    )
    list_filter = (
        "status",
        "step",
        "school_type",
        "grade_level",
        "weekly_commitment",
        "guardian_consent_accepted",
        "identity_declaration_accepted",
        "conduct_declaration_accepted",
    )
    search_fields = (
        "user__email",
        "user__name",
        "user__username",
        "school_name",
        "interest_pathway",
        "guardians__full_name",
        "guardians__email",
    )
    # The verification code is evidence rather than a setting: it is what the
    # applicant read out on camera, so editing it here would break the one
    # thing tying their recording to this application. The three declaration
    # stamps are read-only for the same reason — they record a moment.
    readonly_fields = (
        "created_at",
        "updated_at",
        "submitted_at",
        "reviewed_at",
        "verification_code",
        "identity_declaration_accepted_at",
        "conduct_declaration_accepted_at",
        "guardian_consent_accepted_at",
    )
    inlines = [StudentGuardianInline, StudentDocumentInline]


@admin.register(StudentGuardian)
class StudentGuardianAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "display_name",
        "relationship",
        "email",
        "is_primary",
        "identity_confirmed",
        "onboarding",
    )
    list_filter = (
        "relationship",
        "is_primary",
        "lives_with_student",
        "identity_confirmed",
    )
    search_fields = ("full_name", "email", "onboarding__user__email")
    readonly_fields = (
        "created_at",
        "updated_at",
        "identity_confirmed_at",
        "id_document_name",
        "id_document_size",
    )


@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "document_type", "institution", "year_awarded", "onboarding")
    list_filter = ("document_type",)
    search_fields = ("title", "institution", "onboarding__user__email")
    readonly_fields = ("created_at", "updated_at", "original_name", "file_size")
