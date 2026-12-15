"""Shared Cool Nerdz branded outbound email.

Every outbound mail — plain receipts and PDF notes alike — goes through
`send_branded_mail` so the inbox always gets the same Overgo-style card:
brand, heading, body, optional pill CTA, dark footer. Plain text is still
sent as the fallback body for clients that strip HTML. Attachments use the
same HTML via `EmailMessage`.
"""

from datetime import datetime

from django.conf import settings
from django.core.mail import EmailMessage, send_mail
from django.template.loader import render_to_string


def render_branded_bodies(
    *,
    heading,
    paragraphs,
    action_url=None,
    action_label=None,
    note=None,
    preheader=None,
):
    """Return `(plain_text, html)` for the shared Cool Nerdz card."""
    body_paragraphs = [p for p in (paragraphs or []) if p]
    plain_parts = list(body_paragraphs)
    if note:
        plain_parts.append(note)
    if action_url:
        label = action_label or "Open"
        plain_parts.append(f"{label}: {action_url}")
    plain_message = "\n\n".join(plain_parts)

    html_message = render_to_string(
        "emails/branded.html",
        {
            "heading": heading,
            "paragraphs": body_paragraphs,
            "note": note or "",
            "action_url": action_url or "",
            "action_label": action_label or "Continue",
            "preheader": preheader or heading,
            "year": datetime.utcnow().year,
        },
    )
    return plain_message, html_message


def send_branded_mail(
    *,
    subject,
    recipient_list,
    heading,
    paragraphs,
    action_url=None,
    action_label=None,
    note=None,
    preheader=None,
    from_email=None,
    fail_silently=True,
    attachments=None,
):
    """Send one branded HTML email (plus a plain-text fallback).

    `paragraphs` is a list of body strings. `action_url` / `action_label` draw
    the pill button when both are set. `note` is optional secondary copy
    (e.g. "This link will expire in 24 hours.") placed above the button.

    `attachments` is an optional list of `(filename, content, mimetype)`
    tuples — class / session notes PDFs use this path so they still wear the
    same template as every other Cool Nerdz mail.
    """
    recipients = [email for email in (recipient_list or []) if email]
    if not recipients:
        return 0

    plain_message, html_message = render_branded_bodies(
        heading=heading,
        paragraphs=paragraphs,
        action_url=action_url,
        action_label=action_label,
        note=note,
        preheader=preheader,
    )
    sender = from_email or settings.DEFAULT_FROM_EMAIL

    if not attachments:
        return send_mail(
            subject=subject,
            message=plain_message,
            from_email=sender,
            recipient_list=recipients,
            fail_silently=fail_silently,
            html_message=html_message,
        )

    sent = 0
    for recipient in recipients:
        try:
            message = EmailMessage(
                subject=subject,
                body=plain_message,
                from_email=sender,
                to=[recipient],
            )
            message.attach_alternative(html_message, "text/html")
            for filename, content, mimetype in attachments:
                message.attach(filename, content, mimetype)
            message.send(fail_silently=fail_silently)
            sent += 1
        except Exception:
            if not fail_silently:
                raise
    return sent
