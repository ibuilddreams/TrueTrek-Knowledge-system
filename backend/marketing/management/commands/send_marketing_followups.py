from django.core.management.base import BaseCommand

from marketing.retention import (
    send_abandoned_cart_notices,
    send_mid_window_notices,
    send_sprint_digests,
)
from marketing.services import catch_up_pathway_progress, send_reactivation_notices


class Command(BaseCommand):
    help = (
        "Send pathway milestone emails, issue completion vouchers, follow up "
        "abandoned carts, send day 14-30 summaries, and email dormant learners "
        "or lapsed memberships. There is no Celery in this codebase, so this "
        "is meant to run once daily, the same way check_student_engagement does."
    )

    def handle(self, *args, **options):
        catch_up_pathway_progress()
        abandoned = send_abandoned_cart_notices()
        mid = send_mid_window_notices()
        digests = send_sprint_digests()
        dormant, lapsed = send_reactivation_notices()
        from django.utils import timezone
        from marketing.models import MarketingSetting

        setting = MarketingSetting.load()
        setting.last_followup_on = timezone.localdate()
        setting.save(update_fields=["last_followup_on", "updated_at"])
        self.stdout.write(
            self.style.SUCCESS(
                "Marketing follow-ups complete: "
                f"{abandoned} carts, {mid} mid-window, {digests} digests, "
                f"{dormant} dormant, {lapsed} lapsed membership."
            )
        )
