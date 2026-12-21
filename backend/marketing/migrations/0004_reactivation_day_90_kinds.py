from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("marketing", "0003_activationplan_diagnostic_completed_at_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="reactivationnotice",
            name="kind",
            field=models.CharField(
                choices=[
                    ("DORMANT", "Dormant learner"),
                    ("LAPSED_MEMBERSHIP", "Lapsed membership"),
                    ("DORMANT_DAY_90", "Dormant learner day 90"),
                    ("LAPSED_DAY_90", "Lapsed membership day 90"),
                ],
                max_length=32,
            ),
        ),
    ]
