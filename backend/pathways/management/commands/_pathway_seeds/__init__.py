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
| `card_image` | The file under `frontend/public/images/design/` this pathway's card uses, or `None` while no artwork has been cut. Documentation only — the frontend owns that map — but kept here so the two are findable from each other. |
| `tiers` | The sheet's bands in its own order: `name`, `focus_area`, `difficulty`. |
| `courses` | The courses, **grouped by band**: `code`, `name`, `tier` (1-based index into `tiers`), `core`, and `audience` where the sheet has a Target Audience column. |
| `status` | Optional, `"PUBLISHED"` (the default) or `"DRAFT"`. A pathway with no courses yet has to spell it out either way — see below. |
| `adopt` | Optional. Courses that already exist in **another** pathway and are being moved into this one — see below. Leave it out entirely unless a pathway is replacing an older one. |

Two rules the validator enforces and that are easy to get wrong:

* **`courses` must stay grouped by band.** The command attaches and orders them
  in list order, so a band interleaved with another would read as two bands on
  the pathway outline.
* **A course code belongs to exactly one seed.** Two pathways claiming one code
  would each think they owned the row and fight over its copy on every run.

## A pathway whose sheet has not arrived

The client names a pathway long before it sends the curriculum for it, and
naming one here is worth doing early: the slug, the audience cards, the ladder
rungs and the copy are all decisions, and a seed carrying them is the place
the eventual sheet gets poured into. Such a seed has **empty `tiers` and empty
`courses`**, and the validator holds it to two rules:

* **`status` is spelled out**, either way, rather than left to the default.
  The seventeen here say `"PUBLISHED"`: **the client asked for these cards to
  be on the site while their curriculum is written**, and that is a decision
  worth reading in the file rather than inheriting from an omitted key.
* **No bands.** A band with nothing in it reads as a broken outline on the
  pathway page, so `tiers` stays empty until there are courses to file under
  it.

**What publishing an empty bundle actually means**, because it is not obvious
from the row: its card advertises "0 courses" beside a price, its page lists
nothing, and it is **buyable** — `pathways.services.checkout_pathways` filters
on PUBLISHED and asks nothing about how many courses a bundle holds, so a
visitor can pay for one and open nothing. The Emotional Intelligence Pathway
has been in exactly that state since it was seeded, at the client's request,
which is the precedent these follow.
`AwaitingCurriculumTests.test_one_can_still_be_bought` pins it, so it stays a
decision rather than becoming a surprise; if the catalog should refuse a
bundle with nothing in it, `checkout_pathways` is the one place that goes and
that test is what changes with it.

When the sheet lands, one edit does the whole thing: fill in `tiers` and
`courses` in the shape `financial_literacy.py` documents. Every assertion in
`pathways/tests/test_seed_pathways.py` that the finished pathways are held to
then applies to it as well, because those tests read the registry rather than
a list of their own.

An empty seed's **status is written when the row is created and never
re-asserted**. Whether a bundle with nothing in it belongs in the catalog is a
live decision while it is being written, so taking one back out in Admin →
Pathways holds across a rerun — unlike a finished sheet, whose PUBLISHED is
refreshed on every run. The moment the courses land, the seed stops being
empty and its status goes back to being the sheet's.

## Audiences the sheet names that have no card

The client's lists name audiences this catalog has no `pathways.Audience` row
for — "Senior Citizens" most often, and "Students", which is the Cool Nerdz
card under another name. There are seven rows (`student-athletes`,
`cool-nerds`, `parents`, `institutions-academies`, `coaches`, `entrepreneurs`
and `everyone`), each paired with hand-authored copy and artwork in
`frontend/src/data/audiences.js`, which is why `seed_pathways` never creates
one: a row with no profile there would have no page. So a seed maps the
sheet's wording onto the cards that exist and says in a comment what it
dropped — never onto `everyone`, which is the build-your-own prompt
(`AudienceDetail`'s `isEveryone` branch) and lists no pathways at all.

Adding a Senior Citizens card is a real piece of work rather than a row: a
profile, a short code, copy and a photograph in `audiences.js`, plus a
migration creating the `Audience` row the way `0008_seed_audience_mappings`
does. Until that happens, a pathway *written for* that reader (Grandparents,
Life After 50, Single Parent, Good Spouse) is led by Parents, which is the
nearest honest claim; one that merely *also* names them (Nonprofit, Real
Estate, Solo Living) simply loses that audience rather than gaining a card it
cannot honestly claim.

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
    assistant_coaching,
    college_prep,
    developing_talent,
    executive_operations,
    financial_literacy,
    gaming,
    grandparents_legacy,
    health_wellness,
    high_school_prep,
    influencer_creator,
    international_opportunities,
    life_after_fifty,
    marriage_mastery,
    negotiation_contracts,
    new_parent,
    nonprofit_impact,
    post_sport_career,
    public_speaking,
    real_estate,
    recruiting_nil_agent,
    self_improvement,
    single_parent,
    solo_living,
    trades_certifications,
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
    # The rest of the client's suggested-pathway list, in its own row order.
    # Each is named, priced, carded and filed, and **awaiting its curriculum
    # sheet** — no tiers and no courses, published anyway at the client's
    # request. See "A pathway whose sheet has not arrived" above for what that
    # means for somebody who tries to buy one.
    trades_certifications.SEED,
    nonprofit_impact.SEED,
    real_estate.SEED,
    negotiation_contracts.SEED,
    executive_operations.SEED,
    public_speaking.SEED,
    international_opportunities.SEED,
    solo_living.SEED,
    grandparents_legacy.SEED,
    assistant_coaching.SEED,
    single_parent.SEED,
    health_wellness.SEED,
    influencer_creator.SEED,
    new_parent.SEED,
    life_after_fifty.SEED,
    marriage_mastery.SEED,
    self_improvement.SEED,
]

# A seed is rejected unless it carries exactly these keys, so a typo is a
# message naming the key rather than a field silently never applied.
OPTIONAL_KEYS = {"adopt", "status"}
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

# The two `common.models.Status` values a seed may ask for, spelled rather than
# imported so this registry stays importable without Django's app registry.
# Omitted means PUBLISHED, which is what every finished sheet is.
STATUSES = {"DRAFT", "PUBLISHED"}
DEFAULT_STATUS = "PUBLISHED"


def seed_status(seed):
    """The `common.models.Status` name a seed asks its pathway to be."""
    return seed.get("status", DEFAULT_STATUS)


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

        _validate_status(where, seed)
        if seed["courses"]:
            _validate_tiers(where, seed)
            _validate_courses(where, seed, seen_codes)
        else:
            _validate_awaiting_curriculum(where, seed)
        _validate_adopt(where, seed, seen_codes, seen_slugs)

    return True


def _validate_status(where, seed):
    status = seed_status(seed)
    if status not in STATUSES:
        raise SeedError(
            f"{where}: status is {status!r}, which is not one of "
            f"{', '.join(sorted(STATUSES))}."
        )


def _validate_awaiting_curriculum(where, seed):
    """A seed with no courses: the sheet has not arrived yet.

    It must have **no bands**, because a band with nothing in it reads as a
    broken outline on the pathway page. And it must **say what its status is**:
    an empty published bundle is a priced product in the catalog that opens
    nothing and that `checkout_pathways` will happily sell, which is a thing to
    decide in the file rather than inherit from an omitted key. "A pathway
    whose sheet has not arrived" at the top of this file is the long version,
    and says what the seventeen in this registry chose and why.
    """
    if seed["tiers"]:
        raise SeedError(
            f"{where}: has {len(seed['tiers'])} tier(s) but no courses. A band "
            "with nothing in it reads as a broken outline — list the courses, "
            "or leave `tiers` empty until the sheet arrives."
        )
    if "status" not in seed:
        raise SeedError(
            f"{where}: has no courses, so it must say what its status is "
            "rather than leave it to the default. A published pathway with no "
            "courses is a priced bundle in the catalog advertising \"0 "
            "courses\", and `checkout_pathways` will sell it — which is a "
            "decision to write down, not one to inherit from an omitted key."
        )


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


__all__ = [
    "DEFAULT_STATUS",
    "PATHWAY_SEEDS",
    "STATUSES",
    "SeedError",
    "seed_status",
    "validate",
]
