from django.urls import path

from .views import (
    MembershipCancelView,
    MembershipCatalogView,
    MembershipCheckoutView,
    MyMembershipView,
)

urlpatterns = [
    path("plans/", MembershipCatalogView.as_view(), name="membership-plans"),
    path("me/", MyMembershipView.as_view(), name="membership-me"),
    path("checkout/", MembershipCheckoutView.as_view(), name="membership-checkout"),
    path("cancel/", MembershipCancelView.as_view(), name="membership-cancel"),
]
