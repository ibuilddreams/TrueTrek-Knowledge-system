from django.contrib import admin

from .models import (
    AccountCredit,
    MarketingSetting,
    MilestoneSms,
    PathwayCompletionVoucher,
    PathwayCredential,
    ReferralAttribution,
    ReferralCode,
    SeasonalSprint,
    SponsorCode,
    SponsorRedemption,
)


@admin.register(MarketingSetting)
class MarketingSettingAdmin(admin.ModelAdmin):
    list_display = (
        "completion_threshold",
        "completion_voucher_percent",
        "referral_course_pass_amount",
        "referrer_credit_amount",
        "reactivation_after_days",
    )


@admin.register(SponsorCode)
class SponsorCodeAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "seat",
        "plan",
        "interval",
        "discount_percent",
        "redemption_count",
        "max_redemptions",
        "is_active",
    )
    list_filter = ("plan", "is_active")
    search_fields = ("code", "label")


@admin.register(ReferralCode)
class ReferralCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "user")
    search_fields = ("code", "user__email")


@admin.register(ReferralAttribution)
class ReferralAttributionAdmin(admin.ModelAdmin):
    list_display = ("referred", "referrer", "code", "converted_at", "course_pass_redeemed_at")


@admin.register(PathwayCompletionVoucher)
class PathwayCompletionVoucherAdmin(admin.ModelAdmin):
    list_display = ("code", "user", "source_pathway", "target_pathway", "redeemed_at")


@admin.register(AccountCredit)
class AccountCreditAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "remaining", "reason")


@admin.register(SponsorRedemption)
class SponsorRedemptionAdmin(admin.ModelAdmin):
    list_display = ("sponsor_code", "user", "price_paid", "created_at")


@admin.register(PathwayCredential)
class PathwayCredentialAdmin(admin.ModelAdmin):
    list_display = ("code", "user", "pathway", "completion_percent", "issued_at")


@admin.register(MilestoneSms)
class MilestoneSmsAdmin(admin.ModelAdmin):
    list_display = ("user", "pathway", "milestone", "phone_number")


@admin.register(SeasonalSprint)
class SeasonalSprintAdmin(admin.ModelAdmin):
    list_display = ("name", "season", "bundle", "starts_at", "ends_at", "is_active")
