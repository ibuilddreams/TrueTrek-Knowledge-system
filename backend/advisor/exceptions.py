class AdvisorMeetingError(Exception):
    """Base for errors whose message is safe to show a student or advisor."""


class MeetingAccessDeniedError(AdvisorMeetingError):
    """The user is neither the student nor the advisor on this meeting."""


class MeetingNotBookableError(AdvisorMeetingError):
    """The slot cannot be booked — outside the advisor's stated availability,
    already taken, in the past, or too soon."""


class MeetingTransitionError(AdvisorMeetingError):
    """The meeting is not in a state where this action makes sense — confirming
    one already cancelled, declining one already declined, and so on."""


class MeetingNotJoinableError(AdvisorMeetingError):
    """The room isn't open — too early, already over, never confirmed, or
    cancelled."""


class AdvisorVideoNotConfiguredError(AdvisorMeetingError):
    """No Agora App ID / App Certificate is set on this environment.

    The same RTC product and the same two settings `class_sessions` uses — a
    server that can run live classes can run advisor meetings, and one that
    cannot run either says so the same way. A configuration fault rather than
    a user one, so the message the view shows is generic and the detail goes
    to the server log.
    """
