"""HTTP(S) URLs as this product collects them.

Applicants and teachers often paste ``linkedin.com/in/you`` or ``www.site.com``
without a scheme. Django's ``URLField`` and the browser both refuse that shape,
so every URL field used to reject with "enter a valid URL". Prefacing a missing
scheme with ``https://`` is what the form should have done instead — the same
value, just completable. Already-schemed values are left alone; blank stays
blank.

The frontend half is ``frontend/src/lib/urls.js``. Change one and the other
needs the same edit.
"""

from __future__ import annotations

import re

_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def ensure_https_url(value: str | None) -> str:
    """``value`` with a missing scheme filled in as ``https://``.

    Leaves blank alone. Leaves an existing scheme alone (including ``http://``).
    A leading ``//`` (protocol-relative) becomes ``https:``.
    """
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    if _SCHEME_RE.match(cleaned):
        return cleaned
    if cleaned.startswith("//"):
        return f"https:{cleaned}"
    return f"https://{cleaned}"


def apply_https_urls(data, fields):
    """Copy ``data`` with the named fields run through :func:`ensure_https_url`.

    Used from serializer ``to_internal_value`` **before** ``URLField`` runs, so
    a paste without a scheme is accepted rather than refused. Non-string values
    (and missing keys) are left alone.

    Multipart ``QueryDict`` / ``MultiValueDict`` values are flattened to the
    last scalar (including uploaded files) so FileField and BooleanField see
    the same shapes JSON sends — ``dict(querydict)`` would wrap every value in
    a list and break the update.
    """
    if data is None:
        return data
    if hasattr(data, "getlist"):
        out = {key: data.get(key) for key in data.keys()}
    elif hasattr(data, "copy"):
        out = data.copy()
    else:
        out = dict(data)
    for field in fields:
        if field not in out:
            continue
        value = out.get(field)
        if isinstance(value, str):
            out[field] = ensure_https_url(value)
    return out
