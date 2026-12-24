"""The Good Spouse & Marriage Mastery Pathway.

From the client's suggested-pathway list, where it is written
"Good Spouse & Marriage mastery" against "Parents, senior citizens".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "marriage_mastery",
    "name": "The Good Spouse & Marriage Mastery Pathway",
    "slug": "the-good-spouse-marriage-mastery-pathway",
    "summary": (
        "The work a long relationship actually takes: money, conflict, "
        "attention, difference and repair — and the line between a hard "
        "marriage and an unsafe one."
    ),
    "description": (
        "For two people who intend to stay. It covers talking about money "
        "before it is a crisis, conflict that resolves rather than recurs, "
        "attention and the drift that happens without it, difference in "
        "families, faith and expectation, intimacy over decades, parenting "
        "as a partnership, illness and caring, and repair after something "
        "has gone badly wrong. Every piece of it is explicitly conditional "
        "on the relationship being a safe one: coercive control and "
        "financial abuse are named in plain words, a specialist domestic "
        "abuse service is the first route rather than a solicitor, and "
        "couples work is stated to be inappropriate where there is abuse."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Parents, senior citizens".
    #
    # The sheet also names Senior Citizens, which this catalog has no audience
    # card for — see "Audiences the sheet names that have no card" in
    # `__init__.py`.
    "audience_slugs": [
        "parents",
    ],
    "ladder_tier_names": ["The Parent Playbook"],
    # The catalog's foundational category, beside the family courses.
    "category": "Foundation",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51073,
    # A 3:2 crop of legacy-2.jpg ("Family Playing"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-marriage-mastery.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
