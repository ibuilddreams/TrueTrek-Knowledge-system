"""When a messaging avatar shows green vs gray.

Green means the account is usable *and* they have been seen recently (JWT
request within `ONLINE_WITHIN_SECONDS`). Logout clears `last_seen_at` so the
dot goes gray immediately rather than waiting out the window. A deactivated
or suspended account is never green, even if they were just online.
"""

from django.contrib.auth import get_user_model
from django.utils import timezone

UserModel = get_user_model()

# Conversations refetch about every 15s; keep the window a little wider so a
# tab that is open but quiet does not flicker gray between polls.
ONLINE_WITHIN_SECONDS = 120
# Do not write the DB on every API hit — once a minute is enough for the dot.
TOUCH_THROTTLE_SECONDS = 60


def is_user_online(user):
    if user is None:
        return False
    if getattr(user, "account_status", None) != UserModel.AccountStatus.ACTIVE:
        return False
    last_seen = getattr(user, "last_seen_at", None)
    if last_seen is None:
        return False
    age = (timezone.now() - last_seen).total_seconds()
    return age <= ONLINE_WITHIN_SECONDS


def touch_last_seen(user):
    if user is None or not getattr(user, "is_authenticated", False):
        return
    if getattr(user, "account_status", None) != UserModel.AccountStatus.ACTIVE:
        return

    now = timezone.now()
    last_seen = getattr(user, "last_seen_at", None)
    if last_seen is not None:
        if (now - last_seen).total_seconds() < TOUCH_THROTTLE_SECONDS:
            return

    UserModel.objects.filter(pk=user.pk).update(last_seen_at=now)
    user.last_seen_at = now


def clear_last_seen(user):
    if user is None or not getattr(user, "pk", None):
        return
    UserModel.objects.filter(pk=user.pk).update(last_seen_at=None)
    user.last_seen_at = None
