"""The advisor application's endpoints: who may call them, and when."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from advisor_onboarding.categories import ADVISORY_CATEGORIES
from advisor_onboarding.models import AdvisorOnboarding, AdvisorPractice
from advisor_onboarding.services import (
    MAX_PRACTICES,
    start_onboarding_for_signup,
    submit_onboarding,
)

from .factories import (
    A_CATEGORY,
    ADVISORY_STATEMENT,
    BIO,
    TempMediaMixin,
    a_document,
    a_video,
    add_credential,
    add_practice,
    complete_application,
    make_admin,
    make_applicant,
    make_student,
    make_teacher,
)

UserModel = get_user_model()


class ApiTestCase(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()

    def as_user(self, user):
        self.client.force_authenticate(user=user)
        return user


class StatusEndpointTests(ApiTestCase):
    """Every portal asks this on load, so it answers everybody."""

    def test_a_student_is_told_nothing_is_required(self):
        self.as_user(make_student())

        response = self.client.get("/api/advisor-onboarding/status/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["data"]["requires_onboarding"])

    def test_an_appointed_advisor_is_told_nothing_is_required(self):
        self.as_user(make_teacher(is_advisor=True))

        response = self.client.get("/api/advisor-onboarding/status/")

        self.assertFalse(response.data["data"]["requires_onboarding"])

    def test_an_applicant_is_told_the_wizard_owns_the_screen(self):
        applicant = self.as_user(make_applicant())
        start_onboarding_for_signup(applicant)

        data = self.client.get("/api/advisor-onboarding/status/").data["data"]

        self.assertTrue(data["requires_onboarding"])
        self.assertFalse(data["can_access_portal"])

    def test_it_is_closed_to_anonymous_visitors(self):
        response = self.client.get("/api/advisor-onboarding/status/")
        self.assertEqual(response.status_code, 401)


class CategoryEndpointTests(ApiTestCase):
    def test_it_serves_the_specialities_derived_from_the_council(self):
        self.as_user(make_applicant())

        response = self.client.get("/api/advisor-onboarding/categories/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["categories"], ADVISORY_CATEGORIES)


class MyApplicationTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def test_an_account_with_no_application_gets_a_404(self):
        self.as_user(make_teacher(email="appointed@example.com", is_advisor=True))

        response = self.client.get("/api/advisor-onboarding/me/")

        self.assertEqual(response.status_code, 404)

    def test_a_student_is_refused(self):
        self.as_user(make_student())

        self.assertEqual(
            self.client.get("/api/advisor-onboarding/me/").status_code, 403
        )

    def test_a_step_saves_and_records_where_they_got_to(self):
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {
                "step": AdvisorOnboarding.Step.EXPERTISE,
                "headline": "Sports lawyer",
                "bio": BIO,
                "current_role": "Partner",
                "current_organization": "Hill & Reyes LLP",
                "years_of_experience": 12,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.headline, "Sports lawyer")
        self.assertEqual(self.onboarding.step, AdvisorOnboarding.Step.EXPERTISE)

    def test_a_speciality_off_the_roster_is_refused(self):
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {"advisory_category": "Dark arts"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_a_speciality_on_the_roster_is_accepted(self):
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {"advisory_category": A_CATEGORY},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    def test_each_declaration_is_stamped_only_when_it_changes(self):
        self.client.patch(
            "/api/advisor-onboarding/me/",
            {"safeguarding_declaration_accepted": True},
            format="json",
        )
        self.onboarding.refresh_from_db()
        first_stamp = self.onboarding.safeguarding_declaration_accepted_at
        self.assertIsNotNone(first_stamp)
        # The identity one is separate and still unsigned.
        self.assertFalse(self.onboarding.identity_declaration_accepted)

        self.client.patch(
            "/api/advisor-onboarding/me/",
            {"safeguarding_declaration_accepted": True},
            format="json",
        )
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.safeguarding_declaration_accepted_at, first_stamp)

    def test_a_video_upload_records_its_name_and_size(self):
        response = self.client.patch(
            "/api/advisor-onboarding/me/",
            {"verification_video": a_video()},
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.verification_video)
        self.assertEqual(self.onboarding.verification_video_name, "verification.mp4")

    def test_it_cannot_be_edited_once_it_is_with_the_review_team(self):
        complete_application(self.onboarding)
        submit_onboarding(self.onboarding)

        response = self.client.patch(
            "/api/advisor-onboarding/me/", {"headline": "Changed"}, format="json"
        )

        self.assertEqual(response.status_code, 400)


class SubmitTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def test_an_incomplete_application_is_refused(self):
        response = self.client.post("/api/advisor-onboarding/me/submit/")

        self.assertEqual(response.status_code, 400)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.status, AdvisorOnboarding.ApplicationStatus.DRAFT)

    def test_a_complete_application_reaches_the_queue(self):
        complete_application(self.onboarding)

        response = self.client.post("/api/advisor-onboarding/me/submit/")

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertEqual(
            self.onboarding.status, AdvisorOnboarding.ApplicationStatus.SUBMITTED
        )

    def test_it_cannot_be_submitted_twice(self):
        complete_application(self.onboarding)
        self.client.post("/api/advisor-onboarding/me/submit/")

        response = self.client.post("/api/advisor-onboarding/me/submit/")

        self.assertEqual(response.status_code, 400)


class PracticeTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def _post(self, **overrides):
        payload = {
            "practice_type": AdvisorPractice.PracticeType.FIRM,
            "organization": "Hill & Reyes LLP",
            "role": "Partner",
            "profile_url": "https://example.com/people/test",
            "is_current": True,
        }
        payload.update(overrides)
        return self.client.post(
            "/api/advisor-onboarding/me/practice/", payload, format="json"
        )

    def test_an_entry_with_a_link_is_accepted(self):
        self.assertEqual(self._post().status_code, 201)

    def test_an_entry_with_a_registration_number_is_accepted(self):
        """A lawyer or an accountant may have no page of their own, so a
        public register is the other way of being checkable."""
        response = self._post(
            profile_url="",
            registration_number="BAR-12345",
            regulator="State Bar of Georgia",
        )

        self.assertEqual(response.status_code, 201)

    def test_an_entry_a_reviewer_cannot_check_is_refused(self):
        response = self._post(profile_url="", registration_number="")

        self.assertEqual(response.status_code, 400)

    def test_a_registration_number_must_say_who_issued_it(self):
        response = self._post(profile_url="", registration_number="BAR-12345")

        self.assertEqual(response.status_code, 400)

    def test_the_organisation_and_the_role_are_both_required(self):
        self.assertEqual(self._post(organization="").status_code, 400)
        self.assertEqual(self._post(role="").status_code, 400)

    def test_the_same_entry_twice_is_refused(self):
        self._post()

        self.assertEqual(self._post().status_code, 400)

    def test_the_list_is_capped(self):
        for index in range(MAX_PRACTICES):
            self._post(organization=f"Firm {index}")

        self.assertEqual(self._post(organization="One too many").status_code, 400)

    def test_another_applicants_entry_is_a_404_not_a_403(self):
        other = make_applicant(email="other@example.com")
        theirs = add_practice(start_onboarding_for_signup(other))

        response = self.client.delete(
            f"/api/advisor-onboarding/me/practice/{theirs.pk}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_an_entry_can_be_marked_as_no_longer_current(self):
        created = self._post().data["data"]

        response = self.client.patch(
            f"/api/advisor-onboarding/me/practice/{created['id']}/",
            {"is_current": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["data"]["is_current"])


class CredentialTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def test_a_document_uploads(self):
        response = self.client.post(
            "/api/advisor-onboarding/me/credentials/",
            {
                "credential_type": "LICENSE",
                "title": "State bar admission",
                "document": a_document(),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.onboarding.credentials.count(), 1)

    def test_an_unreadable_file_type_is_refused(self):
        response = self.client.post(
            "/api/advisor-onboarding/me/credentials/",
            {
                "credential_type": "RESUME",
                "title": "CV",
                "document": a_document("cv.exe"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)

    def test_another_applicants_document_is_a_404_not_a_403(self):
        other = make_applicant(email="other@example.com")
        theirs = add_credential(start_onboarding_for_signup(other))

        response = self.client.delete(
            f"/api/advisor-onboarding/me/credentials/{theirs.pk}/"
        )

        self.assertEqual(response.status_code, 404)


class AdminQueueTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.applicant = make_applicant()
        self.onboarding = complete_application(
            start_onboarding_for_signup(self.applicant)
        )
        submit_onboarding(self.onboarding)

    def test_the_queue_is_admin_only(self):
        self.as_user(self.applicant)

        self.assertEqual(
            self.client.get("/api/advisor-onboarding/admin/").status_code, 403
        )

    def test_the_queue_lists_the_application_with_its_evidence_counts(self):
        self.as_user(self.admin)

        row = self.client.get("/api/advisor-onboarding/admin/").data["data"]["results"][0]

        self.assertEqual(row["advisor_email"], self.applicant.email)
        self.assertEqual(row["advisory_category"], A_CATEGORY)
        self.assertEqual(row["practices_count"], 1)
        self.assertEqual(row["credentials_count"], 1)
        self.assertTrue(row["has_verification_video"])
        self.assertTrue(row["safeguarding_declaration_accepted"])

    def test_evidence_counts_do_not_multiply_each_other(self):
        """Two counts over two joins multiply without `distinct=True`."""
        add_practice(self.onboarding, organization="Second firm")
        add_credential(self.onboarding, title="CV", credential_type="RESUME")
        add_credential(self.onboarding, title="LLB", credential_type="DEGREE")
        self.as_user(self.admin)

        row = self.client.get("/api/advisor-onboarding/admin/").data["data"]["results"][0]

        self.assertEqual(row["practices_count"], 2)
        self.assertEqual(row["credentials_count"], 3)

    def test_the_status_filter_takes_several_statuses_at_once(self):
        drafting = make_applicant(email="drafting@example.com")
        start_onboarding_for_signup(drafting)
        self.as_user(self.admin)

        awaiting = self.client.get(
            "/api/advisor-onboarding/admin/?status=SUBMITTED,UNDER_REVIEW"
        ).data["data"]
        self.assertEqual(awaiting["count"], 1)

        drafts = self.client.get(
            "/api/advisor-onboarding/admin/?status=DRAFT,CHANGES_REQUESTED"
        ).data["data"]
        self.assertEqual(drafts["count"], 1)

    def test_the_summary_totals_what_is_waiting(self):
        self.as_user(self.admin)

        data = self.client.get("/api/advisor-onboarding/admin/summary/").data["data"]

        self.assertEqual(data["AWAITING_REVIEW"], 1)
        self.assertEqual(data["TOTAL"], 1)

    def test_search_finds_an_applicant_by_their_speciality(self):
        self.as_user(self.admin)

        data = self.client.get(
            f"/api/advisor-onboarding/admin/?search={A_CATEGORY}"
        ).data["data"]

        self.assertEqual(data["count"], 1)


class AdminDecisionTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.applicant = make_applicant()
        self.onboarding = complete_application(
            start_onboarding_for_signup(self.applicant)
        )
        submit_onboarding(self.onboarding)
        self.url = f"/api/advisor-onboarding/admin/{self.onboarding.pk}/"

    def test_approving_turns_the_account_into_an_advisor(self):
        self.as_user(self.admin)

        response = self.client.patch(self.url, {"status": "APPROVED"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.applicant.refresh_from_db()
        self.assertTrue(self.applicant.is_advisor)

    def test_requesting_changes_without_notes_is_refused(self):
        self.as_user(self.admin)

        response = self.client.patch(
            self.url, {"status": "CHANGES_REQUESTED"}, format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_rejecting_without_notes_is_refused(self):
        self.as_user(self.admin)

        response = self.client.patch(self.url, {"status": "REJECTED"}, format="json")

        self.assertEqual(response.status_code, 400)

    def test_an_approved_application_can_no_longer_be_changed(self):
        self.as_user(self.admin)
        self.client.patch(self.url, {"status": "APPROVED"}, format="json")

        response = self.client.patch(
            self.url, {"status": "REJECTED", "review_notes": "Changed my mind"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejecting_a_signup_deletes_the_account(self):
        """A signup account exists for no reason but the application, so the
        refusal takes it — and with it the row an admin would have reopened.
        An upgrade applicant is the opposite case and is pinned in
        `test_teacher_upgrade`."""
        self.as_user(self.admin)

        response = self.client.patch(
            self.url, {"status": "REJECTED", "review_notes": "Not this time."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(UserModel.objects.filter(pk=self.applicant.pk).exists())
        self.assertFalse(
            AdvisorOnboarding.objects.filter(pk=self.onboarding.pk).exists()
        )

        again = self.client.patch(
            self.url,
            {"status": "CHANGES_REQUESTED", "review_notes": "Send the licence."},
            format="json",
        )
        self.assertEqual(again.status_code, 404)

    def test_a_draft_is_not_reviewable(self):
        drafting = make_applicant(email="drafting@example.com")
        draft = start_onboarding_for_signup(drafting)
        self.as_user(self.admin)

        response = self.client.patch(
            f"/api/advisor-onboarding/admin/{draft.pk}/",
            {"status": "APPROVED"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_an_applicant_cannot_review_their_own_application(self):
        self.as_user(self.applicant)

        response = self.client.patch(self.url, {"status": "APPROVED"}, format="json")

        self.assertEqual(response.status_code, 403)


class SignupTests(ApiTestCase):
    """What the public form's third option actually creates."""

    def _signup(self, role, email):
        return self.client.post(
            "/api/auth/signup/",
            {
                "username": email.split("@")[0],
                "first_name": "Sam",
                "last_name": "Rivers",
                "email": email,
                "password": "StrongPass123!",
                "role": role,
            },
            format="json",
        )

    def test_applying_as_an_advisor_creates_a_teacher_account_awaiting_review(self):
        response = self._signup("ADVISOR", "sam@example.com")

        self.assertEqual(response.status_code, 201)
        user = UserModel.objects.get(email="sam@example.com")
        self.assertEqual(user.role, UserModel.Roles.TEACHER)
        # The flag is a decision an admin makes, never something signup grants.
        self.assertFalse(user.is_advisor)
        self.assertTrue(AdvisorOnboarding.objects.filter(user=user).exists())
        self.assertFalse(hasattr(user, "teacher_onboarding"))

    def test_applying_as_a_teacher_still_creates_a_teacher_application(self):
        self._signup("TEACHER", "tess@example.com")

        user = UserModel.objects.get(email="tess@example.com")
        self.assertTrue(hasattr(user, "teacher_onboarding"))
        self.assertFalse(AdvisorOnboarding.objects.filter(user=user).exists())

    def test_a_student_signup_creates_neither(self):
        self._signup("STUDENT", "stu@example.com")

        user = UserModel.objects.get(email="stu@example.com")
        self.assertEqual(user.role, UserModel.Roles.STUDENT)
        self.assertFalse(AdvisorOnboarding.objects.filter(user=user).exists())

    def test_an_admin_account_cannot_be_asked_for(self):
        response = self._signup("ADMIN", "nope@example.com")

        self.assertEqual(response.status_code, 400)
