from django.contrib import admin

from .models import TeamEnquiry


@admin.register(TeamEnquiry)
class TeamEnquiryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "track", "focus", "email", "status", "created_at")
    list_filter = ("track", "status")
    search_fields = ("name", "email", "focus", "location")
    # Everything the visitor sent is a record of what they sent, so only the
    # status somebody is working through is editable here — the rule
    # `partnerships.LicensingBriefingRequestAdmin` follows.
    readonly_fields = (
        "track",
        "name",
        "email",
        "focus",
        "location",
        "years_of_experience",
        "linkedin_url",
        "social_links",
        "feedback",
        "created_at",
        "updated_at",
    )
