from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings

from courses.models import Category, Course
from instructors.models import InstructorProfile
from notifications.models import Notification
from teacher_onboarding.models import TeacherCredential, TeacherOnboarding
from teacher_onboarding.permissions import IsApprovedTeacher
from teacher_onboarding.services import (
    access_state,
    apply_to_profiles,
    can_teach,
    missing_requirements,
    review_onboarding,
    start_onboarding_for_signup,
    submit_onboarding,
)
from users.models import UserProfile

from .factories import (
    TempMediaMixin,
    add_credential,
    add_teaching_platform,
    add_verification_video,
    fill_profile,
    make_admin,
    make_student,
    make_teacher,
    verify_email,
)

UserModel = get_user_model()


class FakeRequest:
    def __init__(self, user):
        self.user = user


class CanTeachTests(TestCase):
    """The rule the whole feature hangs on: an application exists only for an
    account nobody vouched for, so its absence has to keep meaning 'cleared'."""

    def test_teacher_without_an_application_may_teach(self):
        teacher = make_teacher()
        self.assertTrue(can_teach(teacher))
        self.assertEqual(
            access_state(teacher),
            {
                "requires_onboarding": False,
                "status": None,
                "needs_action": False,
                "can_access_portal": True,
                "is_approved": True,
            },
        )

    def test_teacher_with_a_draft_application_may_not_teach(self):
        teacher = make_teacher()
        start_onboarding_for_signup(teacher)

        self.assertFalse(can_teach(teacher))
        state = access_state(teacher)
        self.assertTrue(state["requires_onboarding"])
        self.assertFalse(state["can_access_portal"])
        self.assertEqual(state["status"], TeacherOnboarding.ApplicationStatus.DRAFT)

    def test_approval_clears_the_account(self):
        teacher = make_teacher()
        onboarding = start_onboarding_for_signup(teacher)
        review_onboarding(
            onboarding,
            admin=make_admin(),
            status=TeacherOnboarding.ApplicationStatus.APPROVED,
        )

        self.assertTrue(can_teach(teacher))
        self.assertTrue(access_state(teacher)["can_access_portal"])

    def test_a_submitted_application_opens_the_portal_but_not_teaching(self):
        # Seeing the portal and being allowed to author are different
        # questions: a teacher waiting on a review gets the first, never the
        # second.
        teacher = make_teacher()
        onboarding = fill_profile(start_onboarding_for_signup(teacher))
        submit_onboarding(onboarding)

        state = access_state(teacher)
        self.assertTrue(state["can_access_portal"])
        self.assertFalse(state["needs_action"])
        self.assertFalse(state["is_approved"])
        self.assertFalse(can_teach(teacher))

    def test_changes_requested_sends_them_back_to_the_wizard(self):
        teacher = make_teacher()
        onboarding = fill_profile(start_onboarding_for_signup(teacher))
        submit_onboarding(onboarding)
        review_onboarding(
            onboarding,
            admin=make_admin(),
            status=TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="Please attach the certificate.",
        )

        state = access_state(teacher)
        self.assertTrue(state["needs_action"])
        self.assertFalse(state["can_access_portal"])

    def test_a_rejection_takes_the_account_with_it(self):
        """A teacher application is the only reason the account exists, so a
        refusal closes it rather than leaving somebody signed in holding
        nothing and listed in Admin -> Teachers as faculty they are not."""
        teacher = make_teacher()
        onboarding = fill_profile(start_onboarding_for_signup(teacher))
        submit_onboarding(onboarding)
        review_onboarding(
            onboarding,
            admin=make_admin(),
            status=TeacherOnboarding.ApplicationStatus.REJECTED,
            notes="Credentials could not be verified.",
        )

        self.assertFalse(UserModel.objects.filter(pk=teacher.pk).exists())
        # The application goes with it by cascade, which is what makes the
        # rejection final: there is no row left for an admin to reopen.
        self.assertFalse(TeacherOnboarding.objects.filter(pk=onboarding.pk).exists())

    def test_admins_are_never_gated_and_students_never_pass(self):
        self.assertTrue(can_teach(make_admin()))
        self.assertFalse(can_teach(make_student()))

    def test_permission_class_accepts_only_cleared_teachers(self):
        permission = IsApprovedTeacher()
        cleared = make_teacher("cleared@example.com")
        pending = make_teacher("pending@example.com")
        start_onboarding_for_signup(pending)

        self.assertTrue(permission.has_permission(FakeRequest(cleared), None))
        self.assertFalse(permission.has_permission(FakeRequest(pending), None))
        # Admins go through IsAdmin in the composed permission, not this one.
        self.assertFalse(permission.has_permission(FakeRequest(make_admin()), None))


class MissingRequirementsTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.teacher = make_teacher()
        self.onboarding = start_onboarding_for_signup(self.teacher)

    def test_empty_application_lists_every_requirement(self):
        missing = missing_requirements(self.onboarding)
        # Twelve with `EMAIL_VERIFICATION_REQUIRED` on, which is the default:
        # the eleven pieces of the application plus the confirmed address the
        # decision on them is sent to. Eleven where a deployment turns the
        # gate off, which has its own test below. The eleventh is the country,
        # added Dec 2026 beside the optional state.
        self.assertEqual(len(missing), 12)
        self.assertIn("Say which country you are in.", missing)

    def test_only_the_evidence_remains_once_the_text_is_filled_in(self):
        fill_profile(self.onboarding)
        missing = missing_requirements(self.onboarding)

        # The four pieces of evidence, each asked for separately — where they
        # teach now, a supporting document, the video and the declaration —
        # plus the confirmed address the decision on them is sent to.
        self.assertEqual(len(missing), 5)
        self.assertTrue(any("place you teach" in item for item in missing))
        self.assertTrue(any("supporting document" in item for item in missing))
        self.assertTrue(any("verification video" in item for item in missing))
        self.assertTrue(any("declaration" in item for item in missing))

    def test_a_complete_application_has_nothing_left(self):
        fill_profile(self.onboarding)
        add_teaching_platform(self.onboarding)
        add_credential(self.onboarding)
        add_verification_video(self.onboarding)
        verify_email(self.onboarding)

        self.assertEqual(missing_requirements(self.onboarding), [])

    @override_settings(EMAIL_VERIFICATION_REQUIRED=True)
    def test_an_unconfirmed_email_is_the_only_thing_left(self):
        """The one requirement that is not about the application's contents.

        Every message about this application — the receipt, a request for
        changes, the decision — is sent to that address, so an application
        whose address nobody has proved is one whose answer may go nowhere.

        Only asked for where a deployment turned the gate on: the link is
        always sent, but a gate is dishonest wherever mail cannot actually
        reach the applicant, so `EMAIL_VERIFICATION_REQUIRED` is off by
        default and this pins the other half of that switch.
        """
        fill_profile(self.onboarding)
        add_teaching_platform(self.onboarding)
        add_credential(self.onboarding)
        add_verification_video(self.onboarding)

        missing = missing_requirements(self.onboarding)

        self.assertEqual(len(missing), 1)
        self.assertIn("Confirm your email address", missing[0])

    @override_settings(EMAIL_VERIFICATION_REQUIRED=False)
    def test_an_unconfirmed_email_blocks_nothing_while_the_gate_is_off(self):
        """The escape hatch, and it has to be a real one: a deployment whose
        mailer is down must not hold every applicant behind a link that
        cannot reach them, which is exactly what happened through Dec 2026."""
        fill_profile(self.onboarding)
        add_teaching_platform(self.onboarding)
        add_credential(self.onboarding)
        add_verification_video(self.onboarding)

        self.assertFalse(self.teacher.is_verified)
        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_somewhere_they_used_to_teach_is_not_somewhere_they_teach_now(self):
        fill_profile(self.onboarding)
        add_teaching_platform(self.onboarding, is_current=False)

        missing = missing_requirements(self.onboarding)

        self.assertFalse(any("place you teach" in item for item in missing))
        self.assertTrue(any("teach right now" in item for item in missing))

    def test_a_resume_satisfies_the_document_requirement(self):
        fill_profile(self.onboarding)
        add_credential(
            self.onboarding,
            credential_type=TeacherCredential.CredentialType.RESUME,
            title="My resume",
        )

        self.assertFalse(
            any(
                "supporting document" in item
                for item in missing_requirements(self.onboarding)
            )
        )

    def test_any_supported_document_satisfies_the_document_requirement(self):
        # Type gates are off for now: an award alone is enough to clear the
        # document line. Degree/resume preference can return later.
        fill_profile(self.onboarding)
        add_credential(
            self.onboarding,
            credential_type=TeacherCredential.CredentialType.AWARD,
            title="Teacher of the year",
        )

        self.assertFalse(
            any(
                "supporting document" in item
                for item in missing_requirements(self.onboarding)
            )
        )

    def test_a_link_to_a_public_video_is_not_the_verification_video(self):
        # The identity check is a recording made for this application, saying
        # this application's code. A link to something already published is
        # editorial, and cannot be either of those things.
        fill_profile(self.onboarding, public_video_url="https://youtu.be/abc123")

        self.assertTrue(
            any("verification video" in item for item in missing_requirements(self.onboarding))
        )

    def test_the_declaration_is_asked_for_separately_from_the_video(self):
        fill_profile(self.onboarding)
        add_verification_video(self.onboarding)
        self.onboarding.identity_declaration_accepted = False
        self.onboarding.save(update_fields=["identity_declaration_accepted"])

        missing = missing_requirements(self.onboarding)

        self.assertFalse(any("verification video" in item for item in missing))
        self.assertTrue(any("declaration" in item for item in missing))

    def test_blank_only_expertise_entries_do_not_count(self):
        fill_profile(self.onboarding, expertise=["  "])
        self.assertTrue(
            any("subject you can teach" in item for item in missing_requirements(self.onboarding))
        )


class VerificationCodeTests(TestCase):
    """The code is what ties one recording to one application, so two
    applications must never be able to read out the same thing."""

    def test_every_application_gets_its_own_code(self):
        first = start_onboarding_for_signup(make_teacher("one@example.com"))
        second = start_onboarding_for_signup(make_teacher("two@example.com"))

        self.assertTrue(first.verification_code)
        self.assertNotEqual(first.verification_code, second.verification_code)

    def test_the_code_survives_a_decision_and_a_resubmission(self):
        # Re-rolling it would mean every "please fix your bio" forced a
        # perfectly good video to be recorded again.
        onboarding = fill_profile(start_onboarding_for_signup(make_teacher()))
        original = onboarding.verification_code

        submit_onboarding(onboarding)
        review_onboarding(
            onboarding,
            admin=make_admin(),
            status=TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="Please add your resume.",
        )
        onboarding.refresh_from_db()

        self.assertEqual(onboarding.verification_code, original)


class SubmissionTests(TestCase):
    def setUp(self):
        self.teacher = make_teacher()
        self.onboarding = fill_profile(start_onboarding_for_signup(self.teacher))

    def test_submitting_queues_the_application_and_tells_every_admin(self):
        admin = make_admin()
        make_admin("second-admin@example.com")
        make_admin("inactive-admin@example.com", account_status=UserModel.AccountStatus.SUSPENDED)

        submit_onboarding(self.onboarding)
        self.onboarding.refresh_from_db()

        self.assertEqual(self.onboarding.status, TeacherOnboarding.ApplicationStatus.SUBMITTED)
        self.assertIsNotNone(self.onboarding.submitted_at)
        self.assertEqual(self.onboarding.step, TeacherOnboarding.Step.REVIEW)
        self.assertFalse(self.onboarding.is_editable)

        notifications = Notification.objects.filter(verb="TEACHER_ONBOARDING_SUBMITTED")
        self.assertEqual(notifications.count(), 2)
        self.assertIn(admin.id, [row.recipient_id for row in notifications])

    def test_resubmitting_drops_the_previous_decision(self):
        submit_onboarding(self.onboarding)
        review_onboarding(
            self.onboarding,
            admin=make_admin(),
            status=TeacherOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="Please add a degree certificate.",
        )
        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_editable)
        self.assertEqual(self.onboarding.step, TeacherOnboarding.Step.PROFILE)

        submit_onboarding(self.onboarding)
        self.onboarding.refresh_from_db()

        self.assertEqual(self.onboarding.review_notes, "")
        self.assertIsNone(self.onboarding.reviewed_at)
        self.assertIsNone(self.onboarding.reviewed_by)


class ReviewTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.teacher = make_teacher()
        self.onboarding = fill_profile(start_onboarding_for_signup(self.teacher))
        submit_onboarding(self.onboarding)

    def test_approval_fills_the_public_profiles_it_finds_empty(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=TeacherOnboarding.ApplicationStatus.APPROVED,
        )

        instructor_profile = InstructorProfile.objects.get(user=self.teacher)
        user_profile = UserProfile.objects.get(user=self.teacher)

        self.assertEqual(instructor_profile.headline, self.onboarding.headline)
        self.assertEqual(instructor_profile.skills, ["Algebra", "Calculus"])
        self.assertEqual(user_profile.bio, self.onboarding.bio)

    def test_approval_never_overwrites_a_profile_the_teacher_already_wrote(self):
        InstructorProfile.objects.create(user=self.teacher, headline="My own headline")
        UserProfile.objects.create(user=self.teacher, bio="My own bio")

        apply_to_profiles(self.onboarding)

        self.assertEqual(
            InstructorProfile.objects.get(user=self.teacher).headline, "My own headline"
        )
        self.assertEqual(UserProfile.objects.get(user=self.teacher).bio, "My own bio")

    def test_the_verification_video_does_not_travel_to_the_public_profile(self):
        # It is evidence an admin judged, not a trailer — and the file lives
        # in our own media directory, which a URL field is not for.
        self.onboarding.verification_video.name = (
            "teacher_onboarding/verification/2026/11/verification.mp4"
        )
        self.onboarding.save(update_fields=["verification_video"])

        apply_to_profiles(self.onboarding)

        self.assertEqual(InstructorProfile.objects.get(user=self.teacher).intro_video_url, "")

    def test_the_public_video_link_does_travel(self):
        self.onboarding.public_video_url = "https://youtu.be/abc123"
        self.onboarding.save(update_fields=["public_video_url"])

        apply_to_profiles(self.onboarding)

        self.assertEqual(
            InstructorProfile.objects.get(user=self.teacher).intro_video_url,
            "https://youtu.be/abc123",
        )

    def test_being_picked_up_is_announced_in_the_portal(self):
        """Being picked up is not a decision, and is still worth saying.

        It used to be deliberately silent. From the applicant's side that
        silence is the whole gap between sending an application and a verdict
        that may be days away, which is what makes people write in to ask
        whether anything arrived — so the pick-up now carries its own line,
        and `_DECISION_EMAILS` says why.
        """
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=TeacherOnboarding.ApplicationStatus.UNDER_REVIEW,
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.teacher, verb="TEACHER_ONBOARDING_UNDER_REVIEW"
            ).exists()
        )

    def test_a_rejection_is_emailed_even_though_the_account_is_going(self):
        """The one message a refused applicant gets.

        There is no in-app notice, because the bell it would ring belongs to
        an account that is deleted a moment later — so the email is the whole
        of it, and it has to carry the admin's notes and say the account is
        closed rather than invite them to open a portal they can no longer
        sign in to.
        """
        address = self.teacher.email
        with self.captureOnCommitCallbacks(execute=True):
            review_onboarding(
                self.onboarding,
                admin=self.admin,
                status=TeacherOnboarding.ApplicationStatus.REJECTED,
                notes="Credentials could not be verified.",
            )

        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertEqual(sent.to, [address])
        self.assertIn("Credentials could not be verified.", sent.body)
        self.assertIn("closed the account", sent.body)
        self.assertNotIn("/teacherportal", sent.body)
        self.assertFalse(
            Notification.objects.filter(verb="TEACHER_ONBOARDING_REJECTED").exists()
        )


class CourseCreationGateTests(TestCase):
    """The gate exists so an unreviewed account cannot author anything; every
    other content write already requires being a course's instructor."""

    def setUp(self):
        self.category = Category.objects.create(name="Mathematics")

    def _payload(self, code):
        return {
            "title": "Intro to Algebra",
            "code": code,
            "description": "An introduction.",
            "category": self.category.id,
        }

    def _post_as(self, user, code):
        self.client.force_login(user)
        return self.client.post("/api/courses/", self._payload(code), content_type="application/json")

    def test_a_pending_teacher_is_refused(self):
        teacher = make_teacher()
        start_onboarding_for_signup(teacher)

        response = self._post_as(teacher, "ALG-1")

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Course.objects.filter(code="ALG-1").exists())

    def test_an_approved_teacher_may_create_a_course(self):
        teacher = make_teacher()
        onboarding = start_onboarding_for_signup(teacher)
        review_onboarding(
            onboarding, admin=make_admin(), status=TeacherOnboarding.ApplicationStatus.APPROVED
        )

        response = self._post_as(teacher, "ALG-2")

        self.assertEqual(response.status_code, 201)

    def test_a_teacher_an_admin_created_is_untouched_by_the_gate(self):
        response = self._post_as(make_teacher(), "ALG-3")

        self.assertEqual(response.status_code, 201)


class NoLazyApplicationTests(TestCase):
    """An application row is only ever created at signup. Reading the teacher
    endpoints must never bring one into existence, because the row's existence
    is what takes course creation away."""

    def test_opening_the_screen_as_a_cleared_teacher_creates_nothing(self):
        teacher = make_teacher()
        self.client.force_login(teacher)

        response = self.client.get("/api/teacher-onboarding/me/")

        self.assertEqual(response.status_code, 404)
        self.assertFalse(TeacherOnboarding.objects.filter(user=teacher).exists())
        self.assertTrue(can_teach(teacher))

    def test_submitting_as_a_cleared_teacher_creates_nothing(self):
        teacher = make_teacher()
        self.client.force_login(teacher)

        response = self.client.post("/api/teacher-onboarding/me/submit/")

        self.assertEqual(response.status_code, 404)
        self.assertFalse(TeacherOnboarding.objects.filter(user=teacher).exists())
        self.assertTrue(can_teach(teacher))


class RefusalMessageTests(TestCase):
    """A teacher who hits the gate must be told why, not just refused."""

    def test_the_403_explains_that_the_application_is_under_review(self):
        category = Category.objects.create(name="Mathematics")
        teacher = make_teacher()
        start_onboarding_for_signup(teacher)
        self.client.force_login(teacher)

        response = self.client.post(
            "/api/courses/",
            {
                "title": "Intro to Algebra",
                "code": "ALG-9",
                "description": "An introduction.",
                "category": category.id,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        message = response.json()["message"]
        self.assertIn("approved teachers", message)
        self.assertIn("under review", message)

    def test_a_student_is_not_told_to_wait_for_a_review_they_never_started(self):
        # Same refusal, same wording — so it has to be wording that is true
        # for somebody who holds no application at all.
        category = Category.objects.create(name="Science")
        self.client.force_login(make_student())

        response = self.client.post(
            "/api/courses/",
            {
                "title": "Intro to Physics",
                "code": "PHY-9",
                "description": "An introduction.",
                "category": category.id,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertIn("Only admins and approved teachers", response.json()["message"])
