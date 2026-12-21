from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import BaseModel


class Membership(BaseModel):
    """A student's current (or last) Cool Nerdz membership.

    One row per student: a new checkout replaces the plan, interval and
    period rather than stacking subscriptions. Access is live while
    `status` is ACTIVE and `current_period_end` is still in the future.
    Cancelling keeps that window — the pricing page promises access to
    period end — and expiry is applied the next time the account is read.
    """

    class Plan(models.TextChoices):
        PERSONAL = "PERSONAL", "Personal Plan"
        ALL_ACCESS = "ALL_ACCESS", "All Access"

    class Interval(models.TextChoices):
        MONTHLY = "MONTHLY", "Monthly"
        YEARLY = "YEARLY", "Yearly"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        PAUSED = "PAUSED", "Paused"
        CANCELLED = "CANCELLED", "Cancelled"
        EXPIRED = "EXPIRED", "Expired"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="membership",
    )
    plan = models.CharField(max_length=20, choices=Plan.choices)
    interval = models.CharField(max_length=20, choices=Interval.choices)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    price_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    started_at = models.DateTimeField(default=timezone.now)
    current_period_end = models.DateTimeField()
    cancelled_at = models.DateTimeField(null=True, blank=True)
    paused_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.user} · {self.plan} · {self.interval}"

    @property
    def is_current(self):
        return (
            self.status in {self.Status.ACTIVE, self.Status.PAUSED, self.Status.CANCELLED}
            and self.current_period_end > timezone.now()
        )
