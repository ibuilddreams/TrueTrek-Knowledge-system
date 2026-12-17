"""The rules a student application turns on, tested where they are decided."""

import os
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase

from notifications.models import Notification
from student_onboarding.models import (
    AGE_OF_MAJORITY,
    StudentDocument,
    StudentGuardian,
    StudentOnboarding,
)
from student_onboarding.options import (
    UNDECIDED_INTEREST,
    grade_options,
    interest_options,
    is_valid_grade,
)
from student_onboarding.services import (
    access_state,
    apply_to_profiles,
    can_learn,
    delete_guardian,
    get_onboarding,
    has_unapproved_application,
    missing_requirements,
    review_onboarding,
    set_primary_guardian,
    start_onboarding_for_signup,
    submit_onboarding,
)
from users.models import UserProfile

from .factories import (
    ADULT_BIRTH_DATE,
    MINOR_BIRTH_DATE,
    TempMediaMixin,
    add_document,
    add_guardian,
    complete_application,
    fill_profile,
    make_admin,
    make_applicant,
    make_student,
    make_teacher,
)

UserModel = get_user_model()


class OptionTests(TestCase):
    """Both lists are derived from live data, so neither can fall behind it."""

    def test_not_sure_yet_is_offered_last_and_is_not_a_pathway(self):
        options = interest_options()
        self.assertEqual(options[-1], UNDECIDED_INTEREST)

    def test_the_grades_are_the_catalogs_own_axis(self):
        """A student's answer and a course's range have to be the same
        integers, or the two surfaces mean different things by "Grade 7"."""
        from courses.grades import FILTER_GRADES, grade_name

        options = grade_options()
        self.assertEqual([entry["value"] for entry in options], FILTER_GRADES)
        self.assertEqual(options[0]["label"], grade_name(FILTER_GRADES[0]))
        # The post-school stages are on the same axis, which is what lets an
        # adult applicant answer at all.
        self.assertIn("Adult", [entry["label"] for entry in options])

    def test_a_grade_off_the_axis_is_refused(self):
        self.assertFalse(is_valid_grade(99))
        self.assertFalse(is_valid_grade(0))


class WhoNeedsVettingTests(TestCase):
    """Holding a row is what makes an account need review — nothing else."""

    def test_an_admin_created_student_holds_no_application_and_is_unaffected(self):
        enrolled = make_student(email="enrolled@example.com")

        self.assertIsNone(get_onboarding(enrolled))
        self.assertFalse(has_unapproved_application(enrolled))
        self.assertTrue(can_learn(enrolled))
        self.assertEqual(
            access_state(enrolled),
            {
                "requires_onboarding": False,
                "status": None,
                "needs_action": False,
                "can_access_portal": True,
                "is_approved": True,
            },
        )

    def test_an_applicant_cannot_join_the_programme_until_approved(self):
        applicant = make_applicant()
        start_onboarding_for_signup(applicant)

        self.assertFalse(can_learn(applicant))
        self.assertTrue(has_unapproved_application(applicant))

    def test_a_teacher_never_holds_one(self):
        teacher = make_teacher()
        self.assertIsNone(get_onboarding(teacher))
        # `can_learn` is a student question; a teacher is refused at a student
        # checkout by `IsStudent`, and this must not be what answers them.
        self.assertFalse(can_learn(teacher))

    def test_an_admin_can_always_enrol(self):
        self.assertTrue(can_learn(make_admin()))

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
        # And the door is still shut underneath it.
        self.assertFalse(can_learn(onboarding.user))


class AgeTests(TestCase):
    def setUp(self):
        self.onboarding = start_onboarding_for_signup(make_applicant())

    def test_an_unanswered_birthday_counts_as_a_minor(self):
        """The safe default when we do not know is the one that asks for an
        adult, not the one that waives the requirement."""
        self.assertIsNone(self.onboarding.age)
        self.assertTrue(self.onboarding.is_minor)

    def test_age_is_computed_from_today_rather_than_stored(self):
        self.onboarding.date_of_birth = MINOR_BIRTH_DATE
        self.assertEqual(self.onboarding.age, 15)
        self.assertTrue(self.onboarding.is_minor)

    def test_the_day_before_a_birthday_is_still_the_younger_age(self):
        tomorrow = date.today() + timedelta(days=1)
        self.onboarding.date_of_birth = date(
            tomorrow.year - AGE_OF_MAJORITY, tomorrow.month, tomorrow.day
        )

        self.assertEqual(self.onboarding.age, AGE_OF_MAJORITY - 1)
        self.assertTrue(self.onboarding.is_minor)

    def test_an_adult_applicant_is_not_a_minor(self):
        self.onboarding.date_of_birth = ADULT_BIRTH_DATE
        self.assertFalse(self.onboarding.is_minor)


class MissingRequirementsTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.onboarding = start_onboarding_for_signup(make_applicant())

    def test_a_fresh_application_is_missing_everything(self):
        self.assertTrue(missing_requirements(self.onboarding))

    def test_a_complete_application_is_missing_nothing(self):
        complete_application(self.onboarding)
        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_a_minor_must_name_a_guardian(self):
        """The requirement neither sibling application has."""
        complete_application(self.onboarding)
        self.onboarding.guardians.all().delete()

        self.assertIn(
            f"Add a parent or guardian — everyone under {AGE_OF_MAJORITY} needs one "
            "on their application.",
            missing_requirements(self.onboarding),
        )

    def test_a_minor_must_confirm_their_guardian_agrees(self):
        complete_application(self.onboarding)
        self.onboarding.guardian_consent_accepted = False
        self.onboarding.save()

        self.assertIn(
            "Confirm that your parent or guardian has read the commitment and "
            "agrees to you joining.",
            missing_requirements(self.onboarding),
        )

    def test_an_adult_applicant_is_never_made_to_name_a_guardian(self):
        complete_application(self.onboarding, date_of_birth=ADULT_BIRTH_DATE)
        self.onboarding.guardians.all().delete()
        self.onboarding.guardian_consent_accepted = False
        self.onboarding.save()

        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_a_school_name_is_not_asked_of_somebody_not_in_school(self):
        """The Adult band's reader left school decades ago, and a list that
        assumed otherwise would refuse the reader the catalog was written
        for."""
        complete_application(
            self.onboarding,
            date_of_birth=ADULT_BIRTH_DATE,
            school_type=StudentOnboarding.SchoolType.NOT_IN_SCHOOL,
            school_name="",
            grade_level=15,
        )

        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_a_school_name_is_asked_of_everybody_else(self):
        complete_application(self.onboarding, school_name="")

        self.assertIn("Name the school you are at.", missing_requirements(self.onboarding))

    def test_a_minor_must_have_an_adult_who_confirmed_and_sent_their_id(self):
        """The half of the identity evidence a child cannot produce.

        A contact row on its own is not it — the adult has to tick the
        confirmation, attach front and back of their ID, and record a face
        video, because any piece alone proves nothing and a document with no
        tick may have been uploaded by the applicant.
        """
        complete_application(self.onboarding)
        self.onboarding.guardians.update(identity_confirmed=False)

        self.assertIn(
            "Ask your parent or guardian to tick the confirmation, upload "
            "front and back of the same ID, record a face scan that matches "
            "the ID photo, and pass the identity check.",
            missing_requirements(self.onboarding),
        )

    def test_a_minor_is_asked_for_no_document_of_their_own(self):
        """The whole point of moving the evidence onto the adult: a
        nine-year-old has no government ID and a school record from another
        country proves nothing to a reviewer here."""
        complete_application(self.onboarding)
        self.onboarding.documents.all().delete()

        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_an_adult_applicant_must_send_a_government_id(self):
        complete_application(self.onboarding, date_of_birth=ADULT_BIRTH_DATE)
        self.onboarding.documents.all().delete()
        add_document(
            self.onboarding,
            document_type=StudentDocument.DocumentType.TRANSCRIPT,
            title="Spring report card",
            document_back=None,
            document_back_name="",
        )

        self.assertIn(
            "Upload clear photos of the front and back of your government ID, "
            "driver's license or passport.",
            missing_requirements(self.onboarding),
        )

    def test_an_adult_id_needs_the_back_as_well_as_the_front(self):
        complete_application(self.onboarding, date_of_birth=ADULT_BIRTH_DATE)
        self.onboarding.documents.all().delete()
        add_document(
            self.onboarding,
            document_back=None,
            document_back_name="",
        )

        self.assertIn(
            "Upload clear photos of the front and back of your government ID, "
            "driver's license or passport.",
            missing_requirements(self.onboarding),
        )

    def test_a_government_id_alone_completes_an_adult_application(self):
        complete_application(self.onboarding, date_of_birth=ADULT_BIRTH_DATE)
        self.onboarding.guardians.all().delete()

        self.assertEqual(missing_requirements(self.onboarding), [])

    def test_each_declaration_is_required_on_its_own(self):
        complete_application(self.onboarding)

        self.onboarding.identity_declaration_accepted = False
        self.onboarding.save()
        self.assertIn(
            "Confirm the declaration that the video and documents are yours.",
            missing_requirements(self.onboarding),
        )

        self.onboarding.identity_declaration_accepted = True
        self.onboarding.conduct_declaration_accepted = False
        self.onboarding.save()
        self.assertIn(
            "Read and accept the community commitment.",
            missing_requirements(self.onboarding),
        )

    def test_the_verification_video_is_required(self):
        complete_application(self.onboarding)
        self.onboarding.verification_video = None
        self.onboarding.save()

        self.assertIn(
            "Record and upload your verification video, saying the code on screen.",
            missing_requirements(self.onboarding),
        )


class GuardianTests(TestCase):
    def setUp(self):
        self.onboarding = fill_profile(start_onboarding_for_signup(make_applicant()))

    def test_only_one_guardian_is_ever_primary(self):
        first = add_guardian(self.onboarding)
        second = add_guardian(
            self.onboarding, full_name="Sam Rivers", email="sam@example.com"
        )

        set_primary_guardian(second)

        first.refresh_from_db()
        second.refresh_from_db()
        self.assertFalse(first.is_primary)
        self.assertTrue(second.is_primary)

    def test_removing_the_primary_hands_the_flag_on(self):
        """An application with guardians and no primary is one where "contact
        the parent" resolves to nobody."""
        first = add_guardian(self.onboarding)
        add_guardian(self.onboarding, full_name="Sam Rivers", email="sam@example.com")

        delete_guardian(first)

        self.assertEqual(self.onboarding.guardians.filter(is_primary=True).count(), 1)

    def test_removing_the_last_guardian_leaves_nothing_behind(self):
        delete_guardian(add_guardian(self.onboarding))
        self.assertEqual(self.onboarding.guardians.count(), 0)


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
                status=StudentOnboarding.ApplicationStatus.APPROVED,
            )

    def test_approval_is_what_opens_the_door(self):
        self.assertFalse(can_learn(self.applicant))

        self._approve()
        self.applicant.refresh_from_db()

        self.assertTrue(can_learn(self.applicant))

    def test_approval_fills_only_the_empty_parts_of_a_profile(self):
        """An applicant who edited their profile while they waited meant that
        edit."""
        profile = UserProfile.objects.create(
            user=self.applicant, bio="Something I wrote myself"
        )

        self._approve()
        profile.refresh_from_db()

        self.assertEqual(profile.bio, "Something I wrote myself")
        # The empty ones are filled.
        self.assertEqual(profile.city, "Atlanta")
        self.assertEqual(profile.date_of_birth, MINOR_BIRTH_DATE)

    def test_approval_creates_a_profile_when_there_is_none(self):
        self._approve()

        profile = UserProfile.objects.get(user=self.applicant)
        self.assertEqual(profile.bio, self.onboarding.about)

    def test_a_decision_notifies_the_applicant_and_emails_their_guardian(self):
        """A thirteen-year-old's inbox is frequently not read, and a decision
        about whether a child joins is one their parent is entitled to see."""
        self._approve()

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.applicant, related_object_type="student_onboarding"
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.applicant.email, mail.outbox[0].to)
        self.assertIn("dana.rivers@example.com", mail.outbox[0].to)

    def test_a_family_sharing_an_address_is_not_mailed_twice(self):
        self.onboarding.guardians.update(email=self.applicant.email.upper())

        self._approve()

        self.assertEqual(len(mail.outbox[0].to), 1)

    def test_changes_requested_reopens_the_application_at_the_first_step(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=StudentOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="We couldn't read your school ID — can you send a clearer photo?",
        )

        self.onboarding.refresh_from_db()
        self.assertTrue(self.onboarding.is_editable)
        self.assertEqual(self.onboarding.step, StudentOnboarding.Step.PROFILE)
        self.assertFalse(can_learn(self.applicant))

    def test_resubmitting_clears_the_previous_decision(self):
        review_onboarding(
            self.onboarding,
            admin=self.admin,
            status=StudentOnboarding.ApplicationStatus.CHANGES_REQUESTED,
            notes="A clearer photo please.",
        )
        submit_onboarding(self.onboarding)

        self.onboarding.refresh_from_db()
        self.assertEqual(self.onboarding.review_notes, "")
        self.assertIsNone(self.onboarding.reviewed_at)
        self.assertIsNone(self.onboarding.reviewed_by)

    def test_approving_twice_is_harmless(self):
        self._approve()
        apply_to_profiles(self.onboarding)

        self.applicant.refresh_from_db()
        self.assertTrue(can_learn(self.applicant))


class RejectionTests(TempMediaMixin, TestCase):
    """What a refusal does, which since Dec 2026 is close the account.

    The application is the only reason a student account exists — nothing
    else creates a `StudentOnboarding` row — so a refusal that left the
    account standing left somebody signed in holding nothing, listed in
    Admin -> Students as an active learner, and left a child's date of birth,
    their guardian's photo ID and a video of their face in a database with no
    further use for any of it.
    """

    def setUp(self):
        super().setUp()
        self.admin = make_admin()
        self.applicant = make_applicant()
        self.onboarding = complete_application(
            start_onboarding_for_signup(self.applicant)
        )
        submit_onboarding(self.onboarding)
        mail.outbox.clear()

    def _reject(self):
        with self.captureOnCommitCallbacks(execute=True):
            return review_onboarding(
                self.onboarding,
                admin=self.admin,
                status=StudentOnboarding.ApplicationStatus.REJECTED,
                notes="The video and the ID are different people.",
            )

    def test_the_account_and_the_application_both_go(self):
        applicant_pk = self.applicant.pk
        onboarding_pk = self.onboarding.pk

        self._reject()

        self.assertFalse(UserModel.objects.filter(pk=applicant_pk).exists())
        self.assertFalse(StudentOnboarding.objects.filter(pk=onboarding_pk).exists())
        # By cascade, so nothing of the application is left behind either.
        self.assertFalse(
            StudentGuardian.objects.filter(onboarding_id=onboarding_pk).exists()
        )
        self.assertFalse(
            StudentDocument.objects.filter(onboarding_id=onboarding_pk).exists()
        )

    def test_the_uploads_go_too(self):
        """Django deletes rows and leaves their files on disk, so the video,
        the documents and the adult's ID are removed by hand — otherwise a
        refused application's media outlives every trace of who it belonged
        to."""
        paths = [self.onboarding.verification_video.path]
        for row in self.onboarding.documents.all():
            paths.append(row.document.path)
            if row.document_back:
                paths.append(row.document_back.path)
        for row in self.onboarding.guardians.all():
            paths.append(row.id_document.path)
            paths.append(row.id_document_back.path)
            paths.append(row.face_video.path)
        self.assertTrue(all(os.path.exists(path) for path in paths))

        self._reject()

        for path in paths:
            self.assertFalse(os.path.exists(path), path)

    def test_the_decision_still_reaches_them_and_their_guardians(self):
        """The email is queued before the delete and sent on commit, so it
        carries the notes and arrives even though the account is gone."""
        self._reject()

        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertCountEqual(
            sent.to, ["applicant@example.com", "dana.rivers@example.com"]
        )
        self.assertIn("The video and the ID are different people.", sent.body)

    def test_the_email_does_not_send_them_to_a_portal_that_is_gone(self):
        self._reject()

        body = mail.outbox[0].body
        self.assertIn("closed the account", body)
        self.assertNotIn("/studentportal", body)

    def test_no_in_app_notice_is_written(self):
        """The bell it would ring belongs to an account deleted moments
        later, so the email is the whole of what a refused applicant gets."""
        self._reject()

        self.assertFalse(
            Notification.objects.filter(verb="STUDENT_ONBOARDING_REJECTED").exists()
        )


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
            verb="STUDENT_ONBOARDING_SUBMITTED"
        ).values_list("recipient__email", flat=True)
        self.assertCountEqual(told, ["one@example.com", "two@example.com"])

    def test_the_applicant_gets_a_receipt(self):
        onboarding = complete_application(start_onboarding_for_signup(make_applicant()))

        with self.captureOnCommitCallbacks(execute=True):
            submit_onboarding(onboarding)

        self.assertTrue(
            Notification.objects.filter(
                recipient=onboarding.user, verb="STUDENT_ONBOARDING_RECEIVED"
            ).exists()
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("dana.rivers@example.com", mail.outbox[0].to)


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
        add_guardian(onboarding)
        onboarding.refresh_from_db()

        self.assertEqual(onboarding.verification_code, original)
