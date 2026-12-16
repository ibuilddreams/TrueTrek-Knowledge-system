from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0007_customuser_verification_token_version"),
    ]

    operations = [
        migrations.AddField(
            model_name="customuser",
            name="last_seen_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
