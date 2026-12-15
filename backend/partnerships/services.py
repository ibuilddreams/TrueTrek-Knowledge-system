"""Recording a school's licensing enquiry, and telling somebody about it.

One function, because there is one thing to do: write the row and announce it
in the same transaction. An enquiry sitting in a table with nobody told about
it is the failure this replaced a `mailto:` link to avoid — see
`models.LicensingBriefingRequest`.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from common.mail import send_branded_mail
from django.db import transaction

from notifications.services import create_notifications_for_users

from .models import LicensingBriefingRequest

UserModel = get_user_model()


@transaction.atomic
def record_briefing_request(**fields):
    """Saves one enquiry and notifies every active admin.

    Atomic for the reason `student_onboarding.submit_onboarding` is: the row
    and the announcement are one event, and a lead nobody hears about is the
    same as a lead that was never sent.
    """
    enquiry = LicensingBriefingRequest.objects.create(**fields)
    _notify_admins(enquiry)
    return enquiry


def _notify_admins(enquiry):
    admin_ids = list(
        UserModel.objects.filter(
            role=UserModel.Roles.ADMIN, account_status=UserModel.AccountStatus.ACTIVE
        ).values_list("id", flat=True)
    )

    seats = (
        f"{enquiry.student_count:,} students"
        if enquiry.student_count
        else "student body not given"
    )
    summary = f"{enquiry.name} at {enquiry.school} — {seats}."

    create_notifications_for_users(
        admin_ids,
        verb="LICENSING_BRIEFING_REQUESTED",
        title=f"Licensing briefing request from {enquiry.school}",
        message=summary,
        related_object_type="licensing_briefing",
        related_object_id=enquiry.id,
    )

    # The email carries the whole enquiry rather than a link, because there is
    # no admin screen to link to: the reply is somebody writing back to the
    # address below, and everything needed to write it is here.
    lines = [
        f"Name: {enquiry.name}",
        f"Role: {enquiry.role or '—'}",
        f"School or academy: {enquiry.school}",
        f"Work email: {enquiry.email}",
        f"Students: {enquiry.student_count or '—'}",
    ]
    if enquiry.estimate_summary:
        lines += ["", f"Estimate on screen: {enquiry.estimate_summary}"]
    if enquiry.notes:
        lines += ["", "They added:", enquiry.notes]

    recipients = list(
        UserModel.objects.filter(id__in=admin_ids)
        .exclude(email="")
        .values_list("email", flat=True)
    )
    if not recipients:
        return

    subject = f"Licensing briefing request — {enquiry.school}"
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=recipients,
            heading="New licensing briefing request",
            paragraphs=lines,
            fail_silently=True,
        )
    )
