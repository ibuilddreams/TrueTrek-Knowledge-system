"""The pathways `seed_pathways` knows how to put into a database.

**Adding a pathway is one new module in this folder and one line below.**
Nothing in the command changes: it reads this list, and everything a pathway
needs to exist — its copy, its price, its audience cards, its bands and its
courses — is in the module. That is the whole point of the split; a client's
next curriculum sheet becomes a data file, not a code change.

## Writing one

Copy the shape of `financial_literacy.py`, which is commented throughout, and
fill it in from the sheet. `validate` below is run by the command *before it
writes a single row*, so a mistake in a new file is a message rather than a
half-seeded pathway, and `pathways/tests/test_seed_pathways.py` holds every
seed in this registry to the same assertions — so a new file is covered the
moment it is listed here.

A seed is a plain dict:

| Key | What it is |
| --- | --- |
| `key` | Short identifier, `--pathway <key>` on the command line. |
| `name` / `slug` | The pathway's name, and the slug it is matched by. The slug must be `slugify(name)`; it is written out rather than derived so a rename never silently orphans the row the command has been upserting. |
| `summary` / `description` | The catalog copy. Refreshed on every run unless `--keep-pathway-copy`. |
| `base_price` | The bundle price. |
| `audience_slugs` | `pathways.Audience` slugs, **lead first** — the first becomes `Pathway.primary_audience`, which is what each "Who it's for" page sorts on. Set on first creation only. |
| `ladder_tier_names` | `tiers.Tier` rungs to hang the pathway off, by name. Added, never moved or removed. A rung this database does not have is skipped. |
| `category` | The `courses.Category` every course in the pathway sits in. Also chooses the card-photograph pool (`_assets/course_images/<category slug>-1..4.jpg`). |
| `grade_segment` | The description's grade segment, e.g. `"Grades 9–12"`, which `courses.grades.parse_grade_range` reads back into `grade_min`/`grade_max`. |
| `price_seed` | Seed for the per-course price draw. Give each pathway its own, and never change one: it is what makes the prices reproducible across reruns and environments. |
| `card_image` | The file under `frontend/public/images/design/` this pathway's card uses. Documentation only — the frontend owns that map — but kept here so the two are findable from each other. |
| `tiers` | The sheet's bands in its own order: `name`, `focus_area`, `difficulty`. |
| `courses` | The courses, **grouped by band**: `code`, `name`, `tier` (1-based index into `tiers`), `core`, and `audience` where the sheet has a Target Audience column. |
| `adopt` | Optional. Courses that already exist in **another** pathway and are being moved into this one — see below. Leave it out entirely unless a pathway is replacing an older one. |

Two rules the validator enforces and that are easy to get wrong:

* **`courses` must stay grouped by band.** The command attaches and orders them
  in list order, so a band interleaved with another would read as two bands on
  the pathway outline.
* **A course code belongs to exactly one seed.** Two pathways claiming one code
  would each think they owned the row and fight over its copy on every run.

## Adopting another pathway's courses

`adopt` is for the one case the rest of this file cannot express: a new sheet
that **replaces** an older bundle, where the courses already in that bundle
should move across rather than be left behind or duplicated. It is the only
thing in this package that takes anything away from anywhere, so it is
deliberately explicit, listed course by course, and it names the pathway it is
taking them from:

    "adopt": {
        "from_pathway_slug": "the-recruiting-readiness-pathway",
        "archive_source_when_empty": True,
        "courses": [
            {"code": "REC-101", "tier": 1},
            ...
        ],
    },

What the command does with it, and what it refuses to do:

* An adopted course is **never created, renamed, repriced or rewritten** — not
  even with `--update-existing`. It is somebody else's course, with its own
  title, its own authored modules and its own students; all that moves is
  which pathway it hangs off. A code listed here that no course carries is
  reported and skipped.
* It is detached from `from_pathway_slug` **only**. A course that has since
  been moved somewhere else by hand, or that is already in this pathway, is
  left exactly where it is — so a rerun does nothing and an admin's later
  decision is never undone.
* It is filed under this pathway's own band `tier`, and sits **after** the
  sheet's own courses in that band, because `PATHWAY_COURSE_ORDERING` reads
  band first and then `order`.
* `archive_source_when_empty` archives the source pathway once the move has
  emptied it — a published, priced bundle advertising "0 courses" is worse
  than one out of the catalog, and archiving is reversible in the admin. The
  source is **never deleted**, and neither are its own bands, its audiences,
  its ladder rungs or the purchase rows against it. If anything is still
  attached to it, it is left published and the command says so.
* Students keep everything. A course enrolment belongs to the course, not to
  the pathway it was reached through, so moving a course moves nobody's
  progress and revokes nobody's access.

A third rule cannot be checked here, because it depends on what a particular
database holds: **a code must not already belong to a pathway this registry
did not create.** The client's sheets number their courses independently and
collide with the catalog surprisingly often — the Coaching sheet's CN-101…
CN-416 against the Cool Nerds academy block, and the recruiting sheet's
REC-101…REC-510 against The Recruiting Readiness Pathway's ten authored
courses. The answer both times was to move the prefix and keep the sheet's
order (COH-, NIL-), never to rename or replace the rows already there.
`seed_pathways` checks this against the live database before it writes
anything and refuses the run; `--allow-shared-courses` is the override for the
rare case where sharing a course between two bundles is really what is wanted.
"""

from django.utils.text import slugify

from . import (
    ai_fluency,
    college_prep,
    developing_talent,
    financial_literacy,
    gaming,
    high_school_prep,
    post_sport_career,
    recruiting_nil_agent,
)

# In the order they are seeded, which is also the order a fresh database ends
# up listing them in (`Pathway.Meta.ordering` is `-created_at`, so the last one
# here is the newest). Append rather than insert, so an existing environment's
# ordering does not shuffle under it.
PATHWAY_SEEDS = [
    financial_literacy.SEED,
    post_sport_career.SEED,
    ai_fluency.SEED,
    recruiting_nil_agent.SEED,
    gaming.SEED,
    high_school_prep.SEED,
    college_prep.SEED,
    developing_talent.SEED,
]

# A seed is rejected unless it carries exactly these keys, so a typo is a
# message naming the key rather than a field silently never applied.
OPTIONAL_KEYS = {"adopt"}
REQUIRED_KEYS = {
    "key",
    "name",
    "slug",
    "summary",
    "description",
    "base_price",
    "audience_slugs",
    "ladder_tier_names",
    "category",
    "grade_segment",
    "price_seed",
    "card_image",
    "tiers",
    "courses",
}
REQUIRED_ADOPT_KEYS = {"from_pathway_slug", "archive_source_when_empty", "courses"}
REQUIRED_ADOPT_COURSE_KEYS = {"code", "tier"}
REQUIRED_TIER_KEYS = {"name", "focus_area", "difficulty"}
REQUIRED_COURSE_KEYS = {"code", "name", "tier", "core"}
OPTIONAL_COURSE_KEYS = {"audience"}

DIFFICULTIES = {"BEGINNER", "INTERMEDIATE", "ADVANCED"}


class SeedError(ValueError):
    """A seed in this registry is malformed. Raised before anything is written."""


def validate(seeds=None):
    """Checks every seed, and the registry as a whole, raising on the first
    problem. Called by `seed_pathways` before it opens its transaction, and by
    the tests, so a bad edit can never half-seed a database."""
    seeds = PATHWAY_SEEDS if seeds is None else seeds

    seen_keys = {}
    seen_slugs = {}
    seen_codes = {}

    for seed in seeds:
        where = seed.get("key") or seed.get("name") or "<a seed with no key>"

        missing = REQUIRED_KEYS - set(seed)
        if missing:
            raise SeedError(f"{where}: missing {', '.join(sorted(missing))}.")
        extra = set(seed) - REQUIRED_KEYS - OPTIONAL_KEYS
        if extra:
            raise SeedError(f"{where}: unknown key {', '.join(sorted(extra))}.")

        if seed["key"] in seen_keys:
            raise SeedError(f"{where}: two seeds share the key {seed['key']!r}.")
        seen_keys[seed["key"]] = seed

        # The slug is the handle the command matches a pathway on, and it is
        # written out rather than derived so that a renamed pathway is an
        # obvious edit here rather than a silent new row in the database.
        if seed["slug"] != slugify(seed["name"]):
            raise SeedError(
                f"{where}: slug is {seed['slug']!r} but the name slugifies to "
                f"{slugify(seed['name'])!r}. If the name changed on purpose, "
                "keep the old slug and say so — it is what the command matches "
                "the existing row by."
            )
        if seed["slug"] in seen_slugs:
            raise SeedError(f"{where}: two seeds share the slug {seed['slug']!r}.")
        seen_slugs[seed["slug"]] = seed

        if not seed["audience_slugs"]:
            raise SeedError(
                f"{where}: no audience_slugs, so it would appear on no "
                "\"Who it's for\" page and lead none."
            )

        _validate_tiers(where, seed)
        _validate_courses(where, seed, seen_codes)
        _validate_adopt(where, seed, seen_codes, seen_slugs)

    return True


def _validate_adopt(where, seed, seen_codes, seen_slugs):
    """Checks an `adopt` block, if the seed has one."""
    adopt = seed.get("adopt")
    if adopt is None:
        return

    missing = REQUIRED_ADOPT_KEYS - set(adopt)
    if missing:
        raise SeedError(f"{where}: adopt is missing {', '.join(sorted(missing))}.")
    extra = set(adopt) - REQUIRED_ADOPT_KEYS
    if extra:
        raise SeedError(f"{where}: adopt has unknown key {', '.join(sorted(extra))}.")
    if not adopt["courses"]:
        raise SeedError(f"{where}: adopt names no courses.")

    # A seed must not adopt from itself, and must not adopt from a pathway this
    # registry also seeds — that would be two seeds fighting over one course on
    # every run.
    if adopt["from_pathway_slug"] in seen_slugs or any(
        adopt["from_pathway_slug"] == other["slug"] for other in PATHWAY_SEEDS
    ):
        raise SeedError(
            f"{where}: adopt names {adopt['from_pathway_slug']!r}, which this "
            "registry seeds itself. Move the courses in the data files instead."
        )

    for course in adopt["courses"]:
        code = course.get("code", "?")
        key_missing = REQUIRED_ADOPT_COURSE_KEYS - set(course)
        if key_missing:
            raise SeedError(
                f"{where}: adopted {code} is missing "
                f"{', '.join(sorted(key_missing))}."
            )
        key_extra = set(course) - REQUIRED_ADOPT_COURSE_KEYS
        if key_extra:
            raise SeedError(
                f"{where}: adopted {code} has unknown key "
                f"{', '.join(sorted(key_extra))}."
            )
        if not 1 <= course["tier"] <= len(seed["tiers"]):
            raise SeedError(
                f"{where}: adopted {code} names tier {course['tier']}, which is "
                f"not one of the {len(seed['tiers'])} this pathway has."
            )
        # An adopted code must not also be one this registry creates, here or
        # in any other seed: one owner per code, adopted or not.
        if code in seen_codes:
            raise SeedError(
                f"{where}: adopted course code {code} is already claimed by "
                f"{seen_codes[code]}."
            )
        seen_codes[code] = f"{where} (adopted)"


def _validate_tiers(where, seed):
    if not seed["tiers"]:
        raise SeedError(f"{where}: no tiers.")
    names = [tier["name"] for tier in seed["tiers"]]
    if len(names) != len(set(names)):
        raise SeedError(f"{where}: two tiers share a name.")
    for tier in seed["tiers"]:
        missing = REQUIRED_TIER_KEYS - set(tier)
        if missing:
            raise SeedError(
                f"{where}: tier {tier.get('name', '?')!r} is missing "
                f"{', '.join(sorted(missing))}."
            )
        if tier["difficulty"] not in DIFFICULTIES:
            raise SeedError(
                f"{where}: tier {tier['name']!r} has difficulty "
                f"{tier['difficulty']!r}, which is not one of "
                f"{', '.join(sorted(DIFFICULTIES))}."
            )


def _validate_courses(where, seed, seen_codes):
    if not seed["courses"]:
        raise SeedError(f"{where}: no courses.")

    allowed = REQUIRED_COURSE_KEYS | OPTIONAL_COURSE_KEYS
    opened = []
    for course in seed["courses"]:
        code = course.get("code", "?")
        missing = REQUIRED_COURSE_KEYS - set(course)
        if missing:
            raise SeedError(f"{where}: {code} is missing {', '.join(sorted(missing))}.")
        extra = set(course) - allowed
        if extra:
            raise SeedError(f"{where}: {code} has unknown key {', '.join(sorted(extra))}.")

        # One owner per course code, across the whole registry.
        if code in seen_codes:
            raise SeedError(
                f"{where}: course code {code} is already claimed by "
                f"{seen_codes[code]}."
            )
        seen_codes[code] = where

        if not 1 <= course["tier"] <= len(seed["tiers"]):
            raise SeedError(
                f"{where}: {code} names tier {course['tier']}, which is not one "
                f"of the {len(seed['tiers'])} this pathway has."
            )

        # Grouped by band: a band may open once and must then run to its end.
        if not opened or opened[-1] != course["tier"]:
            if course["tier"] in opened:
                raise SeedError(
                    f"{where}: courses are not grouped by tier — {code} reopens "
                    f"tier {course['tier']}."
                )
            opened.append(course["tier"])


__all__ = ["PATHWAY_SEEDS", "SeedError", "validate"]
