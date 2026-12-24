import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from django.conf import settings

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment

from ..models import Audience, Pathway, PathwayBundleRule, PathwayCourse, PathwayEnrollment

UserModel = get_user_model()


def make_user(email, role, **extra):
    return UserModel.objects.create_user(
        username=email.split("@")[0],
        email=email,
        password="StrongPass123!",
        role=role,
        **extra,
    )


class PathwayTestCase(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", UserModel.Roles.ADMIN)
        self.teacher = make_user("teacher@example.com", UserModel.Roles.TEACHER)
        self.student = make_user("student@example.com", UserModel.Roles.STUDENT)

        self.category = Category.objects.create(name="Academics")
        self.course_a = Course.objects.create(
            title="Course A", code="CA101", category=self.category,
            status=Status.PUBLISHED, amount=100,
        )
        self.course_b = Course.objects.create(
            title="Course B", code="CB101", category=self.category,
            status=Status.PUBLISHED, amount=50,
        )
        CourseInstructor.objects.create(course=self.course_a, instructor=self.teacher, is_lead=True)
        CourseInstructor.objects.create(course=self.course_b, instructor=self.teacher, is_lead=True)

        self.pathway = Pathway.objects.create(
            name="Parent Pathway", status=Status.PUBLISHED, base_price=100
        )
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course_a, order=1)
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course_b, order=2)

        self.second_pathway = Pathway.objects.create(
            name="Athlete Pathway", status=Status.PUBLISHED, base_price=50
        )


class PathwayPermissionTests(PathwayTestCase):
    def test_public_list_only_shows_published(self):
        Pathway.objects.create(name="Draft Pathway", status=Status.DRAFT, base_price=10)
        response = self.client.get(reverse("pathway-public-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertNotIn("Draft Pathway", names)

    def test_non_admin_cannot_create_pathway(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(reverse("pathway-list-create"), {"name": "New Pathway", "base_price": 10})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_pathway(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(reverse("pathway-list-create"), {"name": "New Pathway", "base_price": 10})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Pathway.objects.filter(name="New Pathway").exists())


# The pre-Stripe checkout endpoints these exercise now refuse while a
# payment gateway is configured (`payments.gating`), because they grant
# outright. The services behind them are unchanged and are what
# `payments.services.fulfil_payment` calls once the money has arrived, so
# the gate is switched off here and these go on proving that fulfilment.
# `payments/tests/test_payments.py::LegacyCheckoutGateTests` proves the gate.
@override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
class PathwayCheckoutTests(PathwayTestCase):
    def test_checkout_grants_pathway_and_course_enrollments(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(reverse("pathway-checkout"), {"pathway_ids": [self.pathway.id]}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(len(data["enrolled_pathways"]), 1)
        self.assertEqual(data["enrolled_pathways"][0]["price_paid"], "100.00")

        self.assertTrue(
            PathwayEnrollment.objects.filter(user=self.student, pathway=self.pathway).exists()
        )
        self.assertTrue(Enrollment.objects.filter(student=self.student, course=self.course_a).exists())
        self.assertTrue(Enrollment.objects.filter(student=self.student, course=self.course_b).exists())

    def test_checkout_is_idempotent_for_already_owned_pathway(self):
        self.client.force_authenticate(user=self.student)
        self.client.post(reverse("pathway-checkout"), {"pathway_ids": [self.pathway.id]}, format="json")

        response = self.client.post(reverse("pathway-checkout"), {"pathway_ids": [self.pathway.id]}, format="json")
        data = response.data["data"]
        self.assertEqual(len(data["enrolled_pathways"]), 0)
        self.assertEqual(len(data["already_enrolled_pathways"]), 1)
        self.assertEqual(PathwayEnrollment.objects.filter(user=self.student, pathway=self.pathway).count(), 1)

    def test_bundle_discount_applied_across_multiple_pathways(self):
        PathwayBundleRule.objects.create(pathway_count=2, discount_percent=20)

        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            reverse("pathway-checkout"),
            {"pathway_ids": [self.pathway.id, self.second_pathway.id]},
            format="json",
        )

        data = response.data["data"]
        prices = {row["pathway_id"]: row["price_paid"] for row in data["enrolled_pathways"]}
        # base 100 * 0.8 = 80.00, base 50 * 0.8 = 40.00
        self.assertEqual(prices[self.pathway.id], "80.00")
        self.assertEqual(prices[self.second_pathway.id], "40.00")

    def test_checkout_rejects_unpublished_pathway(self):
        draft = Pathway.objects.create(name="Draft", status=Status.DRAFT, base_price=10)
        self.client.force_authenticate(user=self.student)
        response = self.client.post(reverse("pathway-checkout"), {"pathway_ids": [draft.id]}, format="json")

        data = response.data["data"]
        self.assertEqual(len(data["failed_pathways"]), 1)
        self.assertFalse(PathwayEnrollment.objects.filter(user=self.student, pathway=draft).exists())

    def test_non_student_cannot_checkout(self):
        self.client.force_authenticate(user=self.teacher)
        response = self.client.post(reverse("pathway-checkout"), {"pathway_ids": [self.pathway.id]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PathwayCourseOrderTests(PathwayTestCase):
    def test_admin_can_reorder_pathway_courses(self):
        pc_a = PathwayCourse.objects.get(pathway=self.pathway, course=self.course_a)
        pc_b = PathwayCourse.objects.get(pathway=self.pathway, course=self.course_b)

        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse("pathway-course-order", args=[self.pathway.id]),
            [
                {"pathwaycourse_id": pc_a.id, "order": 2},
                {"pathwaycourse_id": pc_b.id, "order": 1},
            ],
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        pc_a.refresh_from_db()
        pc_b.refresh_from_db()
        self.assertEqual(pc_a.order, 2)
        self.assertEqual(pc_b.order, 1)


class GuestCheckoutTests(APITestCase):
    def test_guest_cannot_checkout_pathways(self):
        response = self.client.post(reverse("pathway-checkout"), {"pathway_ids": [1]}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(PathwayEnrollment.objects.exists())


class PathwayDetailContentTestCase(APITestCase):
    """The marketing fields behind the public pathway page (/pathways/<slug>)."""

    def setUp(self):
        self.admin = make_user("content-admin@example.com", UserModel.Roles.ADMIN)
        self.pathway = Pathway.objects.create(
            name="NIL And Legacy",
            status=Status.PUBLISHED,
            base_price=249,
            purpose="Built for athletes signing their first NIL deal.",
            learning_outcomes=["Read an NIL term sheet", "Spot an unfair royalty clause"],
            who_is_for=["Student-athletes entering junior year"],
            prerequisites=["Completed Tier 1 orientation"],
            difficulty=Pathway.Difficulty.ADVANCED,
            duration_weeks=12,
        )

    def test_public_detail_by_slug_returns_marketing_fields(self):
        response = self.client.get(
            reverse("pathway-public-detail-by-slug", args=[self.pathway.slug])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]
        self.assertEqual(data["purpose"], "Built for athletes signing their first NIL deal.")
        self.assertEqual(len(data["learning_outcomes"]), 2)
        self.assertEqual(data["who_is_for"], ["Student-athletes entering junior year"])
        self.assertEqual(data["prerequisites"], ["Completed Tier 1 orientation"])
        self.assertEqual(data["difficulty"], "ADVANCED")
        self.assertEqual(data["duration_weeks"], 12)

    def test_public_detail_by_slug_is_anonymous_and_hides_drafts(self):
        draft = Pathway.objects.create(name="Draft Route", status=Status.DRAFT)
        response = self.client.get(reverse("pathway-public-detail-by-slug", args=[draft.slug]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_detail_by_slug_unknown_slug_is_404(self):
        response = self.client.get(reverse("pathway-public-detail-by-slug", args=["no-such-route"]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_list_exposes_badge_fields(self):
        response = self.client.get(reverse("pathway-public-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        row = response.data["data"]["results"][0]
        self.assertIn("difficulty", row)
        self.assertIn("duration_weeks", row)

    def test_admin_can_write_marketing_fields_and_blanks_are_dropped(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"learning_outcomes": ["  Draft a cap table ", "", "Negotiate   terms"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.learning_outcomes, ["Draft a cap table", "Negotiate terms"])

    def test_bullet_lists_accept_a_json_encoded_string(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"who_is_for": '["Parents", "Coaches"]'},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.who_is_for, ["Parents", "Coaches"])

    def test_bullet_lists_reject_too_many_points_and_overlong_text(self):
        self.client.force_authenticate(self.admin)
        url = reverse("pathway-detail", args=[self.pathway.id])
        too_many = self.client.patch(
            url, {"learning_outcomes": [f"Point {i}" for i in range(13)]}, format="json"
        )
        self.assertEqual(too_many.status_code, status.HTTP_400_BAD_REQUEST)
        too_long = self.client.patch(
            url, {"prerequisites": ["x" * 301]}, format="json"
        )
        self.assertEqual(too_long.status_code, status.HTTP_400_BAD_REQUEST)
        not_text = self.client.patch(url, {"who_is_for": [7]}, format="json")
        self.assertEqual(not_text.status_code, status.HTTP_400_BAD_REQUEST)

    def test_non_admin_cannot_write_marketing_fields(self):
        student = make_user("content-student@example.com", UserModel.Roles.STUDENT)
        self.client.force_authenticate(student)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"purpose": "hijacked"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AudienceMappingTests(PathwayTestCase):
    """Audience <-> pathway relations and the public filters built on them."""

    def setUp(self):
        super().setUp()
        self.athletes = Audience.objects.get(slug="student-athletes")
        self.coaches = Audience.objects.get(slug="coaches")
        self.parents = Audience.objects.get(slug="parents")

        # `self.pathway` holds course_a + course_b; `self.second_pathway` is empty.
        self.pathway.audiences.set([self.parents])
        self.second_pathway.audiences.set([self.athletes, self.coaches])

    def test_audiences_are_seeded_and_publicly_listed(self):
        response = self.client.get(reverse("pathway-audiences"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [row["slug"] for row in response.data["data"]]
        self.assertEqual(
            slugs,
            [
                "student-athletes",
                "cool-nerds",
                "parents",
                "institutions-academies",
                "coaches",
                "entrepreneurs",
                "everyone",
            ],
        )

    def test_public_list_exposes_audiences_on_each_pathway(self):
        response = self.client.get(reverse("pathway-public-list"))
        rows = {row["name"]: row for row in response.data["data"]["results"]}
        self.assertEqual(
            sorted(a["slug"] for a in rows["Athlete Pathway"]["audiences"]),
            ["coaches", "student-athletes"],
        )
        self.assertEqual([a["slug"] for a in rows["Parent Pathway"]["audiences"]], ["parents"])

    def test_public_list_filters_by_audience(self):
        response = self.client.get(reverse("pathway-public-list"), {"audience": "coaches"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertEqual(names, ["Athlete Pathway"])

    def test_a_pathway_can_serve_several_audiences(self):
        for slug in ("student-athletes", "coaches"):
            response = self.client.get(reverse("pathway-public-list"), {"audience": slug})
            names = [row["name"] for row in response.data["data"]["results"]]
            self.assertEqual(names, ["Athlete Pathway"], msg=slug)

    def test_audience_filter_hides_unpublished_pathways(self):
        draft = Pathway.objects.create(name="Draft Athlete", status=Status.DRAFT, base_price=10)
        draft.audiences.set([self.athletes])
        response = self.client.get(reverse("pathway-public-list"), {"audience": "student-athletes"})
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertNotIn("Draft Athlete", names)

    def test_unknown_audience_returns_an_empty_list_not_an_error(self):
        response = self.client.get(reverse("pathway-public-list"), {"audience": "nope"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["results"], [])

    def test_public_course_count_ignores_unpublished_courses(self):
        self.course_b.status = Status.DRAFT
        self.course_b.save()
        response = self.client.get(reverse("pathway-public-list"), {"audience": "parents"})
        row = response.data["data"]["results"][0]
        self.assertEqual(row["name"], "Parent Pathway")
        self.assertEqual(row["course_count"], 1)

    def test_admin_can_set_and_clear_audiences(self):
        self.client.force_authenticate(self.admin)
        url = reverse("pathway-detail", args=[self.pathway.id])

        response = self.client.patch(url, {"audience_slugs": ["coaches", "parents"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            sorted(self.pathway.audiences.values_list("slug", flat=True)),
            ["coaches", "parents"],
        )

        response = self.client.patch(url, {"audience_slugs": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(self.pathway.audiences.all()), [])

    def test_omitting_audience_slugs_leaves_existing_relations_alone(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"summary": "Renamed summary"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([a.slug for a in self.pathway.audiences.all()], ["parents"])

    def test_unknown_audience_slug_is_rejected_on_write(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"audience_slugs": ["not-an-audience"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual([a.slug for a in self.pathway.audiences.all()], ["parents"])

    def test_an_audience_page_leads_with_the_pathway_written_for_it(self):
        """The whole point of `primary_audience`.

        Both of these serve parents, and `Athlete Pathway` is the newer row, so
        on the old `-created_at` ordering it led the Parents page — a parent
        was shown the athlete bundle above the one addressed to them. The lead
        sorts first whoever was created last.
        """
        self.second_pathway.audiences.add(self.parents)
        self.pathway.primary_audience = self.parents
        self.pathway.save(update_fields=["primary_audience"])
        self.second_pathway.primary_audience = self.athletes
        self.second_pathway.save(update_fields=["primary_audience"])

        response = self.client.get(reverse("pathway-public-list"), {"audience": "parents"})
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertEqual(names, ["Parent Pathway", "Athlete Pathway"])

        # ...and the same two rows lead the other way round on the card the
        # other one was written for.
        response = self.client.get(
            reverse("pathway-public-list"), {"audience": "student-athletes"}
        )
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertEqual(names[0], "Athlete Pathway")

    def test_the_unfiltered_list_is_still_newest_first(self):
        """No card is asking, so there is nothing to be written for."""
        # Both bundles have to hold a course for this to be about age at all:
        # an empty one sorts last however new it is, which is a different rule
        # and is pinned by `EmptyBundleOrderingTests`. `second_pathway` is the
        # fixture's empty one, and that is incidental here.
        PathwayCourse.objects.create(
            pathway=self.second_pathway, course=self.course_a, order=1
        )
        self.pathway.primary_audience = self.parents
        self.pathway.save(update_fields=["primary_audience"])
        response = self.client.get(reverse("pathway-public-list"))
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertEqual(names, ["Athlete Pathway", "Parent Pathway"])

    def test_pathways_written_for_no_one_keep_their_order(self):
        # As above: both need a course, or this measures the empty-last rule
        # rather than the newest-first one it is named for.
        PathwayCourse.objects.create(
            pathway=self.second_pathway, course=self.course_a, order=1
        )
        self.second_pathway.audiences.add(self.parents)
        response = self.client.get(reverse("pathway-public-list"), {"audience": "parents"})
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertEqual(names, ["Athlete Pathway", "Parent Pathway"])

    def test_public_list_exposes_the_lead_audience(self):
        self.pathway.primary_audience = self.parents
        self.pathway.save(update_fields=["primary_audience"])
        response = self.client.get(reverse("pathway-public-list"))
        rows = {row["name"]: row for row in response.data["data"]["results"]}
        self.assertEqual(rows["Parent Pathway"]["primary_audience"]["slug"], "parents")
        self.assertIsNone(rows["Athlete Pathway"]["primary_audience"])

    def test_admin_can_set_and_clear_the_lead_audience(self):
        self.client.force_authenticate(self.admin)
        url = reverse("pathway-detail", args=[self.pathway.id])

        response = self.client.patch(url, {"primary_audience_slug": "parents"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.primary_audience, self.parents)

        response = self.client.patch(url, {"primary_audience_slug": None}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertIsNone(self.pathway.primary_audience)

    def test_a_pathway_cannot_lead_a_card_that_does_not_list_it(self):
        """A lead nothing lists is a lead nothing reads."""
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"primary_audience_slug": "coaches"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # The envelope carries field errors in `data`, which is where the
        # admin form reads them from.
        self.assertIn("primary_audience_slug", response.data["data"])
        self.pathway.refresh_from_db()
        self.assertIsNone(self.pathway.primary_audience)

    def test_dropping_the_audience_a_pathway_leads_is_refused(self):
        """The other order of the same mistake, caught by reading through."""
        self.client.force_authenticate(self.admin)
        url = reverse("pathway-detail", args=[self.pathway.id])
        self.client.patch(url, {"primary_audience_slug": "parents"}, format="json")

        response = self.client.patch(url, {"audience_slugs": ["coaches"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.primary_audience, self.parents)
        self.assertEqual([a.slug for a in self.pathway.audiences.all()], ["parents"])

    def test_the_lead_and_its_audience_can_move_together(self):
        self.client.force_authenticate(self.admin)
        url = reverse("pathway-detail", args=[self.pathway.id])
        self.client.patch(url, {"primary_audience_slug": "parents"}, format="json")

        response = self.client.patch(
            url,
            {"audience_slugs": ["coaches"], "primary_audience_slug": "coaches"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.primary_audience, self.coaches)

    def test_a_multipart_form_clears_the_lead_with_an_empty_value(self):
        """The form has no null to send, so "" is how it says "no card"."""
        self.client.force_authenticate(self.admin)
        url = reverse("pathway-detail", args=[self.pathway.id])
        self.client.patch(url, {"primary_audience_slug": "parents"}, format="json")

        response = self.client.patch(
            url,
            {"audience_slugs": ["parents"], "primary_audience_slug": ""},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertIsNone(self.pathway.primary_audience)

    def test_non_admin_cannot_change_audiences(self):
        self.client.force_authenticate(self.teacher)
        response = self.client.patch(
            reverse("pathway-detail", args=[self.pathway.id]),
            {"audience_slugs": ["coaches"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_a_pathway_with_audiences(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("pathway-list-create"),
            {
                "name": "NIL Branding",
                "summary": "Brand and NIL basics.",
                "base_price": 120,
                "audience_slugs": ["student-athletes"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Pathway.objects.get(name="NIL Branding")
        self.assertEqual([a.slug for a in created.audiences.all()], ["student-athletes"])


class EmptyBundleOrderingTests(PathwayTestCase):
    """A pathway with nothing in it yet sorts last on the public lists.

    The catalog deliberately carries bundles the client has named before
    sending their curriculum (`_pathway_seeds/__init__.py`, "A pathway whose
    sheet has not arrived"), published so their cards are on the site while
    the courses are written. They are also the newest rows, and every ordering
    here falls back to `-created_at` — so without this rule seventeen cards
    reading "0 courses" sat above every bundle a visitor could actually buy,
    on /pathways, on /curriculum and at the top of each audience page.

    `second_pathway` is the fixture's empty one and is created *after*
    `pathway`, which holds two courses, so each test below would fail on
    newest-first alone.
    """

    def setUp(self):
        super().setUp()
        self.parents = Audience.objects.get(slug="parents")

    def names(self, **params):
        response = self.client.get(reverse("pathway-public-list"), params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return [row["name"] for row in response.data["data"]["results"]]

    def test_a_bundle_with_courses_leads_a_newer_empty_one(self):
        names = self.names()

        self.assertEqual(names[0], self.pathway.name)
        self.assertEqual(names[-1], self.second_pathway.name)

    def test_an_empty_bundle_is_listed_rather_than_hidden(self):
        """Last, not gone: the client wants these cards on the site."""
        self.assertIn(self.second_pathway.name, self.names())

    def test_an_empty_bundle_does_not_lead_the_card_it_was_written_for(self):
        """The rule sits *ahead* of `-is_written_for_audience`. A card whose
        own bundle has no courses yet still opens on something a visitor can
        read, with the empty one below it."""
        self.second_pathway.audiences.set([self.parents])
        self.second_pathway.primary_audience = self.parents
        self.second_pathway.save(update_fields=["primary_audience"])
        self.pathway.audiences.set([self.parents])

        names = self.names(audience="parents")

        self.assertEqual(names, [self.pathway.name, self.second_pathway.name])

    def test_written_for_still_wins_between_two_bundles_that_have_courses(self):
        """The original rule is untouched where both can be opened: a bundle
        addressed to this card still outranks one that merely also serves it."""
        PathwayCourse.objects.create(
            pathway=self.second_pathway, course=self.course_a, order=1
        )
        self.second_pathway.audiences.set([self.parents])
        self.second_pathway.primary_audience = self.parents
        self.second_pathway.save(update_fields=["primary_audience"])
        self.pathway.audiences.set([self.parents])

        names = self.names(audience="parents")

        self.assertEqual(names, [self.second_pathway.name, self.pathway.name])

    def test_a_bundle_with_no_lead_does_not_outrank_the_one_written_for_the_card(self):
        """`primary_audience` is nullable — a bundle built for several cards at
        once leads none — and a wrapped `Q` made that NULL rather than false,
        which Postgres sorts *first* on a DESC order. The page then opened on
        the one bundle that was written for nobody."""
        PathwayCourse.objects.create(
            pathway=self.second_pathway, course=self.course_a, order=1
        )
        self.second_pathway.audiences.set([self.parents])
        self.second_pathway.primary_audience = self.parents
        self.second_pathway.save(update_fields=["primary_audience"])
        # `self.pathway` is older, has more courses, and leads nothing.
        self.pathway.audiences.set([self.parents])
        self.assertIsNone(self.pathway.primary_audience)

        names = self.names(audience="parents")

        self.assertEqual(names[0], self.second_pathway.name)

    def test_a_bundle_whose_only_courses_are_drafts_counts_as_empty(self):
        """`published_course_count` is what the card advertises, so the sort
        has to ask the same question — otherwise a bundle reading "0 courses"
        leads the page on the strength of rows nobody can reach."""
        draft = Course.objects.create(
            title="Draft course", code="DR101", category=self.category,
            status=Status.DRAFT, amount=10,
        )
        PathwayCourse.objects.create(
            pathway=self.second_pathway, course=draft, order=1
        )

        names = self.names()

        self.assertEqual(names[-1], self.second_pathway.name)


class AudienceCourseListTests(PathwayTestCase):
    """`/courses/public/?audience=` — the course half of an audience page."""

    def setUp(self):
        super().setUp()
        self.athletes = Audience.objects.get(slug="student-athletes")
        self.pathway.audiences.set([self.athletes])

    def test_lists_courses_reachable_through_that_audience(self):
        response = self.client.get(reverse("course-public-list"), {"audience": "student-athletes"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [row["title"] for row in response.data["data"]["results"]]
        self.assertEqual(titles, ["Course A", "Course B"])

    def test_a_course_in_two_pathways_of_one_audience_is_listed_once(self):
        other = Pathway.objects.create(name="Second Athlete", status=Status.PUBLISHED)
        other.audiences.set([self.athletes])
        PathwayCourse.objects.create(pathway=other, course=self.course_a, order=1)

        response = self.client.get(reverse("course-public-list"), {"audience": "student-athletes"})
        titles = [row["title"] for row in response.data["data"]["results"]]
        self.assertEqual(titles.count("Course A"), 1)

    def test_courses_behind_an_unpublished_pathway_are_hidden(self):
        self.pathway.status = Status.DRAFT
        self.pathway.save()
        response = self.client.get(reverse("course-public-list"), {"audience": "student-athletes"})
        self.assertEqual(response.data["data"]["results"], [])

    def test_unpublished_courses_are_hidden(self):
        self.course_a.status = Status.DRAFT
        self.course_a.save()
        response = self.client.get(reverse("course-public-list"), {"audience": "student-athletes"})
        titles = [row["title"] for row in response.data["data"]["results"]]
        self.assertEqual(titles, ["Course B"])

    def test_unknown_audience_returns_an_empty_list(self):
        response = self.client.get(reverse("course-public-list"), {"audience": "nope"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["results"], [])

    def test_no_audience_param_still_lists_every_published_course(self):
        response = self.client.get(reverse("course-public-list"))
        titles = [row["title"] for row in response.data["data"]["results"]]
        self.assertEqual(titles, ["Course A", "Course B"])


# The pre-Stripe checkout endpoints these exercise now refuse while a
# payment gateway is configured (`payments.gating`), because they grant
# outright. The services behind them are unchanged and are what
# `payments.services.fulfil_payment` calls once the money has arrived, so
# the gate is switched off here and these go on proving that fulfilment.
# `payments/tests/test_payments.py::LegacyCheckoutGateTests` proves the gate.
@override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
class CustomPathwayTests(PathwayTestCase):
    """The student-built "build your own pathway" bundles."""

    def setUp(self):
        super().setUp()
        self.course_c = Course.objects.create(
            title="Course C", code="CC101", category=self.category,
            status=Status.PUBLISHED, amount=25,
        )
        CourseInstructor.objects.create(course=self.course_c, instructor=self.teacher, is_lead=True)
        self.list_url = reverse("custom-pathway-list-create")

    def create_payload(self, **overrides):
        payload = {
            "name": "My Bundle",
            "summary": "Courses I picked myself",
            "course_ids": [self.course_a.id, self.course_b.id],
        }
        payload.update(overrides)
        return payload

    def create_custom(self, **overrides):
        self.client.force_authenticate(self.student)
        response = self.client.post(self.list_url, self.create_payload(**overrides), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return response.data["data"]

    def test_student_can_create_a_custom_pathway_priced_from_its_courses(self):
        data = self.create_custom()

        self.assertEqual(data["name"], "My Bundle")
        self.assertEqual(data["course_count"], 2)
        self.assertEqual(data["is_purchased"], False)
        # 100 + 50
        self.assertEqual(str(data["base_price"]), "150.00")
        self.assertEqual(
            [entry["course"]["title"] for entry in data["courses"]], ["Course A", "Course B"]
        )

        pathway = Pathway.objects.get(pk=data["id"])
        self.assertTrue(pathway.is_custom)
        self.assertEqual(pathway.created_by, self.student)
        self.assertEqual(pathway.status, Status.PUBLISHED)

    def test_guests_and_non_students_cannot_create_one(self):
        response = self.client.post(self.list_url, self.create_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        for user in (self.teacher, self.admin):
            self.client.force_authenticate(user)
            response = self.client.post(self.list_url, self.create_payload(), format="json")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_at_least_two_courses_are_required(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            self.list_url, self.create_payload(course_ids=[self.course_a.id]), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_courses_are_rejected(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            self.list_url,
            self.create_payload(course_ids=[self.course_a.id, self.course_a.id]),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unpublished_courses_are_rejected(self):
        self.course_b.status = Status.DRAFT
        self.course_b.save()
        self.client.force_authenticate(self.student)
        response = self.client.post(self.list_url, self.create_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("no longer available", response.data["message"])

    def test_already_enrolled_courses_are_rejected(self):
        Enrollment.objects.create(student=self.student, course=self.course_a, teacher=self.teacher)
        self.client.force_authenticate(self.student)
        response = self.client.post(self.list_url, self.create_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Course A", response.data["message"])

    def test_name_must_be_unique_per_student_only(self):
        self.create_custom()

        self.client.force_authenticate(self.student)
        response = self.client.post(self.list_url, self.create_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # ...but another student may use the same name.
        other_student = make_user("student2@example.com", UserModel.Roles.STUDENT)
        self.client.force_authenticate(other_student)
        response = self.client.post(self.list_url, self.create_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_slugs_stay_unique_across_identical_names(self):
        first = self.create_custom()
        other_student = make_user("student3@example.com", UserModel.Roles.STUDENT)
        self.client.force_authenticate(other_student)
        second = self.client.post(self.list_url, self.create_payload(), format="json").data["data"]
        self.assertNotEqual(first["slug"], second["slug"])

    def test_list_only_returns_the_requesting_students_pathways(self):
        self.create_custom()
        other_student = make_user("student4@example.com", UserModel.Roles.STUDENT)
        self.client.force_authenticate(other_student)

        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"], [])

    def test_another_students_pathway_is_a_404_not_a_403(self):
        created = self.create_custom()
        other_student = make_user("student5@example.com", UserModel.Roles.STUDENT)
        self.client.force_authenticate(other_student)

        url = reverse("custom-pathway-detail", args=[created["id"]])
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_custom_pathways_never_appear_in_the_public_catalog(self):
        created = self.create_custom()
        self.client.force_authenticate(None)

        response = self.client.get(reverse("pathway-public-list"))
        ids = [row["id"] for row in response.data["data"]["results"]]
        self.assertNotIn(created["id"], ids)

        detail = self.client.get(reverse("pathway-public-detail", args=[created["id"]]))
        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_owner_can_open_their_own_pathway_through_public_detail(self):
        """The portal's "My Pathways" modal reads purchased bundles through here."""
        created = self.create_custom()
        response = self.client.get(reverse("pathway-public-detail", args=[created["id"]]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["data"]["is_custom"])

    def test_custom_pathways_are_hidden_from_the_admin_pathway_endpoints(self):
        created = self.create_custom()
        self.client.force_authenticate(self.admin)

        listing = self.client.get(reverse("pathway-list-create"))
        ids = [row["id"] for row in listing.data["data"]["results"]]
        self.assertNotIn(created["id"], ids)

        detail = self.client.get(reverse("pathway-detail", args=[created["id"]]))
        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)

        attach = self.client.post(
            reverse("pathway-course-attach", args=[created["id"]]),
            {"course": self.course_c.id},
            format="json",
        )
        self.assertEqual(attach.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_replaces_courses_and_reprices(self):
        created = self.create_custom()
        url = reverse("custom-pathway-detail", args=[created["id"]])

        response = self.client.patch(
            url,
            {"name": "Renamed Bundle", "course_ids": [self.course_c.id, self.course_a.id]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        data = response.data["data"]
        self.assertEqual(data["name"], "Renamed Bundle")
        # 25 + 100, in the order they were picked
        self.assertEqual(str(data["base_price"]), "125.00")
        self.assertEqual(
            [entry["course"]["title"] for entry in data["courses"]], ["Course C", "Course A"]
        )

    def test_student_can_delete_an_unpurchased_pathway(self):
        created = self.create_custom()
        url = reverse("custom-pathway-detail", args=[created["id"]])
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_200_OK)
        self.assertFalse(Pathway.objects.filter(pk=created["id"]).exists())

    def test_checkout_enrolls_the_student_in_every_course_of_their_bundle(self):
        created = self.create_custom()

        response = self.client.post(
            reverse("pathway-checkout"), {"pathway_ids": [created["id"]]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(len(response.data["data"]["enrolled_pathways"]), 1)
        self.assertEqual(response.data["data"]["enrolled_pathways"][0]["price_paid"], "150.00")
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course_a).exists()
        )
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course_b).exists()
        )

    def test_another_student_cannot_buy_someone_elses_custom_pathway(self):
        created = self.create_custom()
        other_student = make_user("student6@example.com", UserModel.Roles.STUDENT)
        self.client.force_authenticate(other_student)

        response = self.client.post(
            reverse("pathway-checkout"), {"pathway_ids": [created["id"]]}, format="json"
        )
        self.assertEqual(response.data["data"]["enrolled_pathways"], [])
        self.assertEqual(len(response.data["data"]["failed_pathways"]), 1)
        self.assertFalse(
            PathwayEnrollment.objects.filter(user=other_student, pathway_id=created["id"]).exists()
        )

    def test_a_purchased_pathway_can_no_longer_be_changed_or_deleted(self):
        created = self.create_custom()
        self.client.post(
            reverse("pathway-checkout"), {"pathway_ids": [created["id"]]}, format="json"
        )

        url = reverse("custom-pathway-detail", args=[created["id"]])
        patched = self.client.patch(url, {"name": "Nope"}, format="json")
        self.assertEqual(patched.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already been purchased", patched.data["message"])

        deleted = self.client.delete(url)
        self.assertEqual(deleted.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Pathway.objects.filter(pk=created["id"]).exists())

        listing = self.client.get(self.list_url)
        self.assertTrue(listing.data["data"][0]["is_purchased"])

    def test_checkout_is_refused_when_a_course_was_unpublished_after_saving(self):
        created = self.create_custom()
        self.course_b.status = Status.DRAFT
        self.course_b.save()

        response = self.client.post(
            reverse("pathway-checkout"), {"pathway_ids": [created["id"]]}, format="json"
        )
        self.assertEqual(response.data["data"]["enrolled_pathways"], [])
        self.assertEqual(len(response.data["data"]["failed_pathways"]), 1)
        self.assertIn("no longer available", response.data["data"]["failed_pathways"][0]["reason"])
        self.assertFalse(
            Enrollment.objects.filter(student=self.student, course=self.course_a).exists()
        )

    def test_catalog_pathways_are_unaffected_by_the_custom_availability_check(self):
        """An admin pathway with a draft course still checks out, as before."""
        self.course_b.status = Status.DRAFT
        self.course_b.save()
        self.client.force_authenticate(self.student)

        response = self.client.post(
            reverse("pathway-checkout"), {"pathway_ids": [self.pathway.id]}, format="json"
        )
        self.assertEqual(len(response.data["data"]["enrolled_pathways"]), 1)


# Saving a FileField writes to the real MEDIA_ROOT unless it is redirected,
# so these tests would otherwise drop fixture files into the developer's own
# media directory and leave them there.
@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="pathway-intro-video-tests-"))
class PathwayIntroVideoTests(PathwayTestCase):
    """The one video introducing a bundle (Dec 2026).

    Shaped exactly like a course's — a link or an upload, never both — but
    deliberately **public**, because a pathway's page is its sales page and the
    video is part of deciding to buy rather than something bought.
    """

    def setUp(self):
        super().setUp()
        self.client.force_authenticate(user=self.admin)
        self.detail_url = reverse("pathway-detail", kwargs={"pk": self.pathway.pk})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    @staticmethod
    def _upload(name="intro.mp4"):
        return SimpleUploadedFile(name, b"not really a video", content_type="video/mp4")

    def test_admin_can_save_a_link(self):
        response = self.client.patch(
            self.detail_url, {"intro_video_url": "https://www.youtube.com/watch?v=abc123"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(
            self.pathway.intro_video_url, "https://www.youtube.com/watch?v=abc123"
        )

    def test_admin_can_upload_a_file(self):
        response = self.client.patch(
            self.detail_url, {"intro_video_file": self._upload()}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertTrue(self.pathway.intro_video_file)

    def test_sending_both_a_link_and_an_upload_is_refused(self):
        response = self.client.patch(
            self.detail_url,
            {
                "intro_video_url": "https://www.youtube.com/watch?v=abc123",
                "intro_video_file": self._upload(),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("intro_video_url", response.data["data"])
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.intro_video_url, "")
        self.assertFalse(self.pathway.intro_video_file)

    def test_an_upload_replaces_a_saved_link(self):
        """The player prefers the file, so a link left beside it would never
        play — the pair is kept to one."""
        self.pathway.intro_video_url = "https://www.youtube.com/watch?v=abc123"
        self.pathway.save(update_fields=["intro_video_url"])

        response = self.client.patch(
            self.detail_url, {"intro_video_file": self._upload()}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.intro_video_url, "")
        self.assertTrue(self.pathway.intro_video_file)

    def test_a_link_replaces_a_saved_upload(self):
        self.pathway.intro_video_file.save(
            "old.mp4", SimpleUploadedFile("old.mp4", b"old"), save=True
        )

        response = self.client.patch(
            self.detail_url, {"intro_video_url": "https://vimeo.com/123"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.intro_video_url, "https://vimeo.com/123")
        self.assertFalse(self.pathway.intro_video_file)

    def test_an_edit_that_never_mentions_the_video_leaves_it_alone(self):
        """The usual way a pathway is edited is a PATCH carrying only the
        fields that changed, which must not wipe a video nobody touched."""
        self.pathway.intro_video_url = "https://www.youtube.com/watch?v=abc123"
        self.pathway.save(update_fields=["intro_video_url"])

        response = self.client.patch(self.detail_url, {"summary": "A new blurb"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.pathway.refresh_from_db()
        self.assertEqual(self.pathway.summary, "A new blurb")
        self.assertEqual(
            self.pathway.intro_video_url, "https://www.youtube.com/watch?v=abc123"
        )

    def test_an_oversized_or_wrong_type_upload_is_refused(self):
        response = self.client.patch(
            self.detail_url,
            {"intro_video_file": SimpleUploadedFile("notes.pdf", b"x", content_type="application/pdf")},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("intro_video_file", response.data["data"])

    def test_a_visitor_sees_the_video_on_the_public_page(self):
        """The one place this deliberately differs from a course, whose intro
        video is paid content hidden from anonymous visitors."""
        self.pathway.intro_video_url = "https://www.youtube.com/watch?v=abc123"
        self.pathway.save(update_fields=["intro_video_url"])
        self.client.force_authenticate(user=None)

        response = self.client.get(
            reverse("pathway-public-detail", kwargs={"pk": self.pathway.pk})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["data"]["intro_video_url"],
            "https://www.youtube.com/watch?v=abc123",
        )

    def test_multipart_can_clear_every_audience(self):
        """A multipart body cannot carry an empty list, so the form sends one
        empty value; without the filter that reads it, removing the last
        audience would silently do nothing."""
        # get_or_create, not create: the audience rows ship in migrations, so
        # this slug already exists in a freshly-migrated test database.
        audience, _ = Audience.objects.get_or_create(
            slug="parents", defaults={"name": "Parents", "order": 1}
        )
        self.pathway.audiences.add(audience)

        response = self.client.patch(
            self.detail_url, {"audience_slugs": ""}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.pathway.audiences.count(), 0)

    def test_multipart_keeps_the_audiences_it_was_sent(self):
        audience, _ = Audience.objects.get_or_create(
            slug="parents", defaults={"name": "Parents", "order": 1}
        )

        response = self.client.patch(
            self.detail_url, {"audience_slugs": ["parents"]}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(list(self.pathway.audiences.all()), [audience])
