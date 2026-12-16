"""Verification-step PATCH as the Faculty Portal wizard sends it.

The browser always posts multipart for this step (video may or may not be
attached). An EXISTING_TEACHER upgrade must save the same way a signup
application does — that is the path that was returning 500 on test.
"""

from django.test import TestCase
from rest_framework.test import APIClient

from advisor_onboarding.services import start_onboarding_for_teacher

from .factories import (
    TempMediaMixin,
    a_video,
    add_verification_video,
    make_teacher,
)


class ExistingTeacherVerificationSaveTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.teacher = make_teacher()
        self.client.force_authenticate(user=self.teacher)
        self.onboarding = start_onboarding_for_teacher(self.teacher)
        # Video already on the application; declarations still open — the
        # wizard's Save and continue after the ticks, without a re-upload.
        add_verification_video(self.onboarding)
        self.onboarding.identity_declaration_accepted = False
        self.onboarding.identity_declaration_accepted_at = None
        self.onboarding.safeguarding_declaration_accepted = False
        self.onboarding.safeguarding_declaration_accepted_at = None
        self.onboarding.save(
            update_fields=[
                "identity_declaration_accepted",
                "identity_declaration_accepted_at",
                "safeguarding_declaration_accepted",
                "safeguarding_declaration_accepted_at",
            ]
        )

    def test_multipart_declarations_without_a_new_video(self):
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {
                "step": "REVIEW",
                "identity_declaration_accepted": "true",
                "safeguarding_declaration_accepted": "true",
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.step, "REVIEW")
        self.assertTrue(self.onboarding.identity_declaration_accepted)
        self.assertTrue(self.onboarding.safeguarding_declaration_accepted)

    def test_multipart_with_a_replacement_video(self):
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {
                "step": "REVIEW",
                "identity_declaration_accepted": "true",
                "safeguarding_declaration_accepted": "true",
                "verification_video": a_video(name="retake.mp4"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.verification_video_name, "retake.mp4")
