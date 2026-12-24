"""Didit hosted ID verification for parents and adult applicants.

The client asked for a phone or webcam check: photograph the ID, then a
selfie. Children are not asked for an ID. Didit stores the document and
face images; Cool Nerdz stores the session id and the decision.

When `DIDIT_API_KEY` or `DIDIT_WORKFLOW_ID` is empty, callers keep the
existing local ID check so an unset key does not block every application.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time

import requests
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

APPROVED = "Approved"
SESSION_TIMEOUT = 20


class DiditError(Exception):
    """Didit refused the request or could not be reached."""


def didit_configured():
    return bool(settings.DIDIT_API_KEY and settings.DIDIT_WORKFLOW_ID)


def _headers():
    return {
        "x-api-key": settings.DIDIT_API_KEY,
        "Content-Type": "application/json",
    }


def create_session(*, vendor_data, callback, email="", metadata=None):
    if not didit_configured():
        raise DiditError("Didit is not configured.")
    payload = {
        "workflow_id": settings.DIDIT_WORKFLOW_ID,
        "vendor_data": vendor_data,
        "callback": callback,
        "callback_method": "both",
        "language": "en",
        "metadata": metadata or {},
    }
    if email:
        payload["contact_details"] = {
            "email": email,
            "send_notification_emails": False,
        }
    try:
        response = requests.post(
            f"{settings.DIDIT_API_BASE}/v3/session/",
            headers=_headers(),
            json=payload,
            timeout=SESSION_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise DiditError("Could not start ID verification. Try again.") from exc
    if response.status_code >= 400:
        logger.warning("Didit session create failed with HTTP %s", response.status_code)
        raise DiditError("Could not start ID verification. Try again.")
    data = response.json()
    if not data.get("session_id") or not data.get("url"):
        raise DiditError("Didit did not return a verification link.")
    return data


def fetch_decision(session_id):
    if not session_id:
        raise DiditError("No verification session to check.")
    try:
        response = requests.get(
            f"{settings.DIDIT_API_BASE}/v3/session/{session_id}/decision/",
            headers=_headers(),
            timeout=SESSION_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise DiditError("Could not read the verification result. Try again.") from exc
    if response.status_code >= 400:
        logger.warning("Didit decision fetch failed with HTTP %s", response.status_code)
        raise DiditError("Could not read the verification result. Try again.")
    return response.json()


def decision_status(payload):
    if not isinstance(payload, dict):
        return ""
    return str(payload.get("status") or "").strip()


def apply_status(target, status):
    """Write a Didit status onto an application or a guardian row."""
    status = (status or "").strip()
    target.didit_status = status[:32]
    fields = ["didit_status", "updated_at"]
    if status == APPROVED:
        target.didit_verified_at = timezone.now()
        target.identity_match_passed = True
        target.identity_match_same_card = True
        target.identity_match_face = True
        target.identity_match_reason = ""
        target.identity_match_at = target.didit_verified_at
        fields.extend(
            [
                "didit_verified_at",
                "identity_match_passed",
                "identity_match_same_card",
                "identity_match_face",
                "identity_match_reason",
                "identity_match_at",
            ]
        )
    elif status in {"Declined", "Abandoned", "Expired", "Kyc Expired"}:
        target.didit_verified_at = None
        target.identity_match_passed = False
        target.identity_match_reason = "ID verification was not approved."
        fields.extend(
            ["didit_verified_at", "identity_match_passed", "identity_match_reason"]
        )
    target.save(update_fields=fields)
    return target


def reuse_approved_parent(guardian):
    """Copy an earlier Didit approval for the same parent email."""
    from .models import StudentGuardian

    if guardian.didit_status == APPROVED:
        return guardian
    prior = (
        StudentGuardian.objects.filter(
            email__iexact=guardian.email,
            didit_status=APPROVED,
        )
        .exclude(pk=guardian.pk)
        .order_by("-didit_verified_at", "-id")
        .first()
    )
    if prior is None:
        return guardian
    guardian.didit_session_id = prior.didit_session_id
    guardian.identity_confirmed = True
    guardian.identity_confirmed_at = guardian.identity_confirmed_at or timezone.now()
    guardian.save(
        update_fields=[
            "didit_session_id",
            "identity_confirmed",
            "identity_confirmed_at",
            "updated_at",
        ]
    )
    return apply_status(guardian, APPROVED)


def _shorten_floats(value):
    if isinstance(value, dict):
        return {key: _shorten_floats(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shorten_floats(item) for item in value]
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _canonical_json(payload):
    return json.dumps(
        _shorten_floats(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def webhook_signature_valid(payload, signature, timestamp, previous_signature=""):
    secret = settings.DIDIT_WEBHOOK_SECRET
    if not secret or not signature or not timestamp:
        return False
    try:
        sent_at = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(int(time.time()) - sent_at) > 300:
        return False
    expected = hmac.new(
        secret.encode("utf-8"),
        _canonical_json(payload).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    candidates = [signature]
    if previous_signature:
        candidates.append(previous_signature)
    return any(hmac.compare_digest(expected, candidate) for candidate in candidates)


def find_target_for_session(session_id):
    from .models import StudentGuardian, StudentOnboarding

    if not session_id:
        return None
    guardian = StudentGuardian.objects.filter(didit_session_id=session_id).first()
    if guardian is not None:
        return guardian
    return StudentOnboarding.objects.filter(didit_session_id=session_id).first()
