"""The seeded pathways the client's own catalog replaced, by name.

The reason this list exists at all is the reason `_retired_courses` exists:
**a reseed must delete what it knows it retired, never "everything it does not
recognise"**. The pathway half of `_reset_catalog` used to do the latter — it
deleted every non-custom pathway whose name was absent from `PATHWAY_DEFS` —
and that rule cannot tell three different things apart:

* a Numa-era pathway the client's sheet replaced, which should go;
* **a pathway an admin built in the portal**, which is also `is_custom=False`
  (only a *student's* own bundle sets that flag) and was therefore deleted on
  every single run, taking its courses, its tiers, its intro video and any
  `PathwayEnrollment` against it;
* **a seeded pathway an admin renamed**, which stopped matching its def the
  moment the name changed and was deleted and silently rebuilt from scratch —
  losing the video, the artwork and the hand-attached courses with it.

Deleting by an explicit list makes the first case work and the other two
impossible, exactly as `RETIRED_COURSE_CODES` does for courses.

These are the names recorded in `pathways/migrations/0008` and `0009`, which
mapped the Numa-era catalog onto the audience cards. "The Blueprint" is
deliberately **not** here: it is also the name of a `tiers.Tier`, so a pathway
an admin named after one of the ladder's rungs would be destroyed by it, and
leaving a stale row for somebody to delete by hand is the lesser harm. Any
Numa-era pathway missing from this list has already been removed from every
environment that has been reseeded since, by the rule this replaces.
"""

RETIRED_PATHWAY_NAMES = [
    "Athlete / Sports Pathway",
    "Athletic Recruiting Readiness Pathway",
    "Business Pathway",
    "Education / Academic Pathway",
    "Elite Athlete Business Pathway",
    "International Student Pathway",
    "Ivy League-Oriented Pathway",
    "Parent / Homeschool Pathway",
    "Strategic Analytics Pathway",
    "Trade & Vocational Skills Pathway",
]
