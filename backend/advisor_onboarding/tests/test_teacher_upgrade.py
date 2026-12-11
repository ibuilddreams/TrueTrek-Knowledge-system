"""A teacher who is already here applying for a seat on the advisory council.

The second of the two ways an application begins, and the one whose rules are
the opposite of the first's. A `SIGNUP` application is a gate: the account
exists only because somebody asked to join the council, and until an admin
approves it they hold the application and little else. An `EXISTING_TEACHER`
application gates nothing — the account was vetted as a teacher, may be
running courses and live classes today, and is asking for an extra capability.

So what is pinned here is mostly what must *not* happen: opening the
application must not close the portal, must not lock the rail, and must not
stop them authoring courses. The one thing approval changes is `is_advisor`.
"""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from advisor_onboarding.models import AdvisorOnboarding
from advisor_onboarding.services import (
    access_state,
    can_advise,
    can_apply_as_advisor,
    get_onboarding,
    has_unapproved_application,
    review_onboarding,
    start_onboarding_for_signup,
    start_onboarding_for_teacher,
    submit_onboarding,
)
from instructors.models import InstructorProfile
from teacher_onboarding.models import TeacherOnboarding
from teacher_onboarding.services import can_teach
from users.models import UserProfile

from .factories import (
    TempMediaMixin,
    complete_application,
    make_admin,
    make_student,
    make_teacher,
)

UserModel = get_user_model()

START_URL = "/api/advisor-onboarding/me/start/"
STATUS_URL = "/api/advisor-onboarding/status/"


class WhoMayApplyTests(TestCase):
    """`can_apply_as_advisor` refuses four different people for four reasons."""

    def test_a_teacher_an_admin_created_may_apply(self):
        """The case this whole feature exists for.

        A teacher an admin created, invited or seeded holds no application of
        any kind — that is what "already vouched for" means here — so nothing
        stands between them and the form.
        """
        teacher = make_teacher()

        self.assertTrue(can_apply_as_advisor(teacher))
        self.assertTrue(access_state(teacher)["can_apply"])

    def test_a_teacher_whose_own_application_was_approved_may_apply(self):
        teacher = make_teacher(email="approved@example.com")
        TeacherOnboarding.objects.create(
            user=teacher, status=TeacherOnboarding.ApplicationStatus.APPROVED
        )

        self.assertTrue(can_apply_as_advisor(teacher))

    def test_a_teacher_still_waiting_on_their_own_review_may_not(self):
        """Nobody has checked them yet, so a second undecided application
        from the same unverified account would put two in front of two
        reviewers."""
        teacher = make_teacher(email="waiting@example.com")
        TeacherOnboarding.objects.create(
            user=teacher, status=TeacherOnboarding.ApplicationStatus.SUBMITTED
        )

        self.assertFalse(can_apply_as_advisor(teacher))

    def test_somebody_already_on_the_council_may_not(self):
        appointed = make_teacher(email="appointed@example.com", is_advisor=True)

        self.assertFalse(can_apply_as_advisor(appointed))

    def test_somebody_who_already_holds_an_application_may_not(self):
        """One row per account, whatever state it is in. A rejected
        application is reopened by an admin, never replaced by a second."""
        teacher = make_teacher(email="applied@example.com")
        onboarding = start_onboarding_for_teacher(teacher)
        self.assertIsNotNone(onboarding)

        self.assertFalse(can_apply_as_advisor(teacher))

        onboarding.status = AdvisorOnboarding.ApplicationStatus.REJECTED
        onboarding.save(update_fields=["status"])
        self.assertFalse(can_apply_as_advisor(teacher))

    def test_a_student_may_not(self):
        self.assertFalse(can_apply_as_advisor(make_student()))

    def test_an_admin_may_not(self):
        """Not an oversight: an admin is not a TEACHER-role account, does not
        use the Faculty Portal, and `can_advise` already lets them through
        every advisory door."""
        admin = make_admin()
        self.assertFalse(can_apply_as_advisor(admin))
        self.assertTrue(can_advise(admin))


class AnUpgradeApplicationGatesNothingTests(TestCase):
    """The rule the whole origin distinction exists to protect."""

    def setUp(self):
        self.teacher = make_teacher()
        self.onboarding = start_onboarding_for_teacher(self.teacher)

    def test_it_is_recorded_as_an_upgrade_and_not_as_a_signup(self):
        self.assertEqual(
            self.onboarding.origin, AdvisorOnboarding.Origin.EXISTING_TEACHER
        )
        self.assertFalse(self.onboarding.is_gating)
        self.assertEqual(
            self.onboarding.status, AdvisorOnboarding.ApplicationStatus.DRAFT
        )

    def test_a_signup_application_is_still_recorded_as_one(self):
        applicant = make_teacher(email="signedup@example.com")
        onboarding = start_onboarding_for_signup(applicant)

        self.assertEqual(onboarding.origin, AdvisorOnboarding.Origin.SIGNUP)
        self.assertTrue(onboarding.is_gating)

    def test_the_teacher_keeps_authoring_courses_while_it_is_read(self):
        """The single worst way this feature could go wrong: opening the form
        being the thing that stops somebody teaching."""
        self.assertFalse(has_unapproved_application(self.teacher))
        self.assertTrue(can_teach(self.teacher))

        submit_onboarding(self.onboarding)
        self.teacher.refresh_from_db()
        self.assertTrue(can_teach(self.teacher))

    def test_the_portal_stays_open_at_every_stage(self):
        for status in AdvisorOnboarding.ApplicationStatus.values:
            with self.subTest(status=status):
                self.onboarding.status = status
                self.onboarding.save(update_fields=["status"])
                state = access_state(self.teacher)

                self.assertFalse(state["requires_onboarding"])
                self.assertTrue(state["can_access_portal"])
                self.assertFalse(state["needs_action"])
                self.assertTrue(state["is_approved"])

    def test_the_state_still_describes_the_application_underneath(self):
        """The gates say "nothing required"; the portal's own screen and its
        rail entry need the row described all the same."""
        submit_onboarding(self.onboarding)
        state = access_state(self.teacher)

        self.assertTrue(state["has_application"])
        self.assertEqual(state["status"], AdvisorOnboarding.ApplicationStatus.SUBMITTED)
        self.assertEqual(state["origin"], AdvisorOnboarding.Origin.EXISTING_TEACHER)
        self.assertFalse(state["can_apply"])
        self.assertFalse(state["is_advisor"])

    def test_a_signup_application_still_gates_everything(self):
        """The control for the test above — the distinction is the feature,
        so a change that made every application harmless would pass the rest
        of this file."""
        applicant = make_teacher(email="signedup@example.com")
        start_onboarding_for_signup(applicant)
        state = access_state(applicant)

        self.assertTrue(state["requires_onboarding"])
        self.assertFalse(state["can_access_portal"])
        self.assertTrue(has_unapproved_application(applicant))
        self.assertFalse(can_teach(applicant))

    def test_they_are_not_an_advisor_until_approved(self):
        submit_onboarding(self.onboarding)
        self.teacher.refresh_from_db()

        self.assertFalse(self.teacher.is_advisor)
        self.assertFalse(can_advise(self.teacher))


class ApprovalTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.teacher = make_teacher()
        self.admin = make_admin()
        self.onboarding = complete_application(
            start_onboarding_for_teacher(self.teacher)
        )
        submit_onboarding(self.onboarding)

    def test_approval_grants_the_flag_and_nothing_else_changes(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=AdvisorOnboarding.ApplicationStatus.APPROVED,
        )
        self.teacher.refresh_from_db()

        self.assertTrue(self.teacher.is_advisor)
        self.assertTrue(can_advise(self.teacher))
        self.assertTrue(can_teach(self.teacher))
        self.assertTrue(access_state(self.teacher)["is_advisor"])

    def test_a_refusal_leaves_them_exactly_where_they_started(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=AdvisorOnboarding.ApplicationStatus.REJECTED,
            notes="Not this time.",
        )
        self.teacher.refresh_from_db()

        self.assertFalse(self.teacher.is_advisor)
        self.assertFalse(can_advise(self.teacher))
        # The point of the origin split: being turned down as an advisor must
        # not cost somebody the teaching they were already doing.
        self.assertTrue(can_teach(self.teacher))
        self.assertTrue(access_state(self.teacher)["can_access_portal"])
        # And emphatically not their account. A refused *signup* is deleted
        # with its application (`removes_account_on_rejection`); doing that to
        # a teacher who may be running courses and live classes today would be
        # the worst bug in this app, so the row survives too, REJECTED and
        # reopenable.
        self.assertTrue(UserModel.objects.filter(pk=self.teacher.pk).exists())
        self.onboarding.refresh_from_db()
        self.assertEqual(
            self.onboarding.status, AdvisorOnboarding.ApplicationStatus.REJECTED
        )


class PrefillTests(TestCase):
    """A fresh draft is seeded from the profile the teacher already keeps —
    the mirror image of `apply_to_profiles` — and never from anything that
    counts as evidence."""

    def test_the_editorial_half_of_step_one_is_carried_over(self):
        teacher = make_teacher()
        InstructorProfile.objects.create(
            user=teacher,
            headline="Sports lawyer",
            linkedin_url="https://example.com/in/test",
            skills=["Contracts", "NIL deals"],
        )
        UserProfile.objects.update_or_create(
            user=teacher,
            defaults={"bio": "A decade of contract work.", "website": "https://example.com"},
        )

        onboarding = start_onboarding_for_teacher(teacher)

        self.assertEqual(onboarding.headline, "Sports lawyer")
        self.assertEqual(onboarding.linkedin_url, "https://example.com/in/test")
        self.assertEqual(onboarding.expertise, ["Contracts", "NIL deals"])
        self.assertEqual(onboarding.bio, "A decade of contract work.")
        self.assertEqual(onboarding.portfolio_url, "https://example.com")

    def test_no_evidence_is_ever_prefilled(self):
        teacher = make_teacher()
        InstructorProfile.objects.create(user=teacher, headline="Sports lawyer")

        onboarding = start_onboarding_for_teacher(teacher)

        self.assertFalse(onboarding.verification_video)
        self.assertFalse(onboarding.identity_declaration_accepted)
        self.assertFalse(onboarding.safeguarding_declaration_accepted)
        self.assertEqual(onboarding.practices.count(), 0)
        self.assertEqual(onboarding.credentials.count(), 0)
        # The seat is the applicant's own answer, never guessed from a profile.
        self.assertEqual(onboarding.advisory_category, "")

    def test_a_teacher_with_no_profile_still_gets_a_draft(self):
        onboarding = start_onboarding_for_teacher(make_teacher())

        self.assertIsNotNone(onboarding)
        self.assertEqual(onboarding.headline, "")


class StartEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_a_teacher_opens_an_application(self):
        teacher = make_teacher()
        self.client.force_authenticate(user=teacher)

        response = self.client.post(START_URL, {}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data["data"]["origin"], AdvisorOnboarding.Origin.EXISTING_TEACHER
        )
        self.assertIsNotNone(get_onboarding(teacher))

    def test_calling_it_twice_returns_the_same_application(self):
        """A double-tapped button, a retried request and a second tab all land
        on the one draft rather than on an error."""
        teacher = make_teacher()
        self.client.force_authenticate(user=teacher)

        first = self.client.post(START_URL, {}, format="json")
        second = self.client.post(START_URL, {}, format="json")

        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["data"]["id"], second.data["data"]["id"])
        self.assertEqual(AdvisorOnboarding.objects.filter(user=teacher).count(), 1)

    def test_an_existing_advisor_is_told_there_is_nothing_to_apply_for(self):
        self.client.force_authenticate(
            user=make_teacher(email="appointed@example.com", is_advisor=True)
        )

        response = self.client.post(START_URL, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("already", response.data["message"].lower())
        self.assertEqual(AdvisorOnboarding.objects.count(), 0)

    def test_an_unapproved_teacher_is_refused(self):
        teacher = make_teacher(email="waiting@example.com")
        TeacherOnboarding.objects.create(
            user=teacher, status=TeacherOnboarding.ApplicationStatus.SUBMITTED
        )
        self.client.force_authenticate(user=teacher)

        response = self.client.post(START_URL, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(AdvisorOnboarding.objects.count(), 0)

    def test_a_student_is_refused(self):
        self.client.force_authenticate(user=make_student())

        self.assertEqual(self.client.post(START_URL, {}, format="json").status_code, 403)
        self.assertEqual(AdvisorOnboarding.objects.count(), 0)

    def test_an_anonymous_visitor_is_refused(self):
        self.assertIn(
            self.client.post(START_URL, {}, format="json").status_code, (401, 403)
        )
        self.assertEqual(AdvisorOnboarding.objects.count(), 0)


class StatusEndpointTests(TestCase):
    """What the portal's rail and application screen are built from."""

    def setUp(self):
        self.client = APIClient()

    def test_a_teacher_who_may_apply_is_told_so(self):
        self.client.force_authenticate(user=make_teacher())

        data = self.client.get(STATUS_URL).data["data"]

        self.assertTrue(data["can_apply"])
        self.assertFalse(data["has_application"])
        self.assertFalse(data["requires_onboarding"])
        self.assertFalse(data["is_advisor"])

    def test_once_they_have_applied_they_are_not_offered_a_second(self):
        teacher = make_teacher()
        start_onboarding_for_teacher(teacher)
        self.client.force_authenticate(user=teacher)

        data = self.client.get(STATUS_URL).data["data"]

        self.assertFalse(data["can_apply"])
        self.assertTrue(data["has_application"])
        self.assertEqual(data["origin"], AdvisorOnboarding.Origin.EXISTING_TEACHER)
        # Still not gated — the rail and the gate read these.
        self.assertFalse(data["requires_onboarding"])
        self.assertTrue(data["can_access_portal"])

    def test_a_student_is_offered_nothing_rather_than_refused(self):
        """Every portal asks this on load, so it answers everybody."""
        self.client.force_authenticate(user=make_student())

        response = self.client.get(STATUS_URL)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["data"]["can_apply"])
        self.assertFalse(response.data["data"]["has_application"])
