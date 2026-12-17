# Generated manually for parent ID front/back + face scan evidence.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("student_onboarding", "0003_studentonboarding_state"),
    ]

    operations = [
        migrations.AddField(
            model_name="studentguardian",
            name="id_document_back",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="student_onboarding/guardian_ids/%Y/%m/",
            ),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="id_document_back_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="id_document_back_size",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="face_video",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="student_onboarding/guardian_faces/%Y/%m/",
            ),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="face_video_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="studentguardian",
            name="face_video_size",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
