"""Give each pathway the audience it was written for.

`Pathway.audiences` says whose page lists a pathway and is deliberately
generous -- a parent genuinely uses the recruiting curriculum, a coach the
mental-toughness one -- but it carries no ranking, so every audience page led
with whichever of its pathways was created last. The Parents page opened on the
Cool Nerds bundle; the Student Athletes page on the Entrepreneur one.
`primary_audience` is the lead, and `PublicPathwayListView` sorts on it.

The mapping below is the first slug of each list in
`pathways/audience_defaults.py`, which has always been authored lead-first
("Parents ... now leads with The Parent Pathway"). `seeddata` reads it from
there when it first creates a pathway; this does the same for a database that
already holds the rows, exactly as 0008/0009/0011/0012 do for the audience
links themselves. Keep the two in step -- a migration must not import live app
code to share them, and
`pathways/tests/test_audience_defaults.py::test_migration_backfill_matches_the_defaults`
fails if they drift.

Only ever fills a blank: a pathway an admin has already pointed at a card is
left alone, and the audience has to be one the pathway actually serves, since a
lead nothing lists is a lead nothing reads.
"""

import django.db.models.deletion
from django.db import migrations, models

PRIMARY_AUDIENCES = {
    "The Athlete CEO Pathway": "student-athletes",
    "The Recruiting Readiness Pathway": "student-athletes",
    "The Mental Toughness Pathway": "student-athletes",
    "The Branding & Marketing Pathway": "student-athletes",
    "The Athlete Life Skills & Transition Pathway": "student-athletes",
    "The Parent Pathway": "parents",
    "The Cool Nerds Pathway": "cool-nerds",
    "The Entrepreneur Pathway": "entrepreneurs",
    "The Coaching Pathway": "coaches",
}


def set_primary_audiences(apps, schema_editor):
    Audience = apps.get_model("pathways", "Audience")
    Pathway = apps.get_model("pathways", "Pathway")
    db = schema_editor.connection.alias

    audiences = {a.slug: a for a in Audience.objects.using(db).all()}
    for name, slug in PRIMARY_AUDIENCES.items():
        audience = audiences.get(slug)
        if audience is None:
            continue
        # A student's own bundle is never part of the catalog, so it leads no
        # audience page. `primary_audience__isnull` keeps this additive.
        rows = Pathway.objects.using(db).filter(
            name__iexact=name, is_custom=False, primary_audience__isnull=True
        )
        for pathway in rows:
            if pathway.audiences.filter(pk=audience.pk).exists():
                pathway.primary_audience = audience
                pathway.save(update_fields=["primary_audience"])


class Migration(migrations.Migration):

    dependencies = [
        ('pathways', '0014_pathwaytier_pathwaycourse_tier_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='pathway',
            name='primary_audience',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='primary_pathways', to='pathways.audience'),
        ),
        # Not reversed: rolling back must not clear a lead an admin has since
        # chosen by hand. The column going away takes the values with it.
        migrations.RunPython(set_primary_audiences, migrations.RunPython.noop),
    ]
