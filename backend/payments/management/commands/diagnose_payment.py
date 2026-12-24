"""Say why one payment has not settled, on the machine it is stuck on.

This exists because the interesting failures here are **not reproducible off
the server**: the same payment and the same Stripe session answered 200 on a
developer's machine and 500 on the deployed one, which means the cause is a
package version, an unapplied migration or a setting rather than anything in
this code. The traceback names it, and the traceback lives on that machine.

Reading it out of a log means knowing which log, finding the request among
everything else, and having kept it. This prints the same thing on demand:

    python manage.py diagnose_payment CNP-MNRLQ4WR2B

It is **read-only by default** — it asks Stripe what it thinks and reports
what this database holds, touching nothing. `--settle` runs the real confirm,
which is what the buyer's return page calls, and prints the full traceback if
it fails instead of the envelope's "Internal server error".
"""

import traceback

from django.core.management.base import BaseCommand, CommandError

from payments import services, stripe_gateway
from payments.models import Payment


class Command(BaseCommand):
    help = "Explain why a payment has not settled, and optionally settle it."

    def add_arguments(self, parser):
        parser.add_argument("reference", help="The payment reference, e.g. CNP-AB12CD34EF.")
        parser.add_argument(
            "--settle",
            action="store_true",
            help="Actually run the confirm the return page runs, and grant what was bought.",
        )

    def handle(self, *args, **options):
        reference = options["reference"].strip()
        payment = Payment.objects.filter(reference=reference).first()
        if payment is None:
            raise CommandError(f"No payment with reference {reference!r}.")

        self._report_row(payment)
        session = self._report_stripe(payment)

        if not options["settle"]:
            self.stdout.write(
                "\nRead-only. Re-run with --settle to confirm and grant it."
            )
            return

        if session is None:
            raise CommandError("Stripe could not be read, so there is nothing to settle.")

        self.stdout.write("\nSettling…")
        try:
            # Deliberately not `services.confirm_payment`, which swallows its
            # own errors so the buyer's page never 500s. Here the error is the
            # whole point, so each step is run where it can be seen.
            payment = services.apply_session(payment, session)
            if (
                payment.status == Payment.Status.PAID
                and payment.fulfilled_at is None
            ):
                payment = services.fulfil_payment(payment.pk)
        except Exception:  # noqa: BLE001 - printing it is the job
            self.stdout.write(self.style.ERROR("\nThis is what the 500 is:\n"))
            self.stdout.write(traceback.format_exc())
            raise CommandError("Settling failed. The traceback above is the cause.")

        payment.refresh_from_db()
        self.stdout.write("")
        self._report_row(payment)
        if payment.fulfilled_at:
            self.stdout.write(self.style.SUCCESS("\nSettled and granted."))
        elif payment.fulfillment_error:
            self.stdout.write(
                self.style.ERROR(f"\nPaid, not granted: {payment.fulfillment_error}")
            )
        else:
            self.stdout.write(
                self.style.WARNING("\nStill not settled — Stripe says it is not paid.")
            )

    # -- reporting ---------------------------------------------------------

    def _report_row(self, payment):
        self.stdout.write(f"{payment.reference}  ({payment.kind})")
        self.stdout.write(f"  status          {payment.status}")
        self.stdout.write(f"  amount          {payment.currency} {payment.amount}")
        self.stdout.write(f"  buyer           {payment.email or '-'} (user {payment.user_id})")
        self.stdout.write(f"  paid_at         {payment.paid_at or '-'}")
        self.stdout.write(f"  fulfilled_at    {payment.fulfilled_at or '-'}")
        self.stdout.write(f"  fulfil error    {payment.fulfillment_error or '-'}")
        self.stdout.write(f"  payload         {payment.payload}")

    def _report_stripe(self, payment):
        if not payment.stripe_session_id:
            self.stdout.write("\nNo Stripe session on this payment.")
            return None
        self.stdout.write(f"\nStripe session {payment.stripe_session_id}")
        try:
            session = stripe_gateway.retrieve_session(payment.stripe_session_id)
        except Exception:  # noqa: BLE001 - printing it is the job
            self.stdout.write(self.style.ERROR("  could not be read:\n"))
            self.stdout.write(traceback.format_exc())
            return None
        self.stdout.write(f"  status          {session.get('status')}")
        self.stdout.write(f"  payment_status  {session.get('payment_status')}")
        self.stdout.write(f"  amount_total    {session.get('amount_total')}")
        return session
