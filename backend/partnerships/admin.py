from django.contrib import admin

from .models import LicensingBriefingRequest


@admin.register(LicensingBriefingRequest)
class LicensingBriefingRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "school", "name", "email", "student_count", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("school", "name", "email", "role")
    # Everything the visitor sent is a record of what they sent, so only the
    # status an admin is working through is editable here.
    readonly_fields = (
        "name",
        "role",
        "school",
        "email",
        "student_count",
        "notes",
        "estimate_summary",
        "created_at",
        "updated_at",
    )
