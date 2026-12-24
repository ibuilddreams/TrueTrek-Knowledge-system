"""The Grandparents Empowerment, Wellness & Legacy Pathway.

From the client's suggested-pathway list, where it is written
"Grandparents Empowerment, Wellness & Legacy" against "Parents, Senior Citizens".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "grandparents_legacy",
    "name": "The Grandparents Empowerment, Wellness & Legacy Pathway",
    "slug": "the-grandparents-empowerment-wellness-legacy-pathway",
    "summary": (
        "The grandparent's own part: staying well, staying useful, and "
        "leaving something more durable than money."
    ),
    "description": (
        "Written for the grandparent holding a family together, often while "
        "being asked for more than anybody says out loud. It covers health "
        "and keeping moving, the care and childcare grandparents are asked "
        "for and how to say what is and is not possible, money and the "
        "requests that come with it, staying in touch across distance and a "
        "generation's technology, recording a family's own history, and "
        "wills, executors and what a legacy actually consists of. "
        "Inheritance, care funding and benefits differ completely by "
        "country, so each is routed to the reader's own authority and to a "
        "regulated professional — and nobody is obliged to care for somebody "
        "who harmed them."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Parents, Senior Citizens".
    #
    # Parents is the only card the sheet names that this catalog has, and it is
    # the right one: a grandparent reading this is a parent twice over. Senior
    # Citizens has no card — see "Audiences the sheet names that have no card" in
    # `__init__.py`.
    "audience_slugs": [
        "parents",
    ],
    "ladder_tier_names": ["The Parent Playbook"],
    # The catalog's money, wealth and legacy category — the half of this sheet
    # about wills, executors and what is handed on.
    "category": "Legacy & Family Offices",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51066,
    # A 3:2 crop of legacy-4.jpg ("Grandmother Child"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-grandparents-legacy.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
