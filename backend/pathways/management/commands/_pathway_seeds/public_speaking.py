"""The Public Speaking, Media & Leadership Presence Pathway.

From the client's suggested-pathway list, where it is written "Public
Speaking, Media & Leadership Presence" against "Athletes, Coaches,
Entrepreneurs, Students".

**Awaiting its curriculum sheet.** It has no `tiers` and no `courses` yet and
is **published anyway**, at the client's request, so its card is on the site
while the curriculum is written. See "A pathway whose sheet has not arrived"
in `__init__.py` for what that costs a visitor who tries to buy it, and for
the one edit the sheet turns into.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "public_speaking",
    "name": "The Public Speaking, Media & Leadership Presence Pathway",
    "slug": "the-public-speaking-media-leadership-presence-pathway",
    "summary": (
        "Being understood in front of a room, a camera and a microphone — "
        "and knowing what not to say."
    ),
    "description": (
        "From a team huddle to a press conference. It covers structuring "
        "something worth saying, nerves and preparation, delivery and voice, "
        "reading a room, interviews and the questions designed to produce a "
        "quote, speaking on camera and on a podcast, and handling a hostile "
        "question or a mistake made in public. Presence is treated as a "
        "skill that is practised rather than a personality somebody was born "
        "with, and where the material touches a public mistake and what it "
        "does to the person who made it, it hands over to a professional in "
        "the way the rest of this catalog does."
    ),
    # In line with the catalog's other bundles. Worth revisiting against the
    # sheet's own course count when it arrives.
    "base_price": 499,
    # Lead first: the first slug becomes `Pathway.primary_audience`, which
    # is what each "Who it's for" page sorts on. The sheet's own Target
    # Audience column reads "Athletes, Coaches, Entrepreneurs, Students".
    "audience_slugs": [
        "student-athletes",
        "coaches",
        "entrepreneurs",
        "cool-nerds",
    ],
    "ladder_tier_names": ["The Elite Level", "The Career Launchpad"],
    # The catalog's career and business category, beside the Branding &
    # Marketing courses this one sits next to.
    "category": "Professional",
    # The catalog's own segment, as every other pathway seed carries.
    "grade_segment": "Grades 9–12",
    # Unused until this pathway has courses to price, and fixed now so the
    # prices it eventually draws are the same in every environment.
    "price_seed": 51063,
    # A 3:2 crop of professional-3.jpg ("Writing Papers"), the CC0 photograph shipped in
    # `_assets/course_images/` — see that folder's CREDITS.md. Documentation
    # only: `frontend/src/data/pathwayImages.js` is what actually renders it.
    "card_image": "path-public-speaking.webp",
    # In the catalog from the first run, at the client's request, with nothing
    # in it yet — see "A pathway whose sheet has not arrived" in `__init__.py`.
    # An empty seed's status is written when the row is created and never
    # re-asserted, so taking it back out in Admin -> Pathways holds.
    "status": "PUBLISHED",
    "tiers": [],
    "courses": [],
}
