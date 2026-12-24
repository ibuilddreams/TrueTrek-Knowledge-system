"""Starting a payment, and granting what it bought.

Two halves, and the line between them is the whole design.

**Before the money.** `start_checkout` prices the request with `quotes.py`,
writes a PENDING `Payment` describing exactly what is owed and what it is for,
and opens a Stripe Checkout Session pointed back at this site. The browser is
then redirected to Stripe. Nothing has been granted.

**After the money.** `fulfil_payment` is the only place anything is granted,
and it reuses the four checkout services this product already had
(`purchase_courses`, `checkout_pathways`, `checkout_membership`, and marking a
`ProductOrder` paid) rather than reimplementing enrolment. It is **idempotent
and locked**: the row is taken `select_for_update`, re-read, and left alone
unless it is PAID and not yet fulfilled.

That matters because fulfilment has **two triggers and they race**:

* the Stripe webhook, which is authoritative and is what works when the buyer
  closes the tab on the way back; and
* `confirm_payment`, which the return page calls, and which asks Stripe about
  the session directly.

The second is not a convenience. A machine with no public webhook endpoint — a
developer's laptop, a preview deployment, a server whose webhook secret has not
been set yet — would otherwise take money and grant nothing, and a webhook that
is merely slow would leave the buyer staring at a spinner. Both paths funnel
through the same lock, so whichever arrives first does the work and the other
finds it done.

A payment that is **taken and not fulfilled** is a real state and is treated as
one: `fulfillment_error` says why, every active admin is notified, and the
admin screen offers a retry. It is never filed as a payment failure — the money
is ours and the thing is not the buyer's, which is the opposite problem.
"""

import logging
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from notifications.services import create_notifications_for_users
from products.models import ProductOrder

from . import checkout_summary, stripe_gateway
from .models import Payment, PaymentItem
from .quotes import (
    quote_pricing_bundle,
    QuoteError,
    quote_courses,
    quote_membership,
    quote_pathways,
    quote_product_order,
)

logger = logging.getLogger(__name__)

UserModel = get_user_model()


class PaymentError(Exception):
    """Something the buyer can read and act on."""


def gateway_enforced():
    """Whether the old "just enrol me" endpoints must refuse.

    True once a Stripe secret key is present, unless a deployment explicitly
    turns it off. Those four endpoints grant a course, a bundle or a
    membership with no money involved; leaving them open beside a real
    gateway would make the gateway optional, which is the same as not having
    one. The flag exists so the existing suite can still exercise the
    fulfilment services directly, and so a deployment running without Stripe
    (a demo, a client walkthrough) keeps working exactly as it did.
    """
    return bool(settings.PAYMENTS_ENFORCE_GATEWAY) and stripe_gateway.is_configured()


def is_available():
    """Whether a Buy button can lead anywhere."""
    return stripe_gateway.is_configured()


# --- Starting a payment ----------------------------------------------------

_QUOTE_BUILDERS = {
    Payment.Kind.COURSE: lambda user, data: quote_courses(
        user, data["course_ids"], data.get("referral_code")
    ),
    Payment.Kind.PATHWAY: lambda user, data: (
        quote_pricing_bundle(user, data["bundle"])
        if data.get("bundle")
        else quote_pathways(user, data["pathway_ids"], data.get("voucher_code"))
    ),
    Payment.Kind.MEMBERSHIP: lambda user, data: quote_membership(
        user, data["plan"], data["interval"], data.get("sponsor_code")
    ),
    Payment.Kind.PRODUCT_ORDER: lambda user, data: quote_product_order(
        user, data["order_id"]
    ),
}


def return_url(payment, *, cancelled=False):
    """Where Stripe sends the buyer once the payment is done.

    `frontend/src/app/(site)/checkout/complete`, which then asks this server
    what actually happened rather than believing the query string — a return
    URL is just a URL, and the browser lands on it whether or not anything was
    paid.

    The session id travels beside our own reference purely so a support
    question can be traced in the Stripe dashboard without a database lookup;
    nothing reads it, because the reference is the handle this app uses.

    `cancelled` is where Stripe's own back arrow lands somebody who changed
    their mind on its page. The return page reads the flag and says so plainly
    rather than reporting a failure: an abandoned basket is not a declined
    card, and the payment stays PENDING until Stripe expires the session.
    """
    base = (
        f"{settings.FRONTEND_URL}{settings.PAYMENT_RETURN_PATH}"
        f"?ref={payment.reference}"
    )
    if cancelled:
        return f"{base}&cancelled=1"
    return f"{base}&session_id={{CHECKOUT_SESSION_ID}}"


def _product_data(name, quote, *, description="", image_url=""):
    """One line's `product_data`: what Stripe's summary column prints.

    The name is required and the other two are omitted when empty rather
    than sent blank, because Stripe lays the row out differently when it has
    a thumbnail to place and we would rather it knew there is none. Both are
    chosen by `checkout_summary`, never here.
    """
    limit = checkout_summary.NAME_MAX
    data = {"name": (name or "")[:limit] or quote.description[:limit]}
    if description:
        data["description"] = description
    if image_url:
        # A list because Stripe takes up to eight; one photograph is all any
        # of the four kinds this sells actually has.
        data["images"] = [image_url]
    return data


def _line_items_for(quote):
    """The quote as Stripe's own line items.

    Account credit is sent as a negative-free adjustment by scaling nothing —
    Stripe has no "credit" concept on a one-off session, so a quote carrying
    credit is charged as a single combined line instead of itemised. The
    itemisation the buyer reads is the one on our own screen; the itemisation
    Stripe prints must add up to exactly what we charge. What that one line
    *says* is `checkout_summary.combined_line`, so it still names what is in
    it and what was taken off.
    """
    currency = settings.STRIPE_CURRENCY.lower()
    if quote.credit_applied > 0:
        description, image_url = checkout_summary.combined_line(quote)
        return [
            {
                "quantity": 1,
                "price_data": {
                    "currency": currency,
                    "unit_amount": stripe_gateway.to_minor_units(quote.total),
                    "product_data": _product_data(
                        quote.description,
                        quote,
                        description=description,
                        image_url=image_url,
                    ),
                },
            }
        ]
    return [
        {
            "quantity": line.quantity,
            "price_data": {
                "currency": currency,
                "unit_amount": stripe_gateway.to_minor_units(line.amount),
                "product_data": _product_data(
                    line.label,
                    quote,
                    description=line.description,
                    image_url=line.image_url,
                ),
            },
        }
        for line in quote.lines
        # Stripe refuses a zero-amount line in a paid session; a course a
        # referral pass brings to zero is shown as free on our screen and
        # simply isn't billed here.
        if line.amount > 0
    ]


@transaction.atomic
def _create_payment(user, quote, *, email, name):
    payment = Payment.objects.create(
        kind=quote.kind,
        status=Payment.Status.PENDING,
        user=user if (user is not None and user.is_authenticated) else None,
        customer_name=(name or "")[:200],
        email=(email or "")[:254],
        description=quote.description[:255],
        currency=quote.currency,
        amount=quote.total,
        payload=quote.payload,
    )
    PaymentItem.objects.bulk_create(
        [
            PaymentItem(
                payment=payment,
                label=line.label[:255],
                reference_type=line.reference_type,
                reference_id=line.reference_id,
                quantity=line.quantity,
                unit_amount=line.amount,
                line_total=line.line_total,
            )
            for line in quote.lines
        ]
    )
    return payment


def start_checkout(*, user, kind, data, email=None, name=None, request=None):
    """Price it, record it, and hand back what the browser needs to pay.

    Returns `(payment, checkout)`, where `checkout` carries a `redirect_url`:
    the Stripe-hosted page for this one session, or — when there is nothing to
    pay at all — our own return page.

    A quote that comes to nothing (a 100% voucher, a referral pass, enough
    account credit) is fulfilled here and now and sent straight to the return
    page: Stripe cannot open a session for zero, and a buyer who owes nothing
    should not be shown a card form.

    `request` is needed for one thing only: turning a stored media path into
    the absolute URL Stripe has to fetch a thumbnail from. Without one the
    summary Stripe prints is still correct, just unillustrated.
    """
    if kind not in _QUOTE_BUILDERS:
        raise PaymentError("That is not something this checkout can sell.")

    try:
        quote = _QUOTE_BUILDERS[kind](user, data)
    except QuoteError as exc:
        raise PaymentError(str(exc)) from exc

    signed_in = user is not None and getattr(user, "is_authenticated", False)
    payment = _create_payment(
        user,
        quote,
        # The quote leads where it knows better than the account does — a
        # store order carries the name and email the buyer just typed, and a
        # guest has no account to read either from.
        email=email or quote.customer_email or (user.email if signed_in else ""),
        name=name or quote.customer_name or (getattr(user, "name", "") if signed_in else ""),
    )

    if quote.total <= Decimal("0.00"):
        _settle(payment, status=Payment.Status.PAID, amount_received=Decimal("0.00"))
        fulfil_payment(payment.pk)
        payment.refresh_from_db()
        # No placeholder to substitute: there is no Stripe session behind this
        # one, so the return page is linked to directly.
        return payment, {"redirect_url": return_url(payment, cancelled=False).replace(
            "&session_id={CHECKOUT_SESSION_ID}", ""
        )}

    if not stripe_gateway.is_configured():
        _fail(payment, "Stripe is not configured on this server.")
        raise PaymentError("Payments are not available right now. Please try again later.")

    # Only now, once there is certainly a card form to furnish: what the
    # buyer reads beside it. Priced first, decorated second, and never the
    # other way round — see `checkout_summary`.
    checkout_summary.decorate(quote, request)

    try:
        session = stripe_gateway.create_checkout_session(
            line_items=_line_items_for(quote),
            success_url=return_url(payment),
            cancel_url=return_url(payment, cancelled=True),
            metadata={
                "payment_reference": payment.reference,
                "payment_id": str(payment.pk),
                "kind": payment.kind,
            },
            client_reference_id=payment.reference,
            customer_email=payment.email or None,
            description=payment.description,
        )
    except stripe_gateway.PaymentGatewayError as exc:
        # Kept as a FAILED row rather than deleted: an attempt that never
        # reached Stripe is still something an admin may be asked about.
        _fail(payment, str(exc))
        raise PaymentError(str(exc)) from exc

    payment.stripe_session_id = session.id
    payment.save(update_fields=["stripe_session_id", "updated_at"])
    return payment, {"redirect_url": session.url}


def _fail(payment, message):
    payment.status = Payment.Status.FAILED
    payment.failure_message = message
    payment.save(update_fields=["status", "failure_message", "updated_at"])


def _settle(payment, *, status, amount_received=None):
    fields = ["status", "updated_at"]
    payment.status = status
    if status == Payment.Status.PAID and payment.paid_at is None:
        payment.paid_at = timezone.now()
        fields.append("paid_at")
    if amount_received is not None:
        payment.amount_received = amount_received
        fields.append("amount_received")
    payment.save(update_fields=fields)


# --- Reading Stripe's answer ----------------------------------------------


#: How Stripe spells a payment method, and how a receipt should.
PAYMENT_METHOD_LABELS = {
    "link": "Link",
    "cashapp": "Cash App Pay",
    "us_bank_account": "Bank account",
    "amazon_pay": "Amazon Pay",
    "klarna": "Klarna",
    "afterpay_clearpay": "Afterpay",
    "affirm": "Affirm",
}


def _charge_details(session):
    """Receipt link and how it was paid, when Stripe expanded far enough.

    **Not every payment is a card.** Stripe Checkout offers Link, Cash App Pay,
    a bank debit and more depending on the account, and for those the charge
    carries no `card` object at all — which is how the first real payment taken
    here was made. So `card_brand` falls back to the method's own name and
    `card_last4` is simply empty, and both screens that print it say "Paid
    with" rather than "Card". The columns keep their names because renaming two
    of them across a migration would buy nothing a comment does not.
    """
    intent = session.get("payment_intent")
    if not isinstance(intent, dict):
        return {}
    charge = intent.get("latest_charge")
    if not isinstance(charge, dict):
        return {}
    details = charge.get("payment_method_details") or {}
    card = details.get("card") or {}
    method = details.get("type") or ""
    brand = card.get("brand") or PAYMENT_METHOD_LABELS.get(method) or method.replace("_", " ")
    return {
        "receipt_url": charge.get("receipt_url") or "",
        "card_brand": (brand or "")[:40],
        "card_last4": (card.get("last4") or "")[:4],
    }


def apply_session(payment, session):
    """Bring one `Payment` into line with the session Stripe just described.

    Only ever moves a payment forward: a row that has already reached a
    terminal state is left exactly as it is, so a webhook replayed days later
    (Stripe retries for three days) cannot resurrect a refunded payment or
    overwrite the reason one failed.
    """
    if payment.status in Payment.TERMINAL_STATUSES:
        return payment

    updates = {}
    intent = session.get("payment_intent")
    intent_id = intent.get("id") if isinstance(intent, dict) else intent
    if intent_id and payment.stripe_payment_intent_id != intent_id:
        updates["stripe_payment_intent_id"] = intent_id
    customer = session.get("customer")
    customer_id = customer.get("id") if isinstance(customer, dict) else customer
    if customer_id:
        updates["stripe_customer_id"] = customer_id
    if not payment.stripe_session_id and session.get("id"):
        updates["stripe_session_id"] = session["id"]

    details = (session.get("customer_details") or {})
    if details.get("email") and not payment.email:
        updates["email"] = details["email"][:254]
    if details.get("name") and not payment.customer_name:
        updates["customer_name"] = details["name"][:200]

    for key, value in _charge_details(session).items():
        if value:
            updates[key] = value

    payment_status = session.get("payment_status")
    session_status = session.get("status")

    if payment_status == "paid":
        updates["status"] = Payment.Status.PAID
        if payment.paid_at is None:
            updates["paid_at"] = timezone.now()
        updates["amount_received"] = stripe_gateway.from_minor_units(
            session.get("amount_total")
        )
    elif session_status == "expired":
        # The buyer never finished. Not a failure — nothing was charged and
        # nothing was declined — so the row reads as abandoned.
        updates["status"] = Payment.Status.CANCELLED
    elif payment_status == "unpaid" and session_status == "complete":
        # A delayed method (bank debit) that has since been refused.
        updates["status"] = Payment.Status.FAILED
        updates["failure_message"] = "The payment was not completed."

    if not updates:
        return payment

    for field, value in updates.items():
        setattr(payment, field, value)
    payment.save(update_fields=[*updates.keys(), "updated_at"])
    return payment


def _record_confirm_failure(payment, exc):
    """Write down *why* a confirm failed, where somebody can read it.

    The log is the full account, but reading it means having shell access to
    the machine, knowing which log, and the line still being there. This puts
    the one sentence that identifies the fault on the row itself, so Admin →
    Payments shows it beside the payment it is stuck on and
    `manage.py diagnose_payment` prints it without needing Stripe at all.

    It reuses `fulfillment_error` rather than adding a column, and says in the
    text which half failed — that field already means "this payment is stuck
    and here is why", which is exactly what this is; the difference is only
    that the money had not landed yet. It is cleared by the next confirm that
    gets further, because `apply_session` → `fulfil_payment` sets it to "" on
    success.

    Guarded, and deliberately the last thing tried: if the database is itself
    what broke, failing to write the note must not replace one error with a
    less useful one.
    """
    reason = f"{exc.__class__.__name__}: {exc}"[:500] or exc.__class__.__name__
    try:
        payment.fulfillment_error = f"Could not confirm with Stripe. {reason}"
        payment.save(update_fields=["fulfillment_error", "updated_at"])
    except Exception:  # noqa: BLE001 - nothing better to do with this
        logger.exception("Could not record why payment %s is stuck", payment.reference)


def confirm_payment(payment):
    """Ask Stripe where a payment got to, then act on the answer.

    What the return page calls. Safe to call repeatedly and safe to call on a
    payment the webhook has already settled — `apply_session` only moves a row
    forward and `fulfil_payment` is a no-op once a payment is fulfilled.
    """
    if payment.stripe_session_id and payment.status not in Payment.TERMINAL_STATUSES:
        try:
            session = stripe_gateway.retrieve_session(payment.stripe_session_id)
        except stripe_gateway.PaymentGatewayError:
            # The buyer is watching a spinner and Stripe will tell us anyway
            # through the webhook, so an unreachable Stripe reports the
            # payment exactly as it stands rather than as an error.
            return payment
        except Exception as exc:  # noqa: BLE001 - see below
            logger.exception(
                "Confirming payment %s could not read the session", payment.reference
            )
            _record_confirm_failure(payment, exc)
            return payment

        try:
            payment = apply_session(payment, session)
        except Exception as exc:  # noqa: BLE001 - never a 500 on this endpoint
            # **This endpoint must not raise, whatever goes wrong here.** It is
            # the return page's only way to settle a payment on a deployment
            # with no webhook, so an exception escaping costs the buyer the
            # thing they were just charged for — and a 500 tells them nothing,
            # tells the page nothing it can act on, and leaves the money taken
            # and nothing granted.
            #
            # Observed in the wild: this exact call answered 200 on one machine
            # and 500 on another, for the same payment and the same Stripe
            # session, so the cause lives in a deployment rather than in this
            # code — a package version, an unapplied migration, a setting. The
            # traceback is what names it, which is why it is logged in full
            # with the reference beside it. `manage.py diagnose_payment` prints
            # the same thing without needing the log.
            logger.exception(
                "Confirming payment %s failed while applying the Stripe session",
                payment.reference,
            )
            _record_confirm_failure(payment, exc)
            return payment

    if payment.status == Payment.Status.PAID and payment.fulfilled_at is None:
        payment = fulfil_payment(payment.pk)
    return payment


# --- Granting what was bought ---------------------------------------------


class FulfilmentError(Exception):
    """The money arrived and the thing could not be handed over."""


def _require_buyer(payment):
    if payment.user is None:
        raise FulfilmentError(
            "The account this was bought for no longer exists, so it could not be granted."
        )
    return payment.user


def _fulfil_course(payment):
    from enrollments.services import purchase_courses

    result = purchase_courses(
        _require_buyer(payment),
        payment.payload.get("course_ids") or [],
        referral_code=payment.payload.get("referral_code"),
    )
    if not result["enrolled"] and not result["already_enrolled"]:
        reason = result["failed"][0]["reason"] if result["failed"] else "Nothing could be enrolled."
        raise FulfilmentError(reason)
    return result


def _fulfil_pathway(payment):
    from pathways.services import checkout_pathways

    bundle_id = payment.payload.get("bundle")
    bundle_price = None
    if bundle_id:
        from pathways.pricing_bundles import bundle_entry

        entry = bundle_entry(bundle_id)
        if entry is None:
            raise FulfilmentError("That pathway bundle is no longer available.")
        bundle_price = entry["price"]

    result = checkout_pathways(
        _require_buyer(payment),
        payment.payload.get("pathway_ids") or [],
        voucher_code=None if bundle_id else payment.payload.get("voucher_code"),
        bundle_price=bundle_price,
    )
    if not result["enrolled_pathways"] and not result["already_enrolled_pathways"]:
        reason = (
            result["failed_pathways"][0]["reason"]
            if result["failed_pathways"]
            else "Nothing could be unlocked."
        )
        raise FulfilmentError(reason)
    return result


def _fulfil_membership(payment):
    from memberships.services import MembershipCheckoutError, checkout_membership

    try:
        membership = checkout_membership(
            _require_buyer(payment),
            payment.payload.get("plan"),
            payment.payload.get("interval"),
            sponsor_code=payment.payload.get("sponsor_code"),
        )
    except MembershipCheckoutError as exc:
        raise FulfilmentError(str(exc)) from exc
    return {
        "membership_id": membership.id,
        "plan": membership.plan,
        "interval": membership.interval,
        "current_period_end": membership.current_period_end.isoformat(),
    }


def _fulfil_product_order(payment):
    """Mark the order paid. The order itself already exists — see `quotes`."""
    order = (
        ProductOrder.objects.select_for_update()
        .filter(pk=payment.payload.get("order_id"))
        .first()
    )
    if order is None:
        raise FulfilmentError("That order could not be found.")
    if order.status == ProductOrder.OrderStatus.CANCELLED:
        raise FulfilmentError("That order was cancelled before the payment landed.")
    if order.status == ProductOrder.OrderStatus.PENDING:
        order.status = ProductOrder.OrderStatus.PAID
        order.save(update_fields=["status", "updated_at"])
    return {"order_id": order.id, "order_reference": order.reference}


_FULFILLERS = {
    Payment.Kind.COURSE: _fulfil_course,
    Payment.Kind.PATHWAY: _fulfil_pathway,
    Payment.Kind.MEMBERSHIP: _fulfil_membership,
    Payment.Kind.PRODUCT_ORDER: _fulfil_product_order,
}


def fulfil_payment(payment_id):
    """Grant what a paid payment bought. Idempotent, and locked against itself.

    The lock is held across the whole attempt, which is what keeps the webhook
    and the return page from both enrolling the same student. The fulfiller
    runs inside its own savepoint so a database error in one of the four
    checkout services rolls back cleanly and still leaves this transaction
    able to write down what went wrong.
    """
    with transaction.atomic():
        # `of=("self",)` rather than a bare `select_for_update()`: `user` is
        # nullable, so `select_related` makes it a LEFT OUTER JOIN and Postgres
        # refuses to lock the nullable side of one. Only this row needs locking.
        payment = (
            Payment.objects.select_for_update(of=("self",))
            .select_related("user")
            .get(pk=payment_id)
        )
        if payment.status != Payment.Status.PAID or payment.fulfilled_at is not None:
            return payment

        fulfiller = _FULFILLERS.get(payment.kind)
        if fulfiller is None:  # pragma: no cover - guarded at checkout
            raise FulfilmentError(f"Nothing knows how to fulfil {payment.kind}.")

        try:
            with transaction.atomic():
                result = fulfiller(payment)
        except Exception as exc:  # noqa: BLE001 - every failure has to be recorded
            # Deliberately broad, exactly as `rewards.points.maybe_award_*` is:
            # the money has already been taken, so there is no outcome here in
            # which raising is better than writing down what happened and
            # telling somebody who can fix it.
            logger.exception("Could not fulfil payment %s", payment.reference)
            payment.fulfillment_error = str(exc) or exc.__class__.__name__
            payment.save(update_fields=["fulfillment_error", "updated_at"])
            transaction.on_commit(lambda: _notify_admins_of_failure(payment.pk))
            return payment

        payment.fulfillment_result = result if isinstance(result, dict) else {}
        payment.fulfillment_error = ""
        payment.fulfilled_at = timezone.now()
        payment.save(
            update_fields=[
                "fulfillment_result",
                "fulfillment_error",
                "fulfilled_at",
                "updated_at",
            ]
        )
        return payment


def _notify_admins_of_failure(payment_id):
    """Tell every active admin that somebody paid and got nothing.

    On commit, and swallowing its own errors: a notifications outage must not
    be the thing that turns a recoverable fulfilment failure into a lost one.
    """
    try:
        payment = Payment.objects.filter(pk=payment_id).first()
        if payment is None:
            return
        admin_ids = list(
            UserModel.objects.filter(
                role=UserModel.Roles.ADMIN,
                account_status=UserModel.AccountStatus.ACTIVE,
            ).values_list("id", flat=True)
        )
        create_notifications_for_users(
            admin_ids,
            verb="PAYMENT_NEEDS_ATTENTION",
            title=f"Paid but not delivered - {payment.reference}",
            message=(
                f"{payment.customer_name or payment.email or 'A buyer'} paid "
                f"{payment.currency} {payment.amount} for {payment.description}. "
                f"{payment.fulfillment_error}"
            ),
            related_object_type="payment",
            related_object_id=payment.id,
        )
    except Exception:  # pragma: no cover - never the cause of a worse failure
        logger.exception("Could not notify admins about payment %s", payment_id)


def retry_fulfilment(payment):
    """What the admin screen's retry button calls.

    Clears the recorded reason first so a second failure reports the second
    reason rather than leaving the first standing.
    """
    if payment.status != Payment.Status.PAID:
        raise PaymentError("Only a paid payment can be fulfilled.")
    if payment.fulfilled_at is not None:
        raise PaymentError("That payment has already been fulfilled.")
    Payment.objects.filter(pk=payment.pk).update(fulfillment_error="")
    return fulfil_payment(payment.pk)


# --- Webhook ---------------------------------------------------------------

#: The events this app acts on. Everything else Stripe sends is acknowledged
#: and ignored, because an endpoint that 400s on an event it merely does not
#: care about teaches Stripe to retry it for three days.
HANDLED_EVENTS = {
    "checkout.session.completed",
    "checkout.session.async_payment_succeeded",
    "checkout.session.async_payment_failed",
    "checkout.session.expired",
    "charge.refunded",
}


def handle_webhook_event(event):
    """Act on one verified Stripe event. Returns what was done, for the log."""
    event_type = event.get("type")
    if event_type not in HANDLED_EVENTS:
        return "ignored"

    obj = (event.get("data") or {}).get("object") or {}

    if event_type == "charge.refunded":
        return _handle_refund(obj)

    payment = _payment_for_session(obj)
    if payment is None:
        logger.warning("Stripe event %s named no payment of ours", event_type)
        return "unknown"

    apply_session(payment, _enriched(obj))
    payment.refresh_from_db()
    if payment.status == Payment.Status.PAID and payment.fulfilled_at is None:
        fulfil_payment(payment.pk)
    return "handled"


def _enriched(session):
    """The same session, with the charge expanded, when that is worth a call.

    A webhook's `data.object` is never expanded: its `payment_intent` is a
    bare id and there is no charge on it, so the receipt link and the card's
    last four — the two things an admin is asked for when somebody queries a
    charge on their statement — would be missing on every payment whose buyer
    never came back to the return page. One extra read fills them in, and only
    for a session that was actually paid.

    It is best-effort by design: a Stripe that cannot be reached must not stop
    the thing this event is really for, which is granting what was bought.
    """
    if session.get("payment_status") != "paid":
        return session
    if isinstance(session.get("payment_intent"), dict):
        return session
    session_id = session.get("id")
    if not session_id:
        return session
    try:
        return stripe_gateway.retrieve_session(session_id)
    except stripe_gateway.PaymentGatewayError:
        logger.warning("Could not expand session %s; carrying on.", session_id)
        return session


def _payment_for_session(session):
    reference = (session.get("metadata") or {}).get("payment_reference") or session.get(
        "client_reference_id"
    )
    if reference:
        payment = Payment.objects.filter(reference=reference).first()
        if payment is not None:
            return payment
    session_id = session.get("id")
    if session_id:
        return Payment.objects.filter(stripe_session_id=session_id).first()
    return None


def _handle_refund(charge):
    """A refund issued from the Stripe dashboard, reflected here.

    Only the status moves. Nothing is taken back: revoking an enrolment,
    a bundle or a membership is a decision with a person on the other end of
    it, so the admin who issued the refund removes the access in the screen
    that owns it — the same rule `rewards` follows for a payout a later
    re-grade would have lowered.
    """
    intent = charge.get("payment_intent")
    intent_id = intent.get("id") if isinstance(intent, dict) else intent
    payment = None
    if intent_id:
        payment = Payment.objects.filter(stripe_payment_intent_id=intent_id).first()
    if payment is None:
        payment = _payment_for_session(charge)
    if payment is None:
        return "unknown"
    if payment.status == Payment.Status.REFUNDED:
        return "handled"

    # `refunded` is Stripe's own "this charge is fully refunded" flag. A
    # partial refund fires the same event with it still false, and there is no
    # honest status for half a payment — calling that REFUNDED would say the
    # money went back when some of it did not. It is logged and the row is
    # left alone; the figures are in Stripe, which is where the refund was
    # issued and where somebody is looking.
    if charge.get("refunded") is not True:
        logger.info(
            "Partial refund on payment %s (%s of %s refunded); status unchanged.",
            payment.reference,
            charge.get("amount_refunded"),
            charge.get("amount"),
        )
        return "handled"

    payment.status = Payment.Status.REFUNDED
    payment.save(update_fields=["status", "updated_at"])
    return "handled"
