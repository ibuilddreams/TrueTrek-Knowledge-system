"""Re-apply the cleaned Who it's for pathway ↔ audience map.

`audience_defaults.DEFAULT_PATHWAY_AUDIENCES` was tightened so each student-
facing section only lists pathways it can honestly claim. `seeddata` only
writes audiences on first create, so existing DBs still hold the older, wider
M2M links — this migration resets catalog pathways to the cleaned lists and
refreshes `primary_audience` from the lead slug.

Copy of the map is deliberate: a migration must not import live app code.
Keep in step with `pathways/audience_defaults.py` /
`test_audience_defaults.py`.
"""

from django.db import migrations

# Lead-first. Same shape as `audience_defaults.DEFAULT_PATHWAY_AUDIENCES`.
CLEANED_PATHWAY_AUDIENCES = {
    "The Athlete CEO Pathway": [
        "student-athletes",
        "coaches",
        "parents",
        "institutions-academies",
        "entrepreneurs",
        "cool-nerds",
    ],
    "The Recruiting Readiness Pathway": [
        "student-athletes",
        "coaches",
        "parents",
        "cool-nerds",
    ],
    "The Mental Toughness Pathway": [
        "student-athletes",
        "coaches",
        "parents",
        "cool-nerds",
    ],
    "The Branding & Marketing Pathway": [
        "student-athletes",
        "entrepreneurs",
        "coaches",
        "parents",
    ],
    "The Athlete Life Skills & Transition Pathway": [
        "student-athletes",
        "parents",
        "entrepreneurs",
    ],
    "The Parent Pathway": [
        "parents",
        "institutions-academies",
    ],
    "The Cool Nerds Pathway": [
        "cool-nerds",
        "parents",
        "institutions-academies",
    ],
    "The Entrepreneur Pathway": [
        "entrepreneurs",
        "student-athletes",
        "institutions-academies",
    ],
    "The Coaching Pathway": [
        "coaches",
        "institutions-academies",
    ],
}


def cleanup_audiences(apps, schema_editor):
    Audience = apps.get_model("pathways", "Audience")
    Pathway = apps.get_model("pathways", "Pathway")
    db = schema_editor.connection.alias

    audiences = {
        row.slug: row for row in Audience.objects.using(db).all()
    }

    for name, slugs in CLEANED_PATHWAY_AUDIENCES.items():
        pathway = (
            Pathway.objects.using(db)
            .filter(name__iexact=name, is_custom=False)
            .first()
        )
        if pathway is None:
            continue

        linked = [audiences[slug] for slug in slugs if slug in audiences]
        if not linked:
            continue

        pathway.audiences.set(linked)
        lead = linked[0]
        if pathway.primary_audience_id != lead.pk:
            pathway.primary_audience = lead
            pathway.save(update_fields=["primary_audience"])


class Migration(migrations.Migration):
    dependencies = [("pathways", "0016_seed_everyone_audience")]
    operations = [migrations.RunPython(cleanup_audiences, migrations.RunPython.noop)]
