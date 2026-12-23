from django.urls import path

from .views import (
    AdminPaymentDetailView,
    AdminPaymentListView,
    AdminPaymentRetryView,
    AdminPaymentStatsView,
    MyPaymentsView,
    PaymentCheckoutView,
    PaymentDetailView,
    StripeWebhookView,
)

urlpatterns = [
    path("checkout/", PaymentCheckoutView.as_view(), name="payment-checkout"),
    # The caller's own purchase history. Above `<str:reference>/` for
    # readability; "my" could be read as a reference, so the order here is
    # what keeps it from being.
    path("my/", MyPaymentsView.as_view(), name="payment-my-list"),
    # Stripe's callback. Declared above the `<str:reference>/` route for
    # readability; "webhook" could be read as a reference, so the order here
    # is what keeps it from being.
    path("webhook/stripe/", StripeWebhookView.as_view(), name="payment-stripe-webhook"),
    path("admin/", AdminPaymentListView.as_view(), name="payment-admin-list"),
    path("admin/stats/", AdminPaymentStatsView.as_view(), name="payment-admin-stats"),
    path("admin/<int:pk>/", AdminPaymentDetailView.as_view(), name="payment-admin-detail"),
    path(
        "admin/<int:pk>/fulfil/",
        AdminPaymentRetryView.as_view(),
        name="payment-admin-retry",
    ),
    path("<str:reference>/", PaymentDetailView.as_view(), name="payment-detail"),
]
