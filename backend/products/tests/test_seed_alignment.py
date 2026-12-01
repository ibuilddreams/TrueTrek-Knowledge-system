"""The two copies of the starter category list must agree.

`products/migrations/0002_productcategory.py` creates the six sections when
the column is swapped, and `courses/management/commands/_product_defs.py`
upserts them on every seed. The list is written out twice **on purpose** — a
migration must not import live app code, because the app's definition is free
to change while a migration has to keep describing the database as it was at
that moment, which is the same rule `pathways/migrations/0008` and
`pathways/audience_defaults.py` already follow.

That makes drift between them a real and quiet failure: a slug that differed
would have `seeddata` create a *seventh* category beside the migrated one, and
a name that differed would make the seed fail outright on the unique name
constraint. This is the test that keeps the two files moving together.
"""

import importlib

from django.test import SimpleTestCase

from courses.management.commands._product_defs import PRODUCT_CATEGORY_DEFS

# The module name starts with a digit, so it cannot be reached with `import`.
MIGRATION = importlib.import_module("products.migrations.0002_productcategory")


class SeedCategoryAlignmentTests(SimpleTestCase):
    def test_the_migration_and_the_seed_agree_on_every_category(self):
        from_migration = [
            (MIGRATION.SLUGS[value], label) for value, label in MIGRATION.LEGACY_CATEGORIES
        ]
        from_seed = [
            (definition["slug"], definition["name"])
            for definition in PRODUCT_CATEGORY_DEFS
        ]
        self.assertEqual(from_migration, from_seed)

    def test_the_seed_order_is_the_order_they_are_written_in(self):
        """`order` is what the store's rail sorts on, so a gap or a repeat
        would quietly reorder the shop."""
        self.assertEqual(
            [definition["order"] for definition in PRODUCT_CATEGORY_DEFS],
            list(range(1, len(PRODUCT_CATEGORY_DEFS) + 1)),
        )
