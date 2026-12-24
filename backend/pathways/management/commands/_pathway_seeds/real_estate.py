"""The Real Estate, Cash Flow & Property Stewardship Pathway.

From the client's suggested-pathway list, where it is written "Real Estate,
Cash Flow & Property Stewardship" against "Athletes, Entrepreneurs, Senior
Citizens".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "real_estate",
    "name": "The Real Estate, Cash Flow & Property Stewardship Pathway",
    "slug": "the-real-estate-cash-flow-property-stewardship-pathway",
    "summary": (
        "Property as something owned and looked after rather than traded: "
        "buying, renting out, financing, maintaining and eventually passing "
        "on."
    ),
    "description": (
        "A practical course in property for somebody whose money arrives in "
        "uneven amounts. It covers the first home, what a mortgage really "
        "costs over its life, buying to rent and what being a landlord "
        "involves, cash flow and vacancy, repairs and the reserve that pays "
        "for them, insurance and tax, and holding property through a "
        "downturn. It is financial education and not financial advice: no "
        "lender, product, rate or market figure is named or quoted as "
        "current, and every real decision is routed to a qualified "
        "professional and to the rules of the country and state the property "
        "is actually in."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Athletes, Entrepreneurs, Senior Citizens".
    #
    # The sheet also names Senior Citizens, which this catalog has no audience
    # card for — see "Audiences the sheet names that have no card" in
    # `__init__.py`.
    "audience_slugs": [
        "student-athletes",
        "entrepreneurs",
    ],
    "ladder_tier_names": ["The Elite Level", "The Business Elite Level"],
    # The catalog's money, wealth and legacy category, beside the Financial
    # Literacy courses this one assumes.
    "category": "Legacy & Family Offices",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51060,
    # A 3:2 crop of legacy-family-offices-4.jpg ("Office Work"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-real-estate.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
