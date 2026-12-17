"""Give each instructor a headline that names a different pathway.

The homepage's expert strip (`frontend/.../home/ExpertCard.jsx`) prints
`InstructorProfile.headline` under every face, and on a seeded environment all
nine read "Teaches The Entrepreneur Pathway and The Coaching Pathway" — the
same sentence eight times over. That is not a rendering bug. `seeddata` deals
teachers to courses by list index while `COURSE_DEFS` runs pathway block by
pathway block, so every teacher ends up holding the *same* near-identical slice
of all nine pathways (6 Entrepreneur, 6 Coaching, 4 Cool Nerds, then a tail of
two or three each). Ranking that by course count is a tie broken the same way
for everybody, and the two largest blocks win every time.

This command is the one step that fixes it, run on its own against a database
that is already seeded — the shape `syncadvisors` and `openadvisorcalendars`
already set, and the reason it is a command rather than an edit to `seeddata`:
a full reseed is a much larger thing to run for one column, and a deployed
server holding real students should not be reseeded to restyle nine sentences.

It reads the pathways each teacher **actually** instructs, out of the database
rather than out of the seed defs, so it is equally correct on a catalog an
admin has since edited by hand. Every pathway it names is one that teacher
genuinely teaches; all it changes is which of them is called first, since with
the counts this flat that was always arbitrary.

Safe to re-run, and safe against real data:

* It only ever rewrites a headline that still looks generated (`Teaches …`) or
  is empty. A teacher who wrote their own in the portal keeps it, as does an
  advisory council member, whose headline reads "Cool Nerdz advisor · Money"
  (`_advisor_roster`) and so never matches. `--force` overrides that, which is
  the only way to overwrite somebody's own words and is why it is not default.
* It touches nothing but `headline` and `skills`. Bios, portraits and every
  other profile field are left exactly as they are.
* It names only PUBLISHED, non-custom pathways (`pathways.services`'
  `catalog_pathways` rule), so a student's own bundle and a draft one can never
  reach a public card.
* A teacher whose courses sit in no pathway at all — the Cool Nerds academy
  block names none — is skipped rather than given an empty sentence.

**A later `seeddata` run undoes it.** `_seed_instructor_profiles` refreshes the
headline and bio on every run by design (they are generated demo copy with no
marker to tell an edit from a seed), so re-run this afterwards. That is the one
cost of keeping the fix out of the seed command.

    python manage.py spreadheadlines --dry-run   # show what would change
    python manage.py spreadheadlines
"""

from collections import Counter

from django.core.management.base import BaseCommand
from django.db import transaction

from common.models import Status
from courses.models import CourseInstructor
from instructors.models import InstructorProfile
from pathways.models import PathwayCourse

# What a generated headline starts with (`seeddata.build_instructor_profile`).
# A headline that does not begin this way was written by a person, or by the
# advisor roster, and is left alone unless --force says otherwise.
SEEDED_HEADLINE_PREFIX = "Teaches "

# How many pathways a profile's `skills` list carries. Three is what the seed
# wrote and what the instructor page's chip row is laid out for.
SKILLS_LIMIT = 3


def pathways_by_instructor():
    """{user id: Counter of pathway name} over the catalog, read from the database.

    One pass over `PathwayCourse` joined to `CourseInstructor` rather than a
    query per teacher: there are three hundred courses and this is a report, so
    the row count is small and the round trips are what would hurt.
    """
    rows = (
        PathwayCourse.objects.filter(
            pathway__is_custom=False,
            pathway__status=Status.PUBLISHED,
        )
        .values_list("course_id", "pathway__name")
    )
    names_by_course = {}
    for course_id, name in rows:
        names_by_course.setdefault(course_id, []).append(name)

    taught = CourseInstructor.objects.filter(
        course_id__in=names_by_course.keys()
    ).values_list("instructor_id", "course_id")

    counted = {}
    for instructor_id, course_id in taught:
        counter = counted.setdefault(instructor_id, Counter())
        for name in names_by_course[course_id]:
            counter[name] += 1
    return counted


def _rotated(ordered, index):
    """`ordered` turned so that instructor `index` starts at a different place.

    The list is each teacher's own pathways, most-taught first. Rotating it is
    what breaks the tie differently for each of them; `choose_pair` then has
    first refusal on a lead nobody has taken.
    """
    if not ordered:
        return []
    offset = index % len(ordered)
    return ordered[offset:] + ordered[:offset]


def choose_pair(ordered, index, used_leads, used_seconds):
    """The two pathways this instructor's headline names, and the skills list.

    The rotation alone gives every instructor a different lead *when they all
    teach the same number of pathways*, which is true of a seeded catalog and
    need not be true of an edited one. So the rotation is a preference order
    rather than an answer: the first candidate nobody has taken wins, and when
    every one of them is taken the rotation's own first choice stands — a
    repeat is better than refusing to name a pathway the person teaches.

    The second is picked the same way from what is left, so two cards differ in
    both halves rather than merely in the first.
    """
    rotated = _rotated(ordered, index)
    if not rotated:
        return None, None, []

    lead = next((name for name in rotated if name not in used_leads), rotated[0])
    rest = [name for name in rotated if name != lead]
    second = next((name for name in rest if name not in used_seconds), rest[0] if rest else None)

    skills = [name for name in (lead, second) if name]
    for name in rotated:
        if len(skills) >= SKILLS_LIMIT:
            break
        if name not in skills:
            skills.append(name)
    return lead, second, skills


def build_headline(lead, second):
    if lead and second:
        return f"Teaches {lead} and {second}"
    if lead:
        return f"Teaches {lead}"
    return ""


def is_rewritable(headline):
    """True when this headline is one of ours rather than one somebody wrote."""
    return not headline.strip() or headline.startswith(SEEDED_HEADLINE_PREFIX)


class Command(BaseCommand):
    help = "Give each instructor a headline naming a different pathway they teach."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print what would change and write nothing.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help=(
                "Also overwrite a headline somebody wrote themselves. Off by "
                "default: a teacher's own words are not ours to replace."
            ),
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        force = options["force"]
        # Honoured so `call_command(..., verbosity=0)` is actually quiet: the
        # per-row lines are a report, and a caller that asked for silence is
        # usually a test or a deploy script.
        loud = options["verbosity"] >= 1

        def say(message, style=None):
            if loud:
                self.stdout.write(style(message) if style else message)

        counted = pathways_by_instructor()
        if not counted:
            say(
                "No instructor teaches a course in a published catalog pathway — "
                "nothing to write. Seed the catalog first.",
                self.style.WARNING,
            )
            return

        # Sorted by email so the index behind the rotation is stable from one
        # run to the next, which is what makes this idempotent. It is also the
        # order `seeddata._seed_instructor_profiles` walks.
        profiles = {
            profile.user_id: profile
            for profile in InstructorProfile.objects.filter(
                user_id__in=counted.keys()
            ).select_related("user")
        }
        ordered_ids = sorted(
            counted.keys(),
            key=lambda user_id: (
                getattr(getattr(profiles.get(user_id), "user", None), "email", "") or "",
                user_id,
            ),
        )

        used_leads, used_seconds = set(), set()
        changed, skipped, protected = 0, 0, 0

        with transaction.atomic():
            for index, user_id in enumerate(ordered_ids):
                ranked = [name for name, _ in counted[user_id].most_common()]
                lead, second, skills = choose_pair(ranked, index, used_leads, used_seconds)
                if not lead:
                    skipped += 1
                    continue
                used_leads.add(lead)
                if second:
                    used_seconds.add(second)

                headline = build_headline(lead, second)
                profile = profiles.get(user_id)
                if profile is None:
                    # A teacher with courses but no InstructorProfile row yet:
                    # `_seed_instructor_profiles` creates one, and so do we,
                    # rather than silently leaving them off the strip.
                    profile = InstructorProfile(user_id=user_id)

                current = profile.headline or ""
                if not force and not is_rewritable(current):
                    protected += 1
                    say(
                        f"  kept    {self._name(profile, user_id)}: {current!r} "
                        f"(written by hand — pass --force to replace)"
                    )
                    continue

                if current == headline and list(profile.skills or []) == skills:
                    skipped += 1
                    continue

                say(
                    f"  {'would set' if dry_run else 'set'} "
                    f"{self._name(profile, user_id)}: {headline}"
                )
                if not dry_run:
                    profile.headline = headline[
                        : InstructorProfile._meta.get_field("headline").max_length
                    ]
                    profile.skills = skills
                    profile.save()
                changed += 1

            if dry_run:
                transaction.set_rollback(True)

        summary = (
            f"{changed} headline(s) {'would change' if dry_run else 'updated'}, "
            f"{skipped} already correct or unpathwayed, "
            f"{protected} left as somebody's own words."
        )
        say(
            f"Dry run — nothing written. {summary}" if dry_run else summary,
            self.style.WARNING if dry_run else self.style.SUCCESS,
        )

    def _name(self, profile, user_id):
        user = getattr(profile, "user", None)
        return getattr(user, "name", None) or getattr(user, "email", None) or f"user {user_id}"
