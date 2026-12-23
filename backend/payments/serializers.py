"""What crosses the wire.

Note what the buyer-facing serializers **do not** carry: no Stripe session id,
no payment intent, no customer id. A session id is a handle on a live checkout
and a payment intent is a handle on a charge — neither is a secret exactly, and
neither is any use to the screen that polls this, so they stay on the admin
serializer where somebody is actually going to paste one into the Stripe
dashboard. It is the rule `live_sessions` keeps for a meeting URL and
`class_sessions` for a channel name.
"""

from rest_framework import serializers

from products.models import ProductOrder

from .models import Payment, PaymentItem


class CheckoutSerializer(serializers.Serializer):
    """What to buy. Never what it costs — see `payments/quotes.py`."""

    kind = serializers.ChoiceField(choices=Payment.Kind.choices)

    course_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, allow_empty=False
    )
    referral_code = serializers.CharField(required=False, allow_blank=True)

    pathway_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, allow_empty=False
    )
    voucher_code = serializers.CharField(required=False, allow_blank=True)

    plan = serializers.CharField(required=False)
    interval = serializers.CharField(required=False)
    sponsor_code = serializers.CharField(required=False, allow_blank=True)

    order_id = serializers.IntegerField(required=False, min_value=1)

    #: Which fields each kind cannot do without. Checked here rather than in
    #: the quote builders so a missing field reads as the form error it is,
    #: not as "that is not available for purchase".
    REQUIRED_BY_KIND = {
        Payment.Kind.COURSE: ["course_ids"],
        Payment.Kind.PATHWAY: ["pathway_ids"],
        Payment.Kind.MEMBERSHIP: ["plan", "interval"],
        Payment.Kind.PRODUCT_ORDER: ["order_id"],
    }

    def validate(self, attrs):
        missing = [
            field
            for field in self.REQUIRED_BY_KIND[attrs["kind"]]
            if attrs.get(field) in (None, "", [])
        ]
        if missing:
            raise serializers.ValidationError(
                {field: "This field is required for this purchase." for field in missing}
            )
        if attrs["kind"] == Payment.Kind.COURSE:
            attrs["course_ids"] = list(dict.fromkeys(attrs["course_ids"]))
        if attrs["kind"] == Payment.Kind.PATHWAY:
            attrs["pathway_ids"] = list(dict.fromkeys(attrs["pathway_ids"]))
        return attrs


class PaymentItemSerializer(serializers.ModelSerializer):
    """One line, with the picture of the thing it was.

    `image_url` and `reference_slug` come from `payments.assets`, through the
    `item_assets` context a view fills in — never from a lookup here, which on
    a page of ten purchases would be ten extra queries to draw ten thumbnails.
    A view that forgets the context simply serves lines without pictures,
    which is what every screen already falls back to for a membership.
    """

    image_url = serializers.SerializerMethodField()
    reference_slug = serializers.SerializerMethodField()

    class Meta:
        model = PaymentItem
        fields = [
            "id",
            "label",
            "reference_type",
            "reference_id",
            "reference_slug",
            "image_url",
            "quantity",
            "unit_amount",
            "line_total",
        ]

    def _asset(self, item):
        if not item.reference_type or not item.reference_id:
            return {}
        assets = self.context.get("item_assets") or {}
        return assets.get((item.reference_type, item.reference_id)) or {}

    def get_image_url(self, item):
        return self._asset(item).get("image_url")

    def get_reference_slug(self, item):
        return self._asset(item).get("slug")


class PaymentStatusSerializer(serializers.ModelSerializer):
    """What the return page polls.

    `is_working` is the single thing that screen branches on, and it is true
    for exactly as long as the buyer should keep waiting: the money has not
    settled yet, or it has and what they bought is still being handed over.
    """

    items = PaymentItemSerializer(many=True, read_only=True)
    is_fulfilled = serializers.BooleanField(read_only=True)
    is_working = serializers.SerializerMethodField()
    #: The buyer's own sentence for a payment that did not complete. Stripe's
    #: wording is never shown — it can name our account or an internal id.
    buyer_message = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "reference",
            "kind",
            "status",
            "description",
            "currency",
            "amount",
            "amount_received",
            "receipt_url",
            "card_brand",
            "card_last4",
            "paid_at",
            "fulfilled_at",
            "is_fulfilled",
            "is_working",
            "buyer_message",
            "fulfillment_result",
            "items",
            "created_at",
        ]

    def get_is_working(self, payment):
        if payment.status == Payment.Status.PENDING:
            return True
        return payment.status == Payment.Status.PAID and payment.fulfilled_at is None

    def get_buyer_message(self, payment):
        if payment.status == Payment.Status.CANCELLED:
            return "The payment was cancelled, so nothing has been charged."
        if payment.status == Payment.Status.FAILED:
            return "The payment did not go through, so nothing has been charged."
        if payment.status == Payment.Status.REFUNDED:
            return "This payment has been refunded."
        if payment.status == Payment.Status.PAID and payment.fulfillment_error:
            # Honest, and deliberately not the raw reason: the buyer cannot
            # act on "course 412 is unpublished", and somebody is already
            # being told the detail (`services._notify_admins_of_failure`).
            return (
                "Your payment went through, but we could not finish setting this up. "
                "Our team has been notified and will sort it out — "
                f"quote reference {payment.reference}."
            )
        return ""


class MyPaymentSerializer(PaymentStatusSerializer):
    """One row of the student's own purchase history.

    `PaymentStatusSerializer` with the parcel attached. It inherits rather than
    restates for the reason that matters here: the buyer-facing fields — and,
    more to the point, the buyer-facing *omissions* — are decided in one place,
    so a Stripe session id can never reach a student's screen because somebody
    added a field to a second serializer.

    The one thing it adds is `order`: a merch purchase and the parcel it paid
    for are two different questions ("was I charged" / "where is it"), and a
    student looking at a purchase is usually asking the second. The order's
    status is read live rather than from `fulfillment_result`, which is a
    snapshot of the moment the payment landed and would still say PAID a week
    after the thing was delivered.
    """

    order = serializers.SerializerMethodField()

    class Meta(PaymentStatusSerializer.Meta):
        fields = [*PaymentStatusSerializer.Meta.fields, "order"]

    def get_order(self, payment):
        if payment.kind != Payment.Kind.PRODUCT_ORDER:
            return None
        order_id = payment.payload.get("order_id")
        if order_id is None:
            return None

        # The list view resolves a whole page's orders in one query and hands
        # them over as `orders_by_id`. The two cases below are deliberately
        # told apart: a map that is *present* and lacks this id means the
        # order is gone, while no map at all means nobody prefetched — and
        # answering null there would be a silently wrong answer, which is a
        # worse failure than the extra query this does instead.
        prefetched = self.context.get("orders_by_id")
        if prefetched is not None:
            order = prefetched.get(order_id)
        else:
            order = ProductOrder.objects.filter(pk=order_id).first()
        if order is None:
            return None
        return {
            "id": order.id,
            "reference": order.reference,
            "status": order.status,
            "status_display": order.get_status_display(),
            "item_count": order.item_count,
            "total": str(order.total),
            "updated_at": order.updated_at,
        }


class AdminPaymentSerializer(serializers.ModelSerializer):
    """One row of Admin -> Payments.

    Buyer details are flattened onto the row because it backs a table, the
    shape `quests.AdminQuestSubmissionsView` established.
    """

    items = PaymentItemSerializer(many=True, read_only=True)
    buyer_id = serializers.IntegerField(source="user_id", read_only=True)
    buyer_name = serializers.SerializerMethodField()
    buyer_email = serializers.SerializerMethodField()
    buyer_role = serializers.SerializerMethodField()
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)
    needs_attention = serializers.BooleanField(read_only=True)
    is_fulfilled = serializers.BooleanField(read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "reference",
            "kind",
            "kind_display",
            "status",
            "description",
            "currency",
            "amount",
            "amount_received",
            "buyer_id",
            "buyer_name",
            "buyer_email",
            "buyer_role",
            "customer_name",
            "email",
            "card_brand",
            "card_last4",
            "receipt_url",
            "stripe_session_id",
            "stripe_payment_intent_id",
            "paid_at",
            "fulfilled_at",
            "is_fulfilled",
            "needs_attention",
            "fulfillment_error",
            "fulfillment_result",
            "failure_message",
            "payload",
            "items",
            "created_at",
        ]

    def get_buyer_name(self, payment):
        # The snapshot leads, because it is what was true at the till; the
        # account is the fallback for a payment taken before a name was given.
        return payment.customer_name or (payment.user.name if payment.user else "")

    def get_buyer_email(self, payment):
        return payment.email or (payment.user.email if payment.user else "")

    def get_buyer_role(self, payment):
        return payment.user.role if payment.user else ""
