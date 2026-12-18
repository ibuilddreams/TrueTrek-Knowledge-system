"""`seed_financial_pathway` — the command that puts The Financial Literacy,
Taxes & Wealth Protection Pathway into a database.

It is run against servers holding real data, so what is pinned here is mostly
what it must *not* do: never delete, never overwrite an admin's work, and
never touch a row outside its own pathway.
"""
import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from common.models import Status
from courses.levels import parse_level_label
from courses.models import Category, Course, Tag
from pathways.management.commands.seed_financial_pathway import (
    ASSET_DIR,
    SEED_THUMBNAIL_DIR,
    THUMBNAILS_PER_CATEGORY,
)
from pathways.management.commands._financial_pathway_defs import (
    CATEGORY_NAME,
    COURSE_DEFS,
    PATHWAY_AUDIENCE_SLUGS,
    PATHWAY_NAME,
    PATHWAY_SLUG,
    TIER_DEFS,
)
from pathways.models import Audience, Pathway, PathwayCourse, PathwayTier
from tiers.models import Tier, TierPathway

CODES = [d["code"] for d in COURSE_DEFS]


def seed(*args):
    out = StringIO()
    call_command("seed_financial_pathway", *args, stdout=out, stderr=StringIO())
    return out.getvalue()


class SeedFinancialPathwayTests(TestCase):
    def setUp(self):
        """Every test gets an empty MEDIA_ROOT of its own.

        The command copies its shipped photographs into MEDIA_ROOT, which is a
        filesystem write and so is *not* covered by the transaction a TestCase
        rolls back — run against the developer's real media directory these
        tests would leave files behind and read ones a previous seed left.
        """
        media_root = tempfile.mkdtemp(prefix="seed-financial-media-")
        self.addCleanup(shutil.rmtree, media_root, True)
        self.media_root = Path(media_root)
        patched = override_settings(MEDIA_ROOT=media_root)
        patched.enable()
        self.addCleanup(patched.disable)

    @classmethod
    def setUpTestData(cls):
        # The audience rows and the ladder rungs are already in a migrated
        # database; get_or_create so this runs either way.
        for slug in PATHWAY_AUDIENCE_SLUGS:
            Audience.objects.get_or_create(
                slug=slug, defaults={"name": slug.replace("-", " ").title()}
            )
        for level, name in ((6, "The Pathfinder"), (7, "The Elite Level")):
            Tier.objects.get_or_create(
                name=name, defaults={"level": level, "status": Status.PUBLISHED}
            )

    def pathway(self):
        return Pathway.objects.get(slug=PATHWAY_SLUG)

    # ------------------------------------------------------------ first run

    def test_seeds_the_pathway_its_five_tiers_and_fifty_courses(self):
        seed()

        pathway = self.pathway()
        self.assertEqual(pathway.name, PATHWAY_NAME)
        self.assertEqual(pathway.status, Status.PUBLISHED)
        self.assertFalse(pathway.is_custom)

        self.assertEqual(Course.objects.filter(code__in=CODES).count(), 50)
        self.assertEqual(
            list(
                PathwayTier.objects.filter(pathway=pathway)
                .order_by("order")
                .values_list("name", "focus_area")
            ),
            [(t["name"], t["focus_area"]) for t in TIER_DEFS],
        )
        self.assertEqual(PathwayCourse.objects.filter(pathway=pathway).count(), 50)
        self.assertFalse(
            PathwayCourse.objects.filter(pathway=pathway, tier__isnull=True).exists()
        )

    def test_courses_are_published_and_carry_the_catalog_s_structured_segment(self):
        seed()
        course = Course.objects.get(code="FIN-101")

        self.assertEqual(course.status, Status.PUBLISHED)
        self.assertEqual(course.category.name, CATEGORY_NAME)
        self.assertTrue(course.title.startswith("FIN-101: "))
        # The band and the grade range are read back out of the description by
        # the two parsers every course page and filter goes through.
        self.assertEqual(
            parse_level_label(course.description), "Tier 1: Core Money Foundations"
        )
        self.assertEqual((course.grade_min, course.grade_max), (9, 12))
        self.assertIn("Core competencies:", course.description)
        self.assertEqual(
            set(course.tags.values_list("name", flat=True)),
            {"Cool Nerds", PATHWAY_NAME, "Tier 1: Core Money Foundations"},
        )

    def test_courses_are_filed_in_the_sheet_s_running_order(self):
        seed()
        rows = (
            PathwayCourse.objects.filter(pathway=self.pathway())
            .order_by("order")
            .values_list("course__code", flat=True)
        )
        self.assertEqual(list(rows), CODES)

    def test_the_pathway_reaches_every_audience_card_and_leads_the_first(self):
        seed()
        pathway = self.pathway()
        self.assertEqual(
            set(pathway.audiences.values_list("slug", flat=True)),
            set(PATHWAY_AUDIENCE_SLUGS),
        )
        self.assertEqual(pathway.primary_audience.slug, PATHWAY_AUDIENCE_SLUGS[0])

    def test_the_pathway_hangs_off_its_ladder_rungs(self):
        seed()
        self.assertEqual(
            set(
                TierPathway.objects.filter(pathway=self.pathway()).values_list(
                    "tier__name", flat=True
                )
            ),
            {"The Pathfinder", "The Elite Level"},
        )

    # ------------------------------------------------------------- reruns

    def test_is_idempotent(self):
        seed()
        counts = {
            model: model.objects.count()
            for model in (Course, Pathway, PathwayTier, PathwayCourse, TierPathway, Tag)
        }
        seed()
        for model, count in counts.items():
            self.assertEqual(model.objects.count(), count, model.__name__)

    def test_a_rerun_leaves_an_admin_s_edits_alone(self):
        seed()
        pathway = self.pathway()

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
        self.assertEqual(PathwayCourse.objects.filter(pathway=pathway).count(), 51)

    def test_update_existing_refreshes_the_sheet_s_fields_but_never_the_price(self):
        seed()
        course = Course.objects.get(code="FIN-202")
        course.title = "Renamed by an admin"
        course.description = "Rewritten"
        course.amount = 7
        course.status = Status.DRAFT
        course.save()

        seed("--update-existing")

        course.refresh_from_db()
        self.assertTrue(course.title.startswith("FIN-202: "))
        self.assertIn("Core competencies:", course.description)
        self.assertEqual(course.amount, 7)
        self.assertEqual(course.status, Status.DRAFT)

    def test_update_existing_replaces_a_stale_band_tag_and_keeps_an_admin_s(self):
        seed()
        course = Course.objects.get(code="FIN-101")
        course.tags.add(Tag.objects.create(name="Admin tag"))
        course.tags.add(Tag.objects.get(name=TIER_DEFS[4]["name"]))

        seed("--update-existing")

        self.assertEqual(
            set(course.tags.values_list("name", flat=True)),
            {"Cool Nerds", PATHWAY_NAME, TIER_DEFS[0]["name"], "Admin tag"},
        )

    def test_keep_pathway_copy_leaves_a_repriced_pathway_alone(self):
        seed()
        pathway = self.pathway()
        pathway.base_price = 149
        pathway.summary = "An admin's own summary"
        pathway.save()

        seed("--keep-pathway-copy")

        pathway.refresh_from_db()
        self.assertEqual(pathway.base_price, 149)
        self.assertEqual(pathway.summary, "An admin's own summary")

    def test_a_renamed_pathway_is_adopted_rather_than_duplicated(self):
        seed()
        pathway = self.pathway()
        pathway.name = "Money Mastery"
        pathway.save()

        seed()

        self.assertEqual(
            Pathway.objects.filter(is_custom=False, slug=PATHWAY_SLUG).count(), 1
        )
        self.assertEqual(Pathway.objects.filter(name="Money Mastery").count(), 0)
        pathway.refresh_from_db()
        self.assertEqual(pathway.name, PATHWAY_NAME)

    def test_courses_that_already_exist_are_adopted_rather_than_duplicated(self):
        category, _ = Category.objects.get_or_create(name="Something else")
        existing = Course.objects.create(
            code="FIN-305", title="Already here", category=category, amount=11
        )

        seed()

        self.assertEqual(Course.objects.filter(code="FIN-305").count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.title, "Already here")
        self.assertEqual(existing.category, category)
        self.assertTrue(
            PathwayCourse.objects.filter(
                pathway=self.pathway(), course=existing
            ).exists()
        )

    def test_a_band_already_holding_order_one_does_not_break_the_run(self):
        pathway = Pathway.objects.create(name=PATHWAY_NAME, slug=PATHWAY_SLUG)
        PathwayTier.objects.create(pathway=pathway, name="An admin's band", order=1)

        seed()

        self.assertEqual(PathwayTier.objects.filter(pathway=pathway).count(), 6)

    # ----------------------------------------------------------- photographs

    def test_the_shipped_photographs_are_copied_into_media_root(self):
        seed()

        copied = sorted(
            p.name for p in (self.media_root / SEED_THUMBNAIL_DIR).iterdir()
        )
        self.assertEqual(len(copied), THUMBNAILS_PER_CATEGORY)
        for name in copied:
            self.assertEqual(
                (ASSET_DIR / name).read_bytes(),
                (self.media_root / SEED_THUMBNAIL_DIR / name).read_bytes(),
            )

    def test_every_course_is_carded_from_the_pool(self):
        seed()

        thumbnails = set(
            Course.objects.filter(code__in=CODES).values_list("thumbnail", flat=True)
        )
        self.assertEqual(len(thumbnails), THUMBNAILS_PER_CATEGORY)
        self.assertTrue(all(t.startswith(SEED_THUMBNAIL_DIR) for t in thumbnails))
        self.assertFalse(
            Course.objects.filter(code__in=CODES, thumbnail="").exists()
        )

    def test_a_file_already_in_media_root_is_never_overwritten(self):
        destination = self.media_root / SEED_THUMBNAIL_DIR
        destination.mkdir(parents=True)
        name = sorted(p.name for p in ASSET_DIR.glob("*.jpg"))[0]
        (destination / name).write_bytes(b"somebody else put this here")

        seed()

        self.assertEqual(
            (destination / name).read_bytes(), b"somebody else put this here"
        )

    def test_a_rerun_gives_a_photograph_to_a_course_that_has_none(self):
        seed()
        course = Course.objects.get(code="FIN-305")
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

    # ------------------------------------------------------------- dry run

    def test_dry_run_writes_nothing(self):
        seed("--dry-run")

        self.assertFalse(Pathway.objects.filter(slug=PATHWAY_SLUG).exists())
        self.assertFalse(Course.objects.filter(code__in=CODES).exists())
        # Copying a file is not covered by the transaction, so a dry run must
        # not copy one either.
        self.assertFalse((self.media_root / SEED_THUMBNAIL_DIR).exists())

    # ------------------------------------------------------- missing pieces

    def test_a_missing_ladder_rung_is_skipped_rather_than_created(self):
        TierPathway.objects.all().delete()
        Tier.objects.all().delete()

        output = seed()

        self.assertIn("no ladder tier", output)
        self.assertEqual(Tier.objects.count(), 0)
        self.assertEqual(PathwayCourse.objects.filter(pathway=self.pathway()).count(), 50)

    def test_missing_audience_rows_are_skipped_rather_than_created(self):
        Audience.objects.all().delete()

        output = seed()

        self.assertIn("no audience rows", output)
        self.assertEqual(Audience.objects.count(), 0)
        self.assertTrue(Pathway.objects.filter(slug=PATHWAY_SLUG).exists())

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
        self.assertEqual(
            PathwayCourse.objects.filter(pathway=other_pathway).count(), 1
        )
