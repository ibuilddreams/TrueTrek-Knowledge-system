"""The Self-Improvement Pathway.

From the client's suggested-pathway list, where it is written
"Self Improvement Pathway" with its Target Audience column left empty.

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "self_improvement",
    "name": "The Self-Improvement Pathway",
    "slug": "the-self-improvement-pathway",
    "summary": (
        "Changing something and making it stick: goals that survive contact "
        "with a real week, habits, attention, and an honest account of what "
        "the genre gets wrong."
    ),
    "description": (
        "The course the rest of this catalog's advice rests on. It covers "
        "deciding what is actually worth changing, goals written so progress "
        "is visible, habits and the environments that carry them, attention "
        "and what competes for it, procrastination, confidence built from "
        "evidence rather than affirmation, and starting again after "
        "stopping. It is honest about its own genre: popular neuroscience is "
        "corrected rather than repeated, frameworks are treated as "
        "structuring devices rather than findings, and effort is never "
        "offered as the answer to a problem that is structural. It is "
        "education and not therapy, and it hands over to a professional "
        "wherever the material touches genuine distress."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet leaves this
    # one's Target Audience column empty.
    #
    # The sheet leaves its audience column empty, and the subject is honestly
    # every one of them, so it is on all six cards — the shape The Emotional
    # Intelligence Pathway set. Student Athletes leads because `primary_audience`
    # is a single column and that is this platform's core audience; the choice is
    # a tiebreak between six honest claims, not a statement that the other five
    # are weaker.
    "audience_slugs": [
        "student-athletes",
        "cool-nerds",
        "parents",
        "coaches",
        "entrepreneurs",
        "institutions-academies",
    ],
    "ladder_tier_names": ["The Blueprint", "Critical Thinking"],
    # The catalog's foundational category: this is the material the rest of the
    # catalog's advice assumes.
    "category": "Foundation",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51074,
    # A 3:2 crop of foundation-1.jpg ("Student School"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-self-improvement.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
