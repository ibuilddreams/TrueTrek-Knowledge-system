from rest_framework_simplejwt.authentication import JWTAuthentication

from .presence import touch_last_seen


class LastSeenJWTAuthentication(JWTAuthentication):
    """Stock JWT auth, plus a throttled `last_seen_at` bump for the green/gray
    messaging dot. DRF authenticates per request (not Django's session
    middleware), so presence has to live here rather than in MIDDLEWARE.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, validated_token = result
        touch_last_seen(user)
        return user, validated_token
