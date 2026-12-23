"""The payment endpoints.

Five buyer-facing (start a checkout, read one back, confirm one, list your
own, and the webhook) and three for the admin ledger. The split that matters is the one
between *who may start what*: a course, a bundle and a membership are bought by
an approved student and nobody else, while merchandise is sold to visitors with
no account at all — so the permission is decided per `kind` inside the view
rather than by one class over the whole endpoint, and it is exactly the rule
each of the four already had on its own checkout.
"""

import logging

from django.db.models import Count, Q, Sum
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.pagination import Pagination
from common.response import error_response, success_response
from products.models import ProductOrder
from student_onboarding.services import can_learn
from users.authentication import LastSeenJWTAuthentication
from users.permissions import IsAdmin
from users.views import PUBLIC_AUTH_AUTHENTICATION_CLASSES

from . import services, stripe_gateway
from .assets import item_assets_for
from .models import Payment
from .serializers import (
    AdminPaymentSerializer,
    CheckoutSerializer,
    MyPaymentSerializer,
    PaymentStatusSerializer,
)

logger = logging.getLogger(__name__)


def _asset(assets, item):
    """The picture and slug for one line, or nothing."""
    return assets.get((item.reference_type, item.reference_id)) or {}

#: Which kinds need a signed-in, approved student. Merchandise is the one that
#: does not: requiring an account to buy a mug would turn a sale into a signup.
STUDENT_ONLY_KINDS = {
    Payment.Kind.COURSE,
    Payment.Kind.PATHWAY,
    Payment.Kind.MEMBERSHIP,
}

APPROVAL_MESSAGE = (
    "Your application is still being reviewed. "
    "You'll be able to buy this as soon as it has been approved."
)

#: Bearer tokens only — the project default's `SessionAuthentication` is
#: dropped from the two endpoints a *guest* POSTs to.
#:
#: These are `AllowAny` writes, so a browser that also holds a Django
#: `sessionid` (a developer signed into /admin/ is the usual case, and
#: `apiClient` sends cookies cross-origin) would be authenticated as that
#: session and have CSRF enforced on it — which fails, because the SPA is
#: on another origin and carries no CSRF token. It is the same trap
#: `users/views.py::PUBLIC_AUTH_AUTHENTICATION_CLASSES` documents, and the
#: fix is narrower here only because these two still need to know who the
#: buyer is: a course, a pathway and a membership are bought by a signed-in
#: student, so the Bearer half has to stay.
BUYER_AUTHENTICATION_CLASSES = [LastSeenJWTAuthentication]


class PaymentCheckoutView(APIView):
    """Start a payment and say where to send the browser."""

    permission_classes = [AllowAny]
    authentication_classes = BUYER_AUTHENTICATION_CLASSES
    throttle_scope = "payment-checkout"

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        kind = data["kind"]

        if kind in STUDENT_ONLY_KINDS:
            user = request.user
            if not (user and user.is_authenticated and user.is_student):
                return error_response(
                    message="Sign in with a student account to buy this.",
                    status_code=403,
                )
            if not can_learn(user):
                return error_response(message=APPROVAL_MESSAGE, status_code=403)

        try:
            payment, checkout = services.start_checkout(
                user=request.user,
                kind=kind,
                data=data,
                # Only so the thumbnails Stripe prints beside each line are
                # absolute URLs its own servers can fetch.
                request=request,
            )
        except services.PaymentError as exc:
            # 503 when the gateway itself is missing, because that is a server
            # state the buyer can do nothing about; 400 for everything else,
            # which is a basket they can change.
            status_code = 503 if not stripe_gateway.is_configured() else 400
            return error_response(message=str(exc), status_code=status_code)

        # The pictures the buyer's own screens draw these lines with,
        # resolved the same way the Purchases screen resolves them — one
        # query per kind, never one per line. See `payments/assets.py`.
        assets = item_assets_for([payment], request)

        return success_response(
            {
                "reference": payment.reference,
                "kind": payment.kind,
                # Where the browser goes next: the Stripe-hosted page for
                # this session, or — when there was nothing to pay — our own
                # return page, since no card is needed.
                "redirect_url": checkout.get("redirect_url"),
                "amount": str(payment.amount),
                "currency": payment.currency,
                "description": payment.description,
                # What was bought, so a caller can show it without rebuilding
                # the summary from whatever happened to be on screen. Stripe's
                # page prints its own copy of this from the session's line
                # items; these are the figures this server actually recorded.
                "items": [
                    {
                        "label": item.label,
                        "quantity": item.quantity,
                        "line_total": str(item.line_total),
                        "reference_type": item.reference_type,
                        # Spelled `reference_slug`, as `PaymentItemSerializer`
                        # spells it, so `PurchaseThumbnail` reads a line from
                        # here and a line from the Purchases screen without
                        # either side converting.
                        "image_url": _asset(assets, item).get("image_url"),
                        "reference_slug": _asset(assets, item).get("slug"),
                    }
                    for item in payment.items.all()
                ],
                "already_settled": payment.status == Payment.Status.PAID,
            },
            message="Checkout started",
            status_code=201,
        )


class PaymentDetailView(APIView):
    """Read one payment back, by its reference.

    `AllowAny` with an owner check rather than `IsAuthenticated`: a guest buys
    merchandise with no account, and the reference is the only handle they
    have on their own purchase. A reference is 10 random characters from a
    32-character alphabet, so it is the same kind of unguessable handle the
    brand kit's random-tailed filename is — and a signed-in buyer's payment is
    additionally fenced to them.
    """

    permission_classes = [AllowAny]
    authentication_classes = BUYER_AUTHENTICATION_CLASSES

    def _payment_for(self, request, reference):
        payment = Payment.objects.filter(reference=reference).prefetch_related("items").first()
        if payment is None:
            return None
        if payment.user_id:
            user = request.user
            if not (user and user.is_authenticated):
                return None
            if payment.user_id != user.id and not user.is_admin:
                return None
        return payment

    def _serialized(self, request, payment):
        """One payment, with its lines' pictures resolved in one pass."""
        return PaymentStatusSerializer(
            payment,
            context={
                "request": request,
                "item_assets": item_assets_for([payment], request),
            },
        ).data

    def get(self, request, reference):
        payment = self._payment_for(request, reference)
        if payment is None:
            return error_response(message="That payment could not be found.", status_code=404)
        return success_response(
            self._serialized(request, payment),
            message="Payment fetched successfully",
        )

    def post(self, request, reference):
        """Confirm it — ask Stripe directly rather than wait for the webhook.

        What the return page calls on arrival. See `services.confirm_payment`:
        this is the path that works on a deployment with no webhook endpoint,
        and the one that settles a payment whose webhook is merely slow.
        """
        payment = self._payment_for(request, reference)
        if payment is None:
            return error_response(message="That payment could not be found.", status_code=404)
        payment = services.confirm_payment(payment)
        payment.refresh_from_db()
        return success_response(
            self._serialized(request, payment),
            message="Payment confirmed",
        )


class StripeWebhookView(APIView):
    """Stripe's own callback.

    Authentication is cleared and the permission is `AllowAny` because Stripe
    holds no session here — what proves the request is the **signature**, which
    `stripe_gateway.verify_webhook` checks against `STRIPE_WEBHOOK_SECRET`
    before a single field is read. With no secret set the endpoint refuses
    everything rather than trusting a body anybody could POST, and the thing
    on the other side of it grants courses.

    `parser_classes` is emptied so `request.body` is still the exact bytes
    Stripe signed; a parser that had already read the stream would leave the
    signature unverifiable.
    """

    permission_classes = [AllowAny]
    authentication_classes = PUBLIC_AUTH_AUTHENTICATION_CLASSES
    parser_classes = []

    def post(self, request):
        try:
            event = stripe_gateway.verify_webhook(
                request.body, request.META.get("HTTP_STRIPE_SIGNATURE", "")
            )
        except stripe_gateway.PaymentGatewayError:
            return Response({"received": False}, status=400)

        try:
            outcome = services.handle_webhook_event(event)
        except Exception:  # noqa: BLE001
            # A 500 teaches Stripe to retry for three days, which is right for
            # a transient failure and useless for a bug — either way the event
            # is logged in full so it can be replayed from the dashboard.
            logger.exception("Failed to handle Stripe event %s", event.get("id"))
            return Response({"received": False}, status=500)

        return Response({"received": True, "outcome": outcome}, status=200)


class MyPaymentsView(generics.ListAPIView):
    """Everything this account has paid for, newest first.

    The student portal's Purchases screen. `IsAuthenticated` rather than
    `IsStudent`, because a teacher or an admin who bought something is
    entitled to their own receipts too, and the queryset is scoped to the
    caller either way — there is no id or reference in the request to get
    wrong.

    A guest's merch purchase is deliberately absent: it was bought with no
    account, so there is no account for it to belong to. The confirmation
    email and the payment's own reference are what that buyer holds, and
    `PaymentDetailView` serves them with it.

    **Terminal failures are left out.** A card that was declined and a session
    somebody backed out of cost nothing and bought nothing, so listing them
    would turn a purchase history into a log of abandoned baskets. A payment
    still PENDING *is* listed, because that one is a thing in flight the
    student may want to finish or ask about.
    """

    serializer_class = MyPaymentSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = Pagination

    def get_queryset(self):
        return (
            Payment.objects.filter(user=self.request.user)
            .exclude(status__in=[Payment.Status.FAILED, Payment.Status.CANCELLED])
            .prefetch_related("items")
        )

    def get_serializer_context(self):
        """The orders behind this page of merch purchases, in one query.

        Resolved here rather than per row: `Payment.payload` holds a raw
        `order_id` in a JSONField, so there is no FK to `select_related` and a
        serializer that looked each one up would make a page of ten purchases
        ten extra queries.
        """
        context = super().get_serializer_context()
        page = getattr(self, "_page_rows", None) or []
        order_ids = [
            payment.payload.get("order_id")
            for payment in page
            if payment.kind == Payment.Kind.PRODUCT_ORDER
            and payment.payload.get("order_id")
        ]
        context["orders_by_id"] = (
            {
                order.id: order
                for order in ProductOrder.objects.filter(
                    id__in=order_ids
                ).prefetch_related("items")
            }
            if order_ids
            else {}
        )
        # The photograph beside each line, one query per kind for the page —
        # see `payments/assets.py`.
        context["item_assets"] = item_assets_for(page, self.request)
        return context

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        # Stashed before the serializer is built, because the context above is
        # what needs to know which orders this page actually mentions.
        self._page_rows = page
        serializer = self.get_serializer(page, many=True)
        return success_response(
            self.paginator.get_paginated_response(serializer.data).data,
            message="Purchases fetched successfully",
        )


# --- Admin -----------------------------------------------------------------


def _admin_payment_data(payment, request):
    """One payment for the ledger, with its lines' pictures resolved."""
    return AdminPaymentSerializer(
        payment,
        context={"request": request, "item_assets": item_assets_for([payment], request)},
    ).data


class AdminPaymentListView(generics.ListAPIView):
    """Every payment, newest first.

    Deliberately **read-only apart from a retry**: a payment is a record of
    money moving, and editing one would make it a worse record. A refund is
    issued in Stripe (which this hears about through `charge.refunded`), and
    revoking what a refunded purchase granted is done in the screen that owns
    it — the same rule `quests.AdminQuestSubmissionsView` keeps for a payout.
    """

    serializer_class = AdminPaymentSerializer
    permission_classes = [IsAdmin]
    pagination_class = Pagination

    def get_queryset(self):
        queryset = Payment.objects.select_related("user").prefetch_related("items")

        params = self.request.query_params
        status_filter = params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        kind = params.get("kind")
        if kind:
            queryset = queryset.filter(kind=kind)

        if params.get("needs_attention") in ("1", "true", "True"):
            queryset = queryset.filter(
                status=Payment.Status.PAID, fulfilled_at__isnull=True
            )

        date_from = params.get("date_from")
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        date_to = params.get("date_to")
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)

        search = (params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(reference__icontains=search)
                | Q(description__icontains=search)
                | Q(customer_name__icontains=search)
                | Q(email__icontains=search)
                | Q(user__name__icontains=search)
                | Q(user__email__icontains=search)
                | Q(stripe_payment_intent_id__iexact=search)
                | Q(items__label__icontains=search)
            ).distinct()

        return queryset

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["item_assets"] = item_assets_for(
            getattr(self, "_page_rows", None), self.request
        )
        return context

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        # Stashed before the serializer is built; the context above is what
        # needs to know which rows this page actually holds.
        self._page_rows = page
        serializer = self.get_serializer(page, many=True)
        return success_response(
            self.paginator.get_paginated_response(serializer.data).data,
            message="Payments fetched successfully",
        )


class AdminPaymentDetailView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        payment = (
            Payment.objects.select_related("user").prefetch_related("items").filter(pk=pk).first()
        )
        if payment is None:
            return error_response(message="That payment could not be found.", status_code=404)
        return success_response(
            _admin_payment_data(payment, request), message="Payment fetched successfully"
        )


class AdminPaymentRetryView(APIView):
    """Hand over what a paid payment bought, after it failed to the first time."""

    permission_classes = [IsAdmin]

    def post(self, request, pk):
        payment = Payment.objects.filter(pk=pk).first()
        if payment is None:
            return error_response(message="That payment could not be found.", status_code=404)
        try:
            payment = services.retry_fulfilment(payment)
        except services.PaymentError as exc:
            return error_response(message=str(exc), status_code=400)

        payment = (
            Payment.objects.select_related("user").prefetch_related("items").get(pk=payment.pk)
        )
        if payment.fulfilled_at is None:
            return error_response(
                message=payment.fulfillment_error or "That could not be fulfilled.",
                status_code=400,
                data=_admin_payment_data(payment, request),
            )
        return success_response(
            _admin_payment_data(payment, request),
            message="Payment fulfilled successfully",
        )


class AdminPaymentStatsView(APIView):
    """The four figures above the table.

    Revenue counts **paid** payments only and never what was merely attempted,
    so an abandoned checkout can't inflate it; refunds are counted out of it
    for the same reason, since the money went back.
    """

    permission_classes = [IsAdmin]

    def get(self, request):
        aggregates = Payment.objects.aggregate(
            total=Count("id"),
            paid=Count("id", filter=Q(status=Payment.Status.PAID)),
            revenue=Sum("amount", filter=Q(status=Payment.Status.PAID)),
            refunded=Count("id", filter=Q(status=Payment.Status.REFUNDED)),
            refunded_value=Sum("amount", filter=Q(status=Payment.Status.REFUNDED)),
            needs_attention=Count(
                "id",
                filter=Q(status=Payment.Status.PAID, fulfilled_at__isnull=True),
            ),
        )
        by_kind = (
            Payment.objects.filter(status=Payment.Status.PAID)
            .values("kind")
            .annotate(count=Count("id"), revenue=Sum("amount"))
            .order_by("-revenue")
        )
        from django.conf import settings

        return success_response(
            {
                "total_payments": aggregates["total"] or 0,
                "paid_payments": aggregates["paid"] or 0,
                "revenue": str(aggregates["revenue"] or 0),
                "refunded_payments": aggregates["refunded"] or 0,
                "refunded_value": str(aggregates["refunded_value"] or 0),
                "needs_attention": aggregates["needs_attention"] or 0,
                "currency": settings.STRIPE_CURRENCY.upper(),
                "gateway_configured": stripe_gateway.is_configured(),
                "by_kind": [
                    {
                        "kind": row["kind"],
                        "count": row["count"],
                        "revenue": str(row["revenue"] or 0),
                    }
                    for row in by_kind
                ],
            },
            message="Payment stats fetched successfully",
        )
