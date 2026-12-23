"""Identity gate: same-card + face match, with the vision provider mocked."""

from unittest.mock import MagicMock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from ai_courses.providers.base import ProviderResult, ProviderTransportError
from ai_courses.providers.nvidia import NvidiaProvider
from student_onboarding.identity_verify import verify_id_and_face, verify_id_same_card
from student_onboarding.services import start_onboarding_for_signup

from .factories import TempMediaMixin, a_document, a_video, make_applicant
from django.test import TestCase


def _image(name="front.jpg"):
    # Face scans under 8KB are rejected as empty before the model runs.
    payload = b"\xff\xd8\xfffake-jpeg" + (b"\x00" * 8_200)
    return SimpleUploadedFile(name, payload, content_type="image/jpeg")


class IdentityVerifyServiceTests(TempMediaMixin, TestCase):
    @patch("student_onboarding.identity_verify._identity_provider")
    def test_pass_when_model_says_same_card_and_face(self, identity_provider):
        provider = MagicMock()
        provider.generate_course.return_value = ProviderResult(
            text='{"same_card": true, "face_match": true, "reason": ""}',
            input_tokens=1,
            output_tokens=1,
        )
        identity_provider.return_value = provider

        result = verify_id_and_face(
            id_front=_image("front.jpg"),
            id_back=_image("back.jpg"),
            face=_image("face.jpg"),
        )

        self.assertTrue(result.passed)
        self.assertTrue(result.same_card)
        self.assertTrue(result.face_match)
        self.assertTrue(result.front_sha256)
        self.assertTrue(result.face_sha256)

    @patch("student_onboarding.identity_verify._identity_provider")
    def test_fail_when_front_and_back_differ(self, identity_provider):
        provider = MagicMock()
        provider.generate_course.return_value = ProviderResult(
            text=(
                '{"same_card": false, "face_match": true, '
                '"reason": "Different cards."}'
            ),
            input_tokens=1,
            output_tokens=1,
        )
        identity_provider.return_value = provider

        result = verify_id_and_face(
            id_front=_image("front.jpg"),
            id_back=_image("back.jpg"),
            face=_image("face.jpg"),
        )

        self.assertFalse(result.passed)
        self.assertFalse(result.same_card)
        self.assertIn("Different", result.reason)

    @patch("student_onboarding.identity_verify._identity_provider")
    def test_same_card_only_never_marks_full_pass(self, identity_provider):
        provider = MagicMock()
        provider.generate_course.return_value = ProviderResult(
            text='{"same_card": true, "reason": ""}',
            input_tokens=1,
            output_tokens=1,
        )
        identity_provider.return_value = provider

        result = verify_id_same_card(
            id_front=_image("front.jpg"),
            id_back=_image("back.jpg"),
        )

        self.assertTrue(result.same_card)
        self.assertFalse(result.face_match)
        self.assertFalse(result.passed)

    @patch("student_onboarding.identity_verify._gemini_identity_providers")
    @patch("student_onboarding.identity_verify._identity_provider")
    def test_nvidia_503_falls_back_to_gemini_same_card(
        self, identity_provider, gemini_providers
    ):
        nvidia = MagicMock(spec=NvidiaProvider)
        nvidia.model = "nvidia-test"
        nvidia.generate_course.side_effect = ProviderTransportError(
            "NVIDIA returned a server error (503)."
        )
        identity_provider.return_value = nvidia

        gemini = MagicMock()
        gemini.model = "gemini-test"
        gemini.generate_course.return_value = ProviderResult(
            text='{"same_card": true, "reason": ""}',
            input_tokens=1,
            output_tokens=1,
        )
        gemini_providers.return_value = [gemini]

        result = verify_id_same_card(
            id_front=_image("front.jpg"),
            id_back=_image("back.jpg"),
        )

        self.assertTrue(result.same_card)
        nvidia.generate_course.assert_called_once()
        gemini.generate_course.assert_called_once()

    @patch("student_onboarding.identity_verify._gemini_identity_providers")
    @patch("student_onboarding.identity_verify._identity_provider")
    def test_nvidia_answer_is_kept_when_the_check_finishes(
        self, identity_provider, gemini_providers
    ):
        nvidia = MagicMock(spec=NvidiaProvider)
        nvidia.model = "nvidia-test"
        nvidia.generate_course.return_value = ProviderResult(
            text='{"same_card": false, "reason": "Different cards."}',
            input_tokens=1,
            output_tokens=1,
        )
        identity_provider.return_value = nvidia
        gemini = MagicMock()
        gemini_providers.return_value = [gemini]

        result = verify_id_same_card(
            id_front=_image("front.jpg"),
            id_back=_image("back.jpg"),
        )

        self.assertFalse(result.same_card)
        self.assertIn("Different", result.reason)
        gemini_providers.assert_not_called()
        gemini.generate_course.assert_not_called()


class IdentityVerifyViewTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.applicant = make_applicant()
        self.onboarding = start_onboarding_for_signup(self.applicant)
        self.client.force_authenticate(user=self.applicant)

    @patch("student_onboarding.views.verify_id_and_face")
    def test_verify_endpoint_persists_a_pass(self, verify):
        from student_onboarding.identity_verify import IdentityVerifyResult

        verify.return_value = IdentityVerifyResult(
            same_card=True,
            face_match=True,
            passed=True,
            reason="",
            front_sha256="a" * 64,
            back_sha256="b" * 64,
            face_sha256="c" * 64,
        )

        response = self.client.post(
            "/api/student-onboarding/me/verify-identity/",
            {
                "id_document": a_document("front.pdf"),
                "id_document_back": a_document("back.pdf"),
                "face_video": a_video("face.mp4"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.identity_match_passed)
        self.assertEqual(self.onboarding.identity_match_front_sha256, "a" * 64)

    @patch("student_onboarding.views.verify_id_and_face")
    def test_verify_endpoint_blocks_on_fail(self, verify):
        from student_onboarding.identity_verify import IdentityVerifyResult

        verify.return_value = IdentityVerifyResult(
            same_card=False,
            face_match=False,
            passed=False,
            reason="Not the same person.",
            front_sha256="a" * 64,
            back_sha256="b" * 64,
            face_sha256="c" * 64,
        )

        response = self.client.post(
            "/api/student-onboarding/me/verify-identity/",
            {
                "id_document": a_document("front.pdf"),
                "id_document_back": a_document("back.pdf"),
                "face_image": _image("face.jpg"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Not the same person", response.data["message"])
        self.onboarding.refresh_from_db()
        self.assertFalse(self.onboarding.identity_match_passed)

    @patch("student_onboarding.views.verify_id_same_card")
    def test_sides_only_unlocks_same_card_without_full_pass(self, verify):
        from student_onboarding.identity_verify import IdentityVerifyResult

        verify.return_value = IdentityVerifyResult(
            same_card=True,
            face_match=False,
            passed=False,
            reason="",
            front_sha256="a" * 64,
            back_sha256="b" * 64,
            face_sha256="",
        )

        response = self.client.post(
            "/api/student-onboarding/me/verify-identity/",
            {
                "check": "same_card",
                "id_document": a_document("front.pdf"),
                "id_document_back": a_document("back.pdf"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.identity_match_same_card)
        self.assertFalse(self.onboarding.identity_match_passed)
        self.assertFalse(self.onboarding.identity_match_face)

    @patch("student_onboarding.views.verify_id_same_card")
    def test_sides_only_blocks_camera_unlock_on_mismatch(self, verify):
        from student_onboarding.identity_verify import IdentityVerifyResult

        verify.return_value = IdentityVerifyResult(
            same_card=False,
            face_match=False,
            passed=False,
            reason="Different cards.",
            front_sha256="a" * 64,
            back_sha256="b" * 64,
            face_sha256="",
        )

        response = self.client.post(
            "/api/student-onboarding/me/verify-identity/",
            {
                "check": "same_card",
                "id_document": a_document("front.pdf"),
                "id_document_back": a_document("back.pdf"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.onboarding.refresh_from_db()
        self.assertFalse(self.onboarding.identity_match_same_card)
        self.assertFalse(self.onboarding.identity_match_passed)
