"""The Health & Wellness Pathway.

From the client's suggested-pathway list, where it is written
"Health & Wellness" against "ALL".

Marked green on that list, which the client's note says means a free
trailer-style preview for visitors — alongside Mental Toughness and Solo
Living. Nothing here implements that; it is a property of the first piece of
curriculum, which this pathway does not have yet.

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "health_wellness",
    "name": "The Health & Wellness Pathway",
    "slug": "the-health-wellness-pathway",
    "summary": (
        "Looking after the body and the mind everything else runs on: sleep, "
        "movement, food, stress, and knowing when something needs a "
        "professional."
    ),
    "description": (
        "Written for everybody in this catalog, because the demands differ "
        "and the body does not. It covers sleep and why it is the first "
        "thing lost, movement for people who are not training for anything, "
        "food without a prescription or a product attached, stress and "
        "recovery, the health system itself and how to be heard in an "
        "appointment, and what to do when something has stopped being "
        "manageable on your own. It gives no clinical, nutritional or dosage "
        "advice and names no supplement, provider or programme: recognition "
        "and routing is the whole of what it teaches, every system question "
        "goes to the reader's own country's health service, and the crisis "
        "instruction is carried in every module that needs it."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "ALL", so it is on every card this catalog has —
    # the shape The Emotional Intelligence Pathway set, and for the same
    # reason: the demands differ and the body does not. Student Athletes leads
    # because `primary_audience` is a single column and that is this platform's
    # core audience; the choice is a tiebreak between six honest claims, not a
    # statement that the other five are weaker.
    "audience_slugs": [
        "student-athletes",
        "cool-nerds",
        "parents",
        "coaches",
        "entrepreneurs",
        "institutions-academies",
    ],
    "ladder_tier_names": ["The Blueprint", "The Pathfinder"],
    # The catalog's foundational category, where the Parent and life-skills
    # courses sit.
    "category": "Foundation",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51069,
    # A 3:2 crop of athletic-2.jpg ("Shoe Runner"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-health-wellness.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
