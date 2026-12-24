"""The International & Global Opportunities Pathway.

From the client's suggested-pathway list, where it is written "International
Pathways & Global Opportunities" against "Athletes, Coaches, Entrepreneurs,
Students".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "international_opportunities",
    "name": "The International & Global Opportunities Pathway",
    "slug": "the-international-global-opportunities-pathway",
    "summary": (
        "Playing, studying, working and building abroad: what each route "
        "actually requires, and how to find that out for your own "
        "nationality rather than from a forum."
    ),
    "description": (
        "For the athlete offered a contract overseas, the student looking at "
        "a university in another country and the founder selling into one. "
        "It covers finding and judging an opportunity, the paperwork each "
        "route runs on, money and tax across borders, language, health cover "
        "and housing, culture and isolation, and getting home again. Nothing "
        "here states an entry requirement as fact: every one is routed to "
        "the destination government's own site, for the reader's own "
        "nationality and dated, and an agent, an agency or a relative is a "
        "lead rather than an authority. Anything guaranteed is the warning, "
        "not the offer."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Athletes, Coaches, Entrepreneurs, Students".
    #
    # The sheet calls it "International Pathways & Global Opportunities"; the
    # word "Pathways" is dropped here only so the name does not read
    # "Pathways … Pathway".
    "audience_slugs": [
        "student-athletes",
        "coaches",
        "entrepreneurs",
        "cool-nerds",
    ],
    "ladder_tier_names": ["The Career Launchpad", "The Elite Level"],
    # The catalog's career and business category: every route this covers —
    # playing, studying, working, selling — is somebody's career decision.
    "category": "Professional",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51064,
    # A 3:2 crop of ai-digital-skills-4.jpg ("Woman Working"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-international-opportunities.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
