"""Default audience mapping for the demo pathways created by `seeddata`.

Applied only when `seeddata` first creates a pathway, so re-running the command
never undoes an admin's later audience edits — except migrations that
deliberately re-apply this map for a cleanup (see `0017_…`).

Migrations `0008_seed_audience_mappings`, `0009_extend_audience_mappings`,
`0011_link_cool_nerds_and_entrepreneurs`, `0012_map_remaining_sheet_pathways`
and `0017_cleanup_who_its_for_audiences` carry copies for pathways that already
exist in a database. A migration must not import live app code, which is free
to change under it.

Mappings follow the 6 October 2026 curriculum review: a pathway may serve more
than one audience ("a pathway does not need to be exclusive to one audience"),
and every audience card should lead somewhere — but each Who it's for section
only keeps pathways it can honestly claim, so the student-facing lists stay
clean rather than every bundle appearing on every card.
"""

# Lead-first lists. First slug is `Pathway.primary_audience` (see
# `primary_audience_slug`). Cleaned so:
#
# - Student Athletes: the athlete curriculum (+ Entrepreneur for NIL→LLC).
# - Cool Nerdz: its own pathway plus CEO / Recruiting / Mental Toughness —
#   the three clauses that card advertises — not Life Skills or Entrepreneur.
# - Parents: Parent Pathway plus athlete tracks a parent actually uses, and
#   Cool Nerds for parents of classroom students.
# - Coaches: Coaching plus athlete tracks a coach works from.
# - Entrepreneurs: Entrepreneur plus CEO / Branding / Life Skills money tracks.
# - Institutions: program tracks an academy would license (no exclusive pathway).
#
# Emotional Intelligence is the one bundle every card can honestly claim --
# self-awareness, self-regulation, empathy and repair are asked of an athlete,
# a classroom student, a parent, a coach and a founder in the same words, and
# it is exactly the kind of curriculum an academy licenses whole. It leads
# Student Athletes rather than nothing, because `primary_audience` is a single
# column and that is this platform's core audience; the choice is a tiebreak
# between six honest claims, not a statement that the other five are weaker.
DEFAULT_PATHWAY_AUDIENCES = {
    "The Athlete CEO Pathway": [
        "student-athletes",
        "coaches",
        "parents",
        "institutions-academies",
        "entrepreneurs",
        "cool-nerds",
    ],
    "The Recruiting Readiness Pathway": [
        "student-athletes",
        "coaches",
        "parents",
        "cool-nerds",
    ],
    "The Mental Toughness Pathway": [
        "student-athletes",
        "coaches",
        "parents",
        "cool-nerds",
    ],
    "The Branding & Marketing Pathway": [
        "student-athletes",
        "entrepreneurs",
        "coaches",
        "parents",
    ],
    "The Athlete Life Skills & Transition Pathway": [
        "student-athletes",
        "parents",
        "entrepreneurs",
    ],
    "The Parent Pathway": [
        "parents",
        "institutions-academies",
    ],
    "The Cool Nerds Pathway": [
        "cool-nerds",
        "parents",
        "institutions-academies",
    ],
    "The Entrepreneur Pathway": [
        "entrepreneurs",
        "student-athletes",
        "institutions-academies",
    ],
    "The Coaching Pathway": [
        "coaches",
        "institutions-academies",
    ],
    "The Emotional Intelligence Pathway": [
        "student-athletes",
        "cool-nerds",
        "parents",
        "coaches",
        "entrepreneurs",
        "institutions-academies",
    ],
}


def primary_audience_slug(pathway_name):
    """The audience a pathway was written for, or None.

    Read off the front of its own list rather than stored a second time: every
    list above is authored lead-first (the comment block says so pathway by
    pathway — "Parents ... now leads with The Parent Pathway", "Coaches
    likewise leads with The Coaching Pathway"), so the first slug is already
    the card the bundle was written for and a second mapping could only drift
    from it.

    `Pathway.primary_audience` is what the audience pages sort on, and
    `seeddata` sets it from here on first creation.
    """
    slugs = DEFAULT_PATHWAY_AUDIENCES.get(pathway_name) or []
    return slugs[0] if slugs else None
