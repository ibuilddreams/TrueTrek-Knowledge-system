"""`manage.py spreadheadlines` — one speciality per instructor: a short
headline, the skill chips on their page, and a bio naming the same pathways.

What these pin is the reason the command exists: `seeddata` deals teachers to
courses by list index, so every teacher holds the same near-identical slice of
every pathway and "the two they teach most" is a tie broken the same way for
all of them. The fixture below reproduces that exactly — three teachers, each
instructing one course in all three pathways — so a regression that went back
to reading the ranking off the top would put one sentence under all three
names here, just as it did on the homepage.

The fixture's pathways are deliberately **not** in `PATHWAY_LABELS`, so these
also exercise `short_label`'s fallback for a pathway the client adds later.
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from common.models import Status
from courses.models import Category, Course, CourseInstructor
from pathways.models import Pathway, PathwayCourse
from users.models import UserProfile

from ..management.commands.spreadheadlines import (
    BIO_TEMPLATES,
    LABEL_SEPARATOR,
    _list_sentence,
    bio_is_rewritable,
    build_bio,
    is_rewritable,
    known_label_set,
    short_label,
)
from ..models import InstructorProfile
from ..services import instructor_stats

UserModel = get_user_model()


class SpreadHeadlinesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Programming")
        cls.pathway_names = ["Alpha Pathway", "Beta Pathway", "Gamma Pathway"]
        cls.labels = [short_label(name) for name in cls.pathway_names]
        pathways = [
            Pathway.objects.create(name=name, status=Status.PUBLISHED)
            for name in cls.pathway_names
        ]

        cls.teachers = []
        for index in range(3):
            teacher = UserModel.objects.create_user(
                username=f"teach{index}",
                # Sorted by email is the order the rotation indexes, so these
                # are written to sort the same way they are created.
                email=f"teacher{index}@example.com",
                password="StrongPass123!",
                role=UserModel.Roles.TEACHER,
                first_name=f"Teacher{index}",
                last_name="Example",
            )
            cls.teachers.append(teacher)
            InstructorProfile.objects.create(user=teacher)

            # One course in each pathway, for every teacher: the flat
            # distribution that makes "most taught" meaningless.
            for order, pathway in enumerate(pathways):
                course = Course.objects.create(
                    title=f"Course {index}-{order}",
                    code=f"C{index}{order}",
                    category=category,
                    status=Status.PUBLISHED,
                )
                CourseInstructor.objects.create(
                    course=course, instructor=teacher, is_lead=True
                )
                PathwayCourse.objects.create(
                    pathway=pathway, course=course, order=index
                )

    def headlines(self):
        return [
            InstructorProfile.objects.get(user=teacher).headline
            for teacher in self.teachers
        ]

    def test_every_instructor_leads_with_a_different_pathway(self):
        call_command("spreadheadlines", verbosity=0)

        headlines = self.headlines()
        self.assertEqual(len(set(headlines)), len(headlines), headlines)
        leads = [headline.split(LABEL_SEPARATOR)[0] for headline in headlines]
        self.assertEqual(len(set(leads)), len(leads), leads)

    def test_it_only_ever_names_a_pathway_that_instructor_teaches(self):
        call_command("spreadheadlines", verbosity=0)

        for headline in self.headlines():
            for label in headline.split(LABEL_SEPARATOR):
                self.assertIn(label, self.labels)

    def test_the_headline_is_short_and_drops_the_pathway_decoration(self):
        """The whole point of the short form: a card gets the subject, not
        "Teaches The X Pathway and The Y Pathway" wrapped onto two lines."""
        call_command("spreadheadlines", verbosity=0)

        for headline in self.headlines():
            self.assertNotIn("Teaches", headline)
            self.assertNotIn("Pathway", headline)
            self.assertLess(len(headline), 48, headline)

    def test_a_pathway_with_no_written_label_falls_back_to_its_bare_name(self):
        self.assertEqual(short_label("The Alpha Pathway"), "Alpha")
        self.assertEqual(short_label("The Entrepreneur Pathway"), "Entrepreneurship")

    def test_running_it_twice_changes_nothing(self):
        """The short form has no "Teaches" prefix to recognise itself by, so
        without `is_rewritable`'s label check a second run would mistake its
        own output for a teacher's own words (`--force` only way out)."""
        call_command("spreadheadlines", verbosity=0)
        first = self.headlines()

        call_command("spreadheadlines", verbosity=0)

        self.assertEqual(self.headlines(), first)

    def test_a_headline_this_command_wrote_is_still_its_own_to_correct(self):
        call_command("spreadheadlines", verbosity=0)
        profile = InstructorProfile.objects.get(user=self.teachers[0])
        self.assertTrue(is_rewritable(profile.headline, set(self.labels)))

    def test_a_headline_the_seed_wrote_is_replaced(self):
        profile = InstructorProfile.objects.get(user=self.teachers[0])
        profile.headline = "Teaches Alpha Pathway and Beta Pathway"
        profile.save()

        call_command("spreadheadlines", verbosity=0)

        profile.refresh_from_db()
        self.assertNotIn("Teaches", profile.headline)

    def test_a_headline_somebody_wrote_is_kept_unless_forced(self):
        profile = InstructorProfile.objects.get(user=self.teachers[1])
        profile.headline = "Former D1 coach, now teaching the boring parts."
        profile.save()

        call_command("spreadheadlines", verbosity=0)

        profile.refresh_from_db()
        self.assertEqual(profile.headline, "Former D1 coach, now teaching the boring parts.")

        call_command("spreadheadlines", "--force", verbosity=0)

        profile.refresh_from_db()
        self.assertIn(profile.headline.split(LABEL_SEPARATOR)[0], self.labels)

    def test_a_dry_run_writes_nothing(self):
        before = self.headlines()

        call_command("spreadheadlines", "--dry-run", verbosity=0)

        self.assertEqual(self.headlines(), before)

    def test_a_students_own_bundle_and_a_draft_pathway_are_never_named(self):
        """A custom bundle is private and a draft is unpublished — neither
        belongs in a sentence printed on a public card
        (`pathways.services.catalog_pathways`)."""
        category = Category.objects.get(name="Programming")
        hidden = [
            Pathway.objects.create(
                name="Private Bundle", status=Status.PUBLISHED, is_custom=True
            ),
            Pathway.objects.create(name="Draft Pathway", status=Status.DRAFT),
        ]
        for order, pathway in enumerate(hidden):
            course = Course.objects.create(
                title=f"Hidden {order}",
                code=f"H{order}",
                category=category,
                status=Status.PUBLISHED,
            )
            CourseInstructor.objects.create(
                course=course, instructor=self.teachers[0], is_lead=True
            )
            PathwayCourse.objects.create(pathway=pathway, course=course, order=order)

        call_command("spreadheadlines", "--force", verbosity=0)

        profile = InstructorProfile.objects.get(user=self.teachers[0])
        self.assertNotIn("Private Bundle", profile.headline)
        self.assertNotIn("Draft Pathway", profile.headline)
        self.assertNotIn(short_label("Private Bundle"), profile.headline)
        self.assertNotIn("Private Bundle", profile.skills)
        self.assertNotIn("Draft Pathway", profile.skills)

    def test_a_teacher_in_no_pathway_is_left_alone(self):
        category = Category.objects.get(name="Programming")
        loner = UserModel.objects.create_user(
            username="loner",
            email="teacher9@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        InstructorProfile.objects.create(user=loner, headline="")
        course = Course.objects.create(
            title="Unbundled", code="UB1", category=category, status=Status.PUBLISHED
        )
        CourseInstructor.objects.create(course=course, instructor=loner, is_lead=True)

        call_command("spreadheadlines", verbosity=0)

        self.assertEqual(InstructorProfile.objects.get(user=loner).headline, "")


class SpreadBiosTests(TestCase):
    """The bio half: one paragraph per teacher naming *their own* pathways.

    What these pin is the complaint that put bios in this command. Every
    seeded profile opened by naming The Entrepreneur Pathway, The Coaching
    Pathway and The Cool Nerds Pathway — on all nine of them, whoever they
    were — so two instructor pages read as one page shown twice, and the
    paragraph contradicted the skill chips printed directly above it, which
    this command had already made distinct.

    The fixture is the one above's: three teachers each instructing one course
    in all three pathways, the flat distribution that makes "most taught"
    meaningless.
    """

    @classmethod
    def setUpTestData(cls):
        SpreadHeadlinesTests.setUpTestData.__func__(cls)

    def bios(self):
        # A `UserProfile` is created by the command when it has a bio to put
        # there, so "no row" and "no bio" are the same answer to read here.
        return [
            getattr(UserProfile.objects.filter(user=teacher).first(), "bio", "") or ""
            for teacher in self.teachers
        ]

    def openings(self):
        return [bio.split("\n\n")[0] for bio in self.bios()]

    def test_every_instructor_gets_their_own_pathways_in_their_own_bio(self):
        call_command("spreadheadlines", verbosity=0)

        openings = self.openings()
        self.assertEqual(len(set(openings)), len(openings), openings)
        for teacher, opening in zip(self.teachers, openings):
            lead = InstructorProfile.objects.get(user=teacher).skills[0]
            self.assertIn(lead, opening)

    def test_the_bio_names_exactly_what_the_chips_above_it_name(self):
        """The chips and the paragraph are read as one block on the page, so
        a bio naming a pathway the chips do not is the bug this fixes."""
        call_command("spreadheadlines", verbosity=0)

        for teacher in self.teachers:
            skills = InstructorProfile.objects.get(user=teacher).skills
            opening = UserProfile.objects.get(user=teacher).bio.split("\n\n")[0]
            for name in skills:
                self.assertIn(name, opening)
            for name in self.pathway_names:
                if name not in skills:
                    self.assertNotIn(name, opening)

    def test_the_bio_quotes_the_course_count_the_page_prints(self):
        """`instructor_stats` counts published courses; a bio saying 37 under
        a heading saying 81 is what the seeded copy did."""
        call_command("spreadheadlines", verbosity=0)

        for teacher in self.teachers:
            taught = instructor_stats(teacher)["courses"]
            self.assertIn(f"{taught} courses", UserProfile.objects.get(user=teacher).bio)

    def test_it_spells_the_brand_the_way_the_product_does(self):
        call_command("spreadheadlines", verbosity=0)

        for bio in self.bios():
            self.assertIn("Cool Nerdz", bio)
            self.assertNotIn("Cool Nerds", bio)

    def test_every_bio_it_writes_is_one_it_will_rewrite(self):
        """The pair that must not drift: each template's prose and the pattern
        that recognises it again. Edit one and this fails until the other
        follows — without it a run would mistake its own paragraph for a
        teacher's own words and never correct it again."""
        for index, template in enumerate(BIO_TEMPLATES):
            for count in (1, 82):
                for names in (["The Alpha Pathway"], self.pathway_names):
                    bio = build_bio("Alex", names, count, index)
                    self.assertTrue(bio_is_rewritable(bio), (index, count, bio))

    def test_running_it_twice_changes_nothing(self):
        call_command("spreadheadlines", verbosity=0)
        first = self.bios()

        call_command("spreadheadlines", verbosity=0)

        self.assertEqual(self.bios(), first)

    def test_each_of_the_three_seeded_openings_is_replaced(self):
        seeded = (
            "I'm Teacher0, an instructor at Cool Nerds. I teach 3 courses "
            "spanning The Entrepreneur Pathway, The Coaching Pathway and The "
            "Cool Nerds Pathway, built around trusted programs from Cool Nerds.",
            "I'm Teacher0 and I love helping learners succeed. My 3 courses on "
            "Cool Nerds cover The Entrepreneur Pathway, The Coaching Pathway "
            "and The Cool Nerds Pathway, drawing on programs from Cool Nerds.",
            "Hello, I'm Teacher0. At Cool Nerds I guide learners through 3 "
            "courses in The Entrepreneur Pathway, The Coaching Pathway and The "
            "Cool Nerds Pathway, using materials from Cool Nerds.",
        )
        for opening in seeded:
            self.assertTrue(bio_is_rewritable(f"{opening}\n\nSecond paragraph."))

    def test_a_bio_somebody_wrote_is_kept_unless_forced(self):
        own = "I played four years at state level and blew out a knee. Ask me anything."
        profile, _ = UserProfile.objects.get_or_create(user=self.teachers[1])
        profile.bio = own
        profile.save()

        call_command("spreadheadlines", verbosity=0)

        profile.refresh_from_db()
        self.assertEqual(profile.bio, own)

        call_command("spreadheadlines", "--force", verbosity=0)

        profile.refresh_from_db()
        self.assertNotEqual(profile.bio, own)

    def test_a_hand_written_headline_does_not_protect_the_seeded_bio(self):
        """The two are judged separately. A teacher who wrote their own
        headline is usually still carrying the seed's paragraph, and before
        this the command returned early and never looked at it."""
        extras = InstructorProfile.objects.get(user=self.teachers[0])
        extras.headline = "Former D1 coach, now teaching the boring parts."
        extras.save()
        profile, _ = UserProfile.objects.get_or_create(user=self.teachers[0])
        profile.bio = (
            "I'm Teacher0, an instructor at Cool Nerds. I teach 3 courses "
            "spanning The Alpha Pathway, built around trusted programs."
        )
        profile.save()

        call_command("spreadheadlines", verbosity=0)

        extras.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(extras.headline, "Former D1 coach, now teaching the boring parts.")
        self.assertIn("Cool Nerdz", profile.bio)

    def test_a_dry_run_writes_no_bio(self):
        before = self.bios()

        call_command("spreadheadlines", "--dry-run", verbosity=0)

        self.assertEqual(self.bios(), before)

    def test_skip_bios_leaves_them_alone_but_still_writes_headlines(self):
        call_command("spreadheadlines", "--skip-bios", verbosity=0)

        self.assertEqual(self.bios(), ["", "", ""])
        for headline in [
            InstructorProfile.objects.get(user=teacher).headline
            for teacher in self.teachers
        ]:
            self.assertTrue(headline)

    def test_a_teacher_in_no_pathway_gets_no_bio(self):
        loner = UserModel.objects.create_user(
            username="bioloner",
            email="teacher9@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.TEACHER,
        )
        InstructorProfile.objects.create(user=loner)
        course = Course.objects.create(
            title="Unbundled bio",
            code="UBB1",
            category=Category.objects.get(name="Programming"),
            status=Status.PUBLISHED,
        )
        CourseInstructor.objects.create(course=course, instructor=loner, is_lead=True)

        call_command("spreadheadlines", verbosity=0)

        self.assertEqual(UserProfile.objects.filter(user=loner).count(), 0)

    def test_an_instructor_with_no_name_is_left_without_a_bio(self):
        """Rather than a paragraph opening "I'm ," — an empty subject is worse
        than the copy it would replace."""
        self.assertEqual(build_bio("", ["The Alpha Pathway"], 3, 0), "")

    def test_the_list_reads_as_a_sentence(self):
        self.assertEqual(_list_sentence(["a"]), "a")
        self.assertEqual(_list_sentence(["a", "b"]), "a and b")
        self.assertEqual(_list_sentence(["a", "b", "c"]), "a, b and c")

    def test_one_course_in_one_pathway_is_not_pluralised(self):
        bio = build_bio("Alex", ["The Alpha Pathway"], 1, 0)
        self.assertIn("1 course ", bio)
        self.assertNotIn("1 courses", bio)
        self.assertIn("one pathway:", bio)
        self.assertNotIn("one pathways", bio)


class KnownLabelTests(TestCase):
    """`is_rewritable` has to recognise a headline this command wrote even
    after the catalog has moved under it.

    The client archived The Recruiting Readiness Pathway, and because no live
    pathway yields the label "Recruiting" any more, two teachers' headlines
    read as somebody's own words and could not be corrected — leaving them
    advertising an archived pathway until someone reached for `--force`.
    """

    def test_a_label_from_an_archived_pathway_is_still_one_of_ours(self):
        Pathway.objects.create(
            name="The Recruiting Readiness Pathway", status=Status.ARCHIVED
        )
        labels = known_label_set({})

        self.assertIn("Recruiting", labels)
        self.assertTrue(is_rewritable("Recruiting · Mental performance", labels))

    def test_a_written_label_survives_the_pathway_being_deleted(self):
        """Nothing in the database yields it any more, so the written table is
        the only record that it was ever ours."""
        labels = known_label_set({})

        self.assertIn("Athlete business", labels)
        self.assertIn("Study skills", labels)

    def test_a_students_own_bundle_never_contributes_a_label(self):
        Pathway.objects.create(
            name="Private Bundle", status=Status.PUBLISHED, is_custom=True
        )

        self.assertNotIn("Private", known_label_set({}))

    def test_somebodys_own_headline_is_still_safe(self):
        labels = known_label_set({})

        self.assertFalse(
            is_rewritable("Former D1 coach, now teaching the boring parts.", labels)
        )
