"""Checkout.

One function matters here — `create_order` — and the reason it is a service
rather than a serializer `create` is that it has to do four things as one
unit: resolve every line against the live catalog, refuse the order if any of
them has gone, snapshot the prices, and decrement the counts it just checked.
Half of that done is a customer charged for something nobody will post.

There is no payment gateway behind this, exactly as there is none behind a
course purchase (`portal/BuyCourseModal.jsx` says so in plain words): placing
an order records the order. An order therefore starts PENDING, and an admin
moves it on from the Orders screen once money has actually arrived.
"""

import logging
from decimal import Decimal

from django.db import transaction

from common.models import Status

from .exceptions import OutOfStockError, ProductUnavailableError, VariantUnavailableError
from .models import Product, ProductOrder, ProductOrderItem, ProductVariant

logger = logging.getLogger(__name__)

# Postage is not computed here. These are made-to-order goods posted from a
# supplier whose rates depend on the destination, so the storefront tells the
# buyer that shipping is confirmed before dispatch and an admin sets the real
# figure on the order (see ProductOrderStatusSerializer). A flat rate invented
# in this file would be a number nobody could stand behind.
DEFAULT_SHIPPING_AMOUNT = Decimal("0.00")


def _resolve_line(line, products_by_id, variants_by_id):
    """Turn one `{product, variant, quantity}` into a priced order line."""
    product = products_by_id.get(line["product"])
    if product is None or product.status != Status.PUBLISHED:
        raise ProductUnavailableError(
            "One of the items in your order is no longer available. "
            "Please remove it and try again."
        )

    variant = None
    variant_id = line.get("variant")
    if variant_id is not None:
        variant = variants_by_id.get(variant_id)
        if variant is None or variant.product_id != product.id or not variant.is_active:
            raise VariantUnavailableError(
                f"The option you picked for “{product.name}” is no longer available. "
                "Please choose another."
            )
    elif product.variants.filter(is_active=True).exists():
        # A product that offers options cannot be bought without picking one —
        # otherwise the warehouse is handed a line that doesn't say which size.
        raise VariantUnavailableError(
            f"Please choose an option for “{product.name}” before ordering."
        )

    quantity = line["quantity"]
    if product.track_inventory:
        available = variant.stock_quantity if variant is not None else product.stock_quantity
        if quantity > available:
            if available == 0:
                raise OutOfStockError(f"“{product.name}” is out of stock.")
            unit = "is" if available == 1 else "are"
            raise OutOfStockError(
                f"Only {available} of “{product.name}” {unit} left in stock."
            )

    unit_price = variant.unit_price if variant is not None else product.base_price
    return {
        "product": product,
        "variant": variant,
        "product_name": product.name,
        "variant_label": variant.label if variant is not None else "",
        "unit_price": unit_price,
        "quantity": quantity,
        "line_total": unit_price * quantity,
    }


@transaction.atomic
def create_order(*, user, data):
    """Place an order. Raises ProductOrderError subclasses the view can print.

    The rows are locked (`select_for_update`) before stock is read, so two
    buyers racing for the last unit cannot both be told they got it — the same
    shape `rewards.services.redeem_reward` and `live_sessions`' capacity check
    use.
    """
    lines = data["items"]
    product_ids = {line["product"] for line in lines}
    variant_ids = {line["variant"] for line in lines if line.get("variant") is not None}

    products_by_id = {
        product.id: product
        for product in Product.objects.select_for_update().filter(id__in=product_ids)
    }
    variants_by_id = {
        variant.id: variant
        for variant in ProductVariant.objects.select_for_update()
        .select_related("product")
        .filter(id__in=variant_ids)
    }

    resolved = [_resolve_line(line, products_by_id, variants_by_id) for line in lines]
    subtotal = sum((line["line_total"] for line in resolved), Decimal("0.00"))
    payable = subtotal + DEFAULT_SHIPPING_AMOUNT
    if user is not None and user.is_authenticated:
        from marketing.services import apply_account_credit

        payable = (payable - apply_account_credit(user, payable)).quantize(Decimal("0.01"))

    order = ProductOrder.objects.create(
        customer=user if (user is not None and user.is_authenticated) else None,
        full_name=data["full_name"].strip(),
        email=data["email"].strip(),
        phone=(data.get("phone") or "").strip(),
        address_line1=data["address_line1"].strip(),
        address_line2=(data.get("address_line2") or "").strip(),
        city=data["city"].strip(),
        state=(data.get("state") or "").strip(),
        postal_code=data["postal_code"].strip(),
        country=data["country"].strip(),
        notes=(data.get("notes") or "").strip(),
        subtotal=subtotal,
        shipping_amount=DEFAULT_SHIPPING_AMOUNT,
        total=payable,
        status=ProductOrder.OrderStatus.PENDING,
    )

    ProductOrderItem.objects.bulk_create(
        [
            ProductOrderItem(
                order=order,
                product=line["product"],
                variant=line["variant"],
                product_name=line["product_name"],
                variant_label=line["variant_label"],
                unit_price=line["unit_price"],
                quantity=line["quantity"],
                line_total=line["line_total"],
            )
            for line in resolved
        ]
    )

    _decrement_stock(resolved)
    return order


def _decrement_stock(resolved):
    """Takes what was ordered off the counts — only where they are kept.

    `track_inventory` is off for a made-to-order catalog, in which case there
    is no count to move and this does nothing.
    """
    for line in resolved:
        product = line["product"]
        if not product.track_inventory:
            continue
        variant = line["variant"]
        if variant is not None:
            variant.stock_quantity = max(0, variant.stock_quantity - line["quantity"])
            variant.save(update_fields=["stock_quantity", "updated_at"])
        else:
            product.stock_quantity = max(0, product.stock_quantity - line["quantity"])
            product.save(update_fields=["stock_quantity", "updated_at"])


def catalog_queryset():
    """Published products, with everything the serializers read prefetched.

    `price_from`, `in_stock` and `option_summary` all walk `variants`, and the
    card's photograph walks `images`; without this a page of twenty cards is
    forty extra queries.
    """
    return (
        Product.objects.filter(status=Status.PUBLISHED)
        .prefetch_related("images", "variants")
    )
