"""The level a course sits at inside its pathway.

The client's sheet gives every pathway course a level -- CEO-101 is
"Level 1: Foundational Executive Readiness" -- and `seeddata` writes it into
the course description's structured segment, beside the provider, the credit
and the grade range that `grades.parse_grade_range` already reads from there:

    Provider: Cool Nerds · 1 credit · Grades 9-12 ·
    Level 1: Foundational Executive Readiness · Format: Online

It is deliberately not a column on `Course`. Unlike a grade range, nothing
queries, filters or sorts on it -- one surface prints it -- so it is read back
out of the description rather than duplicated into a field that would need a
migration, a backfill, validation and keeping in step with the description
that would still be its source.
"""
import re

# Anything after "· Level N" up to the next separator or the end of the line.
# The character class stops the match at the segment's own boundary, so the
# "· Format: Online" that follows is never swallowed.
_STRUCTURED = re.compile(r"·\s*(Level\s+\d+[^·\n]*)", re.IGNORECASE)


def parse_level_label(text):
    """Return the "Level N: ..." label written in `text`, or "" if it has none.

    A course outside the client's pathways (the Cool Nerds academy block, or
    one an admin typed in by hand) carries no such segment, and gets an empty
    string rather than a guess.
    """
    match = _STRUCTURED.search(text or "")
    return match.group(1).strip() if match else ""
