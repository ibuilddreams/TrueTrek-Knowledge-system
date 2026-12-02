"""Worker-thread behaviour for the Brand Kit builder, driven synchronously.

`_run_generation` and `_run_matching` are called directly rather than through
`start_kit_generation`, so the work happens on the test's own connection and
inside its transaction — the same approach `test_services.py` takes with
`_run_review`.
"""

import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from ai_courses.providers.base import ProviderError, ProviderQuotaError, ProviderResult
from notifications.models import Notification

from .. import kit_document
from ..kit_services import (
    KIT_DEADLINE_SECONDS,
    KIT_TIMEOUT_SECONDS,
    MATCH_DEADLINE_SECONDS,
    MATCH_TIMEOUT_SECONDS,
    SPONSOR_MATCH_MIN_SCORE,
    BrandKitError,
    _run_generation,
    _run_matching,
    ensure_kit_not_stale,
    has_kit_in_flight,
    match_readiness,
    render_kit_pdf,
    set_intro_status,
    share_with_team,
    start_kit_validation,
    start_sponsor_matching,
)
from ..services import (
    MAX_TRANSPORT_ATTEMPTS,
    REVIEW_DEADLINE_SECONDS,
    REVIEW_TIMEOUT_SECONDS,
    ensure_review_not_stale,
    has_review_in_flight,
    reap_stale_reviews,
)
from ..models import BrandKit, MediaKitReview, SponsorMatchRun
from .test_kit_validators import COMPLETE_ANSWERS

UserModel = get_user_model()


KIT_PAYLOAD = {
    "athlete_name": "Jordan Ellis",
    "tagline": "The guard your customers already follow",
    "sport_line": "Point Guard · Class of 2027 · Atlanta, GA",
    "bio": "I play point guard for Westside High.",
    "brand_pillars": [{"title": "Work", "detail": "First in the gym."}],
    "brand_voice": "Direct and warm.",
    "color_palette": [{"name": "Court", "hex": "#123456"}, {"name": "Chalk", "hex": "#F7F7F7"}],
    "achievements": ["All-Region first team 2025"],
    "academics": ["3.8 GPA"],
    "audience_summary": "A local audience of players and parents.",
    "audience_demographics": "Mostly 13-24 in Atlanta.",
    "social_platforms": [{"platform": "Instagram", "followers": "999999"}],
    "value_proposition": "Your sign in front of the people who shop with you.",
    "deliverables": [{"title": "Two posts a month", "detail": "Feed posts, not stories."}],
    "packages": [
        {"name": "Season", "description": "Full season", "includes": ["Two posts a month"]}
    ],
    "call_to_action": "Reply and we'll set up ten minutes.",
    "contact": {"email": "jordan@example.com"},
    "gaps_to_fill": ["Add your average likes per post"],
}

MATCH_PAYLOAD = {
    "headline": "You're ready for local deals.",
    "matches": [
        {
            "business_type": "Independent gym",
            "why_fit": "Your audience already trains.",
            "pitch_angle": "Local faces sell memberships.",
            "deliverables": ["Two posts a month"],
            "where_to_find": "Look at the gyms within a few miles of your school.",
            "outreach_subject": "Partnering this season",
            "outreach_body": "Hi [business name], I'm Jordan.",
        }
    ],
}


def make_student(username="kitbuilder"):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=UserModel.Roles.STUDENT,
    )


def provider_returning(payload):
    def _generate_course(prompt, schema, timeout, files=None):
        return ProviderResult(text=json.dumps(payload))

    provider = patch("brand_validator.kit_services.get_provider").start()
    provider.return_value.generate_course.side_effect = _generate_course
    return provider


class GenerationTests(TestCase):
    def setUp(self):
        self.student = make_student()
        self.kit = BrandKit.objects.create(student=self.student, answers=COMPLETE_ANSWERS)
        self.addCleanup(patch.stopall)
        provider_returning(KIT_PAYLOAD)
        # The review's own worker is irrelevant here; what matters is that the
        # row was created and linked.
        patch("brand_validator.services.threading.Thread").start()

    def test_writes_the_kit_renders_a_pdf_and_starts_the_review(self):
        _run_generation(self.kit.id)
        self.kit.refresh_from_db()

        self.assertEqual(self.kit.status, BrandKit.KitStatus.COMPLETED)
        self.assertEqual(self.kit.tagline, KIT_PAYLOAD["tagline"])
        self.assertTrue(self.kit.pdf)
        with self.kit.pdf.open("rb") as handle:
            self.assertTrue(handle.read(5).startswith(b"%PDF"))

        self.assertIsNotNone(self.kit.review)
        self.assertEqual(self.kit.review.student_id, self.student.id)
        self.assertEqual(self.kit.validation_note, "")

    def test_audience_numbers_survive_the_model_inflating_them(self):
        _run_generation(self.kit.id)
        self.kit.refresh_from_db()
        self.assertEqual(self.kit.social_platforms[0]["followers"], "4200")

    def test_a_provider_failure_leaves_a_terminal_row_with_a_safe_message(self):
        patch.stopall()
        patch("brand_validator.kit_services.get_provider").start().return_value.generate_course.side_effect = ProviderError(
            "raw provider detail"
        )

        _run_generation(self.kit.id)
        self.kit.refresh_from_db()

        self.assertEqual(self.kit.status, BrandKit.KitStatus.FAILED)
        self.assertNotIn("raw provider detail", self.kit.error_message)

    def test_a_spent_quota_is_its_own_message(self):
        patch.stopall()
        patch("brand_validator.kit_services.get_provider").start().return_value.generate_course.side_effect = ProviderQuotaError(
            "429"
        )

        _run_generation(self.kit.id)
        self.kit.refresh_from_db()
        self.assertEqual(self.kit.status, BrandKit.KitStatus.FAILED)
        self.assertIn("capacity", self.kit.error_message)

    def test_non_json_is_a_failure_not_a_crash(self):
        patch.stopall()
        provider = patch("brand_validator.kit_services.get_provider").start()
        provider.return_value.generate_course.return_value = ProviderResult(text="not json")

        _run_generation(self.kit.id)
        self.kit.refresh_from_db()
        self.assertEqual(self.kit.status, BrandKit.KitStatus.FAILED)

    def test_a_pdf_failure_costs_the_review_not_the_kit(self):
        with patch.object(kit_document, "PDF_AVAILABLE", False):
            _run_generation(self.kit.id)

        self.kit.refresh_from_db()
        self.assertEqual(self.kit.status, BrandKit.KitStatus.COMPLETED)
        self.assertFalse(self.kit.pdf)
        self.assertIsNone(self.kit.review)
        self.assertTrue(self.kit.validation_note)

    def test_a_review_already_running_is_reported_not_raised(self):
        MediaKitReview.objects.create(
            student=self.student,
            original_name="their-own.pdf",
            status=MediaKitReview.ReviewStatus.PROCESSING,
        )

        _run_generation(self.kit.id)
        self.kit.refresh_from_db()

        self.assertEqual(self.kit.status, BrandKit.KitStatus.COMPLETED)
        self.assertIsNone(self.kit.review)
        self.assertIn("already have a media kit", self.kit.validation_note)


class PdfTests(TestCase):
    def setUp(self):
        self.student = make_student("pdfstudent")

    def test_renders_even_when_every_optional_section_is_empty(self):
        kit = BrandKit.objects.create(
            student=self.student,
            answers=COMPLETE_ANSWERS,
            status=BrandKit.KitStatus.COMPLETED,
            athlete_name="Jordan Ellis",
        )
        self.assertEqual(render_kit_pdf(kit), "")
        self.assertTrue(kit.pdf)

    def test_accent_skips_a_colour_too_pale_to_set_type_in(self):
        self.assertEqual(
            kit_document.pick_accent(
                [{"name": "Chalk", "hex": "#FAFAFA"}, {"name": "Court", "hex": "#123456"}]
            ),
            "#123456",
        )
        self.assertEqual(
            kit_document.pick_accent([{"name": "Chalk", "hex": "#FFFFFF"}]),
            kit_document.FALLBACK_ACCENT,
        )

    def test_the_page_carries_the_kit_and_not_the_coaching(self):
        """`gaps_to_fill` and `brand_voice` are notes to the athlete.

        The PDF is the document a sponsor reads, and a list of what the kit is
        still missing would land there as a page of admissions. reportlab
        compresses its page streams, so the check turns that off rather than
        asserting on bytes it cannot see.
        """
        import io

        import reportlab.rl_config as rl_config

        kit = BrandKit.objects.create(
            student=self.student,
            answers=COMPLETE_ANSWERS,
            status=BrandKit.KitStatus.COMPLETED,
            athlete_name="Jordan Ellis",
            value_proposition="Your sign in front of your neighbours.",
            gaps_to_fill=["UNIQUEGAPMARKER add your average likes"],
            brand_voice="UNIQUEVOICEMARKER direct and warm",
        )

        previous = rl_config.pageCompression
        rl_config.pageCompression = 0
        try:
            buffer = io.BytesIO()
            kit_document.build_kit_pdf(kit, buffer)
        finally:
            rl_config.pageCompression = previous

        data = buffer.getvalue()
        self.assertIn(b"Jordan Ellis", data)
        self.assertNotIn(b"UNIQUEGAPMARKER", data)
        self.assertNotIn(b"UNIQUEVOICEMARKER", data)

    def test_a_kit_with_no_pdf_cannot_start_a_review(self):
        kit = BrandKit.objects.create(
            student=self.student, status=BrandKit.KitStatus.COMPLETED, answers=COMPLETE_ANSWERS
        )
        self.assertIn("no PDF", start_kit_validation(kit))


class MatchGateTests(TestCase):
    def setUp(self):
        self.student = make_student("matchgate")
        self.kit = BrandKit.objects.create(
            student=self.student,
            answers=COMPLETE_ANSWERS,
            status=BrandKit.KitStatus.COMPLETED,
            contact={"email": "jordan@example.com"},
        )

    def _review(self, score, **kwargs):
        review = MediaKitReview.objects.create(
            student=self.student,
            original_name="kit.pdf",
            status=MediaKitReview.ReviewStatus.COMPLETED,
            overall_score=score,
            **kwargs,
        )
        self.kit.review = review
        self.kit.save(update_fields=["review"])
        return review

    def test_an_unreviewed_kit_is_not_ready(self):
        is_ready, reason = match_readiness(self.kit)
        self.assertFalse(is_ready)
        self.assertIn("review", reason)

    def test_a_low_score_names_the_bar_it_has_to_clear(self):
        self._review(SPONSOR_MATCH_MIN_SCORE - 1)
        is_ready, reason = match_readiness(self.kit)
        self.assertFalse(is_ready)
        self.assertIn(str(SPONSOR_MATCH_MIN_SCORE), reason)

    def test_a_good_score_opens_the_gate(self):
        self._review(SPONSOR_MATCH_MIN_SCORE)
        self.assertTrue(match_readiness(self.kit)[0])

    def test_a_file_that_was_not_a_media_kit_never_opens_it(self):
        self._review(95, is_media_kit=False)
        self.assertFalse(match_readiness(self.kit)[0])


class MatchRunTests(TestCase):
    def setUp(self):
        self.student = make_student("matchrun")
        self.kit = BrandKit.objects.create(
            student=self.student,
            answers=COMPLETE_ANSWERS,
            status=BrandKit.KitStatus.COMPLETED,
            contact={"email": "jordan@example.com"},
        )
        self.run = SponsorMatchRun.objects.create(brand_kit=self.kit)
        self.addCleanup(patch.stopall)

    def test_writes_the_shortlist_with_our_own_safety_notes(self):
        provider_returning(MATCH_PAYLOAD)
        _run_matching(self.run.id)
        self.run.refresh_from_db()

        self.assertEqual(self.run.status, SponsorMatchRun.RunStatus.COMPLETED)
        self.assertEqual(self.run.matches[0]["business_type"], "Independent gym")
        self.assertTrue(self.run.safety_notes)

    def test_an_empty_shortlist_is_a_failure_rather_than_a_blank_screen(self):
        provider_returning({"headline": "x", "matches": []})
        _run_matching(self.run.id)
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, SponsorMatchRun.RunStatus.FAILED)


class ShareTests(TestCase):
    def setUp(self):
        self.student = make_student("sharestudent")
        self.admin = UserModel.objects.create_user(
            username="kitadmin",
            email="kitadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )
        self.kit = BrandKit.objects.create(
            student=self.student, answers=COMPLETE_ANSWERS, status=BrandKit.KitStatus.COMPLETED
        )
        review = MediaKitReview.objects.create(
            student=self.student,
            original_name="kit.pdf",
            status=MediaKitReview.ReviewStatus.COMPLETED,
            overall_score=88,
        )
        self.kit.review = review
        self.kit.save(update_fields=["review"])

    def test_sharing_notifies_every_admin_exactly_once(self):
        # The fan-out rides `transaction.on_commit`, so nobody is told about a
        # share that rolled back — which is also why it has to be captured here.
        with self.captureOnCommitCallbacks(execute=True):
            share_with_team(self.kit, "Please connect me with local gyms.")
        with self.captureOnCommitCallbacks(execute=True):
            share_with_team(self.kit, "second tap")

        self.kit.refresh_from_db()
        self.assertEqual(self.kit.intro_status, BrandKit.IntroStatus.REQUESTED)
        self.assertEqual(self.kit.share_message, "Please connect me with local gyms.")
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.admin, related_object_type="brand_kit"
            ).count(),
            1,
        )

    def test_a_kit_that_is_not_good_enough_cannot_be_shared(self):
        self.kit.review.overall_score = 10
        self.kit.review.save(update_fields=["overall_score"])
        with self.assertRaises(BrandKitError):
            share_with_team(self.kit)

    def test_the_team_cannot_update_a_kit_nobody_shared(self):
        unshared = BrandKit.objects.create(
            student=self.student, status=BrandKit.KitStatus.COMPLETED
        )
        with self.assertRaises(BrandKitError):
            set_intro_status(unshared, status=BrandKit.IntroStatus.IN_REVIEW)

    def test_an_update_reaches_the_student(self):
        with self.captureOnCommitCallbacks(execute=True):
            share_with_team(self.kit)
        set_intro_status(
            self.kit, status=BrandKit.IntroStatus.INTRODUCED, team_notes="Two gyms said yes."
        )

        self.kit.refresh_from_db()
        self.assertEqual(self.kit.intro_status, BrandKit.IntroStatus.INTRODUCED)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student, related_object_type="brand_kit"
            ).exists()
        )


class StaleWorkerTests(TestCase):
    """A worker that died with the process must not leave a spinner for ever.

    A daemon thread does not run its `finally` when the process goes, so a
    deploy, a recycled gunicorn worker, an OOM kill and the dev server's
    autoreload all leave a row running. Because the in-flight checks are hard
    one-at-a-time gates, that is a lockout rather than a stuck spinner — which
    is what these pin.
    """

    def setUp(self):
        self.student = make_student("stalestudent")

    def _age(self, row, seconds):
        # `created_at` is auto_now_add, so it is moved with an UPDATE.
        type(row).objects.filter(pk=row.pk).update(
            created_at=timezone.now() - timedelta(seconds=seconds)
        )
        row.refresh_from_db()
        return row

    # --- reviews ---------------------------------------------------------

    def test_a_review_past_its_deadline_is_failed(self):
        review = MediaKitReview.objects.create(
            student=self.student,
            original_name="kit.pdf",
            status=MediaKitReview.ReviewStatus.PROCESSING,
        )
        self._age(review, REVIEW_DEADLINE_SECONDS + 30)

        ensure_review_not_stale(review)

        self.assertEqual(review.status, MediaKitReview.ReviewStatus.FAILED)
        self.assertIn("restarted", review.error_message)

    def test_a_review_still_inside_its_deadline_is_left_alone(self):
        review = MediaKitReview.objects.create(
            student=self.student,
            original_name="kit.pdf",
            status=MediaKitReview.ReviewStatus.PROCESSING,
        )
        self._age(review, REVIEW_DEADLINE_SECONDS - 30)

        ensure_review_not_stale(review)
        review.refresh_from_db()

        self.assertEqual(review.status, MediaKitReview.ReviewStatus.PROCESSING)

    def test_a_dead_review_stops_locking_the_student_out(self):
        review = MediaKitReview.objects.create(
            student=self.student,
            original_name="kit.pdf",
            status=MediaKitReview.ReviewStatus.PROCESSING,
        )
        self.assertTrue(has_review_in_flight(self.student))

        self._age(review, REVIEW_DEADLINE_SECONDS + 30)

        self.assertFalse(has_review_in_flight(self.student))
        review.refresh_from_db()
        self.assertEqual(review.status, MediaKitReview.ReviewStatus.FAILED)

    def test_reaping_is_scoped_to_one_student(self):
        other = make_student("stalestudenttwo")
        mine = MediaKitReview.objects.create(
            student=self.student, status=MediaKitReview.ReviewStatus.PROCESSING
        )
        theirs = MediaKitReview.objects.create(
            student=other, status=MediaKitReview.ReviewStatus.PROCESSING
        )
        self._age(mine, REVIEW_DEADLINE_SECONDS + 30)
        self._age(theirs, REVIEW_DEADLINE_SECONDS + 30)

        reap_stale_reviews(self.student)

        mine.refresh_from_db()
        theirs.refresh_from_db()
        self.assertEqual(mine.status, MediaKitReview.ReviewStatus.FAILED)
        self.assertEqual(theirs.status, MediaKitReview.ReviewStatus.PROCESSING)

    # --- kits and shortlists ---------------------------------------------

    def test_a_dead_build_stops_locking_the_student_out(self):
        kit = BrandKit.objects.create(student=self.student, status=BrandKit.KitStatus.PROCESSING)
        self.assertTrue(has_kit_in_flight(self.student))

        self._age(kit, KIT_DEADLINE_SECONDS + 30)

        self.assertFalse(has_kit_in_flight(self.student))
        kit.refresh_from_db()
        self.assertEqual(kit.status, BrandKit.KitStatus.FAILED)

    def test_one_poll_settles_the_kit_its_review_and_its_shortlist(self):
        """All three rows have their own worker, and any can be the one the
        restart took — clearing one spinner and leaving the next is no better
        than leaving all three."""
        kit = BrandKit.objects.create(student=self.student, status=BrandKit.KitStatus.PROCESSING)
        review = MediaKitReview.objects.create(
            student=self.student, status=MediaKitReview.ReviewStatus.PROCESSING
        )
        kit.review = review
        kit.save(update_fields=["review"])
        run = SponsorMatchRun.objects.create(
            brand_kit=kit, status=SponsorMatchRun.RunStatus.PROCESSING
        )

        self._age(kit, KIT_DEADLINE_SECONDS + 30)
        self._age(review, REVIEW_DEADLINE_SECONDS + 30)
        self._age(run, MATCH_DEADLINE_SECONDS + 30)

        ensure_kit_not_stale(kit)

        kit.refresh_from_db()
        review.refresh_from_db()
        run.refresh_from_db()
        self.assertEqual(kit.status, BrandKit.KitStatus.FAILED)
        self.assertEqual(review.status, MediaKitReview.ReviewStatus.FAILED)
        self.assertEqual(run.status, SponsorMatchRun.RunStatus.FAILED)

    def test_a_dead_shortlist_does_not_block_a_new_one(self):
        kit = BrandKit.objects.create(
            student=self.student,
            status=BrandKit.KitStatus.COMPLETED,
            answers=COMPLETE_ANSWERS,
        )
        kit.review = MediaKitReview.objects.create(
            student=self.student,
            status=MediaKitReview.ReviewStatus.COMPLETED,
            overall_score=90,
        )
        kit.save(update_fields=["review"])
        run = SponsorMatchRun.objects.create(
            brand_kit=kit, status=SponsorMatchRun.RunStatus.PROCESSING
        )
        self._age(run, MATCH_DEADLINE_SECONDS + 30)

        with patch("brand_validator.kit_services.threading.Thread"):
            start_sponsor_matching(kit)

        run.refresh_from_db()
        self.assertEqual(run.status, SponsorMatchRun.RunStatus.FAILED)
        self.assertEqual(kit.match_runs.count(), 2)

    def test_the_deadlines_are_derived_from_the_work_they_watch(self):
        """Not chosen numbers: each must outlast every retry of its own job,
        or the backstop would kill runs that are still going."""
        self.assertGreater(REVIEW_DEADLINE_SECONDS, MAX_TRANSPORT_ATTEMPTS * REVIEW_TIMEOUT_SECONDS)
        self.assertGreater(KIT_DEADLINE_SECONDS, MAX_TRANSPORT_ATTEMPTS * KIT_TIMEOUT_SECONDS)
        self.assertGreater(MATCH_DEADLINE_SECONDS, MAX_TRANSPORT_ATTEMPTS * MATCH_TIMEOUT_SECONDS)
