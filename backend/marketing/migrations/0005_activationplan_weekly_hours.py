from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("marketing", "0004_reactivation_day_90_kinds"),
    ]

    operations = [
        migrations.AddField(
            model_name="activationplan",
            name="weekly_hours",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
    ]
