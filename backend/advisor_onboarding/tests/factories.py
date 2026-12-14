"""Pieces of an advisor application, for the tests to assemble.

Shaped like `teacher_onboarding.tests.factories` so the two suites read the
same way, and deliberately *not* importing from it: the two applications ask
for different evidence, and a shared `complete_application` would quietly stop
covering whichever requirement the other one dropped.
"""

import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from advisor_onboarding.categories import ADVISORY_CATEGORIES
from advisor_onboarding.models import (
    AdvisorCredential,
    AdvisorOnboarding,
    AdvisorPractice,
)
from advisor_onboarding.services import (
    MIN_ADVISORY_STATEMENT_LENGTH,
    MIN_BIO_LENGTH,
)

UserModel = get_user_model()

PASSWORD = "StrongPass123!"

BIO = "I have advised athletes on their contracts for a decade. " * 4
ADVISORY_STATEMENT = (
    "I would start by asking what they have actually been offered, in writing. " * 4
)

assert len(BIO) >= MIN_BIO_LENGTH
assert len(ADVISORY_STATEMENT) >= MIN_ADVISORY_STATEMENT_LENGTH

#: A real council speciality, so a test can never pass on a value the
#: serializer would refuse.
A_CATEGORY = ADVISORY_CATEGORIES[0]


def make_user(role, *, email, username=None, **extra):
    return UserModel.objects.create_user(
        username=username or email.split("@")[0],
        email=email,
        password=PASSWORD,
        first_name=extra.pop("first_name", "Test"),
        last_name=extra.pop("last_name", "User"),
        role=role,
        **extra,
    )


def make_admin(email="admin@example.com", **extra):
    return make_user(UserModel.Roles.ADMIN, email=email, **extra)


def make_teacher(email="teacher@example.com", **extra):
    return make_user(UserModel.Roles.TEACHER, email=email, **extra)


def make_student(email="student@example.com", **extra):
    return make_user(UserModel.Roles.STUDENT, email=email, **extra)


def make_applicant(email="advisor@example.com", **extra):
    """An account that signed up as an advisor: TEACHER role, no flag yet."""
    return make_teacher(email=email, **extra)


# --- Uploads -------------------------------------------------------------

def a_document(name="licence.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4 fake", content_type="application/pdf")


VIDEO_BYTES = b"\x00\x00\x00\x18ftypmp42"


def a_video(name="verification.mp4"):
    return SimpleUploadedFile(name, VIDEO_BYTES, content_type="video/mp4")


# --- Pieces of an application -------------------------------------------

def fill_profile(onboarding, **overrides):
    """Everything an application needs except its pieces of evidence."""
    fields = {
        "headline": "Sports lawyer and NIL adviser",
        "bio": BIO,
        "current_role": "Partner",
        "current_organization": "Hill & Reyes LLP",
        # Where they are. Required on all three applications, and the state
        # beside it deliberately optional — see `missing_requirements`.
        "country": "United States",
        "state": "GA",
        "highest_qualification": AdvisorOnboarding.Qualification.PROFESSIONAL,
        "years_of_experience": 12,
        "advisory_category": A_CATEGORY,
        "expertise": ["Contracts", "NIL deals"],
        "advisory_statement": ADVISORY_STATEMENT,
        "availability": AdvisorOnboarding.Availability.REGULAR,
    }
    fields.update(overrides)
    for field, value in fields.items():
        setattr(onboarding, field, value)
    onboarding.save()
    return onboarding


def add_practice(onboarding, **overrides):
    """Somewhere they practise now — a firm with a profile page by default."""
    fields = {
        "practice_type": AdvisorPractice.PracticeType.FIRM,
        "organization": "Hill & Reyes LLP",
        "role": "Partner",
        "profile_url": "https://example.com/people/test-advisor",
        "is_current": True,
    }
    fields.update(overrides)
    return AdvisorPractice.objects.create(onboarding=onboarding, **fields)


def add_credential(onboarding, **overrides):
    fields = {
        "credential_type": AdvisorCredential.CredentialType.LICENSE,
        "title": "State bar admission",
        "document": a_document(),
    }
    fields.update(overrides)
    return AdvisorCredential.objects.create(onboarding=onboarding, **fields)


def add_verification_video(onboarding):
    onboarding.verification_video = a_video()
    onboarding.verification_video_name = "verification.mp4"
    onboarding.verification_video_size = len(VIDEO_BYTES)
    onboarding.identity_declaration_accepted = True
    onboarding.identity_declaration_accepted_at = timezone.now()
    onboarding.safeguarding_declaration_accepted = True
    onboarding.safeguarding_declaration_accepted_at = timezone.now()
    onboarding.save()
    return onboarding


def verify_email(onboarding):
    """Marks the applicant's address proved, as following the signup link does.

    Its own helper rather than a flag on the user factory, because the default
    has to stay *unverified*: that is what a real signup produces, and a
    factory that quietly verified everybody would stop the gate being
    exercised anywhere. `complete_application` calls it, so a test that wanted
    the unconfirmed case clears the flag again.
    """
    onboarding.user.is_verified = True
    onboarding.user.save(update_fields=["is_verified"])
    return onboarding

def complete_application(onboarding, **profile_overrides):
    """An application with nothing left on its checklist.

    Every kind of evidence the application asks for — somewhere they practise
    now, a qualifying document, the video, and both declarations — so a test
    that only wanted "a complete application" cannot quietly stop covering one
    of them.
    """
    fill_profile(onboarding, **profile_overrides)
    add_practice(onboarding)
    add_credential(onboarding)
    add_verification_video(onboarding)
    # Required by `EMAIL_VERIFICATION_REQUIRED`, which is on by
    # default — a complete application is one whose address has been
    # proved, exactly as the teacher factory has it.
    verify_email(onboarding)
    return onboarding


class TempMediaMixin:
    """Points MEDIA_ROOT at a throwaway directory for the duration of a test.

    These tests upload real files, and without this every run leaves licences
    and videos behind in the developer's own `media/` — the convention
    `teacher_onboarding/tests/factories.py` already set.
    """

    def setUp(self):
        super().setUp()
        media_root = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=media_root)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
