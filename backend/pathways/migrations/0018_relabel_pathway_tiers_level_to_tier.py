"""Rename pathway band labels from "Level N:" to "Tier N:".

Older seeds wrote PathwayTier.name (and matching course description segments /
Tag names) as "Level …". The curriculum sheets and student UI use "Tier …".
seeddata can rename on reseed, but live DBs that were not reseeded still show
mixed Level/Tier headings on the same pathway detail page — which is the same
URL whether you arrive from Curriculum or Who it's for.

Does not touch "Grade Level:" copy. Skips a rename when a Tier-named row
already exists so we never collide on unique names.
"""

import re

from django.db import migrations

_BAND_IN_DESCRIPTION = re.compile(r"(·\s*)Level(\s+\d+:)", re.IGNORECASE)
_BAND_TAG = re.compile(r"^Level(\s+\d+:)", re.IGNORECASE)


def relabel_level_to_tier(apps, schema_editor):
    PathwayTier = apps.get_model("pathways", "PathwayTier")
    Course = apps.get_model("courses", "Course")
    Tag = apps.get_model("courses", "Tag")
    db = schema_editor.connection.alias

    for tier in PathwayTier.objects.using(db).all():
        name = tier.name or ""
        if not name.startswith("Level "):
            continue
        new_name = "Tier " + name[len("Level ") :]
        clash = (
            PathwayTier.objects.using(db)
            .filter(pathway_id=tier.pathway_id, name=new_name)
            .exclude(pk=tier.pk)
            .exists()
        )
        if clash:
            continue
        tier.name = new_name
        tier.save(update_fields=["name"])

    for course in Course.objects.using(db).iterator(chunk_size=200):
        description = course.description or ""
        new_description = _BAND_IN_DESCRIPTION.sub(r"\1Tier\2", description)
        if new_description != description:
            course.description = new_description
            course.save(update_fields=["description"])

    for tag in Tag.objects.using(db).all():
        name = tag.name or ""
        if not _BAND_TAG.match(name):
            continue
        new_name = _BAND_TAG.sub(r"Tier\1", name, count=1)
        if Tag.objects.using(db).filter(name=new_name).exclude(pk=tag.pk).exists():
            continue
        tag.name = new_name
        tag.save(update_fields=["name"])


class Migration(migrations.Migration):
    dependencies = [("pathways", "0017_cleanup_who_its_for_audiences")]
    operations = [migrations.RunPython(relabel_level_to_tier, migrations.RunPython.noop)]
