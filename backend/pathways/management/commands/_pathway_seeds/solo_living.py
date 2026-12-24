"""The Solo Living, Independence & Life-Admin Mastery Pathway.

From the client's suggested-pathway list, where it is written
"Solo Living, Independence & Life-Admin Mastery" against "Students, Senior
Citizens".

Marked green on that list, which the client's note says means a free
trailer-style preview for visitors — alongside Mental Toughness and Health &
Wellness. Nothing here implements that; it is a property of the first piece of
curriculum, which this pathway does not have yet.

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "solo_living",
    "name": "The Solo Living, Independence & Life-Admin Mastery Pathway",
    "slug": "the-solo-living-independence-life-admin-mastery-pathway",
    "summary": (
        "Living on your own and keeping it running: the rent, the bills, the "
        "forms, the appointments and the admin nobody is taught and "
        "everybody is assumed to know."
    ),
    "description": (
        "The first flat and everything that comes with it. It covers finding "
        "somewhere to live and reading the lease, deposits and what a "
        "landlord may and may not do, bills and the utilities behind them, "
        "insurance, registering with a doctor and a dentist, food and "
        "cooking for one, repairs, the paperwork a person needs when "
        "something goes wrong, and the loneliness nobody warns about. "
        "Tenancy, benefits and consumer rules differ completely by country, "
        "so each is routed to the reader's own authority and to the free "
        "advice services that exist where they live."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Students, Senior Citizens".
    #
    # The sheet also names Senior Citizens, which this catalog has no audience
    # card for — see "Audiences the sheet names that have no card" in
    # `__init__.py`.
    "audience_slugs": [
        "cool-nerds",
        "parents",
    ],
    "ladder_tier_names": ["The Pathfinder", "The Career Launchpad"],
    # The catalog's Vocational category, where the Athlete Life Skills courses
    # sit: the life around a career rather than the career itself.
    "category": "Vocational",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51065,
    # A 3:2 crop of legacy-family-offices-3.jpg ("Calculator Numbers"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-solo-living.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
