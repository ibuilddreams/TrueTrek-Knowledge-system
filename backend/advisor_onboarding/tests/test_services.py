"""The rules an advisor application turns on, tested where they are decided."""

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase

from advisor_onboarding.categories import ADVISORY_CATEGORIES, OTHER_CATEGORY
from advisor_onboarding.models import AdvisorCredential, AdvisorOnboarding
from advisor_onboarding.services import (
    access_state,
    apply_to_profiles,
    can_advise,
    get_onboarding,
    has_unapproved_application,
    missing_requirements,
    review_onboarding,
    start_onboarding_for_signup,
    submit_onboarding,
)
from advisor.council import ADVISOR_DEFS
from instructors.models import InstructorProfile
from notifications.models import Notification
from teacher_onboarding.services import can_teach

from .factories import (
    A_CATEGORY,
    TempMediaMixin,
    add_credential,
    add_practice,
    complete_application,
    fill_profile,
    make_admin,
    make_applicant,
    make_student,
    make_teacher,
)

UserModel = get_user_model()


class CategoryTests(TestCase):
    def test_every_confirmed_council_speciality_can_be_applied_for(self):
        """The dropdown is derived from the roster, so it cannot fall behind it.

        A seat the client adds to `advisor.council` has to become applicable
        without anybody editing a second list.
        """
        confirmed = {
            definition["category"]
            for definition in ADVISOR_DEFS
            if definition.get("category")
        }
        self.assertTrue(confirmed, "the council roster should carry categories")
        for category in confirmed:
            self.assertIn(category, ADVISORY_CATEGORIES)

    def test_other_is_offered_last_and_is_not_a_council_seat(self):
        self.assertEqual(ADVISORY_CATEGORIES[-1], OTHER_CATEGORY)
        self.assertNotIn(
            OTHER_CATEGORY,
            {definition.get("category") for definition in ADVISOR_DEFS},
        )

    def test_the_list_holds_no_duplicates(self):
        self.assertEqual(len(ADVISORY_CATEGORIES), len(set(ADVISORY_CATEGORIES)))


class WhoNeedsVettingTests(TestCase):
    """Holding a row is what makes an account need review — nothing else."""

    def test_an_appointed_advisor_holds_no_application_and_is_unaffected(self):
        appointed = make_teacher(email="appointed@example.com", is_advisor=True)

        self.assertIsNone(get_onboarding(appointed))
        self.assertFalse(has_unapproved_application(appointed))
        self.assertTrue(can_advise(appointed))
        self.assertTrue(can_teach(appointed))
        self.assertEqual(
            access_state(appointed),
            {
                "requires_onboarding": False,
                "status": None,
                "needs_action": False,
                "can_access_portal": True,
                "is_approved": True,
                "has_application": False,
                "origin": None,
                # Already on the council, so there is nothing to apply for.
                "can_apply": False,
                "is_advisor": True,
            },
        )

    def test_an_applicant_is_not_an_advisor_until_approved(self):
        applicant = make_applicant()
        start_onboarding_for_signup(applicant)

        self.assertFalse(applicant.is_advisor)
        self.assertFalse(can_advise(applicant))
        self.assertTrue(has_unapproved_application(applicant))

    def test_an_applicant_cannot_author_courses_while_waiting(self):
        """An advisor applicant holds no *teacher* application, so without
        this they would sail through the course-creation gate on the strength
        of holding nothing."""
        applicant = make_applicant()
        start_onboarding_for_signup(applicant)

        self.assertFalse(can_teach(applicant))

    def test_an_approved_advisor_may_author_courses_like_any_other(self):
        applicant = make_applicant()
        onboarding = complete_application(start_onboarding_for_signup(applicant))
        submit_onboarding(onboarding)
        review_onboarding(
            onboarding,
            admin=make_admin(),
            status=AdvisorOnboarding.ApplicationStatus.APPROVED,
        )

        applicant.refresh_from_db()
        self.assertTrue(can_teach(applicant))

    def test_a_student_never_holds_one(self):
        student = make_student()
        self.assertIsNone(get_onboarding(student))
        self.assertFalse(can_advise(student))

    def test_an_admin_can_always_advise(self):
        self.assertTrue(can_advise(make_admin()))

    def test_access_state_hands_the_wizard_the_screen_while_it_is_editable(self):
        onboarding = start_onboarding_for_signup(make_applicant())

        state = access_state(onboarding.user)
        self.assertTrue(state["requires_onboarding"])
        self.assertTrue(state["needs_action"])
        self.assertFalse(state["can_access_portal"])
        self.assertFalse(state["is_approved"])

    def test_submitting_opens_the_portal_without_approving_anything(self):
        onboarding = complete_application(start_onboarding_for_signup(make_applicant()))
        submit_onboarding(onboarding)

        state = access_state(onboarding.user)
        self.assertTrue(state["can_access_portal"])
        self.assertFalse(state["is_approved"])
        self.assertFalse(state["needs_action"])


class MissingRequirementsTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.onboarding = start_onboarding_for_signup(make_applicant())

    def test_a_fresh_application_is_missing_everything(self):
        missing = missing_requirements(self.onboarding)
        self.assertTrue(missing)

    def test_a_complete_application_is_missing_nothing(self):
        complete_application(self.onboarding)
        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_the_safeguarding_declaration_is_required_on_its_own(self):
        """The one requirement a teacher is never asked for. Signing the
        identity declaration must not be read as signing this one."""
        complete_application(self.onboarding)
        self.onboarding.safeguarding_declaration_accepted = False
        self.onboarding.save()

        self.assertIn(
            "Read and accept the safeguarding commitment.",
            missing_requirements(self.onboarding),
        )

    def test_the_identity_declaration_is_required_on_its_own(self):
        complete_application(self.onboarding)
        self.onboarding.identity_declaration_accepted = False
        self.onboarding.save()

        self.assertIn(
            "Confirm the declaration that the video and documents are yours.",
            missing_requirements(self.onboarding),
        )

    def test_a_degree_alone_does_not_place_an_advisor(self):
        """`QUALIFYING_TYPES` is a licence or a resume here, deliberately not
        the teacher application's degree-or-resume."""
        complete_application(self.onboarding)
        self.onboarding.credentials.all().delete()
        add_credential(
            self.onboarding,
            credential_type=AdvisorCredential.CredentialType.DEGREE,
            title="LLB",
        )

        self.assertIn(
            "Upload your professional licence or your resume.",
            missing_requirements(self.onboarding),
        )

    def test_a_resume_alone_places_an_advisor(self):
        complete_application(self.onboarding)
        self.onboarding.credentials.all().delete()
        add_credential(
            self.onboarding,
            credential_type=AdvisorCredential.CredentialType.RESUME,
            title="CV",
        )

        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_a_background_check_is_welcome_and_never_required(self):
        """Required checks differ by country, profession and regulator, so one
        is invited as a document and never demanded."""
        complete_application(self.onboarding)
        self.assertEqual(missing_requirements(self.onboarding), [])

        self.onboarding.credentials.all().delete()
        add_credential(
            self.onboarding,
            credential_type=AdvisorCredential.CredentialType.BACKGROUND_CHECK,
            title="DBS certificate",
        )
        # Still short of a licence or a resume — a check is supporting
        # evidence, not a qualifying document.
        self.assertIn(
            "Upload your professional licence or your resume.",
            missing_requirements(self.onboarding),
        )

    def test_only_past_practices_is_a_real_gap(self):
        complete_application(self.onboarding)
        self.onboarding.practices.update(is_current=False)

        self.assertIn(
            "Mark at least one of those as somewhere you are now.",
            missing_requirements(self.onboarding),
        )

    def test_a_speciality_is_required(self):
        complete_application(self.onboarding, advisory_category="")
        self.assertIn(
            "Choose the speciality you are applying to advise on.",
            missing_requirements(self.onboarding),
        )

    def test_availability_is_required(self):
        complete_application(self.onboarding, availability="")
        self.assertIn(
            "Say roughly how much time you can give.",
            missing_requirements(self.onboarding),
        )


class ApprovalTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.applicant = make_applicant()
        self.onboarding = complete_application(
            start_onboarding_for_signup(self.applicant)
        )
        submit_onboarding(self.onboarding)
        mail.outbox.clear()

    def _approve(self):
        # The decision email goes out on `transaction.on_commit`, which a
        # TestCase's wrapping transaction never reaches on its own.
        with self.captureOnCommitCallbacks(execute=True):
            return review_onboarding(
                self.onboarding,
                admin=self.admin,
                status=AdvisorOnboarding.ApplicationStatus.APPROVED,
            )

    def test_approval_is_what_grants_is_advisor(self):
        self.assertFalse(self.applicant.is_advisor)

        self._approve()
        self.applicant.refresh_from_db()

        self.assertTrue(self.applicant.is_advisor)
        self.assertTrue(can_advise(self.applicant))

    def test_approval_fills_only_the_empty_parts_of_a_profile(self):
        """An applicant who edited their public profile while they waited
        meant that edit."""
        profile = InstructorProfile.objects.create(
            user=self.applicant, headline="Something they wrote themselves"
        )

        self._approve()
        profile.refresh_from_db()

        self.assertEqual(profile.headline, "Something they wrote themselves")
        # The empty ones are filled, with the speciality leading the chips.
        self.assertEqual(profile.skills[0], A_CATEGORY)
        self.assertIn("Contracts", profile.skills)

    def test_the_verification_video_never_reaches_a_public_profile(self):
        self._approve()
        profile = InstructorProfile.objects.get(user=self.applicant)
        self.assertEqual(profile.intro_video_url, "")

    def test_approval_is_idempotent_on_an_account_already_flagged(self):
        self.applicant.is_advisor = True
        self.applicant.save(update_fields=["is_advisor"])

        apply_to_profiles(self.onboarding)
        self.applicant.refresh_from_db()
        self.assertTrue(self.applicant.is_advisor)

    def test_a_decision_notifies_and_emails_the_applicant(self):
        self._approve()

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.applicant, related_object_type="advisor_onboarding"
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.applicant.email, mail.outbox[0].to)

    def test_changes_requested_reopens_the_application_at_the_first_step(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=AdvisorOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="Add the register your licence is on.",
        )

        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_editable)
        self.assertEqual(self.onboarding.step, AdvisorOnboarding.Step.PROFILE)
        self.applicant.refresh_from_db()
        self.assertFalse(self.applicant.is_advisor)

    def test_resubmitting_clears_the_previous_decision(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=AdvisorOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="More detail please.",
        )
        submit_onboarding(self.onboarding)

        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.review_notes, "")
        self.assertIsNone(self.onboarding.reviewed_at)
        self.assertIsNone(self.onboarding.reviewed_by)


class SubmissionTests(TempMediaMixin, TestCase):
    def test_submitting_tells_every_active_admin(self):
        make_admin(email="one@example.com")
        make_admin(email="two@example.com")
        make_admin(
            email="gone@example.com",
            account_status=UserModel.AccountStatus.DEACTIVATED,
        )
        onboarding = complete_application(start_onboarding_for_signup(make_applicant()))

        submit_onboarding(onboarding)

        told = Notification.objects.filter(
            verb="ADVISOR_ONBOARDING_SUBMITTED"
        ).values_list("recipient__email", flat=True)
        self.assertCountEqual(told, ["one@example.com", "two@example.com"])

    def test_the_applicant_gets_a_receipt(self):
        onboarding = complete_application(start_onboarding_for_signup(make_applicant()))

        with self.captureOnCommitCallbacks(execute=True):
            submit_onboarding(onboarding)

        self.assertTrue(
            Notification.objects.filter(
                recipient=onboarding.user, verb="ADVISOR_ONBOARDING_RECEIVED"
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 1)


class VerificationCodeTests(TestCase):
    def test_every_application_gets_its_own_code(self):
        first = start_onboarding_for_signup(make_applicant(email="a@example.com"))
        second = start_onboarding_for_signup(make_applicant(email="b@example.com"))

        self.assertTrue(first.verification_code)
        self.assertNotEqual(first.verification_code, second.verification_code)

    def test_the_code_survives_an_edit(self):
        """It is what ties one recording to this application — re-rolling it
        would force a perfectly good video to be re-recorded."""
        onboarding = start_onboarding_for_signup(make_applicant())
        original = onboarding.verification_code

        fill_profile(onboarding)
        add_practice(onboarding)
        onboarding.refresh_from_db()

        self.assertEqual(onboarding.verification_code, original)
