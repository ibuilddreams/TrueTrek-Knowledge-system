"""Recording somebody's interest in teaching or advising here, and telling
the team about it.

One function, because there is one thing to do: write the row and announce it
in the same transaction. The failure this exists to avoid is the one
`partnerships.services` describes — an enquiry sitting in a table with nobody
told about it is the same as an enquiry that was never sent, and here it is
worse, because the sender is a person waiting to hear whether there is a job.
"""

from django.contrib.auth import get_user_model
from django.db import transaction

from common.mail import send_branded_mail
from notifications.services import create_notifications_for_users

from .models import TeamEnquiry
from .social import describe_social_link

UserModel = get_user_model()

#: The notification's verb and the type the bell routes on. There is no admin
#: screen for these — see `views.AdminTeamEnquiryListView` and the comment in
#: `frontend/src/components/features/portal/shell/notificationRoutes.js`.
NOTIFICATION_VERB = "TEAM_ENQUIRY_RECEIVED"
RELATED_OBJECT_TYPE = "team_enquiry"


@transaction.atomic
def record_team_enquiry(**fields):
    """Saves one enquiry and notifies every active admin.

    Atomic for the reason `partnerships.record_briefing_request` is: the row
    and the announcement are one event.
    """
    enquiry = TeamEnquiry.objects.create(**fields)
    _notify_admins(enquiry)
    return enquiry


def _summarize(enquiry):
    """The one line the notification carries: who, for what, and whether
    there is anything to open."""
    parts = [enquiry.name]
    if enquiry.focus:
        parts.append(enquiry.focus)
    if enquiry.location:
        parts.append(enquiry.location)
    summary = " — ".join(parts)
    if not enquiry.has_links:
        return f"{summary}. No profile links."
    count = len(enquiry.social_links) + (1 if enquiry.linkedin_url else 0)
    return f"{summary}. {count} profile link{'' if count == 1 else 's'} to check."


def _notify_admins(enquiry):
    admin_ids = list(
        UserModel.objects.filter(
            role=UserModel.Roles.ADMIN, account_status=UserModel.AccountStatus.ACTIVE
        ).values_list("id", flat=True)
    )

    track = enquiry.get_track_display().lower()
    create_notifications_for_users(
        admin_ids,
        verb=NOTIFICATION_VERB,
        title=f"Someone wants to join as a {track}",
        message=_summarize(enquiry),
        related_object_type=RELATED_OBJECT_TYPE,
        related_object_id=enquiry.id,
    )

    recipients = list(
        UserModel.objects.filter(id__in=admin_ids)
        .exclude(email="")
        .values_list("email", flat=True)
    )
    if not recipients:
        return

    subject = f"Join our team — {enquiry.name} ({enquiry.get_track_display()})"
    transaction.on_commit(
        lambda: send_branded_mail(
            subject=subject,
            recipient_list=recipients,
            heading=f"New {track} enquiry",
            paragraphs=_email_lines(enquiry),
            fail_silently=True,
        )
    )


def _email_lines(enquiry):
    """The whole enquiry, as the body of one email.

    It carries everything rather than a link, for the reason
    `partnerships.services` does: there is no admin screen to link to, the
    reply is somebody writing back to the address below, and everything needed
    to write it is here.
    """
    lines = [
        f"Applying as: {enquiry.get_track_display()}",
        f"Name: {enquiry.name}",
        f"Email: {enquiry.email}",
        f"Teaches / advises on: {enquiry.focus or '—'}",
        f"Based in: {enquiry.location or '—'}",
        f"Years of experience: {enquiry.years_of_experience if enquiry.years_of_experience is not None else '—'}",
    ]

    lines += ["", "Profiles:"]
    if enquiry.linkedin_url:
        lines.append(f"LinkedIn: {enquiry.linkedin_url}")
    for link in enquiry.social_links:
        lines.append(describe_social_link(link))
    if not enquiry.has_links:
        lines.append("None given.")

    if enquiry.feedback:
        lines += ["", "They added:", enquiry.feedback]

    return lines
