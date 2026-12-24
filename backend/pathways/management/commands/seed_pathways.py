"""Seeds the client's curriculum-sheet pathways, their tiers and their courses.

    python manage.py seed_pathways                    # all of them
    python manage.py seed_pathways --list             # which ones, and nothing else
    python manage.py seed_pathways --dry-run          # say what would change, write nothing
    python manage.py seed_pathways --pathway post_sport_career

**Adding a pathway is a data file, not a code change**: write one module in
`_pathway_seeds/` and list it in that package's `PATHWAY_SEEDS`. Everything
below is generic over that registry, which is also why the command is plural —
it is the one entry point for every sheet the client sends, and reruns are
cheap because each pathway is a no-op once it is in.

Written to be run on a server holding real data, so every write is additive or
an upsert on a natural key and **nothing is ever deleted**:

* **A course is matched by its code.** One that is already there is left
  exactly as it is — an admin may have edited its copy, priced it, uploaded a
  thumbnail or written curriculum into it. Pass `--update-existing` to refresh
  the sheet's own fields (title, description, learning outcomes, difficulty,
  band tag) on courses that already exist; it still never touches a price, a
  status, an uploaded thumbnail or any module, lesson, assignment or quiz.
* **A pathway is matched by slug**, the one handle on it an admin cannot
  change (`PathwayWriteSerializer` does not expose it), with a fallback to the
  name so an environment whose slug drifted is adopted rather than duplicated.
  Its name, summary, description and price are refreshed from the sheet unless
  `--keep-pathway-copy`; its audiences, lead, intro video, artwork and every
  optional marketing field are set on first creation only, because after that
  they are an admin's.
* **Bands are upserted by (pathway, name) and never deleted**: a band an admin
  added or renamed is indistinguishable here from one the sheet dropped.
* **A course is filed under a band only while it is filed nowhere**, so an
  admin's own filing survives a rerun, and the sheet's running order is
  written **once** — on the run that first files a pathway, and only when every
  attached course was unfiled and the plan accounts for all of them.
* **Course attachments are added, never removed**, and the ladder rungs a
  pathway hangs off are added, never moved.
* **Adopting another pathway's courses is the one exception**, and it is
  declared course by course in a seed's `adopt` block
  (`_pathway_seeds/__init__.py` documents it in full). An adopted course is
  moved, never created, renamed, repriced or rewritten; it is detached only
  from the pathway the block names; and that pathway is archived rather than
  deleted once the move has emptied it. Students keep every enrolment, because
  an enrolment belongs to the course rather than to the bundle it was reached
  through.
* **A code already owned by another pathway stops the run.** The client's
  sheets number their courses independently and collide with this catalog
  often (see `_pathway_seeds/__init__.py`), and adopting somebody else's
  course would attach it to a second bundle under the wrong title. The check
  runs before anything is written and names what it found;
  `--allow-shared-courses` is the override.
* **A pathway whose curriculum sheet has not arrived yet is seeded with no
  courses**, its copy, its price, its audience cards and its ladder rungs all
  written. Each such seed says its own status out loud, and the seventeen in
  this registry say PUBLISHED at the client's request — which puts a card in
  the catalog advertising "0 courses" beside a price, and which
  `checkout_pathways` will sell. `_pathway_seeds/__init__.py` documents that
  in full. **An empty seed's status is written once, when the row is
  created, and never re-asserted**, so taking one back out of the catalog in
  Admin → Pathways holds across a rerun; a finished sheet's PUBLISHED is
  refreshed on every run exactly as it always was.
* **The card photographs are shipped in the repository**
  (`_pathway_seeds/_assets/course_images/`) and copied into
  `MEDIA_ROOT/course_thumbnails/seed/`, so this works on a server with no
  outbound network. A file already there is never overwritten, and a course is
  only ever given a photograph when it has none — an admin's own upload is
  left alone.

Running it twice in a row is a no-op the second time. Nothing outside the
seeded pathways, their courses and the rows joining them is read for writing,
and **one pathway failing takes the others with it**: the whole command is a
single transaction, so a database is never left holding half a run.
"""

import random
import shutil
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max
from django.utils.text import slugify

from common.models import Status
from common.ordering import get_next_order
from courses.models import Category, Course, Tag
from courses.staffing import staff_courses
from pathways.models import Audience, Pathway, PathwayCourse, PathwayTier
from tiers.models import Tier, TierPathway

from ._pathway_seeds import PATHWAY_SEEDS, SeedError, seed_status, validate

# A price per course, drawn from the ladder `seeddata` drew the rest of the
# catalog from ($20…$290 in tens). Each seed carries its own `price_seed` and
# the draw is consumed in course order, so a rerun — and a second environment —
# produces exactly the same amounts. Only ever written when a course is first
# created.
COURSE_AMOUNT_CHOICES = list(range(20, 300, 10))

# The shipped photographs, one pool of four per category
# (`<category slug>-1..4.jpg`), copied into MEDIA_ROOT under their own `seed/`
# folder — its own folder so a seeded photograph stays distinguishable from an
# admin's upload, which lands directly in `course_thumbnails/`.
#
# Fifty courses have no fifty meaningful photographs, so the four are pooled
# and handed out by each course's **rank in title order within its category**,
# which is the order every catalog surface lists courses in
# (`courses/views.py` sorts by title). Ranked any other way the pool is handed
# out in an order unrelated to the one people read and the same picture lands
# twice in one row; ranked this way the repeats fall on a diagonal.
ASSET_DIR = Path(__file__).resolve().parent / "_pathway_seeds" / "_assets" / "course_images"
SEED_THUMBNAIL_DIR = "course_thumbnails/seed"
THUMBNAILS_PER_CATEGORY = 4

PROVIDER_NAME = "Cool Nerds"


def build_course_title(course):
    """"FIN-101: Money Mindset, Values & Financial Self-Awareness".

    The catalog's convention for a pathway course: the code leads the title, so
    a student reading a list of fifty knows where each one sits without opening
    it, and `build_course_slug` does not have to append the code again.
    """
    return f"{course['code']}: {course['name']}"


def build_course_slug(course):
    """`/courses/<slug>` for one course. The title already opens with the code,
    which is unique, so it slugifies as-is."""
    return slugify(build_course_title(course))


def build_course_description(seed, course, tier):
    """The course page's prose plus the structured segment every surface reads.

    Three paragraphs, the shape the Cool Nerds academy block uses — because
    these sheets give a Focus *Area* (a subject area describing the whole band)
    rather than the one-line focus the athlete sheets gave:

        Focus area: Budgeting, Credit Building & Daily Cash Flow

        Core competencies: Identifying money beliefs, ...

        Provider: Cool Nerds · 1 credit · Grades 9–12 · Tier 1: Core Money
        Foundations · Audience: All · Format: Online

    The last line is machine-read in three places and must keep this shape:
    `courses.grades.parse_grade_range` fills `grade_min`/`grade_max` from its
    "· Grades 9–12 ·" segment on every save, `courses.levels.parse_level_label`
    reads the band back out of "· Tier N: … ·", and the frontend's
    `parseCourseDescription` splits the whole line on "·" into the course
    page's "Course details" list.

    "Audience:" is a sheet's own Target Audience column and is **left out
    entirely when the sheet has no such column** — it parses as one more fact
    in that list and is read by nothing, so an absent one costs nothing, while
    an invented one would be a claim about who a course is for that the client
    never made.
    """
    facts = [
        f"Provider: {PROVIDER_NAME}",
        "1 credit",
        seed["grade_segment"],
        tier["name"],
    ]
    if course.get("audience"):
        facts.append(f"Audience: {course['audience']}")
    facts.append("Format: Online")

    return (
        f"Focus area: {tier['focus_area']}\n\n"
        f"Core competencies: {course['core']}\n\n"
        + " · ".join(facts)
    )


def build_learning_outcomes(seed, course, tier):
    """"What you'll learn" on the course page, from the sheet's own columns."""
    outcomes = [
        f"Focus area: {tier['focus_area']}",
        f"Core competencies: {course['core']}",
        f"Sits in {tier['name']} of {seed['name']}",
    ]
    if course.get("audience"):
        outcomes.append(f"Written for: {course['audience']}")
    outcomes.append("Track your progress module by module and review at your own pace")
    return outcomes


def build_course_tags(seed, tier):
    return [PROVIDER_NAME, seed["name"], tier["name"]]


class Command(BaseCommand):
    help = (
        "Seed the client's curriculum-sheet pathways, their tiers and their "
        "courses. Additive and idempotent; touches nothing else."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--pathway",
            action="append",
            dest="pathways",
            metavar="KEY",
            help=(
                "Seed only this pathway, by its registry key. Repeatable. "
                "Omit to seed every one of them."
            ),
        )
        parser.add_argument(
            "--list",
            action="store_true",
            help="List the pathways this command knows about and do nothing else.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would change and roll the whole thing back.",
        )
        parser.add_argument(
            "--update-existing",
            action="store_true",
            help=(
                "Also refresh the sheet's own fields on courses that already "
                "exist (title, description, learning outcomes, difficulty, "
                "band tag). Never touches price, status, an uploaded thumbnail "
                "or any curriculum."
            ),
        )
        parser.add_argument(
            "--allow-shared-courses",
            action="store_true",
            help=(
                "Proceed even when a course this run would seed already "
                "belongs to another pathway. Off by default, because that is "
                "almost always two sheets colliding on one code rather than a "
                "course deliberately shared between bundles."
            ),
        )
        parser.add_argument(
            "--keep-pathway-copy",
            action="store_true",
            help=(
                "Leave each pathway's name, summary, description and price as "
                "they are. Use this once an admin has edited them in the "
                "portal and you only want new courses attached."
            ),
        )

    def handle(self, *args, **options):
        self.dry_run = options["dry_run"]
        self.update_existing = options["update_existing"]
        self.keep_pathway_copy = options["keep_pathway_copy"]
        self.allow_shared_courses = options["allow_shared_courses"]

        # Every seed in the registry is checked, not only the ones being run:
        # a malformed file is worth hearing about before it is the one you
        # asked for.
        try:
            validate()
        except SeedError as error:
            raise CommandError(f"The pathway seeds are malformed — {error}")

        seeds = self._selected(options["pathways"])

        if options["list"]:
            for seed in PATHWAY_SEEDS:
                shape = (
                    f"awaiting its curriculum sheet — {seed_status(seed).lower()}"
                    if not seed["courses"]
                    else f"{len(seed['courses'])} courses, {len(seed['tiers'])} tiers"
                )
                self.stdout.write(f"  {seed['key']:<28} {seed['name']} ({shape})")
            return

        self._assert_codes_are_free(seeds)

        try:
            with transaction.atomic():
                self._ensure_thumbnail_assets(seeds)
                for seed in seeds:
                    self._seed_one(seed)
                if self.dry_run:
                    raise _DryRun()
        except _DryRun:
            self.stdout.write(
                self.style.WARNING("\nDry run — every change above was rolled back.")
            )
            return

        self.stdout.write(self.style.SUCCESS("\nDone."))

    def _selected(self, keys):
        if not keys:
            return list(PATHWAY_SEEDS)
        by_key = {seed["key"]: seed for seed in PATHWAY_SEEDS}
        unknown = [key for key in keys if key not in by_key]
        if unknown:
            raise CommandError(
                f"No pathway named {', '.join(unknown)}. Known: "
                f"{', '.join(sorted(by_key))}."
            )
        # In registry order rather than the order they were typed, so the run
        # reads the same however the flags were written.
        return [seed for seed in PATHWAY_SEEDS if seed["key"] in set(keys)]

    def _assert_codes_are_free(self, seeds):
        """Refuses a run whose codes are already owned by another pathway.

        `validate` can only see the registry; this is the half that depends on
        what a particular database holds, and it is the check that would have
        caught the recruiting sheet numbering its courses REC-101…REC-510 over
        ten courses The Recruiting Readiness Pathway already owned, each with
        six or seven hand-authored modules. Adopting them would have attached
        them to a second bundle under the wrong titles.

        A code that exists but belongs to **no** pathway is fine and is adopted
        as before — that is a course an admin made by hand, or one left behind
        by an earlier run — so only a real conflict stops anything. Run before
        the transaction opens, so a refusal has written nothing at all.
        """
        wanted = {
            course["code"]: seed["name"]
            for seed in seeds
            for course in seed["courses"]
        }
        # A pathway a seed is deliberately adopting from is not a clash: that
        # is the declared exception, and the move is what this run is for.
        own_slugs = {seed["slug"] for seed in PATHWAY_SEEDS} | {
            seed["adopt"]["from_pathway_slug"]
            for seed in PATHWAY_SEEDS
            if seed.get("adopt")
        }
        clashes = (
            PathwayCourse.objects.filter(course__code__in=wanted)
            .exclude(pathway__slug__in=own_slugs)
            .select_related("course", "pathway")
            .order_by("course__code")
        )

        lines = [
            f"    {pc.course.code} is {pc.course.title!r} in "
            f"{pc.pathway.name!r}, but {wanted[pc.course.code]!r} wants that code"
            for pc in clashes
        ]
        if not lines:
            return

        message = (
            f"{len(lines)} course code(s) already belong to another pathway:\n"
            + "\n".join(lines)
            + "\n\n  Two curriculum sheets have collided on one numbering. "
            "Give the new sheet its own prefix in its `_pathway_seeds` module "
            "and keep its running order, the way the Coaching sheet keeps COH- "
            "and the recruiting sheet keeps NIL-. Renaming the courses above "
            "would rewrite a bundle somebody may have bought.\n"
            "  Pass --allow-shared-courses only if sharing them really is what "
            "you want."
        )
        if self.allow_shared_courses:
            self.stdout.write(self.style.WARNING(f"  ! {message}"))
            return
        raise CommandError(message)

    def _seed_one(self, seed):
        self.stdout.write(self.style.MIGRATE_HEADING(f"\n{seed['name']}"))
        category = self._category(seed)
        courses_by_code = self._seed_courses(seed, category)
        adopted = self._resolve_adopted(seed)
        pathway = self._upsert_pathway(seed)
        tiers_by_index = self._seed_pathway_tiers(seed, pathway)
        self._attach_courses(seed, pathway, tiers_by_index, courses_by_code, adopted)
        self._attach_to_ladder(seed, pathway)
        self._archive_emptied_source(seed)

    def _category(self, seed):
        category, created = Category.objects.get_or_create(
            name=seed["category"], defaults={"slug": slugify(seed["category"])}
        )
        if created:
            self.stdout.write(f"  + category {seed['category']}")
        return category

    # ------------------------------------------------------------ photographs

    def _ensure_thumbnail_assets(self, seeds):
        """Copies the shipped photographs into MEDIA_ROOT, once.

        A file already there is **never overwritten**: on a server seeded by
        the retired `seeddata` command these exact files are already in place
        under these exact names (they were recovered from its assets rather
        than re-sourced), and on any other server a file under one of these
        names can only be one somebody put there on purpose.

        This is a filesystem write and so is not covered by `--dry-run`'s
        transaction — which is why a dry run does not do it, and reports what
        it would have copied instead. Nothing is deleted either way.
        """
        destination = Path(settings.MEDIA_ROOT) / SEED_THUMBNAIL_DIR
        copied = present = 0
        missing = []

        # Only the pools this run will actually hand out. A seed still
        # awaiting its curriculum sheet has no courses to card, and warning
        # that its category ships no photographs would be a complaint about a
        # file nothing is going to ask for.
        for stem in sorted(
            {slugify(seed["category"]) for seed in seeds if seed["courses"]}
        ):
            for index in range(THUMBNAILS_PER_CATEGORY):
                name = f"{stem}-{index + 1}.jpg"
                if not (ASSET_DIR / name).exists():
                    missing.append(name)
                    continue
                if (destination / name).exists():
                    present += 1
                    continue
                if not self.dry_run:
                    destination.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ASSET_DIR / name, destination / name)
                copied += 1

        if missing:
            self.stdout.write(
                self.style.WARNING(
                    f"  ! not shipped in {ASSET_DIR}: {', '.join(missing)} — the "
                    "courses they would have carded will be created without a "
                    "thumbnail, and their cards will render the placeholder."
                )
            )
        verb = "would be copied" if self.dry_run else "copied"
        self.stdout.write(
            f"Photographs: {copied} {verb} into MEDIA_ROOT, {present} already there."
        )

    def _thumbnail_names(self, seed, category):
        """`{course code: "course_thumbnails/seed/professional-2.jpg"}`.

        Rank in title order **within the whole category**, not within this
        pathway, because that is the order the catalog lists them in and a
        category may hold courses from another pathway or from before this
        command existed. A course whose image file is not on this machine is
        simply left out, and gets no thumbnail.

        A dry run reads the repository as well as MEDIA_ROOT, for the same
        reason `_ensure_thumbnail_assets` copies nothing there: it reports the
        thumbnails a real run would assign, not the ones this machine happens
        to be holding already.
        """
        media_root = Path(settings.MEDIA_ROOT)
        stem = slugify(seed["category"])
        available = {
            index: f"{SEED_THUMBNAIL_DIR}/{stem}-{index + 1}.jpg"
            for index in range(THUMBNAILS_PER_CATEGORY)
            if (media_root / SEED_THUMBNAIL_DIR / f"{stem}-{index + 1}.jpg").exists()
            or (self.dry_run and (ASSET_DIR / f"{stem}-{index + 1}.jpg").exists())
        }
        if not available:
            return {}

        codes = [course["code"] for course in seed["courses"]]
        titles = [(build_course_title(c), c["code"]) for c in seed["courses"]] + [
            (title, None)
            for title in Course.objects.filter(category=category)
            .exclude(code__in=codes)
            .values_list("title", flat=True)
        ]
        # Case-folded, because the database collation that actually orders the
        # catalog is case-insensitive and a plain ASCII sort disagrees with it
        # often enough to put two cards of the same picture next to each other.
        titles.sort(key=lambda pair: pair[0].casefold())

        names = {}
        for rank, (_title, code) in enumerate(titles):
            if code is None:
                continue
            thumbnail = available.get(rank % THUMBNAILS_PER_CATEGORY)
            if thumbnail:
                names[code] = thumbnail
        return names

    # ----------------------------------------------------------- adoption

    def _resolve_adopted(self, seed):
        """`[(Course, tier index), ...]` for a seed's `adopt` block.

        Looks the courses up and **never creates one**: an adopted course is by
        definition one that already exists somewhere else, so a code nothing
        carries is a mistake in the seed or a database that never had the old
        pathway, and inventing a row would be the wrong answer to both.
        """
        adopt = seed.get("adopt")
        if not adopt:
            return []

        wanted = {entry["code"]: entry["tier"] for entry in adopt["courses"]}
        found = {c.code: c for c in Course.objects.filter(code__in=wanted)}
        missing = sorted(set(wanted) - set(found))
        if missing:
            self.stdout.write(
                self.style.WARNING(
                    f"  ! nothing to adopt for {', '.join(missing)} — no course "
                    "carries that code here, so it is skipped."
                )
            )
        # In the block's own order, so the band each lands in reads the way the
        # file lists them.
        return [
            (found[entry["code"]], entry["tier"])
            for entry in adopt["courses"]
            if entry["code"] in found
        ]

    def _adoptable(self, seed, pathway, adopted, attached):
        """The adopted courses this run may still touch.

        One qualifies while it is **still in the source pathway** (the move has
        not happened yet) or **already in this one** (it has, and this is a
        rerun). Anything else is a course somebody has since moved of their own
        accord, and putting it back would undo a decision this command has no
        business second-guessing — so it is reported and left where it is.
        """
        adopt = seed.get("adopt")
        if not adopt or not adopted:
            return list(adopted)

        in_source = set(
            PathwayCourse.objects.filter(
                pathway__slug=adopt["from_pathway_slug"],
                course__in=[course for course, _tier in adopted],
            ).values_list("course_id", flat=True)
        )
        keep, moved_on = [], []
        for course, tier_index in adopted:
            if course.id in attached or course.id in in_source:
                keep.append((course, tier_index))
            else:
                moved_on.append(course.code)
        if moved_on:
            self.stdout.write(
                f"    {len(moved_on)} adopted course(s) are no longer in "
                f"{adopt['from_pathway_slug']!r} and not here either, so they "
                f"are left where they are: {', '.join(sorted(moved_on))}"
            )
        return keep

    def _detach_from_source(self, seed, pathway, adopted):
        """Removes the adopted courses from the pathway they came from.

        Only from the slug the block names, and only while they are still
        there: a course an admin has since moved elsewhere, or one already in
        this pathway, is left exactly where it is, so a rerun is a no-op and an
        admin's later decision is never undone. Nothing but the join row is
        deleted — the course, its modules, its enrolments and the source
        pathway all stay.
        """
        adopt = seed.get("adopt")
        if not adopt or not adopted:
            return
        source = Pathway.objects.filter(slug=adopt["from_pathway_slug"]).first()
        if source is None or source.pk == pathway.pk:
            return

        rows = PathwayCourse.objects.filter(
            pathway=source, course__in=[course for course, _tier in adopted]
        )
        moved = [row.course.code for row in rows.select_related("course")]
        if not moved:
            return
        rows.delete()
        self.stdout.write(
            f"  - detached {len(moved)} course(s) from {source.name!r}: "
            f"{', '.join(sorted(moved))}"
        )

    def _archive_emptied_source(self, seed):
        """Archives the pathway an `adopt` block emptied.

        A published, priced bundle advertising "0 courses" is worse than one
        out of the catalog, and archiving is one click to undo in the admin.
        It is **never deleted**, and neither are its own bands, its audiences,
        its ladder rungs or the purchase rows against it — a student who bought
        it keeps every course they reached through it, because an enrolment
        belongs to the course.

        Anything still attached to it means it was not this command that
        emptied it, so it is left published and the run says so.
        """
        adopt = seed.get("adopt")
        if not adopt or not adopt["archive_source_when_empty"]:
            return
        source = Pathway.objects.filter(slug=adopt["from_pathway_slug"]).first()
        if source is None:
            return

        remaining = PathwayCourse.objects.filter(pathway=source).count()
        if remaining:
            self.stdout.write(
                f"    {source.name!r} still holds {remaining} course(s), "
                "so it is left as it is."
            )
            return
        if source.status == Status.ARCHIVED:
            return
        source.status = Status.ARCHIVED
        source.save(update_fields=["status", "updated_at"])
        self.stdout.write(
            self.style.WARNING(
                f"  ~ {source.name!r} is now empty and has been ARCHIVED "
                "(reversible in Admin -> Pathways)."
            )
        )

    # ---------------------------------------------------------------- courses

    def _seed_courses(self, seed, category):
        if not seed["courses"]:
            # Awaiting its curriculum sheet. Nothing is created, and in
            # particular no photograph pool is read: there is nothing to card.
            self.stdout.write(
                "  Courses: none yet — this pathway is awaiting its curriculum "
                "sheet."
            )
            return {}

        tiers_by_index = {index: t for index, t in enumerate(seed["tiers"], start=1)}
        thumbnails = self._thumbnail_names(seed, category)
        # Fixed seed, consumed in list order, so prices are reproducible.
        rng = random.Random(seed["price_seed"])
        tag_cache = {}

        def get_tag(name):
            if name not in tag_cache:
                tag_cache[name] = Tag.objects.get_or_create(name=name)[0]
            return tag_cache[name]

        courses_by_code = {}
        created = []
        created_count = updated_count = untouched_count = carded_count = 0

        for course_def in seed["courses"]:
            tier = tiers_by_index[course_def["tier"]]
            amount = rng.choice(COURSE_AMOUNT_CHOICES)
            code = course_def["code"]
            course = Course.objects.filter(code=code).first()

            if course is None:
                course = Course.objects.create(
                    code=code,
                    title=build_course_title(course_def),
                    slug=self._free_course_slug(course_def),
                    description=build_course_description(seed, course_def, tier),
                    category=category,
                    status=Status.PUBLISHED,
                    difficulty=tier["difficulty"],
                    amount=Decimal(amount),
                    learning_outcomes=build_learning_outcomes(seed, course_def, tier),
                    thumbnail=thumbnails.get(code, ""),
                )
                course.tags.set(get_tag(name) for name in build_course_tags(seed, tier))
                created.append(course)
                created_count += 1
            else:
                # A card photograph is given to a course that has **none at
                # all**, on every run and whether or not `--update-existing`
                # was passed, for the reason the retired `seeddata` assigned
                # thumbnails on a reseed as well as on create: an environment
                # seeded before the images were in place holds courses with a
                # blank thumbnail for ever otherwise, and `get_or_create`'s
                # `defaults` would never reach them. Filling an empty field
                # replaces nothing, and an admin's own upload is never touched
                # because it is not empty.
                if not course.thumbnail and thumbnails.get(code):
                    course.thumbnail = thumbnails[code]
                    course.save(update_fields=["thumbnail", "updated_at"])
                    carded_count += 1

                if self.update_existing and self._refresh_course(
                    seed, course, course_def, tier, get_tag
                ):
                    updated_count += 1
                else:
                    untouched_count += 1

            courses_by_code[code] = course

        # A course nobody teaches cannot be enrolled, so a pathway built out
        # of them sells a bundle that opens nothing — which is exactly what
        # every sheet seeded here used to do. Staffed on creation only, so a
        # course an admin has already assigned keeps its own teacher; the
        # rules live in `courses.staffing`.
        staffed = staff_courses(created)

        self.stdout.write(
            f"  Courses: {created_count} created, {updated_count} refreshed, "
            f"{carded_count} given a photograph, "
            f"{untouched_count} already present and left alone."
        )
        if created and not staffed:
            self.stdout.write(
                self.style.WARNING(
                    "  No teacher accounts are carrying courses, so the new ones "
                    "have no instructor and cannot be enrolled yet. Run "
                    "`manage.py assign_instructors` once the faculty exists."
                )
            )
        elif staffed:
            self.stdout.write(f"  Instructors: {len(staffed)} new course(s) staffed.")
        return courses_by_code

    def _free_course_slug(self, course_def):
        """The course's slug, with a numeric tail if something else holds it.

        `Course.slug` is unique across the catalog. These titles open with a
        code nothing else uses, so a collision means a course was created by
        hand under the same name — in which case taking a free slug is the only
        thing that lets this one be created at all.
        """
        slug = build_course_slug(course_def)
        if not Course.objects.filter(slug=slug).exists():
            return slug
        for suffix in range(2, 100):
            candidate = f"{slug}-{suffix}"
            if not Course.objects.filter(slug=candidate).exists():
                self.stdout.write(
                    self.style.WARNING(
                        f"  ! slug {slug} is taken; {course_def['code']} will "
                        f"live at /courses/{candidate}"
                    )
                )
                return candidate
        raise CommandError(f"Could not find a free slug for {course_def['code']}.")

    def _refresh_course(self, seed, course, course_def, tier, get_tag):
        """`--update-existing`: the sheet's own fields, and only those.

        Price, status, slug, an uploaded thumbnail and every module, lesson,
        assignment and quiz are left exactly as they are — those are an admin's
        or a teacher's, not the sheet's. The band tag is replaced rather than
        added to, so a course moved between tiers does not end up carrying both.
        """
        fields = {
            "title": build_course_title(course_def),
            "description": build_course_description(seed, course_def, tier),
            "learning_outcomes": build_learning_outcomes(seed, course_def, tier),
            "difficulty": tier["difficulty"],
        }
        changed = [f for f, value in fields.items() if getattr(course, f) != value]
        if changed:
            for field in changed:
                setattr(course, field, fields[field])
            # `Course.save` re-reads the grade range out of the description, so
            # grade_min/grade_max are named here too or they would be written
            # and then not saved.
            course.save(update_fields=changed + ["grade_min", "grade_max", "updated_at"])

        wanted = set(build_course_tags(seed, tier))
        current = set(course.tags.values_list("name", flat=True))
        # Only the labels this command owns are candidates for removal: a tag
        # an admin added is left alone.
        ours = {t["name"] for t in seed["tiers"]} | {PROVIDER_NAME, seed["name"]}
        stale = (current & ours) - wanted
        if stale:
            course.tags.remove(*Tag.objects.filter(name__in=stale))
        missing = wanted - current
        if missing:
            course.tags.add(*[get_tag(name) for name in missing])

        return bool(changed or stale or missing)

    # --------------------------------------------------------------- pathway

    def _upsert_pathway(self, seed):
        """The pathway row, found by slug and then by name.

        The slug is written once at creation and is not exposed by the write
        serializer, so it is the one handle an admin cannot change; the name
        lookup behind it adopts an environment whose slug drifted rather than
        creating a second pathway beside it — which would take a rename's
        purchases, artwork and hand-attached courses out of view.
        """
        pathway = (
            Pathway.objects.filter(is_custom=False, slug=seed["slug"]).first()
            or Pathway.objects.filter(is_custom=False, name=seed["name"]).first()
        )
        fields = {
            "name": seed["name"],
            "summary": seed["summary"],
            "description": seed["description"],
            "status": self._status_for(seed, pathway),
            "base_price": Decimal(seed["base_price"]),
        }

        if pathway is None:
            pathway = Pathway.objects.create(
                is_custom=False, slug=seed["slug"], **fields
            )
            self.stdout.write(
                self.style.SUCCESS(f"  + pathway created ({fields['status']})")
            )
            self._set_audiences(seed, pathway)
            return pathway

        self.stdout.write(f"  = pathway already there (id {pathway.pk})")
        if self.keep_pathway_copy:
            self.stdout.write("    copy and price left as they are (--keep-pathway-copy)")
        else:
            changed = [f for f, value in fields.items() if getattr(pathway, f) != value]
            if changed:
                for field in changed:
                    setattr(pathway, field, fields[field])
                pathway.save(update_fields=changed + ["updated_at"])
                self.stdout.write(f"    refreshed {', '.join(changed)}")
        # Audiences are an admin's once the row exists, but a pathway that has
        # somehow ended up on no card is on no "Who it's for" page either,
        # which is the one state worth repairing.
        if not pathway.audiences.exists():
            self._set_audiences(seed, pathway)
        return pathway

    def _status_for(self, seed, pathway):
        """The status to write.

        A finished sheet behaves exactly as it always has: its status is the
        seed's and is refreshed on every run, so a pathway archived by mistake
        comes back with the next one.

        A seed **awaiting its curriculum sheet** is the exception, and only
        while it is empty. Whether a bundle with nothing in it belongs in the
        catalog is a live decision while the courses are being written — it
        advertises "0 courses" beside a price and `checkout_pathways` will
        sell it — so the seed's status creates the row and is never asserted
        over it again. Taking one back out in Admin → Pathways therefore
        holds, which it would not if this re-published it every run; the
        retired `seeddata` did exactly that to The Emotional Intelligence
        Pathway and there was no way to pull it from the catalog at all. The
        moment the sheet lands the seed stops being empty and its status is
        the sheet's again.
        """
        wanted = (
            Status.PUBLISHED if seed_status(seed) == "PUBLISHED" else Status.DRAFT
        )
        if pathway is None or seed["courses"]:
            return wanted
        return pathway.status

    def _set_audiences(self, seed, pathway):
        wanted = seed["audience_slugs"]
        audiences = {a.slug: a for a in Audience.objects.filter(slug__in=wanted)}
        missing = [slug for slug in wanted if slug not in audiences]
        if missing:
            # Audiences are never created here: each one is paired with
            # hand-authored copy and artwork in `frontend/src/data/audiences.js`
            # and a row with no profile there would have no page.
            self.stdout.write(
                self.style.WARNING(
                    f"  ! no audience rows for {', '.join(missing)} — skipped"
                )
            )
        found = [audiences[slug] for slug in wanted if slug in audiences]
        if not found:
            self.stdout.write(
                self.style.WARNING(
                    "  ! on no audience card, so it will not appear on any "
                    "Who it's for page."
                )
            )
            return
        pathway.audiences.set(found)
        # Which card leads with it, read off the front of the same list rather
        # than named twice. It has to be one of `audiences` above, which is the
        # rule `PathwayWriteSerializer` enforces on the API.
        pathway.primary_audience = found[0]
        pathway.save(update_fields=["primary_audience", "updated_at"])
        self.stdout.write(
            f"    audiences: {', '.join(a.slug for a in found)} (leads {found[0].slug})"
        )

    # ------------------------------------------------------------------ bands

    def _seed_pathway_tiers(self, seed, pathway):
        """A pathway's bands, upserted by (pathway, name) and never deleted."""
        tiers_by_index = {}
        created_count = 0
        for index, tier_def in enumerate(seed["tiers"], start=1):
            tier, created = PathwayTier.objects.get_or_create(
                pathway=pathway,
                name=tier_def["name"],
                defaults={
                    "focus_area": tier_def["focus_area"],
                    "order": self._free_tier_order(pathway, index),
                },
            )
            created_count += bool(created)
            if not created and tier.focus_area != tier_def["focus_area"]:
                # Editorial copy, refreshed. `order` is not: where a band sits
                # is a choice an admin may have made, and the (pathway, order)
                # unique index would collide with one they moved.
                tier.focus_area = tier_def["focus_area"]
                tier.save(update_fields=["focus_area", "updated_at"])
            tiers_by_index[index] = tier
        # A pathway awaiting its curriculum sheet has no bands, and saying so
        # in a line of zeroes adds nothing to what `_seed_courses` just said.
        if seed["tiers"]:
            self.stdout.write(
                f"  Tiers: {created_count} created, "
                f"{len(seed['tiers']) - created_count} already there."
            )
        return tiers_by_index

    def _free_tier_order(self, pathway, wanted):
        """`wanted`, or the next free slot if an admin's band already holds it.

        `(pathway, order)` is uniquely indexed, so a band created by hand at
        position 1 would otherwise make this command fail outright instead of
        taking the next place in the list.
        """
        taken = set(
            PathwayTier.objects.filter(pathway=pathway).values_list("order", flat=True)
        )
        if wanted not in taken:
            return wanted
        return get_next_order(PathwayTier.objects.filter(pathway=pathway))

    # ------------------------------------------------------------ attachments

    def _attach_courses(self, seed, pathway, tiers_by_index, courses_by_code, adopted=()):
        """Attaches a pathway's courses and files them under their bands.

        Attachments are added and never removed, and a course is filed under a
        band only while it is filed nowhere — so a course an admin attached by
        hand, and a course an admin moved into a different band, both survive a
        rerun untouched.

        Adopted courses (a seed's `adopt` block) are attached here too, after
        the sheet's own courses in each band. They need no further ordering
        work: `PATHWAY_COURSE_ORDERING` reads the band first and then `order`,
        so a course appended at the end of the list still lands at the end of
        its own band.

        **Adoption is a move, not a standing attachment**, which is the one
        place this method departs from "added, never removed". A seeded course
        detached by an admin is re-attached on the next run, because the sheet
        says it belongs here; an adopted course is not, because the sheet says
        nothing about it at all — it belongs to the pathway it came from, and
        this run is a one-time move. So one is adopted only while it is still
        in the source pathway, or already here; a course an admin has since
        moved somewhere else of their own accord is left exactly there.
        """
        attached = {
            pc.course_id: pc
            for pc in PathwayCourse.objects.filter(pathway=pathway).select_related("tier")
        }
        was_unfiled = all(pc.tier_id is None for pc in attached.values())
        before = len(attached)

        adopted = self._adoptable(seed, pathway, adopted, attached)
        self._detach_from_source(seed, pathway, adopted)

        # Band by band: the sheet's own courses in the sheet's order, then
        # anything adopted into that band. On a first run this is also the
        # order `_apply_sheet_order` writes.
        adopted_by_tier = {}
        for course, tier_index in adopted:
            adopted_by_tier.setdefault(tier_index, []).append(course)
        plan = []
        for index in sorted(tiers_by_index):
            plan += [
                (courses_by_code[d["code"]], index)
                for d in seed["courses"]
                if d["tier"] == index
            ]
            plan += [(course, index) for course in adopted_by_tier.get(index, [])]

        ordered_rows = []
        filed = 0
        adopted_ids = {course.id for course, _tier in adopted}
        newly_adopted = 0
        for course, tier_index in plan:
            pathway_course = attached.get(course.id)
            if pathway_course is None:
                # Appended at the next free order rather than at the list
                # index: on a rerun the pathway's courses may have been
                # reordered in the admin, and a fixed index would collide with
                # the (pathway, order) unique constraint.
                pathway_course = PathwayCourse.objects.create(
                    pathway=pathway,
                    course=course,
                    order=get_next_order(PathwayCourse.objects.filter(pathway=pathway)),
                )
                attached[course.id] = pathway_course
                if course.id in adopted_ids:
                    newly_adopted += 1

            tier = tiers_by_index[tier_index]
            ordered_rows.append((pathway_course, tier))
            if pathway_course.tier_id is None:
                pathway_course.tier = tier
                pathway_course.save(update_fields=["tier", "updated_at"])
                filed += 1

        adopted_note = f" ({newly_adopted} adopted)" if newly_adopted else ""
        # Nothing to attach and nothing already attached is a pathway awaiting
        # its curriculum sheet; a line of zeroes repeats what `_seed_courses`
        # said. A course an admin attached by hand still counts, so it is still
        # reported.
        if plan or attached:
            self.stdout.write(
                f"  Pathway courses: {len(attached) - before} attached{adopted_note}, "
                f"{filed} filed under a tier, {len(attached)} in the bundle."
            )

        # The sheet's running order is written once: on the run that first
        # files this pathway, and only when the plan accounts for every course
        # attached — the rewrite renumbers from 1, and a course an admin
        # attached by hand is not in the plan, so it would be left holding an
        # order this is about to hand to somebody else.
        if was_unfiled and ordered_rows and len(ordered_rows) == len(attached):
            self._apply_sheet_order(pathway, ordered_rows)
            self.stdout.write("    the sheet's running order was applied.")

    def _apply_sheet_order(self, pathway, ordered_rows):
        """Staged through a temporary offset range, the shape
        `pathways.services.reorder_pathway_courses` uses and for the same
        reason: `(pathway, order)` is a non-deferrable partial unique index, so
        two courses swapping places collide if the final values are written in
        one pass."""
        highest = (
            PathwayCourse.objects.filter(pathway=pathway).aggregate(highest=Max("order"))[
                "highest"
            ]
            or 0
        )
        offset = highest + len(ordered_rows) + 1
        for index, (pathway_course, _tier) in enumerate(ordered_rows):
            PathwayCourse.objects.filter(pk=pathway_course.pk).update(order=offset + index)
        for index, (pathway_course, _tier) in enumerate(ordered_rows, start=1):
            PathwayCourse.objects.filter(pk=pathway_course.pk).update(order=index)

    def _attach_to_ladder(self, seed, pathway):
        """Hangs the pathway off its `tiers.Tier` rungs — the other axis, which
        groups whole pathways rather than the courses inside one.

        Added and never moved or removed. A rung this database does not have is
        reported and skipped rather than created: the ladder is a fixed
        nine-rung structure with its own copy and artwork.
        """
        for name in seed["ladder_tier_names"]:
            tier = Tier.objects.filter(name=name).first()
            if tier is None:
                self.stdout.write(
                    self.style.WARNING(f"  ! no ladder tier named {name!r} — skipped")
                )
                continue
            _, created = TierPathway.objects.get_or_create(
                tier=tier,
                pathway=pathway,
                defaults={"order": get_next_order(TierPathway.objects.filter(tier=tier))},
            )
            if created:
                self.stdout.write(f"  + ladder: {name}")


class _DryRun(Exception):
    """Rolls `--dry-run`'s transaction back. Never escapes `handle`."""
