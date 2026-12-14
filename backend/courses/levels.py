"""The band a course sits at inside its pathway.

The client's sheet gives every pathway course a band label — CEO-101 is
"Tier 1: Foundational Executive Readiness" (older sheets said "Level") — and
`seeddata` writes it into the course description's structured segment, beside
the provider, the credit and the grade range that `grades.parse_grade_range`
already reads from there:

    Provider: Cool Nerds · 1 credit · Grades 9-12 ·
    Tier 1: Foundational Executive Readiness · Format: Online

It is deliberately not a column on `Course`. Unlike a grade range, nothing
queries, filters or sorts on it — one surface prints it — so it is read back
out of the description rather than duplicated into a field that would need a
migration, a backfill, validation and keeping in step with the description
that would still be its source.
"""
import re

# Anything after "· Level/Tier N" up to the next separator or the end of the
# line. The character class stops the match at the segment's own boundary, so
# the "· Format: Online" that follows is never swallowed. Both spellings are
# accepted because `seeddata.BAND_LABEL_PATTERN` treats them as the same band
# concept, and environments may still hold the older "Level" wording.
_STRUCTURED = re.compile(r"·\s*((?:Level|Tier)\s+\d+[^·\n]*)", re.IGNORECASE)


def parse_level_label(text):
    """Return the "Tier N: ..." label written in `text`, or "" if none.

    A course outside the client's pathways (or one an admin typed in by hand)
    carries no such segment, and gets an empty string rather than a guess.

    Older descriptions still say "Level N:"; the student UI always wants
    "Tier", so the spelling is normalised here rather than forcing every
    reader to remember both forms.
    """
    match = _STRUCTURED.search(text or "")
    if not match:
        return ""
    label = match.group(1).strip()
    if label[:6].lower() == "level ":
        return "Tier " + label[6:]
    return label
