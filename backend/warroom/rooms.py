"""What a War Room *is*.

A room is a group chat hanging off one subject — a `courses.Course`, or a
`pathways.Pathway` somebody bought. There is deliberately still no `Room`
model (see `warroom.models.RoomMessage`): the room is the course or the
pathway, a fixed 1:1 with each rather than an independently created and
renamed thing, and membership is resolved live rather than stored.

What this module adds is the one place that knows a room is identified by a
*pair* — which kind of subject, and which row — so the URLs, the permission,
the serializers and the message filters can never disagree about which room a
request is for. A course and a pathway can share a primary key, so `id` alone
is not an identity here and `Room.key` is what any caller holding rooms of
both kinds (the frontend's list, a React key, a query cache key) must compare.
"""

from dataclasses import dataclass


class RoomScope:
    COURSE = "COURSE"
    PATHWAY = "PATHWAY"

    CHOICES = (COURSE, PATHWAY)

    # What the subject of a room of each kind is called, for the 404 a
    # request naming a row that isn't there gets back.
    LABELS = {COURSE: "Course", PATHWAY: "Pathway"}


@dataclass(frozen=True)
class Room:
    """One War Room: a scope plus the Course or Pathway row it hangs off."""

    scope: str
    subject: object

    @property
    def id(self):
        return self.subject.pk

    @property
    def key(self):
        """A room's identity across both kinds — `"course-12"`, `"pathway-12"`.

        Two rooms of different scopes can share an `id`, so nothing that holds
        a mixed list may key on `id` alone.
        """
        return f"{self.scope.lower()}-{self.subject.pk}"

    @property
    def title(self):
        # A Course is titled, a Pathway is named.
        return self.subject.title if self.scope == RoomScope.COURSE else self.subject.name

    @property
    def thumbnail(self):
        # A Pathway carries no artwork of its own, so its row falls back to
        # the initials avatar the list already draws for a course without a
        # thumbnail.
        return self.subject.thumbnail if self.scope == RoomScope.COURSE else None

    @property
    def message_filter(self):
        """The kwargs selecting (or creating) this room's messages.

        `RoomMessage` carries one nullable FK per scope, so every read and
        write goes through this rather than naming a column — adding a third
        kind of room then means a scope, a column and this mapping, and
        nothing else has to learn what a room is.
        """
        field = "course" if self.scope == RoomScope.COURSE else "pathway"
        return {field: self.subject}


def course_room(course):
    return Room(RoomScope.COURSE, course)


def pathway_room(pathway):
    return Room(RoomScope.PATHWAY, pathway)
