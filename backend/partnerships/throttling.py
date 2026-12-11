from rest_framework.throttling import ScopedRateThrottle


class LicensingBriefingThrottle(ScopedRateThrottle):
    """Guards the public "For schools" briefing form.

    Shaped exactly like `advisor.throttling.AdvisorInquiryThrottle` and for
    the same reason: every request through here writes a row and notifies
    every admin, so a loose limit is a way to fill their inbox from one
    browser. Keyed by IP, with the same LocMemCache caveat — it is burst
    protection, not an authoritative limit across gunicorn workers.

    Loose enough not to refuse a real school, though: a district office sits
    behind one address, and two colleagues sending the same enquiry an hour
    apart is ordinary.
    """

    scope = "licensing-briefing"
