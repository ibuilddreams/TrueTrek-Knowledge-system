from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("student_onboarding", "0005_studentdocument_document_back"),
    ]

    operations = [
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_passed",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_same_card",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_face",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_reason",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_front_sha256",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_back_sha256",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_face_sha256",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="studentonboarding",
            name="identity_match_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="identity_match_passed",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="identity_match_same_card",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="identity_match_face",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="identity_match_reason",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="identity_match_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
