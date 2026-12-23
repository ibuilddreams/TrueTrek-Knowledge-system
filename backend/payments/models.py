"""What somebody paid, for what, and whether they got it.

One row per attempt to take money — a Stripe Checkout Session — whatever is
being bought. The four things this product sells each already own their own
record of what was *granted* (`Enrollment`, `PathwayEnrollment`, `Membership`,
`ProductOrder`); none of them records what was *charged*, by whom, when, or
whether the card went through. That is this table, and it is deliberately the
only place that question is answered, so Admin -> Payments can list a course
purchase beside a mug without joining four unrelated models.

Two columns carry the whole lifecycle and they answer different questions:

* `status` is about **money**. PENDING until Stripe says otherwise, then PAID,
  FAILED, CANCELLED (the buyer backed out, or the session expired) or REFUNDED.
* `fulfilled_at` / `fulfillment_error` are about **what the buyer got**. They
  are separate because the two genuinely come apart: a card can clear and the
  thing it bought can then fail to be granted (a course unpublished while the
  buyer was typing their card number), and that state — paid and not
  delivered — is exactly the one an admin has to be able to find. It is not a
  payment failure and must never be filed as one.

`payload` is what fulfilment needs and nothing else: the ids, the plan, the
order. It is written when the session is created and read once, after the
money arrives, by `services.fulfil_payment`. Prices are **not** read back out
of it — `amount` is what was charged, and it is what the admin screen prints.
"""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.crypto import get_random_string

from common.models import BaseModel


def build_payment_reference():
    """A short, human-readable payment number.

    The same alphabet `products.build_order_reference` uses, and for the same
    reason — it is read aloud and typed into a search box, so the characters
    people mistake for each other (O/0, I/1) are left out. The `CNP-` prefix
    keeps it distinguishable at a glance from an order's `CN-`, since both
    appear on the same admin screen for one merch purchase.
    """
    return f"CNP-{get_random_string(10, 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789')}"


class Payment(BaseModel):
    class Kind(models.TextChoices):
        COURSE = "COURSE", "Course"
        PATHWAY = "PATHWAY", "Pathway"
        MEMBERSHIP = "MEMBERSHIP", "Membership"
        PRODUCT_ORDER = "PRODUCT_ORDER", "Store order"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"
        REFUNDED = "REFUNDED", "Refunded"

    #: Nothing further is expected from Stripe once a payment reaches one of
    #: these, so a webhook arriving late can never walk one backwards.
    TERMINAL_STATUSES = frozenset({Status.FAILED, Status.CANCELLED, Status.REFUNDED})

    reference = models.CharField(max_length=24, unique=True, default=build_payment_reference)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    # SET_NULL twice over, exactly as `products.ProductOrder.customer` is:
    # merchandise is sold to visitors with no account at all, and a payment
    # taken from a student who later deletes their account is still money that
    # changed hands. The name and email are snapshotted here rather than read
    # back off the user, who may change either.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="payments",
    )
    customer_name = models.CharField(max_length=200, blank=True, default="")
    email = models.EmailField(blank=True, default="")

    # What the admin screen prints on the row: "The Athlete CEO Pathway",
    # "All Access - yearly", "Store order CN-7KQ4M2XP". Composed when the
    # session is created, because the objects behind it may be renamed and the
    # line has to keep saying what was bought.
    description = models.CharField(max_length=255, blank=True, default="")

    currency = models.CharField(max_length=3, default="USD")
    # What Stripe was asked to charge. Authoritative: computed server-side from
    # the live catalog, never sent by the browser.
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    # What Stripe reported actually arriving. Equal to `amount` on an ordinary
    # card payment; kept apart so a partial capture or a currency surprise
    # shows up as the discrepancy it is rather than being written over.
    amount_received = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    # Everything `services.fulfil_payment` needs to grant what was bought.
    payload = models.JSONField(default=dict, blank=True)
    # What fulfilment did, kept for the admin screen and for support: which
    # enrolments were created, which were already held, what was refused.
    fulfillment_result = models.JSONField(default=dict, blank=True)

    stripe_session_id = models.CharField(
        max_length=255, blank=True, default="", db_index=True
    )
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, default="")
    stripe_customer_id = models.CharField(max_length=255, blank=True, default="")
    # Stripe's own receipt. A link, not a document — it is Stripe's to serve,
    # and it is the one artifact an admin is asked for when somebody queries a
    # charge on their statement.
    receipt_url = models.URLField(max_length=500, blank=True, default="")
    card_brand = models.CharField(max_length=40, blank=True, default="")
    card_last4 = models.CharField(max_length=4, blank=True, default="")

    paid_at = models.DateTimeField(null=True, blank=True)
    fulfilled_at = models.DateTimeField(null=True, blank=True)
    # Why the buyer did not get what they paid for. Empty on every healthy
    # payment; when it is set, the money is ours and the thing is not theirs,
    # which is the one state on this table somebody has to act on.
    fulfillment_error = models.TextField(blank=True, default="")
    # Why the card did not go through, in Stripe's words. Logged and shown to
    # an admin; the buyer gets our own sentence instead.
    failure_message = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["kind", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.reference} - {self.description or self.kind}"

    @property
    def is_paid(self):
        return self.status == self.Status.PAID

    @property
    def is_fulfilled(self):
        return self.fulfilled_at is not None

    @property
    def needs_attention(self):
        """Paid, and the buyer still hasn't got it.

        The admin list's one red flag. Deliberately *not* `status == FAILED`:
        a card that was declined cost nobody anything and needs no human.
        """
        return self.status == self.Status.PAID and self.fulfilled_at is None


class PaymentItem(BaseModel):
    """One line of what was paid for.

    Snapshotted for the reason `products.ProductOrderItem` is: renaming a
    pathway must not rewrite the receipt. There is no FK back to the thing
    bought — the kinds are four different tables and a generic relation would
    buy nothing here, since `reference_id` exists only so an admin can open
    the row a line came from.
    """

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="items")
    label = models.CharField(max_length=255)
    reference_type = models.CharField(max_length=40, blank=True, default="")
    reference_id = models.PositiveIntegerField(null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.label} x{self.quantity}"
