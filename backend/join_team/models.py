from django.db import models

from common.models import BaseModel


class TeamEnquiry(BaseModel):
    """Somebody putting themselves forward to teach or advise here.

    The row behind the form at the bottom of `/join-our-team` ("Join the Cool
    Nerd Teachers"), which is the recruiting page for the two kinds of adult
    who work on this platform: a **teacher**, who builds and runs courses, and
    an **advisor**, who sits one-to-one with a student. One page and one form
    for both, because a visitor arriving from a conference talk or a colleague
    does not yet know which of the two they are — the `track` is the first
    thing the form asks and the first thing a reviewer reads.

    **It is not the application, and must not grow into one.** A teacher's
    application is `teacher_onboarding.TeacherOnboarding` and an advisor's is
    `advisor_onboarding.AdvisorOnboarding`; both need an account, both collect
    documents, a verification video and a signed declaration, and both are
    judged by an admin before anybody teaches or is booked. This is the step in
    front of that: a few lines from somebody who has not signed up yet, so the
    team can answer a question, say whether the speciality is one they are
    hiring for, and point them at the right one of those two applications.
    Nothing here grants anything, and nothing here is evidence — the checking
    happens in the application that follows.

    So what is collected is what a human needs to write a useful reply, and no
    more. Two fields are worth their own note.

    **`linkedin_url` and `social_links` are the point of the form.** Where
    somebody already publishes is the only thing on an enquiry a reader can
    check against something the sender does not control, which is exactly why
    `teacher_onboarding.TeachingPlatform` requires one of a teacher later.
    Asking for it here means an enquiry can be triaged in the thirty seconds
    it takes to open a profile, instead of by a round of email asking for it.
    LinkedIn has a column of its own and is kept out of `social_links`; see
    `social.py` for why.

    **`feedback` is deliberately one open box.** It is the thing a form of
    dropdowns cannot collect: why they want to teach here, what they would
    want to build, a question about the programme, or a note about the site
    itself. Optional, like `partnerships.LicensingBriefingRequest.notes`,
    because an enquiry with nothing in it is still a lead and refusing it over
    a blank textarea would lose somebody who meant to write back later.

    Like that model, the enquiry is **recorded and announced to the admins**
    (`services.record_team_enquiry`) rather than mailed from the visitor's own
    client, and `status` is the whole of the workflow: these are answered by a
    person writing an email, and a CRM nobody asked for would be a queue
    nobody works.
    """

    class Track(models.TextChoices):
        TEACHER = "TEACHER", "Teacher"
        ADVISOR = "ADVISOR", "Advisor"

    class EnquiryStatus(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        CLOSED = "CLOSED", "Closed"

    #: Which of the two jobs they are asking about. Required, with no "not
    #: sure" option: the page describes both side by side before the form, the
    #: two lead to different applications, and a reviewer who cannot tell which
    #: one an enquiry is about cannot reply to it.
    track = models.CharField(
        max_length=20, choices=Track.choices, default=Track.TEACHER
    )

    name = models.CharField(max_length=200)
    email = models.EmailField()

    # What they teach, or the speciality they would advise on. Free text
    # rather than a list, for the reason `advisor_onboarding.categories`
    # documents in reverse: the application picks from the council's own
    # seats, while an enquiry is from somebody who has not seen that list and
    # may be bringing a subject the catalog has no row for yet.
    focus = models.CharField(max_length=200, blank=True)
    # "Atlanta, GA", "London". Prose, not a country code: this is a sentence
    # in an email to a stranger, and the structured country/state question is
    # asked by the application. **It is not a timezone** — every time on this
    # platform is written on the programme's one clock (`common.dates`).
    location = models.CharField(max_length=200, blank=True)
    years_of_experience = models.PositiveSmallIntegerField(null=True, blank=True)

    linkedin_url = models.URLField(max_length=500, blank=True)
    #: `[{"platform": "INSTAGRAM", "url": "https://..."}]`. A plain list for
    #: the same reason `teacher_onboarding.TeacherOnboarding.expertise` is one:
    #: nothing queries into it, it is read whole or not at all, and the shape
    #: is enforced by `serializers.SocialLinkSerializer` on the way in.
    social_links = models.JSONField(default=list, blank=True)

    feedback = models.TextField(blank=True)

    status = models.CharField(
        max_length=20, choices=EnquiryStatus.choices, default=EnquiryStatus.NEW
    )

    class Meta:
        verbose_name = "team enquiry"
        verbose_name_plural = "team enquiries"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["track", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_track_display()})"

    @property
    def has_links(self):
        """Whether there is anything on this enquiry a reader can open.

        What makes one triageable in thirty seconds rather than by a round of
        email — see the class docstring.
        """
        return bool(self.linkedin_url or self.social_links)
