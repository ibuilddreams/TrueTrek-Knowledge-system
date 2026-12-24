"""The gateway must fail as a gateway, never as a 500.

The bug these pin was found on a live server and could not be reproduced off
it: `POST /api/payments/<ref>/` answered **200 on one machine and 500 on
another**, for the same payment and the same Stripe session, while `GET` on
the same row worked everywhere. `stripe` was unpinned in `requirements.txt`,
so two builds could hold different major versions of the one library that
handles money.

What makes that difference fatal rather than cosmetic is the shape of the
handler. `except stripe.StripeError:` performs an attribute lookup *while an
exception is already being handled*; where the name is missing or moved — it
has lived at both `stripe.StripeError` and `stripe.error.StripeError` — the
`AttributeError` that produces replaces the real error and **skips every later
clause on the same `try`**, so even a trailing `except Exception` does not run.
The caller sees an unhandled exception, DRF renders "Internal server error",
and the buyer's only settlement path is gone: charged, granted nothing.
"""

from unittest import mock

from django.test import TestCase

from payments import stripe_gateway


class _StripeWithoutErrorNames:
    """A stand-in for a build where the error classes are somewhere else."""

    def __init__(self, raises):
        self._raises = raises
        self.checkout = mock.Mock()
        self.checkout.Session.retrieve.side_effect = raises
        self.checkout.Session.create.side_effect = raises
        self.Webhook = mock.Mock()
        self.Webhook.construct_event.side_effect = raises

    def __getattr__(self, name):  # no StripeError, no error module
        raise AttributeError(name)


class GatewayNeverRaisesSomethingElseTests(TestCase):
    def test_retrieve_survives_a_build_with_no_stripe_error_name(self):
        broken = _StripeWithoutErrorNames(RuntimeError("boom"))
        with mock.patch.object(stripe_gateway, "stripe", broken):
            with mock.patch.object(stripe_gateway, "_secret_key", return_value="sk_test"):
                with self.assertRaises(stripe_gateway.PaymentGatewayError):
                    stripe_gateway.retrieve_session("cs_test_123")

    def test_create_survives_it_too(self):
        broken = _StripeWithoutErrorNames(RuntimeError("boom"))
        with mock.patch.object(stripe_gateway, "stripe", broken):
            with mock.patch.object(stripe_gateway, "_secret_key", return_value="sk_test"):
                with mock.patch.object(stripe_gateway, "_method_selection", return_value={}):
                    with self.assertRaises(stripe_gateway.PaymentGatewayError):
                        stripe_gateway.create_checkout_session(
                            line_items=[],
                            success_url="https://example.com/ok",
                            cancel_url="https://example.com/no",
                            metadata={},
                            client_reference_id="CNP-TEST123456",
                        )

    def test_a_webhook_is_refused_rather_than_500ing(self):
        """A webhook that 500s is one Stripe retries and we keep refusing."""
        broken = _StripeWithoutErrorNames(RuntimeError("boom"))
        with mock.patch.object(stripe_gateway, "stripe", broken):
            with self.settings(STRIPE_WEBHOOK_SECRET="whsec_test"):
                with self.assertRaises(stripe_gateway.PaymentGatewayError):
                    stripe_gateway.verify_webhook(b"{}", "t=1,v1=nope")

    def test_a_real_stripe_error_is_still_recognised(self):
        """The defensive lookup must not stop classifying the normal case."""

        class FakeStripeError(Exception):
            pass

        module = mock.Mock()
        module.StripeError = FakeStripeError
        with mock.patch.object(stripe_gateway, "stripe", module):
            self.assertTrue(stripe_gateway._is_stripe_error(FakeStripeError("no")))
            self.assertFalse(stripe_gateway._is_stripe_error(RuntimeError("no")))


class ConfirmNeverReturnsA500Tests(TestCase):
    """The view's half: whatever the gateway does, the endpoint answers."""

    def test_an_unexpected_failure_is_recorded_rather_than_raised(self):
        from decimal import Decimal

        from payments import services
        from payments.models import Payment

        payment = Payment.objects.create(
            email="buyer@example.com",
            kind=Payment.Kind.PRODUCT_ORDER,
            amount=Decimal("24.00"),
            currency="usd",
            description="Store order",
            payload={"order_id": 1},
            stripe_session_id="cs_test_whatever",
            status=Payment.Status.PENDING,
        )
        with mock.patch.object(
            services.stripe_gateway,
            "retrieve_session",
            side_effect=AttributeError("module 'stripe' has no attribute 'StripeError'"),
        ):
            out = services.confirm_payment(payment)

        self.assertEqual(out.status, Payment.Status.PENDING)
        out.refresh_from_db()
        # The reason is on the row, so Admin → Payments shows it without
        # anybody needing shell access to read a log.
        self.assertIn("Could not confirm with Stripe", out.fulfillment_error)
        self.assertIn("AttributeError", out.fulfillment_error)
