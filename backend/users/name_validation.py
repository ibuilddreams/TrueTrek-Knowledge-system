"""Person-name rules for public signup (and shared create forms).

G-007: names must not start with a digit and must not contain markup such as
`<script>alert(1)</script>`. Digits *after* letters are allowed (e.g. Ali2).
Letters (any language Python considers alpha), digits after the first letter,
spaces, hyphens, apostrophes and periods are fine.
"""

from __future__ import annotations

import re

from rest_framework.exceptions import ValidationError

NAME_MAX_LENGTH = 150
_FORBIDDEN_MARKUP = re.compile(r"""[<>{}[\]\\/;=`$"*]""")


def validate_person_name(value, *, field_label="Name"):
    """Return a stripped name, or raise ValidationError."""
    if value is None:
        raise ValidationError(f"{field_label} is required.")
    name = str(value).strip()
    if not name:
        raise ValidationError(f"{field_label} is required.")
    if len(name) > NAME_MAX_LENGTH:
        raise ValidationError(
            f"{field_label} must be {NAME_MAX_LENGTH} characters or fewer."
        )
    if _FORBIDDEN_MARKUP.search(name):
        raise ValidationError(
            f"{field_label} can only use letters — no special characters."
        )
    if name[0].isdigit():
        raise ValidationError(f"{field_label} cannot start with a number.")
    if not name[0].isalpha():
        raise ValidationError(f"Enter a valid {field_label.lower()} using letters.")
    for ch in name[1:]:
        if not (ch.isalpha() or ch.isdigit() or ch in " -'."):
            raise ValidationError(
                f"{field_label} can only use letters, and numbers after letters."
            )
    return name
