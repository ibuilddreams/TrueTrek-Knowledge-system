"""The picture and the slug behind a payment line.

A `PaymentItem` is a **snapshot** — the name and the price as they were at the
till — and deliberately holds no FK, because the four kinds this app sells are
four different tables and a generic relation would buy nothing. What it does
hold is `reference_type` + `reference_id`, which is enough to go and find the
thing a line came from when a screen wants to show its photograph.

Resolved **at read time rather than snapshotted**, unlike the name and price,
and the reason is the opposite of theirs: a price must not change after the
fact, while a picture is only ever a help in recognising what you bought, and
one stored as a URL would start 404ing the day an admin replaced the file.

Batched on purpose. Every screen that renders these renders a page of them, so
this takes the whole page at once and spends one query per *kind* — never one
per line, which for ten purchases would be ten round trips to draw ten
thumbnails.
"""

from collections import defaultdict

from common.image import build_absolute_image_url
from courses.models import Course
from pathways.models import Pathway
from products.models import Product, ProductImage

#: `reference_type` values that have something to show. Anything else — a
#: membership plan, a line written before this existed — simply has no asset,
#: and the screen falls back to the kind's icon rather than a broken image.
ASSET_TYPES = frozenset({"product", "course", "pathway"})


def item_assets_for(payments, request=None):
    """`{(reference_type, reference_id): {"image_url", "slug"}}` for these payments.

    Pass whatever a view is about to serialize — one payment or a page of
    them. Unknown ids are simply absent from the map, so a product deleted
    since the sale leaves its line without a picture instead of failing.
    """
    wanted = defaultdict(set)
    for payment in payments or []:
        for item in payment.items.all():
            if item.reference_type in ASSET_TYPES and item.reference_id:
                wanted[item.reference_type].add(item.reference_id)

    assets = {}

    if wanted["product"]:
        # The gallery's lowest `order` is the card's photograph — the same one
        # the store grid shows — so a buyer recognises the row from the page
        # they bought it on. One query for the whole page, keeping the first
        # image per product.
        first_images = {}
        for image in ProductImage.objects.filter(
            product_id__in=wanted["product"]
        ).order_by("product_id", "order", "id"):
            first_images.setdefault(image.product_id, image)
        for product in Product.objects.filter(id__in=wanted["product"]):
            image = first_images.get(product.id)
            assets[("product", product.id)] = {
                "image_url": build_absolute_image_url(request, image.image)
                if image
                else None,
                "slug": product.slug,
            }

    if wanted["course"]:
        for course in Course.objects.filter(id__in=wanted["course"]):
            assets[("course", course.id)] = {
                "image_url": build_absolute_image_url(request, course.thumbnail),
                "slug": course.slug,
            }

    if wanted["pathway"]:
        # A pathway has no image column: its artwork is a file the frontend
        # ships, keyed by slug (`frontend/src/data/pathwayImages.js`). So the
        # slug is the asset here, and the browser resolves the picture.
        for pathway in Pathway.objects.filter(id__in=wanted["pathway"]):
            assets[("pathway", pathway.id)] = {
                "image_url": None,
                "slug": pathway.slug,
            }

    return assets
