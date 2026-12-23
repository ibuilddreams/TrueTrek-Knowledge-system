"""Create the payment method configuration the checkout references.

Run once per Stripe account, then put the printed id in that deployment's
`.env` as `STRIPE_PAYMENT_METHOD_CONFIGURATION`.

**Why this exists rather than a list of method names.** Stripe's automatic
selection turns on whatever the dashboard has enabled — 21 methods on this
account — and collapses them into an accordion with every option closed, so a
buyer who wants to pay by card has to pick "Card" before a single field
appears. Naming `payment_method_types=["card"]` does not fix it: Stripe's
hosted page still offers "Bank · $5 back" and "Klarna · Powered by Link",
because those ride on **Link**, which is enabled at the account level and is
not a member of that list.

**Link is therefore off here, and that is the whole point.** Switching off
`klarna` and `pay_by_bank` in this configuration was tried first and changed
nothing — they are Link's own funding options, not methods of ours, so they
come back as long as Link is on. With Link off the page renders a single Card
box with its fields open, which is what a buyer is almost always there to do.
What it costs is Link's one-tap option for returning buyers; what it buys is
that nobody has to find and open the card form. Turning it back on is one
word in `ENABLED` plus a re-run, and the checkout goes back to a closed
accordion — verified on the real page, both ways.

It is deliberately **not** made the account's default. The default is left
exactly as the dashboard has it, so nothing else on the account — a payment
link, another integration, a colleague's test — changes because of this.

Re-running is safe: a configuration with this name is updated in place rather
than duplicated, so a method added to the account later can be switched off
with one more run.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

import stripe

CONFIGURATION_NAME = "Cool Nerdz checkout"

# Everything the buyer should see. Apple Pay and Google Pay are listed in
# their own right here, unlike `payment_method_types` where they arrive inside
# `card`, and they only ever render on a device that has them — so they cost
# nothing on a device without, and never add a row to the list.
ENABLED = ["card", "apple_pay", "google_pay"]

# Everything else this account has, switched off by name. Listed rather than
# derived so that adding a method to the account does not silently change the
# checkout: the next run of this command is what decides.
DISABLED = [
    "affirm", "amazon_pay", "bancontact", "blik", "cashapp", "crypto", "eps",
    "kakao_pay", "klarna", "link", "mb_way", "naver_pay", "pay_by_bank",
    "payco", "pix", "promptpay", "samsung_pay", "satispay", "wechat_pay",
]


class Command(BaseCommand):
    help = "Create or refresh the Stripe payment method configuration the checkout uses."

    def handle(self, *args, **options):
        key = settings.STRIPE_SECRET_KEY
        if not key:
            raise CommandError(
                "STRIPE_SECRET_KEY is not set in backend/.env — nothing to talk to."
            )

        preferences = {name: {"display_preference": {"preference": "on"}} for name in ENABLED}
        preferences.update(
            {name: {"display_preference": {"preference": "off"}} for name in DISABLED}
        )

        existing = next(
            (
                config
                for config in stripe.PaymentMethodConfiguration.list(api_key=key, limit=100).data
                if config.name == CONFIGURATION_NAME
            ),
            None,
        )

        if existing:
            config = stripe.PaymentMethodConfiguration.modify(
                existing.id, api_key=key, **preferences
            )
            self.stdout.write(self.style.SUCCESS(f"Updated {config.id}"))
        else:
            config = stripe.PaymentMethodConfiguration.create(
                api_key=key, name=CONFIGURATION_NAME, **preferences
            )
            self.stdout.write(self.style.SUCCESS(f"Created {config.id}"))

        on = sorted(
            name
            for name, value in config.items()
            if isinstance(value, dict)
            and value.get("display_preference", {}).get("value") == "on"
        )
        self.stdout.write(f"  offers: {', '.join(on)}")
        self.stdout.write(f"  account default: {config.is_default} (left as it was)")
        self.stdout.write("")
        self.stdout.write("Put this in that deployment's backend/.env:")
        self.stdout.write(
            self.style.WARNING(f"  STRIPE_PAYMENT_METHOD_CONFIGURATION={config.id}")
        )
