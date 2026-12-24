"""Outbound mail must never be on the critical path of a paid checkout.

The bug these pin: `marketing.services._send` opened an SMTP session inline,
and `start_activation` calls it from all three student checkouts — which run
inside `payments.services.fulfil_payment`, inside the transaction that grants
what the buyer has just been charged for. Measured against the live Office 365
mailbox that one send cost ~10 seconds, nearly all of it the AUTH round trip.
A worker killed on its timeout part-way through that rolls the grant back, so
Stripe has the money, the student has nothing, and the return page says we
could not check the payment. A slow mail server may cost a notification; it
may never cost a purchase.
"""

import threading
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings

from common.mail import send_branded_mail_in_background
from marketing.retention import start_activation

UserModel = get_user_model()

SMTP_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

MAIL = {
    "subject": "Your first week on Cool Nerds",
    "recipient_list": ["buyer@example.com"],
    "heading": "Start with a short diagnostic",
    "paragraphs": ["Hi Sam,"],
}


class BackgroundMailTests(TestCase):
    def test_a_backend_with_nothing_to_wait_for_is_sent_on_the_spot(self):
        """locmem is the test backend: a thread would only make it a race."""
        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
        ):
            send_branded_mail_in_background(**MAIL)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, MAIL["subject"])

    @override_settings(EMAIL_BACKEND=SMTP_BACKEND)
    def test_smtp_is_handed_to_a_thread_and_only_after_the_commit(self):
        with mock.patch("common.mail.send_branded_mail") as send:
            with mock.patch("common.mail.threading.Thread") as Thread:
                with self.captureOnCommitCallbacks(execute=False) as callbacks:
                    send_branded_mail_in_background(**MAIL)
                    # Still inside the transaction: nothing has been announced
                    # and nothing has been waited for.
                    Thread.assert_not_called()
                self.assertEqual(len(callbacks), 1)
                callbacks[0]()
                Thread.assert_called_once()
                self.assertTrue(Thread.call_args.kwargs["daemon"])
                Thread.return_value.start.assert_called_once()
                # The thread, not this one, is what pays for the round trip.
                send.assert_not_called()
                Thread.call_args.kwargs["target"]()
            send.assert_called_once()

    @override_settings(EMAIL_BACKEND=SMTP_BACKEND)
    def test_a_refused_mailbox_is_logged_rather_than_raised(self):
        """Nobody is waiting on it by then, so there is nobody to tell."""
        with mock.patch(
            "common.mail.send_branded_mail", side_effect=OSError("mailbox refused")
        ):
            with self.captureOnCommitCallbacks(execute=False) as callbacks:
                send_branded_mail_in_background(**MAIL)
            with mock.patch("common.mail.threading.Thread") as Thread:
                callbacks[0]()
                Thread.call_args.kwargs["target"]()  # must not raise


class CheckoutDoesNotWaitForTheMailServerTests(TransactionTestCase):
    """The regression itself, on the path a payment actually takes.

    `TransactionTestCase` rather than `TestCase` because the point of the test
    is *when* the send happens relative to a real commit, and `TestCase` holds
    one open transaction around the whole case.
    """

    @override_settings(EMAIL_BACKEND=SMTP_BACKEND)
    def test_no_smtp_round_trip_inside_the_transaction_that_grants_a_purchase(self):
        student = UserModel.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        sent_inside_the_transaction = []

        def record(**kwargs):
            sent_inside_the_transaction.append(connection.in_atomic_block)

        with mock.patch("common.mail.send_branded_mail", side_effect=record):
            # The shape `fulfil_payment` runs the four checkout services in.
            with transaction.atomic():
                start_activation(student, None)
                self.assertEqual(sent_inside_the_transaction, [])

        # Off the request's clock and after the commit — but still sent.
        for thread in threading.enumerate():
            if thread.name == "branded-mail":
                thread.join(timeout=5)
        self.assertEqual(sent_inside_the_transaction, [False])
