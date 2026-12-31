"""The guardian's half of proctoring consent: a link, mailed to an inbox the
student does not control.

**This is the whole reason the guardian's consent is not a checkbox.** A
child ticking "my mum says it's fine" is the child's word for it, and the
thing that makes it somebody else's word is the same thing
`student_onboarding.StudentGuardian` already relies on: an email address the
applicant does not own and cannot read. So the link goes to the address on
the application, and clicking it from that inbox is the consent.

The token is modelled on `users.verification` deliberately — same generator,
same two kinds of staleness, same reasoning — and differs in exactly one
respect: it hashes the **consent row**, not the user, because the thing
being agreed to belongs to the row and a child's own login must never be
able to mint one of these.

Lifetime is `constants.GUARDIAN_CONSENT_LINK_DAYS`, enforced here rather than
by Django's `PASSWORD_RESET_TIMEOUT` — a password reset is urgent and a
parent reading their email on Sunday is not, so the two should not share a
number.
"""

import logging

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    base36_to_int,
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)

from common.mail import send_branded_mail

from .constants import GUARDIAN_CONSENT_LINK_DAYS
from .models import ExamProctoringConsent

logger = logging.getLogger(__name__)


class GuardianConsentTokenGenerator(PasswordResetTokenGenerator):
    """A signed, expiring token that proves one guardian inbox.

    The hash is the consent row's id, the address it was mailed to, and
    `guardian_token_version` — so a link stops working when the address is
    changed, when a newer one is sent, and when it expires.

    `guardian_accepted_at` is deliberately **not** in the hash, for the
    reason `users.verification` keeps `is_verified` out of its own: a second
    click — a re-opened mail, a client prefetching, a restored tab — has to
    land on "already agreed" rather than on a signature failure that reads
    as though something is broken.
    """

    def _make_hash_value(self, consent, timestamp):
        return (
            f"{consent.pk}{consent.guardian_email}"
            f"{consent.guardian_token_version}{timestamp}"
        )

    def check_token(self, consent, token):
        """As the parent's, then aged against this feature's own limit.

        Django's version checks the signature *and* the age, but the age
        against `settings.PASSWORD_RESET_TIMEOUT` — a number chosen for a
        password reset, which is urgent in a way that a parent reading their
        email on Sunday is not. So the signature is checked by the parent
        and the age is checked again here, tighter or looser as
        `GUARDIAN_CONSENT_LINK_DAYS` says.

        The timestamp is read back out of the token the same way the parent
        reads it: the token is `<base36 timestamp>-<hash>`. A token that
        does not split that way has already been rejected above, so this
        only ever parses one the signature vouched for.
        """
        if not super().check_token(consent, token):
            return False
        try:
            ts_b36, _ = token.split("-")
            issued_at = base36_to_int(ts_b36)
        except ValueError:
            return False
        age = self._num_seconds(self._now()) - issued_at
        return age <= GUARDIAN_CONSENT_LINK_DAYS * 24 * 60 * 60


guardian_consent_token_generator = GuardianConsentTokenGenerator()


def build_guardian_consent_link(consent):
    """The URL in the email: the public page that posts the pair back.

    Reads `guardian_token_version` as it stands. The bump that retires the
    previous link belongs to `send_guardian_consent_email`, so a caller
    building a link to look at — a test, a shell — does not silently
    invalidate one a parent is holding.
    """
    uid = urlsafe_base64_encode(force_bytes(consent.pk))
    token = guardian_consent_token_generator.make_token(consent)
    return f"{settings.FRONTEND_URL}/exam-consent?uid={uid}&token={token}"


def consent_from_uid(uidb64):
    """The consent row a link's `uid` names, or None if it names nobody."""
    try:
        return ExamProctoringConsent.objects.select_related("student").get(
            pk=force_str(urlsafe_base64_decode(uidb64))
        )
    except (TypeError, ValueError, OverflowError, ExamProctoringConsent.DoesNotExist):
        return None


def send_guardian_consent_email(consent, *, student_name="", quiz_title=""):
    """Mails the link, and says whether anything went out.

    Every send retires the links sent before it, exactly as
    `users.verification.send_verification_email` does and for the same
    reason: a parent who asks for a replacement because they think the first
    went astray must not be left with two live links, one of which may have
    gone somewhere it should not have.

    The mail says **what is recorded and what is not**, because a consent
    request that does not describe what is being consented to is a formality
    rather than a permission. A failure is logged with its exception rather
    than swallowed — this is a message somebody is waiting on, and a broken
    mailer is otherwise invisible.
    """
    if not consent.guardian_email:
        return False

    consent.guardian_token_version = (consent.guardian_token_version or 0) + 1
    consent.save(update_fields=["guardian_token_version", "updated_at"])

    link = build_guardian_consent_link(consent)
    who = student_name or "your child"
    greeting = f"Hi {consent.guardian_name.strip()}," if consent.guardian_name else "Hi,"
    about = (
        f"{who} has been asked to sit a supervised exam"
        + (f" — {quiz_title}" if quiz_title else "")
        + " on Cool Nerds, and we need your permission first."
    )

    try:
        send_branded_mail(
            subject=f"Permission needed: {who}'s supervised exam",
            recipient_list=[consent.guardian_email],
            heading="Permission for a supervised exam",
            paragraphs=[
                greeting,
                about,
                "While a supervised exam is open, their browser records the "
                "screen they are sitting it on, copy and paste are switched "
                "off, and we note things like leaving the exam tab. The "
                "recording covers the exam only — it starts when they begin, "
                "stops when they hand in, and is seen only by their teacher "
                "and our staff if a question is raised about the paper.",
                "We do not use the camera or the microphone, we do not watch "
                "anything live, and we cannot see anything outside the screen "
                "they choose to share.",
                "If you would rather they were not recorded, simply do not "
                "click the button — nothing happens, and you can tell their "
                "teacher, who can set the exam without it. You can withdraw "
                "this permission at any time by replying to this email.",
            ],
            note=(
                f"This link expires in {GUARDIAN_CONSENT_LINK_DAYS} days. "
                "Asking for a new one replaces it."
            ),
            action_url=link,
            action_label="I give permission",
            fail_silently=False,
        )
    except Exception:
        # Broad on purpose: every mail backend raises something different and
        # none of them should fail the request that triggered this. Matches
        # `users.verification.send_verification_email`.
        logger.exception(
            "exam_integrity: could not send the guardian consent link for "
            "consent %s to %s",
            consent.pk,
            consent.guardian_email,
        )
        return False

    logger.info("exam_integrity: sent guardian consent link for consent %s", consent.pk)
    return True
