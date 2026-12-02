from django.urls import path

from .views import (
    AdminBrandKitDetailView,
    AdminBrandKitListView,
    BrandKitDetailView,
    BrandKitDocumentView,
    BrandKitListCreateView,
    BrandKitMatchesView,
    BrandKitQuestionsView,
    BrandKitShareView,
    BrandKitValidateView,
    LatestBrandKitView,
    LatestMediaKitReviewView,
    MediaKitReviewDetailView,
    MediaKitReviewListCreateView,
)

urlpatterns = [
    # Reviewing a media kit the student made themselves.
    path("reviews/", MediaKitReviewListCreateView.as_view(), name="media-kit-review-list-create"),
    path("reviews/latest/", LatestMediaKitReviewView.as_view(), name="media-kit-review-latest"),
    path("reviews/<int:pk>/", MediaKitReviewDetailView.as_view(), name="media-kit-review-detail"),
    # Building one from a questionnaire. `questions/` and `latest/` are named
    # segments, which `<int:pk>` below can never swallow.
    path("brand-kits/questions/", BrandKitQuestionsView.as_view(), name="brand-kit-questions"),
    path("brand-kits/latest/", LatestBrandKitView.as_view(), name="brand-kit-latest"),
    path("brand-kits/", BrandKitListCreateView.as_view(), name="brand-kit-list-create"),
    path("brand-kits/<int:pk>/", BrandKitDetailView.as_view(), name="brand-kit-detail"),
    path("brand-kits/<int:pk>/validate/", BrandKitValidateView.as_view(), name="brand-kit-validate"),
    path("brand-kits/<int:pk>/document/", BrandKitDocumentView.as_view(), name="brand-kit-document"),
    path("brand-kits/<int:pk>/matches/", BrandKitMatchesView.as_view(), name="brand-kit-matches"),
    path("brand-kits/<int:pk>/share/", BrandKitShareView.as_view(), name="brand-kit-share"),
    # Admin — the introductions queue.
    path("admin/brand-kits/", AdminBrandKitListView.as_view(), name="brand-kit-admin-list"),
    path(
        "admin/brand-kits/<int:pk>/",
        AdminBrandKitDetailView.as_view(),
        name="brand-kit-admin-detail",
    ),
]
