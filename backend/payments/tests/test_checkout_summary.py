"""What Stripe's own page says about what is being bought.

Stripe's hosted Checkout is the last screen a buyer sees and the one screen
in this flow we cannot restyle. Everything in its left-hand column comes out
of the session's `line_items`, so these pin the only thing that decides it:
the `product_data` this app sends.

Stripe is stubbed, as it is throughout this app's tests — what is asserted is
the payload handed to it, never Stripe's rendering of it.
"""

import shutil
import tempfile
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from pathways.models import Pathway, PathwayCourse, PathwayTier
from products.models import (
    Product,
    ProductCategory,
    ProductImage,
    ProductOrder,
    ProductOrderItem,
)

from .. import checkout_summary
from ..models import Payment

UserModel = get_user_model()

STRIPE_SETTINGS = {
    "STRIPE_SECRET_KEY": "sk_test_dummy",
    "STRIPE_PUBLISHABLE_KEY": "pk_test_dummy",
    "STRIPE_WEBHOOK_SECRET": "whsec_dummy",
    "STRIPE_CURRENCY": "usd",
    # Pinned, because `settings.FRONTEND_URL` is read out of `backend/.env`
    # (`load_dotenv(override=True)` runs for the test suite too) and the
    # return URLs below are asserted character for character. Left to the
    # environment, these fail on any machine whose `DEV_FRONTEND_URL` is not
    # the default — a developer serving the site to a phone or a second
    # laptop over the LAN, say. The same override `class_sessions`'
    # recording tests already use.
    "FRONTEND_URL": "http://localhost:3000",
}

MEDIA_ROOT = tempfile.mkdtemp(prefix="checkout-summary-")


class FakeSession(dict):
    def __getattr__(self, item):
        try:
            return self[item]
        except KeyError as exc:  # pragma: no cover
            raise AttributeError(item) from exc


def _jpeg(name):
    return SimpleUploadedFile(name, b"not-really-a-jpeg", content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA_ROOT, **STRIPE_SETTINGS)
class CheckoutSummaryTests(APITestCase):
    """The summary Stripe prints, one kind of purchase at a time."""

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        self.url = reverse("payment-checkout")

    # --- helpers ----------------------------------------------------------

    def _course(self, **kwargs):
        category, _ = Category.objects.get_or_create(name="Cat")
        defaults = {
            "category": category,
            "status": Status.PUBLISHED,
            "amount": Decimal("49.00"),
        }
        defaults.update(kwargs)
        course = Course.objects.create(**defaults)
        CourseInstructor.objects.create(course=course, instructor=self.teacher)
        return course

    def _sent_line_items(self, payload):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_1", "url": "https://checkout.stripe.com/c/pay/cs_test_1"}
            )
            response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return create.call_args.kwargs["line_items"]

    # --- merchandise ------------------------------------------------------

    def _order(self):
        category = ProductCategory.objects.create(name="Summary test goods")
        product = Product.objects.create(
            name="Tee",
            category=category,
            status=Status.PUBLISHED,
            base_price=Decimal("25.00"),
            description="Heavyweight cotton, printed in Atlanta.\n\nMachine washable.",
        )
        # Two photographs: the lowest `order` is the card's, and it is the
        # one the checkout has to show.
        ProductImage.objects.create(product=product, order=1, image=_jpeg("second.jpg"))
        ProductImage.objects.create(product=product, order=0, image=_jpeg("card.jpg"))
        order = ProductOrder.objects.create(
            full_name="A Buyer",
            email="guest@example.com",
            address_line1="1 Road",
            city="Atlanta",
            postal_code="30301",
            country="United States",
            subtotal=Decimal("50.00"),
            shipping_amount=Decimal("6.00"),
            total=Decimal("56.00"),
        )
        ProductOrderItem.objects.create(
            order=order,
            product=product,
            product_name="Tee",
            variant_label="Large / Black",
            unit_price=Decimal("25.00"),
            quantity=2,
            line_total=Decimal("50.00"),
        )
        return order, product

    def test_a_merch_line_carries_its_quantity_its_unit_price_and_its_photograph(self):
        """What the buyer put in the bag, as they would recognise it.

        The quantity and the unit price travel as the *structured* fields
        Stripe renders itself ("Qty 2, $25.00 each"), never as prose. See
        `test_the_unit_price_is_left_to_stripe_to_print`.
        """
        order, _product = self._order()

        items = self._sent_line_items({"kind": "PRODUCT_ORDER", "order_id": order.id})

        tee = items[0]
        self.assertEqual(tee["quantity"], 2)
        self.assertEqual(tee["price_data"]["unit_amount"], 2500)
        product_data = tee["price_data"]["product_data"]
        self.assertEqual(product_data["name"], "Tee (Large / Black)")
        self.assertIn("Heavyweight cotton", product_data["description"])
        # The second paragraph stays on the product page.
        self.assertNotIn("Machine washable", product_data["description"])
        self.assertEqual(len(product_data["images"]), 1)
        self.assertIn("card", product_data["images"][0])
        self.assertTrue(product_data["images"][0].startswith("http"))

    def test_shipping_is_a_charge_rather_than_a_thing_and_is_sent_bare(self):
        order, _product = self._order()

        items = self._sent_line_items({"kind": "PRODUCT_ORDER", "order_id": order.id})

        shipping = items[-1]
        self.assertEqual(shipping["price_data"]["product_data"], {"name": "Shipping"})
        self.assertEqual(shipping["price_data"]["unit_amount"], 600)

    def test_the_unit_price_is_left_to_stripe_to_print(self):
        """Stripe's hosted page prints "Qty 3, $49.00 each" under the name
        from the line's own quantity and unit amount — verified on the live
        page. A description that opened with "$49.00 each" therefore put the
        same figure on the screen twice, two lines apart, which is what this
        stops. Asserted at both quantities, since the duplicate only showed
        above one.
        """
        category = ProductCategory.objects.create(name="Single item goods")
        product = Product.objects.create(
            name="Mug", category=category, status=Status.PUBLISHED, base_price=Decimal("18.00")
        )
        order = ProductOrder.objects.create(
            full_name="A Buyer",
            email="guest@example.com",
            address_line1="1 Road",
            city="Atlanta",
            postal_code="30301",
            country="United States",
            subtotal=Decimal("18.00"),
            total=Decimal("18.00"),
        )
        ProductOrderItem.objects.create(
            order=order,
            product=product,
            product_name="Mug",
            unit_price=Decimal("18.00"),
            quantity=1,
            line_total=Decimal("18.00"),
        )

        items = self._sent_line_items({"kind": "PRODUCT_ORDER", "order_id": order.id})

        self.assertNotIn("each", items[0]["price_data"]["product_data"].get("description", ""))
        self.assertNotIn("$18.00", items[0]["price_data"]["product_data"].get("description", ""))

        # And the quantity that actually showed the duplicate.
        many, _product = self._order()
        items = self._sent_line_items({"kind": "PRODUCT_ORDER", "order_id": many.id})
        description = items[0]["price_data"]["product_data"].get("description", "")
        self.assertNotIn("each", description)
        self.assertNotIn("$25.00", description)

    # --- wording ----------------------------------------------------------

    def test_a_spreadsheet_heading_is_not_sent_as_prose(self):
        """A course's opening block is written "Focus area: X" — right on a
        course page under a row of other labelled facts, wrong beside a card
        form where it is the only line of prose."""
        course = self._course(
            title="Labelled",
            code="SUM-70",
            description="Focus area: Negotiation and influence\n\nCore competencies: x",
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "COURSE", "course_ids": [course.id]})

        description = items[0]["price_data"]["product_data"]["description"]
        self.assertNotIn("Focus area", description)
        self.assertIn("Negotiation and influence", description)

    def test_prose_that_merely_contains_a_colon_keeps_it(self):
        """The heading rule is for short titled labels, not for any sentence
        with a colon in it — stripping one would eat the opening clause."""
        course = self._course(
            title="Colonic",
            code="SUM-71",
            description=(
                "What this course asks of you is simple: turn up and do the work "
                "every single week."
            ),
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "COURSE", "course_ids": [course.id]})

        self.assertIn(
            "What this course asks of you is simple:",
            items[0]["price_data"]["product_data"]["description"],
        )

    def test_a_summary_written_with_bullets_is_folded_onto_one_separator(self):
        """The catalog writes its summaries with "•" while this module joins
        facts with "·". A line carrying both reads as two authors."""
        pathway = Pathway.objects.create(
            name="Bulleted",
            status=Status.PUBLISHED,
            base_price=Decimal("99.00"),
            summary="Five tiers • Talent ID • Longevity",
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "PATHWAY", "pathway_ids": [pathway.id]})

        description = items[0]["price_data"]["product_data"]["description"]
        self.assertNotIn("•", description)
        self.assertIn("Five tiers · Talent ID · Longevity", description)

    # --- pathways ---------------------------------------------------------

    def test_a_pathway_line_says_what_is_in_the_bundle(self):
        """A $499 line reading only "The Coaching Pathway" tells a buyer
        nothing about what they are about to pay for."""
        pathway = Pathway.objects.create(
            name="The Coaching Pathway",
            status=Status.PUBLISHED,
            base_price=Decimal("499.00"),
            summary="Talent ID, skill acquisition, longevity and leadership.",
        )
        tier = PathwayTier.objects.create(pathway=pathway, name="Tier 1: Foundations", order=0)
        for index in range(3):
            course = self._course(title=f"Inside {index}", code=f"SUM-1{index}")
            PathwayCourse.objects.create(
                pathway=pathway, course=course, tier=tier, order=index
            )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "PATHWAY", "pathway_ids": [pathway.id]})

        product_data = items[0]["price_data"]["product_data"]
        self.assertEqual(product_data["name"], "The Coaching Pathway")
        self.assertEqual(
            product_data["description"],
            "3 courses · 1 tier · Talent ID, skill acquisition, longevity and leadership.",
        )

    def test_a_pathway_is_pictured_by_the_first_course_in_it(self):
        """A pathway has no image column of its own — its card artwork is a
        file the frontend ships and this server cannot serve. The lead course
        is a photograph we do have, from the same set that card was cut
        from."""
        pathway = Pathway.objects.create(
            name="A Pathway", status=Status.PUBLISHED, base_price=Decimal("99.00")
        )
        # Attached out of order, and the first one has no photograph: the
        # lead is the pathway outline's own first course that has one.
        unpictured = self._course(title="No picture", code="SUM-20")
        lead = self._course(title="Lead", code="SUM-21", thumbnail=_jpeg("lead.jpg"))
        later = self._course(title="Later", code="SUM-22", thumbnail=_jpeg("later.jpg"))
        PathwayCourse.objects.create(pathway=pathway, course=later, order=3)
        PathwayCourse.objects.create(pathway=pathway, course=unpictured, order=1)
        PathwayCourse.objects.create(pathway=pathway, course=lead, order=2)

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "PATHWAY", "pathway_ids": [pathway.id]})

        images = items[0]["price_data"]["product_data"]["images"]
        self.assertEqual(len(images), 1)
        self.assertIn("lead", images[0])

    def test_a_pathway_with_nothing_to_say_is_sent_without_a_description(self):
        """A student's own bundle has no summary and may have no pictured
        course. Stripe is told there is no description rather than handed an
        empty one."""
        pathway = Pathway.objects.create(
            name="My bundle", status=Status.PUBLISHED, base_price=Decimal("10.00")
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "PATHWAY", "pathway_ids": [pathway.id]})

        self.assertEqual(items[0]["price_data"]["product_data"], {"name": "My bundle"})

    def test_a_students_own_bundle_names_itself_and_lists_what_is_in_it(self):
        """A custom pathway has no `PathwayTier` rows and never will, so the
        tier count a catalog bundle prints is always missing from it. Left at
        that, it reads on Stripe's page as a pathway whose tiers failed to
        load rather than as the different kind of thing it is."""
        pathway = Pathway.objects.create(
            name="My own run",
            status=Status.PUBLISHED,
            base_price=Decimal("98.00"),
            is_custom=True,
            created_by=self.student,
        )
        for index, title in enumerate(("Negotiating Your Worth", "Reading a Contract")):
            PathwayCourse.objects.create(
                pathway=pathway,
                course=self._course(title=title, code=f"SUM-3{index}"),
                order=index,
            )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "PATHWAY", "pathway_ids": [pathway.id]})

        product_data = items[0]["price_data"]["product_data"]
        self.assertEqual(product_data["name"], "My own run")
        self.assertEqual(
            product_data["description"],
            "Built by you · 2 courses · Negotiating Your Worth, Reading a Contract",
        )

    def test_a_students_own_bundle_never_claims_a_tier_count(self):
        """The bug this replaced: a tier count of zero simply vanished, and a
        custom bundle sat beside catalog ones saying "50 courses · 4 tiers"
        with nothing in that slot at all."""
        pathway = Pathway.objects.create(
            name="Tierless",
            status=Status.PUBLISHED,
            base_price=Decimal("49.00"),
            is_custom=True,
            created_by=self.student,
        )
        PathwayCourse.objects.create(
            pathway=pathway, course=self._course(title="One", code="SUM-40"), order=0
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "PATHWAY", "pathway_ids": [pathway.id]})

        description = items[0]["price_data"]["product_data"]["description"]
        self.assertNotIn("tier", description)
        self.assertTrue(description.startswith("Built by you · 1 course · "))

    # --- courses and membership ------------------------------------------

    def test_a_course_line_carries_its_level_its_length_and_what_it_is_about(self):
        course = self._course(
            title="Reading the Room",
            code="SUM-30",
            difficulty=Course.Difficulty.INTERMEDIATE,
            duration_minutes=95,
            description=(
                "Focus area: Negotiation\n\n"
                "Provider: Cool Nerds · 1 credit · Grades 9–12"
            ),
            thumbnail=_jpeg("course.jpg"),
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "COURSE", "course_ids": [course.id]})

        product_data = items[0]["price_data"]["product_data"]
        self.assertEqual(
            product_data["description"], "Intermediate · 1h 35m · Negotiation"
        )
        self.assertIn("course", product_data["images"][0])

    def test_a_membership_line_says_what_the_plan_covers(self):
        self.client.force_authenticate(self.student)
        items = self._sent_line_items(
            {"kind": "MEMBERSHIP", "plan": "ALL_ACCESS", "interval": "YEARLY"}
        )

        product_data = items[0]["price_data"]["product_data"]
        self.assertEqual(product_data["name"], "Team Access (yearly)")
        self.assertIn("Every published pathway", product_data["description"])
        self.assertNotIn("images", product_data)

    # --- the rules that keep it safe --------------------------------------

    def test_an_image_stripe_could_never_fetch_is_not_sent_at_all(self):
        """Stripe loads these URLs from its own servers. A development
        machine's `127.0.0.1` renders as an empty frame on a page we cannot
        patch, which is worse than no picture."""
        self.assertEqual(checkout_summary._fetchable("http://127.0.0.1:8000/media/a.jpg"), "")
        self.assertEqual(checkout_summary._fetchable("http://localhost:8000/media/a.jpg"), "")
        self.assertEqual(checkout_summary._fetchable("http://192.168.1.4/media/a.jpg"), "")
        self.assertEqual(checkout_summary._fetchable("http://dev.local/media/a.jpg"), "")
        # Relative, which is what a media field gives with no request behind it.
        self.assertEqual(checkout_summary._fetchable("/media/a.jpg"), "")
        self.assertEqual(
            checkout_summary._fetchable("https://test.coolnerdz.com/media/a.jpg"),
            "https://test.coolnerdz.com/media/a.jpg",
        )

    def test_a_summary_that_cannot_be_built_does_not_stop_the_sale(self):
        """The whole point of the rule: a thumbnail must never be the reason
        somebody cannot buy a course."""
        course = self._course(title="Buyable", code="SUM-40")
        self.client.force_authenticate(self.student)

        def boom(quote, request):
            raise RuntimeError("the catalog fell over")

        # Patched through the table rather than by name: the table holds the
        # function objects themselves, so rebinding the module attribute
        # would leave the real one running and prove nothing.
        with patch.dict(
            checkout_summary._DECORATORS, {Payment.Kind.COURSE: boom}
        ):
            items = self._sent_line_items({"kind": "COURSE", "course_ids": [course.id]})

        self.assertEqual(items[0]["price_data"]["unit_amount"], 4900)
        self.assertEqual(items[0]["price_data"]["product_data"], {"name": "Buyable"})
        self.assertEqual(Payment.objects.count(), 1)

    def test_a_long_description_is_cut_rather_than_sent_whole(self):
        course = self._course(
            title="Wordy", code="SUM-50", description="word " * 200
        )

        self.client.force_authenticate(self.student)
        items = self._sent_line_items({"kind": "COURSE", "course_ids": [course.id]})

        description = items[0]["price_data"]["product_data"]["description"]
        self.assertLessEqual(len(description), checkout_summary.DESCRIPTION_MAX)
        self.assertTrue(description.endswith("…"))


@override_settings(MEDIA_ROOT=MEDIA_ROOT, **STRIPE_SETTINGS)
class CreditedCheckoutSummaryTests(APITestCase):
    """A quote carrying account credit is charged as one line, because Stripe
    has no credit concept on a one-off session. That line still has to say
    what is in it."""

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        category = Category.objects.create(name="Cat")
        self.courses = []
        for index in range(2):
            course = Course.objects.create(
                title=f"Inside {index}",
                code=f"CRD-{index}",
                category=category,
                status=Status.PUBLISHED,
                amount=Decimal("20.00"),
            )
            CourseInstructor.objects.create(course=course, instructor=self.teacher)
            self.courses.append(course)
        self.first = Pathway.objects.create(
            name="First bundle", status=Status.PUBLISHED, base_price=Decimal("100.00")
        )
        self.second = Pathway.objects.create(
            name="Second bundle", status=Status.PUBLISHED, base_price=Decimal("100.00")
        )
        PathwayCourse.objects.create(pathway=self.first, course=self.courses[0], order=1)
        PathwayCourse.objects.create(pathway=self.second, course=self.courses[1], order=1)
        self.client.force_authenticate(self.student)

    def _credit(self, amount):
        from marketing.models import AccountCredit

        AccountCredit.objects.create(
            user=self.student,
            amount=Decimal(amount),
            remaining=Decimal(amount),
            reason="REFERRAL",
        )

    def test_the_single_line_names_what_is_in_it_and_what_was_taken_off(self):
        self._credit("40.00")

        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_c", "url": "https://checkout.stripe.com/c/pay/cs_test_c"}
            )
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "PATHWAY", "pathway_ids": [self.first.id, self.second.id]},
                format="json",
            )
        self.assertEqual(response.status_code, 201, response.data)

        items = create.call_args.kwargs["line_items"]
        self.assertEqual(len(items), 1)
        product_data = items[0]["price_data"]["product_data"]
        self.assertEqual(product_data["name"], "2 pathways")
        self.assertIn("First bundle", product_data["description"])
        self.assertIn("Second bundle", product_data["description"])
        self.assertIn("$40.00 account credit applied", product_data["description"])
