"""The Influencer & Digital Creator Pathway.

From the client's suggested-pathway list, where it is written
"Influencer & Digital Creator" against "Entrepreneurs, students".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "influencer_creator",
    "name": "The Influencer & Digital Creator Pathway",
    "slug": "the-influencer-digital-creator-pathway",
    "summary": (
        "Making things people watch, and turning that into income without "
        "handing away the work, the audience or the safety that comes with "
        "being visible."
    ),
    "description": (
        "For the student or founder building an audience rather than a "
        "following. It covers finding something worth making, the craft of "
        "short and long video, publishing on platforms whose rules change "
        "underneath you, audience and community, brand deals and what the "
        "contracts behind them say, disclosure as a legal requirement rather "
        "than a courtesy, pricing the work, and owning the audience "
        "somewhere a platform cannot take it. Safety is part of the course "
        "rather than an appendix: visibility brings stranger contact, "
        "impersonation and images shared without consent, and each has a "
        "reporting route named. Nothing here promises an audience arrives, "
        "and nothing here claims everybody needs a personal brand."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Entrepreneurs, students".
    "audience_slugs": [
        "entrepreneurs",
        "cool-nerds",
    ],
    "ladder_tier_names": ["The Career Launchpad", "The Business Elite Level"],
    # The category the AI Fluency sheet created, which is where the tools and
    # platforms this one is about already live.
    "category": "AI & Digital Skills",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51070,
    # A 3:2 crop of ai-digital-skills-1.jpg ("Laptop Apple"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-influencer-creator.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
