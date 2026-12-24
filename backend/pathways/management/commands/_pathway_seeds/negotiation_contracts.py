"""The High-Stakes Negotiation & Contract Mastery Pathway.

From the client's suggested-pathway list, where it is written
"High-Stakes Negotiation & Contract Mastery" against "Athletes, Coaches, Entrepreneurs".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "negotiation_contracts",
    "name": "The High-Stakes Negotiation & Contract Mastery Pathway",
    "slug": "the-high-stakes-negotiation-contract-mastery-pathway",
    "summary": (
        "Reading a contract, knowing what is negotiable, and holding a "
        "position without burning the relationship on the other side of the "
        "table."
    ),
    "description": (
        "For the athlete signing, the coach being hired and the founder "
        "closing a deal. It covers preparation and leverage, what a term "
        "sheet is really saying, the clauses that decide what happens when "
        "things go wrong, exclusivity, termination and renewal, negotiating "
        "pay and equity, and what to do when the other side is more "
        "experienced and better advised. Where persuasion stops and "
        "misrepresentation begins is part of the course rather than a caveat "
        "on it, no jurisdiction's rule is named as universal, and nothing is "
        "signed or filed without a qualified professional where the "
        "counterparty actually is."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Athletes, Coaches, Entrepreneurs".
    "audience_slugs": [
        "student-athletes",
        "coaches",
        "entrepreneurs",
    ],
    # Critical Thinking's audience is "High-Stakes Decision-Makers Across All
    # Domains", which is what the sheet's own title says this is.
    "ladder_tier_names": ["The Elite Level", "The Business Elite Level", "Critical Thinking"],
    # The catalog's career and business category, where the CEO, Branding and
    # Entrepreneur courses already sit.
    "category": "Professional",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51061,
    # A 3:2 crop of professional-4.jpg ("Work Business"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-negotiation-contracts.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
