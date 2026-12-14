"""The whole advisor journey, end to end through the API.

Signup, six steps, submit, review, approval — the path a real applicant takes,
exercised as the browser exercises it. The unit tests pin the rules; this pins
that the rules compose into something somebody can actually finish.
"""

from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from rest_framework.test import APIClient

from advisor_onboarding.models import AdvisorOnboarding
from instructors.models import InstructorProfile
from teacher_onboarding.services import can_teach
from users.verification import build_verification_link

from .factories import (
    A_CATEGORY,
    ADVISORY_STATEMENT,
    BIO,
    TempMediaMixin,
    a_document,
    a_video,
    make_admin,
)

UserModel = get_user_model()

APPLICANT_EMAIL = "sam.rivers@example.com"


class AdvisorJourneyTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()

    def _signup(self):
        response = self.client.post(
            "/api/auth/signup/",
            {
                "username": "samrivers",
                "first_name": "Sam",
                "last_name": "Rivers",
                "email": APPLICANT_EMAIL,
                "password": "StrongPass123!",
                "role": "ADVISOR",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        user = UserModel.objects.get(email=APPLICANT_EMAIL)
        self.client.force_authenticate(user=user)
        return user

    def test_an_advisor_can_sign_up_apply_and_be_approved(self):
        user = self._signup()

        # The portal is closed to them: the wizard owns the screen.
        status_data = self.client.get("/api/advisor-onboarding/status/").data["data"]
        self.assertTrue(status_data["requires_onboarding"])
        self.assertFalse(status_data["can_access_portal"])
        # And nothing a review would unlock is open yet.
        self.assertFalse(can_teach(user))

        application = self.client.get("/api/advisor-onboarding/me/").data["data"]
        code = application["verification_code"]
        self.assertTrue(code)

        # --- Step 1: profile. `highest_qualification` is deliberately left
        # blank: a licence and a track record are what place an advisor, so
        # the step sends an empty string and the server must accept it.
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {
                "step": "EXPERTISE",
                "headline": "Sports lawyer advising athletes on NIL deals",
                "bio": BIO,
                "current_role": "Partner",
                "current_organization": "Hill & Reyes LLP",
                "country": "United States",
                "state": "GA",
                "highest_qualification": "",
                "years_of_experience": 12,
                "linkedin_url": "https://linkedin.com/in/samrivers",
                "portfolio_url": "",
                "public_video_url": "",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)

        # --- Step 2: the seat they want.
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {
                "step": "PRACTICE",
                "advisory_category": A_CATEGORY,
                "expertise": ["Contracts", "NIL deals"],
                "advisory_statement": ADVISORY_STATEMENT,
                "availability": "REGULAR",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)

        # --- Step 3: somewhere checkable.
        response = self.client.post(
            "/api/advisor-onboarding/me/practice/",
            {
                "practice_type": "FIRM",
                "organization": "Hill & Reyes LLP",
                "role": "Partner",
                "registration_number": "BAR-99821",
                "regulator": "State Bar of Georgia",
                "is_current": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.client.patch(
            "/api/advisor-onboarding/me/", {"step": "CREDENTIALS"}, format="json"
        )

        # --- Step 4: a qualifying document.
        response = self.client.post(
            "/api/advisor-onboarding/me/credentials/",
            {
                "credential_type": "LICENSE",
                "title": "State bar admission",
                "document": a_document(),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)

        # Still incomplete — the video and both declarations are outstanding.
        application = self.client.get("/api/advisor-onboarding/me/").data["data"]
        self.assertFalse(application["is_complete"])

        # --- Step 5: the video and the two declarations, as multipart.
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {
                "step": "REVIEW",
                "verification_video": a_video(),
                "identity_declaration_accepted": "true",
                "safeguarding_declaration_accepted": "true",
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 200, response.data)

        # --- Step 5b: the one requirement that is not about the application's
        # contents. Signing up mailed a link; opening it is what proves the
        # address the decision will be sent to, and until it is opened the
        # checklist says so.
        before_confirming = self.client.get("/api/advisor-onboarding/me/").data["data"]
        self.assertEqual(
            before_confirming["missing_requirements"],
            ["Confirm your email address — we sent you a link when you signed up."],
        )

        query = parse_qs(urlparse(build_verification_link(user)).query)
        confirmed = APIClient().post(
            "/api/auth/verify-email/",
            {"uid": query["uid"][0], "token": query["token"][0]},
            format="json",
        )
        self.assertEqual(confirmed.status_code, 200, confirmed.data)
        user.refresh_from_db()
        self.assertTrue(user.is_verified)

        # --- Step 6: nothing left, so the submit the screen offers is one the
        # server accepts.
        application = self.client.get("/api/advisor-onboarding/me/").data["data"]
        self.assertEqual(application["missing_requirements"], [])
        self.assertTrue(application["is_complete"])

        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post("/api/advisor-onboarding/me/submit/")
        self.assertEqual(response.status_code, 200, response.data)
        # The receipt that says it landed.
        self.assertEqual(len(mail.outbox), 1)

        # Submitting opens the portal; it does not approve anything.
        status_data = self.client.get("/api/advisor-onboarding/status/").data["data"]
        self.assertTrue(status_data["can_access_portal"])
        self.assertFalse(status_data["is_approved"])
        user.refresh_from_db()
        self.assertFalse(user.is_advisor)

        # --- An admin reads it and approves.
        admin = make_admin()
        self.client.force_authenticate(user=admin)
        queue = self.client.get(
            "/api/advisor-onboarding/admin/?status=SUBMITTED,UNDER_REVIEW"
        ).data["data"]
        self.assertEqual(queue["count"], 1)
        application_id = queue["results"][0]["id"]

        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                f"/api/advisor-onboarding/admin/{application_id}/",
                {"status": "APPROVED", "review_notes": "Checked the bar number."},
                format="json",
            )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(mail.outbox), 1)

        # --- Which is what makes them an advisor.
        user.refresh_from_db()
        self.assertTrue(user.is_advisor)
        profile = InstructorProfile.objects.get(user=user)
        self.assertEqual(profile.headline, "Sports lawyer advising athletes on NIL deals")
        self.assertEqual(profile.skills[0], A_CATEGORY)
        # The verification video is evidence, never a trailer.
        self.assertEqual(profile.intro_video_url, "")

        self.client.force_authenticate(user=user)
        status_data = self.client.get("/api/advisor-onboarding/status/").data["data"]
        self.assertTrue(status_data["is_approved"])

    def test_changes_requested_reopens_the_application_and_it_can_be_resent(self):
        user = self._signup()
        onboarding = AdvisorOnboarding.objects.get(user=user)

        from .factories import complete_application

        complete_application(onboarding)
        self.client.post("/api/advisor-onboarding/me/submit/")

        admin = make_admin()
        self.client.force_authenticate(user=admin)
        self.client.patch(
            f"/api/advisor-onboarding/admin/{onboarding.pk}/",
            {
                "status": "CHANGES_REQUESTED",
                "review_notes": "Which register is that number on?",
            },
            format="json",
        )

        # Back with the applicant, editable, and the wizard owns the screen
        # again — reopened at the first step rather than on the review screen.
        self.client.force_authenticate(user=user)
        application = self.client.get("/api/advisor-onboarding/me/").data["data"]
        self.assertTrue(application["can_edit"])
        self.assertEqual(application["step"], "PROFILE")
        self.assertEqual(application["review_notes"], "Which register is that number on?")

        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {"headline": "Sports lawyer, Georgia bar"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post("/api/advisor-onboarding/me/submit/")
        self.assertEqual(response.status_code, 200)
        onboarding.refresh_from_db()
        # A resubmission answers the previous decision, so the old notes stop
        # applying the moment it goes back in the queue.
        self.assertEqual(onboarding.review_notes, "")
