"""The Single Parent Empowerment & Family Leadership Pathway.

From the client's suggested-pathway list, where it is written
"Single Parent Empowerment & Family Leadership" against "Parents, Senior Citizens".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "single_parent",
    "name": "The Single Parent Empowerment & Family Leadership Pathway",
    "slug": "the-single-parent-empowerment-family-leadership-pathway",
    "summary": (
        "Running a household alone: the money, the time, the school, the "
        "other parent where there is one, and the parent's own health as the "
        "condition the rest rests on."
    ),
    "description": (
        "Written for the parent doing it on their own, without the usual "
        "advice's assumption that there is somebody else in the house. It "
        "covers money on one income and the help that exists, time and the "
        "impossible week, school and the conversations a single parent has "
        "with it, co-parenting where that is safe and what to do where it is "
        "not, the child's own questions, rebuilding a support network, and "
        "the parent's own health treated as the condition everything else "
        "rests on rather than as self-care advice. Benefits, family law and "
        "child maintenance differ completely by country, so each is routed "
        "to the reader's own authority and to free advice services. Every "
        "piece of co-parenting advice here is explicitly conditional on "
        "there being no abuse, and where there is, the route is a specialist "
        "domestic abuse service before anything else."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Parents, Senior Citizens".
    #
    # The sheet also names Senior Citizens, which this catalog has no audience
    # card for — see "Audiences the sheet names that have no card" in
    # `__init__.py`.
    "audience_slugs": [
        "parents",
    ],
    "ladder_tier_names": ["The Parent Playbook"],
    # Where The Parent Pathway's own courses sit (PAR-101 onwards), which is the
    # bundle this one is written beside.
    "category": "Foundation",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51068,
    # A 3:2 crop of foundation-4.jpg ("Mother Child"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-single-parent.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
