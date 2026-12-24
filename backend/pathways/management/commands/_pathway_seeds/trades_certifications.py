"""The Trades, Certifications & Non-College Careers Pathway.

From the client's suggested-pathway list, where it is written
"Trades, Certifications & Non-College Careers" against "Students".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "trades_certifications",
    "name": "The Trades, Certifications & Non-College Careers Pathway",
    "slug": "the-trades-certifications-non-college-careers-pathway",
    "summary": (
        "The route into skilled work that does not run through a four-year "
        "degree: which trades and certifications pay, how apprenticeships "
        "and licences actually work, and what the training costs against "
        "what the job earns."
    ),
    "description": (
        "A curriculum for the student nobody has given a straight answer "
        "about leaving school for work. It covers the trades and technical "
        "fields hiring now, the certifications and apprenticeships each one "
        "asks for, how to find a programme and judge it honestly, what the "
        "training costs against what the job pays, and the licensing a trade "
        "is regulated by. Requirements, licences and funding differ "
        "completely by country and by state, so every specific is routed to "
        "the reader's own licensing body and training authority rather than "
        "stated as a rule — and nothing here treats not going to university "
        "as the lesser answer."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Students".
    #
    # The sheet's audience column says Students, and the Cool Nerdz card is
    # where a student who is not assumed to play a sport is addressed — the
    # same reader the STU files were written for. Parents are on it because a
    # non-degree route is a decision a family makes together, and Institutions
    # & Academies because a trades curriculum is exactly what a school
    # licenses whole.
    "audience_slugs": [
        "cool-nerds",
        "parents",
        "institutions-academies",
    ],
    # The Pathfinder's own audience line is "Exploring Trades, Vocational, or
    # Alternative Paths", which is this pathway in the ladder's own words.
    "ladder_tier_names": ["The Pathfinder", "The Career Launchpad"],
    # The catalog's Vocational category, where the Athlete Life Skills courses
    # already sit — the life and work around a career rather than the career
    # itself.
    "category": "Vocational",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51058,
    # A 3:2 crop of vocational-3.jpg ("Craftsman Drill"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-trades-certifications.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
