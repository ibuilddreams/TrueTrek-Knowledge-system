from django.contrib import admin

from .models import Payment, PaymentItem


class PaymentItemInline(admin.TabularInline):
    model = PaymentItem
    extra = 0


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("reference", "kind", "status", "amount", "description", "created_at")
    list_filter = ("kind", "status")
    search_fields = ("reference", "description", "email", "customer_name")
    # A payment is a record of money moving; editing one here would make it a
    # worse record. Admin -> Payments in the portal is the screen for this.
    readonly_fields = [field.name for field in Payment._meta.fields]
    inlines = [PaymentItemInline]
