"""The only module that talks to Stripe.

Transport only — it creates a Checkout Session, reads one back, and verifies a
webhook signature. It decides nothing about what anything costs and grants
nothing; `quotes.py` prices and `services.py` fulfils. That split is the same
one `ai_courses/providers/custom_llm.py` keeps for the course service, and for
the same reason: the one place that can fail for reasons outside this codebase
is kept small enough to read.

**No card detail ever reaches this server.** We use Stripe's **hosted**
Checkout: the session is created here and the browser is sent to the page
Stripe hosts at checkout.stripe.com, which collects the card and sends the
buyer back to `success_url`. The card is typed on Stripe's own domain, so
there is no card field anywhere in this app, nothing to validate and nothing
to store.

An **embedded** version was built and rejected: same session, same metadata,
same webhook, same fulfilment — only Stripe's form mounted in an iframe inside
a dialog of ours instead. It was dropped because the hosted page is the better
screen, and because its summary-beside-form layout is Stripe's own and cannot
be had in an iframe narrow enough to sit in a modal. If it is ever revived,
the API difference is the whole of it: an embedded session has no `url` and no
`cancel_url`, returning a `client_secret` and taking a single `return_url`.

Every session is created in `settings.STRIPE_CURRENCY` and **only** that
currency: see `adaptive_pricing` below.

Keys live in `backend/.env` (`STRIPE_SECRET_KEY`, `STRIPE_PUBLISHABLE_KEY`,
`STRIPE_WEBHOOK_SECRET`). With the secret key unset the whole feature reports
itself unconfigured and every checkout is refused with an honest 503 rather
than a broken redirect — the pattern `class_sessions.services` uses for Agora.
"""

import logging
from decimal import Decimal

import stripe
from django.conf import settings

logger = logging.getLogger(__name__)

# Stripe's smallest-unit arithmetic. Every currency this product is plausibly
# sold in is two-decimal, and quoting a zero-decimal currency (JPY) through a
# page that prints "$59.00" would be a bigger problem than this constant.
MINOR_UNITS = Decimal("100")


class PaymentGatewayError(Exception):
    """Stripe refused, or could not be reached. Never shown to a buyer verbatim."""


def is_configured():
    """Whether this deployment can take money at all.

    Checked silently on every serialized row that advertises a Buy button, so
    the complaining happens in `_secret_key` — on the request that was
    actually refused — rather than once per card in a listing.
    """
    return bool(settings.STRIPE_SECRET_KEY)


_http_client = None


def _is_stripe_error(exc):
    """Whether `exc` is one of Stripe's own, without risking a second failure.

    **An `except` clause that looks an attribute up on a third-party module can
    itself raise, and nothing then catches it.** `except stripe.StripeError:`
    reads that attribute at the moment an exception is already being handled;
    on a build where the name is missing or moved, the `AttributeError` that
    produces replaces the real error *and skips every later handler on the same
    `try`* — so a function whose last clause is `except Exception` still raises,
    and the view above it returns a 500 that says nothing about the real cause.

    That is not hypothetical here: this endpoint answered 200 on one machine
    and 500 on another, for the same payment and the same Stripe session, with
    `stripe` unpinned in `requirements.txt` so two builds could hold different
    major versions. The name has lived in both `stripe.StripeError` and
    `stripe.error.StripeError` across the library's life.

    So the classes are looked up **defensively, inside the handler** instead,
    where a miss is just `False` and the generic branch takes over.
    """
    classes = tuple(
        found
        for found in (
            getattr(stripe, "StripeError", None),
            getattr(getattr(stripe, "error", None), "StripeError", None),
        )
        if isinstance(found, type)
    )
    return bool(classes) and isinstance(exc, classes)


def _is_signature_error(exc):
    """`verify_webhook`'s half of the rule above.

    This one is worth more than it looks: a webhook that 500s is a webhook
    Stripe keeps retrying and we keep refusing, which on a deployment with no
    other settlement path means every purchase stays unsettled.
    """
    classes = tuple(
        found
        for found in (
            getattr(stripe, "SignatureVerificationError", None),
            getattr(getattr(stripe, "error", None), "SignatureVerificationError", None),
        )
        if isinstance(found, type)
    )
    return bool(classes) and isinstance(exc, classes)


def _configure():
    """Set the request timeout once, on Stripe's shared HTTP client.

    The timeout is a property of the *client*, not of a call: passing it as a
    request parameter is rejected by the API ("unknown parameter: timeout").
    Built lazily so importing this module never opens a connection pool, and
    kept on the module so the pool is shared rather than rebuilt per request.
    """
    global _http_client
    if _http_client is None:
        from stripe import _http_client as http_client

        _http_client = http_client.new_default_http_client(
            timeout=settings.STRIPE_API_TIMEOUT_SECONDS
        )
        stripe.default_http_client = _http_client


def _secret_key():
    _configure()
    if not is_configured():
        logger.error(
            "Stripe is not configured: set STRIPE_SECRET_KEY in backend/.env."
        )
        raise PaymentGatewayError(
            "Payments are not available right now. Please try again later."
        )
    return settings.STRIPE_SECRET_KEY


def to_minor_units(amount):
    """`Decimal('59.00')` -> `5900`, rounded the way the receipt reads."""
    return int((Decimal(amount).quantize(Decimal("0.01")) * MINOR_UNITS).to_integral_value())


def from_minor_units(amount):
    if amount is None:
        return Decimal("0.00")
    return (Decimal(amount) / MINOR_UNITS).quantize(Decimal("0.01"))


def _method_selection():
    """The payment-method half of a session's arguments.

    A configuration id if this deployment has one, otherwise an explicit list
    of types, otherwise nothing at all. Kept out of the call so the precedence
    is stated once rather than read out of a nested conditional.
    """
    if settings.STRIPE_PAYMENT_METHOD_CONFIGURATION:
        return {
            "payment_method_configuration": settings.STRIPE_PAYMENT_METHOD_CONFIGURATION
        }
    if settings.STRIPE_PAYMENT_METHODS:
        return {"payment_method_types": settings.STRIPE_PAYMENT_METHODS}
    return {}


def create_checkout_session(
    *,
    line_items,
    success_url,
    cancel_url,
    metadata,
    client_reference_id,
    customer_email=None,
    description=None,
):
    """Open a hosted Checkout Session and hand back its `url`.

    `metadata` travels to Stripe and comes back on every webhook event, which
    is how a payment of ours is recognised in one. It carries our own
    `payment_reference` and nothing a buyer could edit: the amounts in
    `line_items` are computed server-side by `quotes.py`, never sent by the
    browser.

    `success_url` is where Stripe sends the buyer once the payment is done and
    `cancel_url` where its own back arrow returns them. Both point at our
    return page, which believes this server rather than the query string — a
    URL is just a URL, and a browser lands on it whether or not anything was
    paid.
    """
    try:
        session = stripe.checkout.Session.create(
            api_key=_secret_key(),
            mode="payment",
            line_items=line_items,
            success_url=success_url,
            cancel_url=cancel_url,
            # Stripe's Adaptive Pricing is on by default for this account and
            # offers a visitor abroad a converted price first — a buyer in
            # Pakistan was shown "PKR 71,530.38" with "$249.00" as the second
            # choice. Switched off here rather than in the dashboard, and
            # deliberately: a setting in code is reviewed, deployed and
            # reverted with everything else, while a dashboard toggle can be
            # turned back on by anybody with an account and leaves no trace of
            # who or when.
            #
            # What it costs is a buyer abroad seeing their own currency, which
            # is worth less here than it sounds: this is a US programme with
            # US prices, every figure the site quotes is in dollars
            # (`memberships.catalog`, the pathway sticker prices, the Store),
            # and a checkout that converted the last of those would be the one
            # screen in the product disagreeing with all the others. Their
            # bank still converts at its own rate either way.
            adaptive_pricing={"enabled": False},
            # Which methods the page offers, and therefore whether it opens
            # on the card fields or on a list of closed options. The two
            # forms are mutually exclusive at Stripe and the configuration
            # wins, because it is the only one that can switch Link off —
            # see `settings.STRIPE_PAYMENT_METHOD_CONFIGURATION` for why
            # naming `card` alone was not enough. Both omitted on a
            # deployment that sets neither, which hands the choice back to
            # the dashboard.
            **_method_selection(),
            metadata=metadata,
            client_reference_id=client_reference_id,
            # Both halves of the same decision: the buyer may not have an
            # account at all (merchandise is sold to visitors), so an email is
            # offered when we have one and collected by Stripe when we do not.
            **({"customer_email": customer_email} if customer_email else {}),
            payment_intent_data={
                "metadata": metadata,
                **({"description": description} if description else {}),
            },
            # Keyed on our own reference, which is minted once per Payment
            # row: a retried request — a flaky connection, a double-tapped
            # button that got past the throttle — returns the session that
            # already exists instead of opening a second one for the same
            # purchase.
            idempotency_key=f"checkout:{client_reference_id}",
        )
    except Exception as exc:
        if not _is_stripe_error(exc):
            logger.exception("Could not reach Stripe to open a checkout: %s", exc)
            raise PaymentGatewayError(
                "We could not reach the payment provider. Please try again in a moment."
            ) from exc
        # Stripe's own message can name our account, our keys or an internal
        # id, so it is logged and never returned to the browser.
        logger.exception("Stripe refused a checkout session: %s", exc)
        raise PaymentGatewayError(
            "We could not start the payment. Please try again in a moment."
        ) from exc
    except Exception as exc:  # pragma: no cover - transport failures
        logger.exception("Could not reach Stripe: %s", exc)
        raise PaymentGatewayError(
            "We could not reach the payment provider. Please try again in a moment."
        ) from exc

    return session


def retrieve_session(session_id):
    """Read a session back, with the charge expanded.

    This is what makes the return page work on a machine with no webhook
    endpoint — a developer's laptop, a preview deployment — and what settles a
    payment whose webhook was delayed or lost. Expanding the payment intent's
    latest charge in the same call is what fills in the receipt link and the
    card's last four, which would otherwise need two more round trips.
    """
    try:
        return stripe.checkout.Session.retrieve(
            session_id,
            api_key=_secret_key(),
            expand=["payment_intent", "payment_intent.latest_charge"],
        )
    except Exception as exc:
        if _is_stripe_error(exc):
            logger.exception("Stripe would not return session %s: %s", session_id, exc)
            raise PaymentGatewayError("We could not confirm that payment.") from exc
        logger.exception("Could not reach Stripe for session %s: %s", session_id, exc)
        raise PaymentGatewayError("We could not reach the payment provider.") from exc


def verify_webhook(payload, signature_header):
    """Prove an event really came from Stripe, or refuse it.

    Without `STRIPE_WEBHOOK_SECRET` this raises rather than trusting the body:
    an unsigned webhook endpoint is a URL anybody can POST "this was paid" to,
    and the thing on the other side of it grants courses.
    """
    secret = settings.STRIPE_WEBHOOK_SECRET
    if not secret:
        logger.error(
            "A Stripe webhook arrived but STRIPE_WEBHOOK_SECRET is not set; refusing it."
        )
        raise PaymentGatewayError("Webhooks are not configured.")
    try:
        return stripe.Webhook.construct_event(payload, signature_header, secret)
    except Exception as exc:
        if not (isinstance(exc, ValueError) or _is_signature_error(exc)):
            logger.exception("Could not verify a Stripe webhook: %s", exc)
            raise PaymentGatewayError("That webhook could not be verified.") from exc
        logger.warning("Rejected a Stripe webhook: %s", exc)
        raise PaymentGatewayError("That webhook could not be verified.") from exc
