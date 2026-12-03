"""Open the default week for every advisor who has no calendar yet.

`seeddata` does this as part of seeding the advisory council, but a running
environment whose advisors were created before the default existed needs it
applied on its own — and a full reseed is a much larger thing to run for one
table. This is that one step, and it is the same function, so the two cannot
drift.

Safe to run as often as you like: an advisor who has set up their own
availability, or deliberately cleared it, is skipped.
"""

from django.core.management.base import BaseCommand

from advisor.availability_defaults import ensure_default_availability_for_all


class Command(BaseCommand):
    help = "Give every advisor without a calendar the default bookable week."

    def handle(self, *args, **options):
        advisors, windows = ensure_default_availability_for_all()
        if not advisors:
            self.stdout.write(
                "Every advisor already has a calendar — nothing to do."
            )
            return
        self.stdout.write(
            self.style.SUCCESS(
                f"Opened the default week for {advisors} advisor"
                f"{'' if advisors == 1 else 's'} ({windows} windows)."
            )
        )
