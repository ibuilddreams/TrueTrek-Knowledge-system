import sys

from .retention import run_daily_followups


class DailyMarketingFollowupMiddleware:
    """Run the client's follow-ups once a day on the first request.

    This codebase has no Celery worker, so the daily command is also started
    here. A failed run must not break the request that happened to trigger it.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/") and "test" not in sys.argv:
            try:
                run_daily_followups()
            except Exception:
                pass
        return self.get_response(request)
