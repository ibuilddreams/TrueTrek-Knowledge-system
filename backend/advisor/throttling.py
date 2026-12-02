from rest_framework.throttling import ScopedRateThrottle


class AdvisorChatThrottle(ScopedRateThrottle):
    """Guards a public, unauthenticated endpoint — the first throttle in this
    codebase keying off IP address rather than an authenticated user. Burst
    protection only, same LocMemCache caveat as
    ai_courses.throttling.AIGenerationThrottle (no CACHES setting, so this isn't
    authoritative across the 3 gunicorn workers)."""

    scope = "advisor-chat"


class AdvisorInquiryThrottle(ScopedRateThrottle):
    """Guards the public homepage question form.

    Far tighter than the chat throttle above, because every request through
    here **writes a row and notifies a real person**: a loose limit is a way to
    fill an advisor's inbox from one browser. Keyed by IP for the same reason
    and with the same LocMemCache caveat — it is burst protection, not an
    authoritative limit across gunicorn workers.
    """

    scope = "advisor-inquiry"
