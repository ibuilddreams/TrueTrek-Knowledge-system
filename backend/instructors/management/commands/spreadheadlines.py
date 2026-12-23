"""Give each instructor a different speciality: headline, skill chips and bio.

The homepage's expert strip (`frontend/.../home/ExpertCard.jsx`) prints
`InstructorProfile.headline` under every face, and on a seeded environment all
nine read "Teaches The Entrepreneur Pathway and The Coaching Pathway" — the
same sentence eight times over. That is not a rendering bug. `seeddata` deals
teachers to courses by list index while `COURSE_DEFS` runs pathway block by
pathway block, so every teacher ends up holding the *same* near-identical slice
of all nine pathways (6 Entrepreneur, 6 Coaching, 4 Cool Nerds, then a tail of
two or three each). Ranking that by course count is a tie broken the same way
for everybody, and the two largest blocks win every time.

**The bio has the same problem and shows it far more loudly.** The instructor's
own page (`frontend/.../instructors/InstructorAbout.jsx`) prints
`UserProfile.bio` directly under the "Skills I teach" chips, and every seeded
bio opens by naming The Entrepreneur Pathway, The Coaching Pathway and The Cool
Nerds Pathway — on all nine profiles, whoever they are. So a visitor comparing
two teachers reads one paragraph twice, *and* reads it contradicting the chips
immediately above it, which this command had already made distinct. The seeded
sentence is wrong twice over besides: its course count is whatever the catalog
held on the day it was written (37, against 81 today) and it spells the brand
"Cool Nerds", which is the Cool Nerds *Pathway*'s name rather than the
product's — the site says Cool Nerdz everywhere else.

So the bio is written here too, from the same three pathways the chips carry
and the teacher's real published course count. One command and one pass,
because a second command computing the same ranking a second time is exactly
how a page ends up naming one set of pathways in its chips and another in its
prose.

This command is the one step that fixes it, run on its own against a database
that is already seeded — the shape `syncadvisors` and `openadvisorcalendars`
already set, and the reason it is a command rather than an edit to `seeddata`:
a full reseed is a much larger thing to run for one column, and a deployed
server holding real students should not be reseeded to restyle nine sentences.

It reads the pathways each teacher **actually** instructs, out of the database
rather than out of the seed defs, so it is equally correct on a catalog an
admin has since edited by hand. Every subject it names is one that teacher
genuinely teaches; all it changes is which of them is called first, since with
the counts this flat that was always arbitrary.

It also **shortens** the line. "Teaches The Entrepreneur Pathway and The
Coaching Pathway" is 57 characters that wrap onto a second line and say the
word "Pathway" twice before reaching the subject a visitor is scanning for, so
a card reads "Entrepreneurship · Coaching" instead (`PATHWAY_LABELS`). The full
pathway names are still written to `skills`, which is what the chips on the
instructor's own page show — the short form is for the card, not a decision
that the long names were wrong everywhere.

Safe to re-run, and safe against real data:

* It only ever rewrites a headline that is empty, that the seed wrote
  (`Teaches …`), or that this command wrote on an earlier run. A teacher who
  wrote their own in the portal keeps it, as does an advisory council member,
  whose headline reads "Cool Nerdz advisor · Money" (`_advisor_roster`).
  `--force` overrides that, which is the only way to overwrite somebody's own
  words and is why it is not the default. See `is_rewritable`.
* **A bio is protected the same way and judged separately** — a teacher who
  wrote their own paragraph still gets a generated headline, and the other way
  round. A bio has no "Teaches " prefix to recognise it by, so what counts as
  ours is its *opening paragraph* matching one of the shapes the seed wrote or
  one of the shapes written below, substitutions and all (`bio_is_rewritable`).
  Anything a person typed fails every one of them and is kept.
* It touches `headline`, `skills` and `bio`. Portraits, links, the intro video
  and every other profile field are left exactly as they are.
* It names only PUBLISHED, non-custom pathways (`pathways.services`'
  `catalog_pathways` rule), so a student's own bundle and a draft one can never
  reach a public card.
* A teacher whose courses sit in no pathway at all — the Cool Nerds academy
  block names none — is skipped rather than given an empty sentence.

**A later `seeddata` run undoes it.** `_seed_instructor_profiles` refreshes the
headline and bio on every run by design (they are generated demo copy with no
marker to tell an edit from a seed), so re-run this afterwards. That is the one
cost of keeping the fix out of the seed command.

    python manage.py spreadheadlines --dry-run    # show what would change
    python manage.py spreadheadlines
    python manage.py spreadheadlines --skip-bios  # headline and chips only
"""

import re
from collections import Counter

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Count

from common.models import Status
from courses.models import CourseInstructor
from instructors.models import InstructorProfile
from pathways.models import Pathway, PathwayCourse
from users.models import UserProfile

UserModel = get_user_model()

# How the product spells itself. The seeded bios say "Cool Nerds", which is
# the Cool Nerds *Pathway*'s name rather than the brand's — the frontend says
# "Cool Nerdz" in 166 places against 10. Pathway names are quoted verbatim
# wherever they appear and keep their own spelling.
PLATFORM_NAME = "Cool Nerdz"

# What `seeddata.build_instructor_profile` writes. A headline beginning this
# way is one of ours and may be replaced; one that does not was written by a
# person, or by the advisor roster ("Cool Nerdz advisor · Legal").
SEEDED_HEADLINE_PREFIX = "Teaches "

# What separates the two specialities in a headline we write.
LABEL_SEPARATOR = " · "

# How many pathways a profile's `skills` list carries. Three is what the seed
# wrote and what the instructor page's chip row is laid out for.
SKILLS_LIMIT = 3

# The short name each pathway goes by on a card.
#
# A pathway's own name is written to sit at the top of its sales page, where
# "The Athlete Life Skills & Transition Pathway" is right. Two of them in one
# sentence is 57 characters that wrap onto a second line, repeat the word
# "Pathway" twice, and bury the only part a visitor is scanning for — what this
# person actually teaches. So the card gets the subject and the pathway page
# keeps its title; `skills` below still carries the full names, which is what
# the chips on the instructor's own page read.
#
# Each label is the discipline from that pathway's own `summary`, kept to a
# couple of words so two of them fit on one line under a name.
PATHWAY_LABELS = {
    "The AI Fluency & Future-Proof Digital Skills Pathway": "AI fluency",
    "The Athlete CEO Pathway": "Athlete business",
    "The Athlete Life Skills & Transition Pathway": "Life skills",
    "The Athletic Recruiting, NIL & Agent Literacy Pathway": "Recruiting & NIL",
    "The Branding & Marketing Pathway": "Branding",
    "The Coaches' Talent Development & Long-Term Athlete Growth Pathway": (
        "Talent development"
    ),
    "The Coaching Pathway": "Coaching",
    "The College Preparatory Pathway": "College prep",
    "The Cool Nerds Pathway": "Study skills",
    "The Emotional Intelligence Pathway": "Emotional intelligence",
    "The Entrepreneur Pathway": "Entrepreneurship",
    "The Financial Literacy, Taxes & Wealth Protection Pathway": "Money skills",
    "The Gaming, Game Design & Interactive Media Pathway": "Game design",
    "The High School & Secondary School Preparatory Pathway": "High school prep",
    "The Mental Toughness Pathway": "Mental performance",
    "The Parent Pathway": "Parents & families",
    "The Post-Sport Career & Identity Transition Pathway": "Life after sport",
    "The Recruiting Readiness Pathway": "Recruiting",
}


def short_label(pathway_name):
    """The couple of words a pathway goes by on a card.

    A pathway the client adds later is not in `PATHWAY_LABELS`, and a headline
    is not worth failing over, so the fallback strips the decoration its name
    shares with every other one ("The … Pathway") and uses what is left. That
    is a worse label than a written one — add the row above when you meet it.
    """
    name = (pathway_name or "").strip()
    if name in PATHWAY_LABELS:
        return PATHWAY_LABELS[name]
    return name.removeprefix("The ").removesuffix(" Pathway").strip() or name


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
    """The line under a name on a card: "Entrepreneurship · Coaching".

    Two subjects rather than one, because a single word says less than it
    could in a space that fits two, and rather than three, because the third
    is where a specialism stops reading as one. The remaining pathways are
    still carried in `skills`, which is what the instructor's own page shows.
    """
    labels = [short_label(name) for name in (lead, second) if name]
    return LABEL_SEPARATOR.join(labels)


def is_rewritable(headline, known_labels):
    """True when this headline is one of ours rather than one somebody wrote.

    Three things count as ours, and the third is what keeps this command
    re-runnable: a blank headline, one the seed wrote ("Teaches …"), and one
    *this* command wrote on an earlier run. That last shape has no prefix to
    recognise it by — it is only subject names — so it is identified by being
    made entirely of labels the live catalog yields. Without it the first run
    would write a headline the second run then mistook for a teacher's own
    words and refused to touch, and the `--force` flag would be the only way
    to ever correct one.

    A teacher's own line is safe from that: it would have to consist of
    nothing but pathway labels separated by " · " to be mistaken for ours.
    """
    text = headline.strip()
    if not text or text.startswith(SEEDED_HEADLINE_PREFIX):
        return True
    segments = [segment.strip() for segment in text.split(LABEL_SEPARATOR)]
    return bool(segments) and all(segment in known_labels for segment in segments)


def known_label_set(counted):
    """Every label a headline of ours could be made of, from three sources.

    The *live* catalog is the obvious one, and on its own it is not enough:
    the catalog moves under a headline this command already wrote. The client
    archived The Recruiting Readiness Pathway after a run had put "Recruiting"
    on two cards, and because no live pathway yields that label any more,
    `is_rewritable` read both as somebody's own words and refused to correct
    them — leaving two teachers advertising an archived pathway for ever,
    exactly the state `--force` exists to avoid having to reach for.

    So an archived or draft pathway counts (`is_custom=False`, which is the
    one thing excluded, because a student's own bundle never reached a card
    in the first place), and so does every label in `PATHWAY_LABELS`, which
    covers a pathway deleted outright and leaves no live row to read.

    A teacher's own line is still safe: it would have to consist of nothing
    but pathway labels separated by " · " to be mistaken for ours.
    """
    labels = {short_label(name) for counter in counted.values() for name in counter}
    labels.update(
        short_label(name)
        for name in Pathway.objects.filter(is_custom=False).values_list(
            "name", flat=True
        )
    )
    labels.update(PATHWAY_LABELS.values())
    return labels


# --------------------------------------------------------------------------
# The bio
#
# Three paragraphs under "Hi, I'm …" on the instructor's own page: who they
# teach for, how their courses are built, and where to start. Only the first
# names pathways, and it names the same three the chips above it carry.
# --------------------------------------------------------------------------

# Written as a pair — the paragraph and the pattern that recognises it again —
# because the pattern is the *only* thing standing between this command and a
# teacher's own words. `test_every_bio_it_writes_is_one_it_will_rewrite` runs
# every template through `bio_is_rewritable`, so the two cannot drift apart
# unnoticed: edit the prose and the test fails until the pattern follows.
#
# There are three rather than one so that nine profiles do not open with nine
# copies of one sentence — the duplication this command exists to undo. Which
# one an instructor gets is their position in the same rotation that picks
# their lead pathway, so it is stable across runs.
#
# `{pathways}` is the three pathways in full ("The X Pathway, The Y Pathway and
# The Z Pathway") and `{lead}` the first of them; `{courses}` ("81 courses")
# and `{how_many}` ("three pathways") are already pluralised.
#
# Each list is introduced with a colon rather than run into the sentence,
# because the client's own pathway names contain commas — "The Athletic
# Recruiting, NIL & Agent Literacy Pathway", "The Financial Literacy, Taxes &
# Wealth Protection Pathway" — and three of those joined by more commas is a
# sentence a reader has to parse twice to see where one name ends.
#
# The prose is careful about what it claims: a teacher's published courses are
# not all inside those three pathways (the Cool Nerds academy block sits in
# none at all), so each template says *mainly* or *most of* rather than
# asserting that they are.
BIO_TEMPLATES = (
    {
        "text": (
            "I'm {first}, an instructor at {platform}. Most of the {courses} "
            "I teach here sit in {how_many}: {pathways}."
            "\n\n"
            "Every course I lead is built the same way: short lessons you can "
            "finish in one sitting, an assignment that asks you to use what "
            "you have just read, and a quiz that tells you whether it landed."
            "\n\n"
            "If you're deciding where to start, {lead} is the one I'd point "
            "you at first."
        ),
        "opening": re.compile(
            r"^I'm .+, an instructor at Cool Nerdz\. Most of the \d+ courses? "
            r"I teach here sit in \w+ pathways?: .+\.$"
        ),
    },
    {
        "text": (
            "Hi, I'm {first}. I teach {courses} at {platform}, and the work "
            "I'm known for runs through {how_many}: {pathways}."
            "\n\n"
            "You'll find a steady rhythm in them: read, practise, then check "
            "yourself against a quiz before moving on. Nothing takes longer "
            "than it needs to."
            "\n\n"
            "{lead} is where most of my students begin."
        ),
        "opening": re.compile(
            r"^Hi, I'm .+\. I teach \d+ courses? at Cool Nerdz, and the work "
            r"I'm known for runs through \w+ pathways?: .+\.$"
        ),
    },
    {
        "text": (
            "Hello — {first} here. Across the {courses} I teach at {platform} "
            "I work mainly in {how_many}: {pathways}."
            "\n\n"
            "I teach the way I'd want to be taught: clear modules, worked "
            "examples, and practice that looks like the real thing rather "
            "than a test of memory."
            "\n\n"
            "Bring your questions, work at your own pace, and start with "
            "{lead} if you'd like a route in."
        ),
        "opening": re.compile(
            r"^Hello — .+ here\. Across the \d+ courses? I teach at Cool "
            r"Nerdz I work mainly in \w+ pathways?: .+\.$"
        ),
    },
)

# The three openings `seeddata.build_instructor_profile` wrote, which is what
# every profile on a seeded environment still carries. The brand is matched
# either way round ("Cool Nerds" is what the seed wrote, "Cool Nerdz" what it
# should have), so a database seeded under either spelling is recognised.
SEEDED_BIO_OPENINGS = (
    re.compile(
        r"^I'm .+, an instructor at Cool Nerd[sz]\. I teach \d+ courses? "
        r"spanning .+$"
    ),
    re.compile(
        r"^I'm .+ and I love helping learners succeed\. My \d+ courses? on "
        r"Cool Nerd[sz] cover .+$"
    ),
    re.compile(
        r"^Hello, I'm .+\. At Cool Nerd[sz] I guide learners through \d+ "
        r"courses? in .+$"
    ),
)


def _list_sentence(names):
    """["a", "b", "c"] -> "a, b and c" — how the names read in a sentence."""
    names = [name for name in names if name]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} and {names[-1]}"


def _courses_phrase(count):
    """"81 courses", and "1 course" rather than "1 courses"."""
    return f"{count} course" if count == 1 else f"{count} courses"


# Spelt out, because a sentence opens better on "three pathways" than on "3
# pathways". It only ever has to reach `SKILLS_LIMIT`, so there is no case for
# pulling in a number-to-words dependency; the digits are the fallback if that
# limit is ever raised past this list.
_COUNT_WORDS = ("", "one", "two", "three", "four", "five", "six")


def _pathways_phrase(count):
    """"three pathways", and "one pathway" rather than "one pathways"."""
    word = _COUNT_WORDS[count] if count < len(_COUNT_WORDS) else str(count)
    return f"{word} pathway" if count == 1 else f"{word} pathways"


def first_name_of(user):
    """What the bio calls them.

    `first_name` when it is set, otherwise the first word of `name` — the two
    spellings of a name this codebase carries (`InstructorFeedbackSerializer`
    reads them the same way round). A teacher with neither is addressed by
    their full name, and one with nothing at all gets no bio rather than a
    paragraph opening "I'm ,".
    """
    first = (getattr(user, "first_name", "") or "").strip()
    if first:
        return first
    full = (getattr(user, "name", "") or "").strip()
    return full.split()[0] if full else ""


def build_bio(first, pathways, course_count, index):
    """The three paragraphs, naming this instructor's own pathways.

    Returns "" when there is no name to write it under or no pathway to name,
    which the caller reads as "leave this bio alone" — a generated paragraph
    with a blank where a subject should be is worse than the seeded one it
    would replace.
    """
    named = list(pathways)[:SKILLS_LIMIT]
    if not first or not named:
        return ""
    template = BIO_TEMPLATES[index % len(BIO_TEMPLATES)]
    return template["text"].format(
        first=first,
        platform=PLATFORM_NAME,
        pathways=_list_sentence(named),
        how_many=_pathways_phrase(len(named)),
        lead=named[0],
        courses=_courses_phrase(course_count),
    )


def bio_is_rewritable(bio):
    """True when this bio is generated copy rather than somebody's own words.

    Judged on the **first paragraph only**, because that is the one this
    command writes to a template; the two below it are prose that a teacher
    may well have replaced while leaving the opening alone, and replacing a
    paragraph somebody wrote is the mistake worth being careful about here.
    An empty bio is ours to fill.
    """
    text = (bio or "").strip()
    if not text:
        return True
    opening = text.split("\n\n")[0].strip()
    patterns = SEEDED_BIO_OPENINGS + tuple(
        template["opening"] for template in BIO_TEMPLATES
    )
    return any(pattern.match(opening) for pattern in patterns)


def published_course_counts(instructor_ids):
    """{user id: how many published courses they are listed as teaching}.

    The figure the instructor's own page prints beside their name
    (`instructors.services.instructor_stats_for`), counted the same way —
    published only, distinct courses — so the bio cannot say 37 under a
    heading that says 81. `order_by()` clears the model's default ordering,
    which would otherwise join the GROUP BY and split a teacher across rows.
    """
    if not instructor_ids:
        return {}
    return dict(
        CourseInstructor.objects.filter(
            instructor_id__in=instructor_ids, course__status=Status.PUBLISHED
        )
        .order_by()
        .values("instructor_id")
        .annotate(total=Count("course_id", distinct=True))
        .values_list("instructor_id", "total")
    )


class Command(BaseCommand):
    help = (
        "Give each instructor a different speciality: a short headline, the "
        "skill chips on their page, and a bio naming the pathways they teach."
    )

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
                "Also overwrite a headline or bio somebody wrote themselves. "
                "Off by default: a teacher's own words are not ours to replace."
            ),
        )
        parser.add_argument(
            "--skip-bios",
            action="store_true",
            help=(
                "Write only the headline and the skill chips, as this command "
                "did before bios were part of it."
            ),
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        force = options["force"]
        skip_bios = options["skip_bios"]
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

        profiles = {
            profile.user_id: profile
            for profile in InstructorProfile.objects.filter(
                user_id__in=counted.keys()
            ).select_related("user")
        }
        # Read off the user rather than off `profile.user`, which is None for
        # a teacher who has no `InstructorProfile` row yet — that one would
        # otherwise sort to the front of the rotation on an empty string.
        users_by_id = {
            user.pk: user for user in UserModel.objects.filter(pk__in=counted.keys())
        }
        bio_profiles = {
            profile.user_id: profile
            for profile in UserProfile.objects.filter(user_id__in=counted.keys())
        }
        course_counts = published_course_counts(list(counted.keys()))

        # Sorted by email so the index behind the rotation is stable from one
        # run to the next, which is what makes this idempotent. It is also the
        # order `seeddata._seed_instructor_profiles` walks.
        ordered_ids = sorted(
            counted.keys(),
            key=lambda user_id: (
                getattr(users_by_id.get(user_id), "email", "") or "",
                user_id,
            ),
        )

        known_labels = known_label_set(counted)

        used_leads, used_seconds = set(), set()
        changed, skipped, protected = 0, 0, 0
        bios_changed, bios_skipped, bios_protected = 0, 0, 0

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

                user = users_by_id.get(user_id)
                who = self._name(user, user_id)
                headline = build_headline(lead, second)
                profile = profiles.get(user_id)
                if profile is None:
                    # A teacher with courses but no InstructorProfile row yet:
                    # `_seed_instructor_profiles` creates one, and so do we,
                    # rather than silently leaving them off the strip.
                    profile = InstructorProfile(user_id=user_id)

                current = profile.headline or ""
                if not force and not is_rewritable(current, known_labels):
                    protected += 1
                    say(
                        f"  kept    {who}: {current!r} "
                        f"(written by hand — pass --force to replace)"
                    )
                elif current == headline and list(profile.skills or []) == skills:
                    skipped += 1
                else:
                    say(f"  {'would set' if dry_run else 'set'} {who}: {headline}")
                    if not dry_run:
                        profile.headline = headline[
                            : InstructorProfile._meta.get_field("headline").max_length
                        ]
                        profile.skills = skills
                        profile.save()
                    changed += 1

                # The bio is judged on its own: a teacher who wrote their own
                # headline may still be carrying the seed's paragraph, and a
                # teacher who rewrote their paragraph may still be carrying
                # the seed's headline. Falling out of the branch above rather
                # than `continue`ing past it is what keeps those two apart.
                if skip_bios:
                    continue
                bio = build_bio(
                    first_name_of(user), skills, course_counts.get(user_id, 0), index
                )
                if not bio:
                    bios_skipped += 1
                    continue

                bio_profile = bio_profiles.get(user_id)
                current_bio = (getattr(bio_profile, "bio", "") or "") if bio_profile else ""
                if not force and not bio_is_rewritable(current_bio):
                    bios_protected += 1
                    say(
                        f"  kept    {who}'s bio "
                        f"(written by hand — pass --force to replace)"
                    )
                    continue
                if current_bio.strip() == bio.strip():
                    bios_skipped += 1
                    continue

                say(
                    f"  {'would write' if dry_run else 'wrote'} {who}'s bio: "
                    f"{_list_sentence([short_label(name) for name in skills])}"
                )
                if not dry_run:
                    if bio_profile is None:
                        # Every account the signup flow creates gets one, but
                        # a teacher an admin made by hand may not have one yet.
                        bio_profile, _ = UserProfile.objects.get_or_create(
                            user_id=user_id
                        )
                        bio_profiles[user_id] = bio_profile
                    bio_profile.bio = bio
                    bio_profile.save(update_fields=["bio", "updated_at"])
                bios_changed += 1

            if dry_run:
                transaction.set_rollback(True)

        summary = (
            f"{changed} headline(s) {'would change' if dry_run else 'updated'}, "
            f"{skipped} already correct or unpathwayed, "
            f"{protected} left as somebody's own words."
        )
        if not skip_bios:
            summary += (
                f" {bios_changed} bio(s) "
                f"{'would change' if dry_run else 'updated'}, "
                f"{bios_skipped} already correct or unwritable, "
                f"{bios_protected} left as somebody's own words."
            )
        say(
            f"Dry run — nothing written. {summary}" if dry_run else summary,
            self.style.WARNING if dry_run else self.style.SUCCESS,
        )

    def _name(self, user, user_id):
        return getattr(user, "name", None) or getattr(user, "email", None) or f"user {user_id}"
