"""The Brand Kit endpoints' own contract.

The worker threads are patched out here — what they do once started is covered
synchronously in `test_kit_services.py`, the same split `test_views.py` uses
for the uploader.
"""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from ..kit_services import SPONSOR_MATCH_MIN_SCORE
from ..models import BrandKit, MediaKitReview, SponsorMatchRun
from .test_kit_validators import COMPLETE_ANSWERS

UserModel = get_user_model()


def make_user(username, role):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=role,
    )


class BrandKitViewTestCase(APITestCase):
    def setUp(self):
        self.student = make_user("bkstudent", UserModel.Roles.STUDENT)
        self.other_student = make_user("bkother", UserModel.Roles.STUDENT)
        self.admin = make_user("bkadmin", UserModel.Roles.ADMIN)

    def completed_kit(self, student=None, score=None, **kwargs):
        kit = BrandKit.objects.create(
            student=student or self.student,
            answers=COMPLETE_ANSWERS,
            status=BrandKit.KitStatus.COMPLETED,
            athlete_name="Jordan Ellis",
            contact={"email": "jordan@example.com"},
            **kwargs,
        )
        if score is not None:
            kit.review = MediaKitReview.objects.create(
                student=kit.student,
                original_name="kit.pdf",
                status=MediaKitReview.ReviewStatus.COMPLETED,
                overall_score=score,
            )
            kit.save(update_fields=["review"])
        return kit


class QuestionsViewTests(BrandKitViewTestCase):
    def test_requires_authentication(self):
        response = self.client.get(reverse("brand-kit-questions"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_returns_every_step_with_its_fields(self):
        self.client.force_authenticate(self.student)
        response = self.client.get(reverse("brand-kit-questions"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        steps = response.data["data"]["steps"]
        self.assertTrue(steps)
        self.assertTrue(all(step["fields"] for step in steps))
        self.assertTrue(response.data["data"]["social_platforms"])


class CreateKitViewTests(BrandKitViewTestCase):
    def setUp(self):
        super().setUp()
        self.thread = patch("brand_validator.kit_services.threading.Thread").start()
        self.addCleanup(patch.stopall)

    def test_starts_a_build_from_valid_answers(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            reverse("brand-kit-list-create"), {"answers": COMPLETE_ANSWERS}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["status"], BrandKit.KitStatus.PENDING)
        self.assertTrue(self.thread.called)

    def test_rejects_incomplete_answers_field_by_field(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            reverse("brand-kit-list-create"),
            {"answers": {**COMPLETE_ANSWERS, "email": "", "sport": ""}},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_refuses_a_second_build_while_one_is_running(self):
        BrandKit.objects.create(student=self.student, status=BrandKit.KitStatus.PROCESSING)
        self.client.force_authenticate(self.student)

        response = self.client.post(
            reverse("brand-kit-list-create"), {"answers": COMPLETE_ANSWERS}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)


class KitDetailViewTests(BrandKitViewTestCase):
    def test_another_students_kit_is_a_404_never_a_403(self):
        kit = self.completed_kit(student=self.other_student)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse("brand-kit-detail", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_latest_returns_null_before_the_first_build(self):
        self.client.force_authenticate(self.student)
        response = self.client.get(reverse("brand-kit-latest"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["data"])

    def test_detail_carries_the_review_and_the_match_gate(self):
        kit = self.completed_kit(score=SPONSOR_MATCH_MIN_SCORE)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse("brand-kit-detail", args=[kit.id]))
        payload = response.data["data"]

        self.assertEqual(payload["review"]["overall_score"], SPONSOR_MATCH_MIN_SCORE)
        self.assertTrue(payload["can_match_sponsors"])
        self.assertFalse(payload["is_working"])
        self.assertEqual(payload["min_match_score"], SPONSOR_MATCH_MIN_SCORE)

    def test_is_working_stays_true_while_the_review_runs(self):
        kit = self.completed_kit()
        kit.review = MediaKitReview.objects.create(
            student=self.student,
            original_name="kit.pdf",
            status=MediaKitReview.ReviewStatus.PROCESSING,
        )
        kit.save(update_fields=["review"])

        self.client.force_authenticate(self.student)
        response = self.client.get(reverse("brand-kit-detail", args=[kit.id]))
        self.assertTrue(response.data["data"]["is_working"])

    def test_deleting_a_kit_takes_its_own_review_with_it(self):
        kit = self.completed_kit(score=80)
        review_id = kit.review_id
        self.client.force_authenticate(self.student)

        response = self.client.delete(reverse("brand-kit-detail", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(BrandKit.objects.filter(pk=kit.id).exists())
        self.assertFalse(MediaKitReview.objects.filter(pk=review_id).exists())


class MatchViewTests(BrandKitViewTestCase):
    def setUp(self):
        super().setUp()
        patch("brand_validator.kit_services.threading.Thread").start()
        self.addCleanup(patch.stopall)

    def test_a_kit_below_the_bar_is_refused_with_the_reason(self):
        kit = self.completed_kit(score=SPONSOR_MATCH_MIN_SCORE - 20)
        self.client.force_authenticate(self.student)

        response = self.client.post(reverse("brand-kit-matches", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn(str(SPONSOR_MATCH_MIN_SCORE), response.data["message"])

    def test_a_good_kit_starts_a_run(self):
        kit = self.completed_kit(score=90)
        self.client.force_authenticate(self.student)

        response = self.client.post(reverse("brand-kit-matches", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(SponsorMatchRun.objects.filter(brand_kit=kit).exists())

    def test_a_second_run_is_refused_while_one_is_in_flight(self):
        kit = self.completed_kit(score=90)
        SponsorMatchRun.objects.create(brand_kit=kit, status=SponsorMatchRun.RunStatus.PROCESSING)
        self.client.force_authenticate(self.student)

        response = self.client.post(reverse("brand-kit-matches", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)


class DocumentViewTests(BrandKitViewTestCase):
    """The PDF is as private as the answers behind it."""

    def _kit_with_pdf(self, student=None, **kwargs):
        from django.core.files.base import ContentFile

        kit = self.completed_kit(student=student, score=90, **kwargs)
        kit.pdf.save("kit.pdf", ContentFile(b"%PDF-1.4 fake"), save=True)
        return kit

    def test_the_owner_can_download_it(self):
        kit = self._kit_with_pdf()
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse("brand-kit-document", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("attachment", response["Content-Disposition"])

    def test_another_student_cannot(self):
        kit = self._kit_with_pdf(student=self.other_student)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse("brand-kit-document", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_an_admin_cannot_read_a_kit_nobody_shared(self):
        kit = self._kit_with_pdf()
        self.client.force_authenticate(self.admin)

        response = self.client.get(reverse("brand-kit-document", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_an_admin_can_read_one_that_was_shared(self):
        kit = self._kit_with_pdf(intro_status=BrandKit.IntroStatus.REQUESTED)
        self.client.force_authenticate(self.admin)

        response = self.client.get(reverse("brand-kit-document", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_requires_authentication(self):
        kit = self._kit_with_pdf()
        response = self.client.get(reverse("brand-kit-document", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_a_kit_with_no_pdf_says_so(self):
        kit = self.completed_kit(score=90)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse("brand-kit-document", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_no_media_path_is_ever_serialized(self):
        kit = self._kit_with_pdf()
        self.client.force_authenticate(self.student)

        payload = self.client.get(reverse("brand-kit-detail", args=[kit.id])).data["data"]
        self.assertTrue(payload["has_pdf"])
        self.assertNotIn("pdf_url", payload)


class ShareViewTests(BrandKitViewTestCase):
    def test_a_good_kit_can_be_sent_to_the_team(self):
        kit = self.completed_kit(score=90)
        self.client.force_authenticate(self.student)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse("brand-kit-share", args=[kit.id]),
                {"message": "Local gyms please."},
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        kit.refresh_from_db()
        self.assertEqual(kit.intro_status, BrandKit.IntroStatus.REQUESTED)

    def test_a_weak_kit_cannot_be(self):
        kit = self.completed_kit(score=30)
        self.client.force_authenticate(self.student)

        response = self.client.post(reverse("brand-kit-share", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)


class AdminQueueTests(BrandKitViewTestCase):
    def test_a_student_cannot_read_the_queue(self):
        self.client.force_authenticate(self.student)
        response = self.client.get(reverse("brand-kit-admin-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_the_queue_holds_only_kits_students_asked_us_to_pass_on(self):
        self.completed_kit(score=90)
        shared = self.completed_kit(
            score=90, intro_status=BrandKit.IntroStatus.REQUESTED
        )

        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse("brand-kit-admin-list"))

        rows = response.data["data"]["results"]
        self.assertEqual([row["id"] for row in rows], [shared.id])

    def test_an_unshared_kit_is_invisible_to_the_team(self):
        kit = self.completed_kit(score=90)
        self.client.force_authenticate(self.admin)

        response = self.client.get(reverse("brand-kit-admin-detail", args=[kit.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_an_admin_moves_a_request_on_and_leaves_a_note(self):
        kit = self.completed_kit(score=90, intro_status=BrandKit.IntroStatus.REQUESTED)
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            reverse("brand-kit-admin-detail", args=[kit.id]),
            {"intro_status": BrandKit.IntroStatus.INTRODUCED, "team_notes": "Two gyms said yes."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        kit.refresh_from_db()
        self.assertEqual(kit.intro_status, BrandKit.IntroStatus.INTRODUCED)
        self.assertEqual(kit.team_notes, "Two gyms said yes.")
