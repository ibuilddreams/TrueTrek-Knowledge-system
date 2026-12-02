"""Validation for the Brand Kit builder — answers in, provider payload out.

Two halves, both guarding the same rule from opposite directions.

Going in, `validate_questionnaire_answers` walks `questionnaire.QUESTION_STEPS`
rather than a hand-written list of keys, so a question added there is validated
without a second edit, and reports every bad field at once (a wizard that
rejects one field per round trip is a wizard nobody finishes).

Coming back, `normalize_kit_payload` repairs the provider's answer the way
`validators.normalize_review_payload` repairs a review — never trusting it
straight — and does one thing more. **The numbers and the contact details are
taken from the athlete's own answers and written over whatever the model
returned.** A follower count, an email address or a phone number on a media kit
sent to a real business cannot be allowed to depend on a model behaving: the
prompt forbids inventing them and this makes it structurally impossible for the
two most dangerous classes of invention — an inflated audience and a contact
detail nobody owns — to reach the page at all.

`normalize_matches_payload` does the equivalent for sponsor matching: it
redacts any email address, phone number or link that is not one of the
athlete's own, because a contact detail a model invented is a teenager writing
to a stranger.
"""

import re

from django.core.validators import EmailValidator, URLValidator
from rest_framework import serializers

from .questionnaire import (
    MAX_SOCIAL_ACCOUNTS,
    QUESTION_STEPS,
    SOCIAL_ACCOUNT_FIELDS,
    SOCIAL_ACCOUNTS_KEY,
)
from .sponsor_prompts import SAFETY_NOTES

#: Used when the model returns no usable palette. The kit still has to print.
DEFAULT_PALETTE = [
    {"name": "Ink", "hex": "#14181F"},
    {"name": "Signal", "hex": "#1D4ED8"},
    {"name": "Paper", "hex": "#F4F5F7"},
]

_HEX_COLOR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_EMAIL_IN_TEXT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_URL_IN_TEXT = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# Deliberately a strict shape rather than "ten digits somewhere". A loose
# pattern eats "2024 2025 2026" out of an achievements line; the model is
# already told not to write a phone number, so this is a backstop and is
# allowed to miss an exotic format rather than mangle real copy.
_PHONE_IN_TEXT = re.compile(
    r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}"
)

REDACTION = "[removed]"


# ---------------------------------------------------------------------------
# Going in: the questionnaire
# ---------------------------------------------------------------------------

def _clean_social_accounts(value, errors):
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        errors[SOCIAL_ACCOUNTS_KEY] = ["Send your social platforms as a list."]
        return []

    rows = []
    for raw in value[: MAX_SOCIAL_ACCOUNTS + 1]:
        if not isinstance(raw, dict):
            continue
        row = {}
        for key, limit in SOCIAL_ACCOUNT_FIELDS.items():
            row[key] = str(raw.get(key) or "").strip()[:limit]
        # A row the student started and abandoned is dropped rather than
        # rejected — the form adds an empty row the moment you press "Add".
        if not any(row.values()):
            continue
        if not row["platform"]:
            errors[SOCIAL_ACCOUNTS_KEY] = ["Choose a platform for every account you add."]
            return []
        rows.append(row)

    if len(rows) > MAX_SOCIAL_ACCOUNTS:
        errors[SOCIAL_ACCOUNTS_KEY] = [f"Add at most {MAX_SOCIAL_ACCOUNTS} platforms."]
        return []

    return rows


def _clean_scalar(field, value, errors):
    key = field["key"]
    text = str(value or "").strip()
    limit = field.get("max_length")

    if not text:
        if field.get("required"):
            errors[key] = [f"{field['label']} is required."]
        return ""

    if limit and len(text) > limit:
        errors[key] = [f"{field['label']} must be {limit} characters or fewer."]
        return text[:limit]

    if field["type"] == "email":
        try:
            EmailValidator()(text)
        except Exception:  # noqa: BLE001 - Django raises its own ValidationError
            errors[key] = ["Enter a valid email address."]
    elif field["type"] == "url":
        candidate = text if "://" in text else f"https://{text}"
        try:
            URLValidator()(candidate)
        except Exception:  # noqa: BLE001
            errors[key] = ["Enter a valid link, or leave this blank."]
        else:
            text = candidate

    return text


def validate_questionnaire_answers(answers):
    """Returns the cleaned answers, or raises with every problem at once.

    Keys that are not questions are dropped rather than rejected: the payload
    is whatever the form sent, and a stale key left behind by a question that
    was removed is not the student's problem.
    """
    if not isinstance(answers, dict):
        raise serializers.ValidationError({"answers": ["Send your answers as an object."]})

    cleaned = {}
    errors = {}

    for step in QUESTION_STEPS:
        for field in step["fields"]:
            key = field["key"]
            if key == SOCIAL_ACCOUNTS_KEY:
                cleaned[key] = _clean_social_accounts(answers.get(key), errors)
                continue
            cleaned[key] = _clean_scalar(field, answers.get(key), errors)

    if errors:
        raise serializers.ValidationError(errors)

    return cleaned


def first_incomplete_step(answers):
    """The id of the earliest step still missing a required answer, or None.

    Used by the wizard to drop a returning student back where they stopped
    instead of on step one.
    """
    for step in QUESTION_STEPS:
        for field in step["fields"]:
            if not field.get("required"):
                continue
            if not str(answers.get(field["key"]) or "").strip():
                return step["id"]
    return None


# ---------------------------------------------------------------------------
# Coming back: the generated kit
# ---------------------------------------------------------------------------

def _text(value, limit=2000):
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _string_list(value, limit=240, maximum=12):
    if isinstance(value, dict):
        value = next((v for v in value.values() if isinstance(v, list)), [])
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        if isinstance(item, dict):
            item = item.get("title") or item.get("text") or item.get("detail")
        text = _text(item, limit)
        if text:
            items.append(text)
    return items[:maximum]


def _title_detail_list(value, maximum=8):
    """[{title, detail}], tolerating the two shapes a model drifts into — a
    list of bare strings, and the real list nested one level down. Same
    tolerance `validators._clean_entries` has, for the same reason."""
    if isinstance(value, dict):
        value = next((v for v in value.values() if isinstance(v, list)), [])
    if not isinstance(value, list):
        return []

    entries = []
    for item in value:
        if isinstance(item, str):
            title, detail = _text(item, 120), ""
        elif isinstance(item, dict):
            title = _text(item.get("title") or item.get("name"), 120)
            detail = _text(item.get("detail") or item.get("description"), 600)
        else:
            continue
        if not title and not detail:
            continue
        entries.append({"title": title or detail[:60], "detail": detail})
    return entries[:maximum]


def _packages(value, maximum=4):
    if not isinstance(value, list):
        return []
    packages = []
    for item in value:
        if not isinstance(item, dict):
            continue
        name = _text(item.get("name"), 80)
        if not name:
            continue
        packages.append(
            {
                "name": name,
                "description": _text(item.get("description"), 400),
                "includes": _string_list(item.get("includes"), limit=200, maximum=8),
            }
        )
    return packages[:maximum]


def _palette(value):
    if not isinstance(value, list):
        return list(DEFAULT_PALETTE)
    colors = []
    for item in value:
        if not isinstance(item, dict):
            continue
        hex_value = _text(item.get("hex"), 9)
        if not _HEX_COLOR.match(hex_value):
            continue
        colors.append({"name": _text(item.get("name"), 40) or hex_value, "hex": hex_value.upper()})
    return colors[:4] or list(DEFAULT_PALETTE)


def _social_platforms_from_answers(answers):
    """The audience numbers, taken from the athlete and not from the model.

    This is the one place the no-invention rule is enforced rather than
    instructed. Whatever the provider returned for `social_platforms` is
    discarded — these rows are the athlete's own answers, so an inflated
    follower count cannot reach a sponsor's inbox even if the model ignores
    every instruction it was given.
    """
    rows = answers.get(SOCIAL_ACCOUNTS_KEY)
    if not isinstance(rows, list):
        return []

    platforms = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        platform = str(row.get("platform") or "").strip()
        if not platform:
            continue
        platforms.append(
            {
                "platform": platform,
                "handle": str(row.get("handle") or "").strip(),
                "followers": str(row.get("followers") or "").strip(),
                "engagement": str(row.get("engagement") or "").strip(),
            }
        )
    return platforms[:MAX_SOCIAL_ACCOUNTS]


def _sport_line_from_answers(answers, fallback=""):
    """The line under the athlete's name, built from their own answers.

    Composed here rather than taken from the model for two reasons. It is pure
    formatting of four answers, so there is nothing for a model to add; and
    left to the model it drops the **sport** — the single most important word
    on a sponsorship media kit — whenever the athlete also gave a position,
    which is how a real kit came out reading "2 · Class of 2026 · la".

    The model's own line is kept only as a fallback for a kit whose answers
    give none of the four.
    """
    sport = str(answers.get("sport") or "").strip()
    position = str(answers.get("position") or "").strip()
    year = str(answers.get("graduation_year") or "").strip()
    location = str(answers.get("location") or "").strip()

    parts = [part for part in (sport, position) if part]
    if year:
        # "Class of 2027" unless they already wrote it that way.
        parts.append(year if not year.isdigit() else f"Class of {year}")
    if location:
        parts.append(location)

    return " · ".join(parts)[:255] or fallback


def _contact_from_answers(answers, platforms):
    """Contact details, likewise taken from the athlete rather than the model.

    The phone number is included only because the athlete typed one — the
    questionnaire makes it optional for exactly this reason, and an empty
    answer must never be helpfully filled in.
    """
    socials = [
        f"{row['platform']}: {row['handle']}" if row.get("handle") else row["platform"]
        for row in platforms
    ]
    return {
        "email": str(answers.get("email") or "").strip(),
        "phone": str(answers.get("phone") or "").strip(),
        "website": str(answers.get("website") or "").strip(),
        "socials": socials,
    }


def normalize_kit_payload(payload, *, answers):
    """Turns a raw provider payload into exactly the fields `BrandKit` stores.

    Raises only when the payload is not an object at all, which means the call
    genuinely failed; everything else degrades into a thinner but honest kit.
    """
    if not isinstance(payload, dict):
        raise ValueError("The kit builder returned an unexpected response.")

    platforms = _social_platforms_from_answers(answers)

    return {
        "athlete_name": _text(payload.get("athlete_name"), 160)
        or str(answers.get("full_name") or "").strip()[:160],
        "tagline": _text(payload.get("tagline"), 255),
        "sport_line": _sport_line_from_answers(
            answers, fallback=_text(payload.get("sport_line"), 255)
        ),
        "bio": _text(payload.get("bio"), 1200),
        "brand_pillars": _title_detail_list(payload.get("brand_pillars"), maximum=4),
        "brand_voice": _text(payload.get("brand_voice"), 600),
        "color_palette": _palette(payload.get("color_palette")),
        "achievements": _string_list(payload.get("achievements"), maximum=10),
        "academics": _string_list(payload.get("academics"), maximum=8),
        "audience_summary": _text(payload.get("audience_summary"), 900),
        "audience_demographics": _text(payload.get("audience_demographics"), 600),
        "social_platforms": platforms,
        "value_proposition": _text(payload.get("value_proposition"), 900),
        "deliverables": _title_detail_list(payload.get("deliverables"), maximum=6),
        "packages": _packages(payload.get("packages")),
        "call_to_action": _text(payload.get("call_to_action"), 500),
        "contact": _contact_from_answers(answers, platforms),
        "gaps_to_fill": _string_list(payload.get("gaps_to_fill"), limit=400, maximum=8),
    }


# ---------------------------------------------------------------------------
# Coming back: the sponsor matches
# ---------------------------------------------------------------------------

def allowed_contact_values(kit):
    """The athlete's own contact details — the only ones allowed to survive
    redaction, because they are the only ones anybody verified."""
    contact = kit.contact if isinstance(kit.contact, dict) else {}
    return {
        str(value).strip().lower()
        for value in (contact.get("email"), contact.get("phone"), contact.get("website"))
        if str(value or "").strip()
    }


def redact_invented_contacts(text, allowed):
    """Removes any email address, phone number or link the athlete does not own.

    The prompt forbids producing one; this is what makes that a guarantee
    rather than a hope. A redaction is visible (`[removed]`) rather than
    silent, so a student who sees one knows a detail was dropped instead of
    quietly reading past an address that was never there.
    """
    if not text:
        return ""

    def _sub(match):
        value = match.group(0)
        return value if value.strip().lower().rstrip(".,);") in allowed else REDACTION

    for pattern in (_EMAIL_IN_TEXT, _URL_IN_TEXT, _PHONE_IN_TEXT):
        text = pattern.sub(_sub, text)
    return text


def normalize_matches_payload(payload, *, kit):
    """Repairs the matcher's answer and strips anything it should not have said."""
    if not isinstance(payload, dict):
        raise ValueError("The sponsor matcher returned an unexpected response.")

    allowed = allowed_contact_values(kit)

    def clean(value, limit):
        return redact_invented_contacts(_text(value, limit), allowed)

    matches = []
    raw_matches = payload.get("matches")
    if isinstance(raw_matches, dict):
        raw_matches = next((v for v in raw_matches.values() if isinstance(v, list)), [])
    if isinstance(raw_matches, list):
        for item in raw_matches:
            if not isinstance(item, dict):
                continue
            business_type = clean(item.get("business_type") or item.get("name"), 120)
            if not business_type:
                continue
            matches.append(
                {
                    "business_type": business_type,
                    "why_fit": clean(item.get("why_fit"), 700),
                    "pitch_angle": clean(item.get("pitch_angle"), 500),
                    "deliverables": [
                        redact_invented_contacts(entry, allowed)
                        for entry in _string_list(item.get("deliverables"), limit=240, maximum=5)
                    ],
                    "where_to_find": clean(item.get("where_to_find"), 700),
                    "outreach_subject": clean(item.get("outreach_subject"), 160),
                    "outreach_body": clean(item.get("outreach_body"), 2500),
                }
            )

    return {
        "headline": clean(payload.get("headline"), 900),
        "matches": matches[:8],
        # Ours, never the model's — see sponsor_prompts.SAFETY_NOTES.
        "safety_notes": list(SAFETY_NOTES),
    }
