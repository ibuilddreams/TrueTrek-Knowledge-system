from decimal import Decimal

from rest_framework import serializers

from common.image import build_absolute_image_url
from common.models import Status
from common.ordering import get_next_order
from common.phone import validate_us_phone_number

from .models import (
    Product,
    ProductCategory,
    ProductImage,
    ProductOrder,
    ProductOrderItem,
    ProductVariant,
    build_unique_slug,
)

PRICE_FIELD_KWARGS = {"max_digits": 10, "decimal_places": 2}


class ProductCategorySerializer(serializers.ModelSerializer):
    """A shop section, as the admin screen and the store's rail read it."""

    product_count = serializers.SerializerMethodField()
    published_product_count = serializers.SerializerMethodField()

    class Meta:
        model = ProductCategory
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "order",
            "product_count",
            "published_product_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_product_count(self, obj):
        # Annotated by the list view; falls back for a freshly written row.
        count = getattr(obj, "product_count", None)
        return count if count is not None else obj.products.count()

    def get_published_product_count(self, obj):
        count = getattr(obj, "published_product_count", None)
        if count is not None:
            return count
        return obj.products.filter(status=Status.PUBLISHED).count()


class ProductCategoryWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = ["name", "slug", "description", "order"]
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}

    def validate_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("Give the category a name.")
        # Case-insensitively unique, which the database's own constraint is
        # not: "Apparel" and "apparel" would both be accepted and then sit
        # beside each other in the rail looking like a mistake.
        clash = ProductCategory.objects.filter(name__iexact=value)
        if self.instance is not None:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError("A category with that name already exists.")
        return value

    def create(self, validated_data):
        validated_data["slug"] = self._resolve_slug(validated_data)
        if not validated_data.get("order"):
            validated_data["order"] = get_next_order(ProductCategory.objects.all())
        return ProductCategory.objects.create(**validated_data)

    def update(self, instance, validated_data):
        slug = (validated_data.pop("slug", "") or "").strip()
        if slug:
            validated_data["slug"] = build_unique_slug(
                ProductCategory, slug, instance=instance, max_length=140
            )
        # A rename deliberately does **not** rewrite the slug: it is in the
        # store's links (`/store?category=<slug>`), so changing it silently
        # would break every one somebody has shared.
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance

    @staticmethod
    def _resolve_slug(validated_data):
        slug = (validated_data.pop("slug", "") or "").strip()
        source = slug or validated_data.get("name", "")
        return build_unique_slug(ProductCategory, source, max_length=140)

    def to_representation(self, instance):
        return ProductCategorySerializer(instance, context=self.context).data


class ProductImageSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "order"]
        read_only_fields = fields

    def get_image(self, obj):
        return build_absolute_image_url(self.context.get("request"), obj.image)


class ProductVariantSerializer(serializers.ModelSerializer):
    label = serializers.CharField(read_only=True)
    unit_price = serializers.DecimalField(read_only=True, **PRICE_FIELD_KWARGS)
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "color",
            "size",
            "label",
            "sku",
            "price",
            "unit_price",
            "stock_quantity",
            "is_active",
            "in_stock",
            "order",
        ]
        read_only_fields = fields


class ProductVariantWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ["color", "size", "sku", "price", "stock_quantity", "is_active", "order"]

    def validate(self, attrs):
        """A variant has to be *something*: a colour, a size, or both.

        Two optionless variants on one product are indistinguishable to a
        buyer and would both read "Standard" in the picker, so the unique
        constraint on (product, color, size) already refuses the second — this
        turns that database error into a sentence an admin can act on.
        """
        color = (attrs.get("color", getattr(self.instance, "color", "")) or "").strip()
        size = (attrs.get("size", getattr(self.instance, "size", "")) or "").strip()
        if not color and not size:
            raise serializers.ValidationError(
                {"color": "Give the variant a colour, a size, or both."}
            )

        product = self.context.get("product") or getattr(self.instance, "product", None)
        if product is not None:
            clash = ProductVariant.objects.filter(
                product=product, color__iexact=color, size__iexact=size
            )
            if self.instance is not None:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"color": "This product already has a variant with that colour and size."}
                )

        attrs["color"] = color
        attrs["size"] = size
        return attrs

    def validate_price(self, value):
        if value is not None and value < Decimal("0"):
            raise serializers.ValidationError("A price cannot be negative.")
        return value


class _ProductBaseSerializer(serializers.ModelSerializer):
    """What every representation of a product shares.

    The price fields are read off the model's properties rather than
    recomputed per serializer, which is what keeps the grid, the product page
    and the admin table printing the same number.
    """

    # The relation, flattened: `category` stays the id a form posts back,
    # while the name and slug travel beside it so no card has to fetch
    # the category table to print one word.
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    image = serializers.SerializerMethodField()
    price_from = serializers.DecimalField(read_only=True, **PRICE_FIELD_KWARGS)
    price_to = serializers.DecimalField(read_only=True, **PRICE_FIELD_KWARGS)
    has_price_range = serializers.BooleanField(read_only=True)
    has_discount = serializers.BooleanField(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    option_summary = serializers.DictField(read_only=True)

    def get_image(self, obj):
        """The card's photograph: the first image in gallery order."""
        images = list(obj.images.all())
        if not images:
            return None
        return build_absolute_image_url(self.context.get("request"), images[0].image)


class PublicProductListSerializer(_ProductBaseSerializer):
    """One card in the store grid."""

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "category",
            "category_name",
            "category_slug",
            "image",
            "base_price",
            "compare_at_price",
            "price_from",
            "price_to",
            "has_price_range",
            "has_discount",
            "in_stock",
            "option_summary",
            "is_featured",
        ]
        read_only_fields = fields


class PublicProductDetailSerializer(_ProductBaseSerializer):
    """The product page: the whole gallery and every variant a buyer may pick.

    Inactive variants are filtered out here rather than in the view, so no
    public surface can accidentally offer one.
    """

    images = ProductImageSerializer(many=True, read_only=True)
    variants = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "category",
            "category_name",
            "category_slug",
            "image",
            "images",
            "variants",
            "base_price",
            "compare_at_price",
            "price_from",
            "price_to",
            "has_price_range",
            "has_discount",
            "in_stock",
            "option_summary",
            "is_featured",
            "track_inventory",
        ]
        read_only_fields = fields

    def get_variants(self, obj):
        active = [variant for variant in obj.variants.all() if variant.is_active]
        return ProductVariantSerializer(active, many=True, context=self.context).data


class AdminProductSerializer(_ProductBaseSerializer):
    """The admin table and the edit form — every variant, active or not."""

    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    variant_count = serializers.SerializerMethodField()
    image_count = serializers.SerializerMethodField()
    # Annotated by the list view only — a freshly created product is
    # serialized straight off the model, where the annotation does not exist.
    units_sold = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "category",
            "category_name",
            "category_slug",
            "status",
            "image",
            "images",
            "variants",
            "variant_count",
            "image_count",
            "units_sold",
            "base_price",
            "compare_at_price",
            "price_from",
            "price_to",
            "has_price_range",
            "has_discount",
            "track_inventory",
            "stock_quantity",
            "in_stock",
            "option_summary",
            "is_featured",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_variant_count(self, obj):
        return len(obj.variants.all())

    def get_image_count(self, obj):
        return len(obj.images.all())

    def get_units_sold(self, obj):
        return getattr(obj, "units_sold", 0) or 0


class ProductWriteSerializer(serializers.ModelSerializer):
    """Create/update from the admin form.

    `images` is write-only and additive: a create can arrive with the whole
    gallery in one multipart request, while an edit adds to the gallery it
    already has (removing one is its own DELETE, so re-uploading the keepers
    on every save is never required).
    """

    images = serializers.ListField(
        child=serializers.ImageField(), write_only=True, required=False
    )

    class Meta:
        model = Product
        fields = [
            "name",
            "slug",
            "description",
            "category",
            "status",
            "base_price",
            "compare_at_price",
            "track_inventory",
            "stock_quantity",
            "is_featured",
            "images",
        ]
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}

    def validate_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("Give the product a name.")
        return value

    def validate_base_price(self, value):
        if value is None or value < Decimal("0"):
            raise serializers.ValidationError("A price cannot be negative.")
        return value

    def validate(self, attrs):
        instance = self.instance
        compare_at = attrs.get(
            "compare_at_price", getattr(instance, "compare_at_price", None)
        )
        base_price = attrs.get("base_price", getattr(instance, "base_price", Decimal("0")))

        # A "was" price must actually be higher than what is charged, or the
        # struck-through number on the card reads as a price rise.
        if compare_at is not None and compare_at <= base_price:
            raise serializers.ValidationError(
                {"compare_at_price": "The compare-at price must be higher than the price."}
            )

        status = attrs.get("status", getattr(instance, "status", Status.DRAFT))
        if status == Status.PUBLISHED:
            # A published listing with no photograph is a blank card in the
            # grid. Drafts are exempt, so a product can be written before its
            # photographs exist — the same rule a teacher-led course follows.
            has_new_images = bool(attrs.get("images"))
            has_existing = bool(instance and instance.images.exists())
            if not has_new_images and not has_existing:
                raise serializers.ValidationError(
                    {
                        "images": "Add at least one photograph before publishing, "
                        "or save the product as a draft."
                    }
                )

        return attrs

    def _apply_slug(self, validated_data, instance=None):
        slug = (validated_data.pop("slug", "") or "").strip()
        name = validated_data.get("name") or getattr(instance, "name", "")
        if slug:
            validated_data["slug"] = build_unique_slug(Product, slug, instance=instance)
        elif instance is None:
            validated_data["slug"] = build_unique_slug(Product, name)
        return validated_data

    def create(self, validated_data):
        images = validated_data.pop("images", [])
        validated_data = self._apply_slug(validated_data)
        product = Product.objects.create(**validated_data)
        self._store_images(product, images)
        return product

    def update(self, instance, validated_data):
        images = validated_data.pop("images", [])
        validated_data = self._apply_slug(validated_data, instance=instance)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        self._store_images(instance, images)
        return instance

    @staticmethod
    def _store_images(product, images):
        if not images:
            return
        next_order = (
            product.images.order_by("-order").values_list("order", flat=True).first() or 0
        )
        for offset, image in enumerate(images, start=1):
            ProductImage.objects.create(
                product=product, image=image, order=next_order + offset
            )

    def to_representation(self, instance):
        return AdminProductSerializer(instance, context=self.context).data


class ProductImageWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["alt_text", "order"]


class ProductOrderItemSerializer(serializers.ModelSerializer):
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductOrderItem
        fields = [
            "id",
            "product",
            "product_slug",
            "product_name",
            "image_url",
            "variant",
            "variant_label",
            "unit_price",
            "quantity",
            "line_total",
        ]
        read_only_fields = fields

    def get_image_url(self, item):
        """The listing's card photograph, so a line is recognisable.

        Read through `product.images.all()` rather than queried, so a view
        that prefetched `items__product__images` pays nothing per line; the
        model's own ordering (`order`, then id) is what makes the first one
        the card's. A view that did not prefetch pays one query per line, so
        every list view that serves these prefetches it.
        """
        image = next(iter(item.product.images.all()), None)
        if image is None:
            return None
        return build_absolute_image_url(self.context.get("request"), image.image)


class ProductOrderSerializer(serializers.ModelSerializer):
    items = ProductOrderItemSerializer(many=True, read_only=True)
    item_count = serializers.IntegerField(read_only=True)
    customer_email = serializers.EmailField(source="customer.email", read_only=True, default=None)

    class Meta:
        model = ProductOrder
        fields = [
            "id",
            "reference",
            "customer",
            "customer_email",
            "full_name",
            "email",
            "phone",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "postal_code",
            "country",
            "notes",
            "admin_notes",
            "subtotal",
            "shipping_amount",
            "total",
            "status",
            "item_count",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class CustomerProductOrderSerializer(ProductOrderSerializer):
    """What the buyer sees back. The admin's working notes are not for them."""

    class Meta(ProductOrderSerializer.Meta):
        fields = [field for field in ProductOrderSerializer.Meta.fields if field != "admin_notes"]
        read_only_fields = fields


class OrderLineSerializer(serializers.Serializer):
    """One `{product, variant, quantity}` the checkout asked for.

    Ids only — never a price. What a line costs is resolved from the catalog
    inside `services.create_order`, so a hand-edited request cannot name its
    own price.
    """

    product = serializers.IntegerField()
    variant = serializers.IntegerField(required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=1, max_value=99)


class ProductOrderCreateSerializer(serializers.Serializer):
    items = OrderLineSerializer(many=True)

    full_name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True)

    def validate_phone(self, value):
        """The same US number the rest of the site collects (`common.phone`).

        This used to take anything forty characters long, letters included, so
        the one phone number attached to a parcel was the laxest field on the
        site. Optional still — a buyer who leaves it blank still gets their
        order, and it only ever exists for a delivery question.
        """
        return validate_us_phone_number(value)

    address_line1 = serializers.CharField(max_length=255)
    address_line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=120)
    state = serializers.CharField(max_length=120, required=False, allow_blank=True)
    postal_code = serializers.CharField(max_length=40)
    country = serializers.CharField(max_length=120)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Your order is empty.")
        seen = set()
        for line in value:
            key = (line["product"], line.get("variant"))
            if key in seen:
                raise serializers.ValidationError(
                    "The same product and option appears twice — combine them into one line."
                )
            seen.add(key)
        return value


class ProductOrderStatusSerializer(serializers.ModelSerializer):
    """What an admin may change on an order after it was placed.

    Deliberately three fields and no more. The lines, the prices and the
    address are what the customer agreed to and are never editable here — a
    wrong address is a cancellation and a new order, not a quiet rewrite of
    the record. `shipping_amount` is settable because postage is the one
    number that genuinely is not known at checkout (the storefront says so),
    and the view recomputes `total` from it rather than trusting a sent total.
    """

    class Meta:
        model = ProductOrder
        fields = ["status", "admin_notes", "shipping_amount"]

    def validate_shipping_amount(self, value):
        if value is not None and value < Decimal("0"):
            raise serializers.ValidationError("Shipping cannot be negative.")
        return value

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        # One source of truth for what is owed: the lines, plus postage.
        instance.total = instance.subtotal + instance.shipping_amount
        instance.save(update_fields=["total", "updated_at"])
        return instance
