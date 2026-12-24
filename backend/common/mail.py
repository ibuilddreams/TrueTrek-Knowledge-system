"""Shared Cool Nerdz branded outbound email.

Every outbound mail — plain receipts and PDF notes alike — goes through
`send_branded_mail` so the inbox always gets the same Overgo-style card:
brand, heading, body, optional pill CTA, dark footer. Plain text is still
sent as the fallback body for clients that strip HTML. Attachments use the
same HTML via `EmailMessage`.
"""

import atexit
import logging
import queue
import threading
from datetime import datetime

from django.conf import settings
from django.core.mail import EmailMessage, send_mail
from django.db import transaction
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

#: Mail backends with nothing to wait for. `locmem` is what the test suite
#: reads `mail.outbox` from and `console`/`dummy` write to stdout or nowhere,
#: so handing one of them to a thread would buy no speed and would make what
#: a test asserts depend on a race.
IN_PROCESS_EMAIL_BACKENDS = (
    "django.core.mail.backends.locmem.EmailBackend",
    "django.core.mail.backends.console.EmailBackend",
    "django.core.mail.backends.dummy.EmailBackend",
)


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


#: How many mails may be in flight at once. Two, deliberately: the point is to
#: keep SMTP off a request's critical path, not to send faster. A thread per
#: send would spawn one per recipient the moment the daily follow-up command
#: loops over a few hundred learners, and a few hundred simultaneous logins is
#: how a mailbox provider decides we are a problem.
MAX_MAIL_WORKERS = 2

#: How long `drain_pending_mail` waits at exit. Long enough for a short queue
#: to clear against a healthy server; short enough that a dead one cannot hold
#: a management command open indefinitely.
DRAIN_TIMEOUT_SECONDS = 30

_mail_queue = queue.Queue()
_workers = []
_workers_lock = threading.Lock()


def _worker():
    while True:
        kwargs = _mail_queue.get()
        try:
            send_branded_mail(**kwargs)
        except Exception:  # noqa: BLE001 - nobody is waiting on this
            logger.exception(
                "Could not send the %r mail in the background", kwargs.get("subject")
            )
        finally:
            _mail_queue.task_done()


def _ensure_workers():
    """Start the pool on the first background send, and never again.

    Lazily rather than at import, so a process that sends nothing — a shell, a
    migration, a management command that only reads — starts no threads at all.
    """
    with _workers_lock:
        if _workers:
            return
        for index in range(MAX_MAIL_WORKERS):
            thread = threading.Thread(
                target=_worker, name=f"branded-mail-{index}", daemon=True
            )
            thread.start()
            _workers.append(thread)


def drain_pending_mail(timeout=DRAIN_TIMEOUT_SECONDS):
    """Wait for the queue to empty, up to `timeout` seconds.

    The workers are daemon threads, so a process that exits with mail still
    queued drops it. That is the right trade for a web worker — the request is
    long gone — but the wrong one for a management command, which is otherwise
    a daily follow-up run that *appears* to send a hundred emails and sends
    whatever the first moments managed. This is registered with `atexit` below
    so every ordinary exit flushes without any command having to remember to.

    Returns True if the queue emptied inside the timeout.
    """
    deadline = threading.Event()
    waiter = threading.Thread(target=lambda: (_mail_queue.join(), deadline.set()), daemon=True)
    waiter.start()
    return deadline.wait(timeout)


atexit.register(drain_pending_mail)


def send_branded_mail_in_background(**kwargs):
    """Send a branded mail without making the caller wait for SMTP.

    **Outbound mail must never be on the critical path of a request that took
    somebody's money.** Opening an SMTP session is a third-party round trip
    with a handshake and a login in front of it: measured against the live
    mailbox, one lifecycle email cost **~10 seconds** inside
    `payments.services.fulfil_payment` — which runs inside the buyer's own
    `POST /payments/<reference>/`, inside the transaction that grants what
    they bought. A gunicorn worker killed on its timeout part-way through that
    rolls the whole grant back, so the buyer is charged by Stripe, told we
    could not check their payment, and enrolled in nothing. A mail server that
    is merely slow should cost a notification, never a purchase.

    So the send is queued for a small pool of daemon threads — the no-Celery
    pattern `ai_courses`, `brand_validator` and `class_sessions` already use —
    and only once the surrounding transaction has committed, so nothing is
    announced that was then rolled back. Outside a transaction `on_commit`
    runs the callback immediately, which is what every caller outside a
    checkout gets.

    Failures are logged and swallowed: the caller has already returned, and
    there is nobody left to tell. What this deliberately is *not* is a durable
    queue — a process killed with mail pending drops it, which is why
    `drain_pending_mail` runs at exit and why nothing a buyer must receive
    (their enrolment, their access) is ever carried by one of these.
    """
    if settings.EMAIL_BACKEND in IN_PROCESS_EMAIL_BACKENDS:
        return send_branded_mail(**kwargs)

    def _queue():
        _ensure_workers()
        _mail_queue.put(kwargs)

    transaction.on_commit(_queue)
    return None
