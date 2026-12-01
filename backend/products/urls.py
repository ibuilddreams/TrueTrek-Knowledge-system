from django.urls import path

from .views import (
    AdminProductCategoryDetailView,
    AdminProductCategoryListCreateView,
    AdminProductCategoryOrderView,
    AdminProductDetailView,
    AdminProductImageDetailView,
    AdminProductImagesView,
    AdminProductListCreateView,
    AdminProductOrderDetailView,
    AdminProductOrderListView,
    AdminProductStatsView,
    AdminProductVariantDetailView,
    AdminProductVariantsView,
    MyProductOrdersView,
    ProductOrderCreateView,
    PublicProductCategoryListView,
    PublicProductDetailView,
    PublicProductFiltersView,
    PublicProductListView,
    PublicRelatedProductsView,
)

urlpatterns = [
    # Store — anonymous-safe browsing
    path("public/", PublicProductListView.as_view(), name="products-public-list"),
    path(
        "public/categories/",
        PublicProductCategoryListView.as_view(),
        name="products-public-categories",
    ),
    path("public/filters/", PublicProductFiltersView.as_view(), name="products-public-filters"),
    path("public/<slug:slug>/", PublicProductDetailView.as_view(), name="products-public-detail"),
    path(
        "public/<slug:slug>/related/",
        PublicRelatedProductsView.as_view(),
        name="products-public-related",
    ),

    # Checkout
    path("orders/", ProductOrderCreateView.as_view(), name="products-order-create"),
    path("orders/my/", MyProductOrdersView.as_view(), name="products-orders-my"),

    # Admin — orders. Declared above the `<int:pk>/` product routes only for
    # readability; "admin" and "orders" are not integers, so they could not be
    # shadowed by them in any case.
    path("admin/orders/", AdminProductOrderListView.as_view(), name="products-admin-orders"),
    path(
        "admin/orders/<int:pk>/",
        AdminProductOrderDetailView.as_view(),
        name="products-admin-order-detail",
    ),
    path("admin/stats/", AdminProductStatsView.as_view(), name="products-admin-stats"),

    # Admin — the shop's own categories. Declared above the `<int:pk>/`
    # product routes for readability; "categories" is not an integer, so it
    # could not be shadowed by them in any case.
    path(
        "categories/",
        AdminProductCategoryListCreateView.as_view(),
        name="products-categories",
    ),
    path(
        "categories/order/",
        AdminProductCategoryOrderView.as_view(),
        name="products-categories-order",
    ),
    path(
        "categories/<int:pk>/",
        AdminProductCategoryDetailView.as_view(),
        name="products-category-detail",
    ),

    # Admin — gallery and variants, addressed by their own id
    path("images/<int:pk>/", AdminProductImageDetailView.as_view(), name="products-image-detail"),
    path(
        "variants/<int:pk>/",
        AdminProductVariantDetailView.as_view(),
        name="products-variant-detail",
    ),

    # Admin — the catalog itself
    path("", AdminProductListCreateView.as_view(), name="products-admin-list-create"),
    path("<int:pk>/", AdminProductDetailView.as_view(), name="products-admin-detail"),
    path("<int:pk>/images/", AdminProductImagesView.as_view(), name="products-admin-images"),
    path("<int:pk>/variants/", AdminProductVariantsView.as_view(), name="products-admin-variants"),
]
