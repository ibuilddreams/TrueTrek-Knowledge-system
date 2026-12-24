"""What a payment has to get right.

Stripe itself is stubbed throughout — the one thing these cannot prove is that
Stripe's API behaves as documented, and the one thing they must prove is that
*this* app only ever grants something after being told the money arrived, and
grants it exactly once however many times it is told.
"""

from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from enrollments.models import Enrollment
from memberships.models import Membership
from pathways.models import Pathway, PathwayCourse, PathwayEnrollment
from products.models import Product, ProductCategory, ProductOrder, ProductOrderItem

from ..models import Payment, PaymentItem
from ..quotes import QuoteError, quote_courses, quote_pathways, quote_pricing_bundle
from ..serializers import retry_checkout_body

UserModel = get_user_model()

STRIPE_SETTINGS = {
    "STRIPE_SECRET_KEY": "sk_test_dummy",
    "STRIPE_PUBLISHABLE_KEY": "pk_test_dummy",
    "STRIPE_WEBHOOK_SECRET": "whsec_dummy",
    "STRIPE_CURRENCY": "usd",
    # Pinned, because `settings.FRONTEND_URL` is read out of `backend/.env`
    # (`load_dotenv(override=True)` runs for the test suite too) and the
    # return URLs below are asserted character for character. Left to the
    # environment, these fail on any machine whose `DEV_FRONTEND_URL` is not
    # the default — a developer serving the site to a phone or a second
    # laptop over the LAN, say. The same override `class_sessions`'
    # recording tests already use.
    "FRONTEND_URL": "http://localhost:3000",
}


class FakeSession(dict):
    """Just enough of a Stripe object: attribute access over a dict."""

    def __getattr__(self, item):
        try:
            return self[item]
        except KeyError as exc:  # pragma: no cover
            raise AttributeError(item) from exc


def paid_session(reference, *, amount_total, session_id="cs_test_123"):
    return FakeSession(
        {
            "id": session_id,
            "status": "complete",
            "payment_status": "paid",
            "amount_total": amount_total,
            "currency": "usd",
            "metadata": {"payment_reference": reference},
            "client_reference_id": reference,
            "customer_details": {"email": "buyer@example.com", "name": "A Buyer"},
            "payment_intent": {
                "id": "pi_test_123",
                "latest_charge": {
                    "receipt_url": "https://pay.stripe.com/receipts/test",
                    "payment_method_details": {"card": {"brand": "visa", "last4": "4242"}},
                },
            },
        }
    )


@override_settings(**STRIPE_SETTINGS)
class PaymentCheckoutTests(APITestCase):
    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        category = Category.objects.create(name="Cat")
        self.course = Course.objects.create(
            title="Buyable",
            code="PAY-001",
            category=category,
            status=Status.PUBLISHED,
            amount=Decimal("49.00"),
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        self.url = reverse("payment-checkout")
        self.client.force_authenticate(self.student)

    def _start(self, payload):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "client_secret": "cs_test_123_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            response = self.client.post(self.url, payload, format="json")
        return response

    def test_starting_a_checkout_records_what_is_owed_and_grants_nothing(self):
        response = self._start({"kind": "COURSE", "course_ids": [self.course.id]})

        self.assertEqual(response.status_code, 201, response.data)
        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.assertEqual(payment.amount, Decimal("49.00"))
        self.assertEqual(payment.payload["course_ids"], [self.course.id])
        self.assertEqual(payment.items.count(), 1)
        # Nothing is granted before the money arrives. This is the assertion
        # the whole app hangs on.
        self.assertFalse(Enrollment.objects.filter(student=self.student).exists())

    def test_the_response_carries_the_stripe_page_to_send_the_buyer_to(self):
        """The browser is handed Stripe's own hosted URL for this one
        session. It is read off the session rather than built here, because
        the path and its fragment are Stripe's to choose."""
        response = self._start({"kind": "COURSE", "course_ids": [self.course.id]})

        data = response.data["data"]
        self.assertEqual(
            data["redirect_url"], "https://checkout.stripe.com/c/pay/cs_test_123"
        )
        self.assertFalse(data["already_settled"])
        # The server's own figures travel with it, so nothing a buyer is
        # shown has to be rebuilt from whatever was on screen.
        self.assertEqual(data["amount"], "49.00")
        self.assertEqual(data["items"], [
            {
                "label": "Buyable",
                "quantity": 1,
                "line_total": "49.00",
                "reference_type": "course",
                "image_url": None,
                "reference_slug": self.course.slug,
            }
        ])
        self.assertEqual(data["kind"], "COURSE")

    def test_the_session_is_hosted_and_carries_both_ways_back(self):
        """Stripe's hosted page needs somewhere to send a buyer who paid and
        somewhere to send one who pressed its back arrow. Both are our return
        page, which asks this server what happened rather than believing the
        URL it was reached by."""
        with patch("payments.stripe_gateway.stripe.checkout.Session.create") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "client_secret": "cs_test_123_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )

        sent = create.call_args.kwargs
        self.assertNotIn("ui_mode", sent)
        self.assertNotIn("return_url", sent)
        self.assertTrue(
            sent["success_url"].startswith("http://localhost:3000/checkout/complete?ref=")
        )
        self.assertIn("&session_id={CHECKOUT_SESSION_ID}", sent["success_url"])
        self.assertTrue(sent["cancel_url"].endswith("&cancelled=1"))

    def test_the_buyer_is_only_ever_offered_the_one_currency(self):
        """Stripe's Adaptive Pricing is on by default and offered a buyer in
        Pakistan "PKR 71,530.38" before "$249.00". Every figure this product
        quotes is in dollars, so a checkout that converted the last of them
        would be the one screen disagreeing with all the others."""
        with patch("payments.stripe_gateway.stripe.checkout.Session.create") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "client_secret": "cs_test_123_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )

        sent = create.call_args.kwargs
        self.assertEqual(sent["adaptive_pricing"], {"enabled": False})
        self.assertEqual(
            sent["line_items"][0]["price_data"]["currency"], "usd"
        )

    @override_settings(STRIPE_PAYMENT_METHOD_CONFIGURATION="")
    def test_only_card_is_offered_so_the_form_opens(self):
        """Stripe collapses into an accordion of closed options once there is
        more than one, and this account has eight enabled — so a buyer who
        wants to pay by card had to pick "Card" before a field appeared.
        `link` is not listed either, because on the hosted page it brings
        "Bank" and "Klarna" rows of its own and closes the form again."""
        with patch("payments.stripe_gateway.stripe.checkout.Session.create") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "client_secret": "cs_test_123_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )

        self.assertEqual(create.call_args.kwargs["payment_method_types"], ["card"])

    @override_settings(STRIPE_PAYMENT_METHODS=[], STRIPE_PAYMENT_METHOD_CONFIGURATION="")
    def test_an_empty_list_hands_the_choice_back_to_the_dashboard(self):
        with patch("payments.stripe_gateway.stripe.checkout.Session.create") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "client_secret": "cs_test_123_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )

        self.assertNotIn("payment_method_types", create.call_args.kwargs)
        self.assertNotIn("payment_method_configuration", create.call_args.kwargs)

    @override_settings(STRIPE_PAYMENT_METHOD_CONFIGURATION="pmc_test_123")
    def test_a_configuration_replaces_the_list_entirely(self):
        """`payment_method_types=['card']` was not enough: Stripe's hosted
        page still offered Bank and Klarna beside Card, because both ride on
        Link, which is on at the account level and is not a member of that
        list. A configuration is the only thing that switches those off — and
        the two are mutually exclusive at Stripe, so sending both is an
        error rather than a belt and braces."""
        with patch("payments.stripe_gateway.stripe.checkout.Session.create") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )

        sent = create.call_args.kwargs
        self.assertEqual(sent["payment_method_configuration"], "pmc_test_123")
        self.assertNotIn("payment_method_types", sent)

    def test_the_browser_never_names_a_price(self):
        """A price in the request body is ignored, not honoured."""
        response = self._start(
            {"kind": "COURSE", "course_ids": [self.course.id], "amount": "0.01"}
        )
        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        self.assertEqual(payment.amount, Decimal("49.00"))

    def test_a_teacher_cannot_buy_a_course(self):
        self.client.force_authenticate(self.teacher)
        response = self.client.post(
            self.url, {"kind": "COURSE", "course_ids": [self.course.id]}, format="json"
        )
        self.assertEqual(response.status_code, 403, response.data)

    def test_a_guest_cannot_buy_a_course(self):
        self.client.force_authenticate(None)
        response = self.client.post(
            self.url, {"kind": "COURSE", "course_ids": [self.course.id]}, format="json"
        )
        self.assertEqual(response.status_code, 403, response.data)

    def test_an_unpublished_course_is_refused_before_any_session_is_opened(self):
        self.course.status = Status.DRAFT
        self.course.save(update_fields=["status"])
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            response = self.client.post(
                self.url, {"kind": "COURSE", "course_ids": [self.course.id]}, format="json"
            )
        self.assertEqual(response.status_code, 400, response.data)
        create.assert_not_called()

    def test_a_course_already_owned_is_refused_rather_than_charged_for(self):
        Enrollment.objects.create(
            student=self.student, course=self.course, teacher=self.teacher
        )
        response = self.client.post(
            self.url, {"kind": "COURSE", "course_ids": [self.course.id]}, format="json"
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("already", response.data["message"].lower())

    def test_a_missing_field_reads_as_a_form_error(self):
        response = self.client.post(self.url, {"kind": "COURSE"}, format="json")
        self.assertEqual(response.status_code, 400, response.data)


@override_settings(**STRIPE_SETTINGS)
class FulfilmentTests(APITestCase):
    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        category = Category.objects.create(name="Cat")
        self.course = Course.objects.create(
            title="Buyable",
            code="PAY-010",
            category=category,
            status=Status.PUBLISHED,
            amount=Decimal("49.00"),
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        self.client.force_authenticate(self.student)

    def _pending_course_payment(self):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_123", "client_secret": "cs_test_123_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_123"}
            )
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )
        return Payment.objects.get(reference=response.data["data"]["reference"])

    def test_confirming_a_paid_session_enrols_the_student(self):
        payment = self._pending_course_payment()

        with patch("payments.stripe_gateway.retrieve_session") as retrieve:
            retrieve.return_value = paid_session(payment.reference, amount_total=4900)
            response = self.client.post(
                reverse("payment-detail", args=[payment.reference]), format="json"
            )

        self.assertEqual(response.status_code, 200, response.data)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertIsNotNone(payment.fulfilled_at)
        self.assertEqual(payment.amount_received, Decimal("49.00"))
        self.assertEqual(payment.card_last4, "4242")
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_the_webhook_and_the_return_page_cannot_both_enrol(self):
        """The two triggers race by design; only one may do the work."""
        payment = self._pending_course_payment()
        session = paid_session(payment.reference, amount_total=4900)

        from ..services import handle_webhook_event

        handle_webhook_event({"type": "checkout.session.completed", "data": {"object": session}})
        with patch("payments.stripe_gateway.retrieve_session") as retrieve:
            retrieve.return_value = session
            self.client.post(reverse("payment-detail", args=[payment.reference]), format="json")
        # And a replayed webhook, days later.
        handle_webhook_event({"type": "checkout.session.completed", "data": {"object": session}})

        self.assertEqual(
            Enrollment.objects.filter(student=self.student, course=self.course).count(), 1
        )

    def test_a_payment_that_was_not_a_card_still_says_how_it_was_paid(self):
        """Stripe Checkout offers Link, Cash App and a bank debit, and none of
        them carries a `card` object — which is how the first real payment
        taken here was made."""
        payment = self._pending_course_payment()
        session = paid_session(payment.reference, amount_total=4900)
        session["payment_intent"]["latest_charge"]["payment_method_details"] = {
            "type": "link",
            "link": {},
        }

        from ..services import handle_webhook_event

        handle_webhook_event(
            {"type": "checkout.session.completed", "data": {"object": session}}
        )

        payment.refresh_from_db()
        self.assertEqual(payment.card_brand, "Link")
        self.assertEqual(payment.card_last4, "")
        self.assertIsNotNone(payment.fulfilled_at)

    def test_a_webhook_without_an_expanded_charge_is_filled_in(self):
        """A webhook's session is never expanded, so the receipt and the card
        tail would otherwise be missing on every payment whose buyer never
        came back to the return page."""
        payment = self._pending_course_payment()
        bare = FakeSession(
            {
                "id": "cs_test_123",
                "status": "complete",
                "payment_status": "paid",
                "amount_total": 4900,
                "metadata": {"payment_reference": payment.reference},
                # A bare id, which is what Stripe actually sends.
                "payment_intent": "pi_test_123",
            }
        )

        from ..services import handle_webhook_event

        with patch("payments.stripe_gateway.retrieve_session") as retrieve:
            retrieve.return_value = paid_session(payment.reference, amount_total=4900)
            handle_webhook_event(
                {"type": "checkout.session.completed", "data": {"object": bare}}
            )
            retrieve.assert_called_once_with("cs_test_123")

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertEqual(payment.card_last4, "4242")
        self.assertTrue(payment.receipt_url)
        self.assertIsNotNone(payment.fulfilled_at)

    def test_an_unreachable_stripe_still_grants_what_was_bought(self):
        """Expanding is best-effort; granting is not."""
        payment = self._pending_course_payment()
        bare = FakeSession(
            {
                "id": "cs_test_123",
                "status": "complete",
                "payment_status": "paid",
                "amount_total": 4900,
                "metadata": {"payment_reference": payment.reference},
                "payment_intent": "pi_test_123",
            }
        )

        from .. import stripe_gateway
        from ..services import handle_webhook_event

        with patch("payments.stripe_gateway.retrieve_session") as retrieve:
            retrieve.side_effect = stripe_gateway.PaymentGatewayError("down")
            handle_webhook_event(
                {"type": "checkout.session.completed", "data": {"object": bare}}
            )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertIsNotNone(payment.fulfilled_at)
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_an_expired_session_cancels_rather_than_failing(self):
        payment = self._pending_course_payment()
        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.expired",
                "data": {
                    "object": FakeSession(
                        {
                            "id": "cs_test_123",
                            "status": "expired",
                            "payment_status": "unpaid",
                            "metadata": {"payment_reference": payment.reference},
                        }
                    )
                },
            }
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.CANCELLED)
        self.assertFalse(Enrollment.objects.filter(student=self.student).exists())

    def test_a_refund_moves_the_status_and_takes_nothing_back(self):
        payment = self._pending_course_payment()
        from ..services import handle_webhook_event

        session = paid_session(payment.reference, amount_total=4900)
        handle_webhook_event({"type": "checkout.session.completed", "data": {"object": session}})
        handle_webhook_event(
            {
                "type": "charge.refunded",
                "data": {
                    "object": FakeSession(
                        {"payment_intent": "pi_test_123", "refunded": True}
                    )
                },
            }
        )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.REFUNDED)
        # Revoking access is a decision with a person on the other end of it.
        self.assertTrue(Enrollment.objects.filter(student=self.student).exists())

    def test_a_partial_refund_does_not_claim_the_whole_payment_went_back(self):
        payment = self._pending_course_payment()
        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.completed",
                "data": {"object": paid_session(payment.reference, amount_total=4900)},
            }
        )
        handle_webhook_event(
            {
                "type": "charge.refunded",
                "data": {
                    "object": FakeSession(
                        {
                            "payment_intent": "pi_test_123",
                            "refunded": False,
                            "amount": 4900,
                            "amount_refunded": 1000,
                        }
                    )
                },
            }
        )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)

    def test_a_late_webhook_cannot_walk_a_refund_backwards(self):
        payment = self._pending_course_payment()
        payment.status = Payment.Status.REFUNDED
        payment.save(update_fields=["status"])

        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.completed",
                "data": {"object": paid_session(payment.reference, amount_total=4900)},
            }
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.REFUNDED)

    def test_paid_and_undeliverable_is_recorded_rather_than_swallowed(self):
        payment = self._pending_course_payment()
        # The course goes away while the buyer is typing their card number.
        self.course.status = Status.DRAFT
        self.course.save(update_fields=["status"])

        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.completed",
                "data": {"object": paid_session(payment.reference, amount_total=4900)},
            }
        )

        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertIsNone(payment.fulfilled_at)
        self.assertTrue(payment.fulfillment_error)
        self.assertTrue(payment.needs_attention)

    def test_an_admin_can_retry_a_failed_fulfilment(self):
        payment = self._pending_course_payment()
        self.course.status = Status.DRAFT
        self.course.save(update_fields=["status"])
        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.completed",
                "data": {"object": paid_session(payment.reference, amount_total=4900)},
            }
        )

        self.course.status = Status.PUBLISHED
        self.course.save(update_fields=["status"])
        admin = UserModel.objects.create_user(
            username="admin", email="admin@example.com", password="pw-123456", role="ADMIN"
        )
        self.client.force_authenticate(admin)
        response = self.client.post(reverse("payment-admin-retry", args=[payment.pk]))

        self.assertEqual(response.status_code, 200, response.data)
        payment.refresh_from_db()
        self.assertIsNotNone(payment.fulfilled_at)
        self.assertEqual(payment.fulfillment_error, "")
        self.assertTrue(Enrollment.objects.filter(student=self.student).exists())


@override_settings(**STRIPE_SETTINGS)
class ZeroTotalTests(APITestCase):
    """Nothing to pay is a real outcome; Stripe cannot open a session for it."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        category = Category.objects.create(name="Cat")
        self.course = Course.objects.create(
            title="Free one",
            code="PAY-020",
            category=category,
            status=Status.PUBLISHED,
            amount=Decimal("0.00"),
        )
        CourseInstructor.objects.create(course=self.course, instructor=teacher)
        self.client.force_authenticate(self.student)

    def test_a_free_course_is_granted_without_a_stripe_session(self):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "COURSE", "course_ids": [self.course.id]},
                format="json",
            )

        self.assertEqual(response.status_code, 201, response.data)
        create.assert_not_called()
        data = response.data["data"]
        self.assertTrue(data["already_settled"])
        # No card form for a buyer who owes nothing: the browser is sent
        # straight to the receipt rather than to Stripe.
        self.assertNotIn("checkout.stripe.com", data["redirect_url"])
        self.assertTrue(data["redirect_url"].startswith("http://localhost:3000/checkout/complete?ref="))
        self.assertNotIn("{CHECKOUT_SESSION_ID}", data["redirect_url"])
        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertIsNotNone(payment.fulfilled_at)
        self.assertTrue(Enrollment.objects.filter(student=self.student).exists())


@override_settings(**STRIPE_SETTINGS)
class PathwayAndMembershipTests(APITestCase):
    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        category = Category.objects.create(name="Cat")
        course = Course.objects.create(
            title="Inside",
            code="PAY-030",
            category=category,
            status=Status.PUBLISHED,
            amount=Decimal("20.00"),
        )
        CourseInstructor.objects.create(course=course, instructor=teacher)
        self.pathway = Pathway.objects.create(
            name="A Pathway", status=Status.PUBLISHED, base_price=Decimal("199.00")
        )
        PathwayCourse.objects.create(pathway=self.pathway, course=course, order=1)
        self.client.force_authenticate(self.student)

    def _pay(self, payload, amount_minor):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_x", "client_secret": "cs_test_x_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_x"}
            )
            response = self.client.post(reverse("payment-checkout"), payload, format="json")
        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.completed",
                "data": {"object": paid_session(payment.reference, amount_total=amount_minor)},
            }
        )
        payment.refresh_from_db()
        return payment

    def test_a_pathway_is_unlocked_only_after_payment(self):
        payment = self._pay(
            {"kind": "PATHWAY", "pathway_ids": [self.pathway.id]}, 19900
        )
        self.assertEqual(payment.amount, Decimal("199.00"))
        self.assertIsNotNone(payment.fulfilled_at)
        self.assertTrue(
            PathwayEnrollment.objects.filter(user=self.student, pathway=self.pathway).exists()
        )

    def test_a_membership_period_is_granted_only_after_payment(self):
        payment = self._pay(
            {"kind": "MEMBERSHIP", "plan": "PERSONAL", "interval": "MONTHLY"}, 5900
        )
        self.assertEqual(payment.amount, Decimal("59.00"))
        membership = Membership.objects.get(user=self.student)
        self.assertEqual(membership.plan, Membership.Plan.PERSONAL)
        self.assertTrue(membership.is_current)

    def test_an_unknown_plan_is_refused(self):
        response = self.client.post(
            reverse("payment-checkout"),
            {"kind": "MEMBERSHIP", "plan": "PLATINUM", "interval": "MONTHLY"},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def _core_pathways(self):
        pathways = []
        for name, slug, price in (
            ("The Coaching Pathway", "the-coaching-pathway", "99.00"),
            ("The Cool Nerds Pathway", "the-cool-nerds-pathway", "99.00"),
            ("The Entrepreneur Pathway", "the-entrepreneur-pathway", "99.00"),
        ):
            pathways.append(
                Pathway.objects.create(
                    name=name,
                    slug=slug,
                    status=Status.PUBLISHED,
                    base_price=Decimal(price),
                )
            )
        return pathways

    def test_a_core_bundle_is_charged_the_bundle_price(self):
        pathways = self._core_pathways()
        unnamed = Pathway.objects.create(
            name="Parent Pathway",
            slug="the-parent-pathway",
            status=Status.PUBLISHED,
            base_price=Decimal("199.00"),
        )
        payment = self._pay({"kind": "PATHWAY", "bundle": "core"}, 19900)
        self.assertEqual(payment.amount, Decimal("199.00"))
        self.assertEqual(payment.payload.get("bundle"), "core")
        paid = list(
            PathwayEnrollment.objects.filter(
                user=self.student, pathway__in=pathways
            ).values_list("price_paid", flat=True)
        )
        self.assertEqual(len(paid), 3)
        self.assertEqual(sum(paid, Decimal("0.00")), Decimal("199.00"))
        self.assertFalse(
            PathwayEnrollment.objects.filter(user=self.student, pathway=unnamed).exists()
        )

    def test_naming_pathways_and_a_bundle_together_is_refused(self):
        pathways = self._core_pathways()
        response = self.client.post(
            reverse("payment-checkout"),
            {
                "kind": "PATHWAY",
                "bundle": "core",
                "pathway_ids": [pathway.id for pathway in pathways],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_a_bundle_retry_sends_the_bundle_alone(self):
        self._core_pathways()
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {
                    "id": "cs_test_c",
                    "client_secret": "cs_test_c_secret",
                    "url": "https://checkout.stripe.com/c/pay/cs_test_c",
                }
            )
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "PATHWAY", "bundle": "core"},
                format="json",
            )
        self.assertEqual(response.status_code, 201, response.data)
        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        self.assertEqual(
            retry_checkout_body(payment),
            {"kind": "PATHWAY", "bundle": "core"},
        )

    def test_flagship_opens_every_published_catalog_pathway(self):
        self._core_pathways()
        extra = Pathway.objects.create(
            name="The Parent Pathway",
            slug="the-parent-pathway",
            status=Status.PUBLISHED,
            base_price=Decimal("80.00"),
        )
        quote = quote_pricing_bundle(self.student, "flagship")
        self.assertEqual(quote.subtotal, Decimal("549.00"))
        self.assertIn(extra.id, quote.payload["pathway_ids"])


@override_settings(**STRIPE_SETTINGS)
class StoreOrderPaymentTests(APITestCase):
    """Merchandise is the one kind a visitor with no account can buy."""

    def setUp(self):
        # Not one of the six the products migration already creates —
        # `ProductCategory.name` is unique.
        category = ProductCategory.objects.create(name="Payments test goods")
        self.product = Product.objects.create(
            name="Tee", category=category, status=Status.PUBLISHED, base_price=Decimal("25.00")
        )
        self.order = ProductOrder.objects.create(
            full_name="A Buyer",
            email="guest@example.com",
            address_line1="1 Road",
            city="Atlanta",
            postal_code="30301",
            country="United States",
            subtotal=Decimal("25.00"),
            total=Decimal("25.00"),
        )
        ProductOrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name="Tee",
            unit_price=Decimal("25.00"),
            quantity=1,
            line_total=Decimal("25.00"),
        )

    def test_a_guest_can_pay_for_an_order_and_it_is_marked_paid(self):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_o", "client_secret": "cs_test_o_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_o"}
            )
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "PRODUCT_ORDER", "order_id": self.order.id},
                format="json",
            )
        self.assertEqual(response.status_code, 201, response.data)

        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        self.assertEqual(payment.amount, Decimal("25.00"))
        self.assertIsNone(payment.user_id)

        from ..services import handle_webhook_event

        handle_webhook_event(
            {
                "type": "checkout.session.completed",
                "data": {"object": paid_session(payment.reference, amount_total=2500)},
            }
        )
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, ProductOrder.OrderStatus.PAID)

    def test_a_guest_can_read_their_own_payment_back_by_reference(self):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_o", "client_secret": "cs_test_o_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_o"}
            )
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "PRODUCT_ORDER", "order_id": self.order.id},
                format="json",
            )
        reference = response.data["data"]["reference"]
        read = self.client.get(reverse("payment-detail", args=[reference]))
        self.assertEqual(read.status_code, 200, read.data)
        self.assertEqual(read.data["data"]["reference"], reference)
        # Stripe handles are an admin's business, not a buyer's.
        self.assertNotIn("stripe_session_id", read.data["data"])

    def test_an_order_that_is_already_paid_cannot_be_paid_again(self):
        self.order.status = ProductOrder.OrderStatus.PAID
        self.order.save(update_fields=["status"])
        response = self.client.post(
            reverse("payment-checkout"),
            {"kind": "PRODUCT_ORDER", "order_id": self.order.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_another_students_order_is_not_payable(self):
        owner = UserModel.objects.create_user(
            username="owner", email="owner@example.com", password="pw-123456", role="STUDENT"
        )
        other = UserModel.objects.create_user(
            username="other", email="other@example.com", password="pw-123456", role="STUDENT"
        )
        self.order.customer = owner
        self.order.save(update_fields=["customer"])
        self.client.force_authenticate(other)
        response = self.client.post(
            reverse("payment-checkout"),
            {"kind": "PRODUCT_ORDER", "order_id": self.order.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)


@override_settings(**STRIPE_SETTINGS)
class PaymentVisibilityTests(APITestCase):
    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.other = UserModel.objects.create_user(
            username="other", email="other@example.com", password="pw-123456", role="STUDENT"
        )
        self.payment = Payment.objects.create(
            kind=Payment.Kind.COURSE,
            user=self.student,
            amount=Decimal("10.00"),
            description="A course",
        )

    def test_a_signed_in_buyers_payment_is_fenced_to_them(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(reverse("payment-detail", args=[self.payment.reference]))
        self.assertEqual(response.status_code, 404)

    def test_a_guest_cannot_read_a_signed_in_buyers_payment(self):
        response = self.client.get(reverse("payment-detail", args=[self.payment.reference]))
        self.assertEqual(response.status_code, 404)

    def test_the_owner_can(self):
        self.client.force_authenticate(self.student)
        response = self.client.get(reverse("payment-detail", args=[self.payment.reference]))
        self.assertEqual(response.status_code, 200, response.data)

    def test_the_admin_ledger_is_admin_only(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(reverse("payment-admin-list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("payment-admin-stats")).status_code, 403)


@override_settings(**STRIPE_SETTINGS)
class RetryingACheckoutTests(APITestCase):
    """What the return page offers somebody whose payment did not complete.

    A buyer who pressed Back on Stripe's page has decided nothing except that
    they are not on the card form any more, so "Try again" has to put them
    back on it. It used to link to the portal — the right door *after* a
    purchase and a dead end before one — because the payment carried nothing
    the screen could restart it from. It carries `retry` now.
    """

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.teacher = UserModel.objects.create_user(
            username="t1", email="t1@example.com", password="pw-123456", role="TEACHER"
        )
        category = Category.objects.create(name="Cat")
        self.course = Course.objects.create(
            title="Buyable",
            code="RET-001",
            category=category,
            status=Status.PUBLISHED,
            amount=Decimal("49.00"),
        )
        CourseInstructor.objects.create(course=self.course, instructor=self.teacher)
        self.client.force_authenticate(self.student)

    def _payment(self, **kwargs):
        defaults = {
            "kind": Payment.Kind.COURSE,
            "user": self.student,
            "amount": Decimal("49.00"),
            "description": "Buyable",
            "payload": {"course_ids": [self.course.id], "referral_code": None},
        }
        defaults.update(kwargs)
        return Payment.objects.create(**defaults)

    def _read(self, payment):
        response = self.client.get(reverse("payment-detail", args=[payment.reference]))
        self.assertEqual(response.status_code, 200, response.data)
        return response.data["data"]

    def test_a_cancelled_payment_says_how_to_start_over(self):
        payment = self._payment(status=Payment.Status.CANCELLED)
        self.assertEqual(
            self._read(payment)["retry"],
            {"kind": "COURSE", "course_ids": [self.course.id]},
        )

    def test_a_session_the_buyer_backed_out_of_is_retryable_while_still_pending(self):
        """Pressing Back at Stripe leaves the session open there for hours,
        so the row is still PENDING while the buyer is standing in front of a
        page telling them the payment was cancelled. That is the exact case
        this field exists for."""
        payment = self._payment(status=Payment.Status.PENDING)
        self.assertIsNotNone(self._read(payment)["retry"])

    def test_an_unused_code_is_left_out_rather_than_sent_as_null(self):
        """`quotes.py` stores one as null and `CheckoutSerializer` would
        refuse that, so a retry that passed the payload straight through
        would be refused as a form error."""
        payment = self._payment(status=Payment.Status.FAILED)
        self.assertNotIn("referral_code", self._read(payment)["retry"])

    def test_a_code_that_was_used_travels_with_the_retry(self):
        payment = self._payment(
            status=Payment.Status.CANCELLED,
            payload={"course_ids": [self.course.id], "referral_code": "FRIEND5"},
        )
        self.assertEqual(self._read(payment)["retry"]["referral_code"], "FRIEND5")

    def test_a_paid_payment_is_never_offered_a_retry(self):
        """There is nothing to retry and a second charge is the worst
        possible outcome of a mis-read status."""
        payment = self._payment(
            status=Payment.Status.PAID, amount_received=Decimal("49.00")
        )
        self.assertIsNone(self._read(payment)["retry"])

    def test_a_refunded_payment_is_never_offered_a_retry(self):
        payment = self._payment(status=Payment.Status.REFUNDED)
        self.assertIsNone(self._read(payment)["retry"])

    def test_a_payload_missing_what_the_checkout_needs_offers_no_button(self):
        """Better no button than one the server answers with a form error."""
        payment = self._payment(status=Payment.Status.CANCELLED, payload={})
        self.assertIsNone(self._read(payment)["retry"])

    def test_the_retry_body_is_one_the_checkout_endpoint_accepts(self):
        """The whole point: what this hands the screen is a request that
        opens a fresh Stripe session. Re-quoted against the live catalog, so
        a new reference comes back rather than the dead one."""
        payment = self._payment(status=Payment.Status.CANCELLED)
        retry = self._read(payment)["retry"]

        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_retry", "url": "https://checkout.stripe.com/c/pay/cs_test_retry"}
            )
            response = self.client.post(reverse("payment-checkout"), retry, format="json")

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertEqual(data["redirect_url"], "https://checkout.stripe.com/c/pay/cs_test_retry")
        self.assertNotEqual(data["reference"], payment.reference)

    def test_a_store_order_retries_on_the_order_rather_than_its_reference(self):
        """`order_reference` is on the payload for the receipt's sake and is
        not something a checkout is started from."""
        category = ProductCategory.objects.create(name="Goods")
        product = Product.objects.create(
            name="Tee", category=category, status=Status.PUBLISHED, base_price=Decimal("25.00")
        )
        order = ProductOrder.objects.create(
            customer=self.student,
            full_name="A Buyer",
            email="buyer@example.com",
            subtotal=Decimal("25.00"),
            total=Decimal("25.00"),
        )
        ProductOrderItem.objects.create(
            order=order,
            product=product,
            product_name="Tee",
            unit_price=Decimal("25.00"),
            quantity=1,
            line_total=Decimal("25.00"),
        )
        payment = self._payment(
            kind=Payment.Kind.PRODUCT_ORDER,
            status=Payment.Status.CANCELLED,
            amount=Decimal("25.00"),
            description=f"Store order {order.reference}",
            payload={"order_id": order.id, "order_reference": order.reference},
        )

        retry = self._read(payment)["retry"]
        self.assertEqual(retry, {"kind": "PRODUCT_ORDER", "order_id": order.id})


def stripe_signature(payload, secret, timestamp=None):
    """A real Stripe signature header, so the verified path is exercised too.

    The timestamp is `now` rather than a fixture, because Stripe's own
    verification refuses anything more than five minutes old — a pinned
    constant would pass for a day and fail forever after.
    """
    import hashlib
    import hmac
    import time

    timestamp = int(time.time()) if timestamp is None else timestamp
    signed = f"{timestamp}.{payload.decode()}".encode()
    digest = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


@override_settings(**STRIPE_SETTINGS)
class MyPurchasesTests(APITestCase):
    """The student portal's Purchases screen."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.other = UserModel.objects.create_user(
            username="other", email="other@example.com", password="pw-123456", role="STUDENT"
        )
        self.url = reverse("payment-my-list")

    def _payment(self, user, **extra):
        return Payment.objects.create(
            kind=extra.pop("kind", Payment.Kind.COURSE),
            user=user,
            amount=Decimal("49.00"),
            description=extra.pop("description", "A course"),
            **extra,
        )

    def test_it_lists_only_the_callers_own_purchases(self):
        mine = self._payment(self.student, status=Payment.Status.PAID)
        self._payment(self.other, status=Payment.Status.PAID, description="Not mine")

        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200, response.data)
        references = [row["reference"] for row in response.data["data"]["results"]]
        self.assertEqual(references, [mine.reference])

    def test_a_declined_card_is_not_a_purchase(self):
        """A history that listed abandoned baskets would be a log, not a history."""
        self._payment(self.student, status=Payment.Status.PAID, description="Bought")
        self._payment(self.student, status=Payment.Status.FAILED, description="Declined")
        self._payment(self.student, status=Payment.Status.CANCELLED, description="Backed out")
        # Still in flight, and therefore still worth showing.
        self._payment(self.student, status=Payment.Status.PENDING, description="Paying")

        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        descriptions = {row["description"] for row in response.data["data"]["results"]}
        self.assertEqual(descriptions, {"Bought", "Paying"})

    def test_a_merch_purchase_carries_the_parcel_it_paid_for(self):
        category = ProductCategory.objects.create(name="Purchases test goods")
        product = Product.objects.create(
            name="Cap", category=category, status=Status.PUBLISHED, base_price=Decimal("30.00")
        )
        order = ProductOrder.objects.create(
            customer=self.student,
            full_name="A Buyer",
            email="buyer@example.com",
            address_line1="1 Road",
            city="Atlanta",
            postal_code="30301",
            country="United States",
            subtotal=Decimal("30.00"),
            total=Decimal("30.00"),
            status=ProductOrder.OrderStatus.SHIPPED,
        )
        ProductOrderItem.objects.create(
            order=order,
            product=product,
            product_name="Cap",
            unit_price=Decimal("30.00"),
            quantity=1,
            line_total=Decimal("30.00"),
        )
        self._payment(
            self.student,
            kind=Payment.Kind.PRODUCT_ORDER,
            status=Payment.Status.PAID,
            description=f"Store order {order.reference}",
            payload={"order_id": order.id, "order_reference": order.reference},
        )

        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        row = response.data["data"]["results"][0]
        # Read live, not off the payment's own snapshot: that still says PAID.
        self.assertEqual(row["order"]["status"], ProductOrder.OrderStatus.SHIPPED)
        self.assertEqual(row["order"]["reference"], order.reference)
        self.assertEqual(row["order"]["item_count"], 1)

    def test_one_query_serves_a_whole_page_of_merch_purchases(self):
        """`payload` holds a raw id in a JSONField, so there is no FK to
        `select_related` and a serializer looking each one up would make a
        page of ten purchases ten extra queries."""
        category = ProductCategory.objects.create(name="Query count goods")
        product = Product.objects.create(
            name="Tee", category=category, status=Status.PUBLISHED, base_price=Decimal("20.00")
        )
        for _ in range(3):
            order = ProductOrder.objects.create(
                customer=self.student,
                full_name="A Buyer",
                email="buyer@example.com",
                address_line1="1 Road",
                city="Atlanta",
                postal_code="30301",
                country="United States",
                subtotal=Decimal("20.00"),
                total=Decimal("20.00"),
            )
            ProductOrderItem.objects.create(
                order=order,
                product=product,
                product_name="Tee",
                unit_price=Decimal("20.00"),
                quantity=1,
                line_total=Decimal("20.00"),
            )
            self._payment(
                self.student,
                kind=Payment.Kind.PRODUCT_ORDER,
                status=Payment.Status.PAID,
                description=f"Store order {order.reference}",
                payload={"order_id": order.id, "order_reference": order.reference},
            )

        self.client.force_authenticate(self.student)
        with self.assertNumQueries(5):
            response = self.client.get(self.url)

        self.assertEqual(len(response.data["data"]["results"]), 3)
        self.assertTrue(all(row["order"] for row in response.data["data"]["results"]))

    def test_a_merch_line_carries_the_product_photograph(self):
        """The store grid's own card photograph, so a buyer recognises the row
        from the page they bought it on."""
        from django.core.files.uploadedfile import SimpleUploadedFile

        from products.models import ProductImage

        category = ProductCategory.objects.create(name="Photograph test goods")
        product = Product.objects.create(
            name="Hoodie", category=category, status=Status.PUBLISHED, base_price=Decimal("60.00")
        )
        # Two images: the lowest `order` is the card's, and it is the one a
        # line has to show.
        ProductImage.objects.create(
            product=product,
            order=1,
            image=SimpleUploadedFile("second.jpg", b"second", content_type="image/jpeg"),
        )
        ProductImage.objects.create(
            product=product,
            order=0,
            image=SimpleUploadedFile("card.jpg", b"card", content_type="image/jpeg"),
        )
        payment = self._payment(
            self.student, kind=Payment.Kind.PRODUCT_ORDER, status=Payment.Status.PAID
        )
        PaymentItem.objects.create(
            payment=payment,
            label="Hoodie",
            reference_type="product",
            reference_id=product.id,
            unit_amount=Decimal("60.00"),
            line_total=Decimal("60.00"),
        )

        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        line = response.data["data"]["results"][0]["items"][0]
        self.assertIn("card", line["image_url"])
        self.assertTrue(line["image_url"].startswith("http"))
        self.assertEqual(line["reference_slug"], product.slug)

    def test_a_pathway_line_carries_its_slug_for_the_browser_to_match(self):
        """A pathway has no image column — its artwork is a file the frontend
        ships, keyed by slug."""
        pathway = Pathway.objects.create(
            name="A Pathway", status=Status.PUBLISHED, base_price=Decimal("99.00")
        )
        payment = self._payment(
            self.student, kind=Payment.Kind.PATHWAY, status=Payment.Status.PAID
        )
        PaymentItem.objects.create(
            payment=payment,
            label=pathway.name,
            reference_type="pathway",
            reference_id=pathway.id,
            unit_amount=Decimal("99.00"),
            line_total=Decimal("99.00"),
        )

        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        line = response.data["data"]["results"][0]["items"][0]
        self.assertEqual(line["reference_slug"], pathway.slug)
        self.assertIsNone(line["image_url"])

    def test_a_line_whose_product_is_gone_simply_has_no_picture(self):
        payment = self._payment(
            self.student, kind=Payment.Kind.PRODUCT_ORDER, status=Payment.Status.PAID
        )
        PaymentItem.objects.create(
            payment=payment,
            label="Something withdrawn",
            reference_type="product",
            reference_id=999999,
            unit_amount=Decimal("5.00"),
            line_total=Decimal("5.00"),
        )

        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        line = response.data["data"]["results"][0]["items"][0]
        self.assertIsNone(line["image_url"])
        self.assertEqual(line["label"], "Something withdrawn")

    def test_a_course_purchase_carries_no_order(self):
        self._payment(self.student, status=Payment.Status.PAID)
        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)
        self.assertIsNone(response.data["data"]["results"][0]["order"])

    def test_stripe_handles_never_reach_a_students_screen(self):
        self._payment(
            self.student,
            status=Payment.Status.PAID,
            stripe_session_id="cs_test_secret",
            stripe_payment_intent_id="pi_test_secret",
        )
        self.client.force_authenticate(self.student)
        response = self.client.get(self.url)

        row = response.data["data"]["results"][0]
        self.assertNotIn("stripe_session_id", row)
        self.assertNotIn("stripe_payment_intent_id", row)
        self.assertNotIn("payload", row)

    def test_a_guest_gets_nothing(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)


@override_settings(**STRIPE_SETTINGS)
class GuestCheckoutCsrfTests(APITestCase):
    """A stray Django admin session must not break the guest checkout.

    `apiClient` sends `credentials: "include"`, so a developer signed into
    /admin/ has their `sessionid` travel with every SPA request. With the
    project's default `SessionAuthentication` left on these two AllowAny
    writes, DRF authenticates the request as that admin and then enforces CSRF
    on it — which the SPA cannot satisfy from another origin with no CSRF
    token. It is the trap `users/tests/test_signup.py::PublicAuthCsrfTests`
    pins for signup; `payments.views.BUYER_AUTHENTICATION_CLASSES` is the
    narrower fix, because these two still have to know who the buyer is.
    """

    def setUp(self):
        # The default test client sets `_dont_enforce_csrf_checks`, which is
        # exactly the check being regressed — so this one must not.
        self.client = APIClient(enforce_csrf_checks=True)
        admin = UserModel.objects.create_user(
            username="siteadmin",
            email="siteadmin@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.ADMIN,
            is_verified=True,
        )
        # Django's own session cookie, as /admin/ would have left it.
        self.client.force_login(admin)

        category = ProductCategory.objects.create(name="Csrf test goods")
        product = Product.objects.create(
            name="Mug", category=category, status=Status.PUBLISHED, base_price=Decimal("15.00")
        )
        self.order = ProductOrder.objects.create(
            full_name="A Buyer",
            email="guest@example.com",
            address_line1="1 Road",
            city="Atlanta",
            postal_code="30301",
            country="United States",
            subtotal=Decimal("15.00"),
            total=Decimal("15.00"),
        )
        ProductOrderItem.objects.create(
            order=self.order,
            product=product,
            product_name="Mug",
            unit_price=Decimal("15.00"),
            quantity=1,
            line_total=Decimal("15.00"),
        )

    def test_checkout_works_while_a_django_admin_session_cookie_is_present(self):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_c", "client_secret": "cs_test_c_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_c"}
            )
            response = self.client.post(
                reverse("payment-checkout"),
                {"kind": "PRODUCT_ORDER", "order_id": self.order.id},
                format="json",
                HTTP_ORIGIN="http://localhost:3000",
            )

        self.assertEqual(response.status_code, 201, response.data)
        payment = Payment.objects.get(reference=response.data["data"]["reference"])
        # The session cookie must not make the admin the buyer, either.
        self.assertIsNone(payment.user_id)
        # The order's own details are what the receipt is addressed to.
        self.assertEqual(payment.email, "guest@example.com")
        self.assertEqual(payment.customer_name, "A Buyer")

    def test_confirming_works_while_a_django_admin_session_cookie_is_present(self):
        with patch("payments.stripe_gateway.create_checkout_session") as create:
            create.return_value = FakeSession(
                {"id": "cs_test_c", "client_secret": "cs_test_c_secret", "url": "https://checkout.stripe.com/c/pay/cs_test_c"}
            )
            started = self.client.post(
                reverse("payment-checkout"),
                {"kind": "PRODUCT_ORDER", "order_id": self.order.id},
                format="json",
                HTTP_ORIGIN="http://localhost:3000",
            )
        reference = started.data["data"]["reference"]

        with patch("payments.stripe_gateway.retrieve_session") as retrieve:
            retrieve.return_value = paid_session(reference, amount_total=1500)
            response = self.client.post(
                reverse("payment-detail", args=[reference]),
                format="json",
                HTTP_ORIGIN="http://localhost:3000",
            )

        self.assertEqual(response.status_code, 200, response.data)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, ProductOrder.OrderStatus.PAID)


@override_settings(**STRIPE_SETTINGS)
class WebhookSecurityTests(APITestCase):
    def test_a_correctly_signed_webhook_is_accepted(self):
        """Proves the raw body survives DRF — a parser that had read the
        stream would leave the signature unverifiable."""
        payload = b'{"id": "evt_1", "type": "payment_intent.created", "data": {"object": {}}}'
        response = self.client.post(
            reverse("payment-stripe-webhook"),
            data=payload,
            content_type="application/json",
            HTTP_STRIPE_SIGNATURE=stripe_signature(payload, "whsec_dummy"),
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["outcome"], "ignored")

    def test_a_tampered_body_is_refused(self):
        payload = b'{"id": "evt_1", "type": "payment_intent.created", "data": {"object": {}}}'
        header = stripe_signature(payload, "whsec_dummy")
        response = self.client.post(
            reverse("payment-stripe-webhook"),
            data=b'{"id": "evt_1", "type": "checkout.session.completed", "data": {"object": {}}}',
            content_type="application/json",
            HTTP_STRIPE_SIGNATURE=header,
        )
        self.assertEqual(response.status_code, 400)

    def test_an_unsigned_webhook_is_refused(self):
        response = self.client.post(
            reverse("payment-stripe-webhook"),
            data=b'{"type": "checkout.session.completed"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(STRIPE_WEBHOOK_SECRET="")
    def test_with_no_secret_configured_everything_is_refused(self):
        response = self.client.post(
            reverse("payment-stripe-webhook"),
            data=b'{"type": "checkout.session.completed"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)


@override_settings(**STRIPE_SETTINGS, PAYMENTS_ENFORCE_GATEWAY=True)
class LegacyCheckoutGateTests(APITestCase):
    """The pre-Stripe endpoints must not stay open beside a real gateway."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        self.client.force_authenticate(self.student)

    def test_the_three_granting_endpoints_refuse_with_402(self):
        for url, payload in (
            (reverse("enrollment-purchase"), {"course_ids": [1]}),
            (reverse("pathway-checkout"), {"pathway_ids": [1]}),
            (reverse("membership-checkout"), {"plan": "PERSONAL", "interval": "MONTHLY"}),
        ):
            response = self.client.post(url, payload, format="json")
            self.assertEqual(response.status_code, 402, f"{url}: {response.data}")

    @override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
    def test_a_deployment_without_the_gateway_keeps_working(self):
        response = self.client.post(
            reverse("enrollment-purchase"), {"course_ids": []}, format="json"
        )
        # Through the gate and on to the endpoint's own validation.
        self.assertEqual(response.status_code, 400, response.data)


class QuoteTests(APITestCase):
    """Pricing, without a gateway in sight."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer", email="buyer@example.com", password="pw-123456", role="STUDENT"
        )
        category = Category.objects.create(name="Cat")
        self.course = Course.objects.create(
            title="One",
            code="Q-001",
            category=category,
            status=Status.PUBLISHED,
            amount=Decimal("49.00"),
        )
        self.pathway = Pathway.objects.create(
            name="P", status=Status.PUBLISHED, base_price=Decimal("199.00")
        )
        PathwayCourse.objects.create(pathway=self.pathway, course=self.course, order=1)

    def test_account_credit_is_read_and_never_spent_at_quote_time(self):
        from marketing.models import AccountCredit
        from marketing.services import credit_balance

        AccountCredit.objects.create(
            user=self.student, amount=Decimal("50.00"), remaining=Decimal("50.00"), reason="TEST"
        )
        quote = quote_pathways(self.student, [self.pathway.id])

        self.assertEqual(quote.subtotal, Decimal("199.00"))
        self.assertEqual(quote.credit_applied, Decimal("50.00"))
        self.assertEqual(quote.total, Decimal("149.00"))
        # A quote that spent it would charge a buyer who then walked away.
        self.assertEqual(credit_balance(self.student), Decimal("50.00"))

    def test_a_course_with_no_published_row_is_refused(self):
        self.course.status = Status.DRAFT
        self.course.save(update_fields=["status"])
        with self.assertRaises(QuoteError):
            quote_courses(self.student, [self.course.id])
