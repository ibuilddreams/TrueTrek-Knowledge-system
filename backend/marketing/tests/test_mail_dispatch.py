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

from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings

import common.mail as mail_module
from common.mail import drain_pending_mail, send_branded_mail_in_background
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
        """locmem is the test backend: a queue would only make it a race."""
        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
        ):
            send_branded_mail_in_background(**MAIL)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, MAIL["subject"])

    @override_settings(EMAIL_BACKEND=SMTP_BACKEND)
    def test_smtp_is_queued_and_only_after_the_commit(self):
        with mock.patch("common.mail.send_branded_mail") as send:
            with mock.patch.object(mail_module, "_mail_queue") as queued:
                with mock.patch.object(mail_module, "_ensure_workers"):
                    with self.captureOnCommitCallbacks(execute=False) as callbacks:
                        send_branded_mail_in_background(**MAIL)
                        # Still inside the transaction: nothing has been
                        # announced and nothing has been waited for.
                        queued.put.assert_not_called()
                    self.assertEqual(len(callbacks), 1)
                    callbacks[0]()
                    queued.put.assert_called_once_with(MAIL)
            # A worker pays for the round trip, never the caller's thread.
            send.assert_not_called()

    @override_settings(EMAIL_BACKEND=SMTP_BACKEND)
    def test_a_refused_mailbox_is_logged_rather_than_raised(self):
        """Nobody is waiting on it by then, so there is nobody to tell."""
        with mock.patch(
            "common.mail.send_branded_mail", side_effect=OSError("mailbox refused")
        ) as send:
            # `execute=True` because a plain `TestCase` rolls its transaction
            # back, so `on_commit` would otherwise discard the send and this
            # would assert nothing at all.
            with self.captureOnCommitCallbacks(execute=True):
                send_branded_mail_in_background(**MAIL)
            self.assertTrue(drain_pending_mail(timeout=10))
            # The worker really did try, and really did swallow it.
            send.assert_called_once()

    @override_settings(EMAIL_BACKEND=SMTP_BACKEND)
    def test_the_pool_is_bounded_however_many_are_queued(self):
        """A daily batch of a few hundred must not be a few hundred logins."""
        with mock.patch("common.mail.send_branded_mail") as send:
            with self.captureOnCommitCallbacks(execute=True):
                for index in range(25):
                    send_branded_mail_in_background(**{**MAIL, "subject": f"n{index}"})
            self.assertTrue(drain_pending_mail(timeout=20))
            # Every one of them sent, by at most two threads.
            self.assertEqual(send.call_count, 25)
        self.assertLessEqual(len(mail_module._workers), mail_module.MAX_MAIL_WORKERS)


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
            self.assertTrue(drain_pending_mail(timeout=10))
        self.assertEqual(sent_inside_the_transaction, [False])
