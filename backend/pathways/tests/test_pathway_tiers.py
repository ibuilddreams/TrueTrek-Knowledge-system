"""The bands inside a pathway — Pathway > Tier > Course.

`pathways.PathwayTier` is not `tiers.Tier`: that one groups whole pathways
into the unlock ladder, this one never leaves the pathway it belongs to. The
tests below pin the three rules that distinction rests on — a tier is scoped
to its pathway, a course is only ever filed under a band of its own pathway,
and deleting a band leaves its courses in the bundle.
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course

from ..models import Pathway, PathwayCourse, PathwayTier
from ..services import PATHWAY_COURSE_ORDERING

UserModel = get_user_model()


class PathwayTierTestCase(APITestCase):
    def setUp(self):
        self.admin = UserModel.objects.create_user(
            username="admin", email="admin@example.com", password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
        )
        self.student = UserModel.objects.create_user(
            username="student", email="student@example.com", password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.category = Category.objects.create(name="Coaching")
        self.pathway = Pathway.objects.create(
            name="The Coaching Pathway", status=Status.PUBLISHED, base_price=499
        )
        self.other_pathway = Pathway.objects.create(
            name="The Parent Pathway", status=Status.PUBLISHED, base_price=199
        )

        self.courses = [
            Course.objects.create(
                title=f"Course {index}", code=f"COH-{100 + index}",
                category=self.category, status=Status.PUBLISHED, amount=10,
            )
            for index in range(1, 5)
        ]
        self.attachments = [
            PathwayCourse.objects.create(
                pathway=self.pathway, course=course, order=index
            )
            for index, course in enumerate(self.courses, start=1)
        ]

        self.foundations = PathwayTier.objects.create(
            pathway=self.pathway,
            name="Tier 1: Foundations",
            focus_area="Self-Mastery & Core Philosophy",
            order=1,
        )
        self.executive = PathwayTier.objects.create(
            pathway=self.pathway,
            name="Tier 4: Executive & Program Leadership",
            focus_area="Head Coach & Institutional Mastery",
            order=2,
        )

    def tier_url(self, pathway=None):
        return reverse(
            "pathway-tier-list-create", args=[(pathway or self.pathway).pk]
        )


class PathwayTierModelTests(PathwayTierTestCase):
    def test_a_course_cannot_be_filed_under_another_pathways_tier(self):
        foreign = PathwayTier.objects.create(
            pathway=self.other_pathway, name="Level 1: The Foundation", order=1
        )
        attachment = self.attachments[0]
        attachment.tier = foreign
        with self.assertRaises(ValidationError):
            attachment.full_clean()

    def test_deleting_a_tier_leaves_its_courses_in_the_pathway(self):
        """A student may have bought this bundle — removing a band must not
        remove the courses it happened to hold."""
        for attachment in self.attachments[:2]:
            attachment.tier = self.foundations
            attachment.save(update_fields=["tier"])

        self.foundations.delete()

        self.assertEqual(self.pathway.pathway_courses.count(), 4)
        self.assertEqual(
            self.pathway.pathway_courses.filter(tier__isnull=True).count(), 4
        )

    def test_courses_read_out_band_first(self):
        """The band decides the group; `order` decides the place within it —
        so a course filed under a later band can never sort above an earlier
        band's, however its pathway-wide order reads."""
        first, second, third, fourth = self.attachments
        first.tier, first.order = self.executive, 1
        second.tier, second.order = self.foundations, 2
        first.save()
        second.save()

        ordered = list(
            self.pathway.pathway_courses.order_by(*PATHWAY_COURSE_ORDERING)
        )
        self.assertEqual(ordered[0], second)   # Tier 1, order 2
        self.assertEqual(ordered[1], first)    # Tier 4, order 1
        # Unfiled courses sort last, after every band.
        self.assertEqual(set(ordered[2:]), {third, fourth})


class PathwayTierApiTests(PathwayTierTestCase):
    def test_tiers_are_listed_on_the_public_pathway_payload(self):
        self.attachments[0].tier = self.foundations
        self.attachments[0].save(update_fields=["tier"])

        response = self.client.get(
            reverse("pathway-public-detail-by-slug", args=[self.pathway.slug])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["data"]

        names = [tier["name"] for tier in data["pathway_tiers"]]
        self.assertEqual(
            names, ["Tier 1: Foundations", "Tier 4: Executive & Program Leadership"]
        )
        self.assertEqual(
            data["pathway_tiers"][0]["focus_area"], "Self-Mastery & Core Philosophy"
        )
        self.assertEqual(data["pathway_tiers"][0]["course_count"], 1)
        # Each course says which band it is in, so the client can group them.
        tiers_on_courses = {row["course"]["code"]: row["tier"] for row in data["courses"]}
        self.assertEqual(tiers_on_courses["COH-101"], self.foundations.pk)
        self.assertIsNone(tiers_on_courses["COH-102"])

    def test_pathway_tiers_are_not_the_tiers_ladder(self):
        """Both keys travel on one payload and they mean different things."""
        response = self.client.get(
            reverse("pathway-public-detail-by-slug", args=[self.pathway.slug])
        )
        data = response.data["data"]
        self.assertEqual(data["tiers"], [])
        self.assertEqual(len(data["pathway_tiers"]), 2)

    def test_only_admins_may_manage_tiers(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(self.tier_url(), {"name": "Tier 2"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_creates_a_tier_and_it_is_appended(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            self.tier_url(),
            {"name": "Tier 2: Tactical & Roster Management",
             "focus_area": "Day-to-Day Coaching & Team Dynamics"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["order"], 3)
        self.assertEqual(self.pathway.pathway_tiers.count(), 3)

    def test_a_tier_name_is_unique_within_its_pathway_only(self):
        self.client.force_authenticate(user=self.admin)
        duplicate = self.client.post(
            self.tier_url(), {"name": "tier 1: foundations"}, format="json"
        )
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

        # The same name in a different pathway is fine — these are per-bundle.
        elsewhere = self.client.post(
            self.tier_url(self.other_pathway),
            {"name": "Tier 1: Foundations"},
            format="json",
        )
        self.assertEqual(elsewhere.status_code, status.HTTP_201_CREATED)

    def test_reordering_tiers_swaps_them(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse("pathway-tier-order", args=[self.pathway.pk]),
            [
                {"pathwaytier_id": self.executive.pk, "order": 1},
                {"pathwaytier_id": self.foundations.pk, "order": 2},
            ],
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.foundations.refresh_from_db()
        self.executive.refresh_from_db()
        self.assertEqual(self.executive.order, 1)
        self.assertEqual(self.foundations.order, 2)

    def test_reorder_rejects_a_partial_list(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse("pathway-tier-order", args=[self.pathway.pk]),
            [{"pathwaytier_id": self.foundations.pk, "order": 1}],
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_files_a_course_under_a_tier_and_takes_it_out_again(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse(
            "pathway-course-tier", args=[self.pathway.pk, self.attachments[0].pk]
        )

        filed = self.client.patch(url, {"tier": self.foundations.pk}, format="json")
        self.assertEqual(filed.status_code, status.HTTP_200_OK)
        self.attachments[0].refresh_from_db()
        self.assertEqual(self.attachments[0].tier, self.foundations)

        unfiled = self.client.patch(url, {"tier": None}, format="json")
        self.assertEqual(unfiled.status_code, status.HTTP_200_OK)
        self.attachments[0].refresh_from_db()
        self.assertIsNone(self.attachments[0].tier)
        # ...and it is still in the bundle.
        self.assertEqual(self.pathway.pathway_courses.count(), 4)

    def test_a_course_cannot_be_filed_under_another_pathways_tier_over_the_api(self):
        foreign = PathwayTier.objects.create(
            pathway=self.other_pathway, name="Level 1: The Foundation", order=1
        )
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse("pathway-course-tier", args=[self.pathway.pk, self.attachments[0].pk]),
            {"tier": foreign.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_attaching_a_course_can_name_the_tier_it_lands_in(self):
        spare = Course.objects.create(
            title="Spare", code="COH-999", category=self.category,
            status=Status.PUBLISHED, amount=10,
        )
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("pathway-course-attach", args=[self.pathway.pk]),
            {"course": spare.pk, "tier": self.executive.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["tier"], self.executive.pk)

    def test_deleting_a_tier_over_the_api_says_what_stayed(self):
        self.attachments[0].tier = self.foundations
        self.attachments[0].save(update_fields=["tier"])
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            reverse("pathway-tier-detail", args=[self.pathway.pk, self.foundations.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("1 course", response.data["message"])
        self.assertEqual(self.pathway.pathway_courses.count(), 4)
