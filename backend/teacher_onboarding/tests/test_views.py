from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from rest_framework import status
from rest_framework.test import APITestCase

from teacher_onboarding.models import (
    TeacherCredential,
    TeacherOnboarding,
    TeachingPlatform,
)
from teacher_onboarding.services import (
    MAX_CREDENTIALS,
    MAX_TEACHING_PLATFORMS,
    start_onboarding_for_signup,
)
from teacher_onboarding.validators import MAX_DOCUMENT_SIZE_MB

from .factories import (
    BIO,
    VIDEO_BYTES,
    TempMediaMixin,
    a_document,
    a_video,
    add_credential,
    add_teaching_platform,
    complete_application,
    make_admin,
    make_student,
    make_teacher,
)

UserModel = get_user_model()

ME_URL = "/api/teacher-onboarding/me/"
SUBMIT_URL = "/api/teacher-onboarding/me/submit/"
CREDENTIALS_URL = "/api/teacher-onboarding/me/credentials/"
STATUS_URL = "/api/teacher-onboarding/status/"
TEACHING_URL = "/api/teacher-onboarding/me/teaching/"
ADMIN_URL = "/api/teacher-onboarding/admin/"
SUMMARY_URL = "/api/teacher-onboarding/admin/summary/"


class SignupCreatesApplicationTests(TempMediaMixin, APITestCase):
    """Signing up as a teacher is what puts an account into the queue."""

    def _signup(self, role, email):
        return self.client.post(
            "/api/auth/signup/",
            {
                "username": email.split("@")[0],
                "first_name": "New",
                "last_name": "Person",
                "email": email,
                "password": "StrongPass123!",
                "role": role,
            },
            format="json",
        )

    def test_a_teacher_signup_opens_a_draft_application(self):
        response = self._signup(UserModel.Roles.TEACHER, "newteacher@example.com")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        onboarding = TeacherOnboarding.objects.get(user__email="newteacher@example.com")
        self.assertEqual(onboarding.status, TeacherOnboarding.ApplicationStatus.DRAFT)
        self.assertEqual(onboarding.step, TeacherOnboarding.Step.PROFILE)

    def test_a_student_signup_opens_nothing(self):
        self._signup(UserModel.Roles.STUDENT, "newstudent@example.com")

        self.assertEqual(TeacherOnboarding.objects.count(), 0)


class AccessStatusViewTests(TempMediaMixin, APITestCase):
    def test_a_submitted_teacher_is_let_into_the_portal_unapproved(self):
        teacher = make_teacher("submitted@example.com")
        complete_application(start_onboarding_for_signup(teacher))
        self.client.force_authenticate(teacher)
        self.client.post(SUBMIT_URL)

        data = self.client.get(STATUS_URL).data["data"]

        self.assertTrue(data["requires_onboarding"])
        self.assertTrue(data["can_access_portal"])
        self.assertFalse(data["needs_action"])
        self.assertFalse(data["is_approved"])

    def test_a_pending_teacher_is_told_the_portal_is_closed(self):
        teacher = make_teacher()
        start_onboarding_for_signup(teacher)
        self.client.force_authenticate(teacher)

        data = self.client.get(STATUS_URL).data["data"]

        self.assertTrue(data["requires_onboarding"])
        self.assertFalse(data["can_access_portal"])
        self.assertEqual(data["status"], TeacherOnboarding.ApplicationStatus.DRAFT)

    def test_everyone_else_is_told_nothing_is_required(self):
        for user in (make_teacher(), make_student(), make_admin()):
            with self.subTest(role=user.role):
                self.client.force_authenticate(user)
                data = self.client.get(STATUS_URL).data["data"]
                self.assertFalse(data["requires_onboarding"])
                self.assertTrue(data["can_access_portal"])

    def test_a_guest_is_refused(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(STATUS_URL).status_code, status.HTTP_401_UNAUTHORIZED)


class MyApplicationViewTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.teacher = make_teacher()
        self.onboarding = start_onboarding_for_signup(self.teacher)
        self.client.force_authenticate(self.teacher)

    def test_fetching_returns_the_checklist_of_what_is_missing(self):
        response = self.client.get(ME_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertFalse(data["is_complete"])
        self.assertTrue(data["can_edit"])
        # Twelve with `EMAIL_VERIFICATION_REQUIRED` on, which is the default:
        # the eleven pieces of the application plus the confirmed address.
        # Eleven where a deployment turns the gate off. The eleventh is the
        # country, added in Dec 2026 beside the optional state.
        self.assertEqual(len(data["missing_requirements"]), 12)
        self.assertIn("Say which country you are in.", data["missing_requirements"])

    def test_saving_a_step_persists_it(self):
        response = self.client.patch(
            ME_URL,
            {
                "step": TeacherOnboarding.Step.EXPERTISE,
                "headline": "Secondary mathematics teacher",
                "bio": BIO,
                "highest_qualification": TeacherOnboarding.Qualification.MASTERS,
                "years_of_experience": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.headline, "Secondary mathematics teacher")
        self.assertEqual(self.onboarding.step, TeacherOnboarding.Step.EXPERTISE)

    def test_expertise_is_trimmed_deduplicated_and_capped(self):
        response = self.client.patch(
            ME_URL,
            {"expertise": ["  Algebra  ", "algebra", "Calculus", "   "]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.expertise, ["Algebra", "Calculus"])

    def test_too_many_subjects_are_refused(self):
        response = self.client.patch(
            ME_URL,
            {"expertise": [f"Subject {index}" for index in range(20)]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_unrealistic_experience_figure_is_refused(self):
        response = self.client.patch(ME_URL, {"years_of_experience": 300}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_uploading_a_verification_video_records_its_name_and_size(self):
        response = self.client.patch(
            ME_URL, {"verification_video": a_video()}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.verification_video)
        self.assertEqual(self.onboarding.verification_video_name, "verification.mp4")
        self.assertEqual(self.onboarding.verification_video_size, len(VIDEO_BYTES))
        self.assertIsNotNone(response.data["data"]["verification_video_url"])

    def test_the_application_carries_the_code_to_read_out(self):
        data = self.client.get(ME_URL).data["data"]

        self.assertEqual(data["verification_code"], self.onboarding.verification_code)
        self.assertFalse(data["identity_declaration_accepted"])

    def test_accepting_the_declaration_records_when_it_happened(self):
        response = self.client.patch(
            ME_URL, {"identity_declaration_accepted": True}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.identity_declaration_accepted)
        self.assertIsNotNone(self.onboarding.identity_declaration_accepted_at)

    def test_re_saving_the_step_does_not_move_when_they_signed(self):
        self.client.patch(ME_URL, {"identity_declaration_accepted": True}, format="json")
        self.onboarding.refresh_from_db()
        signed_at = self.onboarding.identity_declaration_accepted_at

        self.client.patch(
            ME_URL,
            {"identity_declaration_accepted": True, "step": TeacherOnboarding.Step.REVIEW},
            format="json",
        )

        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.identity_declaration_accepted_at, signed_at)

    def test_withdrawing_the_declaration_clears_its_moment(self):
        self.client.patch(ME_URL, {"identity_declaration_accepted": True}, format="json")

        self.client.patch(ME_URL, {"identity_declaration_accepted": False}, format="json")

        self.onboarding.refresh_from_db()
        self.assertFalse(self.onboarding.identity_declaration_accepted)
        self.assertIsNone(self.onboarding.identity_declaration_accepted_at)

    def test_an_unplayable_video_format_is_refused(self):
        response = self.client.patch(
            ME_URL,
            {
                "verification_video": SimpleUploadedFile(
                    "intro.avi", b"junk", content_type="video/avi"
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.onboarding.refresh_from_db()
        self.assertFalse(self.onboarding.verification_video)

    def test_removing_an_uploaded_video_clears_the_row(self):
        self.client.patch(ME_URL, {"verification_video": a_video()}, format="multipart")

        response = self.client.patch(
            ME_URL, {"remove_verification_video": True}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertFalse(self.onboarding.verification_video)
        self.assertEqual(self.onboarding.verification_video_name, "")
        self.assertIsNone(self.onboarding.verification_video_size)

    def test_the_code_cannot_be_written_by_the_applicant(self):
        # It is the one field on the application the applicant must not own:
        # a code they chose proves nothing about when the video was made.
        original = self.onboarding.verification_code

        self.client.patch(ME_URL, {"verification_code": "MINE-0000"}, format="json")

        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.verification_code, original)

    def test_a_submitted_application_cannot_be_edited(self):
        complete_application(self.onboarding)
        self.client.post(SUBMIT_URL)

        response = self.client.patch(ME_URL, {"headline": "Changed"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.onboarding.refresh_from_db()
        self.assertNotEqual(self.onboarding.headline, "Changed")

    def test_a_student_is_refused(self):
        self.client.force_authenticate(make_student())

        self.assertEqual(self.client.get(ME_URL).status_code, status.HTTP_403_FORBIDDEN)


class SubmitViewTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.teacher = make_teacher()
        self.onboarding = start_onboarding_for_signup(self.teacher)
        self.client.force_authenticate(self.teacher)

    def _complete(self):
        complete_application(self.onboarding)

    def test_an_incomplete_application_is_refused_and_says_why(self):
        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("headline", response.data["message"])
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.status, TeacherOnboarding.ApplicationStatus.DRAFT)

    def test_every_piece_of_evidence_is_required_on_its_own(self):
        """Each of these can be the only thing missing, and each one on its
        own is enough to hold the application back.

        The confirmed email address is in here with the four pieces of
        evidence because the submit endpoint treats it the same way: it is on
        `missing_requirements`, so the review step's checklist and this
        refusal can never disagree about it.
        """
        self._complete()
        cases = {
            "place you teach": lambda: self.onboarding.teaching_platforms.all().delete(),
            "degree certificate or your resume": (
                lambda: self.onboarding.credentials.all().delete()
            ),
            "verification video": lambda: TeacherOnboarding.objects.filter(
                pk=self.onboarding.pk
            ).update(verification_video=""),
            "declaration": lambda: TeacherOnboarding.objects.filter(
                pk=self.onboarding.pk
            ).update(identity_declaration_accepted=False),
            # An unconfirmed address is deliberately absent from this list:
            # whether it refuses a submit is `EMAIL_VERIFICATION_REQUIRED`,
            # off by default, and both sides of that switch are pinned in
            # `test_services.MissingRequirementsTests`.
        }

        for phrase, remove in cases.items():
            with self.subTest(missing=phrase):
                with transaction.atomic():
                    remove()
                    response = self.client.post(SUBMIT_URL)

                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn(phrase, response.data["message"])
                    transaction.set_rollback(True)

    def test_a_complete_application_is_queued(self):
        self._complete()

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["data"]["status"], TeacherOnboarding.ApplicationStatus.SUBMITTED
        )
        self.assertFalse(response.data["data"]["can_edit"])

    def test_submitting_twice_is_refused(self):
        self._complete()
        self.client.post(SUBMIT_URL)

        response = self.client.post(SUBMIT_URL)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CredentialViewTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.teacher = make_teacher()
        self.onboarding = start_onboarding_for_signup(self.teacher)
        self.client.force_authenticate(self.teacher)

    def _upload(self, **overrides):
        payload = {
            "credential_type": TeacherCredential.CredentialType.DEGREE,
            "title": "BSc Mathematics",
            "institution": "State University",
            "year_awarded": 2016,
            "document": a_document(),
        }
        payload.update(overrides)
        return self.client.post(CREDENTIALS_URL, payload, format="multipart")

    def test_uploading_attaches_the_document(self):
        response = self._upload()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        credential = TeacherCredential.objects.get()
        self.assertEqual(credential.onboarding, self.onboarding)
        self.assertEqual(credential.original_name, "degree.pdf")
        self.assertIsNotNone(response.data["data"]["document_url"])

    def test_an_unreadable_file_type_is_refused(self):
        response = self._upload(
            document=SimpleUploadedFile("degree.zip", b"junk", content_type="application/zip")
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TeacherCredential.objects.count(), 0)

    def test_a_word_document_is_accepted(self):
        """A resume is usually a Word file, and the review panel renders one.

        Pinned as a pair with the refusal above, because the two are one
        decision: what the reviewer's screen can show is what is allowed, and
        `.docx` moved from one side of that line to the other.
        """
        for name, content_type in (
            ("resume.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            ("resume.doc", "application/msword"),
        ):
            with self.subTest(name=name):
                TeacherCredential.objects.all().delete()
                response = self._upload(
                    document=SimpleUploadedFile(name, b"junk", content_type=content_type)
                )

                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(TeacherCredential.objects.get().original_name, name)

    def test_an_oversized_file_is_refused(self):
        oversized = SimpleUploadedFile(
            "degree.pdf", b"0" * ((MAX_DOCUMENT_SIZE_MB * 1024 * 1024) + 1), "application/pdf"
        )

        response = self._upload(document=oversized)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_an_impossible_year_is_refused(self):
        response = self._upload(year_awarded=1600)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_the_document_limit_is_enforced(self):
        for index in range(MAX_CREDENTIALS):
            TeacherCredential.objects.create(
                onboarding=self.onboarding, title=f"Cert {index}", document=a_document()
            )

        response = self._upload()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_deleting_removes_the_row(self):
        self._upload()
        credential = TeacherCredential.objects.get()

        response = self.client.delete(f"{CREDENTIALS_URL}{credential.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(TeacherCredential.objects.count(), 0)

    def test_another_teachers_document_is_a_404_not_a_403(self):
        other = make_teacher("other@example.com")
        other_credential = TeacherCredential.objects.create(
            onboarding=start_onboarding_for_signup(other), title="Theirs", document=a_document()
        )

        response = self.client.delete(f"{CREDENTIALS_URL}{other_credential.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(TeacherCredential.objects.filter(pk=other_credential.pk).exists())


class TeachingPlatformViewTests(TempMediaMixin, APITestCase):
    """Where the applicant teaches now — the only part of an application a
    reviewer can check against something outside it."""

    def setUp(self):
        super().setUp()
        self.teacher = make_teacher()
        self.onboarding = start_onboarding_for_signup(self.teacher)
        self.client.force_authenticate(self.teacher)

    def _add(self, **overrides):
        payload = {
            "platform": TeachingPlatform.Platform.UDEMY,
            "profile_url": "https://www.udemy.com/user/test-teacher/",
            "role": "Instructor",
            "learners_taught": 1200,
            "is_current": True,
        }
        payload.update(overrides)
        return self.client.post(TEACHING_URL, payload, format="json")

    def test_adding_an_online_profile_attaches_it(self):
        response = self._add()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        platform = TeachingPlatform.objects.get()
        self.assertEqual(platform.onboarding, self.onboarding)
        self.assertEqual(response.data["data"]["platform_display"], "Udemy")
        self.assertTrue(response.data["data"]["is_online"])

    def test_an_online_platform_without_a_link_is_refused(self):
        # The link is the whole point of an online entry: it is what a
        # reviewer opens.
        response = self._add(profile_url="")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TeachingPlatform.objects.count(), 0)

    def test_a_school_needs_a_name_rather_than_a_link(self):
        response = self._add(
            platform=TeachingPlatform.Platform.SCHOOL,
            profile_url="",
            organization="Lincoln High School",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TeachingPlatform.objects.get().display_name, "Lincoln High School")

    def test_a_school_with_neither_is_refused(self):
        response = self._add(platform=TeachingPlatform.Platform.SCHOOL, profile_url="")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_another_online_platform_has_to_be_named(self):
        response = self._add(platform=TeachingPlatform.Platform.ONLINE_OTHER)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_the_same_profile_cannot_be_added_twice(self):
        self._add()

        response = self._add()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TeachingPlatform.objects.count(), 1)

    def test_the_limit_is_enforced(self):
        for index in range(MAX_TEACHING_PLATFORMS):
            add_teaching_platform(
                self.onboarding, profile_url=f"https://www.udemy.com/user/t{index}/"
            )

        response = self._add(profile_url="https://www.udemy.com/user/one-more/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_editing_one_keeps_the_rule_that_made_it_valid(self):
        created = self._add().data["data"]

        response = self.client.patch(
            f"{TEACHING_URL}{created['id']}/", {"profile_url": ""}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_marking_one_as_past_is_a_patch(self):
        created = self._add().data["data"]

        response = self.client.patch(
            f"{TEACHING_URL}{created['id']}/", {"is_current": False}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(TeachingPlatform.objects.get().is_current)

    def test_deleting_removes_the_row(self):
        created = self._add().data["data"]

        response = self.client.delete(f"{TEACHING_URL}{created['id']}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(TeachingPlatform.objects.count(), 0)

    def test_another_teachers_entry_is_a_404_not_a_403(self):
        other = add_teaching_platform(
            start_onboarding_for_signup(make_teacher("other@example.com"))
        )

        response = self.client.delete(f"{TEACHING_URL}{other.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(TeachingPlatform.objects.filter(pk=other.pk).exists())

    def test_a_submitted_application_is_closed_to_edits(self):
        created = self._add().data["data"]
        complete_application(self.onboarding)
        self.client.post(SUBMIT_URL)

        self.assertEqual(self._add(profile_url="https://x.com/t").status_code, 400)
        self.assertEqual(
            self.client.delete(f"{TEACHING_URL}{created['id']}/").status_code, 400
        )


class AdminQueueViewTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.pending_teacher = make_teacher("pending@example.com", first_name="Pat")
        self.pending = complete_application(
            start_onboarding_for_signup(self.pending_teacher)
        )
        self.pending.status = TeacherOnboarding.ApplicationStatus.SUBMITTED
        self.pending.save()

        self.draft_teacher = make_teacher("draft@example.com", first_name="Dana")
        self.draft = start_onboarding_for_signup(self.draft_teacher)

        self.client.force_authenticate(self.admin)

    def test_the_queue_lists_every_application_with_its_counts(self):
        response = self.client.get(ADMIN_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["data"]["results"]
        self.assertEqual(len(results), 2)
        submitted = next(row for row in results if row["status"] == "SUBMITTED")
        self.assertEqual(submitted["credentials_count"], 1)
        self.assertEqual(submitted["teaching_platforms_count"], 1)
        self.assertTrue(submitted["has_verification_video"])
        self.assertTrue(submitted["identity_declaration_accepted"])
        self.assertEqual(submitted["teacher_email"], "pending@example.com")

    def test_the_two_evidence_counts_do_not_multiply_each_other(self):
        """Two counts over two joins inflate each other without `distinct`:
        three documents and two platforms would read as six of each."""
        add_credential(self.pending, title="Resume", credential_type="RESUME")
        add_credential(self.pending, title="Licence", credential_type="LICENSE")
        add_teaching_platform(self.pending, profile_url="https://www.skillshare.com/u/pat")

        results = self.client.get(ADMIN_URL, {"status": "SUBMITTED"}).data["data"]["results"]

        self.assertEqual(results[0]["credentials_count"], 3)
        self.assertEqual(results[0]["teaching_platforms_count"], 2)

    def test_the_queue_filters_by_status(self):
        response = self.client.get(ADMIN_URL, {"status": "submitted"})

        results = response.data["data"]["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["teacher_email"], "pending@example.com")

    def test_the_queue_filters_by_several_statuses_at_once(self):
        """The admin queue's tabs cover more than one status each — "Still
        drafting" is DRAFT plus CHANGES_REQUESTED — so the filter takes a
        comma-separated list as well as a single value."""
        response = self.client.get(ADMIN_URL, {"status": "submitted,draft"})

        results = response.data["data"]["results"]
        self.assertEqual(
            {row["teacher_email"] for row in results},
            {"pending@example.com", "draft@example.com"},
        )

    def test_the_queue_ignores_blank_entries_in_a_status_list(self):
        response = self.client.get(ADMIN_URL, {"status": "submitted, ,"})

        results = response.data["data"]["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["teacher_email"], "pending@example.com")

    def test_the_queue_searches_by_name_and_email(self):
        response = self.client.get(ADMIN_URL, {"search": "dana"})

        results = response.data["data"]["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["teacher_email"], "draft@example.com")

    def test_the_summary_counts_what_is_waiting(self):
        response = self.client.get(SUMMARY_URL)

        data = response.data["data"]
        self.assertEqual(data["SUBMITTED"], 1)
        self.assertEqual(data["DRAFT"], 1)
        self.assertEqual(data["AWAITING_REVIEW"], 1)
        self.assertEqual(data["TOTAL"], 2)

    def test_a_teacher_cannot_read_the_queue(self):
        self.client.force_authenticate(self.pending_teacher)

        self.assertEqual(self.client.get(ADMIN_URL).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(SUMMARY_URL).status_code, status.HTTP_403_FORBIDDEN)


class AdminReviewViewTests(TempMediaMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.teacher = make_teacher()
        self.onboarding = complete_application(start_onboarding_for_signup(self.teacher))
        self.onboarding.status = TeacherOnboarding.ApplicationStatus.SUBMITTED
        self.onboarding.save()
        self.url = f"{ADMIN_URL}{self.onboarding.id}/"
        self.client.force_authenticate(self.admin)

    def test_the_detail_carries_everything_the_reviewer_judges(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(len(data["credentials"]), 1)
        self.assertTrue(data["has_qualifying_document"])
        self.assertEqual(len(data["teaching_platforms"]), 1)
        self.assertIsNotNone(data["verification_video_url"])
        self.assertEqual(data["verification_code"], self.onboarding.verification_code)
        self.assertTrue(data["identity_declaration_accepted"])
        self.assertEqual(data["teacher"]["email"], self.teacher.email)

    def test_a_missing_application_is_a_404(self):
        self.assertEqual(
            self.client.get(f"{ADMIN_URL}999999/").status_code, status.HTTP_404_NOT_FOUND
        )

    def test_approving_records_the_reviewer(self):
        response = self.client.patch(
            self.url, {"status": TeacherOnboarding.ApplicationStatus.APPROVED}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_approved)
        self.assertEqual(self.onboarding.reviewed_by, self.admin)
        self.assertIsNotNone(self.onboarding.reviewed_at)

    def test_rejecting_without_a_note_is_refused(self):
        response = self.client.patch(
            self.url, {"status": TeacherOnboarding.ApplicationStatus.REJECTED}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.status, TeacherOnboarding.ApplicationStatus.SUBMITTED)

    def test_requesting_changes_reopens_the_application_for_the_teacher(self):
        response = self.client.patch(
            self.url,
            {
                "status": TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
                "review_notes": "Please upload the certificate itself, not a transcript.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_editable)
        self.assertEqual(self.onboarding.step, TeacherOnboarding.Step.PROFILE)

        self.client.force_authenticate(self.teacher)
        data = self.client.get(ME_URL).data["data"]
        self.assertTrue(data["can_edit"])
        self.assertIn("transcript", data["review_notes"])

    def test_rejecting_deletes_the_account_and_leaves_nothing_to_reopen(self):
        """The refusal and the account go together, so a rejection is as
        final as an approval and in the opposite direction — which is why
        anything an applicant could fix is sent back for changes instead."""
        response = self.client.patch(
            self.url,
            {
                "status": TeacherOnboarding.ApplicationStatus.REJECTED,
                "review_notes": "Credentials could not be verified.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(UserModel.objects.filter(pk=self.teacher.pk).exists())
        self.assertFalse(
            TeacherOnboarding.objects.filter(pk=self.onboarding.pk).exists()
        )

        # And the queue no longer holds it, so there is nothing to reopen.
        again = self.client.patch(
            self.url,
            {
                "status": TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
                "review_notes": "On a second look, please resubmit with the licence.",
            },
            format="json",
        )
        self.assertEqual(again.status_code, status.HTTP_404_NOT_FOUND)

    def test_an_approved_application_is_final(self):
        self.client.patch(
            self.url, {"status": TeacherOnboarding.ApplicationStatus.APPROVED}, format="json"
        )

        response = self.client.patch(
            self.url,
            {
                "status": TeacherOnboarding.ApplicationStatus.REJECTED,
                "review_notes": "Changed my mind.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_approved)

    def test_a_draft_cannot_be_reviewed(self):
        draft = start_onboarding_for_signup(make_teacher("draft@example.com"))

        response = self.client.patch(
            f"{ADMIN_URL}{draft.id}/",
            {"status": TeacherOnboarding.ApplicationStatus.APPROVED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_a_teacher_cannot_approve_themselves(self):
        self.client.force_authenticate(self.teacher)

        response = self.client.patch(
            self.url, {"status": TeacherOnboarding.ApplicationStatus.APPROVED}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
