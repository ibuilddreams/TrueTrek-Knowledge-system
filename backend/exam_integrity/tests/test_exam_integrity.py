"""Exam integrity: consent, the log, the recording and who hears about it.

What these pin is the handful of properties the feature exists for, and in
particular the ones a careless edit would quietly invert:

* a quiz with no policy is **completely untouched** — no session, no gate, no
  extra field in its payload — because that is every quiz that existed before
  this app did;
* a supervised paper cannot be started by somebody who has not agreed to it,
  and a **minor's** paper cannot be started on the child's say-so alone;
* the violation log is append-only and its cached count cannot drift from it;
* the people who need telling are told **once**, however many rules are
  tripped in the same four seconds;
* a recording segment is numbered by the server and a retried upload is one
  row rather than two copies of the same minute;
* and a recording is readable by the course's own teacher and by nobody else.
"""

from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from modules.models import Module
from quizzes.models import Choice, Question, Quiz, QuizAttempt
from student_onboarding.models import StudentGuardian, StudentOnboarding

from .. import services
from ..consent import build_guardian_consent_link, guardian_consent_token_generator
from ..models import (
    ExamIntegrityEvent,
    ExamIntegrityPolicy,
    ExamProctoringConsent,
    ExamRecordingSegment,
    ExamSession,
)

UserModel = get_user_model()

VIOLATION = ExamIntegrityEvent.EventType.COPY_BLOCKED


def _make_user(username, role=UserModel.Roles.STUDENT):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=role,
    )


def _make_quiz(prefix="ei", *, proctored=True, **policy_kwargs):
    category = Category.objects.create(name=f"Category {prefix}")
    course = Course.objects.create(
        title=f"Course {prefix}", code=f"EI-{prefix.upper()}", category=category
    )
    module = Module.objects.create(course=course, title="Module 1", order=1)
    quiz = Quiz.objects.create(
        course=course,
        module=module,
        title=f"{prefix} quiz",
        status=Status.PUBLISHED,
        passing_score=40,
        order=1,
    )
    question = Question.objects.create(quiz=quiz, text="Q1", marks=1, order=1)
    for index in range(4):
        Choice.objects.create(
            question=question, text=f"choice {index}", is_correct=index == 0
        )
    if proctored:
        ExamIntegrityPolicy.objects.create(quiz=quiz, **policy_kwargs)
    return course, quiz


def _enrol(student, course):
    return Enrollment.objects.create(
        student=student, course=course, status=Enrollment.EnrollmentStatus.ACTIVE
    )


def _make_minor(student, *, guardian_email="parent@example.com"):
    """An application saying this student is a child, with an adult on it."""
    onboarding = StudentOnboarding.objects.create(
        user=student,
        date_of_birth=date.today() - timedelta(days=365 * 12),
    )
    StudentGuardian.objects.create(
        onboarding=onboarding,
        full_name="Pat Carer",
        email=guardian_email,
        is_primary=True,
    )
    return onboarding


class PolicyTests(TestCase):
    def test_a_quiz_with_no_policy_is_not_proctored(self):
        _, quiz = _make_quiz("none", proctored=False)
        self.assertIsNone(services.policy_for(quiz))
        self.assertFalse(services.is_proctored(quiz))

    def test_a_disabled_policy_reads_as_no_policy(self):
        """Turning proctoring off must not require throwing the settings
        away, so `is_enabled=False` and no row at all mean the same thing to
        every caller."""
        _, quiz = _make_quiz("off", is_enabled=False)
        self.assertIsNone(services.policy_for(quiz))

    def test_capture_config_is_absent_when_nothing_is_recorded(self):
        _, quiz = _make_quiz("norec", require_screen_recording=False)
        self.assertIsNone(services.exam_capture_config(services.policy_for(quiz)))

    def test_capture_config_tells_the_browser_what_to_record(self):
        _, quiz = _make_quiz("rec")
        config = services.exam_capture_config(services.policy_for(quiz))
        self.assertIn("segment_seconds", config)
        self.assertIn("mime_types", config)


class ConsentStateTests(TestCase):
    def setUp(self):
        self.student = _make_user("consent_student")
        _, self.quiz = _make_quiz("consent")
        self.policy = services.policy_for(self.quiz)

    def test_an_adult_only_needs_their_own_agreement(self):
        state = services.consent_state(self.student, self.policy)
        self.assertTrue(state["student_consent_required"])
        self.assertFalse(state["guardian_consent_required"])
        self.assertFalse(state["satisfied"])

        services.accept_student_consent(self.student)
        state = services.consent_state(self.student, self.policy)
        self.assertTrue(state["satisfied"])

    def test_a_minor_also_needs_the_adult_on_their_application(self):
        _make_minor(self.student)
        services.accept_student_consent(self.student)

        state = services.consent_state(self.student, self.policy)
        self.assertTrue(state["guardian_consent_required"])
        self.assertFalse(state["satisfied"])
        self.assertTrue(state["guardian_on_file"])

    def test_an_account_with_no_application_is_treated_as_an_adult(self):
        """Every student an admin created, invited, seeded or who came in
        through Google holds no application — we do not know their age and
        have no adult to write to. Requiring one would make the exam
        unsittable for the whole existing roster."""
        services.accept_student_consent(self.student)
        state = services.consent_state(self.student, self.policy)
        self.assertFalse(state["is_minor"])
        self.assertTrue(state["satisfied"])

    def test_the_guardian_hint_is_masked(self):
        _make_minor(self.student, guardian_email="verylongparent@example.com")
        hint = services.consent_state(self.student, self.policy)["guardian_email_hint"]
        self.assertTrue(hint.endswith("@example.com"))
        self.assertNotIn("verylongparent", hint)


class GuardianConsentLinkTests(TestCase):
    def setUp(self):
        self.student = _make_user("link_student")
        _make_minor(self.student)
        _, self.quiz = _make_quiz("link")

    def test_the_link_grants_the_adults_half_and_nothing_else(self):
        services.request_guardian_consent(self.student, quiz=self.quiz)
        consent = ExamProctoringConsent.objects.get(student=self.student)
        self.assertFalse(consent.is_guardian_granted)

        services.accept_guardian_consent(consent)
        consent.refresh_from_db()
        self.assertTrue(consent.is_guardian_granted)
        # The student's own half is still missing — the adult cannot give it.
        self.assertFalse(consent.is_student_granted)

    def test_sending_a_new_link_retires_the_previous_one(self):
        """Somebody who asks for a replacement thinks the first went astray;
        leaving both live means an address can still be confirmed from a mail
        that may have gone somewhere it should not have."""
        services.request_guardian_consent(self.student)
        consent = ExamProctoringConsent.objects.get(student=self.student)
        old_token = guardian_consent_token_generator.make_token(consent)

        services.request_guardian_consent(self.student)
        consent.refresh_from_db()
        self.assertFalse(guardian_consent_token_generator.check_token(consent, old_token))
        new_token = guardian_consent_token_generator.make_token(consent)
        self.assertTrue(guardian_consent_token_generator.check_token(consent, new_token))

    def test_a_link_stops_working_when_the_address_changes(self):
        services.request_guardian_consent(self.student)
        consent = ExamProctoringConsent.objects.get(student=self.student)
        token = guardian_consent_token_generator.make_token(consent)

        consent.guardian_email = "someone.else@example.com"
        consent.save(update_fields=["guardian_email"])
        self.assertFalse(guardian_consent_token_generator.check_token(consent, token))

    def test_asking_with_nobody_on_file_says_so_rather_than_doing_nothing(self):
        orphan = _make_user("orphan_student")
        with self.assertRaises(services.ExamIntegrityError):
            services.request_guardian_consent(orphan)

    def test_the_email_describes_what_is_recorded(self):
        mail.outbox = []
        services.request_guardian_consent(self.student, quiz=self.quiz)
        self.assertEqual(len(mail.outbox), 1)
        body = mail.outbox[0].body
        self.assertIn("records the screen", body)
        # A consent request that does not say what is *not* collected is a
        # formality rather than a permission.
        self.assertIn("camera", body)

    def test_the_link_points_at_the_public_page(self):
        consent = services.get_or_create_consent(self.student)
        consent.guardian_email = "parent@example.com"
        consent.save()
        self.assertIn("/exam-consent?uid=", build_guardian_consent_link(consent))


class SessionTests(TestCase):
    def setUp(self):
        self.student = _make_user("session_student")
        self.course, self.quiz = _make_quiz("session")
        _enrol(self.student, self.course)
        self.attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student)

    def test_no_session_is_opened_for_an_unproctored_quiz(self):
        _, plain = _make_quiz("plain", proctored=False)
        attempt = QuizAttempt.objects.create(quiz=plain, student=self.student)
        self.assertIsNone(services.open_exam_session(attempt))

    def test_opening_twice_returns_the_same_session(self):
        """Resuming is the ordinary way back into an attempt — a reload, a
        dropped connection, a closed laptop — and each must find the session
        it left rather than start a second one beside it."""
        first = services.open_exam_session(self.attempt)
        second = services.open_exam_session(self.attempt)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(ExamSession.objects.count(), 1)

    def test_the_policy_is_frozen_onto_the_session(self):
        session = services.open_exam_session(self.attempt)
        policy = ExamIntegrityPolicy.objects.get(quiz=self.quiz)
        policy.warning_threshold = 99
        policy.save()
        session.refresh_from_db()
        self.assertNotEqual(session.policy_snapshot["warning_threshold"], 99)

    def test_ending_is_idempotent(self):
        session = services.open_exam_session(self.attempt)
        services.end_exam_session(session)
        first_ended_at = session.ended_at
        services.end_exam_session(session)
        self.assertEqual(session.ended_at, first_ended_at)


class EventLogTests(TestCase):
    def setUp(self):
        self.student = _make_user("event_student")
        self.course, self.quiz = _make_quiz("event", warning_threshold=3)
        _enrol(self.student, self.course)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student)
        self.session = services.open_exam_session(attempt)

    def test_a_violation_counts_and_an_ordinary_event_does_not(self):
        services.record_event(self.session, VIOLATION)
        self.session.refresh_from_db()
        self.assertEqual(self.session.violation_count, 1)

        services.record_event(
            self.session, ExamIntegrityEvent.EventType.RECORDING_STARTED
        )
        self.session.refresh_from_db()
        self.assertEqual(self.session.violation_count, 1)

    def test_the_cached_count_matches_the_rows_behind_it(self):
        for _ in range(4):
            services.record_event(self.session, VIOLATION)
        self.session.refresh_from_db()
        rows = ExamIntegrityEvent.objects.filter(
            session=self.session, severity=ExamIntegrityEvent.Severity.VIOLATION
        ).count()
        self.assertEqual(self.session.violation_count, rows)

    def test_the_student_is_told_what_they_tripped(self):
        outcome = services.record_event(
            self.session, ExamIntegrityEvent.EventType.PASTE_BLOCKED
        )
        self.assertIn("Pasting", outcome["message"])
        self.assertFalse(outcome["warned"])

    def test_crossing_the_threshold_escalates_exactly_once(self):
        """A student who trips five rules in four seconds generates one
        message home, not five."""
        mail.outbox = []
        with self.captureOnCommitCallbacks(execute=True):
            for _ in range(5):
                services.record_event(self.session, VIOLATION)
        self.session.refresh_from_db()
        self.assertIsNotNone(self.session.guardian_notified_at)
        self.assertEqual(len(mail.outbox), 1)

    def test_auto_submit_is_off_unless_somebody_sets_it(self):
        """Ending somebody's exam automatically is a punishment handed out
        by a heuristic. It is never the default."""
        for _ in range(9):
            outcome = services.record_event(self.session, VIOLATION)
        self.assertFalse(outcome["must_end"])

    def test_auto_submit_fires_when_it_is_set(self):
        policy = ExamIntegrityPolicy.objects.get(quiz=self.quiz)
        policy.auto_submit_threshold = 2
        policy.save()
        attempt = QuizAttempt.objects.create(
            quiz=self.quiz, student=self.student, attempt_number=2
        )
        session = services.open_exam_session(attempt)
        services.record_event(session, VIOLATION)
        outcome = services.record_event(session, VIOLATION)
        self.assertTrue(outcome["must_end"])

    def test_a_broken_fan_out_never_costs_the_student_their_paper(self):
        """Nothing in this app may be the reason an exam fails."""
        with patch(
            "exam_integrity.services._record_event", side_effect=RuntimeError("boom")
        ):
            outcome = services.record_event(self.session, VIOLATION)
        self.assertIn("violation_count", outcome)

    def test_refusing_to_share_the_screen_is_a_violation(self):
        services.set_recording_status(
            self.session, ExamSession.RecordingStatus.REFUSED
        )
        self.session.refresh_from_db()
        self.assertEqual(self.session.violation_count, 1)


class EscalationRecipientTests(TestCase):
    def test_a_minors_guardians_are_written_to(self):
        student = _make_user("minor_student")
        _make_minor(student, guardian_email="mum@example.com")
        course, quiz = _make_quiz("minor", warning_threshold=1)
        _enrol(student, course)
        attempt = QuizAttempt.objects.create(quiz=quiz, student=student)
        session = services.open_exam_session(attempt)

        mail.outbox = []
        with self.captureOnCommitCallbacks(execute=True):
            services.record_event(session, VIOLATION)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("mum@example.com", mail.outbox[0].to)

    def test_an_adults_exam_is_not_reported_to_a_third_party(self):
        """An adult student's exam is between them and their teacher.
        Mailing somebody else because a row happened to exist would be a
        disclosure nobody agreed to."""
        student = _make_user("adult_student")
        onboarding = StudentOnboarding.objects.create(
            user=student, date_of_birth=date.today() - timedelta(days=365 * 30)
        )
        StudentGuardian.objects.create(
            onboarding=onboarding,
            full_name="Next of kin",
            email="kin@example.com",
            is_primary=True,
        )
        course, quiz = _make_quiz("adult", warning_threshold=1)
        _enrol(student, course)
        attempt = QuizAttempt.objects.create(quiz=quiz, student=student)
        session = services.open_exam_session(attempt)

        mail.outbox = []
        with self.captureOnCommitCallbacks(execute=True):
            services.record_event(session, VIOLATION)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("kin@example.com", mail.outbox[0].to)

    def test_the_courses_teachers_are_notified(self):
        from notifications.models import Notification

        teacher = _make_user("flag_teacher", role=UserModel.Roles.TEACHER)
        student = _make_user("flag_student")
        course, quiz = _make_quiz("flag", warning_threshold=1)
        CourseInstructor.objects.create(course=course, instructor=teacher)
        _enrol(student, course)
        attempt = QuizAttempt.objects.create(quiz=quiz, student=student)
        session = services.open_exam_session(attempt)

        with self.captureOnCommitCallbacks(execute=True):
            services.record_event(session, VIOLATION)
        self.assertTrue(
            Notification.objects.filter(
                recipient=teacher, related_object_type="exam_integrity"
            ).exists()
        )


def _clip(name="clip.webm", size=4096):
    return SimpleUploadedFile(name, b"0" * size, content_type="video/webm")


class RecordingTests(TestCase):
    def setUp(self):
        self.student = _make_user("rec_student")
        self.course, self.quiz = _make_quiz("rec")
        _enrol(self.student, self.course)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student)
        self.session = services.open_exam_session(attempt)

    def test_the_server_numbers_the_segments(self):
        """A recorder that crashed and came back would otherwise renumber
        from zero and overwrite the first half of the paper."""
        for index in range(3):
            services.store_recording_segment(
                session=self.session,
                user=self.student,
                upload=_clip(),
                client_key=f"key-{index}",
            )
        self.assertEqual(
            list(
                ExamRecordingSegment.objects.filter(session=self.session)
                .order_by("index")
                .values_list("index", flat=True)
            ),
            [0, 1, 2],
        )

    def test_a_retried_upload_is_one_row(self):
        for _ in range(2):
            services.store_recording_segment(
                session=self.session,
                user=self.student,
                upload=_clip(),
                client_key="same-key",
            )
        self.assertEqual(
            ExamRecordingSegment.objects.filter(session=self.session).count(), 1
        )

    def test_an_empty_container_is_dropped_but_still_closes_the_paper(self):
        segment = services.store_recording_segment(
            session=self.session,
            user=self.student,
            upload=_clip(size=10),
            client_key="tiny",
            end=True,
        )
        self.assertIsNone(segment)
        self.session.refresh_from_db()
        self.assertEqual(self.session.status, ExamSession.SessionStatus.ENDED)

    def test_a_format_we_cannot_play_back_is_refused_at_the_door(self):
        bad = SimpleUploadedFile("clip.txt", b"0" * 4096, content_type="text/plain")
        with self.assertRaises(services.ExamIntegrityError):
            services.store_recording_segment(
                session=self.session, user=self.student, upload=bad, client_key="bad"
            )

    def test_somebody_elses_recording_cannot_be_posted(self):
        intruder = _make_user("intruder")
        with self.assertRaises(services.ExamIntegrityError):
            services.store_recording_segment(
                session=self.session, user=intruder, upload=_clip(), client_key="x"
            )

    def test_the_first_segment_moves_the_session_into_recording(self):
        services.store_recording_segment(
            session=self.session, user=self.student, upload=_clip(), client_key="k"
        )
        self.session.refresh_from_db()
        self.assertEqual(
            self.session.recording_status, ExamSession.RecordingStatus.RECORDING
        )


class AttemptGateTests(APITestCase):
    """The door: `quizzes.StartQuizAttemptView` with proctoring in front."""

    def setUp(self):
        self.student = _make_user("gate_student")
        self.course, self.quiz = _make_quiz("gate")
        _enrol(self.student, self.course)
        self.client.force_authenticate(self.student)
        self.url = f"/api/quizzes/{self.quiz.id}/attempts/"

    def test_an_unagreed_paper_is_refused_with_the_conditions(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("integrity_gate", response.data["data"])
        self.assertFalse(response.data["data"]["integrity_gate"]["satisfied"])

    def test_an_agreed_paper_starts_and_carries_the_lockdown(self):
        services.accept_student_consent(self.student)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        integrity = response.data["data"]["integrity"]
        self.assertIsNotNone(integrity)
        self.assertTrue(integrity["policy"]["block_copy_paste"])
        self.assertIsNotNone(integrity["capture"])

    def test_an_ordinary_quiz_carries_no_integrity_block_at_all(self):
        course, plain = _make_quiz("plaingate", proctored=False)
        _enrol(self.student, course)
        response = self.client.post(f"/api/quizzes/{plain.id}/attempts/")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["data"]["integrity"])
        self.assertEqual(ExamSession.objects.count(), 0)

    def test_a_minor_cannot_start_on_their_own_say_so(self):
        _make_minor(self.student)
        services.accept_student_consent(self.student)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_submitting_the_paper_closes_the_sitting(self):
        services.accept_student_consent(self.student)
        start = self.client.post(self.url)
        attempt_id = start.data["data"]["attempt_id"]
        response = self.client.post(
            f"/api/quizzes/attempts/{attempt_id}/submit/", {"answers": []}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        session = ExamSession.objects.get(attempt_id=attempt_id)
        self.assertEqual(session.status, ExamSession.SessionStatus.ENDED)


class StudentEndpointTests(APITestCase):
    def setUp(self):
        self.student = _make_user("api_student")
        self.other = _make_user("api_other")
        self.course, self.quiz = _make_quiz("api", warning_threshold=2)
        _enrol(self.student, self.course)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student)
        self.session = services.open_exam_session(attempt)
        self.client.force_authenticate(self.student)

    def test_reporting_a_violation_answers_with_the_warning(self):
        response = self.client.post(
            f"/api/exam-integrity/sessions/{self.session.id}/events/",
            {"event_type": VIOLATION},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["violation_count"], 1)
        self.assertTrue(response.data["data"]["accepted"])

    def test_an_invented_event_type_is_refused(self):
        """This endpoint is reachable by any student for their own sitting;
        an unvalidated string would let somebody write whatever they liked
        into the evidence behind their own mark."""
        response = self.client.post(
            f"/api/exam-integrity/sessions/{self.session.id}/events/",
            {"event_type": "NOTHING_HAPPENED"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_metadata_is_bounded(self):
        response = self.client.post(
            f"/api/exam-integrity/sessions/{self.session.id}/events/",
            {
                "event_type": VIOLATION,
                "metadata": {"key": "c", "nonsense": "x" * 5000},
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        event = ExamIntegrityEvent.objects.filter(session=self.session).last()
        self.assertEqual(event.metadata, {"key": "c"})

    def test_another_students_session_is_a_404_not_a_403(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/exam-integrity/sessions/{self.session.id}/events/",
            {"event_type": VIOLATION},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_an_event_after_the_paper_closed_is_accepted_quietly(self):
        """The last few events of a paper race the submit that closed it;
        refusing them loudly would put a red toast in front of somebody who
        has already finished."""
        services.end_exam_session(self.session)
        response = self.client.post(
            f"/api/exam-integrity/sessions/{self.session.id}/events/",
            {"event_type": VIOLATION},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["data"]["accepted"])

    def test_the_conditions_endpoint_describes_an_unproctored_quiz_honestly(self):
        _, plain = _make_quiz("plainapi", proctored=False)
        response = self.client.get(f"/api/exam-integrity/quizzes/{plain.id}/conditions/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["data"]["is_proctored"])


class ReviewAccessTests(APITestCase):
    def setUp(self):
        self.student = _make_user("rev_student")
        self.teacher = _make_user("rev_teacher", role=UserModel.Roles.TEACHER)
        self.stranger = _make_user("rev_stranger", role=UserModel.Roles.TEACHER)
        self.admin = _make_user("rev_admin", role=UserModel.Roles.ADMIN)
        self.course, self.quiz = _make_quiz("rev")
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        _enrol(self.student, self.course)
        attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student)
        self.session = services.open_exam_session(attempt)
        self.segment = services.store_recording_segment(
            session=self.session, user=self.student, upload=_clip(), client_key="k"
        )

    def test_the_courses_own_teacher_may_read_the_log(self):
        self.client.force_authenticate(self.teacher)
        response = self.client.get(
            f"/api/exam-integrity/review/sessions/{self.session.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("events", response.data["data"])

    def test_a_teacher_of_another_course_may_not(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.get(
            f"/api/exam-integrity/review/sessions/{self.session.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_a_student_may_not_read_the_review_at_all(self):
        self.client.force_authenticate(self.student)
        response = self.client.get(
            f"/api/exam-integrity/review/sessions/{self.session.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_the_list_is_scoped_to_what_a_teacher_teaches(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.get("/api/exam-integrity/review/sessions/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["count"], 0)

    def test_a_recording_is_never_a_plain_media_url(self):
        """It is streamed behind the reviewer check, so nothing outlives it
        — this is video of a named child's desktop."""
        self.client.force_authenticate(self.teacher)
        response = self.client.get(
            f"/api/exam-integrity/review/segments/{self.segment.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(self.stranger)
        response = self.client.get(
            f"/api/exam-integrity/review/segments/{self.segment.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_a_student_sees_their_own_sitting_without_the_timeline(self):
        self.client.force_authenticate(self.student)
        response = self.client.get(f"/api/exam-integrity/sessions/{self.session.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("events", response.data["data"])


class PolicyEndpointTests(APITestCase):
    def setUp(self):
        self.teacher = _make_user("pol_teacher", role=UserModel.Roles.TEACHER)
        self.course, self.quiz = _make_quiz("pol", proctored=False)
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        self.client.force_authenticate(self.teacher)
        self.url = f"/api/exam-integrity/policies/{self.quiz.id}/"

    def test_a_quiz_with_no_policy_reads_as_null(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["data"])

    def test_putting_creates_then_updates(self):
        created = self.client.put(self.url, {"is_enabled": True}, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        updated = self.client.put(self.url, {"warning_threshold": 5}, format="json")
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(ExamIntegrityPolicy.objects.filter(quiz=self.quiz).count(), 1)
        self.assertEqual(updated.data["data"]["warning_threshold"], 5)

    def test_auto_submit_below_the_warning_is_refused(self):
        """The warning exists so a student can stop; ending the paper before
        anybody has been told is simply a mistake."""
        response = self.client.put(
            self.url,
            {"is_enabled": True, "warning_threshold": 5, "auto_submit_threshold": 2},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ReviewFilterTests(APITestCase):
    """The attempt filter: how a teacher reaches a sitting from the paper."""

    def setUp(self):
        self.teacher = _make_user("filter_teacher", role=UserModel.Roles.TEACHER)
        self.student = _make_user("filter_student")
        self.course, self.quiz = _make_quiz("filter")
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        _enrol(self.student, self.course)
        self.attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student)
        self.session = services.open_exam_session(self.attempt)
        other = QuizAttempt.objects.create(
            quiz=self.quiz, student=self.student, attempt_number=2
        )
        services.open_exam_session(other)
        self.client.force_authenticate(self.teacher)

    def test_filtering_by_attempt_finds_exactly_that_sitting(self):
        response = self.client.get(
            f"/api/exam-integrity/review/sessions/?attempt={self.attempt.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["count"], 1)
        self.assertEqual(
            response.data["data"]["results"][0]["id"], self.session.id
        )

    def test_an_attempt_with_no_sitting_finds_nothing(self):
        _, plain = _make_quiz("filterplain", proctored=False)
        attempt = QuizAttempt.objects.create(quiz=plain, student=self.student)
        response = self.client.get(
            f"/api/exam-integrity/review/sessions/?attempt={attempt.id}"
        )
        self.assertEqual(response.data["data"]["count"], 0)
