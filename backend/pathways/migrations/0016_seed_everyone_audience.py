"""Seed the Everyone audience card.

The matching FE profile lives in `frontend/src/data/audiences.js` (slug
`everyone`). This page is the entry to Make Your Own Pathway — it does not
need curated catalog pathway mappings the way the other six cards do.
"""

from django.db import migrations


def seed_everyone_audience(apps, schema_editor):
    Audience = apps.get_model("pathways", "Audience")
    db = schema_editor.connection.alias
    # Sit after the six cards seeded in 0008 (orders 0–5).
    Audience.objects.using(db).get_or_create(
        slug="everyone",
        defaults={"name": "Everyone", "order": 6},
    )


class Migration(migrations.Migration):
    dependencies = [("pathways", "0015_pathway_primary_audience")]
    operations = [migrations.RunPython(seed_everyone_audience, migrations.RunPython.noop)]
