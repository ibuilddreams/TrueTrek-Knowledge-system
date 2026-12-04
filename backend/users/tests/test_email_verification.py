"""Proving the address somebody typed on the signup form is theirs.

**Three tests here are skipped under EMAIL VERIFICATION DISABLED** — the ones
that assert signup sends the link. The feature itself is intact and the rest
of this module still runs it end to end: minting a token, following it,
replaying it, refusing a tampered one. Re-enable with the rest of the switch:
    grep -rn "EMAIL VERIFICATION DISABLED" backend frontend/src


What these pin is the handful of decisions in `users/verification.py` that
are easy to undo by accident, each for a reason stated there: that the link
survives the sign-in signup performs (the password-reset generator's token
would not), that it survives a password change, that it dies when the address
is changed to a different one, that a second click is a success rather than a
failure, and that a guessed `uid` with a bad token learns nothing.
"""

from smtplib import SMTPAuthenticationError
from unittest import skip
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from rest_framework import status
from rest_framework.test import APIClient, APITestCase, APITransactionTestCase

from users.verification import (
    build_verification_link,
    email_verification_token_generator,
    send_verification_email,
)

UserModel = get_user_model()

SIGNUP_URL = "/api/auth/signup/"
VERIFY_URL = "/api/auth/verify-email/"
RESEND_URL = "/api/auth/resend-verification/"


def link_parts(user):
    return (
        urlsafe_base64_encode(force_bytes(user.pk)),
        email_verification_token_generator.make_token(user),
    )


class SignupSendsTheLinkTests(APITestCase):
    def _payload(self, **overrides):
        payload = {
            "username": "newteacher",
            "first_name": "New",
            "last_name": "Teacher",
            "email": "newteacher@example.com",
            "password": "StrongPass123!",
            "role": UserModel.Roles.TEACHER,
        }
        payload.update(overrides)
        return payload

    @skip("EMAIL VERIFICATION DISABLED — signup no longer sends the link")
    def test_signing_up_mails_a_confirmation_link_to_the_address_given(self):
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(SIGNUP_URL, self._payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["newteacher@example.com"])
        self.assertIn("/verify-email?uid=", mail.outbox[0].body)

    def test_a_new_account_starts_unverified(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(SIGNUP_URL, self._payload(), format="json")

        self.assertFalse(UserModel.objects.get(email="newteacher@example.com").is_verified)

    def test_nothing_is_sent_when_the_signup_is_rejected(self):
        """The mail is queued on commit, so a 400 must leave the inbox empty."""
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                SIGNUP_URL, self._payload(password="short"), format="json"
            )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(len(mail.outbox), 0)


class SignupResponseReportsTheSendTests(APITransactionTestCase):
    """What the signup screen is allowed to tell somebody about their inbox.

    `APITransactionTestCase`, not `APITestCase`, and that is the whole point
    of the class: an ordinary `TestCase` runs every test inside a transaction
    that never commits, so `transaction.on_commit` is deferred past the
    response and the flag would read `null` here whatever the code did. A real
    request has no transaction (`ATOMIC_REQUESTS` is off), so Django runs the
    callback immediately and the answer is in the response — which is the
    behaviour worth pinning, because the screen promises an email on the
    strength of it.
    """

    def _payload(self, **overrides):
        payload = {
            "username": "newteacher",
            "first_name": "New",
            "last_name": "Teacher",
            "email": "newteacher@example.com",
            "password": "StrongPass123!",
            "role": UserModel.Roles.TEACHER,
        }
        payload.update(overrides)
        return payload

    @skip("EMAIL VERIFICATION DISABLED — signup no longer sends the link")
    def test_a_sent_link_is_reported_as_sent(self):
        response = self.client.post(SIGNUP_URL, self._payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["data"]["email_verification_sent"])

    @skip("EMAIL VERIFICATION DISABLED — signup no longer sends the link")
    def test_a_refused_send_is_reported_rather_than_claimed(self):
        """The failure this was written against.

        Skipped rather than left to pass: with the send commented out the flag
        is `None`, which is falsy, so this would go green while proving
        nothing at all.

        A rejected SMTP login is the usual way mail breaks, and the screen
        used to answer it with a cheerful "check your inbox" over an email
        nobody sent — which costs somebody ten minutes in a spam folder
        wondering what they did wrong.
        """
        with patch(
            "users.verification.send_mail",
            side_effect=SMTPAuthenticationError(535, b"nope"),
        ):
            response = self.client.post(SIGNUP_URL, self._payload(), format="json")

        # The account is still created — mail is never what fails a signup.
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.data["data"]["email_verification_sent"])
        self.assertTrue(UserModel.objects.filter(email="newteacher@example.com").exists())


class VerifyEmailViewTests(APITestCase):
    def setUp(self):
        self.user = UserModel.objects.create_user(
            username="rileyn",
            email="riley@example.com",
            password="StrongPass123!",
            first_name="Riley",
            last_name="Novak",
        )

    def test_a_valid_link_confirms_the_address(self):
        uid, token = link_parts(self.user)

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["data"]["already_verified"])
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_verified)

    def test_following_the_same_link_twice_is_a_success_not_a_failure(self):
        """A second click is an ordinary thing a person does — and a mail
        client prefetching the link does it without being asked."""
        uid, token = link_parts(self.user)
        self.client.post(VERIFY_URL, {"uid": uid, "token": token}, format="json")

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["data"]["already_verified"])

    def test_the_link_survives_signing_in(self):
        """The reason this does not use `default_token_generator`.

        Signup logs the new account straight in, and a password-reset token
        hashes `last_login` — so that generator would invalidate the link
        before the person ever opened their inbox.
        """
        uid, token = link_parts(self.user)
        self.client.post(
            "/api/auth/login/",
            {"email": "riley@example.com", "password": "StrongPass123!"},
            format="json",
        )

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_the_link_survives_a_password_change(self):
        uid, token = link_parts(self.user)
        self.user.set_password("AnotherStrongPass123!")
        self.user.save(update_fields=["password"])

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_a_link_cannot_confirm_a_different_address(self):
        """The address is in the hash, so changing it invalidates the link —
        otherwise a link mailed to one inbox would verify whatever address the
        account was moved to afterwards."""
        uid, token = link_parts(self.user)
        self.user.email = "someone.else@example.com"
        self.user.save(update_fields=["email"])

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": token}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_verified)

    def test_a_bad_token_is_refused(self):
        uid, _ = link_parts(self.user)

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": "not-a-token"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_a_bad_token_is_refused_for_an_already_verified_account_too(self):
        """A `uid` is base64 of a small integer, so it is guessable. The token
        is therefore checked before the already-verified answer is given, or
        the endpoint would say which account ids exist."""
        self.user.is_verified = True
        self.user.save(update_fields=["is_verified"])
        uid, _ = link_parts(self.user)

        response = self.client.post(VERIFY_URL, {"uid": uid, "token": "not-a-token"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_unknown_uid_is_refused(self):
        response = self.client.post(
            VERIFY_URL,
            {"uid": urlsafe_base64_encode(force_bytes(999999)), "token": "x"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_it_works_for_a_browser_holding_a_django_session(self):
        """The link is opened in whatever browser reads the mail, which may
        hold a `sessionid` from /admin/ and carry no CSRF token — the same
        exposure `PublicAuthCsrfTests` pins for the other public auth routes.
        """
        admin = UserModel.objects.create_superuser(
            username="admin", email="admin@example.com", password="StrongPass123!"
        )
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(admin)
        uid, token = link_parts(self.user)

        response = client.post(
            VERIFY_URL,
            {"uid": uid, "token": token},
            format="json",
            HTTP_ORIGIN="http://localhost:3000",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ResendVerificationViewTests(APITestCase):
    def setUp(self):
        self.user = UserModel.objects.create_user(
            username="rileyn",
            email="riley@example.com",
            password="StrongPass123!",
        )

    def test_a_signed_in_user_can_ask_for_a_fresh_link(self):
        self.client.force_authenticate(self.user)
        mail.outbox.clear()

        response = self.client.post(RESEND_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["data"]["sent"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["riley@example.com"])

    def test_an_already_verified_account_is_told_so_and_nothing_is_sent(self):
        self.user.is_verified = True
        self.user.save(update_fields=["is_verified"])
        self.client.force_authenticate(self.user)
        mail.outbox.clear()

        response = self.client.post(RESEND_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["data"]["sent"])
        self.assertEqual(len(mail.outbox), 0)

    def test_a_mailer_that_refuses_is_reported_rather_than_claimed(self):
        """The failure this was written against.

        A rejected SMTP login used to produce a cheerful "check your inbox"
        and no trace anywhere, because every `send_mail` in this project
        passes `fail_silently=True`. The one message somebody is actively
        waiting on says so instead.
        """
        self.client.force_authenticate(self.user)

        with patch(
            "users.verification.send_mail", side_effect=SMTPAuthenticationError(535, b"nope")
        ):
            response = self.client.post(RESEND_URL)

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn("couldn't send", response.data["message"])

    def test_it_is_not_an_oracle_for_strangers(self):
        """No email is taken as input, so there is nothing to probe with: the
        only address this can ever mail is the caller's own."""
        self.assertEqual(
            self.client.post(RESEND_URL).status_code, status.HTTP_401_UNAUTHORIZED
        )


class SendVerificationEmailTests(APITestCase):
    def test_it_refuses_to_mail_an_already_verified_address(self):
        user = UserModel.objects.create_user(
            username="rileyn", email="riley@example.com", password="StrongPass123!"
        )
        user.is_verified = True
        user.save(update_fields=["is_verified"])
        mail.outbox.clear()

        self.assertFalse(send_verification_email(user))
        self.assertEqual(len(mail.outbox), 0)

    def test_the_link_points_at_the_frontend(self):
        user = UserModel.objects.create_user(
            username="rileyn", email="riley@example.com", password="StrongPass123!"
        )

        link = build_verification_link(user)

        self.assertIn("/verify-email?uid=", link)
        self.assertIn("&token=", link)
