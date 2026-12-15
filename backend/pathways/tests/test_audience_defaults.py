"""Consistency checks on the seed audience mapping.

Pure data assertions — no DB seeding, so these stay fast. They guard the shape
the 6 October 2026 review asked for: every audience card leads somewhere, every
pathway belongs to someone, and a pathway may serve several audiences.

The mapping itself lives in `pathways/audience_defaults.py` (fresh `seeddata`
runs) and is mirrored by migrations 0008/0009/0011 (databases that already have
the rows) — change one and the other needs the same edit.

Each list is also authored lead-first: its first slug is the card the pathway
was written for, which is what `Pathway.primary_audience` holds and what the
audience pages sort on. Migration 0015 carries that half for databases that
already hold the rows.

They also catch the easy mistake of adding a pathway to PATHWAY_DEFS and
forgetting to file it under an audience, which would leave it unreachable from
any audience page.
"""

from collections import Counter
from importlib import import_module

from django.test import SimpleTestCase

from courses.management.commands.seeddata import PATHWAY_DEFS

from ..audience_defaults import DEFAULT_PATHWAY_AUDIENCES, primary_audience_slug

# Migration module names are not identifiers, so the backfill's own copy of the
# mapping is reached by import_module rather than by `from ... import`.
MIGRATED_PRIMARY_AUDIENCES = import_module(
    "pathways.migrations.0015_pathway_primary_audience"
).PRIMARY_AUDIENCES

# The audience slugs seeded by migration 0008. Each is paired with hand-authored
# copy and artwork in the frontend's `data/audiences.js`.
KNOWN_AUDIENCE_SLUGS = {
    "student-athletes",
    "cool-nerds",
    "parents",
    "institutions-academies",
    "coaches",
    "entrepreneurs",
}

# How many pathways an audience card may lead to. The 6 October 2026 review
# curated every card down to three or four, which held while the catalogue was
# fifteen demo pathways across six cards.
#
# Those pathways went with the Numa catalog, and the floor dropped to 1 while
# the client's sheet had only delivered its three athlete pathways -- six cards
# cannot be filled four deep out of three pathways. The rest of that sheet
# (Branding & Marketing, Athlete Life Skills, Parent, Cool Nerds, Entrepreneur,
# Coaching) is now transcribed, four of the six cards have curriculum written
# for them, and the thinnest card leads to five pathways -- so this goes back to
# the review's own number.
#
# The ceiling bites at the total number of pathways, so a card cannot list the
# same pathway twice or drift past the catalogue, and
# `test_every_seeded_pathway_has_an_audience` guards the reverse direction:
# no pathway is orphaned.
MIN_PATHWAYS_PER_CARD = 3


class AudienceDefaultsTests(SimpleTestCase):
    def test_every_slug_is_a_real_audience(self):
        used = {slug for slugs in DEFAULT_PATHWAY_AUDIENCES.values() for slug in slugs}
        self.assertEqual(used - KNOWN_AUDIENCE_SLUGS, set())

    def test_every_seeded_pathway_has_an_audience(self):
        seeded_names = {d["name"] for d in PATHWAY_DEFS}
        self.assertEqual(
            seeded_names - set(DEFAULT_PATHWAY_AUDIENCES),
            set(),
            "every pathway in PATHWAY_DEFS needs an audience, or it reaches no audience page",
        )

    def test_mapping_names_a_real_pathway(self):
        seeded_names = {d["name"] for d in PATHWAY_DEFS}
        self.assertEqual(set(DEFAULT_PATHWAY_AUDIENCES) - seeded_names, set())

    def test_every_audience_card_leads_to_a_balanced_set_of_pathways(self):
        counts = Counter(
            slug for slugs in DEFAULT_PATHWAY_AUDIENCES.values() for slug in slugs
        )
        for slug in KNOWN_AUDIENCE_SLUGS:
            with self.subTest(audience=slug):
                self.assertGreaterEqual(
                    counts[slug],
                    MIN_PATHWAYS_PER_CARD,
                    f"{slug} has {counts[slug]} pathways, expected at least "
                    f"{MIN_PATHWAYS_PER_CARD} — that card would lead nowhere",
                )
                self.assertLessEqual(
                    counts[slug],
                    len(PATHWAY_DEFS),
                    f"{slug} lists {counts[slug]} pathways but only "
                    f"{len(PATHWAY_DEFS)} exist — a duplicate or a stale name",
                )

    def test_a_pathway_may_serve_several_audiences(self):
        # Not decoration: the review was explicit that "a pathway does not need
        # to be exclusive to one audience", so at least one must prove it.
        shared = [name for name, slugs in DEFAULT_PATHWAY_AUDIENCES.items() if len(slugs) > 1]
        self.assertTrue(shared)

    def test_every_pathway_is_written_for_one_of_its_own_audiences(self):
        """`Pathway.primary_audience` is read off the front of each list.

        It is what the audience pages sort on, and the server refuses a lead
        the pathway is not filed under — so a list whose first slug is not in
        the list is a pathway that would seed into a state the API rejects.
        """
        for name, slugs in DEFAULT_PATHWAY_AUDIENCES.items():
            with self.subTest(pathway=name):
                lead = primary_audience_slug(name)
                self.assertIsNotNone(lead, f"{name} leads no audience card")
                self.assertIn(lead, slugs)

    def test_migration_backfill_matches_the_defaults(self):
        """0015 fills existing databases; `seeddata` fills fresh ones.

        Same mapping, two situations — and a migration must not import live app
        code to share it, so this is what keeps the copy honest.

        Agreement is asserted **where the two overlap**, not as equality: 0015
        is a backfill for the rows a database already held when it ran, so a
        pathway added to the catalog afterwards is deliberately absent from it
        (there was nothing to backfill) and is seeded with its lead by
        `_seed_pathways` instead. The reverse direction is still an error — a
        name in the migration that the defaults no longer carry is a stale
        copy — so that half stays exact.
        """
        self.assertEqual(
            set(MIGRATED_PRIMARY_AUDIENCES) - set(DEFAULT_PATHWAY_AUDIENCES),
            set(),
            "0015 names a pathway the defaults no longer carry",
        )
        self.assertEqual(
            MIGRATED_PRIMARY_AUDIENCES,
            {name: primary_audience_slug(name) for name in MIGRATED_PRIMARY_AUDIENCES},
        )

    def test_no_pathway_lists_the_same_audience_twice(self):
        for name, slugs in DEFAULT_PATHWAY_AUDIENCES.items():
            with self.subTest(pathway=name):
                self.assertEqual(len(slugs), len(set(slugs)))
