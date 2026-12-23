from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from common.models import Status
from common.ordering import get_next_order
from common.pagination import Pagination
from common.response import error_response, success_response
from users.permissions import IsAdmin

from .exceptions import ProductOrderError
from .models import Product, ProductCategory, ProductImage, ProductOrder, ProductVariant
from .serializers import (
    AdminProductSerializer,
    ProductCategorySerializer,
    ProductCategoryWriteSerializer,
    CustomerProductOrderSerializer,
    ProductImageSerializer,
    ProductImageWriteSerializer,
    ProductOrderCreateSerializer,
    ProductOrderSerializer,
    ProductOrderStatusSerializer,
    ProductVariantSerializer,
    ProductVariantWriteSerializer,
    ProductWriteSerializer,
    PublicProductDetailSerializer,
    PublicProductListSerializer,
)
from .services import catalog_queryset, create_order

# Only the orderings the store actually offers. Anything else falls back to
# name, so a stale link can never silently reorder the grid into something the
# dropdown is not showing. Price sorts read `base_price` rather than the
# computed `price_from`, because a property cannot be sorted in the database —
# and `base_price` is the floor for a product whose variants only ever add to
# it, which is what the catalog carries.
PRODUCT_ORDERING = {
    "name": ("name", "id"),
    "-name": ("-name", "id"),
    "price": ("base_price", "name", "id"),
    "-price": ("-base_price", "name", "id"),
    "newest": ("-created_at", "id"),
}


def _apply_catalog_filters(queryset, params):
    """The filters the store rail and search box send. Shared by list + facets."""
    search = params.get("search")
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(description__icontains=search)
        )

    category = params.get("category")
    if category:
        # By slug, which is what the rail and every shared link carry. An
        # unrecognised one matches nothing rather than being ignored, so a
        # link to a category since deleted can never read as "no filter" and
        # quietly show the whole shop.
        queryset = queryset.filter(category__slug=category)

    # There is deliberately no "in stock only" filter. `track_inventory` is
    # off for a made-to-order catalog, so for almost every listing the answer
    # would be "yes" and the control would be a switch that does nothing; and
    # because availability is a property walking the variants rather than a
    # column, a half-right SQL approximation of it would hide listings that
    # are perfectly buyable. The card says when something is sold out instead.

    return queryset


class PublicProductListView(generics.ListAPIView):
    """The store grid — published products only, no auth required."""

    serializer_class = PublicProductListSerializer
    permission_classes = [AllowAny]
    pagination_class = Pagination

    def get_queryset(self):
        params = self.request.query_params
        queryset = _apply_catalog_filters(catalog_queryset(), params)
        ordering = PRODUCT_ORDERING.get(params.get("sort"), PRODUCT_ORDERING["name"])
        # Featured listings sit above the rest *within* whatever sort was
        # chosen, rather than replacing it — the shelf is a promotion, not a
        # different ordering the reader did not ask for.
        return queryset.order_by("-is_featured", *ordering)

    def list(self, request, *args, **kwargs):
        products = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(products)
        serializer = self.get_serializer(page, many=True)
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Products fetched successfully")


class PublicProductDetailView(generics.RetrieveAPIView):
    serializer_class = PublicProductDetailSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        return catalog_queryset()

    def retrieve(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object())
        return success_response(serializer.data, message="Product fetched successfully")


class PublicProductFiltersView(APIView):
    """The store's left rail: the categories the catalog actually carries.

    Built the same way `courses.PublicCourseFiltersView` builds its level rail
    — only the sections that actually hold a published product — so a rail
    entry never leads to an empty grid. `value` is the slug, which is what the
    list endpoint filters on and what a shared link carries.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        published = Product.objects.filter(status=Status.PUBLISHED)
        categories = (
            ProductCategory.objects.annotate(
                count=Count("products", filter=Q(products__status=Status.PUBLISHED))
            )
            .filter(count__gt=0)
            .order_by("order", "name")
        )
        return success_response(
            {
                "categories": [
                    {"value": row.slug, "label": row.name, "count": row.count}
                    for row in categories
                ],
                "total": published.count(),
            },
            message="Product filters fetched successfully",
        )


class PublicRelatedProductsView(generics.ListAPIView):
    """"You might also like" under a product page.

    Same category first, then anything else, never the product being looked
    at. A fixed six, because the row it fills is a row.
    """

    serializer_class = PublicProductListSerializer
    permission_classes = [AllowAny]
    pagination_class = None
    LIMIT = 6

    def get_queryset(self):
        slug = self.kwargs["slug"]
        base = catalog_queryset().exclude(slug=slug)
        product = Product.objects.filter(slug=slug).first()
        if product is None:
            return base.order_by("-is_featured", "name")[: self.LIMIT]

        same = list(base.filter(category=product.category).order_by("-is_featured", "name")[: self.LIMIT])
        if len(same) >= self.LIMIT:
            return same
        fillers = (
            base.exclude(category=product.category)
            .exclude(id__in=[item.id for item in same])
            .order_by("-is_featured", "name")[: self.LIMIT - len(same)]
        )
        return same + list(fillers)

    def list(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return success_response(serializer.data, message="Related products fetched successfully")


def category_queryset():
    """Shop sections with the two counts every category screen prints."""
    return ProductCategory.objects.annotate(
        product_count=Count("products", distinct=True),
        published_product_count=Count(
            "products",
            filter=Q(products__status=Status.PUBLISHED),
            distinct=True,
        ),
    ).order_by("order", "name")


class PublicProductCategoryListView(generics.ListAPIView):
    """Every shop section, whether or not it currently holds anything.

    Deliberately not the same list as `PublicProductFiltersView` builds: the
    rail hides a section with nothing published in it, because a rail entry
    leading to an empty grid is a dead end, while this is the plain catalog of
    sections — what the admin form's dropdown offers, and what an admin needs
    to see to know a section exists before they have put anything in it.
    """

    serializer_class = ProductCategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return category_queryset()

    def list(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return success_response(serializer.data, message="Categories fetched successfully")


class AdminProductCategoryListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdmin]
    pagination_class = None

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ProductCategoryWriteSerializer
        return ProductCategorySerializer

    def get_queryset(self):
        return category_queryset()

    def list(self, request, *args, **kwargs):
        serializer = ProductCategorySerializer(
            self.get_queryset(), many=True, context={"request": request}
        )
        return success_response(serializer.data, message="Categories fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return success_response(
            ProductCategorySerializer(category, context={"request": request}).data,
            message="Category created successfully",
            status_code=201,
        )


class AdminProductCategoryDetailView(generics.GenericAPIView):
    permission_classes = [IsAdmin]
    http_method_names = ["patch", "delete", "head", "options"]

    def get_object(self):
        return ProductCategory.objects.filter(pk=self.kwargs["pk"]).first()

    def patch(self, request, *args, **kwargs):
        category = self.get_object()
        if category is None:
            return error_response(message="Category does not exist.", status_code=404)
        serializer = ProductCategoryWriteSerializer(
            category, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return success_response(
            ProductCategorySerializer(category, context={"request": request}).data,
            message="Category updated successfully",
        )

    def delete(self, request, *args, **kwargs):
        """Refuses while the category still holds products.

        `Product.category` is PROTECT, so Django would raise anyway and
        `common.exceptions` would turn it into a 409 — this answers first so
        the message names the count and tells the admin what to do about it,
        rather than describing the database's objection.
        """
        category = self.get_object()
        if category is None:
            return error_response(message="Category does not exist.", status_code=404)

        count = category.products.count()
        if count:
            return error_response(
                message=(
                    f"“{category.name}” still holds {count} "
                    f"product{'' if count == 1 else 's'}. Move them to another "
                    "category first, then delete this one."
                ),
                status_code=409,
            )

        category.delete()
        return success_response({}, message="Category deleted successfully")


class AdminProductCategoryOrderView(APIView):
    """Reorders the rail: `[{"category_id": 4, "order": 1}, ...]`.

    Staged through a temporary offset range, the convention every other
    reorderable resource here follows — there is no unique index on `order` to
    collide with, but copying the established pattern is what keeps the next
    reorderable resource from being written the wrong way round.
    """

    permission_classes = [IsAdmin]

    def patch(self, request, *args, **kwargs):
        entries = request.data if isinstance(request.data, list) else request.data.get("order", [])
        if not isinstance(entries, list) or not entries:
            return error_response(message="Send the new order as a list of categories.")

        categories = {row.id: row for row in ProductCategory.objects.all()}
        staged = []
        for entry in entries:
            category = categories.get(entry.get("category_id"))
            if category is None:
                return error_response(message="One of those categories does not exist.")
            try:
                order = int(entry.get("order"))
            except (TypeError, ValueError):
                return error_response(message="Each entry needs a numeric order.")
            staged.append((category, order))

        offset = len(categories) + 1000
        for index, (category, _) in enumerate(staged):
            category.order = offset + index
            category.save(update_fields=["order", "updated_at"])
        for category, order in staged:
            category.order = order
            category.save(update_fields=["order", "updated_at"])

        return success_response(
            ProductCategorySerializer(
                category_queryset(),
                many=True,
                context={"request": request},
            ).data,
            message="Categories reordered successfully",
        )


# --- Checkout ---------------------------------------------------------------


class ProductOrderCreateView(APIView):
    """Place an order.

    AllowAny on purpose: merch is sold to anybody who can give an address, and
    requiring an account to buy a mug would turn a sale into a signup. A
    signed-in buyer's order is still attached to them, so it shows up under
    "My orders".
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ProductOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = create_order(user=request.user, data=serializer.validated_data)
        except ProductOrderError as error:
            return error_response(message=str(error), status_code=409)
        return success_response(
            CustomerProductOrderSerializer(order, context={"request": request}).data,
            message="Order placed successfully",
            status_code=201,
        )


class MyProductOrdersView(generics.ListAPIView):
    serializer_class = CustomerProductOrderSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = Pagination

    def get_queryset(self):
        return ProductOrder.objects.filter(customer=self.request.user).prefetch_related(
            # `items__product__images` as well as `items`: each line now shows
            # its listing's card photograph, and without this that is one
            # query per line (see ProductOrderItemSerializer.get_image_url).
            "items__product__images"
        )

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        serializer = self.get_serializer(page, many=True)
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Orders fetched successfully")


# --- Admin ------------------------------------------------------------------


class AdminProductListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdmin]
    pagination_class = Pagination

    def get_serializer_class(self):
        return ProductWriteSerializer if self.request.method == "POST" else AdminProductSerializer

    def get_queryset(self):
        queryset = Product.objects.select_related("category").prefetch_related(
            "images", "variants"
        ).annotate(
            # Coalesced, because a product nobody has ordered aggregates to
            # NULL and the column is read as a number by the admin table.
            units_sold=Coalesce(
                Sum(
                    "order_items__quantity",
                    filter=~Q(order_items__order__status=ProductOrder.OrderStatus.CANCELLED),
                ),
                0,
            )
        )
        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"].upper())
        if params.get("category"):
            queryset = queryset.filter(category__slug=params["category"])
        if params.get("search"):
            queryset = queryset.filter(
                Q(name__icontains=params["search"]) | Q(slug__icontains=params["search"])
            )
        # Annotating drops Meta.ordering, which leaves pagination free to
        # return the same row on two pages — order explicitly.
        return queryset.order_by("name", "id")

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        serializer = AdminProductSerializer(page, many=True, context={"request": request})
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Products fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return success_response(
            AdminProductSerializer(product, context={"request": request}).data,
            message="Product created successfully",
            status_code=201,
        )


class AdminProductDetailView(generics.GenericAPIView):
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_object(self):
        return (
            Product.objects.select_related("category")
            .prefetch_related("images", "variants")
            .filter(pk=self.kwargs["pk"])
            .first()
        )

    def get(self, request, *args, **kwargs):
        product = self.get_object()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)
        return success_response(
            AdminProductSerializer(product, context={"request": request}).data,
            message="Product fetched successfully",
        )

    def patch(self, request, *args, **kwargs):
        product = self.get_object()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)
        serializer = ProductWriteSerializer(
            product, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        product = serializer.save()
        return success_response(
            AdminProductSerializer(product, context={"request": request}).data,
            message="Product updated successfully",
        )

    def delete(self, request, *args, **kwargs):
        """Archives rather than deletes once the product has been ordered.

        `ProductOrderItem.product` is PROTECT: an order line names the product
        it was bought from, and a real delete would either fail or take the
        order history with it. A product nobody has bought is a genuine
        mistake and is really deleted.
        """
        product = self.get_object()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)

        if product.order_items.exists():
            product.status = Status.ARCHIVED
            product.save(update_fields=["status", "updated_at"])
            return success_response(
                AdminProductSerializer(product, context={"request": request}).data,
                message="Product archived — it has already been ordered.",
            )

        product.delete()
        return success_response({}, message="Product deleted successfully")


class AdminProductImagesView(APIView):
    """Add photographs to a product's gallery, or reorder it."""

    permission_classes = [IsAdmin]

    def _product(self):
        return Product.objects.filter(pk=self.kwargs["pk"]).first()

    def post(self, request, *args, **kwargs):
        product = self._product()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)

        # `images` (several) or `image` (one) — the form sends whichever it has.
        files = request.FILES.getlist("images") or request.FILES.getlist("image")
        if not files:
            return error_response(message="Choose at least one image to upload.")

        created = []
        for image in files:
            created.append(
                ProductImage.objects.create(
                    product=product,
                    image=image,
                    alt_text=request.data.get("alt_text", ""),
                    order=get_next_order(product.images.all()),
                )
            )
        return success_response(
            ProductImageSerializer(created, many=True, context={"request": request}).data,
            message="Images uploaded successfully",
            status_code=201,
        )

    def patch(self, request, *args, **kwargs):
        """Reorder the gallery: `[{"image_id": 4, "order": 1}, ...]`.

        Written through a temporary offset range, the convention every other
        reorderable resource here follows — the gallery has no unique index on
        (product, order), but writing the final values in a loop still means a
        half-applied reorder if one row fails, and copying the established
        pattern keeps the next reorderable resource from being written the
        wrong way round.
        """
        product = self._product()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)

        entries = request.data if isinstance(request.data, list) else request.data.get("order", [])
        if not isinstance(entries, list) or not entries:
            return error_response(message="Send the new order as a list of images.")

        images = {image.id: image for image in product.images.all()}
        staged = []
        for entry in entries:
            image = images.get(entry.get("image_id"))
            if image is None:
                return error_response(
                    message="One of those images does not belong to this product."
                )
            try:
                order = int(entry.get("order"))
            except (TypeError, ValueError):
                return error_response(message="Each entry needs a numeric order.")
            staged.append((image, order))

        offset = len(images) + 1000
        for index, (image, _) in enumerate(staged):
            image.order = offset + index
            image.save(update_fields=["order", "updated_at"])
        for image, order in staged:
            image.order = order
            image.save(update_fields=["order", "updated_at"])

        return success_response(
            ProductImageSerializer(
                product.images.all(), many=True, context={"request": request}
            ).data,
            message="Gallery reordered successfully",
        )


class AdminProductImageDetailView(generics.GenericAPIView):
    permission_classes = [IsAdmin]
    http_method_names = ["patch", "delete", "head", "options"]

    def get_object(self):
        return ProductImage.objects.filter(pk=self.kwargs["pk"]).first()

    def patch(self, request, *args, **kwargs):
        image = self.get_object()
        if image is None:
            return error_response(message="Image does not exist.", status_code=404)
        serializer = ProductImageWriteSerializer(image, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        image = serializer.save()
        return success_response(
            ProductImageSerializer(image, context={"request": request}).data,
            message="Image updated successfully",
        )

    def delete(self, request, *args, **kwargs):
        image = self.get_object()
        if image is None:
            return error_response(message="Image does not exist.", status_code=404)
        product = image.product
        if product.status == Status.PUBLISHED and product.images.count() <= 1:
            # Same rule the write serializer enforces on publish: a published
            # listing is never left as a blank card.
            return error_response(
                message="A published product needs at least one photograph. "
                "Upload a replacement first, or move the product back to draft."
            )
        image.delete()
        return success_response({}, message="Image deleted successfully")


class AdminProductVariantsView(APIView):
    permission_classes = [IsAdmin]

    def _product(self):
        return Product.objects.filter(pk=self.kwargs["pk"]).first()

    def get(self, request, *args, **kwargs):
        product = self._product()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)
        return success_response(
            ProductVariantSerializer(product.variants.all(), many=True).data,
            message="Variants fetched successfully",
        )

    def post(self, request, *args, **kwargs):
        product = self._product()
        if product is None:
            return error_response(message="Product does not exist.", status_code=404)
        serializer = ProductVariantWriteSerializer(
            data=request.data, context={"product": product}
        )
        serializer.is_valid(raise_exception=True)
        variant = serializer.save(
            product=product, order=get_next_order(product.variants.all())
        )
        return success_response(
            ProductVariantSerializer(variant).data,
            message="Variant added successfully",
            status_code=201,
        )


class AdminProductVariantDetailView(generics.GenericAPIView):
    permission_classes = [IsAdmin]
    http_method_names = ["patch", "delete", "head", "options"]

    def get_object(self):
        return ProductVariant.objects.select_related("product").filter(pk=self.kwargs["pk"]).first()

    def patch(self, request, *args, **kwargs):
        variant = self.get_object()
        if variant is None:
            return error_response(message="Variant does not exist.", status_code=404)
        serializer = ProductVariantWriteSerializer(
            variant, data=request.data, partial=True, context={"product": variant.product}
        )
        serializer.is_valid(raise_exception=True)
        variant = serializer.save()
        return success_response(
            ProductVariantSerializer(variant).data, message="Variant updated successfully"
        )

    def delete(self, request, *args, **kwargs):
        """Deactivates rather than deletes once the variant has been ordered.

        Same reason the product itself is archived: `ProductOrderItem.variant`
        is PROTECT, because the line that says "Black / M" has to keep meaning
        the thing that was posted.
        """
        variant = self.get_object()
        if variant is None:
            return error_response(message="Variant does not exist.", status_code=404)

        if variant.order_items.exists():
            variant.is_active = False
            variant.save(update_fields=["is_active", "updated_at"])
            return success_response(
                ProductVariantSerializer(variant).data,
                message="Variant deactivated — it has already been ordered.",
            )

        variant.delete()
        return success_response({}, message="Variant deleted successfully")


class AdminProductOrderListView(generics.ListAPIView):
    serializer_class = ProductOrderSerializer
    permission_classes = [IsAdmin]
    pagination_class = Pagination

    def get_queryset(self):
        queryset = ProductOrder.objects.prefetch_related(
            "items__product__images"
        ).select_related("customer")
        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"].upper())
        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(reference__icontains=search)
                | Q(full_name__icontains=search)
                | Q(email__icontains=search)
                | Q(items__product_name__icontains=search)
            ).distinct()
        return queryset

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        serializer = self.get_serializer(page, many=True)
        paginated = self.paginator.get_paginated_response(serializer.data).data
        return success_response(paginated, message="Orders fetched successfully")


class AdminProductOrderDetailView(generics.GenericAPIView):
    permission_classes = [IsAdmin]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return (
            ProductOrder.objects.prefetch_related("items__product__images")
            .select_related("customer")
            .filter(pk=self.kwargs["pk"])
            .first()
        )

    def get(self, request, *args, **kwargs):
        order = self.get_object()
        if order is None:
            return error_response(message="Order does not exist.", status_code=404)
        return success_response(
            ProductOrderSerializer(order, context={"request": request}).data,
            message="Order fetched successfully",
        )

    def patch(self, request, *args, **kwargs):
        order = self.get_object()
        if order is None:
            return error_response(message="Order does not exist.", status_code=404)
        serializer = ProductOrderStatusSerializer(order, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return success_response(
            ProductOrderSerializer(order, context={"request": request}).data,
            message="Order updated successfully",
        )


class AdminProductStatsView(APIView):
    """The four numbers over the admin Products table."""

    permission_classes = [IsAdmin]

    def get(self, request):
        orders = ProductOrder.objects.exclude(status=ProductOrder.OrderStatus.CANCELLED)
        counts = Product.objects.aggregate(
            total=Count("id"),
            published=Count("id", filter=Q(status=Status.PUBLISHED)),
            draft=Count("id", filter=Q(status=Status.DRAFT)),
        )
        return success_response(
            {
                "total_products": counts["total"],
                "published_products": counts["published"],
                "draft_products": counts["draft"],
                "total_orders": orders.count(),
                "pending_orders": orders.filter(
                    status=ProductOrder.OrderStatus.PENDING
                ).count(),
                "revenue": orders.aggregate(total=Sum("total"))["total"] or 0,
            },
            message="Product stats fetched successfully",
        )
