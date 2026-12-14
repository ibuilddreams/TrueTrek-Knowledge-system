from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from common.models import Status

from ..models import (
    Product,
    ProductCategory,
    ProductImage,
    ProductOrder,
    ProductVariant,
)

UserModel = get_user_model()

# A one-pixel PNG. Small enough to live in the test file, and a real image so
# ImageField's own validation is exercised rather than mocked past.
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000a49444154789c6300010000050001"
    "0d0a2db40000000049454e44ae426082"
)


def make_user(username, role):
    return UserModel.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="StrongPass123!",
        role=role,
    )


def make_image(name="shot.png"):
    return SimpleUploadedFile(name, PNG_BYTES, content_type="image/png")


class ProductsTestCase(APITestCase):
    def setUp(self):
        self.admin = make_user("prodadmin", UserModel.Roles.ADMIN)
        self.student = make_user("prodstudent", UserModel.Roles.STUDENT)

        # Migration 0002 seeds the six starter categories into every database,
        # the test one included. These tests assert on the exact contents of
        # the rail and of the category list, so they start from an empty table
        # and build the two they care about. Nothing references them yet, so
        # the PROTECT on Product.category cannot bite here.
        ProductCategory.objects.all().delete()

        self.apparel = ProductCategory.objects.create(name="Apparel", slug="apparel", order=1)
        self.drinkware = ProductCategory.objects.create(
            name="Drinkware", slug="drinkware", order=2
        )

        self.tee = Product.objects.create(
            name="Build Your Legacy Tee",
            description="Heavyweight cotton tee.",
            category=self.apparel,
            status=Status.PUBLISHED,
            base_price=Decimal("28.00"),
        )
        ProductImage.objects.create(product=self.tee, image=make_image(), order=1)
        self.tee_black_m = ProductVariant.objects.create(
            product=self.tee, color="Black", size="M", order=1
        )
        self.tee_grey_l = ProductVariant.objects.create(
            product=self.tee, color="Grey", size="L", price=Decimal("30.00"), order=2
        )

        self.mug = Product.objects.create(
            name="Coolnerdz Mug",
            category=self.drinkware,
            status=Status.PUBLISHED,
            base_price=Decimal("15.50"),
        )
        ProductImage.objects.create(product=self.mug, image=make_image(), order=1)

        self.draft = Product.objects.create(
            name="Unreleased Hoodie",
            category=self.apparel,
            status=Status.DRAFT,
            base_price=Decimal("60.00"),
        )


class PublicCatalogTests(ProductsTestCase):
    def test_lists_only_published_products_without_auth(self):
        response = self.client.get(reverse("products-public-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertIn("Build Your Legacy Tee", names)
        self.assertIn("Coolnerdz Mug", names)
        self.assertNotIn("Unreleased Hoodie", names)

    def test_price_range_comes_from_active_variants(self):
        response = self.client.get(reverse("products-public-list"))
        tee = next(
            row for row in response.data["data"]["results"] if row["id"] == self.tee.id
        )
        self.assertEqual(Decimal(tee["price_from"]), Decimal("28.00"))
        self.assertEqual(Decimal(tee["price_to"]), Decimal("30.00"))
        self.assertTrue(tee["has_price_range"])
        self.assertEqual(tee["option_summary"], {"colors": 2, "sizes": 2})

    def test_product_without_variants_prices_from_base_price(self):
        response = self.client.get(reverse("products-public-list"))
        mug = next(
            row for row in response.data["data"]["results"] if row["id"] == self.mug.id
        )
        self.assertEqual(Decimal(mug["price_from"]), Decimal("15.50"))
        self.assertFalse(mug["has_price_range"])

    def test_search_and_category_filters(self):
        response = self.client.get(reverse("products-public-list"), {"search": "mug"})
        self.assertEqual(len(response.data["data"]["results"]), 1)

        response = self.client.get(
            reverse("products-public-list"), {"category": "drinkware"}
        )
        self.assertEqual(len(response.data["data"]["results"]), 1)

        # An unknown category matches nothing rather than reading as "no filter".
        response = self.client.get(reverse("products-public-list"), {"category": "NOPE"})
        self.assertEqual(len(response.data["data"]["results"]), 0)

    def test_featured_products_sort_above_the_rest(self):
        self.mug.is_featured = True
        self.mug.save(update_fields=["is_featured"])
        response = self.client.get(reverse("products-public-list"), {"sort": "name"})
        names = [row["name"] for row in response.data["data"]["results"]]
        self.assertEqual(names[0], "Coolnerdz Mug")

    def test_detail_hides_inactive_variants(self):
        self.tee_grey_l.is_active = False
        self.tee_grey_l.save(update_fields=["is_active"])
        response = self.client.get(
            reverse("products-public-detail", args=[self.tee.slug])
        )
        labels = [variant["label"] for variant in response.data["data"]["variants"]]
        self.assertEqual(labels, ["Black / M"])

    def test_draft_product_detail_is_404(self):
        response = self.client.get(
            reverse("products-public-detail", args=[self.draft.slug])
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_filters_only_offer_categories_the_catalog_carries(self):
        response = self.client.get(reverse("products-public-filters"))
        values = {row["value"] for row in response.data["data"]["categories"]}
        self.assertEqual(values, {"apparel", "drinkware"})

    def test_related_products_exclude_the_product_itself(self):
        response = self.client.get(
            reverse("products-public-related", args=[self.tee.slug])
        )
        slugs = [row["slug"] for row in response.data["data"]]
        self.assertNotIn(self.tee.slug, slugs)
        self.assertIn(self.mug.slug, slugs)


class ProductCategoryTests(ProductsTestCase):
    def test_public_list_includes_empty_categories_but_the_rail_does_not(self):
        empty = ProductCategory.objects.create(name="Stationery", slug="stationery", order=9)

        catalog = self.client.get(reverse("products-public-categories"))
        slugs = [row["slug"] for row in catalog.data["data"]]
        self.assertIn(empty.slug, slugs)
        self.assertEqual(
            next(row for row in catalog.data["data"] if row["slug"] == "apparel")[
                "published_product_count"
            ],
            1,
        )

        rail = self.client.get(reverse("products-public-filters"))
        self.assertNotIn(
            empty.slug, [row["value"] for row in rail.data["data"]["categories"]]
        )

    def test_categories_are_listed_in_their_own_order(self):
        ProductCategory.objects.create(name="Stationery", slug="stationery", order=0)
        response = self.client.get(reverse("products-public-categories"))
        self.assertEqual(
            [row["slug"] for row in response.data["data"]],
            ["stationery", "apparel", "drinkware"],
        )

    def test_only_an_admin_may_write_categories(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            reverse("products-categories"), {"name": "Headwear"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_creates_a_category_and_its_slug_and_order_are_derived(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-categories"), {"name": "Bags & carry"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["slug"], "bags-carry")
        # Appended, so a new category lands at the foot of the rail rather
        # than silently at the top.
        self.assertEqual(response.data["data"]["order"], 3)

    def test_a_duplicate_name_is_refused_whatever_its_case(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-categories"), {"name": "apparel"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_renaming_a_category_leaves_its_slug_alone(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("products-category-detail", args=[self.apparel.id]),
            {"name": "Clothing"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["name"], "Clothing")
        # The slug is in every shared /store?category= link.
        self.assertEqual(response.data["data"]["slug"], "apparel")

    def test_a_category_holding_products_cannot_be_deleted(self):
        self.client.force_authenticate(self.admin)
        response = self.client.delete(
            reverse("products-category-detail", args=[self.apparel.id])
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("still holds", response.data["message"])
        self.assertTrue(ProductCategory.objects.filter(id=self.apparel.id).exists())

    def test_an_empty_category_is_deleted(self):
        empty = ProductCategory.objects.create(name="Stationery", slug="stationery")
        self.client.force_authenticate(self.admin)
        response = self.client.delete(
            reverse("products-category-detail", args=[empty.id])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(ProductCategory.objects.filter(id=empty.id).exists())

    def test_reordering_rewrites_the_rail(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("products-categories-order"),
            {
                "order": [
                    {"category_id": self.drinkware.id, "order": 1},
                    {"category_id": self.apparel.id, "order": 2},
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [row["slug"] for row in response.data["data"]], ["drinkware", "apparel"]
        )

    def test_a_product_carries_its_category_name_and_slug(self):
        response = self.client.get(
            reverse("products-public-detail", args=[self.tee.slug])
        )
        self.assertEqual(response.data["data"]["category"], self.apparel.id)
        self.assertEqual(response.data["data"]["category_name"], "Apparel")
        self.assertEqual(response.data["data"]["category_slug"], "apparel")


class CheckoutTests(ProductsTestCase):
    def _payload(self, items):
        return {
            "items": items,
            "full_name": "Jordan Carter",
            "email": "jordan@example.com",
            "address_line1": "14 Peachtree St",
            "city": "Atlanta",
            "state": "GA",
            "postal_code": "30303",
            "country": "United States",
        }

    def test_guest_can_place_an_order(self):
        response = self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.mug.id, "quantity": 2}]),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        order = ProductOrder.objects.get()
        self.assertIsNone(order.customer)
        self.assertEqual(order.subtotal, Decimal("31.00"))
        self.assertEqual(order.total, Decimal("31.00"))
        self.assertEqual(order.status, ProductOrder.OrderStatus.PENDING)
        self.assertTrue(order.reference.startswith("CN-"))

    def test_signed_in_order_is_attached_to_the_buyer(self):
        self.client.force_authenticate(self.student)
        self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.mug.id, "quantity": 1}]),
            format="json",
        )
        self.assertEqual(ProductOrder.objects.get().customer, self.student)

    def test_line_is_priced_from_the_catalog_not_the_request(self):
        response = self.client.post(
            reverse("products-order-create"),
            self._payload(
                [
                    {
                        "product": self.tee.id,
                        "variant": self.tee_grey_l.id,
                        "quantity": 1,
                        "unit_price": "0.01",
                    }
                ]
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        item = ProductOrder.objects.get().items.get()
        self.assertEqual(item.unit_price, Decimal("30.00"))
        self.assertEqual(item.variant_label, "Grey / L")

    def test_product_with_options_cannot_be_ordered_without_one(self):
        response = self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.tee.id, "quantity": 1}]),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(ProductOrder.objects.exists())

    def test_draft_product_cannot_be_ordered(self):
        response = self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.draft.id, "quantity": 1}]),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_variant_from_another_product_is_refused(self):
        other = ProductVariant.objects.create(product=self.mug, color="White", order=1)
        response = self.client.post(
            reverse("products-order-create"),
            self._payload(
                [{"product": self.tee.id, "variant": other.id, "quantity": 1}]
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_tracked_stock_is_enforced_and_decremented(self):
        self.tee.track_inventory = True
        self.tee.save(update_fields=["track_inventory"])
        self.tee_black_m.stock_quantity = 2
        self.tee_black_m.save(update_fields=["stock_quantity"])

        too_many = self.client.post(
            reverse("products-order-create"),
            self._payload(
                [{"product": self.tee.id, "variant": self.tee_black_m.id, "quantity": 3}]
            ),
            format="json",
        )
        self.assertEqual(too_many.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(ProductOrder.objects.exists())

        ok = self.client.post(
            reverse("products-order-create"),
            self._payload(
                [{"product": self.tee.id, "variant": self.tee_black_m.id, "quantity": 2}]
            ),
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_201_CREATED)
        self.tee_black_m.refresh_from_db()
        self.assertEqual(self.tee_black_m.stock_quantity, 0)

    def test_untracked_stock_is_never_refused(self):
        self.mug.stock_quantity = 0
        self.mug.save(update_fields=["stock_quantity"])
        response = self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.mug.id, "quantity": 5}]),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_a_phone_number_is_optional_but_has_to_be_dialable(self):
        """Issue Dec 2026: the checkout's phone field took letters and as
        many digits as anybody cared to send, while every other phone field
        on the site takes a US number and nothing else. `common.phone` is the
        one rule now, and blank still passes — the number only exists for a
        delivery question."""
        url = reverse("products-order-create")
        line = [{"product": self.mug.id, "quantity": 1}]

        blank = self.client.post(url, self._payload(line), format="json")
        self.assertEqual(blank.status_code, status.HTTP_201_CREATED)

        for bad in ("not a phone", "+1 404-555-013", "4045550137123456"):
            with self.subTest(phone=bad):
                response = self.client.post(
                    url, {**self._payload(line), "phone": bad}, format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        good = self.client.post(
            url, {**self._payload(line), "phone": "+1 404-555-0137"}, format="json"
        )
        self.assertEqual(good.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            ProductOrder.objects.latest("id").phone, "+1 404-555-0137"
        )

    def test_empty_order_is_rejected(self):
        response = self.client.post(
            reverse("products-order-create"), self._payload([]), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_my_orders_only_returns_my_own(self):
        self.client.force_authenticate(self.student)
        self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.mug.id, "quantity": 1}]),
            format="json",
        )
        other = make_user("prodother", UserModel.Roles.STUDENT)
        self.client.force_authenticate(other)
        response = self.client.get(reverse("products-orders-my"))
        self.assertEqual(response.data["data"]["count"], 0)

    def test_customer_never_sees_the_admin_notes(self):
        response = self.client.post(
            reverse("products-order-create"),
            self._payload([{"product": self.mug.id, "quantity": 1}]),
            format="json",
        )
        self.assertNotIn("admin_notes", response.data["data"])


class AdminProductTests(ProductsTestCase):
    def test_catalog_is_admin_only(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(
            self.client.get(reverse("products-admin-list-create")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_sees_drafts_and_units_sold(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse("products-admin-list-create"))
        rows = {row["name"]: row for row in response.data["data"]["results"]}
        self.assertIn("Unreleased Hoodie", rows)
        self.assertEqual(rows["Coolnerdz Mug"]["units_sold"], 0)

    def test_create_with_images_in_one_request(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-admin-list-create"),
            {
                "name": "Legacy Tumbler",
                "category": self.drinkware.id,
                "status": Status.PUBLISHED,
                "base_price": "19.24",
                "images": [make_image("a.png"), make_image("b.png")],
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["image_count"], 2)
        self.assertEqual(response.data["data"]["slug"], "legacy-tumbler")

    def test_publishing_without_a_photograph_is_refused(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-admin-list-create"),
            {
                "name": "Naked Listing",
                "category": self.apparel.id,
                "status": Status.PUBLISHED,
                "base_price": "10.00",
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_draft_without_a_photograph_is_allowed(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-admin-list-create"),
            {
                "name": "Draft Listing",
                "category": self.apparel.id,
                "status": Status.DRAFT,
                "base_price": "10.00",
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_compare_at_price_must_beat_the_price(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("products-admin-detail", args=[self.mug.id]),
            {"compare_at_price": "10.00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_two_products_of_one_name_get_distinct_slugs(self):
        self.client.force_authenticate(self.admin)
        payload = {
            "name": "Build Your Legacy Tee",
            "category": self.apparel.id,
            "status": Status.DRAFT,
            "base_price": "28.00",
        }
        first = self.client.post(
            reverse("products-admin-list-create"), payload, format="multipart"
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertNotEqual(first.data["data"]["slug"], self.tee.slug)

    def test_unordered_product_is_deleted_but_an_ordered_one_is_archived(self):
        self.client.force_authenticate(self.admin)
        gone = self.client.delete(reverse("products-admin-detail", args=[self.draft.id]))
        self.assertEqual(gone.status_code, status.HTTP_200_OK)
        self.assertFalse(Product.objects.filter(id=self.draft.id).exists())

        self.client.post(
            reverse("products-order-create"),
            {
                "items": [{"product": self.mug.id, "quantity": 1}],
                "full_name": "Jordan Carter",
                "email": "jordan@example.com",
                "address_line1": "14 Peachtree St",
                "city": "Atlanta",
                "postal_code": "30303",
                "country": "United States",
            },
            format="json",
        )
        self.client.force_authenticate(self.admin)
        archived = self.client.delete(reverse("products-admin-detail", args=[self.mug.id]))
        self.assertEqual(archived.status_code, status.HTTP_200_OK)
        self.mug.refresh_from_db()
        self.assertEqual(self.mug.status, Status.ARCHIVED)

    def test_last_photograph_of_a_published_product_cannot_be_removed(self):
        self.client.force_authenticate(self.admin)
        image = self.mug.images.get()
        response = self.client.delete(reverse("products-image-detail", args=[image.id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(ProductImage.objects.filter(id=image.id).exists())

    def test_gallery_reorder_rewrites_the_order(self):
        self.client.force_authenticate(self.admin)
        second = ProductImage.objects.create(
            product=self.mug, image=make_image("b.png"), order=2
        )
        first = self.mug.images.first()
        response = self.client.patch(
            reverse("products-admin-images", args=[self.mug.id]),
            {"order": [{"image_id": second.id, "order": 1}, {"image_id": first.id, "order": 2}]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [row["id"] for row in response.data["data"]], [second.id, first.id]
        )

    def test_variant_needs_a_colour_or_a_size(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-admin-variants", args=[self.mug.id]),
            {"price": "1.00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_variant_options_are_refused(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("products-admin-variants", args=[self.tee.id]),
            {"color": "black", "size": "m"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_ordered_variant_is_deactivated_rather_than_deleted(self):
        self.client.post(
            reverse("products-order-create"),
            {
                "items": [
                    {
                        "product": self.tee.id,
                        "variant": self.tee_black_m.id,
                        "quantity": 1,
                    }
                ],
                "full_name": "Jordan Carter",
                "email": "jordan@example.com",
                "address_line1": "14 Peachtree St",
                "city": "Atlanta",
                "postal_code": "30303",
                "country": "United States",
            },
            format="json",
        )
        self.client.force_authenticate(self.admin)
        response = self.client.delete(
            reverse("products-variant-detail", args=[self.tee_black_m.id])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.tee_black_m.refresh_from_db()
        self.assertFalse(self.tee_black_m.is_active)

    def test_order_status_update_recomputes_the_total_from_shipping(self):
        self.client.post(
            reverse("products-order-create"),
            {
                "items": [{"product": self.mug.id, "quantity": 2}],
                "full_name": "Jordan Carter",
                "email": "jordan@example.com",
                "address_line1": "14 Peachtree St",
                "city": "Atlanta",
                "postal_code": "30303",
                "country": "United States",
            },
            format="json",
        )
        order = ProductOrder.objects.get()
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("products-admin-order-detail", args=[order.id]),
            {"status": "SHIPPED", "shipping_amount": "6.00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, ProductOrder.OrderStatus.SHIPPED)
        self.assertEqual(order.total, Decimal("37.00"))

    def test_admin_order_list_is_searchable_by_reference(self):
        self.client.post(
            reverse("products-order-create"),
            {
                "items": [{"product": self.mug.id, "quantity": 1}],
                "full_name": "Jordan Carter",
                "email": "jordan@example.com",
                "address_line1": "14 Peachtree St",
                "city": "Atlanta",
                "postal_code": "30303",
                "country": "United States",
            },
            format="json",
        )
        order = ProductOrder.objects.get()
        self.client.force_authenticate(self.admin)
        response = self.client.get(
            reverse("products-admin-orders"), {"search": order.reference}
        )
        self.assertEqual(response.data["data"]["count"], 1)
