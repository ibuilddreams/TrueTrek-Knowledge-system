"""The Life After 50 Mastery Pathway.

From the client's suggested-pathway list, where it is written
"Life after 50 Mastery" against "Senior Citizens, parents".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "life_after_fifty",
    "name": "The Life After 50 Mastery Pathway",
    "slug": "the-life-after-50-mastery-pathway",
    "summary": (
        "The second half, taken seriously: work, money, health, "
        "relationships and purpose, without the script that says this is a "
        "crisis."
    ),
    "description": (
        "Written for the reader whose circumstances are real rather than "
        "attitudinal. It covers work after fifty and the age discrimination "
        "that is structural rather than fixable by enthusiasm, retraining "
        "and the unadvertised route into it, money and what being behind "
        "actually calls for, health and the appointments that start to "
        "matter, friendships and a social life that has to be rebuilt "
        "deliberately, caring for parents and children at the same time, and "
        "what comes after the job. The midlife-crisis script and the "
        "contested U-shaped curve are both corrected rather than repeated, "
        "retirement, tax and benefits systems are named as one country's "
        "instance and routed to the reader's own, and being behind is never "
        "a reason to take more risk."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Senior Citizens, parents".
    #
    # The sheet leads with Senior Citizens, which this catalog has no audience
    # card for, so Parents — its second — is what it is filed under. See
    # "Audiences the sheet names that have no card" in `__init__.py`.
    "audience_slugs": [
        "parents",
    ],
    # The rung for readers exploring an alternative path, which is what a second
    # career at fifty is.
    "ladder_tier_names": ["The Pathfinder"],
    # The catalog's foundational category, beside the family and life-skills
    # courses.
    "category": "Foundation",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51072,
    # A 3:2 crop of athletic-3.jpg ("Male Fitness"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-life-after-fifty.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
