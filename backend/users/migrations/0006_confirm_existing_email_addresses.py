from django.db import migrations


def confirm_existing_addresses(apps, schema_editor):
    """Marks every account that already existed as having a confirmed address.

    **Without this, turning email verification on locks out everybody who is
    already here.** `settings.EMAIL_VERIFICATION_REQUIRED` makes an unconfirmed
    address refuse a sign-in, and `is_verified` defaults to False — so every
    account created before the confirmation link existed (the seeded demo
    accounts, the ones an admin created by hand, anybody who signed up while
    the feature was switched off through Dec 2026) would be turned away from
    their own account with no way back in, because the link they would need
    was never sent to them.

    They are marked confirmed rather than mailed a link, for the reason
    `teacher_onboarding` treats a teacher who holds no application as already
    vouched for: the rule is new, and a rule that is new applies to what comes
    after it. Accounts created from here on prove their address the ordinary
    way.

    Deliberately **not reversible by un-marking them**: running this backwards
    would have to guess which accounts were confirmed by a real click and
    which by this migration, and guessing wrong locks somebody out. Reversing
    is a no-op, which leaves the data as it is and costs nothing — the switch
    that actually turns the requirement off is the setting.
    """
    User = apps.get_model("users", "CustomUser")
    User.objects.filter(is_verified=False).update(is_verified=True)


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0005_remove_customuser_gender"),
    ]

    operations = [
        migrations.RunPython(
            confirm_existing_addresses, migrations.RunPython.noop, elidable=False
        ),
    ]
