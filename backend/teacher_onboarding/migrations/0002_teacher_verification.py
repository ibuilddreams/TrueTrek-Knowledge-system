"""The rebuilt teacher verification: where they teach now, a degree or a
resume, and a video of their face reading this application's own code.

Three things here are deliberate rather than what `makemigrations` would
have written on its own:

* the intro video is **renamed**, not dropped and re-added, so every video
  already uploaded survives — a `RemoveField` + `AddField` pair would leave
  the files orphaned in MEDIA_ROOT and empty every application that holds one;
* `verification_code` is backfilled **row by row**, because `AddField`
  evaluates a callable default once and would otherwise hand every existing
  application the same code, which is the one thing a code must not be; and
* the `VIDEO` step is renamed in the data as well as in the choices, or a
  teacher who stopped on it signs back in to a wizard that cannot place them.
"""

import django.db.models.deletion
from django.db import migrations, models

import teacher_onboarding.verification


def backfill_verification(apps, schema_editor):
    TeacherOnboarding = apps.get_model("teacher_onboarding", "TeacherOnboarding")

    for onboarding in TeacherOnboarding.objects.all().iterator():
        updates = {}
        if onboarding.step == "VIDEO":
            updates["step"] = "VERIFICATION"
        # Every row shares whatever single value AddField wrote, so each one
        # needs its own; the uniqueness is the whole point of the code.
        updates["verification_code"] = (
            teacher_onboarding.verification.generate_verification_code()
        )
        for field, value in updates.items():
            setattr(onboarding, field, value)
        onboarding.save(update_fields=list(updates))


def unbackfill_steps(apps, schema_editor):
    TeacherOnboarding = apps.get_model("teacher_onboarding", "TeacherOnboarding")
    TeacherOnboarding.objects.filter(step="VERIFICATION").update(step="VIDEO")
    TeacherOnboarding.objects.filter(step="TEACHING").update(step="CREDENTIALS")


class Migration(migrations.Migration):

    dependencies = [
        ("teacher_onboarding", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="teacheronboarding",
            old_name="intro_video",
            new_name="verification_video",
        ),
        migrations.RenameField(
            model_name="teacheronboarding",
            old_name="intro_video_name",
            new_name="verification_video_name",
        ),
        migrations.RenameField(
            model_name="teacheronboarding",
            old_name="intro_video_size",
            new_name="verification_video_size",
        ),
        migrations.RenameField(
            model_name="teacheronboarding",
            old_name="intro_video_url",
            new_name="public_video_url",
        ),
        migrations.AlterField(
            model_name="teacheronboarding",
            name="verification_video",
            field=models.FileField(
                blank=True, null=True, upload_to="teacher_onboarding/verification/%Y/%m/"
            ),
        ),
        migrations.AddField(
            model_name="teacheronboarding",
            name="verification_code",
            field=models.CharField(
                default=teacher_onboarding.verification.generate_verification_code,
                max_length=32,
            ),
        ),
        migrations.AddField(
            model_name="teacheronboarding",
            name="identity_declaration_accepted",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="teacheronboarding",
            name="identity_declaration_accepted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="teacheronboarding",
            name="step",
            field=models.CharField(
                choices=[
                    ("PROFILE", "Profile"),
                    ("EXPERTISE", "Expertise"),
                    ("TEACHING", "Where You Teach"),
                    ("CREDENTIALS", "Credentials"),
                    ("VERIFICATION", "Identity Check"),
                    ("REVIEW", "Review & Submit"),
                ],
                default="PROFILE",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="teachercredential",
            name="credential_type",
            field=models.CharField(
                choices=[
                    ("DEGREE", "Degree"),
                    ("RESUME", "Resume / CV"),
                    ("CERTIFICATION", "Certification"),
                    ("LICENSE", "Teaching Licence"),
                    ("AWARD", "Award"),
                    ("OTHER", "Other"),
                ],
                default="DEGREE",
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="TeachingPlatform",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "platform",
                    models.CharField(
                        choices=[
                            ("UDEMY", "Udemy"),
                            ("COURSERA", "Coursera"),
                            ("SKILLSHARE", "Skillshare"),
                            ("TEACHABLE", "Teachable / Kajabi"),
                            ("OUTSCHOOL", "Outschool"),
                            ("TUTORING_SITE", "Preply / italki / Wyzant"),
                            ("YOUTUBE", "YouTube"),
                            ("ONLINE_OTHER", "Another online platform"),
                            ("SCHOOL", "School"),
                            ("COLLEGE", "College or university"),
                            ("PRIVATE_TUTORING", "Private tutoring"),
                            ("OTHER", "Somewhere else"),
                        ],
                        default="UDEMY",
                        max_length=20,
                    ),
                ),
                ("organization", models.CharField(blank=True, max_length=200)),
                ("profile_url", models.URLField(blank=True)),
                ("role", models.CharField(blank=True, max_length=120)),
                ("learners_taught", models.PositiveIntegerField(blank=True, null=True)),
                ("is_current", models.BooleanField(default=True)),
                (
                    "onboarding",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="teaching_platforms",
                        to="teacher_onboarding.teacheronboarding",
                    ),
                ),
            ],
            options={
                "ordering": ["-is_current", "-created_at", "-id"],
            },
        ),
        migrations.RunPython(backfill_verification, unbackfill_steps),
    ]
