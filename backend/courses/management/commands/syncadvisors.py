"""Bring the advisory council's accounts into line with the roster.

`seeddata` does this as part of a full seed, but the roster changes on its own
schedule — the client corrects how a name is spelled, confirms a category, or
sends a photograph that was outstanding — and a full reseed is a much larger
thing to run for one table. This is that one step, and it calls the same
functions `seeddata` does (`_advisor_roster`), so the two cannot drift. It is
the shape `advisor/management/commands/openadvisorcalendars.py` already set.

It lives beside `seeddata` rather than in the `advisor` app because it reads
the portraits the seed ships (`_assets/advisor_images`); a management command
is reachable as `manage.py syncadvisors` whichever app defines it.

Safe to run as often as you like, and safe against real data. It creates the
accounts that are missing, turns `is_advisor` back on only for somebody who
was never flagged, moves an account off an address the roster has replaced
(keeping its primary key, so the questions people sent it follow), and fills
in a portrait that is absent or one of ours. It never overwrites a name, an
address, a password or an `account_status` an admin set, never un-flags
anybody, and never replaces a photograph uploaded through the portal.
"""

from django.core.management.base import BaseCommand

from . import _advisor_roster as advisor_roster
from ._advisor_defs import ADVISOR_DEFS


class Command(BaseCommand):
    help = "Sync the advisory council's accounts, headlines and portraits with the roster."

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-assets",
            action="store_true",
            help=(
                "Upsert the accounts but store no portraits and change no avatar. "
                "Matches seeddata's own flag."
            ),
        )

    def handle(self, *args, **options):
        images = {}
        if options["skip_assets"]:
            self.stdout.write("Skipping portraits — accounts only.")
        else:
            images = advisor_roster.store_portraits(on_missing=self._warn_missing)

        created, flagged, renamed = advisor_roster.sync_council(images)

        self.stdout.write(
            self.style.SUCCESS(
                f"Synced {len(ADVISOR_DEFS)} advisory council member(s): "
                f"{created} new, {flagged} returned to the roster, "
                f"{renamed} moved off a legacy address, "
                f"{len(images)} portrait(s) in media storage."
            )
        )

    def _warn_missing(self, missing):
        self.stdout.write(
            self.style.WARNING(
                f"{len(missing)} advisor portrait(s) missing from the repository "
                f"({', '.join(missing)}) — those advisors stay without one."
            )
        )
