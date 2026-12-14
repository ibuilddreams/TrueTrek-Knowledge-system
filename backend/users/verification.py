"""Proving that the address somebody typed on the signup form is theirs.

Everything this product tells a person later — a password reset, a teacher's
review decision, a class recording, meeting notes — goes to that address, and
until somebody has opened a link in it we only know it was *typed*, not that
it exists or that it belongs to them. So signup sends a link and clicking it
sets `CustomUser.is_verified`, which is the field invitations already use for
exactly this meaning (accepting an invitation proves the same thing, so
`invitations.py` sets it too).

**The link is never in the way of the account.** Signing up issues a session
and sends the applicant straight into their application, and signing in
never consults the flag; what opening the link decides is whether the
application may be **submitted** — see `settings.EMAIL_VERIFICATION_REQUIRED`
for that one gate, why it sits there rather than at the door, and why it can
be switched off.

**The token is not `default_token_generator`.** That one is for password
resets and hashes `user.password` and `user.last_login` into the token on
purpose, so a reset link dies the moment the password changes or the user
signs in. Both are wrong here: a confirmation link has to survive everything
an account does between being mailed and being clicked — and signup signs
the new account in, so the very first thing it has to survive is a
`last_login` written seconds after it was minted. This
hashes the primary key, the address being proved, and a counter that every
send bumps — so a link survives both, and stops working when the address is
changed to a different one, when a newer link is sent, or when it expires.

**Sending a new link retires the old one.** That is what
`CustomUser.verification_token_version` is for. Somebody who asks for a
replacement is usually doing so because they think the first went astray, and
leaving both live means an address can still be confirmed from a mail that may
have gone somewhere it should not have — so the counter goes up before the
link is built and every link issued under the previous number stops
validating.

Lifetime is Django's `PASSWORD_RESET_TIMEOUT` (three days unless the project
sets otherwise), which `PasswordResetTokenGenerator.check_token` reads. An
expired or superseded link is not a dead end: `ResendVerificationEmailView`
issues a fresh one to whoever is signed in, and
`PublicResendVerificationEmailView` to somebody with no session.
"""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

logger = logging.getLogger(__name__)

UserModel = get_user_model()


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """A signed, expiring token that proves one address.

    The hash is the primary key, the address and
    `verification_token_version`, and deliberately **not** `is_verified`.
    Putting the flag in would make the link single-use, which sounds stricter
    and is worse: the second click — somebody re-opening the mail, a client
    prefetching the link, a browser restoring the tab — would fail the
    signature, and the only way to tell that apart from a forged token would
    be to answer before checking it, which leaks whether an account exists
    for a guessable id. Replay of *the newest link* buys an attacker nothing,
    because the action is idempotent and its entire effect is setting a flag
    that is already set.

    The address *is* in the hash, so a link issued for one address can never
    verify a different one; changing the email invalidates every link
    outstanding for the old one.

    The version is in it for the same reason, counted from the other end:
    `send_verification_email` bumps it, so the newest link is the only one
    that works and a replacement genuinely replaces. The two fields separate
    the two kinds of staleness a reader can hit — a link for an address that
    has moved on, and a link that a later one superseded — and both land on
    the same "ask for a new one" screen.
    """

    def _make_hash_value(self, user, timestamp):
        return (
            f"{user.pk}{user.email}{user.verification_token_version}{timestamp}"
        )


email_verification_token_generator = EmailVerificationTokenGenerator()


def build_verification_link(user):
    """The URL in the email: the frontend page that posts the pair back.

    Reads `verification_token_version` as it stands; the bump that retires
    the previous link belongs to `send_verification_email`, so that a caller
    building a link for inspection — a test, a shell — does not silently
    invalidate the one somebody is holding.
    """
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token_generator.make_token(user)
    return f"{settings.FRONTEND_URL}/verify-email?uid={uid}&token={token}"


def _retire_outstanding_links(user):
    """Bumps the counter hashed into every link, killing the ones already out.

    Called **before** the new link is built, so the mail that goes out is the
    only one that works. It is deliberately not undone when the send then
    fails: the alternative is leaving an older link live on the strength of a
    message we could not deliver, and the caller is told the send failed so
    the screen can say so and offer another try.
    """
    user.verification_token_version = (user.verification_token_version or 0) + 1
    user.save(update_fields=["verification_token_version", "updated_at"])


def send_verification_email(user):
    """Sends the link, and says whether there was anything to send.

    Returns False without sending for an account that is already verified, so
    a resend cannot be used to mail somebody a working link to an address they
    have already proved — and so the caller can say "you are already verified"
    rather than "check your inbox" for a message that was never sent.

    A send that fails returns False **and is logged with its exception**,
    rather than being swallowed by `fail_silently=True` the way the rest of
    this project's mail is. The difference matters here because this is the
    one message whose arrival somebody is actively waiting on, and because a
    broken mailer is otherwise completely invisible: a rejected SMTP login
    produces a cheerful "check your inbox" and no trace anywhere. The caller
    is told the truth so the screen can be, and signing up still never fails
    over mail — which is what `fail_silently` was protecting.

    **Every send retires the links sent before it** (`_retire_outstanding_links`),
    so the newest email is always the only one that works.
    """
    if user.is_verified:
        return False

    _retire_outstanding_links(user)
    link = build_verification_link(user)
    first_name = (user.first_name or user.name or "").strip()
    greeting = f"Hi {first_name}," if first_name else "Hi,"

    try:
        send_mail(
            subject="Confirm your email address for Cool Nerds",
            message=(
                f"{greeting}\n\n"
                "Please confirm this is your email address so we can reach you — "
                "this is where your account's notifications, and any decision on a "
                "teacher application, will be sent.\n\n"
                f"Confirm your address:\n{link}\n\n"
                "The link works for a few days, and asking for a new one "
                "replaces it — so always use the most recent email. If your "
                "link no longer works, sign in and ask for another from "
                "Profile & settings.\n\n"
                "If you did not create a Cool Nerds account, you can ignore this "
                "email and nothing further will happen."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        # Broad on purpose: every mail backend raises something different
        # (SMTPAuthenticationError, socket.timeout, OSError…) and none of them
        # is a reason to fail the request that triggered this.
        logger.exception(
            "Could not send the email verification link to user %s at %s — "
            "check EMAIL_HOST_USER / EMAIL_HOST_PASSWORD in the backend's .env",
            user.pk,
            user.email,
        )
        return False

    logger.info("Sent email verification link to user %s", user.pk)
    return True


def user_from_uid(uidb64):
    """The user a link's `uid` names, or None if it names nobody."""
    try:
        return UserModel.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, UserModel.DoesNotExist):
        return None


def verify_email_token(uidb64, token):
    """Marks the address proved, and says whether it already was.

    Returns `(user, was_already_verified)`, or `(None, False)` when the pair
    is not a valid link.

    An already-verified account is **not** an error: somebody clicking the
    same link twice, or a mail client prefetching it, must land on "your email
    is confirmed" rather than on a failure that reads as though something
    broke. The token is still checked first in that case — the answer is only
    ever given to a caller holding a valid link, so a guessed `uid` learns
    nothing about whether an account exists.
    """
    user = user_from_uid(uidb64)
    if user is None:
        return None, False

    if not email_verification_token_generator.check_token(user, token):
        return None, False

    if user.is_verified:
        return user, True

    user.is_verified = True
    user.save(update_fields=["is_verified", "updated_at"])
    logger.info("Email verified for user %s", user.pk)
    return user, False
