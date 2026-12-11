from django.urls import path

from .views import (
    AudienceListView,
    CustomPathwayDetailView,
    CustomPathwayListCreateView,
    MyPathwaysView,
    PathwayBundleRuleDetailView,
    PathwayBundleRuleListCreateView,
    PathwayCheckoutView,
    PathwayCourseAttachView,
    PathwayCourseDetachView,
    PathwayCourseOrderView,
    PathwayCourseTierView,
    PathwayDetailView,
    PathwayListCreateView,
    PathwayTierDetailView,
    PathwayTierListCreateView,
    PathwayTierOrderView,
    PublicPathwayDetailBySlugView,
    PublicPathwayDetailView,
    PublicPathwayListView,
)

urlpatterns = [
    path("audiences/", AudienceListView.as_view(), name="pathway-audiences"),
    path("public/", PublicPathwayListView.as_view(), name="pathway-public-list"),
    path("public/<int:pk>/", PublicPathwayDetailView.as_view(), name="pathway-public-detail"),
    path(
        "public/<slug:slug>/",
        PublicPathwayDetailBySlugView.as_view(),
        name="pathway-public-detail-by-slug",
    ),
    path("mine/", MyPathwaysView.as_view(), name="pathway-mine"),
    path("checkout/", PathwayCheckoutView.as_view(), name="pathway-checkout"),
    # Student-built bundles ("build your own pathway"). Owner-scoped and kept
    # apart from the admin pathway endpoints below on purpose.
    path("custom/", CustomPathwayListCreateView.as_view(), name="custom-pathway-list-create"),
    path("custom/<int:pk>/", CustomPathwayDetailView.as_view(), name="custom-pathway-detail"),
    path("bundle-rules/", PathwayBundleRuleListCreateView.as_view(), name="pathway-bundle-rule-list-create"),
    path("bundle-rules/<int:pk>/", PathwayBundleRuleDetailView.as_view(), name="pathway-bundle-rule-detail"),
    path("", PathwayListCreateView.as_view(), name="pathway-list-create"),
    path("<int:pk>/", PathwayDetailView.as_view(), name="pathway-detail"),
    path("<int:pathway_id>/courses/", PathwayCourseAttachView.as_view(), name="pathway-course-attach"),
    path(
        "<int:pathway_id>/courses/<int:course_id>/",
        PathwayCourseDetachView.as_view(),
        name="pathway-course-detach",
    ),
    path(
        "<int:pathway_id>/courses/order/",
        PathwayCourseOrderView.as_view(),
        name="pathway-course-order",
    ),
    # The bands inside a pathway (Pathway > Tier > Course). `tiers/` here is
    # always a pathway's own tiers; the `tiers` app's ladder is mounted at
    # /api/tiers/ and is a different thing entirely.
    path(
        "<int:pathway_id>/tiers/",
        PathwayTierListCreateView.as_view(),
        name="pathway-tier-list-create",
    ),
    path(
        "<int:pathway_id>/tiers/order/",
        PathwayTierOrderView.as_view(),
        name="pathway-tier-order",
    ),
    path(
        "<int:pathway_id>/tiers/<int:tier_id>/",
        PathwayTierDetailView.as_view(),
        name="pathway-tier-detail",
    ),
    path(
        "<int:pathway_id>/courses/<int:pathwaycourse_id>/tier/",
        PathwayCourseTierView.as_view(),
        name="pathway-course-tier",
    ),
]
