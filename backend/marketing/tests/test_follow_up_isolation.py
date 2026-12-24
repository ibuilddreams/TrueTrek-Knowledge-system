"""A follow-up may fail. It may never cost somebody what they paid for.

`after_pathway_checkout` and its two siblings run *inside* the transaction
that grants a purchase — `payments.services.fulfil_payment` calls the checkout
service, which calls one of these on its way out. What they do is the
lifecycle work around a sale (a cart marked recovered, a mentor add-on, a
sprint, an activation plan, a welcome mail), none of which is the thing the
buyer bought.

Left to raise, any of them takes the enrolment down with it: Stripe keeps the
money, the grant rolls back, and the payment is filed as a fulfilment failure
waiting on an admin — the most expensive possible outcome for a mentor add-on
that could not be written.
"""

from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from common.models import Status
from pathways.models import Pathway, PathwayEnrollment
from pathways.services import checkout_pathways

UserModel = get_user_model()


@override_settings(PAYMENTS_ENFORCE_GATEWAY=False)
class FollowUpCannotUndoAPurchaseTests(TestCase):
    """Driven through `checkout_pathways`, which is what fulfilment calls."""

    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.pathway = Pathway.objects.create(
            name="The Entrepreneur Pathway",
            slug="entrepreneur-pathway-test",
            description="Build something.",
            base_price=Decimal("249.00"),
            status=Status.PUBLISHED,
        )

    def _buy(self):
        return checkout_pathways(self.student, [self.pathway.id])

    def test_the_purchase_stands_when_the_follow_up_raises(self):
        with mock.patch(
            "marketing.retention.start_activation",
            side_effect=OSError("mailbox refused"),
        ):
            result = self._buy()

        self.assertEqual(len(result["enrolled_pathways"]), 1)
        self.assertTrue(
            PathwayEnrollment.objects.filter(
                user=self.student, pathway=self.pathway
            ).exists(),
            "The enrolment was rolled back by a failed welcome mail.",
        )

    def test_a_database_error_in_the_follow_up_leaves_the_grant_committable(self):
        """The savepoint, not merely the `except`, is what makes this safe.

        Catching a database error inside an outer `atomic()` without one leaves
        the transaction unusable, so the enrolment would still be lost — just
        further from the cause, as a `TransactionManagementError` on the next
        query.
        """
        from django.db import IntegrityError

        with mock.patch(
            "marketing.retention.grant_mentor_addon",
            side_effect=IntegrityError("duplicate key"),
        ):
            result = self._buy()

        self.assertEqual(len(result["enrolled_pathways"]), 1)
        # The real proof: the connection still works and the row is really there.
        self.assertTrue(
            PathwayEnrollment.objects.filter(
                user=self.student, pathway=self.pathway
            ).exists()
        )

    def test_a_working_follow_up_is_still_run(self):
        """The guard must not quietly become a way of skipping the follow-up."""
        with mock.patch("marketing.retention.start_activation") as activation:
            self._buy()
        activation.assert_called_once()
