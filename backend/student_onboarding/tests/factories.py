"""Pieces of a student application, for the tests to assemble.

Shaped like `teacher_onboarding.tests.factories` and
`advisor_onboarding.tests.factories` so the three suites read the same way,
and deliberately *not* importing from either: the three applications ask for
different evidence, and a shared `complete_application` would quietly stop
covering whichever requirement the others dropped.
"""

import shutil
import tempfile
from datetime import date

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from student_onboarding.models import (
    AGE_OF_MAJORITY,
    StudentDocument,
    StudentGuardian,
    StudentOnboarding,
)
from student_onboarding.options import UNDECIDED_INTEREST
from student_onboarding.services import MIN_ABOUT_LENGTH

UserModel = get_user_model()

PASSWORD = "StrongPass123!"

ABOUT = "I am in ninth grade and I play point guard for my school team. " * 2
PERSONAL_STATEMENT = (
    "I want to learn how to handle recruiting letters without my parents "
    "having to guess what they mean. " * 2
)

assert len(ABOUT) >= MIN_ABOUT_LENGTH

#: An interest every environment can offer, whatever the seeded catalog holds.
#: `options.interest_options()` ends with this one and it is not a pathway, so
#: a test using it can never fail because a fixture published a different
#: bundle than the developer's database did.
AN_INTEREST = UNDECIDED_INTEREST

#: Birthdays either side of the guardian requirement, written relative to today
#: so they never expire — a fixed "2010-01-01" silently becomes an adult.
MINOR_BIRTH_DATE = date(date.today().year - 15, 6, 1)
ADULT_BIRTH_DATE = date(date.today().year - (AGE_OF_MAJORITY + 4), 6, 1)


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


def make_applicant(email="applicant@example.com", **extra):
    """An account that signed itself up as a student."""
    return make_student(email=email, **extra)


# --- Uploads -------------------------------------------------------------

def a_document(name="government-id.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4 fake", content_type="application/pdf")


VIDEO_BYTES = b"\x00\x00\x00\x18ftypmp42"


def a_video(name="verification.mp4"):
    return SimpleUploadedFile(name, VIDEO_BYTES, content_type="video/mp4")


# --- Pieces of an application -------------------------------------------

def fill_profile(onboarding, **overrides):
    """Everything an application needs except its pieces of evidence.

    Defaults to a minor, because that is the applicant this programme mostly
    has and the one whose checklist is longest — a test that wanted an adult
    passes `date_of_birth=ADULT_BIRTH_DATE`.
    """
    fields = {
        "date_of_birth": MINOR_BIRTH_DATE,
        "city": "Atlanta",
        "country": "United States",
        "about": ABOUT,
        "school_name": "Westview High School",
        "school_type": StudentOnboarding.SchoolType.PUBLIC,
        "grade_level": 9,
        "expected_graduation_year": date.today().year + 3,
        "current_focus": "Basketball — point guard",
        "interest_pathway": AN_INTEREST,
        "goals": ["Get recruited", "Handle my own money"],
        "personal_statement": PERSONAL_STATEMENT,
        "weekly_commitment": StudentOnboarding.Commitment.REGULAR,
    }
    fields.update(overrides)
    for field, value in fields.items():
        setattr(onboarding, field, value)
    onboarding.save()
    return onboarding


def add_guardian(onboarding, **overrides):
    """One adult behind a minor applicant, **with their own evidence on it**.

    Front ID, back ID, face video and the tick are part of the default because
    they are what a minor's application is actually judged on — a factory that
    produced a bare contact row would have `complete_application` quietly stop
    covering the requirement that replaced the student's own documents. A test
    that wants the unverified case passes `identity_confirmed=False` or
    `id_document=None` (and typically clears the back / face too).
    """
    fields = {
        "full_name": "Dana Rivers",
        "relationship": StudentGuardian.Relationship.PARENT,
        "email": "dana.rivers@example.com",
        "is_primary": True,
        "identity_confirmed": True,
        "identity_confirmed_at": timezone.now(),
        "id_document": a_document("dana-drivers-license-front.pdf"),
        "id_document_name": "dana-drivers-license-front.pdf",
        "id_document_back": a_document("dana-drivers-license-back.pdf"),
        "id_document_back_name": "dana-drivers-license-back.pdf",
        "face_video": a_video("dana-face.mp4"),
        "face_video_name": "dana-face.mp4",
        "verification_comment": "I am Esi's mother and I am happy for her to join.",
        "identity_match_passed": True,
        "identity_match_same_card": True,
        "identity_match_face": True,
        "identity_match_at": timezone.now(),
    }
    fields.update(overrides)
    return StudentGuardian.objects.create(onboarding=onboarding, **fields)


def accept_guardian_consent(onboarding):
    onboarding.guardian_consent_accepted = True
    onboarding.guardian_consent_accepted_at = timezone.now()
    onboarding.save()
    return onboarding


def add_document(onboarding, **overrides):
    """One adult ID with front *and* back by default — what qualifies.

    Pass `document_back=None` (and clear the name) when a test needs an
    incomplete front-only upload.
    """
    fields = {
        "document_type": StudentDocument.DocumentType.GOVERNMENT_ID,
        "title": "Driver's license",
        "document": a_document("license-front.pdf"),
        "original_name": "license-front.pdf",
        "document_back": a_document("license-back.pdf"),
        "document_back_name": "license-back.pdf",
    }
    fields.update(overrides)
    return StudentDocument.objects.create(onboarding=onboarding, **fields)


def add_verification_video(onboarding):
    onboarding.verification_video = a_video()
    onboarding.verification_video_name = "verification.mp4"
    onboarding.verification_video_size = len(VIDEO_BYTES)
    onboarding.identity_declaration_accepted = True
    onboarding.identity_declaration_accepted_at = timezone.now()
    onboarding.conduct_declaration_accepted = True
    onboarding.conduct_declaration_accepted_at = timezone.now()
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

    Every kind of evidence the application asks for — the profile, the school,
    the goals, a verified guardian and their consent, a government ID, the
    video and both declarations — so a test that only wanted "a complete
    application" cannot quietly stop covering one of them.

    **Both halves of the age-dependent evidence are attached**, even though a
    given applicant only needs one: a minor's application ignores the
    document and an adult's ignores the guardian, so one factory serves both
    and `complete_application(..., date_of_birth=ADULT_BIRTH_DATE)` stays a
    one-word change.
    """
    fill_profile(onboarding, **profile_overrides)
    add_guardian(onboarding)
    accept_guardian_consent(onboarding)
    add_document(onboarding)
    add_verification_video(onboarding)
    onboarding.identity_match_passed = True
    onboarding.identity_match_same_card = True
    onboarding.identity_match_face = True
    onboarding.identity_match_at = timezone.now()
    onboarding.save(
        update_fields=[
            "identity_match_passed",
            "identity_match_same_card",
            "identity_match_face",
            "identity_match_at",
        ]
    )
    # Required by `EMAIL_VERIFICATION_REQUIRED`, which is on by
    # default — a complete application is one whose address has been
    # proved, exactly as the teacher factory has it.
    verify_email(onboarding)
    return onboarding


class TempMediaMixin:
    """Points MEDIA_ROOT at a throwaway directory for the duration of a test.

    These tests upload real files, and without this every run leaves school
    IDs and videos behind in the developer's own `media/` — the convention
    `teacher_onboarding/tests/factories.py` already set.
    """

    def setUp(self):
        super().setUp()
        media_root = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=media_root)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
