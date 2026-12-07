"""The advisory specialities an applicant may put themselves forward for.

**Derived from the live council roster, never written out beside it.**
`advisor.council.ADVISOR_DEFS` is the client's own list of advisors and the
`category` on each row is what the homepage rail calls that seat; an applicant
choosing a speciality is choosing one of those seats, so the dropdown they
pick from is built from the roster itself. Written twice, a category added to
the council would quietly become a speciality nobody could apply for, and a
speciality spelled differently here would produce an approved advisor whose
`InstructorProfile.headline` disagreed with the rail they appear on.

`advisor.council` already documents that a def's `category` is `None` where the
client has not confirmed one. Those seats are skipped here for the same reason
they are absent from the homepage rail: an applicant cannot be asked to choose
a speciality nobody has named.

**This is deliberately not a `choices=` list on the model.** Django writes a
field's choices into every migration that touches it, so a roster edit — which
is ordinary, and which `council.py` expects — would demand a migration of this
app that changes nothing in the database. The column is a plain `CharField` and
`serializers.AdvisorOnboardingUpdateSerializer` is what refuses a value that is
not on this list, which is also the only place it needs to be refused.

`OTHER_CATEGORY` is last and is not a council seat: somebody may bring a
speciality the roster has no row for yet, and refusing their application
because of that would be refusing the one applicant worth reading twice. They
describe it in `advisory_statement`, and an admin decides.
"""

from advisor.council import ADVISOR_DEFS

#: What an applicant picks when no council seat describes them.
OTHER_CATEGORY = "Something else"


def _roster_categories():
    """The council's confirmed specialities, in the roster's own order, once each."""
    seen = []
    for definition in ADVISOR_DEFS:
        category = definition.get("category")
        if category and category not in seen:
            seen.append(category)
    return seen


#: Every speciality an application may name. The roster's, then `OTHER_CATEGORY`.
ADVISORY_CATEGORIES = [*_roster_categories(), OTHER_CATEGORY]


def is_valid_category(value):
    """Whether `value` is a speciality this application may be submitted under."""
    return value in ADVISORY_CATEGORIES
