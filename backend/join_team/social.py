"""The social profiles somebody may attach to a "Join our team" enquiry, and
the two pieces of tidying every link on that form goes through.

**Why LinkedIn is not on this list.** It has a column of its own
(`models.TeamEnquiry.linkedin_url`) because it is the one profile a reviewer
looks for every time — a CV with dates, a work history and other people's
endorsements on it — and because the admin email names it on its own line.
Allowing it here as well would let one enquiry carry two different LinkedIn
addresses with nothing to say which is the real one, so
`serializers.SocialLinkSerializer` refuses it and
`frontend/src/data/joinTeam.js` leaves it off the picker for the same reason.

**Nothing here is read as evidence of anything.** A link somebody typed into
a public form is a lead for the person reading the enquiry, exactly as
`teacher_onboarding.TeachingPlatform` is a lead until a reviewer opens it;
the checking happens in the application that follows, not here.
"""

import re

from rest_framework import serializers

#: Where somebody may say they already publish. `OTHER` is last and is not a
#: catch-all for LinkedIn (see the module docstring) — it is for the next
#: network nobody has heard of yet, which is why the label asks for the name.
SOCIAL_PLATFORMS = (
    ("X", "X (Twitter)"),
    ("INSTAGRAM", "Instagram"),
    ("YOUTUBE", "YouTube"),
    ("TIKTOK", "TikTok"),
    ("FACEBOOK", "Facebook"),
    ("GITHUB", "GitHub"),
    ("SUBSTACK", "Substack or a blog"),
    ("WEBSITE", "Personal website"),
    ("OTHER", "Somewhere else"),
)

SOCIAL_PLATFORM_VALUES = tuple(value for value, _label in SOCIAL_PLATFORMS)
SOCIAL_PLATFORM_LABELS = dict(SOCIAL_PLATFORMS)

#: How many profiles one enquiry may carry. Not a judgement about how many
#: anybody should have: it is the cap that stops a form post from writing an
#: unbounded list into a JSON column, and it is comfortably more than the
#: handful a reviewer will actually open.
MAX_SOCIAL_LINKS = 6

#: How long one link may be. `URLField`'s own default is 200, which real
#: profile URLs with a tracking tail on them exceed.
MAX_URL_LENGTH = 500

_HAS_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")


def normalize_url(value):
    """Trim a pasted link and give it a scheme if it has none.

    People paste `linkedin.com/in/dana` far more often than they paste
    `https://linkedin.com/in/dana`, and Django's `URLValidator` rejects the
    first outright. Refusing a correct profile over a missing `https://` is
    the kind of error that loses the enquiry rather than improving it, so the
    scheme is added here before anything validates the result.

    Anything that already carries a scheme is left exactly as it was — including
    one we would not accept, so `http://` stays `http://` and
    `mailto:dana@example.com` is still refused by the validator rather than
    quietly turned into something else.
    """
    text = (value or "").strip()
    if not text or _HAS_SCHEME.match(text):
        return text
    return f"https://{text}"


class NormalizedUrlField(serializers.URLField):
    """A `URLField` that runs `normalize_url` over what was typed first.

    It has to be a field rather than a `validate_<name>` method: DRF runs a
    field's own validation inside `to_internal_value`, so by the time a
    `validate_linkedin_url` hook sees the value the scheme-less version has
    already been refused.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", MAX_URL_LENGTH)
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        if isinstance(data, str):
            data = normalize_url(data)
        return super().to_internal_value(data)


def describe_social_link(link):
    """One link as a line in the admin's email — "Instagram: https://…".

    Reads the label off `SOCIAL_PLATFORM_LABELS` rather than printing the
    stored value, so the mail says "X (Twitter)" where the row says "X".
    """
    platform = link.get("platform", "")
    label = SOCIAL_PLATFORM_LABELS.get(platform, platform or "Link")
    return f"{label}: {link.get('url', '')}"
