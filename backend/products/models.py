"""The merchandise the Store sells.

Not to be confused with `courses` (the catalog the curriculum pages browse) or
with `rewards` (what a student spends points on): this is the branded merch —
tees, mugs, tumblers, bags — bought with money, by anybody, signed in or not.

Three shapes, and the split between them is the whole model:

* `Product` is the listing — one page, one name, one description, one price
  floor. It is what the store grid and the product page are about.
* `ProductVariant` is a thing you can actually put in a box: a colour, a size,
  or both. A product may have none at all (a one-size laptop sleeve), which is
  why `Product.base_price` exists and a variant's `price` is an *override*
  rather than the price — a catalog where every listing had to carry a variant
  row to have a price would make the simple case the awkward one.
* `ProductImage` is the gallery. Order is explicit rather than "whichever row
  came back first", because the first image is the card's photograph and an
  admin reordering the gallery is choosing it.

Stock is **opt in** (`Product.track_inventory`, default off). These are
print-on-demand goods: there is no warehouse behind them, so a store that
refused an order because a counter nobody maintains had reached zero would be
wrong far more often than right. An admin who does hold stock turns it on, and
from then on the count is enforced at checkout and decremented by it.
"""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.crypto import get_random_string
from django.utils.text import slugify

from common.models import BaseModel, Status


def build_unique_slug(model, value, *, instance=None, max_length=255):
    """A slug for `value` that no other row of `model` is already using.

    Collisions are real here in a way they are not for courses: a merch catalog
    carries "Build Your Legacy Tee" and "Build Your Legacy Tee" in two colours
    far more readily than a course catalog carries two courses of one title,
    and a store whose second listing silently failed to save would be a bug an
    admin could not diagnose from the form.
    """
    base = slugify(value) or "product"
    base = base[:max_length]
    candidate = base
    while True:
        queryset = model.objects.filter(slug=candidate)
        if instance is not None and instance.pk:
            queryset = queryset.exclude(pk=instance.pk)
        if not queryset.exists():
            return candidate
        suffix = f"-{get_random_string(6, 'abcdefghijklmnopqrstuvwxyz0123456789')}"
        candidate = f"{base[: max_length - len(suffix)]}{suffix}"


class ProductCategory(BaseModel):
    """A section of the shop, maintained by an admin.

    Deliberately **not** `courses.Category`, which the whole curriculum hangs
    off: these are merch sections ("Apparel", "Drinkware") and a shop that had
    to pick from the course catalog's subjects would be nonsense. The two are
    never joined and never shown in the same screen.

    A category is **deleted, never archived**. An "inactive" category would
    have to answer what happens to the products inside it — hide them from the
    shop, or leave them listed but unreachable from the rail — and both
    answers surprise somebody. Instead `Product.category` is PROTECT, so a
    category holding products refuses to be deleted and says so; emptying it
    first is the one unambiguous way to retire one.
    """

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True, default="")
    # What order the store's rail and the admin dropdown list them in. The
    # shop reads top to bottom, so this is a merchandising decision rather
    # than alphabetical chance.
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "product category"
        verbose_name_plural = "product categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = build_unique_slug(
                ProductCategory, self.name, instance=self, max_length=140
            )
        super().save(*args, **kwargs)


class Product(BaseModel):
    """One listing in the store."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    description = models.TextField(blank=True, default="")
    # PROTECT: a category holding products cannot be deleted out from under
    # them — see ProductCategory's docstring.
    category = models.ForeignKey(
        ProductCategory, on_delete=models.PROTECT, related_name="products"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)

    # The price of the product when it has no variants, and the fallback for a
    # variant that doesn't override it. Every price the store prints resolves
    # through `price_from`/`price_to` rather than reading this directly.
    base_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    # The struck-through "was" price. Optional, and only honoured when it is
    # genuinely higher than what is being charged (see `has_discount`) — a
    # crossed-out number that is lower than the real one is a lie, not a badge.
    compare_at_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )

    # See the module docstring: off by default, because these are made to order.
    track_inventory = models.BooleanField(default=False)
    # Only consulted when `track_inventory` is on *and* the product has no
    # variants; otherwise the variants carry their own counts.
    stock_quantity = models.PositiveIntegerField(default=0)

    # Lifts a listing onto the store's "Featured" shelf. Ordinary listings sort
    # by name; featured ones sort above them within whatever sort is chosen.
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ["name", "id"]
        indexes = [models.Index(fields=["status", "category"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = build_unique_slug(Product, self.name, instance=self)
        super().save(*args, **kwargs)

    # --- Prices -----------------------------------------------------------
    #
    # A listing with variants shows a range ("from $19.24"), one without shows
    # a single number. Both questions are answered from the same two
    # properties so the card, the product page and the order never disagree.

    def _active_variant_prices(self):
        return [
            variant.unit_price
            for variant in self.variants.all()
            if variant.is_active
        ]

    @property
    def price_from(self):
        prices = self._active_variant_prices()
        return min(prices) if prices else self.base_price

    @property
    def price_to(self):
        prices = self._active_variant_prices()
        return max(prices) if prices else self.base_price

    @property
    def has_price_range(self):
        return self.price_from != self.price_to

    @property
    def has_discount(self):
        return (
            self.compare_at_price is not None
            and self.compare_at_price > self.price_from
        )

    # --- Availability -----------------------------------------------------

    @property
    def in_stock(self):
        if not self.track_inventory:
            return True
        variants = [variant for variant in self.variants.all() if variant.is_active]
        if variants:
            return any(variant.stock_quantity > 0 for variant in variants)
        return self.stock_quantity > 0

    @property
    def option_summary(self):
        """{"colors": n, "sizes": n} — what the card prints under the price.

        Counted over *active* variants only, so deactivating the last black
        tee stops the card advertising a colour nobody can buy.
        """
        colors, sizes = set(), set()
        for variant in self.variants.all():
            if not variant.is_active:
                continue
            if variant.color:
                colors.add(variant.color.strip().lower())
            if variant.size:
                sizes.add(variant.size.strip().lower())
        return {"colors": len(colors), "sizes": len(sizes)}


class ProductImage(BaseModel):
    """One photograph on a product's gallery. The lowest `order` is the card."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="product_images/")
    alt_text = models.CharField(max_length=255, blank=True, default="")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.product.name} — image {self.order}"


class ProductVariant(BaseModel):
    """A buyable combination of a product's options.

    `color` and `size` are free text rather than two more choice lists: a mug
    has neither, a tee has both, and a tumbler the client sells comes in
    "Stainless" — a vocabulary that belongs to the supplier, not to this app.
    """

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    color = models.CharField(max_length=80, blank=True, default="")
    size = models.CharField(max_length=80, blank=True, default="")
    sku = models.CharField(max_length=80, blank=True, default="")
    # NULL means "whatever the product costs" — see Product.base_price.
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "color", "size"], name="product_variant_unique_options"
            )
        ]

    def __str__(self):
        return f"{self.product.name} — {self.label}"

    @property
    def label(self):
        parts = [part for part in (self.color.strip(), self.size.strip()) if part]
        return " / ".join(parts) if parts else "Standard"

    @property
    def unit_price(self):
        return self.price if self.price is not None else self.product.base_price

    @property
    def in_stock(self):
        if not self.product.track_inventory:
            return True
        return self.stock_quantity > 0


def build_order_reference():
    """A short, human-readable order number.

    Spoken over the phone and typed into a search box, so the alphabet leaves
    out the characters people mistake for each other (O/0, I/1).
    """
    return f"CN-{get_random_string(8, 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789')}"


class ProductOrder(BaseModel):
    """One checkout.

    `customer` is nullable and SET_NULL on purpose, twice over: merch is sold
    to visitors who have no account at all, and an order placed by a student
    who later deletes their account is still a thing that was shipped to an
    address — the record of it must not vanish with the login. The name, email
    and address are therefore stored on the order rather than read back off the
    user, who may change either.
    """

    class OrderStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        PROCESSING = "PROCESSING", "Processing"
        SHIPPED = "SHIPPED", "Shipped"
        DELIVERED = "DELIVERED", "Delivered"
        CANCELLED = "CANCELLED", "Cancelled"

    reference = models.CharField(max_length=20, unique=True, default=build_order_reference)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="product_orders",
    )

    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True, default="")

    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=120)
    state = models.CharField(max_length=120, blank=True, default="")
    postal_code = models.CharField(max_length=40)
    country = models.CharField(max_length=120)

    notes = models.TextField(blank=True, default="")
    # The admin's own working notes — a courier reference, why it was
    # cancelled. Never shown to the customer.
    admin_notes = models.TextField(blank=True, default="")

    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    shipping_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))

    status = models.CharField(
        max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING
    )

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.reference} — {self.full_name}"

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())


class ProductOrderItem(BaseModel):
    """One line of an order.

    Everything printed on the line is **snapshotted** — the name, the variant
    label and the price as they were at checkout — because an admin renaming a
    product or changing its price must not rewrite what somebody was charged.
    The FKs are kept beside the snapshot (PROTECT, so a sold product cannot be
    deleted out from under its own order history) only so the admin can open
    the listing an order came from.
    """

    order = models.ForeignKey(ProductOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    variant = models.ForeignKey(
        ProductVariant,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="order_items",
    )

    product_name = models.CharField(max_length=255)
    variant_label = models.CharField(max_length=180, blank=True, default="")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.product_name} x{self.quantity}"
