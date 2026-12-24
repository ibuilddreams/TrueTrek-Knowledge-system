"""`seed_pathways` — the command that puts the client's curriculum-sheet
pathways into a database.

It is run against servers holding real data, so what is pinned here is mostly
what it must *not* do: never delete, never overwrite an admin's work, and never
touch a row outside the pathways it seeds.

**Every assertion in `EverySeedTests` is run against every seed in the
registry**, so a pathway added later is covered the moment it is listed in
`_pathway_seeds.PATHWAY_SEEDS` — which is the point of keeping the data and the
writing logic apart. `SeedRegistryTests` holds the data itself to the shape the
validator promises, and the rest use one pathway as a worked example of
behaviour that is the same for all of them.
"""
import re
import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from django.utils.text import slugify

from common.models import Status
from courses.levels import parse_level_label
from courses.models import Category, Course, Tag
from enrollments.models import Enrollment
from pathways.management.commands._pathway_seeds import (
    PATHWAY_SEEDS,
    SeedError,
    seed_status,
    validate,
)
from pathways.management.commands.seed_pathways import (
    ASSET_DIR,
    PROVIDER_NAME,
    SEED_THUMBNAIL_DIR,
    THUMBNAILS_PER_CATEGORY,
    build_course_title,
)
from pathways.models import (
    Audience,
    Pathway,
    PathwayCourse,
    PathwayEnrollment,
    PathwayTier,
)
from pathways.services import PATHWAY_COURSE_ORDERING, checkout_pathways
from tiers.models import Tier, TierPathway

FINANCIAL = next(s for s in PATHWAY_SEEDS if s["key"] == "financial_literacy")
POST_SPORT = next(s for s in PATHWAY_SEEDS if s["key"] == "post_sport_career")
RECRUITING = next(s for s in PATHWAY_SEEDS if s["key"] == "recruiting_nil_agent")

# Every ladder rung any seed asks for, so the fixtures below cover the whole
# registry rather than the two pathways that exist today.
LADDER_NAMES = sorted({n for s in PATHWAY_SEEDS for n in s["ladder_tier_names"]})
AUDIENCE_SLUGS = sorted({a for s in PATHWAY_SEEDS for a in s["audience_slugs"]})

# A seed is in one of two states, and most assertions below are about one of
# them: a finished sheet, or a pathway the client has named and not yet sent
# the curriculum for (no tiers and no courses — see "A pathway whose sheet has
# not arrived" in `_pathway_seeds/__init__.py`). Both lists are read off the
# registry rather than written out, so a sheet that lands moves its pathway
# from the second set of assertions to the first on the edit that fills
# `courses` in.
WRITTEN = [s for s in PATHWAY_SEEDS if s["courses"]]
AWAITING = [s for s in PATHWAY_SEEDS if not s["courses"]]


def seed(*args):
    out = StringIO()
    call_command("seed_pathways", *args, stdout=out, stderr=StringIO())
    return out.getvalue()


class SeedingTestCase(TestCase):
    """Fixtures and an isolated MEDIA_ROOT, shared by every class below."""

    def setUp(self):
        # The command copies its shipped photographs into MEDIA_ROOT, which is
        # a filesystem write and so is *not* covered by the transaction a
        # TestCase rolls back — run against the developer's real media
        # directory these tests would leave files behind and read ones a
        # previous seed left.
        media_root = tempfile.mkdtemp(prefix="seed-pathways-media-")
        self.addCleanup(shutil.rmtree, media_root, True)
        self.media_root = Path(media_root)
        patched = override_settings(MEDIA_ROOT=media_root)
        patched.enable()
        self.addCleanup(patched.disable)

    @classmethod
    def setUpTestData(cls):
        # The audience rows and the ladder rungs are already in a migrated
        # database; get_or_create so this runs either way.
        for slug in AUDIENCE_SLUGS:
            Audience.objects.get_or_create(
                slug=slug, defaults={"name": slug.replace("-", " ").title()}
            )
        for level, name in enumerate(LADDER_NAMES, start=1):
            Tier.objects.get_or_create(
                name=name, defaults={"level": level, "status": Status.PUBLISHED}
            )

    def pathway(self, seed_def):
        return Pathway.objects.get(slug=seed_def["slug"])


class SeedRegistryTests(TestCase):
    """The data itself, with no database involved."""

    def test_the_registry_is_valid(self):
        self.assertTrue(validate())

    def test_every_seed_has_a_distinct_key_slug_and_card_image(self):
        for field in ("key", "slug", "name", "price_seed"):
            values = [s[field] for s in PATHWAY_SEEDS]
            self.assertEqual(len(values), len(set(values)), field)

        # `card_image` is None until a pathway's artwork has been cut, and
        # several share that; what must not be shared is one filename, which
        # would put the same photograph on two cards.
        named = [s["card_image"] for s in PATHWAY_SEEDS if s["card_image"]]
        self.assertEqual(len(named), len(set(named)))

    def test_no_two_seeds_claim_one_course_code(self):
        codes = [c["code"] for s in PATHWAY_SEEDS for c in s["courses"]]
        self.assertEqual(len(codes), len(set(codes)))

    def test_the_recruiting_sheet_keeps_its_own_prefix(self):
        """Its sheet numbers these REC-101…REC-510, which the catalog's
        Recruiting Readiness courses already hold. The prefix moved instead —
        see that module's docstring — and this is what stops it moving back."""
        self.assertTrue(
            all(c["code"].startswith("NIL-") for c in RECRUITING["courses"])
        )

    def test_a_seed_that_reopens_a_tier_is_rejected(self):
        broken = dict(FINANCIAL)
        broken["courses"] = [
            FINANCIAL["courses"][0],
            {**FINANCIAL["courses"][0], "code": "X-2", "tier": 2},
            {**FINANCIAL["courses"][0], "code": "X-3", "tier": 1},
        ]
        with self.assertRaisesMessage(SeedError, "not grouped by tier"):
            validate([broken])

    def test_a_seed_whose_slug_does_not_match_its_name_is_rejected(self):
        with self.assertRaisesMessage(SeedError, "slugifies to"):
            validate([{**FINANCIAL, "slug": "something-else"}])

    def test_a_seed_with_an_unknown_key_is_rejected(self):
        with self.assertRaisesMessage(SeedError, "unknown key"):
            validate([{**FINANCIAL, "colour": "blue"}])

    def test_a_seed_with_no_audiences_is_rejected(self):
        with self.assertRaisesMessage(SeedError, "audience_slugs"):
            validate([{**FINANCIAL, "audience_slugs": []}])

    def test_a_seed_naming_a_tier_it_does_not_have_is_rejected(self):
        broken = {**FINANCIAL, "courses": [{**FINANCIAL["courses"][0], "tier": 99}]}
        with self.assertRaisesMessage(SeedError, "names tier 99"):
            validate([broken])

    def test_a_seed_with_an_unknown_difficulty_is_rejected(self):
        tiers = [{**FINANCIAL["tiers"][0], "difficulty": "EXPERT"}]
        with self.assertRaisesMessage(SeedError, "EXPERT"):
            validate([{**FINANCIAL, "tiers": tiers, "courses": FINANCIAL["courses"][:1]}])


class EverySeedTests(SeedingTestCase):
    """Run once over the whole registry, so a pathway added later is covered."""

    def test_each_pathway_its_tiers_and_its_courses_are_seeded(self):
        seed()

        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                pathway = self.pathway(seed_def)
                self.assertEqual(pathway.name, seed_def["name"])
                self.assertEqual(pathway.status, seed_status(seed_def))
                self.assertFalse(pathway.is_custom)

                codes = [c["code"] for c in seed_def["courses"]]
                self.assertEqual(Course.objects.filter(code__in=codes).count(), len(codes))
                self.assertEqual(
                    list(
                        PathwayTier.objects.filter(pathway=pathway)
                        .order_by("order")
                        .values_list("name", "focus_area")
                    ),
                    [(t["name"], t["focus_area"]) for t in seed_def["tiers"]],
                )
                self.assertEqual(
                    PathwayCourse.objects.filter(pathway=pathway).count(), len(codes)
                )
                self.assertFalse(
                    PathwayCourse.objects.filter(
                        pathway=pathway, tier__isnull=True
                    ).exists()
                )

    def test_every_course_is_published_and_machine_readable(self):
        seed()

        for seed_def in PATHWAY_SEEDS:
            for course_def in seed_def["courses"]:
                with self.subTest(course_def["code"]):
                    course = Course.objects.get(code=course_def["code"])
                    tier = seed_def["tiers"][course_def["tier"] - 1]

                    self.assertEqual(course.status, Status.PUBLISHED)
                    self.assertEqual(course.category.name, seed_def["category"])
                    self.assertEqual(course.title, build_course_title(course_def))
                    self.assertEqual(course.difficulty, tier["difficulty"])
                    # The band and the grade range are read back out of the
                    # description by the two parsers every course page and
                    # filter goes through.
                    self.assertEqual(parse_level_label(course.description), tier["name"])
                    self.assertIsNotNone(course.grade_min)
                    self.assertIsNotNone(course.grade_max)
                    self.assertIn(f"Core competencies: {course_def['core']}", course.description)
                    self.assertEqual(
                        set(course.tags.values_list("name", flat=True)),
                        {PROVIDER_NAME, seed_def["name"], tier["name"]},
                    )

    def test_the_audience_column_travels_only_when_the_sheet_has_one(self):
        seed()

        with_column = Course.objects.get(code=FINANCIAL["courses"][0]["code"])
        self.assertIn("· Audience: ", with_column.description)
        self.assertTrue(
            any(o.startswith("Written for: ") for o in with_column.learning_outcomes)
        )

        without = Course.objects.get(code=POST_SPORT["courses"][0]["code"])
        self.assertNotIn("Audience:", without.description)
        self.assertFalse(
            any(o.startswith("Written for") for o in without.learning_outcomes)
        )

    def test_courses_are_filed_in_each_sheet_s_running_order(self):
        seed()

        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                rows = (
                    PathwayCourse.objects.filter(pathway=self.pathway(seed_def))
                    .order_by("order")
                    .values_list("course__code", flat=True)
                )
                self.assertEqual(list(rows), [c["code"] for c in seed_def["courses"]])

    def test_each_pathway_reaches_its_audience_cards_and_leads_the_first(self):
        seed()

        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                pathway = self.pathway(seed_def)
                self.assertEqual(
                    set(pathway.audiences.values_list("slug", flat=True)),
                    set(seed_def["audience_slugs"]),
                )
                self.assertEqual(
                    pathway.primary_audience.slug, seed_def["audience_slugs"][0]
                )

    def test_each_pathway_hangs_off_its_ladder_rungs(self):
        seed()

        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                self.assertEqual(
                    set(
                        TierPathway.objects.filter(
                            pathway=self.pathway(seed_def)
                        ).values_list("tier__name", flat=True)
                    ),
                    set(seed_def["ladder_tier_names"]),
                )

    def test_every_course_is_carded_from_its_category_s_pool(self):
        seed()

        for seed_def in WRITTEN:
            with self.subTest(seed_def["key"]):
                codes = [c["code"] for c in seed_def["courses"]]
                thumbnails = set(
                    Course.objects.filter(code__in=codes).values_list(
                        "thumbnail", flat=True
                    )
                )
                self.assertEqual(len(thumbnails), THUMBNAILS_PER_CATEGORY)
                self.assertTrue(
                    all(t.startswith(SEED_THUMBNAIL_DIR) for t in thumbnails)
                )
                self.assertFalse(
                    Course.objects.filter(code__in=codes, thumbnail="").exists()
                )

    def test_is_idempotent(self):
        seed()
        counts = {
            model: model.objects.count()
            for model in (Course, Pathway, PathwayTier, PathwayCourse, TierPathway, Tag)
        }
        seed()
        for model, count in counts.items():
            self.assertEqual(model.objects.count(), count, model.__name__)


class AwaitingCurriculumTests(SeedingTestCase):
    """A pathway the client has named and not yet sent the curriculum for.

    `EverySeedTests` already holds these to everything the finished pathways
    are held to that still applies — their row exists, their audience cards and
    their ladder rungs are written. What is pinned here is what is only true
    while they are empty, including the part that is a decision rather than a
    property: the client asked for these cards to be on the site while the
    curriculum is written, so they are published with nothing in them, and
    `test_one_can_still_be_bought` is what keeps that visible.
    """

    def test_there_is_at_least_one(self):
        """Otherwise every assertion below passes over an empty list."""
        self.assertTrue(AWAITING)

    def test_each_is_seeded_published_with_no_courses_and_no_bands(self):
        seed()

        for seed_def in AWAITING:
            with self.subTest(seed_def["key"]):
                pathway = self.pathway(seed_def)
                self.assertEqual(pathway.status, Status.PUBLISHED)
                self.assertEqual(
                    PathwayCourse.objects.filter(pathway=pathway).count(), 0
                )
                self.assertEqual(
                    PathwayTier.objects.filter(pathway=pathway).count(), 0
                )

    def test_each_of_them_is_on_the_public_catalog(self):
        """Which is the whole point of publishing them empty: the client wants
        the card up while the curriculum is written."""
        seed()

        rows = {
            row["name"]: row
            for row in APIClient().get("/api/pathways/public/?page_size=200").json()[
                "data"
            ]["results"]
        }
        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                self.assertIn(seed_def["name"], rows)

    def test_one_can_still_be_bought(self):
        """The cost of publishing them empty, pinned so that it stays a
        decision rather than becoming a surprise.

        `checkout_pathways` filters on PUBLISHED and asks nothing about how
        many courses a bundle holds, so a visitor can pay $499 for one of
        these and open nothing — the state The Emotional Intelligence Pathway
        has been in since it was seeded. If the catalog should refuse a bundle
        with nothing in it, `checkout_pathways` is the one place that goes,
        and this test is what changes with it.
        """
        seed()
        student = get_user_model().objects.create_user(
            username="buyer", email="buyer@example.com", password="pw"
        )
        pathway = self.pathway(AWAITING[0])

        result = checkout_pathways(student, [pathway.id])

        self.assertEqual(result["failed_pathways"], [])
        self.assertEqual(len(result["enrolled_pathways"]), 1)
        self.assertTrue(
            PathwayEnrollment.objects.filter(user=student, pathway=pathway).exists()
        )
        # ...and it opened nothing, which is the half worth seeing.
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 0)

    def test_a_rerun_leaves_one_taken_out_of_the_catalog_alone(self):
        """An empty bundle's place in the catalog is a live decision while its
        courses are being written, so pulling one is not undone on the next
        run — which is exactly what the retired `seeddata` did to The
        Emotional Intelligence Pathway, leaving no way to take it out at all.
        """
        for pulled in (Status.ARCHIVED, Status.DRAFT):
            with self.subTest(pulled):
                seed()
                pathway = self.pathway(AWAITING[0])
                pathway.status = pulled
                pathway.save(update_fields=["status"])

                seed()

                pathway.refresh_from_db()
                self.assertEqual(pathway.status, pulled)

    def test_a_finished_sheet_is_still_re_published_on_every_run(self):
        """The exception above is only for a bundle with nothing in it."""
        seed()
        pathway = self.pathway(WRITTEN[0])
        pathway.status = Status.ARCHIVED
        pathway.save(update_fields=["status"])

        seed()

        pathway.refresh_from_db()
        self.assertEqual(pathway.status, Status.PUBLISHED)

    def test_its_copy_price_and_lead_are_still_kept_in_step(self):
        """Everything but the status behaves exactly as it does for a finished
        sheet, so the pathway is ready to publish rather than a placeholder."""
        seed_def = AWAITING[0]
        seed()
        pathway = self.pathway(seed_def)

        self.assertEqual(pathway.summary, seed_def["summary"])
        self.assertEqual(pathway.description, seed_def["description"])
        self.assertEqual(str(pathway.base_price), f"{seed_def['base_price']}.00")
        self.assertEqual(
            pathway.primary_audience.slug, seed_def["audience_slugs"][0]
        )
        self.assertEqual(
            set(
                TierPathway.objects.filter(pathway=pathway).values_list(
                    "tier__name", flat=True
                )
            ),
            set(seed_def["ladder_tier_names"]),
        )

    def test_no_photograph_pool_is_copied_for_one(self):
        """It cards nothing, so a category that ships no photographs is not a
        complaint worth making about it."""
        output = seed("--pathway", AWAITING[0]["key"])

        self.assertNotIn("not shipped in", output)
        self.assertFalse((self.media_root / SEED_THUMBNAIL_DIR).exists())

    def test_the_list_says_which_ones_are_waiting(self):
        output = seed("--list")

        for seed_def in AWAITING:
            line = next(l for l in output.splitlines() if seed_def["key"] in l)
            self.assertIn("awaiting its curriculum sheet", line)
            self.assertIn(seed_status(seed_def).lower(), line)


class AwaitingCurriculumRegistryTests(TestCase):
    """The two rules the validator holds an empty seed to, with no database."""

    EMPTY = {**(AWAITING[0] if AWAITING else PATHWAY_SEEDS[0]), "tiers": [], "courses": []}

    def test_a_seed_with_no_courses_may_say_either_status(self):
        for status in ("PUBLISHED", "DRAFT"):
            with self.subTest(status):
                self.assertTrue(validate([{**self.EMPTY, "status": status}]))

    def test_a_seed_with_no_courses_must_say_which(self):
        """Omitting it means PUBLISHED, and putting a priced bundle with
        nothing in it into the catalog is not something to inherit from an
        absent key."""
        without = {k: v for k, v in self.EMPTY.items() if k != "status"}
        with self.assertRaisesMessage(SeedError, "must say what its status is"):
            validate([without])

    def test_a_seed_with_bands_but_no_courses_is_rejected(self):
        with self.assertRaisesMessage(SeedError, "but no courses"):
            validate([{**self.EMPTY, "tiers": FINANCIAL["tiers"]}])

    def test_an_unknown_status_is_rejected(self):
        with self.assertRaisesMessage(SeedError, "which is not one of"):
            validate([{**FINANCIAL, "status": "LIVE"}])

    def test_a_finished_seed_needs_no_status(self):
        self.assertNotIn("status", FINANCIAL)
        self.assertEqual(seed_status(FINANCIAL), "PUBLISHED")


class SelectionTests(SeedingTestCase):
    def test_pathway_seeds_only_the_one_named(self):
        seed("--pathway", POST_SPORT["key"])

        self.assertTrue(Pathway.objects.filter(slug=POST_SPORT["slug"]).exists())
        self.assertFalse(Pathway.objects.filter(slug=FINANCIAL["slug"]).exists())
        self.assertFalse(
            Course.objects.filter(
                code__in=[c["code"] for c in FINANCIAL["courses"]]
            ).exists()
        )

    def test_pathway_is_repeatable(self):
        seed("--pathway", POST_SPORT["key"], "--pathway", FINANCIAL["key"])

        self.assertEqual(
            Pathway.objects.filter(
                slug__in=[POST_SPORT["slug"], FINANCIAL["slug"]]
            ).count(),
            2,
        )

    def test_an_unknown_pathway_is_an_error_and_writes_nothing(self):
        with self.assertRaisesMessage(CommandError, "No pathway named nope"):
            seed("--pathway", "nope")

        self.assertFalse(Pathway.objects.filter(is_custom=False).exists())

    def test_list_writes_nothing(self):
        output = seed("--list")

        for seed_def in PATHWAY_SEEDS:
            self.assertIn(seed_def["key"], output)
        self.assertFalse(Pathway.objects.filter(is_custom=False).exists())

    def test_dry_run_writes_nothing(self):
        seed("--dry-run")

        self.assertFalse(Pathway.objects.filter(is_custom=False).exists())
        self.assertFalse(Course.objects.exists())
        # Copying a file is not covered by the transaction, so a dry run must
        # not copy one either.
        self.assertFalse((self.media_root / SEED_THUMBNAIL_DIR).exists())


class CodeCollisionTests(SeedingTestCase):
    """A code already owned by another pathway stops the run.

    This is the check `validate` cannot do, because it depends on what a
    particular database holds — and the one that catches two curriculum sheets
    colliding on one numbering, which is how the recruiting sheet's
    REC-101…REC-510 met The Recruiting Readiness Pathway's ten authored
    courses.
    """

    def _claim(self, code, pathway_name=None):
        """A course under `code`, owned by a pathway this registry did not make."""
        category, _ = Category.objects.get_or_create(name="Theirs")
        course = Course.objects.create(
            code=code, title=f"{code}: theirs", category=category
        )
        # A name of its own per call: `Pathway.slug` is unique, so claiming
        # three codes from one pathway name would fail on the slug rather than
        # on what is being tested.
        pathway = Pathway.objects.create(
            name=pathway_name or f"Somebody Else's Pathway ({code})"
        )
        PathwayCourse.objects.create(pathway=pathway, course=course, order=1)
        return course

    def test_a_code_owned_by_another_pathway_refuses_the_run(self):
        taken = self._claim(
            RECRUITING["courses"][0]["code"], "Somebody Else's Pathway"
        )

        with self.assertRaises(CommandError) as caught:
            seed()

        message = str(caught.exception)
        self.assertIn(taken.code, message)
        self.assertIn("Somebody Else's Pathway", message)
        # Refused before the transaction opens, so nothing at all was written.
        self.assertFalse(Pathway.objects.filter(slug=FINANCIAL["slug"]).exists())
        self.assertFalse((self.media_root / SEED_THUMBNAIL_DIR).exists())

    def test_the_refusal_names_every_clash_not_only_the_first(self):
        for course_def in RECRUITING["courses"][:3]:
            self._claim(course_def["code"])

        with self.assertRaises(CommandError) as caught:
            seed()

        message = str(caught.exception)
        self.assertIn("3 course code(s)", message)
        for course_def in RECRUITING["courses"][:3]:
            self.assertIn(course_def["code"], message)

    def test_allow_shared_courses_proceeds_and_says_so(self):
        taken = self._claim(RECRUITING["courses"][0]["code"])

        output = seed("--allow-shared-courses")

        self.assertIn(taken.code, output)
        self.assertTrue(Pathway.objects.filter(slug=RECRUITING["slug"]).exists())
        # Adopted, not rewritten: the other pathway keeps its course.
        taken.refresh_from_db()
        self.assertEqual(taken.title, f"{taken.code}: theirs")
        self.assertEqual(PathwayCourse.objects.filter(course=taken).count(), 2)

    def test_a_course_belonging_to_no_pathway_is_not_a_clash(self):
        category, _ = Category.objects.get_or_create(name="Loose")
        loose = Course.objects.create(
            code=RECRUITING["courses"][0]["code"], title="Made by hand", category=category
        )

        seed()

        loose.refresh_from_db()
        self.assertEqual(loose.title, "Made by hand")
        self.assertTrue(
            PathwayCourse.objects.filter(
                pathway=self.pathway(RECRUITING), course=loose
            ).exists()
        )

    def test_the_seeded_pathways_do_not_clash_with_each_other(self):
        """Seeding twice must not read the first run's own rows as a clash."""
        seed()
        seed()  # would raise if a seed's own courses counted against it


class AdoptionTests(SeedingTestCase):
    """A seed's `adopt` block: moving another pathway's courses into it.

    The only thing in this package that takes anything away from anywhere, so
    what is pinned here is mostly what it must not do.
    """

    ADOPT = RECRUITING["adopt"]

    def setUp(self):
        super().setUp()
        self.source = Pathway.objects.create(
            name="The Recruiting Readiness Pathway",
            slug=self.ADOPT["from_pathway_slug"],
            status=Status.PUBLISHED,
            base_price=249,
        )
        category, _ = Category.objects.get_or_create(name="Theirs")
        self.theirs = {}
        for order, entry in enumerate(self.ADOPT["courses"], start=1):
            course = Course.objects.create(
                code=entry["code"],
                title=f"{entry['code']}: their own title",
                category=category,
                amount=42,
                status=Status.PUBLISHED,
            )
            PathwayCourse.objects.create(
                pathway=self.source, course=course, order=order
            )
            self.theirs[entry["code"]] = course

    def test_the_courses_move_into_the_new_pathway(self):
        seed()

        target = self.pathway(RECRUITING)
        self.assertEqual(
            PathwayCourse.objects.filter(pathway=target).count(),
            len(RECRUITING["courses"]) + len(self.ADOPT["courses"]),
        )
        self.assertEqual(PathwayCourse.objects.filter(pathway=self.source).count(), 0)

    def test_an_adopted_course_is_not_rewritten_even_with_update_existing(self):
        seed("--update-existing")

        for code, course in self.theirs.items():
            with self.subTest(code):
                course.refresh_from_db()
                self.assertEqual(course.title, f"{code}: their own title")
                self.assertEqual(course.amount, 42)
                self.assertEqual(course.description, "")
                self.assertEqual(course.learning_outcomes, [])

    def test_each_adopted_course_lands_in_the_band_its_seed_names(self):
        seed()

        target = self.pathway(RECRUITING)
        bands = {
            t.order: t
            for t in PathwayTier.objects.filter(pathway=target)
        }
        for entry in self.ADOPT["courses"]:
            with self.subTest(entry["code"]):
                row = PathwayCourse.objects.get(
                    pathway=target, course=self.theirs[entry["code"]]
                )
                self.assertEqual(row.tier, bands[entry["tier"]])

    def test_an_adopted_course_reads_after_the_sheet_s_own_in_its_band(self):
        seed()

        target = self.pathway(RECRUITING)
        ordered = list(
            PathwayCourse.objects.filter(pathway=target)
            .order_by(*PATHWAY_COURSE_ORDERING)
            .values_list("course__code", flat=True)
        )
        sheet_tier_one = [
            c["code"] for c in RECRUITING["courses"] if c["tier"] == 1
        ]
        adopted_tier_one = [
            e["code"] for e in self.ADOPT["courses"] if e["tier"] == 1
        ]
        self.assertEqual(
            ordered[: len(sheet_tier_one) + len(adopted_tier_one)],
            sheet_tier_one + adopted_tier_one,
        )

    def test_the_emptied_source_is_archived_not_deleted(self):
        seed()

        self.source.refresh_from_db()
        self.assertEqual(self.source.status, Status.ARCHIVED)
        self.assertTrue(Pathway.objects.filter(pk=self.source.pk).exists())

    def test_a_source_still_holding_a_course_is_left_published(self):
        extra = Course.objects.create(
            code="THEIRS-1", title="Not in the block", category=self.theirs["REC-101"].category
        )
        PathwayCourse.objects.create(pathway=self.source, course=extra, order=99)

        output = seed()

        self.source.refresh_from_db()
        self.assertEqual(self.source.status, Status.PUBLISHED)
        self.assertIn("still holds 1 course", output)

    def test_student_enrolments_are_untouched(self):
        """An enrolment belongs to the course, not the bundle it came through."""
        before = {
            code: Enrollment.objects.filter(course=course).count()
            for code, course in self.theirs.items()
        }

        seed()

        for code, course in self.theirs.items():
            self.assertEqual(
                Enrollment.objects.filter(course=course).count(), before[code], code
            )

    def test_a_purchase_of_the_source_pathway_survives(self):
        user = get_user_model().objects.create_user(
            username="buyer", email="buyer@example.com", password="x"
        )
        PathwayEnrollment.objects.create(
            user=user, pathway=self.source, price_paid=249
        )

        seed()

        self.assertTrue(
            PathwayEnrollment.objects.filter(user=user, pathway=self.source).exists()
        )

    def test_the_source_s_own_bands_audiences_and_rungs_are_left_alone(self):
        band = PathwayTier.objects.create(pathway=self.source, name="Their band", order=1)
        audience = Audience.objects.get(slug="student-athletes")
        self.source.audiences.add(audience)
        rung = Tier.objects.first()
        TierPathway.objects.create(tier=rung, pathway=self.source, order=50)

        seed()

        self.assertTrue(PathwayTier.objects.filter(pk=band.pk).exists())
        self.assertIn(audience, self.source.audiences.all())
        self.assertTrue(
            TierPathway.objects.filter(tier=rung, pathway=self.source).exists()
        )

    def test_a_course_an_admin_moved_elsewhere_is_left_where_it_is(self):
        seed()
        target = self.pathway(RECRUITING)
        elsewhere = Pathway.objects.create(name="An admin's bundle")
        row = PathwayCourse.objects.get(pathway=target, course=self.theirs["REC-101"])
        row.pathway = elsewhere
        row.tier = None
        row.save()

        seed()

        self.assertTrue(
            PathwayCourse.objects.filter(
                pathway=elsewhere, course=self.theirs["REC-101"]
            ).exists()
        )
        self.assertFalse(
            PathwayCourse.objects.filter(
                pathway=target, course=self.theirs["REC-101"]
            ).exists()
        )

    def test_a_code_nothing_carries_is_skipped_rather_than_created(self):
        gone = self.theirs["REC-303"]
        PathwayCourse.objects.filter(course=gone).delete()
        gone.delete()

        output = seed()

        self.assertIn("nothing to adopt for REC-303", output)
        self.assertFalse(Course.objects.filter(code="REC-303").exists())
        self.assertEqual(
            PathwayCourse.objects.filter(pathway=self.pathway(RECRUITING)).count(),
            len(RECRUITING["courses"]) + len(self.ADOPT["courses"]) - 1,
        )

    def test_is_idempotent(self):
        seed()
        counts = {
            model: model.objects.count()
            for model in (Course, Pathway, PathwayTier, PathwayCourse)
        }
        seed()
        for model, count in counts.items():
            self.assertEqual(model.objects.count(), count, model.__name__)

    def test_the_buyer_of_an_archived_source_can_still_open_it(self):
        """A purchase must not stop working because the bundle left the catalog.

        `MyPathwaysView` lists a purchase whatever the pathway's status is, so
        without `services.readable_status_filter` the card is listed and then
        404s when it is opened.
        """
        user = get_user_model().objects.create_user(
            username="buyer2", email="buyer2@example.com", password="x"
        )
        PathwayEnrollment.objects.create(
            user=user, pathway=self.source, price_paid=249
        )
        seed()
        self.source.refresh_from_db()
        self.assertEqual(self.source.status, Status.ARCHIVED)

        client = APIClient()
        client.force_authenticate(user=user)
        self.assertEqual(
            client.get(f"/api/pathways/public/{self.source.pk}/").status_code, 200
        )
        self.assertEqual(
            client.get(f"/api/pathways/public/{self.source.slug}/").status_code, 200
        )

    def test_an_archived_source_stays_hidden_from_everybody_else(self):
        seed()

        anonymous = APIClient()
        self.assertEqual(
            anonymous.get(f"/api/pathways/public/{self.source.pk}/").status_code, 404
        )

        stranger = get_user_model().objects.create_user(
            username="stranger", email="stranger@example.com", password="x"
        )
        client = APIClient()
        client.force_authenticate(user=stranger)
        self.assertEqual(
            client.get(f"/api/pathways/public/{self.source.pk}/").status_code, 404
        )

        listed = anonymous.get("/api/pathways/public/", {"page_size": 100}).json()
        names = [p["name"] for p in listed["data"]["results"]]
        self.assertNotIn(self.source.name, names)

    def test_the_run_works_when_the_source_pathway_does_not_exist(self):
        """A fresh database that never had the old bundle."""
        PathwayCourse.objects.filter(pathway=self.source).delete()
        self.source.delete()
        for course in list(self.theirs.values()):
            course.delete()

        seed()

        self.assertEqual(
            PathwayCourse.objects.filter(pathway=self.pathway(RECRUITING)).count(),
            len(RECRUITING["courses"]),
        )


class AdminEditsSurviveTests(SeedingTestCase):
    """The reason the command is safe to run on a live server."""

    def test_a_rerun_leaves_an_admin_s_edits_alone(self):
        seed()
        pathway = self.pathway(FINANCIAL)

        course = Course.objects.get(code="FIN-202")
        course.title = "Renamed by an admin"
        course.amount = 7
        course.save()
        admin_tag = Tag.objects.create(name="Admin tag")
        course.tags.add(admin_tag)

        band = PathwayTier.objects.create(pathway=pathway, name="A band an admin added")
        moved = PathwayCourse.objects.get(pathway=pathway, course__code="FIN-101")
        moved.tier = band
        moved.save()

        other = Course.objects.create(
            code="HAND-1", title="Added by hand", category=course.category
        )
        PathwayCourse.objects.create(pathway=pathway, course=other, order=999)

        seed()

        course.refresh_from_db()
        moved.refresh_from_db()
        self.assertEqual(course.title, "Renamed by an admin")
        self.assertEqual(course.amount, 7)
        self.assertIn("Admin tag", course.tags.values_list("name", flat=True))
        self.assertEqual(moved.tier, band)
        self.assertTrue(PathwayTier.objects.filter(pk=band.pk).exists())
        self.assertTrue(
            PathwayCourse.objects.filter(pathway=pathway, course=other).exists()
        )
        self.assertEqual(
            PathwayCourse.objects.filter(pathway=pathway).count(),
            len(FINANCIAL["courses"]) + 1,
        )

    def test_update_existing_refreshes_the_sheet_s_fields_but_never_the_price(self):
        seed()
        course = Course.objects.get(code="PST-202")
        course.title = "Renamed by an admin"
        course.description = "Rewritten"
        course.amount = 7
        course.status = Status.DRAFT
        course.save()

        seed("--update-existing")

        course.refresh_from_db()
        self.assertTrue(course.title.startswith("PST-202: "))
        self.assertIn("Core competencies:", course.description)
        self.assertEqual(course.amount, 7)
        self.assertEqual(course.status, Status.DRAFT)

    def test_update_existing_replaces_a_stale_band_tag_and_keeps_an_admin_s(self):
        seed()
        course = Course.objects.get(code="FIN-101")
        course.tags.add(Tag.objects.create(name="Admin tag"))
        course.tags.add(Tag.objects.get(name=FINANCIAL["tiers"][4]["name"]))

        seed("--update-existing")

        self.assertEqual(
            set(course.tags.values_list("name", flat=True)),
            {
                PROVIDER_NAME,
                FINANCIAL["name"],
                FINANCIAL["tiers"][0]["name"],
                "Admin tag",
            },
        )

    def test_keep_pathway_copy_leaves_a_repriced_pathway_alone(self):
        seed()
        pathway = self.pathway(POST_SPORT)
        pathway.base_price = 149
        pathway.summary = "An admin's own summary"
        pathway.save()

        seed("--keep-pathway-copy")

        pathway.refresh_from_db()
        self.assertEqual(pathway.base_price, 149)
        self.assertEqual(pathway.summary, "An admin's own summary")

    def test_a_renamed_pathway_is_adopted_rather_than_duplicated(self):
        seed()
        pathway = self.pathway(FINANCIAL)
        pathway.name = "Money Mastery"
        pathway.save()

        seed()

        self.assertEqual(
            Pathway.objects.filter(is_custom=False, slug=FINANCIAL["slug"]).count(), 1
        )
        self.assertEqual(Pathway.objects.filter(name="Money Mastery").count(), 0)
        pathway.refresh_from_db()
        self.assertEqual(pathway.name, FINANCIAL["name"])

    def test_courses_that_already_exist_are_adopted_rather_than_duplicated(self):
        category, _ = Category.objects.get_or_create(name="Something else")
        existing = Course.objects.create(
            code="PST-305", title="Already here", category=category, amount=11
        )

        seed()

        self.assertEqual(Course.objects.filter(code="PST-305").count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.title, "Already here")
        self.assertEqual(existing.category, category)
        self.assertTrue(
            PathwayCourse.objects.filter(
                pathway=self.pathway(POST_SPORT), course=existing
            ).exists()
        )

    def test_a_band_already_holding_order_one_does_not_break_the_run(self):
        pathway = Pathway.objects.create(
            name=FINANCIAL["name"], slug=FINANCIAL["slug"]
        )
        PathwayTier.objects.create(pathway=pathway, name="An admin's band", order=1)

        seed()

        self.assertEqual(
            PathwayTier.objects.filter(pathway=pathway).count(),
            len(FINANCIAL["tiers"]) + 1,
        )

    def test_a_rerun_gives_a_photograph_to_a_course_that_has_none(self):
        seed()
        course = Course.objects.get(code="PST-305")
        was = course.thumbnail.name
        course.thumbnail = ""
        course.save()

        seed()

        course.refresh_from_db()
        self.assertEqual(course.thumbnail.name, was)

    def test_a_rerun_never_replaces_an_admin_s_own_upload(self):
        seed()
        course = Course.objects.get(code="FIN-306")
        course.thumbnail = "course_thumbnails/an-admin-upload.png"
        course.save()

        seed()
        seed("--update-existing")

        course.refresh_from_db()
        self.assertEqual(course.thumbnail.name, "course_thumbnails/an-admin-upload.png")


class PhotographTests(SeedingTestCase):
    def test_the_shipped_photographs_are_copied_into_media_root(self):
        seed()

        copied = sorted(p.name for p in (self.media_root / SEED_THUMBNAIL_DIR).iterdir())
        self.assertEqual(
            len(copied), THUMBNAILS_PER_CATEGORY * len({s["category"] for s in WRITTEN})
        )
        for name in copied:
            self.assertEqual(
                (ASSET_DIR / name).read_bytes(),
                (self.media_root / SEED_THUMBNAIL_DIR / name).read_bytes(),
            )

    def test_only_the_pools_the_run_needs_are_copied(self):
        seed("--pathway", POST_SPORT["key"])

        copied = sorted(p.name for p in (self.media_root / SEED_THUMBNAIL_DIR).iterdir())
        self.assertTrue(all(n.startswith("professional-") for n in copied), copied)

    def test_a_file_already_in_media_root_is_never_overwritten(self):
        destination = self.media_root / SEED_THUMBNAIL_DIR
        destination.mkdir(parents=True)
        name = sorted(p.name for p in ASSET_DIR.glob("*.jpg"))[0]
        (destination / name).write_bytes(b"somebody else put this here")

        seed()

        self.assertEqual(
            (destination / name).read_bytes(), b"somebody else put this here"
        )

    def test_every_seed_s_category_has_a_shipped_pool(self):
        """A seed naming a category with no photographs would create fifty
        courses with blank cards — which the command survives, but is almost
        always an oversight in a new seed rather than a decision.

        Every seed, including the ones still awaiting their curriculum: they
        card nothing today, but the pool is what their courses will be carded
        from the day their sheet lands, and finding it missing then is finding
        it late.
        """
        for seed_def in PATHWAY_SEEDS:
            # The stem the command derives the pool's filenames from.
            stem = slugify(seed_def["category"])
            with self.subTest(seed_def["key"]):
                found = sorted(ASSET_DIR.glob(f"{stem}-*.jpg"))
                self.assertEqual(len(found), THUMBNAILS_PER_CATEGORY, stem)


class CardPhotographTests(TestCase):
    """A pathway's own card photograph, which is three files agreeing.

    `card_image` on the seed is documentation — the frontend owns the map that
    actually renders it — so nothing fails at runtime when the two disagree.
    The card just quietly falls back to its gradient placeholder, which is also
    what a pathway with no artwork correctly does, so the two are
    indistinguishable by looking at the site. Hence this.
    """

    # ASSET_DIR is <repo>/backend/pathways/management/commands/_pathway_seeds/
    # _assets/course_images.
    REPO = ASSET_DIR.parents[6]
    DESIGN = REPO / "frontend" / "public" / "images" / "design"
    IMAGE_MAP = REPO / "frontend" / "src" / "data" / "pathwayImages.js"

    def setUp(self):
        if not self.DESIGN.is_dir() or not self.IMAGE_MAP.is_file():
            self.skipTest("the frontend is not checked out beside this backend")

    def mapped(self):
        """`{slug: card file}` as `pathwayImages.js` has it."""
        return dict(
            re.findall(
                r'"(the-[a-z0-9-]+)":\s*\n?\s*"/images/design/(path-[a-z0-9-]+\.webp)"',
                self.IMAGE_MAP.read_text(),
            )
        )

    def test_every_seed_names_a_card_and_no_two_share_one(self):
        cards = [s["card_image"] for s in PATHWAY_SEEDS]
        self.assertTrue(all(cards), "a seed is missing its card_image")
        self.assertEqual(len(cards), len(set(cards)))

    def test_every_card_is_a_file_that_exists(self):
        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                self.assertTrue((self.DESIGN / seed_def["card_image"]).is_file())

    def test_the_frontend_map_names_the_same_file_under_the_same_slug(self):
        """The seed's `card_image` is a note; this map is what the site reads.
        A slug missing here renders the placeholder and nothing says why."""
        mapped = self.mapped()
        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                self.assertEqual(mapped.get(seed_def["slug"]), seed_def["card_image"])

    def test_the_map_points_at_nothing_that_is_missing(self):
        """Including the entries for pathways this registry does not seed."""
        for slug, card in self.mapped().items():
            with self.subTest(slug):
                self.assertTrue((self.DESIGN / card).is_file())

    def test_every_card_is_recorded_in_credits(self):
        """These are CC0 photographs and the provenance of anything the
        product ships has to stay checkable."""
        credits = (ASSET_DIR / "CREDITS.md").read_text()
        for seed_def in PATHWAY_SEEDS:
            with self.subTest(seed_def["key"]):
                self.assertIn(f"`{seed_def['card_image']}`", credits)


class MissingPiecesTests(SeedingTestCase):
    def test_a_missing_ladder_rung_is_skipped_rather_than_created(self):
        TierPathway.objects.all().delete()
        Tier.objects.all().delete()

        output = seed()

        self.assertIn("no ladder tier", output)
        self.assertEqual(Tier.objects.count(), 0)
        self.assertEqual(
            PathwayCourse.objects.filter(pathway=self.pathway(FINANCIAL)).count(),
            len(FINANCIAL["courses"]),
        )

    def test_missing_audience_rows_are_skipped_rather_than_created(self):
        Audience.objects.all().delete()

        output = seed()

        self.assertIn("no audience rows", output)
        self.assertEqual(Audience.objects.count(), 0)
        self.assertTrue(Pathway.objects.filter(slug=FINANCIAL["slug"]).exists())

    def test_the_command_touches_no_other_pathway_or_course(self):
        other_category, _ = Category.objects.get_or_create(name="Untouched")
        other_course = Course.objects.create(
            code="OTHER-1", title="Untouched", category=other_category
        )
        other_pathway = Pathway.objects.create(name="Untouched Pathway")
        PathwayCourse.objects.create(pathway=other_pathway, course=other_course, order=1)
        before = (other_course.title, other_course.status, other_pathway.name)

        seed()

        other_course.refresh_from_db()
        other_pathway.refresh_from_db()
        self.assertEqual(
            (other_course.title, other_course.status, other_pathway.name), before
        )
        self.assertEqual(PathwayCourse.objects.filter(pathway=other_pathway).count(), 1)
