"""The Assistant Coaching Mastery Pathway.

From the client's suggested-pathway list, where it is written
"Assistant Coaching Mastery" against "Coaches, Athletes, Parents".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "assistant_coaching",
    "name": "The Assistant Coaching Mastery Pathway",
    "slug": "the-assistant-coaching-mastery-pathway",
    "summary": (
        "The job beside the head coach: running a session, holding a "
        "standard, backing a decision you disagreed with, and knowing "
        "exactly where your authority ends."
    ),
    "description": (
        "The assistant is the coach an athlete usually talks to first, and "
        "the one most likely to be handed responsibility with no training "
        "behind it. It covers the role and its limits, running a session "
        "well, communicating with athletes and with the head coach, handling "
        "a disagreement privately rather than in front of a squad, covering "
        "a colleague's session, developing towards a head role, and the "
        "parts of the job that are never delegated. Safeguarding is named in "
        "the first module rather than deferred: an assistant holds power "
        "over minors, the duty of care comes before the sport, and the duty "
        "to report another adult's conduct is never weighed against the "
        "season, the club or a friendship. What checks, training and codes "
        "of conduct are required differ by country, sport and governing "
        "body, so each is routed to the coach's own."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Coaches, Athletes, Parents".
    "audience_slugs": [
        "coaches",
        "student-athletes",
        "parents",
    ],
    # The rung The Coaches' Talent Development pathway already hangs off, which
    # is the bundle this one sits beside.
    "ladder_tier_names": ["Critical Thinking"],
    # Where The Coaching Pathway's courses already sit, and the photograph pool
    # this one's courses will draw from.
    "category": "Coaches & Mentors",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51067,
    # A 3:2 crop of coaches-mentors-2.jpg ("Hobbies Sports"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-assistant-coaching.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
