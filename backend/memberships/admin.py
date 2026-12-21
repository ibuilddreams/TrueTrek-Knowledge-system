from django.contrib import admin

from .models import Membership


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "plan",
        "interval",
        "status",
        "price_paid",
        "current_period_end",
    )
    list_filter = ("plan", "interval", "status")
    search_fields = ("user__email", "user__username")
    autocomplete_fields = ("user",)
