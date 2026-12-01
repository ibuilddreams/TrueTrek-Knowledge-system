from django.db import models

from common.models import BaseModel
from courses.models import Course


class Module(BaseModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    # The short video explaining what is inside this module — the per-module
    # half of the client's READ_AND_WATCH course type (see
    # `courses.Course.DeliveryMode`). It is deliberately *not* gated on the
    # course's delivery mode: a module overview is a supplement any course may
    # carry, and tying the field to one mode would silently drop the video the
    # moment an admin changed the course type. Like the course's own intro
    # video it is paid content, so it reaches enrolled students and staff only,
    # never the public syllabus.
    overview_video_url = models.URLField(max_length=500, blank=True, default="")

    class Meta:
        ordering = ["course", "order"]

    def __str__(self):
        return self.title
