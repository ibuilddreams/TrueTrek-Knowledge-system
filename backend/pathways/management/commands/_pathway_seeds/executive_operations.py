"""The Executive Operations & Scaling a Small Business Pathway.

From the client's suggested-pathway list, where it is written "Executive
Operations & Scaling a Small Business" against "Entrepreneurs, Coaches
(Program Directors)".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "executive_operations",
    "name": "The Executive Operations & Scaling a Small Business Pathway",
    "slug": "the-executive-operations-scaling-a-small-business-pathway",
    "summary": (
        "Running the business once it works: the systems, hiring, money and "
        "decisions that take a small operation from the founder doing "
        "everything to a team that does not need them in the room."
    ),
    "description": (
        "For the founder or programme director whose problem has stopped "
        "being whether anybody wants it. It covers operating rhythms and the "
        "numbers worth watching weekly, documenting work so somebody else "
        "can do it, hiring the first employees and managing them fairly, "
        "delegation, pricing and margin at a larger size, suppliers and "
        "cash, and the point at which growing faster costs more than it "
        "returns. Employment questions are routed to the law where each "
        "employee actually works, and procedural fairness comes before any "
        "dismissal."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Entrepreneurs, Coaches (Program Directors)".
    #
    # The sheet's "Coaches (Program Directors)" is why Institutions & Academies
    # is on it as well: a programme director running an academy is the reader
    # that qualifier names, and that card is where an organisation looks.
    "audience_slugs": [
        "entrepreneurs",
        "coaches",
        "institutions-academies",
    ],
    # The rung's own audience is "High-Level Corporate Executives, Founders, and
    # Business Leaders".
    "ladder_tier_names": ["The Business Elite Level"],
    # The catalog's career and business category, beside the Entrepreneur
    # courses this one picks up from.
    "category": "Professional",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51062,
    # A 3:2 crop of professional-2.jpg ("Business Team"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-executive-operations.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
