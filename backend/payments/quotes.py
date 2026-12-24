"""What a thing costs, worked out on the server.

A quote is **priced here and nowhere else**: the browser names what it wants
to buy — ids, a plan, an order — and never what it costs, so a hand-edited
request cannot name its own price. That is the rule `products.services`
already follows for an order's lines, applied to every kind of purchase.

Each builder below mirrors the pricing its own checkout service performs, and
mirrors it by **calling the same helpers** (`compute_bundle_total`,
`voucher_discount_for_checkout`, `sponsor_price`) rather than restating the
policy — a second copy of the bundle ladder is exactly the thing that drifts.

One helper is deliberately *not* reused. `marketing.services.apply_account_credit`
both computes a credit and **spends** it, which is right at fulfilment and
wrong here: a quote that consumed credit would charge a buyer who then
abandoned the payment. So a quote reads `credit_balance` instead and the
checkout service spends it for real once the money has arrived, arriving at
the same figure.

A quote is also where "there is nothing to pay" is discovered — a 100% voucher,
a referral pass, enough account credit. `total == 0` is a legitimate outcome
and `services.start_checkout` fulfils it on the spot, because Stripe cannot
open a session for nothing.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings

from common.models import Status
from courses.models import Course
from enrollments.models import Enrollment
from memberships.catalog import PLAN_CATALOG, plan_price
from memberships.models import Membership
from pathways.models import Pathway, PathwayEnrollment
from pathways.services import compute_bundle_total, visible_pathway_filter
from products.models import ProductOrder

from .models import Payment

ZERO = Decimal("0.00")


class QuoteError(Exception):
    """Nothing to charge for, or something in the basket is no longer sellable.

    Carries a sentence written for the buyer — these are all states somebody
    can fix (pick something else, edit the bundle, use a different code).
    """


@dataclass
class QuoteLine:
    label: str
    amount: Decimal
    quantity: int = 1
    reference_type: str = ""
    reference_id: int = None
    #: Display only, and filled in by `checkout_summary.decorate` rather than
    #: here: what the line says and what it is pictured with on Stripe's own
    #: page. They are on the line because that is where Stripe wants them,
    #: and empty by default because nothing in this module — which is about
    #: money — should be choosing prose. Neither is ever read back as a
    #: price, and neither reaches `PaymentItem`.
    description: str = ""
    image_url: str = ""

    @property
    def line_total(self):
        return (self.amount * self.quantity).quantize(Decimal("0.01"))


@dataclass
class Quote:
    kind: str
    description: str
    lines: list
    #: What fulfilment will be handed once the money arrives.
    payload: dict = field(default_factory=dict)
    #: Taken off the lines after they are summed — account credit, which is
    #: money the buyer already has with us rather than a discount on a line.
    credit_applied: Decimal = ZERO
    #: Who to address the receipt to, when the purchase itself knows better
    #: than the account does. Only a store order does: it is sold to visitors
    #: with no account at all, and its delivery address is where the buyer
    #: typed a name and an email we can hand straight to Stripe rather than
    #: asking for a second time.
    customer_email: str = ""
    customer_name: str = ""

    @property
    def subtotal(self):
        return sum((line.line_total for line in self.lines), ZERO).quantize(Decimal("0.01"))

    @property
    def total(self):
        return max(ZERO, (self.subtotal - self.credit_applied).quantize(Decimal("0.01")))

    @property
    def currency(self):
        return settings.STRIPE_CURRENCY.upper()


def _available_credit(user):
    """Posted account credit, read without spending it. See the module docstring."""
    if user is None or not getattr(user, "is_authenticated", False):
        return ZERO
    from marketing.services import credit_balance

    return Decimal(credit_balance(user)).quantize(Decimal("0.01"))


def _credit_against(user, payable):
    return min(_available_credit(user), payable).quantize(Decimal("0.01"))


# --- Courses ---------------------------------------------------------------


def quote_courses(user, course_ids, referral_code=None):
    """One or more courses bought outright.

    Courses the student already holds are dropped rather than charged for —
    `enrollments.services.purchase_courses` reports those as "already
    enrolled" and grants nothing, so billing for one would be taking money for
    nothing. If that leaves the basket empty the quote is refused, because the
    student's whole request was for things they already own.
    """
    courses = list(Course.objects.filter(id__in=course_ids, status=Status.PUBLISHED))
    found = {course.id for course in courses}
    missing = [course_id for course_id in course_ids if course_id not in found]
    if missing:
        raise QuoteError("One of those courses is no longer available for purchase.")
    if not courses:
        raise QuoteError("There is nothing to buy.")

    owned = set(
        Enrollment.objects.filter(student=user, course__in=courses).values_list(
            "course_id", flat=True
        )
    )
    payable_courses = [course for course in courses if course.id not in owned]
    if not payable_courses:
        raise QuoteError("You already have access to that course.")

    # The referral pass takes a published amount off one course of any price.
    # Resolved with the same function `purchase_courses` uses, so a code this
    # accepts is a code that one will accept too.
    from marketing.services import MarketingError, referral_pass_for_purchase, settings_row

    try:
        referral_pass = referral_pass_for_purchase(user, payable_courses, referral_code)
    except MarketingError as exc:
        raise QuoteError(str(exc)) from exc
    pass_amount = Decimal(settings_row().referral_course_pass_amount).quantize(Decimal("0.01"))

    lines = []
    for course in payable_courses:
        amount = Decimal(course.amount or 0).quantize(Decimal("0.01"))
        # Spent in list order, the same way `purchase_courses` redeems it, so
        # the figure charged here is the figure the enrolment redeems.
        if referral_pass is not None:
            amount = (amount - min(pass_amount, amount)).quantize(Decimal("0.01"))
            referral_pass = None
        lines.append(
            QuoteLine(
                label=course.title,
                amount=amount,
                reference_type="course",
                reference_id=course.id,
            )
        )

    description = (
        payable_courses[0].title
        if len(payable_courses) == 1
        else f"{len(payable_courses)} courses"
    )
    quote = Quote(
        kind=Payment.Kind.COURSE,
        description=description,
        lines=lines,
        payload={
            "course_ids": [course.id for course in payable_courses],
            "referral_code": (referral_code or "").strip() or None,
        },
    )
    quote.credit_applied = ZERO
    return quote


# --- Pathways --------------------------------------------------------------


def quote_pricing_bundle(user, bundle_id):
    """Core, Pro or Flagship at the price named for that bundle.

    The browser sends the bundle id only. Pathway ids and the charge both
    come from `pathways.pricing_bundles`, so a hand-edited request cannot
    swap in a cheaper set or name its own price. Pathways the student
    already bought stay in the unlock list and are skipped at fulfilment;
    the bundle price itself does not change, because that is the offer.
    """
    from pathways.pricing_bundles import bundle_entry, pathways_in_pricing_bundle

    entry = bundle_entry(bundle_id)
    if entry is None:
        raise QuoteError("That pathway bundle is not available for purchase.")

    pathways = pathways_in_pricing_bundle(bundle_id)
    if not pathways:
        raise QuoteError("That pathway bundle has nothing to unlock yet.")

    owned = set(
        PathwayEnrollment.objects.filter(
            user=user,
            pathway__in=pathways,
            status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
            source=PathwayEnrollment.AccessSource.PURCHASE,
        ).values_list("pathway_id", flat=True)
    )
    if pathways and all(pathway.id in owned for pathway in pathways):
        raise QuoteError("You already have access to that pathway bundle.")

    price = entry["price"]
    quote = Quote(
        kind=Payment.Kind.PATHWAY,
        description=f"{entry['name']} pathway bundle",
        lines=[
            QuoteLine(
                label=f"{entry['name']} pathway bundle",
                amount=price,
                reference_type="pricing_bundle",
            )
        ],
        payload={
            "bundle": bundle_id,
            "pathway_ids": [pathway.id for pathway in pathways],
            "voucher_code": None,
        },
    )
    quote.credit_applied = _credit_against(user, quote.subtotal)
    return quote


def quote_pathways(user, pathway_ids, voucher_code=None):
    """A bundle, or several.

    Mirrors `pathways.services.checkout_pathways` step for step: the bundle
    ladder by count, a completion voucher that replaces it rather than stacking
    with it, a course-upgrade credit when neither applies, and account credit
    last against the whole payable total.
    """
    from marketing.retention import apply_upgrade_credit
    from marketing.services import (
        MarketingError,
        upgrade_credit_for_checkout,
        voucher_discount_for_checkout,
    )

    pathways = list(
        Pathway.objects.filter(id__in=pathway_ids, status=Status.PUBLISHED).filter(
            visible_pathway_filter(user)
        )
    )
    found = {pathway.id for pathway in pathways}
    if [pathway_id for pathway_id in pathway_ids if pathway_id not in found]:
        raise QuoteError("One of those pathways is not available for purchase.")
    if not pathways:
        raise QuoteError("There is nothing to buy.")

    owned = set(
        PathwayEnrollment.objects.filter(
            user=user,
            pathway__in=pathways,
            status=PathwayEnrollment.EnrollmentStatus.ACTIVE,
            source=PathwayEnrollment.AccessSource.PURCHASE,
        ).values_list("pathway_id", flat=True)
    )
    purchasable = [pathway for pathway in pathways if pathway.id not in owned]
    if not purchasable:
        raise QuoteError("You already have access to that pathway.")

    # A student's own bundle is priced from its courses, and that price is a
    # snapshot. Refusing here rather than after payment is the point: the same
    # check lives in `checkout_pathways`, which would otherwise take the money
    # and then decline to grant the bundle.
    from pathways.models import PathwayCourse

    for pathway in purchasable:
        if pathway.is_custom and (
            PathwayCourse.objects.filter(pathway=pathway)
            .exclude(course__status=Status.PUBLISHED)
            .exists()
        ):
            raise QuoteError(
                f'"{pathway.name}" contains a course that is no longer available. '
                "Edit the pathway to remove it, then try again."
            )

    _, discount_percent = compute_bundle_total(purchasable)
    try:
        voucher = voucher_discount_for_checkout(user, purchasable, voucher_code)
    except MarketingError as exc:
        raise QuoteError(str(exc)) from exc

    upgrade_offer = None
    if voucher is not None:
        discount_percent = voucher.discount_percent
    else:
        upgrade_offer = upgrade_credit_for_checkout(user, purchasable)

    lines = []
    for pathway in purchasable:
        price = (
            Decimal(pathway.base_price) * (Decimal("1") - discount_percent / Decimal("100"))
        ).quantize(Decimal("0.01"))
        if upgrade_offer is not None:
            price, _credit = apply_upgrade_credit(upgrade_offer, price)
        lines.append(
            QuoteLine(
                label=pathway.name,
                amount=price,
                reference_type="pathway",
                reference_id=pathway.id,
            )
        )

    description = (
        purchasable[0].name if len(purchasable) == 1 else f"{len(purchasable)} pathways"
    )
    quote = Quote(
        kind=Payment.Kind.PATHWAY,
        description=description,
        lines=lines,
        payload={
            "pathway_ids": [pathway.id for pathway in purchasable],
            "voucher_code": (voucher_code or "").strip() or None,
        },
    )
    quote.credit_applied = _credit_against(user, quote.subtotal)
    return quote


# --- Membership ------------------------------------------------------------


def quote_membership(user, plan, interval, sponsor_code=None):
    """One membership period.

    Deliberately a one-off charge rather than a Stripe subscription, because
    that is what `memberships.Membership` is: one row, one period, and
    cancelling keeps access to the end of it. A recurring subscription would
    change the product — it would start billing people who cancelled a plan
    this model has always treated as already paid for.
    """
    if plan not in PLAN_CATALOG:
        raise QuoteError("That membership plan is not available.")
    if interval not in Membership.Interval.values:
        raise QuoteError("Choose monthly or yearly billing.")

    from marketing.services import MarketingError, sponsor_code_for_checkout, sponsor_price

    price = Decimal(plan_price(plan, interval)).quantize(Decimal("0.01"))
    if sponsor_code:
        try:
            sponsor = sponsor_code_for_checkout(user, plan, interval, sponsor_code)
        except MarketingError as exc:
            raise QuoteError(str(exc)) from exc
        price = Decimal(sponsor_price(sponsor, plan, interval)).quantize(Decimal("0.01"))

    entry = PLAN_CATALOG[plan]
    period = "year" if interval == Membership.Interval.YEARLY else "month"
    quote = Quote(
        kind=Payment.Kind.MEMBERSHIP,
        # The dialog prints this as its heading, so it reads as a name rather
        # than a sentence: "Personal Plan - billed by the month" was a title
        # with a hyphen in the middle of it.
        description=f"{entry['name']} · billed {period}ly",
        lines=[
            QuoteLine(
                label=f"{entry['name']} ({period}ly)",
                amount=price,
                reference_type="membership_plan",
            )
        ],
        payload={
            "plan": plan,
            "interval": interval,
            "sponsor_code": (sponsor_code or "").strip() or None,
        },
    )
    quote.credit_applied = _credit_against(user, quote.subtotal)
    return quote


# --- Store orders ----------------------------------------------------------


def quote_product_order(user, order_id):
    """An order the shop has already written down.

    The order comes first here and the payment second — the opposite of the
    other three — because that is what `products.services.create_order` is:
    one transaction that resolves every line against the live catalog, refuses
    the order if any of them has gone, snapshots the prices and takes the
    stock. Doing that *after* payment would mean charging a card and only then
    discovering the last tee had sold, which is the one ordering of those two
    steps that cannot be recovered from. So the figure here is the order's own
    `total`, never recomputed, and the quote's only job is to check that this
    order is this buyer's and is still waiting to be paid.
    """
    order = ProductOrder.objects.filter(pk=order_id).first()
    if order is None:
        raise QuoteError("That order could not be found.")
    if order.status == ProductOrder.OrderStatus.CANCELLED:
        raise QuoteError("That order has been cancelled.")
    if order.status != ProductOrder.OrderStatus.PENDING:
        raise QuoteError("That order has already been paid for.")

    # A guest's order is claimed by whoever holds its reference, which is the
    # same thing the confirmation email is. A signed-in buyer's order belongs
    # to them alone.
    if order.customer_id and (
        user is None
        or not getattr(user, "is_authenticated", False)
        or order.customer_id != user.id
    ):
        raise QuoteError("That order could not be found.")

    lines = [
        QuoteLine(
            label=(
                f"{item.product_name} ({item.variant_label})"
                if item.variant_label
                else item.product_name
            ),
            amount=item.unit_price,
            quantity=item.quantity,
            reference_type="product",
            reference_id=item.product_id,
        )
        for item in order.items.all()
    ]
    if order.shipping_amount:
        lines.append(QuoteLine(label="Shipping", amount=order.shipping_amount))

    quote = Quote(
        kind=Payment.Kind.PRODUCT_ORDER,
        description=f"Store order {order.reference}",
        lines=lines,
        payload={"order_id": order.id, "order_reference": order.reference},
        customer_email=order.email,
        customer_name=order.full_name,
    )
    # `create_order` already took the credit off the order's own total, so
    # charging the lines again and then applying credit a second time would
    # discount it twice. The order's total is the figure, and the difference
    # between it and the lines is whatever was already taken off.
    quote.credit_applied = max(
        ZERO, (quote.subtotal - Decimal(order.total)).quantize(Decimal("0.01"))
    )
    return quote
