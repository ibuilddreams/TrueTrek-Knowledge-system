"""The student application's endpoints: who may call them, and when."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from student_onboarding.models import StudentGuardian, StudentOnboarding
from student_onboarding.options import UNDECIDED_INTEREST
from student_onboarding.services import (
    MAX_GUARDIANS,
    start_onboarding_for_signup,
    submit_onboarding,
)

from .factories import (
    ABOUT,
    MINOR_BIRTH_DATE,
    TempMediaMixin,
    a_document,
    a_video,
    add_document,
    add_guardian,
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

    def test_a_teacher_is_told_nothing_is_required(self):
        self.as_user(make_teacher())

        response = self.client.get("/api/student-onboarding/status/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["data"]["requires_onboarding"])

    def test_an_admin_enrolled_student_is_told_nothing_is_required(self):
        self.as_user(make_student(email="enrolled@example.com"))

        response = self.client.get("/api/student-onboarding/status/")

        self.assertFalse(response.data["data"]["requires_onboarding"])

    def test_an_applicant_is_told_the_wizard_owns_the_screen(self):
        applicant = self.as_user(make_applicant())
        start_onboarding_for_signup(applicant)

        data = self.client.get("/api/student-onboarding/status/").data["data"]

        self.assertTrue(data["requires_onboarding"])
        self.assertFalse(data["can_access_portal"])

    def test_it_is_closed_to_anonymous_visitors(self):
        response = self.client.get("/api/student-onboarding/status/")
        self.assertEqual(response.status_code, 401)


class OptionsEndpointTests(ApiTestCase):
    def test_it_serves_both_lists_the_form_is_built_from(self):
        self.as_user(make_applicant())

        response = self.client.get("/api/student-onboarding/options/")

        self.assertEqual(response.status_code, 200)
        data = response.data["data"]
        self.assertIn(UNDECIDED_INTEREST, data["interests"])
        self.assertTrue(data["grades"])
        self.assertIn("label", data["grades"][0])


class MyApplicationTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def test_an_account_with_no_application_gets_a_404(self):
        self.as_user(make_student(email="enrolled@example.com"))

        response = self.client.get("/api/student-onboarding/me/")

        self.assertEqual(response.status_code, 404)

    def test_a_teacher_is_refused(self):
        self.as_user(make_teacher())

        self.assertEqual(
            self.client.get("/api/student-onboarding/me/").status_code, 403
        )

    def test_a_step_saves_and_records_where_they_got_to(self):
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {
                "step": StudentOnboarding.Step.EDUCATION,
                "date_of_birth": MINOR_BIRTH_DATE.isoformat(),
                "country": "United States",
                "about": ABOUT,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.country, "United States")
        self.assertEqual(self.onboarding.step, StudentOnboarding.Step.EDUCATION)

    def test_a_state_is_stored_in_one_case_and_is_never_required(self):
        """The browser offers the USPS codes and sends one; what has to hold
        here is that "ga" and "GA" are not two places in a reviewer's queue,
        and that an application with no state at all is still a complete one —
        a field added underneath a draft must not make it unsubmittable."""
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {"country": "United States", "state": "ga"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.state, "GA")
        self.assertEqual(response.data["data"]["state"], "GA")

        blank = self.client.patch(
            "/api/student-onboarding/me/", {"state": ""}, format="json"
        )

        self.assertEqual(blank.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.state, "")

    def test_the_read_payload_answers_whether_a_guardian_is_needed(self):
        self.client.patch(
            "/api/student-onboarding/me/",
            {"date_of_birth": MINOR_BIRTH_DATE.isoformat()},
            format="json",
        )

        data = self.client.get("/api/student-onboarding/me/").data["data"]

        self.assertEqual(data["age"], 15)
        self.assertTrue(data["is_minor"])

    def test_a_birthday_in_the_future_is_refused(self):
        """The field the guardian requirement turns on, so a typo here is the
        one input error that could waive it."""
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {"date_of_birth": "2999-01-01"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_a_phone_number_that_cannot_be_dialled_is_refused(self):
        """Optional, but a number somebody typed has to be one that can be
        rung — the error is otherwise invisible until a team member tries.

        The browser's field cannot produce any of these (it renders the `+1`
        itself and takes ten digits), which is exactly why they are pinned
        here: the field is not the only way into this endpoint.
        """
        for number, why in [
            ("404 555 0137", "no country code"),
            ("+1 404-555-013", "a digit short"),
            ("33212312312312312312", "a wall of digits"),
            ("+44 7700 900123", "eleven digits, but not a US number"),
        ]:
            with self.subTest(why=why):
                response = self.client.patch(
                    "/api/student-onboarding/me/",
                    {"phone_number": number},
                    format="json",
                )
                self.assertEqual(response.status_code, 400)

    def test_a_full_phone_number_is_kept_exactly_as_typed(self):
        """Brackets, dashes and spaces are how people read their own number
        back, so only the digits are judged — the string is stored as
        written, and a reviewer reads a number they can dial."""
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {"phone_number": "+1 (404) 555-0137"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["phone_number"], "+1 (404) 555-0137")

    def test_the_shape_the_browser_sends_is_accepted(self):
        """`lib/phone.js::toStoredPhoneNumber` builds exactly this, so the
        two halves of the rule have to agree on it."""
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {"phone_number": "+1 404-555-0137"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    def test_leaving_the_phone_number_blank_is_fine(self):
        response = self.client.patch(
            "/api/student-onboarding/me/", {"phone_number": ""}, format="json"
        )

        self.assertEqual(response.status_code, 200)

    def test_a_grade_off_the_catalogs_axis_is_refused(self):
        response = self.client.patch(
            "/api/student-onboarding/me/", {"grade_level": 99}, format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_an_interest_that_is_not_on_offer_is_refused(self):
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {"interest_pathway": "The Wizardry Pathway"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_not_sure_yet_is_an_acceptable_answer(self):
        """A ten-year-old has no view on which of nine pathways they want, and
        an application that forced one would collect a guess."""
        response = self.client.patch(
            "/api/student-onboarding/me/",
            {"interest_pathway": UNDECIDED_INTEREST},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    def test_each_declaration_is_stamped_only_when_it_changes(self):
        self.client.patch(
            "/api/student-onboarding/me/",
            {"conduct_declaration_accepted": True},
            format="json",
        )
        self.onboarding.refresh_from_db()
        first_stamp = self.onboarding.conduct_declaration_accepted_at
        self.assertIsNotNone(first_stamp)
        # The identity one is separate and still unsigned.
        self.assertFalse(self.onboarding.identity_declaration_accepted)

        self.client.patch(
            "/api/student-onboarding/me/",
            {"conduct_declaration_accepted": True},
            format="json",
        )
        self.onboarding.refresh_from_db()
        self.assertEqual(
            self.onboarding.conduct_declaration_accepted_at, first_stamp
        )

    def test_a_video_upload_records_its_name_and_size(self):
        response = self.client.patch(
            "/api/student-onboarding/me/",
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
            "/api/student-onboarding/me/", {"city": "Changed"}, format="json"
        )

        self.assertEqual(response.status_code, 400)


class SubmitTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def test_an_incomplete_application_is_refused(self):
        response = self.client.post("/api/student-onboarding/me/submit/")

        self.assertEqual(response.status_code, 400)
        self.onboarding.refresh_from_db()
        self.assertEqual(
            self.onboarding.status, StudentOnboarding.ApplicationStatus.DRAFT
        )

    def test_a_complete_application_reaches_the_queue(self):
        complete_application(self.onboarding)

        response = self.client.post("/api/student-onboarding/me/submit/")

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertEqual(
            self.onboarding.status, StudentOnboarding.ApplicationStatus.SUBMITTED
        )

    def test_it_cannot_be_submitted_twice(self):
        complete_application(self.onboarding)
        self.client.post("/api/student-onboarding/me/submit/")

        response = self.client.post("/api/student-onboarding/me/submit/")

        self.assertEqual(response.status_code, 400)


class GuardianTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def _post(self, **overrides):
        payload = {
            "full_name": "Dana Rivers",
            "relationship": StudentGuardian.Relationship.PARENT,
            "email": "dana.rivers@example.com",
        }
        payload.update(overrides)
        return self.client.post(
            "/api/student-onboarding/me/guardians/", payload, format="json"
        )

    def test_an_entry_is_accepted(self):
        self.assertEqual(self._post().status_code, 201)

    def test_the_first_guardian_added_is_who_we_write_to(self):
        created = self._post().data["data"]
        self.assertTrue(created["is_primary"])

    def test_a_guardian_at_the_applicants_own_address_is_refused(self):
        """The one piece of this flow that is trivially faked, and trivially
        caught: a guardian's inbox is the only thing on a student's
        application the applicant does not control."""
        response = self._post(email=self.applicant.email)

        self.assertEqual(response.status_code, 400)

    def test_the_check_ignores_case(self):
        response = self._post(email=self.applicant.email.upper())

        self.assertEqual(response.status_code, 400)

    def test_the_same_adult_twice_is_refused(self):
        self._post()

        self.assertEqual(self._post(full_name="D. Rivers").status_code, 400)

    def test_a_name_and_an_email_are_both_required(self):
        self.assertEqual(self._post(full_name="").status_code, 400)
        self.assertEqual(self._post(email="").status_code, 400)

    def test_the_list_is_capped(self):
        for index in range(MAX_GUARDIANS):
            self._post(full_name=f"Adult {index}", email=f"adult{index}@example.com")

        self.assertEqual(
            self._post(full_name="One too many", email="extra@example.com").status_code,
            400,
        )

    def test_asking_to_be_primary_takes_it_over(self):
        first = self._post().data["data"]
        second = self._post(
            full_name="Sam Rivers", email="sam@example.com"
        ).data["data"]

        response = self.client.patch(
            f"/api/student-onboarding/me/guardians/{second['id']}/",
            {"is_primary": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["data"]["is_primary"])
        self.assertFalse(
            StudentGuardian.objects.get(pk=first["id"]).is_primary
        )

    def test_another_applicants_entry_is_a_404_not_a_403(self):
        other = make_applicant(email="other@example.com")
        theirs = add_guardian(start_onboarding_for_signup(other))

        response = self.client.delete(
            f"/api/student-onboarding/me/guardians/{theirs.pk}/"
        )

        self.assertEqual(response.status_code, 404)

    @patch("student_onboarding.serializers.verify_id_and_face")
    def test_an_adults_own_evidence_travels_with_the_entry(self, verify):
        """For a minor applicant this row *is* the identity evidence — the
        adult's tick, front and back of their ID, their face video and their
        note — so it has to arrive in one request rather than needing a
        second one nothing calls. Gemini must pass same-card + face match."""
        from student_onboarding.identity_verify import IdentityVerifyResult

        verify.return_value = IdentityVerifyResult(
            same_card=True,
            face_match=True,
            passed=True,
            reason="",
            front_sha256="f" * 64,
            back_sha256="b" * 64,
            face_sha256="c" * 64,
        )
        response = self.client.post(
            "/api/student-onboarding/me/guardians/",
            {
                "full_name": "Dana Rivers",
                "relationship": StudentGuardian.Relationship.PARENT,
                "email": "dana.rivers@example.com",
                "identity_confirmed": "true",
                "verification_comment": "I am her mother.",
                "id_document": a_document("dana-license-front.pdf"),
                "id_document_back": a_document("dana-license-back.pdf"),
                "face_video": a_video("dana-face.mp4"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        entry = response.data["data"]
        self.assertTrue(entry["identity_confirmed"])
        self.assertTrue(entry["has_id_document"])
        self.assertTrue(entry["has_id_document_back"])
        self.assertTrue(entry["has_face_video"])
        self.assertTrue(entry["identity_match_passed"])
        self.assertTrue(entry["is_verified_adult"])
        self.assertEqual(entry["id_document_name"], "dana-license-front.pdf")
        self.assertEqual(entry["id_document_back_name"], "dana-license-back.pdf")
        self.assertEqual(entry["face_video_name"], "dana-face.mp4")
        self.assertEqual(entry["verification_comment"], "I am her mother.")
        # Stamped with the moment, because what it is for is being produced
        # later.
        self.assertIsNotNone(entry["identity_confirmed_at"])

    def test_a_tick_without_an_id_is_not_evidence(self):
        """Either half alone proves nothing: a tick with no document is a
        claim, and a document with no tick may have been uploaded by the
        applicant."""
        entry = self._post(identity_confirmed=True).data["data"]

        self.assertTrue(entry["identity_confirmed"])
        self.assertFalse(entry["is_verified_adult"])

    def test_a_guardians_phone_number_is_held_to_the_same_rule(self):
        self.assertEqual(self._post(phone_number="404 555 0137").status_code, 400)
        self.assertEqual(self._post(phone_number="+1 404-555-0137").status_code, 201)

    def test_clearing_the_last_primary_hands_the_flag_on(self):
        """An application with guardians and no primary is one where
        "contact the parent" resolves to nobody."""
        first = self._post().data["data"]
        self._post(full_name="Sam Rivers", email="sam@example.com")

        response = self.client.patch(
            f"/api/student-onboarding/me/guardians/{first['id']}/",
            {"is_primary": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            StudentGuardian.objects.filter(
                onboarding=self.onboarding, is_primary=True
            ).count(),
            1,
        )


class DocumentTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.applicant = self.as_user(make_applicant())
        self.onboarding = start_onboarding_for_signup(self.applicant)

    def test_a_government_id_uploads(self):
        response = self.client.post(
            "/api/student-onboarding/me/documents/",
            {
                "document_type": "GOVERNMENT_ID",
                "title": "Driver's license",
                "document": a_document("license-front.pdf"),
                "document_back": a_document("license-back.pdf"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.onboarding.documents.count(), 1)
        entry = response.data["data"]
        self.assertTrue(entry["has_document_back"])
        self.assertTrue(entry["is_complete_id"])

    def test_a_government_id_without_the_back_is_refused(self):
        response = self.client.post(
            "/api/student-onboarding/me/documents/",
            {
                "document_type": "GOVERNMENT_ID",
                "title": "Driver's license",
                "document": a_document("license-front.pdf"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("document_back", response.data.get("data", {}))

    def test_an_unreadable_file_type_is_refused(self):
        response = self.client.post(
            "/api/student-onboarding/me/documents/",
            {
                "document_type": "TRANSCRIPT",
                "title": "Report card",
                "document": a_document("report.exe"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)

    def test_another_applicants_document_is_a_404_not_a_403(self):
        other = make_applicant(email="other@example.com")
        theirs = add_document(start_onboarding_for_signup(other))

        response = self.client.delete(
            f"/api/student-onboarding/me/documents/{theirs.pk}/"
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
            self.client.get("/api/student-onboarding/admin/").status_code, 403
        )

    def test_the_queue_lists_the_application_with_its_evidence_counts(self):
        self.as_user(self.admin)

        row = self.client.get("/api/student-onboarding/admin/").data["data"]["results"][0]

        self.assertEqual(row["student_email"], self.applicant.email)
        self.assertEqual(row["documents_count"], 1)
        self.assertEqual(row["guardians_count"], 1)
        self.assertTrue(row["has_verification_video"])
        self.assertTrue(row["guardian_consent_accepted"])
        # The entry neither sibling queue has: whether the guardian column
        # being empty would be a gap or simply not apply.
        self.assertTrue(row["is_minor"])
        self.assertEqual(row["grade_level_display"], "Grade 9")

    def test_evidence_counts_do_not_multiply_each_other(self):
        """Two counts over two joins multiply without `distinct=True`."""
        add_guardian(
            self.onboarding, full_name="Sam Rivers", email="sam@example.com",
            is_primary=False,
        )
        add_document(self.onboarding, title="Report card", document_type="TRANSCRIPT")
        add_document(self.onboarding, title="Coach letter", document_type="RECOMMENDATION")
        self.as_user(self.admin)

        row = self.client.get("/api/student-onboarding/admin/").data["data"]["results"][0]

        self.assertEqual(row["guardians_count"], 2)
        self.assertEqual(row["documents_count"], 3)
        # The second adult is verified too, since `add_guardian` attaches an
        # ID — so this count is also exposed to the same multiplication.
        self.assertEqual(row["verified_guardians_count"], 2)

    def test_the_queue_counts_only_adults_who_are_actually_evidence(self):
        """A contact row is not identity evidence, and the queue's chip reads
        this rather than the plain guardian count."""
        add_guardian(
            self.onboarding,
            full_name="Sam Rivers",
            email="sam@example.com",
            is_primary=False,
            identity_confirmed=False,
            id_document=None,
        )
        self.as_user(self.admin)

        row = self.client.get("/api/student-onboarding/admin/").data["data"]["results"][0]

        self.assertEqual(row["guardians_count"], 2)
        self.assertEqual(row["verified_guardians_count"], 1)

    def test_the_status_filter_takes_several_statuses_at_once(self):
        drafting = make_applicant(email="drafting@example.com")
        start_onboarding_for_signup(drafting)
        self.as_user(self.admin)

        awaiting = self.client.get(
            "/api/student-onboarding/admin/?status=SUBMITTED,UNDER_REVIEW"
        ).data["data"]
        self.assertEqual(awaiting["count"], 1)

        drafts = self.client.get(
            "/api/student-onboarding/admin/?status=DRAFT,CHANGES_REQUESTED"
        ).data["data"]
        self.assertEqual(drafts["count"], 1)

    def test_the_summary_totals_what_is_waiting(self):
        self.as_user(self.admin)

        data = self.client.get("/api/student-onboarding/admin/summary/").data["data"]

        self.assertEqual(data["AWAITING_REVIEW"], 1)
        self.assertEqual(data["TOTAL"], 1)

    def test_search_finds_an_applicant_by_their_guardians_name(self):
        """A parent writing in gives their own name, not the applicant's."""
        self.as_user(self.admin)

        data = self.client.get(
            "/api/student-onboarding/admin/?search=Dana"
        ).data["data"]

        self.assertEqual(data["count"], 1)

    def test_search_does_not_duplicate_a_row_per_guardian(self):
        add_guardian(
            self.onboarding, full_name="Dana Smith", email="dana.smith@example.com",
            is_primary=False,
        )
        self.as_user(self.admin)

        data = self.client.get(
            "/api/student-onboarding/admin/?search=Dana"
        ).data["data"]

        self.assertEqual(data["count"], 1)

    def test_a_nonsense_grade_filter_does_not_break_the_queue(self):
        self.as_user(self.admin)

        response = self.client.get("/api/student-onboarding/admin/?grade=ninth")

        self.assertEqual(response.status_code, 200)


class AdminDecisionTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.applicant = make_applicant()
        self.onboarding = complete_application(
            start_onboarding_for_signup(self.applicant)
        )
        submit_onboarding(self.onboarding)
        self.url = f"/api/student-onboarding/admin/{self.onboarding.pk}/"

    def test_approving_opens_the_account_up(self):
        self.as_user(self.admin)

        response = self.client.patch(self.url, {"status": "APPROVED"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_approved)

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
            self.url,
            {"status": "REJECTED", "review_notes": "Changed my mind"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_rejecting_deletes_the_account_and_leaves_nothing_to_reopen(self):
        """The refusal and the account go together, so a rejection is as
        final as an approval and in the opposite direction — which is why
        anything an applicant could fix is sent back for changes instead."""
        self.as_user(self.admin)

        response = self.client.patch(
            self.url,
            {"status": "REJECTED", "review_notes": "Not this time."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(UserModel.objects.filter(pk=self.applicant.pk).exists())
        self.assertFalse(
            StudentOnboarding.objects.filter(pk=self.onboarding.pk).exists()
        )

        # And the queue no longer holds it, so there is nothing to reopen.
        again = self.client.patch(
            self.url,
            {"status": "CHANGES_REQUESTED", "review_notes": "Send a clearer photo."},
            format="json",
        )
        self.assertEqual(again.status_code, 404)

    def test_a_draft_is_not_reviewable(self):
        drafting = make_applicant(email="drafting@example.com")
        draft = start_onboarding_for_signup(drafting)
        self.as_user(self.admin)

        response = self.client.patch(
            f"/api/student-onboarding/admin/{draft.pk}/",
            {"status": "APPROVED"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_an_applicant_cannot_review_their_own_application(self):
        self.as_user(self.applicant)

        response = self.client.patch(self.url, {"status": "APPROVED"}, format="json")

        self.assertEqual(response.status_code, 403)


# The pre-Stripe checkout endpoints these exercise now refuse while a
# payment gateway is configured (`payments.gating`), because they grant
# outright. The services behind them are unchanged and are what
# `payments.services.fulfil_payment` calls once the money has arrived, so
# the gate is switched off here and these go on proving that fulfilment.
# `payments/tests/test_payments.py::LegacyCheckoutGateTests` proves the gate.
@override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
class JoiningTheProgrammeTests(ApiTestCase):
    """The single door approval actually decides."""

    def setUp(self):
        super().setUp()
        self.applicant = make_applicant()
        self.onboarding = complete_application(
            start_onboarding_for_signup(self.applicant)
        )
        submit_onboarding(self.onboarding)

    def test_an_unapproved_applicant_cannot_buy_a_course(self):
        self.as_user(self.applicant)

        response = self.client.post(
            "/api/enrollments/purchase/", {"course_ids": [1]}, format="json"
        )

        self.assertEqual(response.status_code, 403)

    def test_an_unapproved_applicant_cannot_check_out_a_pathway(self):
        self.as_user(self.applicant)

        response = self.client.post(
            "/api/pathways/checkout/", {"pathway_ids": [1]}, format="json"
        )

        self.assertEqual(response.status_code, 403)

    def test_an_unapproved_applicant_cannot_check_out_a_membership(self):
        self.as_user(self.applicant)

        response = self.client.post(
            "/api/memberships/checkout/",
            {"plan": "PERSONAL", "interval": "MONTHLY"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_an_unapproved_applicant_cannot_start_a_stripe_checkout(self):
        """The door that actually matters now.

        The three above are the pre-Stripe endpoints, which a configured
        gateway refuses outright; this is the one a student reaches from a Buy
        button, and approval has to be checked there too — otherwise an
        undecided applicant could pay for a course they are not yet allowed to
        join.
        """
        self.as_user(self.applicant)

        response = self.client.post(
            "/api/payments/checkout/",
            {"kind": "COURSE", "course_ids": [1]},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_a_student_who_never_applied_is_unaffected(self):
        """Every student an admin created, invited or seeded."""
        self.as_user(make_student(email="enrolled@example.com"))

        response = self.client.post(
            "/api/enrollments/purchase/", {"course_ids": [1]}, format="json"
        )

        # Refused for not finding course 1, never for needing approval.
        self.assertNotEqual(response.status_code, 403)


class SignupTests(ApiTestCase):
    """What the public form's student option now creates."""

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

    def test_applying_as_a_student_opens_a_draft_application(self):
        response = self._signup("STUDENT", "sam@example.com")

        self.assertEqual(response.status_code, 201)
        user = UserModel.objects.get(email="sam@example.com")
        self.assertEqual(user.role, UserModel.Roles.STUDENT)
        onboarding = StudentOnboarding.objects.get(user=user)
        self.assertEqual(onboarding.status, StudentOnboarding.ApplicationStatus.DRAFT)
        self.assertEqual(onboarding.step, StudentOnboarding.Step.PROFILE)
        self.assertTrue(onboarding.verification_code)

    def test_a_teacher_signup_creates_no_student_application(self):
        self._signup("TEACHER", "tess@example.com")

        user = UserModel.objects.get(email="tess@example.com")
        self.assertFalse(StudentOnboarding.objects.filter(user=user).exists())

    def test_an_advisor_signup_creates_no_student_application(self):
        self._signup("ADVISOR", "ada@example.com")

        user = UserModel.objects.get(email="ada@example.com")
        self.assertFalse(StudentOnboarding.objects.filter(user=user).exists())
