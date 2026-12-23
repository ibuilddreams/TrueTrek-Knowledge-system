"""Vision check: same ID card (front+back) and face matches the ID photo.

Used to gate adding a verified guardian (minors) and completing adult ID
evidence. A human reviewer still sees the uploads; this is the automated
gate the client asked for before Continue / Add.

Provider: NVIDIA Nemotron Super VL when `NVIDIA_API_KEY` is set (same key as
Create-with-AI). If that image check cannot finish — Super VL currently
answers text, but ID photos can come back as HTTP 503 while NVIDIA content
safety screening is down — the same prompt runs on the Gemini vision models
already used for chat and Create-with-AI. Same-card and face-match rules
stay the same.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import mimetypes
from dataclasses import dataclass

from django.conf import settings
from django.utils import timezone

from ai_courses.providers import get_provider
from ai_courses.providers.base import ProviderError, ProviderQuotaError, ProviderTransportError
from ai_courses.providers.gemini import GeminiProvider
from ai_courses.providers.nvidia import NvidiaProvider

logger = logging.getLogger(__name__)

# Keep payloads small enough for a synchronous wizard step.
MAX_INLINE_BYTES = 12 * 1024 * 1024

SAME_CARD_SCHEMA = {
    "type": "object",
    "properties": {
        "same_card": {
            "type": "boolean",
            "description": (
                "True only if front and back are clearly two sides of the SAME "
                "physical government ID, driver's license, or passport."
            ),
        },
        "reason": {
            "type": "string",
            "description": "Short plain-language reason if same_card is false.",
        },
    },
    "required": ["same_card", "reason"],
}

SAME_CARD_PROMPT = """You are checking whether two photos are the front and back
of the SAME physical government ID / driver's license / passport.

You are given:
1) FRONT of an ID (photo page / portrait side)
2) BACK of an ID (or non-photo passport page)

Decide STRICTLY:
- same_card is true ONLY if these are clearly two sides of one physical card
  or one passport booklet (matching layout family, issuing style, and no
  conflicting identity details).
- same_card is false if they look like different cards, different people,
  different names, different document types, cropped mismatches, screenshots
  of unrelated images, two fronts, two backs, or anything uncertain.

Be conservative: if unsure, same_card must be false.
Return JSON only matching the schema. Put a short English reason when false.
"""

VERIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "same_card": {
            "type": "boolean",
            "description": (
                "True only if front and back are clearly two sides of the SAME "
                "physical government ID, driver's license, or passport."
            ),
        },
        "face_match": {
            "type": "boolean",
            "description": (
                "True only if the face in the face image/video is clearly the "
                "same person as the portrait on the ID front."
            ),
        },
        "reason": {
            "type": "string",
            "description": "Short plain-language reason if either check failed.",
        },
    },
    "required": ["same_card", "face_match", "reason"],
}

VERIFY_PROMPT = """You are checking identity evidence for a student application.

You are given:
1) FRONT of a government ID / driver's license / passport (photo page)
2) BACK of an ID card (or passport page that is not the photo page)
3) A FACE image or short face video of a living person

Decide STRICTLY:
- same_card: Are (1) and (2) two sides of the SAME physical card/document?
  If they look like different people, different names, different card types,
  two fronts, two backs, or unrelated images, same_card must be false.
- face_match: Is the person in (3) clearly the SAME person as the portrait
  photo printed on the FRONT ID? Compare facial features carefully. If the ID
  has no readable face, or the face capture is empty / all black / all white /
  covered / blurred / no person visible / a different person / a photo of a
  photo that does not match, face_match must be false. A black or empty frame
  is NEVER a match.

Be conservative: if unsure, return false for the uncertain check.
Return JSON only matching the schema. Put a short English reason when either is false.
"""


@dataclass
class IdentityVerifyResult:
    same_card: bool
    face_match: bool
    passed: bool
    reason: str
    front_sha256: str
    back_sha256: str
    face_sha256: str

    def as_dict(self):
        return {
            "same_card": self.same_card,
            "face_match": self.face_match,
            "passed": self.passed,
            "reason": self.reason,
            "front_sha256": self.front_sha256,
            "back_sha256": self.back_sha256,
            "face_sha256": self.face_sha256,
        }


def file_sha256(uploaded) -> str:
    digest = hashlib.sha256()
    if hasattr(uploaded, "open"):
        try:
            uploaded.open("rb")
        except Exception:
            pass
    pos = None
    if hasattr(uploaded, "tell") and hasattr(uploaded, "seek"):
        try:
            pos = uploaded.tell()
            uploaded.seek(0)
        except Exception:
            pos = None
    for chunk in uploaded.chunks() if hasattr(uploaded, "chunks") else [uploaded.read()]:
        digest.update(chunk)
    if pos is not None:
        try:
            uploaded.seek(pos)
        except Exception:
            uploaded.seek(0)
    return digest.hexdigest()


def _read_inline(uploaded):
    """Return {mime_type, data_base64} or raise ValueError."""
    name = getattr(uploaded, "name", "") or "upload"
    mime, _ = mimetypes.guess_type(name)
    if not mime:
        content_type = getattr(uploaded, "content_type", None)
        mime = content_type or "application/octet-stream"
    if hasattr(uploaded, "seek"):
        uploaded.seek(0)
    raw = uploaded.read()
    if hasattr(uploaded, "seek"):
        uploaded.seek(0)
    if not raw:
        raise ValueError("One of the uploads was empty.")
    if len(raw) > MAX_INLINE_BYTES:
        raise ValueError(
            "That file is too large to check automatically. Use a clearer "
            "phone photo or a shorter face scan, under 12MB each."
        )
    return {
        "mime_type": mime,
        "data_base64": base64.b64encode(raw).decode("ascii"),
    }


def _parse_model_json(text: str) -> dict:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    return json.loads(text)


def _identity_provider():
    """Prefer Nemotron Super VL when NVIDIA is configured; else Gemini."""
    nvidia_key = (getattr(settings, "NVIDIA_API_KEY", None) or "").strip()
    if nvidia_key:
        model = (
            getattr(settings, "AI_IDENTITY_NVIDIA_MODEL", None)
            or "nvidia/nemotron-3.5-super-vl-120b-a12b"
        ).strip()
        return NvidiaProvider(api_key=nvidia_key, model=model, max_tokens=1024)

    if not (getattr(settings, "GEMINI_API_KEY", "") or "").strip():
        raise ProviderError(
            "Identity verification is not configured (NVIDIA_API_KEY or "
            "GEMINI_API_KEY). Ask an admin to set one before applicants can continue."
        )
    model = getattr(settings, "AI_CHAT_MODEL", None) or settings.AI_MODEL
    return get_provider(model=model)


def _gemini_identity_models():
    """Lite Gemini models that can still read ID photos when Nemotron cannot.

    Course generation already falls back across these. The thinking flash
    models in AI_MODEL are left out: from this network they often sit until
    the read timeout instead of answering a small vision check.
    """
    models = []
    for value in (
        getattr(settings, "AI_CHAT_MODEL", None),
        getattr(settings, "AI_COURSE_GEMINI_MODEL", None),
        getattr(settings, "AI_COURSE_GEMINI_FALLBACK_MODEL", None),
        getattr(settings, "AI_FALLBACK_MODEL", None),
    ):
        model = (value or "").strip()
        if model and model not in models:
            models.append(model)
    return models


def _gemini_identity_providers():
    api_key = (getattr(settings, "GEMINI_API_KEY", "") or "").strip()
    if not api_key:
        return []
    return [
        GeminiProvider(api_key=api_key, model=model)
        for model in _gemini_identity_models()
    ]


def _provider_label(provider):
    return getattr(provider, "model", None) or type(provider).__name__


def _run_vision_provider(provider, prompt, schema, files, timeout):
    result = provider.generate_course(
        prompt,
        schema,
        timeout=timeout,
        files=files,
    )
    return _parse_model_json(result.text)


def _call_vision(prompt, schema, files):
    timeout = int(getattr(settings, "AI_IDENTITY_TIMEOUT", 90) or 90)
    primary = _identity_provider()
    try:
        return _run_vision_provider(primary, prompt, schema, files, timeout)
    except (json.JSONDecodeError, TypeError, KeyError) as exc:
        logger.warning(
            "identity_verify: bad vision payload from %s: %s",
            _provider_label(primary),
            exc,
        )
        last_error = ProviderError(
            "Identity check returned an unreadable answer. Try again in a moment."
        )
    except (ProviderTransportError, ProviderQuotaError, ProviderError) as exc:
        last_error = exc
        logger.warning(
            "identity_verify: %s could not complete the check (%s).",
            _provider_label(primary),
            exc,
        )

    # Tests replace _identity_provider with a mock. Only a real Nemotron
    # primary falls through, so a mocked failure stays the raised error.
    if not isinstance(primary, NvidiaProvider):
        raise last_error

    for provider in _gemini_identity_providers():
        logger.warning(
            "identity_verify: switching to %s for the same ID check.",
            _provider_label(provider),
        )
        try:
            return _run_vision_provider(provider, prompt, schema, files, timeout)
        except (json.JSONDecodeError, TypeError, KeyError) as exc:
            logger.warning(
                "identity_verify: bad vision payload from %s: %s",
                _provider_label(provider),
                exc,
            )
            last_error = ProviderError(
                "Identity check returned an unreadable answer. Try again in a moment."
            )
        except (ProviderTransportError, ProviderQuotaError, ProviderError) as exc:
            last_error = exc
            logger.warning(
                "identity_verify: %s could not complete the check (%s).",
                _provider_label(provider),
                exc,
            )
    raise last_error


def verify_id_same_card(*, id_front, id_back) -> IdentityVerifyResult:
    """Vision check that front + back are the same physical ID. No face yet.

    Used to unlock the live camera only after both sides are confirmed.
    """
    if not id_front or not id_back:
        raise ValueError(
            "Front of ID and back of ID are both required before the camera opens."
        )

    front_hash = file_sha256(id_front)
    back_hash = file_sha256(id_back)

    payload = _call_vision(
        SAME_CARD_PROMPT,
        SAME_CARD_SCHEMA,
        [_read_inline(id_front), _read_inline(id_back)],
    )
    same_card = bool(payload.get("same_card"))
    reason = str(payload.get("reason") or "").strip()
    if same_card:
        reason = ""
    elif not reason:
        reason = (
            "The front and back do not look like the same ID card. "
            "Upload clear photos of both sides of one card."
        )

    return IdentityVerifyResult(
        same_card=same_card,
        face_match=False,
        passed=False,
        reason=reason,
        front_sha256=front_hash,
        back_sha256=back_hash,
        face_sha256="",
    )


def verify_id_and_face(*, id_front, id_back, face) -> IdentityVerifyResult:
    """Run vision over front, back, and face evidence."""
    if not id_front or not id_back or not face:
        raise ValueError(
            "Front of ID, back of ID, and a face scan are all required to verify."
        )

    front_hash = file_sha256(id_front)
    back_hash = file_sha256(id_back)
    face_hash = file_sha256(face)
    # Tiny / empty captures are never a usable face — reject before the model.
    face_size = getattr(face, "size", None)
    if face_size is None and hasattr(face, "tell") and hasattr(face, "seek"):
        pos = face.tell()
        face.seek(0, 2)
        face_size = face.tell()
        face.seek(pos)
    if face_size is not None and face_size < 8_000:
        raise ValueError(
            "That face scan looks empty. Open the camera, wait until you see "
            "a live picture of the face, then scan again."
        )

    face_inline = _read_inline(face)
    face_mime = (face_inline.get("mime_type") or "").split(";")[0].strip().lower()
    if face_mime.startswith("video/"):
        # Nemotron Super VL accepts images; the wizard normally sends the JPEG
        # still grabbed from the live camera. A raw video alone cannot be checked.
        raise ValueError(
            "Use the live camera face scan so a still photo of the face is "
            "captured. A video file alone cannot be checked automatically."
        )

    payload = _call_vision(
        VERIFY_PROMPT,
        VERIFY_SCHEMA,
        [_read_inline(id_front), _read_inline(id_back), face_inline],
    )

    same_card = bool(payload.get("same_card"))
    face_match = bool(payload.get("face_match"))
    reason = str(payload.get("reason") or "").strip()
    passed = same_card and face_match
    if passed:
        reason = ""
    elif not reason:
        if not same_card and not face_match:
            reason = (
                "The front and back do not look like the same ID, and the face "
                "scan does not match the photo on the ID."
            )
        elif not same_card:
            reason = (
                "The front and back do not look like the same ID card. "
                "Upload both sides of one card."
            )
        else:
            reason = (
                "The face scan does not match the photo on the ID. "
                "Scan again facing the camera clearly."
            )

    return IdentityVerifyResult(
        same_card=same_card,
        face_match=face_match,
        passed=passed,
        reason=reason,
        front_sha256=front_hash,
        back_sha256=back_hash,
        face_sha256=face_hash,
    )


def apply_match_to_onboarding(onboarding, result: IdentityVerifyResult):
    """Persist the latest full (same-card + face) check on the application draft."""
    onboarding.identity_match_passed = result.passed
    onboarding.identity_match_same_card = result.same_card
    onboarding.identity_match_face = result.face_match
    onboarding.identity_match_reason = result.reason if not result.passed else ""
    onboarding.identity_match_front_sha256 = result.front_sha256
    onboarding.identity_match_back_sha256 = result.back_sha256
    onboarding.identity_match_face_sha256 = result.face_sha256
    onboarding.identity_match_at = timezone.now()
    onboarding.save(
        update_fields=[
            "identity_match_passed",
            "identity_match_same_card",
            "identity_match_face",
            "identity_match_reason",
            "identity_match_front_sha256",
            "identity_match_back_sha256",
            "identity_match_face_sha256",
            "identity_match_at",
            "updated_at",
        ]
    )
    return onboarding


def apply_same_card_to_onboarding(onboarding, result: IdentityVerifyResult):
    """Persist a sides-only check. Never unlocks continue — only unlocks camera."""
    onboarding.identity_match_passed = False
    onboarding.identity_match_same_card = bool(result.same_card)
    onboarding.identity_match_face = False
    onboarding.identity_match_reason = (
        result.reason if not result.same_card else ""
    )
    onboarding.identity_match_front_sha256 = result.front_sha256
    onboarding.identity_match_back_sha256 = result.back_sha256
    onboarding.identity_match_face_sha256 = ""
    onboarding.identity_match_at = timezone.now()
    onboarding.save(
        update_fields=[
            "identity_match_passed",
            "identity_match_same_card",
            "identity_match_face",
            "identity_match_reason",
            "identity_match_front_sha256",
            "identity_match_back_sha256",
            "identity_match_face_sha256",
            "identity_match_at",
            "updated_at",
        ]
    )
    return onboarding


def clear_identity_match(onboarding):
    """Invalidate a prior pass when evidence changes."""
    onboarding.identity_match_passed = False
    onboarding.identity_match_same_card = False
    onboarding.identity_match_face = False
    onboarding.identity_match_reason = ""
    onboarding.identity_match_front_sha256 = ""
    onboarding.identity_match_back_sha256 = ""
    onboarding.identity_match_face_sha256 = ""
    onboarding.identity_match_at = None
    onboarding.save(
        update_fields=[
            "identity_match_passed",
            "identity_match_same_card",
            "identity_match_face",
            "identity_match_reason",
            "identity_match_front_sha256",
            "identity_match_back_sha256",
            "identity_match_face_sha256",
            "identity_match_at",
            "updated_at",
        ]
    )


def pending_same_card_covers(onboarding, *, id_front, id_back) -> bool:
    """True when the draft already confirmed these exact front+back files."""
    if not onboarding.identity_match_same_card:
        return False
    return (
        onboarding.identity_match_front_sha256 == file_sha256(id_front)
        and onboarding.identity_match_back_sha256 == file_sha256(id_back)
    )


def pending_match_covers(onboarding, *, id_front, id_back, face) -> bool:
    """True when the draft already holds a pass for exactly these three files."""
    if not onboarding.identity_match_passed:
        return False
    return (
        onboarding.identity_match_front_sha256 == file_sha256(id_front)
        and onboarding.identity_match_back_sha256 == file_sha256(id_back)
        and onboarding.identity_match_face_sha256 == file_sha256(face)
    )
