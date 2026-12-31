from django.contrib import admin

from .models import (
    ExamIntegrityEvent,
    ExamIntegrityPolicy,
    ExamProctoringConsent,
    ExamRecordingSegment,
    ExamSession,
)


@admin.register(ExamIntegrityPolicy)
class ExamIntegrityPolicyAdmin(admin.ModelAdmin):
    list_display = ("quiz", "is_enabled", "require_screen_recording", "warning_threshold")
    list_filter = ("is_enabled", "require_screen_recording")


@admin.register(ExamProctoringConsent)
class ExamProctoringConsentAdmin(admin.ModelAdmin):
    list_display = ("student", "student_accepted_at", "guardian_email", "guardian_accepted_at")
    search_fields = ("student__email", "guardian_email")


@admin.register(ExamSession)
class ExamSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "quiz", "status", "recording_status", "violation_count")
    list_filter = ("status", "recording_status")
    # Read-only on purpose: this is the evidence behind a mark, and an
    # editable log is not a log. See `ExamIntegrityEvent`'s docstring.
    readonly_fields = ("violation_count", "policy_snapshot")


@admin.register(ExamIntegrityEvent)
class ExamIntegrityEventAdmin(admin.ModelAdmin):
    list_display = ("session", "event_type", "severity", "created_at")
    list_filter = ("event_type", "severity")


@admin.register(ExamRecordingSegment)
class ExamRecordingSegmentAdmin(admin.ModelAdmin):
    list_display = ("session", "index", "size_bytes", "duration_seconds", "created_at")
