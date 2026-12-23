"""Create (or re-point) the Stripe webhook this app listens on.

    python manage.py setup_stripe_webhook --list
    python manage.py setup_stripe_webhook --url https://test.coolnerdz.com/api/payments/webhook/stripe/
    python manage.py setup_stripe_webhook                     # derives the URL from EMAIL_LINK_BASE_URL
    python manage.py setup_stripe_webhook --delete we_123

**Why this is a command and not a note in a README.** The event list has to
match `payments.services.HANDLED_EVENTS` exactly, and those two drifting is a
silent failure: Stripe keeps delivering, this app keeps answering 200, and
nothing settles because the one event that mattered was never subscribed to.
Reading the list off the code is the only way they cannot disagree.

**The signing secret is shown once.** Stripe returns it when the endpoint is
created and never again, so this prints it at the point of creation and tells
you where to put it. Re-pointing an existing endpoint does not re-reveal it —
roll it in the dashboard, or delete and recreate.

Without a webhook the product still works: `/checkout/complete` confirms the
session against Stripe directly, which is what settles a payment today. What
the webhook adds is the buyer who **closes the tab on the way back** — their
money has moved and nothing else has — and the abandoned checkout that should
be marked cancelled rather than sitting PENDING for ever.
"""

from urllib.parse import urljoin

import stripe
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from payments.services import HANDLED_EVENTS

WEBHOOK_PATH = "/api/payments/webhook/stripe/"


class Command(BaseCommand):
    help = "Create or update the Stripe webhook endpoint for this deployment."

    def add_arguments(self, parser):
        parser.add_argument(
            "--url",
            help=(
                "Full webhook URL. Defaults to this deployment's own base URL "
                f"plus {WEBHOOK_PATH}."
            ),
        )
        parser.add_argument(
            "--list", action="store_true", help="Show the endpoints that exist and stop."
        )
        parser.add_argument(
            "--delete", metavar="ENDPOINT_ID", help="Remove one endpoint and stop."
        )

    def handle(self, *args, **options):
        if not settings.STRIPE_SECRET_KEY:
            raise CommandError("STRIPE_SECRET_KEY is not set, so there is no account to talk to.")
        self.key = settings.STRIPE_SECRET_KEY
        events = sorted(HANDLED_EVENTS)

        if options["list"]:
            self._list(events)
            return

        if options["delete"]:
            stripe.WebhookEndpoint.delete(options["delete"], api_key=self.key)
            self.stdout.write(self.style.SUCCESS(f"Deleted {options['delete']}."))
            return

        url = options["url"] or self._default_url()
        if not url.startswith("https://"):
            # Stripe refuses plain http for a live endpoint, and a localhost
            # URL it cannot reach is the mistake this catches: use the Stripe
            # CLI for a machine Stripe cannot see.
            # `--events` is not optional on Stripe CLI 1.57 and later: without
            # it the CLI refuses to start, so printing the short form here
            # would hand somebody a command that cannot work.
            raise CommandError(
                f"Stripe can only deliver to an https URL it can reach; got {url!r}.\n"
                "For local development, forward with the CLI instead:\n\n"
                '  stripe listen --api-key "$STRIPE_SECRET_KEY" \\\n'
                f"    --events {','.join(events)} \\\n"
                f"    --forward-to localhost:8000{WEBHOOK_PATH}\n\n"
                "Then put the whsec_... it prints in backend/.env as "
                "STRIPE_WEBHOOK_SECRET and restart the server."
            )

        existing = self._find(url)
        if existing is not None:
            stripe.WebhookEndpoint.modify(
                existing.id, api_key=self.key, enabled_events=events, disabled=False
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"Updated {existing.id} -> {url}\n"
                    f"  subscribed to {len(events)} event(s)."
                )
            )
            self.stdout.write(
                "  Its signing secret is unchanged and Stripe will not show it again. "
                "If you do not have it, roll it in the dashboard or delete and recreate."
            )
            return

        endpoint = stripe.WebhookEndpoint.create(
            api_key=self.key,
            url=url,
            enabled_events=events,
            description="Cool Nerdz LMS — payments",
        )
        self.stdout.write(self.style.SUCCESS(f"Created {endpoint.id} -> {url}"))
        for event in events:
            self.stdout.write(f"    {event}")
        self.stdout.write("")
        self.stdout.write(self.style.WARNING("Shown once — put this in that server's .env:"))
        self.stdout.write(f"    STRIPE_WEBHOOK_SECRET={endpoint.secret}")
        self.stdout.write("Then restart the server so it is read.")

    # --- helpers ----------------------------------------------------------

    def _default_url(self):
        # `EMAIL_LINK_BASE_URL` is optional, so it is read defensively rather
        # than assumed into existence.
        base = (
            getattr(settings, "EMAIL_LINK_BASE_URL", "")
            or settings.FRONTEND_URL
            or ""
        ).rstrip("/")
        if not base:
            raise CommandError("Nothing to derive a URL from — pass --url.")
        return urljoin(f"{base}/", WEBHOOK_PATH.lstrip("/"))

    def _find(self, url):
        for endpoint in stripe.WebhookEndpoint.list(api_key=self.key, limit=100).auto_paging_iter():
            if endpoint.url == url:
                return endpoint
        return None

    def _list(self, events):
        endpoints = stripe.WebhookEndpoint.list(api_key=self.key, limit=100).data
        if not endpoints:
            self.stdout.write("No webhook endpoints on this account.")
        for endpoint in endpoints:
            missing = sorted(set(events) - set(endpoint.enabled_events))
            extra = sorted(set(endpoint.enabled_events) - set(events))
            self.stdout.write(f"{endpoint.id}  {endpoint.status}  {endpoint.url}")
            self.stdout.write(f"  events: {len(endpoint.enabled_events)}")
            if missing:
                self.stdout.write(
                    self.style.ERROR(f"  NOT subscribed to: {', '.join(missing)}")
                )
            if extra:
                self.stdout.write(f"  also subscribed to: {', '.join(extra)}")
            if not missing:
                self.stdout.write(self.style.SUCCESS("  covers everything this app handles"))
