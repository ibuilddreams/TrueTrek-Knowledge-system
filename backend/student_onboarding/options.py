"""The two lists a student application's form is built from, both derived from
live data rather than written out beside it.

`advisor_onboarding.categories` makes the argument for the first of these and
it holds here for the same reason: a list the applicant picks from and a list
the rest of the product is built on have to be one list, or a change to the
catalog quietly becomes a change nobody can apply under.

**Neither is a `choices=` list on the model.** Django writes a field's choices
into every migration that touches it, so a published pathway renamed — which
is ordinary, and which the admin portal does — would demand a migration of
this app that changes nothing in the database. The columns are a plain
`CharField` and a plain integer, and `serializers.StudentOnboardingUpdateSerializer`
is what refuses a value that is not on these lists, which is also the only
place it needs to be refused.
"""

from common.models import Status
from courses.grades import FILTER_GRADES, grade_name

#: What an applicant picks when no pathway is the reason they are applying.
#:
#: Last, and deliberately an honest answer rather than a filler: a ten-year-old
#: applying to the Cool Nerds academy has no view on which of nine pathways
#: they want, and an application that forced one would be collecting a guess
#: and then recommending against it. The questionnaire
#: (`onboarding.OnboardingProgress`) is what actually picks a pathway, and it
#: runs *after* approval.
UNDECIDED_INTEREST = "I'm not sure yet — help me choose"


def interest_options():
    """The published pathways an applicant may name as what they are here for.

    Read live from the catalog (`pathways.services.catalog_pathways`, which is
    the single place students' own `is_custom` bundles are filtered out) so a
    pathway the client publishes becomes applicable without a frontend
    release, and so a name shown here is a name the catalog really uses.

    Only PUBLISHED pathways: a draft is not something a visitor can be told
    about, and offering one would advertise a bundle nobody can reach.
    """
    from pathways.services import catalog_pathways

    names = list(
        catalog_pathways()
        .filter(status=Status.PUBLISHED)
        .order_by("name")
        .values_list("name", flat=True)
    )
    return [*names, UNDECIDED_INTEREST]


def is_valid_interest(value):
    """Whether `value` is something this application may be submitted under."""
    return value in interest_options()


def grade_options():
    """Every grade level an applicant may say they are at.

    **The catalog's own axis**, straight from `courses.grades` — Grade 1 to 12
    and then Undergraduate, Graduate School and Adult, the three post-school
    stages the Cool Nerds academy really publishes for. Taken from
    `FILTER_GRADES` and labelled by `grade_name` rather than listed here, so a
    student's answer and a course's `grade_min`/`grade_max` are the same
    integers: a reviewer reading "Grade 7" and the curriculum filter offering
    "Grade 7" mean the same thing, and nothing has to be translated between
    them later.
    """
    return [{"value": grade, "label": grade_name(grade)} for grade in FILTER_GRADES]


#: The set membership is checked against, so a payload is judged without
#: rebuilding the labels.
VALID_GRADES = set(FILTER_GRADES)


def is_valid_grade(value):
    """Whether `value` is a grade level this application may name."""
    return value in VALID_GRADES
