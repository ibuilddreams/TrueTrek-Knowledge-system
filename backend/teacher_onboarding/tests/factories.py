import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from teacher_onboarding.models import (
    TeacherCredential,
    TeacherOnboarding,
    TeachingPlatform,
)
from teacher_onboarding.services import (
    MIN_BIO_LENGTH,
    MIN_TEACHING_STATEMENT_LENGTH,
)

UserModel = get_user_model()

PASSWORD = "StrongPass123!"

BIO = "I have taught secondary mathematics for a decade. " * 4
TEACHING_STATEMENT = "I teach by starting from what a student already knows. " * 4

assert len(BIO) >= MIN_BIO_LENGTH
assert len(TEACHING_STATEMENT) >= MIN_TEACHING_STATEMENT_LENGTH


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


# --- Uploads -------------------------------------------------------------

def a_document(name="degree.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4 fake", content_type="application/pdf")


VIDEO_BYTES = b"\x00\x00\x00\x18ftypmp42"


def a_video(name="verification.mp4"):
    return SimpleUploadedFile(name, VIDEO_BYTES, content_type="video/mp4")


# --- Pieces of an application -------------------------------------------

def fill_profile(onboarding, **overrides):
    """Everything an application needs except the four pieces of evidence."""
    fields = {
        "headline": "Secondary mathematics teacher",
        "bio": BIO,
        # Where they are. Required on all three applications, and the state
        # beside it deliberately optional — see `missing_requirements`.
        "country": "United States",
        "state": "GA",
        "highest_qualification": TeacherOnboarding.Qualification.MASTERS,
        "years_of_experience": 10,
        "expertise": ["Algebra", "Calculus"],
        "teaching_statement": TEACHING_STATEMENT,
    }
    fields.update(overrides)
    for field, value in fields.items():
        setattr(onboarding, field, value)
    onboarding.save()
    return onboarding


def add_teaching_platform(onboarding, **overrides):
    """Somewhere they teach now — a Udemy profile unless told otherwise."""
    fields = {
        "platform": TeachingPlatform.Platform.UDEMY,
        "profile_url": "https://www.udemy.com/user/test-teacher/",
        "is_current": True,
    }
    fields.update(overrides)
    return TeachingPlatform.objects.create(onboarding=onboarding, **fields)


def add_credential(onboarding, **overrides):
    fields = {
        "credential_type": TeacherCredential.CredentialType.DEGREE,
        "title": "BSc Mathematics",
        "document": a_document(),
    }
    fields.update(overrides)
    return TeacherCredential.objects.create(onboarding=onboarding, **fields)


def add_verification_video(onboarding):
    onboarding.verification_video = a_video()
    onboarding.verification_video_name = "verification.mp4"
    onboarding.verification_video_size = len(VIDEO_BYTES)
    onboarding.identity_declaration_accepted = True
    onboarding.identity_declaration_accepted_at = timezone.now()
    onboarding.save()
    return onboarding


def verify_email(onboarding):
    """Marks the applicant's address proved, as following the signup link does.

    Its own helper rather than a flag on `make_teacher`, because the default
    has to stay *unverified*: that is what a real signup produces, and a
    factory that quietly verified everybody would stop the submit gate being
    exercised anywhere.
    """
    onboarding.user.is_verified = True
    onboarding.user.save(update_fields=["is_verified"])
    return onboarding


def complete_application(onboarding, **profile_overrides):
    """An application with nothing left on its checklist.

    All four kinds of evidence, because that is what the application asks
    for — somewhere they teach now, a qualifying document, the video and the
    declaration — so a test that only wanted "a complete application" cannot
    quietly stop covering one of them, plus the confirmed email address every
    message about the application is then sent to.
    """
    fill_profile(onboarding, **profile_overrides)
    add_teaching_platform(onboarding)
    add_credential(onboarding)
    add_verification_video(onboarding)
    verify_email(onboarding)
    return onboarding


class TempMediaMixin:
    """Points MEDIA_ROOT at a throwaway directory for the duration of a test.

    These tests upload real files, and without this every run leaves
    certificates and videos behind in the developer's own `media/` — the
    convention `instructors/tests/test_views.py` already set.
    """

    def setUp(self):
        super().setUp()
        media_root = tempfile.mkdtemp()
        override = override_settings(MEDIA_ROOT=media_root)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
