from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("student_onboarding", "0006_identity_match_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="studentonboarding",
            name="didit_session_id",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="didit_status",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="didit_verified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="didit_session_id",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="didit_status",
            field=models.CharField(blank=True, max_length=32),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="didit_verified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
