from rest_framework.throttling import ScopedRateThrottle


class JoinTeamThrottle(ScopedRateThrottle):
    """Guards the public "Join our team" enquiry form.

    Shaped exactly like `partnerships.throttling.LicensingBriefingThrottle`
    and for the same reason: every request through here writes a row and
    notifies every admin, so a loose limit is a way to fill their inbox from
    one browser. Keyed by IP, with the same LocMemCache caveat — it is burst
    protection, not an authoritative limit across gunicorn workers.

    Loose enough not to refuse a real applicant, though: a university
    department, a school staffroom and a co-working space are each one
    address as far as this is concerned, and two colleagues sending an
    enquiry the same afternoon is ordinary rather than abuse.
    """

    scope = "join-team"
