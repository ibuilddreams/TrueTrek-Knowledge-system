"""The New Parent Mastery Pathway.

From the client's suggested-pathway list, where it is written
"Becoming a New Parent Mastery" against "Parents, entrepreneurs".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "new_parent",
    "name": "The New Parent Mastery Pathway",
    "slug": "the-new-parent-mastery-pathway",
    "summary": (
        "The first two years: what actually has to be done, what can wait, "
        "and the help that exists for the part nobody photographs."
    ),
    "description": (
        "For the parent who has just arrived at this, and for the founder "
        "trying to hold a business together at the same time. It covers "
        "preparing for a birth and the plans that survive it, the first "
        "weeks, feeding and sleep without a doctrine attached, what a baby "
        "costs and the leave and support that exist, the relationship "
        "between the parents, returning to work, and the mental health of "
        "both of them — which is where this pathway's most load-bearing "
        "handover sits, because postnatal depression is common, treatable "
        "and routinely missed. It gives no clinical advice: every health "
        "question goes to the reader's own midwife, health visitor or "
        "doctor, and entitlements are routed to the reader's own country."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Parents, entrepreneurs".
    #
    # The sheet calls it "Becoming a New Parent Mastery"; the name is tidied
    # here the way the catalog's other sheet entries were, and kept distinct from
    # The Parent Pathway, which is about a school-age child. Entrepreneurs is on
    # it because the sheet names it: a founder holding a business together around
    # a newborn is a reader this is written for.
    "audience_slugs": [
        "parents",
        "entrepreneurs",
    ],
    "ladder_tier_names": ["The Parent Playbook"],
    # Where The Parent Pathway's own courses sit (PAR-101 onwards).
    "category": "Foundation",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51071,
    # A 3:2 crop of legacy-1.jpg ("Mother Child"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-new-parent.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
