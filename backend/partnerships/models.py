from django.db import models

from common.models import BaseModel


class LicensingBriefingRequest(BaseModel):
    """A school asking to be walked through an institutional licence.

    The row behind the form at the bottom of `/partnerships` ("For schools").

    **It exists because the form used to open the visitor's own mail client.**
    There was no endpoint to send an enquiry to, and a form that silently
    discarded one would have been worse than a form that did nothing — so
    `mailto:` was the honest option at the time. It is still the wrong thing
    on a page an athletic director reaches from a phone or a locked-down
    school laptop: a browser with no mail client configured opens nothing at
    all, a webmail user is thrown out of the site into a compose window, and
    in every case the person is handed the job of pressing send on their own
    lead. Nobody at Cool Nerdz ever finds out whether they did.

    So the request is **recorded here and announced to the admins**
    (`services.record_briefing_request`), and the page says it was received.
    There is deliberately **no reply-tracking workflow** beyond `status`:
    these are answered by a person writing an email, and a CRM nobody asked
    for would be a queue nobody works.

    `estimate_summary` is the sentence the estimator was showing when the
    request was sent — the level, the per-student rate after any volume
    discount, the student body and the annual figure. It is stored as prose
    rather than as four columns because it is **a record of what that visitor
    was quoted on screen**, not a price we are holding them to: the rates live
    in `frontend/src/data/schoolLicensing.js` and change when the offer does,
    and a stored figure re-rendered against a newer table would misstate what
    was actually seen.
    """

    class RequestStatus(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        CLOSED = "CLOSED", "Closed"

    name = models.CharField(max_length=200)
    # "Athletic director", "Principal". Free text and optional, because the
    # title that matters differs by school and a list would refuse the next
    # one.
    role = models.CharField(max_length=200, blank=True)
    school = models.CharField(max_length=200)
    email = models.EmailField()
    # How many students they are asking about. Nullable because the form
    # offers a dropdown of bands and "I'm not sure yet" is a real answer from
    # somebody at the start of a procurement conversation.
    student_count = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    estimate_summary = models.CharField(max_length=500, blank=True)
    status = models.CharField(
        max_length=20, choices=RequestStatus.choices, default=RequestStatus.NEW
    )

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["status", "-created_at"])]

    def __str__(self):
        return f"{self.school} ({self.name})"
