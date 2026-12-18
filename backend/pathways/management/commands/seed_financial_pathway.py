"""Seeds The Financial Literacy, Taxes & Wealth Protection Pathway.

One command, one pathway. It creates (or adopts) the pathway, its five
Developmental Tiers and the fifty FIN-101…FIN-510 courses from the client's
master curriculum sheet, attaches the courses to the bands they are listed
under, puts the pathway on the audience cards and the unlock ladder, and
touches **nothing else in the database**.

    python manage.py seed_financial_pathway              # do it
    python manage.py seed_financial_pathway --dry-run    # say what it would do

Written to be run on a server holding real data, so every write is additive or
an upsert on a natural key and nothing is ever deleted:

* **A course is matched by its code.** One that is already there is left
  exactly as it is — an admin may have edited its copy, priced it, uploaded a
  thumbnail or written curriculum into it. Pass `--update-existing` to refresh
  the sheet's own fields (title, description, learning outcomes, difficulty,
  band tag) on courses that already exist; it still never touches a price, a
  status, an uploaded thumbnail or any module, lesson, assignment or quiz.
* **The pathway is matched by slug**, the one handle on it an admin cannot
  change (`PathwayWriteSerializer` does not expose it), with a fallback to the
  name so an environment whose slug drifted is adopted rather than duplicated.
  Its name, summary, description and price are refreshed from the sheet unless
  `--keep-pathway-copy` is passed; its audiences, lead, intro video, artwork
  and every optional marketing field are set on first creation only, because
  after that they are an admin's.
* **Bands are upserted by (pathway, name) and never deleted**, the rule
  `seeddata._seed_pathway_tiers` followed: a band an admin added or renamed is
  indistinguishable here from one the sheet dropped.
* **A course is filed under a band only while it is filed nowhere**, so an
  admin's own filing survives a rerun, and the sheet's running order is
  written **once** — on the run that first files this pathway, and only when
  every attached course was unfiled and the plan accounts for all of them.
* **Course attachments are added, never removed**, and the ladder rungs the
  pathway hangs off are added, never moved.
* **The card photographs are shipped in the repository** (`_assets/course_images/`)
  and copied into `MEDIA_ROOT/course_thumbnails/seed/`, so this works on a
  server with no outbound network. A file already there is never overwritten,
  and a course is only ever given a photograph when it has none — an admin's
  own upload is left alone.

Running it twice in a row is a no-op the second time. Nothing outside this
pathway, its fifty courses and the rows joining them is read for writing.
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
from pathways.models import Audience, Pathway, PathwayCourse, PathwayTier
from tiers.models import Tier, TierPathway

from ._financial_pathway_defs import (
    CATEGORY_NAME,
    COURSE_DEFS,
    GRADE_SEGMENT,
    LADDER_TIER_NAMES,
    PATHWAY_AUDIENCE_SLUGS,
    PATHWAY_DEF,
    PATHWAY_NAME,
    PATHWAY_SLUG,
    PROVIDER_NAME,
    TIER_DEFS,
)

# A price per course, drawn from the same ladder `seeddata` drew the rest of
# the catalog from ($20…$290 in tens) and from a fixed seed consumed in
# COURSE_DEFS order, so a rerun — and a second environment — produces exactly
# the same amounts. Only ever written when a course is first created.
COURSE_AMOUNT_CHOICES = list(range(20, 300, 10))
PRICE_SEED = 51050

# The four card photographs, **shipped in the repository** rather than
# downloaded (`_assets/course_images/`, CC0, provenance in that folder's
# CREDITS.md), so a server with no outbound network still ends with a catalog
# that has pictures. They are copied into MEDIA_ROOT under their own `seed/`
# folder — its own folder so a seeded photograph stays distinguishable from an
# admin's upload, which lands directly in `course_thumbnails/` — and a file
# already there is never overwritten.
#
# Fifty courses have no fifty meaningful photographs, so the four are pooled
# and handed out by each course's **rank in title order within its category**,
# which is the order every catalog surface lists courses in
# (`courses/views.py` sorts by title). Ranked any other way the pool is handed
# out in an order unrelated to the one people read and the same picture lands
# twice in one row; ranked this way the repeats fall on a diagonal.
ASSET_DIR = Path(__file__).resolve().parent / "_assets" / "course_images"
SEED_THUMBNAIL_DIR = "course_thumbnails/seed"
THUMBNAILS_PER_CATEGORY = 4


def build_course_title(course_def):
    """"FIN-101: Money Mindset, Values & Financial Self-Awareness".

    The catalog's convention for a pathway course: the code leads the title, so
    a student reading a list of fifty knows where each one sits without opening
    it, and `build_course_slug` does not have to append the code again.
    """
    return f"{course_def['code']}: {course_def['name']}"


def build_course_slug(course_def):
    """`/courses/<slug>` for one course. The title already opens with the code,
    which is unique, so it slugifies as-is."""
    return slugify(build_course_title(course_def))


def build_course_description(course_def, tier_def):
    """The course page's prose plus the structured segment every surface reads.

    Three paragraphs, the shape the Cool Nerds academy block uses — because
    this sheet, like that one, gives a Focus *Area* (a subject area describing
    the whole band) rather than the one-line focus the athlete sheets gave:

        Focus area: Budgeting, Credit Building & Daily Cash Flow

        Core competencies: Identifying money beliefs, ...

        Provider: Cool Nerds · 1 credit · Grades 9–12 · Tier 1: Core Money
        Foundations · Audience: All · Format: Online

    The last line is machine-read in three places and must keep this shape:
    `courses.grades.parse_grade_range` fills `grade_min`/`grade_max` from its
    "· Grades 9–12 ·" segment on every save, `courses.levels.parse_level_label`
    reads the band back out of "· Tier N: … ·", and the frontend's
    `parseCourseDescription` splits the whole line on "·" into the course
    page's "Course details" list. "Audience:" is the sheet's own Target
    Audience column, which the other sheets did not have — it parses as one
    more fact in that list and is read by nothing.
    """
    return (
        f"Focus area: {tier_def['focus_area']}\n\n"
        f"Core competencies: {course_def['core']}\n\n"
        f"Provider: {PROVIDER_NAME} · 1 credit · {GRADE_SEGMENT} · "
        f"{tier_def['name']} · Audience: {course_def['audience']} · Format: Online"
    )


def build_learning_outcomes(course_def, tier_def):
    """"What you'll learn" on the course page, from the sheet's own columns."""
    return [
        f"Focus area: {tier_def['focus_area']}",
        f"Core competencies: {course_def['core']}",
        f"Sits in {tier_def['name']} of {PATHWAY_NAME}",
        f"Written for: {course_def['audience']}",
        "Track your progress module by module and review at your own pace",
    ]


def build_course_tags(tier_def):
    return [PROVIDER_NAME, PATHWAY_NAME, tier_def["name"]]


class Command(BaseCommand):
    help = (
        "Seed The Financial Literacy, Taxes & Wealth Protection Pathway: "
        "its 5 tiers and 50 FIN courses. Additive and idempotent; touches "
        "nothing else."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would change and roll the whole thing back.",
        )
        parser.add_argument(
            "--update-existing",
            action="store_true",
            help=(
                "Also refresh the sheet's own fields on FIN courses that "
                "already exist (title, description, learning outcomes, "
                "difficulty, band tag). Never touches price, status, an "
                "uploaded thumbnail or any curriculum."
            ),
        )
        parser.add_argument(
            "--keep-pathway-copy",
            action="store_true",
            help=(
                "Leave the pathway's name, summary, description and price as "
                "they are. Use this once an admin has edited them in the "
                "portal and you only want new courses attached."
            ),
        )

    def handle(self, *args, **options):
        self.dry_run = options["dry_run"]
        self.update_existing = options["update_existing"]
        self.keep_pathway_copy = options["keep_pathway_copy"]

        self._validate_defs()

        try:
            with transaction.atomic():
                self._run()
                if self.dry_run:
                    raise _DryRun()
        except _DryRun:
            self.stdout.write(
                self.style.WARNING("\nDry run — every change above was rolled back.")
            )
            return

        self.stdout.write(self.style.SUCCESS("\nDone."))

    # ------------------------------------------------------------------ setup

    def _validate_defs(self):
        """Catches an editing mistake in the defs before a single row is
        written, so a bad run never leaves the pathway half-built."""
        codes = [d["code"] for d in COURSE_DEFS]
        if len(codes) != len(set(codes)):
            raise CommandError("Duplicate course code in COURSE_DEFS.")
        names = [t["name"] for t in TIER_DEFS]
        if len(names) != len(set(names)):
            raise CommandError("Duplicate tier name in TIER_DEFS.")
        for course_def in COURSE_DEFS:
            if not 1 <= course_def["tier"] <= len(TIER_DEFS):
                raise CommandError(
                    f"{course_def['code']} names tier {course_def['tier']}, "
                    f"which is not one of the {len(TIER_DEFS)} in TIER_DEFS."
                )
        if slugify(PATHWAY_NAME) != PATHWAY_SLUG:
            raise CommandError(
                f"PATHWAY_SLUG is {PATHWAY_SLUG!r} but the name slugifies to "
                f"{slugify(PATHWAY_NAME)!r}."
            )
        # The code list has to stay grouped by band: the courses are attached
        # and ordered in list order, and a band interleaved with another would
        # read as two bands on the pathway outline.
        seen = []
        for course_def in COURSE_DEFS:
            if not seen or seen[-1] != course_def["tier"]:
                if course_def["tier"] in seen:
                    raise CommandError(
                        f"COURSE_DEFS is not grouped by tier: {course_def['code']} "
                        f"reopens tier {course_def['tier']}."
                    )
                seen.append(course_def["tier"])

    def _run(self):
        category = self._category()
        self._ensure_thumbnail_assets()
        courses_by_code = self._seed_courses(category)
        pathway = self._upsert_pathway()
        tiers_by_index = self._seed_pathway_tiers(pathway)
        self._attach_courses(pathway, tiers_by_index, courses_by_code)
        self._attach_to_ladder(pathway)

    def _category(self):
        category, created = Category.objects.get_or_create(
            name=CATEGORY_NAME, defaults={"slug": slugify(CATEGORY_NAME)}
        )
        if created:
            self.stdout.write(f"  + category {CATEGORY_NAME}")
        return category

    # ---------------------------------------------------------------- courses

    def _ensure_thumbnail_assets(self):
        """Copies the four shipped photographs into MEDIA_ROOT, once.

        A file already there is **never overwritten**: on a server seeded by
        the retired `seeddata` command these exact four files are already in
        place under these exact names (they were recovered from its assets
        rather than re-sourced), and on any other server a file under one of
        these names can only be one somebody put there on purpose.

        This is a filesystem write and so is not covered by `--dry-run`'s
        transaction — which is why a dry run does not do it, and reports what
        it would have copied instead. Nothing is deleted either way.
        """
        destination = Path(settings.MEDIA_ROOT) / SEED_THUMBNAIL_DIR
        stem = slugify(CATEGORY_NAME)
        copied = present = missing = 0

        for index in range(THUMBNAILS_PER_CATEGORY):
            name = f"{stem}-{index + 1}.jpg"
            source = ASSET_DIR / name
            if not source.exists():
                missing += 1
                continue
            if (destination / name).exists():
                present += 1
                continue
            if self.dry_run:
                copied += 1
                continue
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination / name)
            copied += 1

        if missing:
            self.stdout.write(
                self.style.WARNING(
                    f"  ! {missing} of the {THUMBNAILS_PER_CATEGORY} shipped "
                    f"photographs are not in {ASSET_DIR} — the courses they "
                    "would have carded will be created without a thumbnail."
                )
            )
        verb = "would be copied" if self.dry_run else "copied"
        self.stdout.write(
            f"  photographs: {copied} {verb} into MEDIA_ROOT, "
            f"{present} already there."
        )

    def _thumbnail_names(self, category):
        """`{course code: "course_thumbnails/seed/legacy-family-offices-2.jpg"}`.

        Rank in title order **within the whole category**, not within this
        pathway, because that is the order the catalog lists them in and the
        category may already hold courses of its own. A course whose image file
        is not on this machine is simply left out, and gets no thumbnail.

        A dry run reads the repository rather than MEDIA_ROOT for the same
        reason `_ensure_thumbnail_assets` copies nothing there: it reports the
        thumbnails a real run would assign, not the ones this machine happens
        to be holding already.
        """
        media_root = Path(settings.MEDIA_ROOT)
        stem = slugify(CATEGORY_NAME)
        available = {
            index: f"{SEED_THUMBNAIL_DIR}/{stem}-{index + 1}.jpg"
            for index in range(THUMBNAILS_PER_CATEGORY)
            if (media_root / SEED_THUMBNAIL_DIR / f"{stem}-{index + 1}.jpg").exists()
            or (self.dry_run and (ASSET_DIR / f"{stem}-{index + 1}.jpg").exists())
        }
        if not available:
            return {}

        titles = [
            (build_course_title(d), d["code"]) for d in COURSE_DEFS
        ] + [
            (title, None)
            for title in Course.objects.filter(category=category)
            .exclude(code__in=[d["code"] for d in COURSE_DEFS])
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

    def _seed_courses(self, category):
        tiers_by_index = {index: t for index, t in enumerate(TIER_DEFS, start=1)}
        thumbnails = self._thumbnail_names(category)
        if not thumbnails:
            self.stdout.write(
                self.style.WARNING(
                    f"  ! no seed photographs for {CATEGORY_NAME} under "
                    f"{Path(settings.MEDIA_ROOT) / SEED_THUMBNAIL_DIR} — the "
                    "courses will be created without one, and their cards will "
                    "render the placeholder."
                )
            )
        # Fixed seed, consumed in list order, so prices are reproducible.
        rng = random.Random(PRICE_SEED)
        tag_cache = {}

        def get_tag(name):
            if name not in tag_cache:
                tag_cache[name] = Tag.objects.get_or_create(name=name)[0]
            return tag_cache[name]

        courses_by_code = {}
        created_count = updated_count = untouched_count = carded_count = 0

        for course_def in COURSE_DEFS:
            tier_def = tiers_by_index[course_def["tier"]]
            amount = rng.choice(COURSE_AMOUNT_CHOICES)
            code = course_def["code"]
            course = Course.objects.filter(code=code).first()

            if course is None:
                course = Course.objects.create(
                    code=code,
                    title=build_course_title(course_def),
                    slug=self._free_course_slug(course_def),
                    description=build_course_description(course_def, tier_def),
                    category=category,
                    status=Status.PUBLISHED,
                    difficulty=tier_def["difficulty"],
                    amount=Decimal(amount),
                    learning_outcomes=build_learning_outcomes(course_def, tier_def),
                    thumbnail=thumbnails.get(code, ""),
                )
                course.tags.set(get_tag(name) for name in build_course_tags(tier_def))
                created_count += 1
                self.stdout.write(f"  + course {code}")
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
                    self.stdout.write(f"  ~ course {code} given a photograph")

                if self.update_existing and self._refresh_course(
                    course, course_def, tier_def, get_tag
                ):
                    updated_count += 1
                    self.stdout.write(f"  ~ course {code} refreshed")
                else:
                    untouched_count += 1

            courses_by_code[code] = course

        self.stdout.write(
            f"Courses: {created_count} created, {updated_count} refreshed, "
            f"{carded_count} given a photograph, "
            f"{untouched_count} already present and left alone."
        )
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

    def _refresh_course(self, course, course_def, tier_def, get_tag):
        """`--update-existing`: the sheet's own fields, and only those.

        Price, status, slug, an uploaded thumbnail and every module, lesson,
        assignment and quiz are left exactly as they are — those are an admin's
        or a teacher's, not the sheet's. The band tag is replaced rather than
        added to, so a course moved between tiers does not end up carrying both.
        """
        fields = {
            "title": build_course_title(course_def),
            "description": build_course_description(course_def, tier_def),
            "learning_outcomes": build_learning_outcomes(course_def, tier_def),
            "difficulty": tier_def["difficulty"],
        }
        changed = [f for f, value in fields.items() if getattr(course, f) != value]
        if changed:
            for field in changed:
                setattr(course, field, fields[field])
            # `Course.save` re-reads the grade range out of the description, so
            # grade_min/grade_max are named here too or they would be written
            # and then not saved.
            course.save(update_fields=changed + ["grade_min", "grade_max", "updated_at"])

        wanted = set(build_course_tags(tier_def))
        current = set(course.tags.values_list("name", flat=True))
        # Only the labels this command owns are candidates for removal: a tag
        # an admin added is left alone.
        ours = {t["name"] for t in TIER_DEFS} | {PROVIDER_NAME, PATHWAY_NAME}
        stale = (current & ours) - wanted
        if stale:
            course.tags.remove(*Tag.objects.filter(name__in=stale))
        missing = wanted - current
        if missing:
            course.tags.add(*[get_tag(name) for name in missing])

        return bool(changed or stale or missing)

    # --------------------------------------------------------------- pathway

    def _upsert_pathway(self):
        """The pathway row, found by slug and then by name.

        The slug is written once at creation and is not exposed by the write
        serializer, so it is the one handle an admin cannot change; the name
        lookup behind it adopts an environment whose slug drifted rather than
        creating a second pathway beside it — which would take a rename's
        purchases, artwork and hand-attached courses out of view.
        """
        pathway = (
            Pathway.objects.filter(is_custom=False, slug=PATHWAY_SLUG).first()
            or Pathway.objects.filter(is_custom=False, name=PATHWAY_NAME).first()
        )
        fields = {
            "name": PATHWAY_DEF["name"],
            "summary": PATHWAY_DEF["summary"],
            "description": PATHWAY_DEF["description"],
            "status": Status.PUBLISHED,
            "base_price": Decimal(PATHWAY_DEF["base_price"]),
        }

        if pathway is None:
            pathway = Pathway.objects.create(
                is_custom=False, slug=PATHWAY_SLUG, **fields
            )
            self.stdout.write(self.style.SUCCESS(f"  + pathway {PATHWAY_NAME}"))
            self._set_audiences(pathway)
            return pathway

        self.stdout.write(f"  = pathway {pathway.name} (already there, id {pathway.pk})")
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
            self._set_audiences(pathway)
        return pathway

    def _set_audiences(self, pathway):
        audiences = {a.slug: a for a in Audience.objects.filter(slug__in=PATHWAY_AUDIENCE_SLUGS)}
        missing = [slug for slug in PATHWAY_AUDIENCE_SLUGS if slug not in audiences]
        if missing:
            # Audiences are never created here: each one is paired with
            # hand-authored copy and artwork in `frontend/src/data/audiences.js`
            # and a row with no profile there would have no page.
            self.stdout.write(
                self.style.WARNING(
                    f"  ! no audience rows for {', '.join(missing)} — skipped"
                )
            )
        found = [audiences[slug] for slug in PATHWAY_AUDIENCE_SLUGS if slug in audiences]
        if not found:
            self.stdout.write(
                self.style.WARNING(
                    "  ! the pathway is on no audience card, so it will not "
                    "appear on any Who it's for page."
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
            f"    audiences: {', '.join(a.slug for a in found)} "
            f"(leads {found[0].slug})"
        )

    # ------------------------------------------------------------------ bands

    def _seed_pathway_tiers(self, pathway):
        """The five bands, upserted by (pathway, name) and never deleted."""
        tiers_by_index = {}
        for index, tier_def in enumerate(TIER_DEFS, start=1):
            tier, created = PathwayTier.objects.get_or_create(
                pathway=pathway,
                name=tier_def["name"],
                defaults={
                    "focus_area": tier_def["focus_area"],
                    "order": self._free_tier_order(pathway, index),
                },
            )
            if created:
                self.stdout.write(f"  + tier {tier.name}")
            elif tier.focus_area != tier_def["focus_area"] and tier_def["focus_area"]:
                # Editorial copy, refreshed. `order` is not: where a band sits
                # is a choice an admin may have made, and the (pathway, order)
                # unique index would collide with one they moved.
                tier.focus_area = tier_def["focus_area"]
                tier.save(update_fields=["focus_area", "updated_at"])
            tiers_by_index[index] = tier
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

    def _attach_courses(self, pathway, tiers_by_index, courses_by_code):
        """Attaches the fifty courses and files them under their bands.

        Attachments are added and never removed, and a course is filed under a
        band only while it is filed nowhere — so a course an admin attached by
        hand, and a course an admin moved into a different band, both survive a
        rerun untouched.
        """
        attached = {
            pc.course_id: pc
            for pc in PathwayCourse.objects.filter(pathway=pathway).select_related("tier")
        }
        was_unfiled = all(pc.tier_id is None for pc in attached.values())
        before = len(attached)

        ordered_rows = []
        filed = 0
        for course_def in COURSE_DEFS:
            course = courses_by_code[course_def["code"]]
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

            tier = tiers_by_index[course_def["tier"]]
            ordered_rows.append((pathway_course, tier))
            if pathway_course.tier_id is None:
                pathway_course.tier = tier
                pathway_course.save(update_fields=["tier", "updated_at"])
                filed += 1

        self.stdout.write(
            f"Pathway courses: {len(attached) - before} attached, "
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

    def _attach_to_ladder(self, pathway):
        """Hangs the pathway off its `tiers.Tier` rungs — the other axis, which
        groups whole pathways rather than the courses inside one.

        Added and never moved or removed. A rung this database does not have is
        reported and skipped rather than created: the ladder is a fixed
        nine-rung structure with its own copy and artwork.
        """
        for name in LADDER_TIER_NAMES:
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
                self.stdout.write(f"  + ladder: {name} -> {pathway.name}")


class _DryRun(Exception):
    """Rolls `--dry-run`'s transaction back. Never escapes `handle`."""
