"""The Nonprofit, Foundation & Community Impact Leadership Pathway.

From the client's suggested-pathway list, where it is written "Nonprofit,
Foundation & Community Impact Leadership" against "Athletes, Coaches,
Entrepreneurs, Senior Citizens".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "nonprofit_impact",
    "name": "The Nonprofit, Foundation & Community Impact Leadership Pathway",
    "slug": "the-nonprofit-foundation-community-impact-leadership-pathway",
    "summary": (
        "Starting and running something that gives back: a nonprofit or a "
        "foundation, the duties that come with it, and the difference "
        "between impact and publicity."
    ),
    "description": (
        "For the athlete, coach or founder who wants to put something back "
        "into the place they came from. It covers choosing between a "
        "charity, a foundation and simply giving, what registering one "
        "actually commits a person to, trustees and governance, fundraising "
        "and grants, measuring whether the work changes anything, and the "
        "reporting a funded programme is held to. Charity law differs "
        "completely by country, so every requirement is routed to the "
        "reader's own regulator — and one rule runs through all of it: the "
        "people a programme helps are never photographed or identified for "
        "the giver's benefit."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Athletes, Coaches, Entrepreneurs, Senior Citizens".
    #
    # The sheet also names Senior Citizens, which this catalog has no audience
    # card for — see "Audiences the sheet names that have no card" in
    # `__init__.py`.
    "audience_slugs": [
        "student-athletes",
        "entrepreneurs",
        "coaches",
    ],
    "ladder_tier_names": ["The Business Elite Level", "The Elite Level"],
    # The catalog's money, wealth and legacy category, where the Financial
    # Literacy courses sit. A foundation is what somebody does with the money
    # that curriculum is about.
    "category": "Legacy & Family Offices",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51059,
    # A 3:2 crop of coaches-mentors-4.jpg ("Colorrun Rainbowrun"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-nonprofit-impact.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
