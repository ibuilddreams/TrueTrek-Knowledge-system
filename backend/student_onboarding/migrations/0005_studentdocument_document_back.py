# Adult applicant ID: front *and* back, matching guardian evidence.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("student_onboarding", "0004_studentguardian_id_back_and_face"),
    ]

    operations = [
        migrations.AddField(
            model_name="studentdocument",
            name="document_back",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to="student_onboarding/documents/%Y/%m/",
            ),
        ),
        migrations.AddField(
            model_name="studentdocument",
            name="document_back_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="studentdocument",
            name="document_back_size",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
