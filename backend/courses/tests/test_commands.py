import tempfile
from collections import Counter, defaultdict
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from class_sessions import services as class_services
from class_sessions.exceptions import SessionScheduleError
from class_sessions.models import ClassSession, ClassSessionAttendance
from courses.management.commands import _instructor_images as instructor_images
from courses.management.commands import seeddata as seed
from common.models import Status
from courses.grades import ADULT, FILTER_GRADES, GRADUATE_SCHOOL, UNDERGRADUATE, grade_name
from courses.models import Category, Course
from courses.services import is_course_instructor
from daily_drill.models import DrillOption, DrillQuestion
from enrollments.models import Enrollment
from instructors.models import InstructorFeedback
from lessons.models import Lesson
from modules.models import Module
from onboarding.models import Question as OnboardingQuestion
from pathways.models import Pathway, PathwayCourse, PathwayTier
from products.models import Product, ProductCategory, ProductImage, ProductVariant
from live_sessions.models import LiveSession, SessionSpeaker
from quests.models import DailyQuestAssignment, Quest
from quizzes.models import Choice, Question as QuizQuestion
from rewards.models import (
    PointsTransaction,
    Reward,
    RewardRedemption,
    StudentPointsAccount,
)
from tiers.models import Tier, TierPathway
from wargamer.models import RolePlayScenario, RolePlaySession, RolePlayTurn

User = get_user_model()

# Pathways the client has asked for but not yet written a curriculum for.
# `seeddata` creates the bundle itself and nothing underneath it, so these are
# the one shape the catalog assertions below have to make an exception for.
# Read off the defs rather than listed by name, so a pathway stops being an
# exception the moment its course codes are filled in.
AWAITING_CURRICULUM = {
    pathway_def["name"]
    for pathway_def in seed.PATHWAY_DEFS
    if not pathway_def["course_codes"]
}


def demo_teachers():
    """The nine instructors `TEACHER_NAMES` seeds, and not the advisory council.

    The council is seeded as flagged teachers too (`_seed_advisors` — being on
    the student portal's advisor roster *is* being a teacher an admin flagged),
    but they are a different population: they teach no course, so they get no
    generated bio, no student feedback and no instructor avatar, and only the
    ones whose photograph the client confirmed carry one at all. Every
    assertion below about "an instructor" means one of these nine.
    """
    return User.objects.filter(role=User.Roles.TEACHER, is_advisor=False)


def seed_offline(**kwargs):
    """Seeds without touching the network — the thumbnail/lesson-file downloads
    are the only part of the command that reaches out, and they degrade to
    "no media" by design."""
    call_command("seeddata", noinput=True, skip_assets=True, **kwargs)


def seed_offline_fresh(**kwargs):
    """`--fresh`: wipe everything but the admins, then seed."""
    seed_offline(fresh=True, **kwargs)


class SeedDataCommandTests(TestCase):
    def test_seeds_the_full_dataset(self):
        seed_offline()

        self.assertEqual(Course.objects.count(), len(seed.COURSE_DEFS))
        self.assertEqual(Pathway.objects.count(), len(seed.PATHWAY_DEFS))
        self.assertEqual(Tier.objects.count(), len(seed.TIER_DEFS))
        self.assertEqual(OnboardingQuestion.objects.count(), len(seed.QUESTIONNAIRE))
        self.assertEqual(DrillQuestion.objects.count(), len(seed.DRILL_DEFS))
        self.assertEqual(demo_teachers().count(), len(seed.TEACHER_NAMES))
        self.assertEqual(
            User.objects.filter(role=User.Roles.STUDENT).count(),
            len(seed.STUDENT_NAMES) + len(seed.REVIEWER_NAMES),
        )
        self.assertEqual(
            sorted(Category.objects.values_list("name", flat=True)), sorted(seed.CATEGORY_NAMES)
        )

    def test_every_generated_module_has_one_or_two_distinct_supported_lessons(self):
        """The shape of the placeholder content, for the courses that still have it.

        A course with hand-authored curriculum in `_course_content` is excluded
        here and covered by the authored-content tests below — it has three
        lessons per module, one of which is TEXT.
        """
        seed_offline()

        supported = {Lesson.ContentType.VIDEO, Lesson.ContentType.PDF, Lesson.ContentType.DOCUMENT}
        for course in Course.objects.exclude(code__in=seed.COURSE_CONTENT):
            for module in course.modules.all():
                content_types = list(module.lessons.values_list("content_type", flat=True))
                self.assertIn(len(content_types), (1, 2), f"{course.code} / {module.title}")
                self.assertEqual(len(content_types), len(set(content_types)))
                self.assertTrue(set(content_types) <= supported)

    def test_every_quiz_question_has_four_choices_with_exactly_one_correct(self):
        seed_offline()

        # Three of the four candidate questions survive on a generated quiz: Cool
        # Nerds is the only provider in the catalog, so "which provider publishes
        # this?" cannot be given four distinct options and `_create_quiz` drops it
        # by design. An authored quiz has however many questions were written for
        # it.
        authored_codes = set(seed.COURSE_CONTENT)

        for course in Course.objects.all():
            authored = course.code in authored_codes
            for quiz in course.quizzes.all():
                if not authored:
                    self.assertEqual(quiz.questions.count(), 3, quiz.title)
                self.assertEqual(quiz.number_of_questions, quiz.questions.count(), quiz.title)
                for question in quiz.questions.all():
                    self.assertEqual(question.choices.count(), 4, question.text)
                    self.assertEqual(
                        question.choices.filter(is_correct=True).count(), 1, question.text
                    )

    def test_catalog_only_courses_are_pages_with_no_generated_curriculum(self):
        """The Cool Nerds academy sheet gave a focus and a competency line per
        course and no curriculum, so those courses seed as published course pages
        and the generic two-module shell is deliberately not built for them —
        placeholder modules would stand in front of content still being written.
        Everything that makes the page browsable is still seeded.
        """
        seed_offline()

        catalog_only = [cd for cd in seed.COURSE_DEFS if cd.get("catalog_only")]
        self.assertTrue(catalog_only)

        for course_def in catalog_only:
            course = Course.objects.get(code=course_def["code"])
            self.assertEqual(course.modules.count(), 0, course.code)
            self.assertEqual(course.quizzes.count(), 0, course.code)
            self.assertEqual(course.assignments.count(), 0, course.code)
            self.assertEqual(Lesson.objects.filter(module__course=course).count(), 0, course.code)

            self.assertEqual(course.status, Status.PUBLISHED, course.code)
            self.assertTrue(course.instructors.exists(), course.code)
            self.assertTrue(course.tags.exists(), course.code)
            self.assertTrue(course.learning_outcomes, course.code)
            self.assertGreater(course.amount, 0, course.code)
            # The sheet named no pathway, so nothing bundles them.
            self.assertFalse(course.pathway_courses.exists(), course.code)

    def test_a_course_past_school_age_lands_on_the_grade_axis_as_its_stage(self):
        """`grade_label` is "Undergraduate"/"Graduate School" on the top two Cool
        Nerds bands. Those are grade levels like any other as far as the catalog
        is concerned, so they get their own points on the axis and show up in the
        filter — what they must never do is render as "Grades Graduate School",
        on the course page or as a distractor on some other course's quiz.
        """
        seed_offline()

        undergraduate = Course.objects.get(code="CN-402")
        self.assertEqual(
            (undergraduate.grade_min, undergraduate.grade_max), (UNDERGRADUATE, UNDERGRADUATE)
        )
        self.assertEqual(undergraduate.grade_label, "Undergraduate")
        self.assertIn("Written for undergraduate students", undergraduate.learning_outcomes)

        graduate = Course.objects.get(code="CN-509")
        self.assertEqual((graduate.grade_min, graduate.grade_max), (GRADUATE_SCHOOL, GRADUATE_SCHOOL))
        self.assertEqual(graduate.grade_label, "Graduate School")
        self.assertIn("Written for graduate students", graduate.learning_outcomes)

        adult = Course.objects.get(code="CN-601")
        self.assertEqual((adult.grade_min, adult.grade_max), (ADULT, ADULT))
        self.assertEqual(adult.grade_label, "Adult")
        self.assertIn("Written for adults", adult.learning_outcomes)

        # Every seeded course sits somewhere on the axis, and a school-age band
        # still parses into the same range query it always did.
        self.assertFalse(Course.objects.filter(grade_min__isnull=True).exists())
        elementary = Course.objects.get(code="CN-101")
        self.assertEqual((elementary.grade_min, elementary.grade_max), (4, 5))

        nonsense = [f"Grades {label}" for label in seed.NON_GRADE_LEVELS]
        for text in Choice.objects.values_list("text", flat=True):
            for phrase in nonsense:
                self.assertNotIn(phrase, text)

    def test_the_curriculum_filter_offers_every_stage_and_finds_its_courses(self):
        """The dropdown the public curriculum page renders is built from
        FILTER_GRADES, so a stage that is not in it is a stage no visitor can
        browse to however many courses sit behind it."""
        seed_offline()

        for grade, name, expected in (
            (UNDERGRADUATE, "Undergraduate", 10),
            (GRADUATE_SCHOOL, "Graduate School", 9),
            (ADULT, "Adult", 55),
        ):
            self.assertIn(grade, FILTER_GRADES)
            self.assertEqual(grade_name(grade), name)
            matched = Course.objects.filter(grade_min__lte=grade, grade_max__gte=grade)
            self.assertEqual(matched.count(), expected, name)

    def test_authored_courses_get_their_written_curriculum(self):
        """A course listed in `_course_content` is seeded from that file, not from
        the two-module placeholder template."""
        seed_offline()

        self.assertTrue(seed.COURSE_CONTENT, "no authored curriculum is wired up")

        for code, modules_def in seed.COURSE_CONTENT.items():
            course = Course.objects.get(code=code)
            modules = list(course.modules.order_by("order"))
            self.assertEqual(len(modules), len(modules_def), code)

            for order, (module, module_def) in enumerate(zip(modules, modules_def), start=1):
                where = f"{code} / {module_def['title']}"
                self.assertEqual(module.title, module_def["title"], where)
                self.assertEqual(module.description, module_def["description"], where)
                self.assertEqual(module.order, order, where)

                lessons = list(module.lessons.order_by("order"))
                self.assertEqual(len(lessons), len(module_def["lessons"]), where)
                for lesson, lesson_def in zip(lessons, module_def["lessons"]):
                    self.assertEqual(lesson.title, lesson_def["title"], where)
                    self.assertEqual(lesson.content_type, lesson_def["type"], where)
                    self.assertEqual(lesson.content_data, lesson_def["body"], where)

                # One assignment and one quiz per module, both published.
                assignment = module.assignments.get()
                self.assertEqual(assignment.title, module_def["assignment"]["title"], where)
                self.assertEqual(assignment.course_id, course.id, where)
                self.assertEqual(assignment.status, seed.Status.PUBLISHED, where)

                quiz = module.quizzes.get()
                self.assertEqual(quiz.title, module_def["quiz"]["title"], where)
                self.assertEqual(quiz.course_id, course.id, where)
                self.assertEqual(quiz.status, seed.Status.PUBLISHED, where)

                questions = list(quiz.questions.order_by("order"))
                self.assertEqual(len(questions), len(module_def["quiz"]["questions"]), where)
                for question, question_def in zip(questions, module_def["quiz"]["questions"]):
                    self.assertEqual(question.text, question_def["text"], where)
                    choices = question.choices.all()
                    self.assertEqual(
                        sorted(choices.values_list("text", flat=True)),
                        sorted(question_def["choices"]),
                        where,
                    )
                    self.assertEqual(
                        choices.get(is_correct=True).text,
                        question_def["choices"][question_def["answer"]],
                        where,
                    )

    def test_authored_text_lessons_carry_prose_and_no_file(self):
        """TEXT lessons are the written half of an authored module: Markdown in
        content_data and never a file."""
        seed_offline()

        text_lessons = Lesson.objects.filter(
            module__course__code__in=seed.COURSE_CONTENT,
            content_type=Lesson.ContentType.TEXT,
        )
        self.assertTrue(text_lessons.exists())
        for lesson in text_lessons:
            self.assertTrue(lesson.content_data.strip(), lesson.title)
            self.assertEqual(lesson.content_format, Lesson.ContentFormat.MARKDOWN, lesson.title)
            self.assertFalse(lesson.file, lesson.title)
            self.assertFalse(lesson.video_url, lesson.title)

        # Every authored module is built on that prose. The full-shape courses
        # pair it with a downloadable handout; the short-shape ones (whose files
        # set HANDOUTS = []) are text-only, so what is pinned here is that the
        # seeded module matches the shape its own definition asked for.
        for code, modules_def in seed.COURSE_CONTENT.items():
            for module_def in modules_def:
                module = Course.objects.get(code=code).modules.get(title=module_def["title"])
                types = set(module.lessons.values_list("content_type", flat=True))
                where = f"{code} / {module.title}"
                self.assertIn(Lesson.ContentType.TEXT, types, where)
                self.assertEqual(
                    bool(types & {Lesson.ContentType.PDF, Lesson.ContentType.DOCUMENT}),
                    any(
                        lesson["type"] in seed.AUTHORED_HANDOUT_TYPES
                        for lesson in module_def["lessons"]
                    ),
                    where,
                )

    def test_placeholder_modules_are_replaced_but_hand_made_ones_survive(self):
        """An environment seeded before the curriculum was written still holds the
        generated shell; the next reseed removes it and leaves everything else."""
        seed_offline()

        code = next(iter(seed.COURSE_CONTENT))
        course = Course.objects.get(code=code)
        placeholder = Module.objects.create(
            course=course, title=seed.GENERATED_MODULE_TITLES[0], description="generated", order=99
        )
        hand_made = Module.objects.create(
            course=course, title="Added by an administrator", description="keep me", order=100
        )
        authored_ids = list(
            course.modules.exclude(pk__in=[placeholder.pk, hand_made.pk]).values_list(
                "id", flat=True
            )
        )

        seed_offline()

        self.assertFalse(Module.objects.filter(pk=placeholder.pk).exists())
        self.assertTrue(Module.objects.filter(pk=hand_made.pk).exists())
        self.assertEqual(
            list(
                course.modules.exclude(pk=hand_made.pk).order_by("order").values_list(
                    "id", flat=True
                )
            ),
            authored_ids,
        )

    def test_reseeding_refreshes_authored_copy_without_moving_rows_or_deadlines(self):
        """Authored curriculum is editorial copy, so a correction lands on the next
        reseed — but the row keeps its id, and an assignment's deadline does not
        move under a student already working to it."""
        seed_offline()

        code = next(iter(seed.COURSE_CONTENT))
        course = Course.objects.get(code=code)
        module = course.modules.order_by("order").first()
        lesson = module.lessons.order_by("order").first()
        assignment = module.assignments.get()
        quiz = module.quizzes.get()
        question = quiz.questions.order_by("order").first()
        original_body = lesson.content_data
        due_date = assignment.due_date

        lesson.content_data = "scribbled over"
        lesson.save()

        seed_offline()

        lesson.refresh_from_db()
        assignment.refresh_from_db()
        self.assertEqual(lesson.content_data, original_body)
        self.assertEqual(due_date, assignment.due_date)
        # Same rows, so progress, submissions and attempts still point at them.
        self.assertEqual(module.lessons.order_by("order").first().pk, lesson.pk)
        self.assertEqual(module.assignments.get().pk, assignment.pk)
        self.assertEqual(module.quizzes.get().pk, quiz.pk)
        self.assertEqual(quiz.questions.order_by("order").first().pk, question.pk)
        self.assertEqual(question.choices.filter(is_correct=True).count(), 1)

    def test_correct_answers_are_not_always_the_first_choice(self):
        seed_offline()

        # Choice has no Meta.ordering, so choices come back in insert order.
        positions = set()
        for question in QuizQuestion.objects.all():
            flags = list(question.choices.order_by("id").values_list("is_correct", flat=True))
            positions.add(flags.index(True))

        # Every position is used, so a seeded quiz can't be passed by always
        # picking option A.
        self.assertEqual(positions, {0, 1, 2, 3})

    def test_pathways_and_tiers_are_wired_to_real_content(self):
        seed_offline()

        # No pathway is empty, and every pathway hangs off at least one tier —
        # an unattached pathway is invisible in the tier-driven student UI.
        #
        # The one exception is a pathway whose def carries no course codes: the
        # client has asked for the bundle and not yet sent its curriculum, so
        # `seeddata` creates the pathway and nothing under it. It is still
        # published and still on the ladder — only the courses are missing, and
        # the assertion is inverted rather than skipped so an *unexpectedly*
        # empty pathway is still caught. Derived from the defs rather than
        # named here, so the day its codes land it is held to every rule above
        # again with no test edit.
        for pathway in Pathway.objects.all():
            if pathway.name in AWAITING_CURRICULUM:
                self.assertFalse(pathway.pathway_courses.exists(), pathway.name)
            else:
                self.assertTrue(pathway.pathway_courses.exists(), pathway.name)
            self.assertEqual(pathway.status, Status.PUBLISHED, pathway.name)
            self.assertTrue(pathway.tier_pathways.exists(), pathway.name)

        self.assertEqual(
            PathwayCourse.objects.count(),
            sum(len(pathway_def["course_codes"]) for pathway_def in seed.PATHWAY_DEFS),
        )

        # TierPathway.order is unique *per tier* and restarts at 1, matching the
        # unique_tierpathway_order_per_tier constraint.
        for tier in Tier.objects.all():
            orders = sorted(
                TierPathway.objects.filter(tier=tier).values_list("order", flat=True)
            )
            self.assertEqual(orders, list(range(1, len(orders) + 1)), tier.name)

    def test_the_emotional_intelligence_pathway_seeds_without_courses(self):
        """The bundle the client asked for before sending its courses.

        Everything about the pathway itself is seeded — copy, price, audience
        cards, the lead card and its place on the tier ladder — and nothing
        underneath it. It is published at the client's request, so until the
        curriculum lands it is a live catalog entry with no courses in it.
        """
        seed_offline()

        pathway = Pathway.objects.get(name="The Emotional Intelligence Pathway")
        self.assertEqual(pathway.status, Status.PUBLISHED)
        self.assertFalse(pathway.is_custom)
        self.assertFalse(pathway.pathway_courses.exists())
        self.assertFalse(pathway.pathway_tiers.exists())
        self.assertTrue(pathway.summary)
        self.assertTrue(pathway.description)

        # On the ladder, so it is browsable the moment it has courses.
        self.assertTrue(pathway.tier_pathways.exists())

        # Reachable from every audience card, led by the one it is filed under.
        self.assertEqual(
            set(pathway.audiences.values_list("slug", flat=True)),
            {
                "student-athletes",
                "cool-nerds",
                "parents",
                "coaches",
                "entrepreneurs",
                "institutions-academies",
            },
        )
        self.assertEqual(pathway.primary_audience.slug, "student-athletes")

        # Weighted in the questionnaire, so the onboarding wizard can
        # recommend it rather than ranking it at 0 for ever.
        self.assertTrue(pathway.question_weights.exists())

    def test_every_pathway_is_banded_into_its_own_tiers(self):
        """Pathway > Tier > Course, for the whole catalog.

        Bands are derived from each course def's `subject`, so this also pins
        that every pathway's `course_codes` list stays grouped by level — a
        code list that interleaves two levels would open the same band twice
        and collide on `(pathway, name)`.
        """
        seed_offline()

        for pathway in Pathway.objects.filter(is_custom=False):
            tiers = list(pathway.pathway_tiers.order_by("order"))
            if pathway.name in AWAITING_CURRICULUM:
                # Bands are derived from the courses, so a pathway still
                # waiting for its curriculum has none to derive. Nothing is
                # left unfiled either, because nothing is filed.
                self.assertEqual(tiers, [])
                continue
            self.assertTrue(tiers, pathway.name)
            self.assertEqual(
                [tier.order for tier in tiers],
                list(range(1, len(tiers) + 1)),
                pathway.name,
            )
            # Nothing is left unfiled: every seeded course sits in a band.
            self.assertFalse(
                pathway.pathway_courses.filter(tier__isnull=True).exists(), pathway.name
            )
            # ...and never in another pathway's band.
            for pathway_course in pathway.pathway_courses.select_related("tier"):
                self.assertEqual(pathway_course.tier.pathway_id, pathway.pk)

    def test_every_band_is_spelled_as_a_tier(self):
        """One word for one concept, across all nine pathways.

        The client's earlier sheets called a band a Level and the master
        curriculum calls it a Tier; the catalog now says Tier everywhere, so a
        reader moving between two pathway outlines is not told the same thing
        two ways. (The Cool Nerds academy block keeps "Level N: Cool Nerds …",
        which is a grade band rather than a band of a pathway, and sits in no
        pathway at all.)
        """
        seed_offline()

        names = PathwayTier.objects.values_list("name", flat=True)
        self.assertTrue(names)
        for name in names:
            self.assertRegex(name, r"^Tier \d+: ", name)

    def test_reseeding_renames_a_band_the_sheet_respelled(self):
        """`_adopt_respelled_band`: an environment seeded while the bands were
        Levels gets them renamed in place, keeping the courses filed under
        them, rather than a second empty band beside each one."""
        seed_offline()
        pathway = Pathway.objects.get(name="The Parent Pathway")
        band = pathway.pathway_tiers.get(name="Tier 1: The Foundation")
        filed = list(
            band.tier_courses.values_list("id", flat=True)
        )
        self.assertTrue(filed)
        band.name = "Level 1: The Foundation"
        band.save(update_fields=["name"])

        seed_offline()

        band.refresh_from_db()
        self.assertEqual(band.name, "Tier 1: The Foundation")
        self.assertEqual(
            list(band.tier_courses.values_list("id", flat=True)), filed
        )
        self.assertEqual(
            pathway.pathway_tiers.filter(
                name__in=["Tier 1: The Foundation", "Level 1: The Foundation"]
            ).count(),
            1,
        )

    def test_coaching_pathway_matches_the_clients_tier_sheet(self):
        """The client's Coaching & Leadership master curriculum, verbatim.

        Four Developmental Tiers splitting 50 courses 11/10/13/16, in the
        sheet's own running order. The sheet numbers these CN-101…CN-416 and
        the catalog keeps its COH codes, because CN-101…CN-655 is already the
        Cool Nerds academy block.
        """
        seed_offline()

        pathway = Pathway.objects.get(name="The Coaching Pathway")
        tiers = list(pathway.pathway_tiers.order_by("order"))
        self.assertEqual(
            [(tier.name, tier.focus_area, tier.tier_courses.count()) for tier in tiers],
            [
                ("Tier 1: Foundations", "Self-Mastery & Core Philosophy", 11),
                (
                    "Tier 2: Tactical & Roster Management",
                    "Day-to-Day Coaching & Team Dynamics",
                    10,
                ),
                (
                    "Tier 3: Systems & Specialized Strategy",
                    "Program Architecture & Modern Variables",
                    13,
                ),
                (
                    "Tier 4: Executive & Program Leadership",
                    "Head Coach & Institutional Mastery",
                    16,
                ),
            ],
        )

        ordered = pathway.pathway_courses.select_related("course").order_by("order")
        # Looked up by key rather than taken off the end of PATHWAY_DEFS: a
        # pathway appended after this one would silently compare the Coaching
        # bundle against somebody else's course list.
        coaching_def = next(
            d for d in seed.PATHWAY_DEFS if d["key"] == "coaching"
        )
        self.assertEqual(
            [pathway_course.course.code for pathway_course in ordered],
            coaching_def["course_codes"],
        )
        # The sheet opens on COH-101 (its CN-101) and closes on COH-412 (CN-416).
        self.assertEqual(ordered.first().course.code, "COH-101")
        self.assertEqual(ordered.last().course.code, "COH-412")

    def test_reseeding_leaves_an_admins_own_tier_filing_alone(self):
        seed_offline()
        pathway = Pathway.objects.get(name="The Coaching Pathway")
        executive = pathway.pathway_tiers.get(name="Tier 4: Executive & Program Leadership")
        moved = pathway.pathway_courses.select_related("course").get(
            course__code="COH-101"
        )
        moved.tier = executive
        moved.save(update_fields=["tier"])

        # An admin's own band, and one they added, both survive a reseed.
        extra = PathwayTier.objects.create(
            pathway=pathway, name="Tier 5: Our own additions", order=5
        )
        seed_offline()

        moved.refresh_from_db()
        self.assertEqual(moved.tier, executive)
        self.assertTrue(PathwayTier.objects.filter(pk=extra.pk).exists())

    def test_reseeding_moves_a_rebanded_course_onto_its_new_band(self):
        """`_relabel_course_band`: a course the client re-bands between
        deliveries has to follow, on environments that already hold it."""
        seed_offline()
        course = Course.objects.get(code="COH-410")
        stale_label = "Level 4: Advanced Legacy, Career Progression, & Multi-Sport Mastery"
        course.description = course.description.replace(
            "Tier 1: Foundations", stale_label
        )
        course.learning_outcomes = [
            outcome.replace("Tier 1: Foundations", stale_label)
            for outcome in course.learning_outcomes
        ]
        course.difficulty = Course.Difficulty.ADVANCED
        course.save()

        seed_offline()

        course.refresh_from_db()
        self.assertIn("Tier 1: Foundations", course.description)
        self.assertNotIn(stale_label, course.description)
        self.assertIn(
            "Sits in Tier 1: Foundations of The Coaching Pathway",
            course.learning_outcomes,
        )
        self.assertEqual(course.difficulty, Course.Difficulty.BEGINNER)
        self.assertIn("Tier 1: Foundations", [tag.name for tag in course.tags.all()])
        self.assertNotIn(stale_label, [tag.name for tag in course.tags.all()])

    def test_reseeding_leaves_an_admins_own_course_copy_alone(self):
        """The relabel only fires when the band label is the one difference."""
        seed_offline()
        course = Course.objects.get(code="COH-410")
        course.description = "Our own rewrite of this course."
        course.save(update_fields=["description"])

        seed_offline()

        course.refresh_from_db()
        self.assertEqual(course.description, "Our own rewrite of this course.")

    def test_reseeding_preserves_existing_tiers_and_categories(self):
        # Unrelated tiers and their protected categories must survive.
        category, _ = Category.objects.get_or_create(name="Athletic")
        Tier.objects.create(name="Stale Tier", level=99, category=category)

        seed_offline()

        self.assertTrue(Tier.objects.filter(level=99).exists())
        self.assertTrue(Category.objects.filter(name="Athletic").exists())

    def test_preserves_all_existing_users(self):
        admin = User.objects.create_user(
            email="owner@example.com",
            username="owner@example.com",
            password="x",
            role=User.Roles.ADMIN,
        )
        # A superuser whose role was never set to ADMIN still counts as staff to
        # preserve — losing the only Django-admin login to a reseed is not an
        # acceptable outcome.
        superuser = User.objects.create_superuser(
            email="root@example.com",
            username="root@example.com",
            password="x",
            role=User.Roles.STUDENT,
        )
        student = User.objects.create_user(
            email="old-student@example.com",
            username="old-student@example.com",
            password="x",
            role=User.Roles.STUDENT,
        )

        seed_offline()

        self.assertTrue(User.objects.filter(pk=admin.pk).exists())
        self.assertTrue(User.objects.filter(pk=superuser.pk).exists())
        self.assertTrue(User.objects.filter(pk=student.pk).exists())
        student.refresh_from_db()
        self.assertTrue(student.check_password("x"))

    def test_reseeding_preserves_course_content_enrollment_progress_and_custom_pathways(self):
        from courses.models import Tag
        from progress.models import CourseProgress

        seed_offline()
        course = Course.objects.get(code=seed.COURSE_DEFS[0]["code"])
        course.title = "Edited by administrator"
        course.save()
        tag = Tag.objects.create(name="Keep my tag")
        course.tags.set([tag])
        student = User.objects.filter(role=User.Roles.STUDENT).first()
        enrollment, _ = Enrollment.objects.get_or_create(student=student, course=course)
        progress = CourseProgress.objects.create(student=student, course=course, completion_percentage=42)
        custom = Pathway.objects.create(name="My custom bundle", is_custom=True, created_by=student)
        link = PathwayCourse.objects.create(pathway=custom, course=course)
        old = Pathway.objects.create(name=seed.RETIRED_PATHWAY_NAMES[0])
        # A pathway an admin built in the portal is `is_custom=False` too — only
        # a student's own bundle sets that flag — so it used to be deleted on
        # every run by the "anything not in PATHWAY_DEFS" rule.
        hand_made = Pathway.objects.create(name="Our own winter bundle")
        lesson_ids = list(Lesson.objects.filter(module__course=course).values_list("id", flat=True))

        seed_offline()

        course.refresh_from_db()
        self.assertEqual(course.title, "Edited by administrator")
        self.assertEqual(list(course.tags.values_list("id", flat=True)), [tag.id])
        self.assertEqual(list(Lesson.objects.filter(module__course=course).values_list("id", flat=True)), lesson_ids)
        self.assertTrue(Enrollment.objects.filter(pk=enrollment.pk).exists())
        progress.refresh_from_db()
        self.assertEqual(progress.completion_percentage, 42)
        self.assertTrue(PathwayCourse.objects.filter(pk=link.pk, pathway=custom).exists())
        self.assertFalse(Pathway.objects.filter(pk=old.pk).exists())
        self.assertTrue(Pathway.objects.filter(pk=hand_made.pk).exists())
        self.assertEqual(
            Pathway.objects.filter(is_custom=False).exclude(pk=hand_made.pk).count(),
            len(seed.PATHWAY_DEFS),
        )

    def test_reseeding_keeps_pathway_ids_purchases_and_onboarding_progress(self):
        """The seeded pathways are upserted in place, not rebuilt.

        Rebuilding them cascaded away every `PathwayEnrollment` and left the raw
        ids in `OnboardingProgress.selected_pathway_ids` pointing at rows that no
        longer existed, which sent finished students back through the wizard on
        every reseed.
        """
        from onboarding.models import OnboardingProgress, QuestionnaireAnswer
        from pathways.models import PathwayEnrollment

        seed_offline()

        before = dict(Pathway.objects.filter(is_custom=False).values_list("name", "id"))
        seeded_names = [pathway_def["name"] for pathway_def in seed.PATHWAY_DEFS]
        student = User.objects.filter(role=User.Roles.STUDENT).first()
        pathway = Pathway.objects.filter(is_custom=False).order_by("id").first()
        purchase = PathwayEnrollment.objects.create(
            user=student, pathway=pathway, price_paid=199
        )
        progress = OnboardingProgress.objects.create(
            user=student,
            step=OnboardingProgress.Step.CHECKOUT,
            selected_pathway_ids=[pathway.id],
        )
        question = OnboardingQuestion.objects.first()
        answer = QuestionnaireAnswer.objects.create(
            user=student, question=question, option=question.options.first()
        )
        retired = Pathway.objects.create(name=seed.RETIRED_PATHWAY_NAMES[-1])

        seed_offline()

        # Same rows, same ids.
        self.assertEqual(
            dict(
                Pathway.objects.filter(
                    is_custom=False, name__in=seeded_names
                ).values_list("name", "id")
            ),
            before,
        )
        # The purchase, the wizard state and the answers all still resolve.
        self.assertTrue(PathwayEnrollment.objects.filter(pk=purchase.pk).exists())
        progress.refresh_from_db()
        self.assertEqual(progress.step, OnboardingProgress.Step.CHECKOUT)
        self.assertEqual(progress.selected_pathway_ids, [pathway.id])
        self.assertEqual(
            Pathway.objects.filter(id__in=progress.selected_pathway_ids).count(), 1
        )
        answer.refresh_from_db()
        self.assertEqual(answer.option_id, question.options.first().id)
        # A pathway the client retired still disappears — by name, from
        # `_retired_pathways`, never as "anything we do not recognise".
        self.assertFalse(Pathway.objects.filter(pk=retired.pk).exists())

    def test_reseeding_keeps_a_course_an_admin_attached_to_a_seeded_pathway(self):
        seed_offline()

        pathway = Pathway.objects.filter(is_custom=False).first()
        course = Course.objects.exclude(
            id__in=pathway.pathway_courses.values_list("course_id", flat=True)
        ).first()
        link = PathwayCourse.objects.create(
            pathway=pathway,
            course=course,
            order=seed.get_next_order(PathwayCourse.objects.filter(pathway=pathway)),
        )

        seed_offline()

        self.assertTrue(PathwayCourse.objects.filter(pk=link.pk).exists())

    def test_retired_numa_courses_are_deleted_but_hand_made_ones_are_not(self):
        """The client replaced the 629-course Numa catalog with their own thirty."""
        from courses.management.commands._retired_courses import RETIRED_COURSE_CODES

        category, _ = Category.objects.get_or_create(name="Academic")
        retired = Course.objects.create(
            code=RETIRED_COURSE_CODES[0],
            title="A retired Numa course",
            slug="a-retired-numa-course",
            category=category,
        )
        # Not in COURSE_DEFS either, but added by an admin through the portal —
        # it must not be swept up with the retired catalog.
        kept = Course.objects.create(
            code="ADMIN-MADE-1",
            title="Added by an administrator",
            slug="added-by-an-administrator",
            category=category,
        )

        seed_offline()

        self.assertFalse(Course.objects.filter(pk=retired.pk).exists())
        self.assertTrue(Course.objects.filter(pk=kept.pk).exists())
        self.assertEqual(Course.objects.count(), len(seed.COURSE_DEFS) + 1)

    def test_fresh_wipes_everything_except_admins_then_seeds(self):
        category, _ = Category.objects.get_or_create(name="Academic")
        admin = User.objects.create_user(
            email="owner@example.com", username="owner@example.com", password="x",
            role=User.Roles.ADMIN,
        )
        superuser = User.objects.create_superuser(
            email="root@example.com", username="root@example.com", password="x",
            role=User.Roles.STUDENT,
        )
        student = User.objects.create_user(
            email="old-student@example.com", username="old-student@example.com", password="x",
            role=User.Roles.STUDENT,
        )
        stale_course = Course.objects.create(
            code="ADMIN-MADE-1", title="Added by an administrator",
            slug="added-by-an-administrator", category=category,
        )
        custom = Pathway.objects.create(name="A custom bundle", is_custom=True, created_by=student)

        seed_offline_fresh()

        # Admins and superusers survive; everything else is rebuilt.
        self.assertTrue(User.objects.filter(pk=admin.pk).exists())
        self.assertTrue(User.objects.filter(pk=superuser.pk).exists())
        self.assertFalse(User.objects.filter(pk=student.pk).exists())
        self.assertFalse(Course.objects.filter(pk=stale_course.pk).exists())
        self.assertFalse(Pathway.objects.filter(pk=custom.pk).exists())

        # ...and the full dataset is there afterwards.
        self.assertEqual(Course.objects.count(), len(seed.COURSE_DEFS))
        self.assertEqual(Pathway.objects.count(), len(seed.PATHWAY_DEFS))
        self.assertEqual(Tier.objects.count(), len(seed.TIER_DEFS))
        self.assertEqual(OnboardingQuestion.objects.count(), len(seed.QUESTIONNAIRE))
        self.assertEqual(DrillQuestion.objects.count(), len(seed.DRILL_DEFS))
        self.assertEqual(demo_teachers().count(), len(seed.TEACHER_NAMES))
        self.assertEqual(
            sorted(Category.objects.values_list("name", flat=True)), sorted(seed.CATEGORY_NAMES)
        )

    def test_fresh_is_idempotent_too(self):
        seed_offline_fresh()
        counts = (Course.objects.count(), Pathway.objects.count(), Tier.objects.count(),
                  User.objects.count(), PathwayCourse.objects.count())

        seed_offline_fresh()

        self.assertEqual(
            counts,
            (Course.objects.count(), Pathway.objects.count(), Tier.objects.count(),
             User.objects.count(), PathwayCourse.objects.count()),
        )

    def test_is_idempotent(self):
        seed_offline()
        counts = {
            "courses": Course.objects.count(),
            "lessons": Lesson.objects.count(),
            "pathways": Pathway.objects.count(),
            "pathway_courses": PathwayCourse.objects.count(),
            "tiers": Tier.objects.count(),
            "tier_pathways": TierPathway.objects.count(),
            "questions": OnboardingQuestion.objects.count(),
            "drills": DrillQuestion.objects.count(),
            "drill_options": DrillOption.objects.count(),
            "quests": Quest.objects.count(),
            "users": User.objects.count(),
            "class_sessions": ClassSession.objects.count(),
            "class_attendance": ClassSessionAttendance.objects.count(),
            "enrollments": Enrollment.objects.count(),
        }

        seed_offline()

        self.assertEqual(
            counts,
            {
                "courses": Course.objects.count(),
                "lessons": Lesson.objects.count(),
                "pathways": Pathway.objects.count(),
                "pathway_courses": PathwayCourse.objects.count(),
                "tiers": Tier.objects.count(),
                "tier_pathways": TierPathway.objects.count(),
                "questions": OnboardingQuestion.objects.count(),
                "drills": DrillQuestion.objects.count(),
                "drill_options": DrillOption.objects.count(),
                "quests": Quest.objects.count(),
                "users": User.objects.count(),
                "class_sessions": ClassSession.objects.count(),
                "class_attendance": ClassSessionAttendance.objects.count(),
                "enrollments": Enrollment.objects.count(),
            },
        )

    def test_skip_assets_leaves_thumbnails_and_lesson_files_empty(self):
        seed_offline()

        self.assertFalse(Course.objects.exclude(thumbnail="").exists())
        self.assertFalse(Lesson.objects.exclude(file="").exists())

    def test_students_are_not_auto_enrolled_beyond_the_live_class_roster(self):
        seed_offline()

        # Two deliberate exceptions, and nothing else: the demo reviewers, who
        # back the seeded instructor feedback, and the small slice of demo
        # students the seeded live classes need a roster for.
        class_course_codes = {
            session_def["course_code"] for session_def in seed.CLASS_SESSION_DEFS
        }
        roster_emails = {
            f"student{index}@example.com"
            for index in range(1, seed.CLASS_DEMO_STUDENT_COUNT + 1)
        }

        for enrollment in Enrollment.objects.select_related("student", "course"):
            if enrollment.student.email.startswith("reviewer"):
                continue
            self.assertIn(enrollment.student.email, roster_emails)
            self.assertIn(enrollment.course.code, class_course_codes)

        # Every student past that slice is still left for an admin to enroll.
        self.assertFalse(
            Enrollment.objects.filter(
                student__email=f"student{seed.CLASS_DEMO_STUDENT_COUNT + 1}@example.com"
            ).exists()
        )

    def test_every_instructor_gets_profile_details_and_enrolled_feedback(self):
        seed_offline()

        teachers = demo_teachers()
        for teacher in teachers:
            self.assertTrue(teacher.instructor_profile.headline)
            self.assertTrue(teacher.instructor_profile.skills)
            self.assertTrue(teacher.profile.bio)
            feedback = InstructorFeedback.objects.filter(instructor=teacher)
            self.assertEqual(feedback.count(), seed.FEEDBACK_REVIEWS_PER_INSTRUCTOR)
            for item in feedback:
                self.assertTrue(
                    Enrollment.objects.filter(student=item.student, course=item.course).exists()
                )
                self.assertTrue(1 <= item.rating <= 5)

    def test_reseeding_does_not_duplicate_feedback(self):
        seed_offline()
        first = InstructorFeedback.objects.count()

        seed_offline()

        self.assertEqual(InstructorFeedback.objects.count(), first)


class SeedDataProductTests(TestCase):
    """The Store's merchandise catalog.

    One seed, then a second over the top of it: the things worth pinning here
    are all about what a reseed does to a shop an admin has been working in.
    """

    def test_seeds_the_shop_and_leaves_an_admins_own_decisions_alone(self):
        seed_offline()

        self.assertEqual(
            ProductCategory.objects.count(), len(seed.PRODUCT_CATEGORY_DEFS)
        )
        self.assertEqual(Product.objects.count(), len(seed.PRODUCT_DEFS))
        # Every product landed in the section its def names.
        self.assertEqual(
            Product.objects.get(slug="build-your-legacy-tee").category.slug, "apparel"
        )
        self.assertEqual(
            ProductVariant.objects.count(),
            sum(len(definition["variants"]) for definition in seed.PRODUCT_DEFS),
        )
        # Every seeded product is on sale, so the shop is not empty on a fresh
        # environment.
        self.assertFalse(Product.objects.exclude(status=Status.PUBLISHED).exists())

        tee = Product.objects.get(slug="build-your-legacy-tee")
        self.assertTrue(tee.variants.filter(color="Black", size="M").exists())
        # `--skip-assets` is on here, so no photographs were copied — which is
        # what makes the "attach only when empty" rule below testable without
        # writing into MEDIA_ROOT.
        self.assertEqual(ProductImage.objects.count(), 0)

        # An admin's own product, their archiving of a seeded one, and their
        # own price edit all have to survive the next reseed. The price does
        # not: seeded copy is refreshed, the same rule drills and quests follow.
        hand_made = Product.objects.create(
            name="Alumni Hoodie",
            category=ProductCategory.objects.get(slug="apparel"),
            status=Status.PUBLISHED,
            base_price=60,
        )
        own_category = ProductCategory.objects.create(name="Headwear", order=99)
        mug = Product.objects.get(slug="coolnerdz-logo-mug")
        mug.status = Status.ARCHIVED
        mug.save(update_fields=["status"])
        tee.is_featured = False
        tee.save(update_fields=["is_featured"])
        tee_id = tee.id

        seed_offline()

        self.assertTrue(Product.objects.filter(id=hand_made.id).exists())
        # A category an admin added is not in the defs and must survive too.
        self.assertTrue(ProductCategory.objects.filter(id=own_category.id).exists())
        self.assertEqual(
            ProductCategory.objects.count(), len(seed.PRODUCT_CATEGORY_DEFS) + 1
        )
        mug.refresh_from_db()
        self.assertEqual(mug.status, Status.ARCHIVED)
        tee.refresh_from_db()
        self.assertEqual(tee.id, tee_id)
        self.assertFalse(tee.is_featured)
        self.assertEqual(
            Product.objects.count(), len(seed.PRODUCT_DEFS) + 1
        )
        self.assertEqual(
            ProductVariant.objects.count(),
            sum(len(definition["variants"]) for definition in seed.PRODUCT_DEFS),
        )


class SeedDataDeliveryModeTests(TestCase):
    """The client's three course types, demonstrated on five seeded courses.

    Self-paced needs no demo — it is the model default and what the other 330
    courses genuinely are — so what these pin is that the two cast types
    actually arrive, that they arrive on a reseed as well as a fresh seed, and
    that an admin's own choice is not overwritten when they do.
    """

    def _demo_codes(self):
        return [code for codes in seed.DEMO_DELIVERY_MODE_DEFS.values() for code in codes]

    def test_seeds_the_two_non_default_course_types(self):
        seed_offline()

        for mode, codes in seed.DEMO_DELIVERY_MODE_DEFS.items():
            for code in codes:
                course = Course.objects.get(code=code)
                self.assertEqual(course.delivery_mode, mode, code)
                self.assertEqual(course.intro_video_url, seed.YOUTUBE_DEMO_URL, code)

        # Everything else is self-paced, which is the truth about the catalog
        # rather than a gap: these are the AI courses the client already had.
        self.assertFalse(
            Course.objects.exclude(code__in=self._demo_codes())
            .exclude(delivery_mode=Course.DeliveryMode.SELF_PACED)
            .exists()
        )

    def test_read_and_watch_courses_carry_a_module_overview_video(self):
        """The per-module half of that type — a course cast to it with no
        module videos would be a label on an ordinary course."""
        seed_offline()

        for code in seed.DEMO_DELIVERY_MODE_DEFS[Course.DeliveryMode.READ_AND_WATCH]:
            modules = Module.objects.filter(course__code=code)
            self.assertTrue(modules.exists(), code)
            for module in modules:
                self.assertEqual(module.overview_video_url, seed.YOUTUBE_DEMO_URL, module.title)

        # And a teacher-led course gets none: its video is the course's own.
        for code in seed.DEMO_DELIVERY_MODE_DEFS[Course.DeliveryMode.TEACHER_LED]:
            self.assertFalse(
                Module.objects.filter(course__code=code)
                .exclude(overview_video_url="")
                .exists(),
                code,
            )

    def test_reseeding_keeps_an_admins_own_course_type_and_module_video(self):
        seed_offline()

        teacher_led_code = seed.DEMO_DELIVERY_MODE_DEFS[Course.DeliveryMode.TEACHER_LED][0]
        course = Course.objects.get(code=teacher_led_code)
        course.delivery_mode = Course.DeliveryMode.READ_AND_WATCH
        course.intro_video_url = "https://vimeo.com/76979871"
        course.save(update_fields=["delivery_mode", "intro_video_url"])

        read_and_watch_code = seed.DEMO_DELIVERY_MODE_DEFS[
            Course.DeliveryMode.READ_AND_WATCH
        ][0]
        module = Module.objects.filter(course__code=read_and_watch_code).first()
        module.overview_video_url = "https://vimeo.com/76979871"
        module.save(update_fields=["overview_video_url"])

        seed_offline()

        course.refresh_from_db()
        self.assertEqual(course.delivery_mode, Course.DeliveryMode.READ_AND_WATCH)
        self.assertEqual(course.intro_video_url, "https://vimeo.com/76979871")
        module.refresh_from_db()
        self.assertEqual(module.overview_video_url, "https://vimeo.com/76979871")

    def test_reseeding_casts_a_course_that_predates_the_field(self):
        """Every environment seeded before `delivery_mode` existed holds these
        five as self-paced with no video — the state this reproduces. Casting
        them through `defaults` alone would leave the demo invisible on every
        database that was not built from scratch, which is exactly why
        `_assign_course_thumbnail` writes on a reseed too."""
        seed_offline()

        code = seed.DEMO_DELIVERY_MODE_DEFS[Course.DeliveryMode.TEACHER_LED][0]
        Course.objects.filter(code=code).update(
            delivery_mode=Course.DeliveryMode.SELF_PACED, intro_video_url=""
        )

        seed_offline()

        course = Course.objects.get(code=code)
        self.assertEqual(course.delivery_mode, Course.DeliveryMode.TEACHER_LED)
        self.assertEqual(course.intro_video_url, seed.YOUTUBE_DEMO_URL)


class SeedDataProductAssetTests(TestCase):
    """What a real `python manage.py seeddata` leaves in the shop.

    `SeedDataProductTests` above runs with `--skip-assets`, which is what makes
    its "attach only when the gallery is empty" assertions meaningful but also
    means it never copies a photograph. This runs the command the way a server
    actually runs it, with only the *network* downloads stubbed — the product
    shots are shipped in the repository, so they are copied for real — and
    pins the whole shop: the categories, the products, their prices, their
    sections, their variants and their galleries.
    """

    def setUp(self):
        self._media = tempfile.TemporaryDirectory()
        self.addCleanup(self._media.cleanup)
        overrider = override_settings(MEDIA_ROOT=self._media.name)
        overrider.enable()
        self.addCleanup(overrider.disable)

        self._response = type(
            "Response", (), {"content": b"stub-bytes", "raise_for_status": lambda self: None}
        )

    def _seed(self):
        with patch.object(seed.requests, "get", return_value=self._response()):
            call_command("seeddata", noinput=True)

    def test_a_real_seed_fills_the_shop_with_its_photographs(self):
        self._seed()

        # The categories, in the order they appear in the store's rail.
        self.assertEqual(
            list(ProductCategory.objects.values_list("slug", flat=True)),
            [definition["slug"] for definition in seed.PRODUCT_CATEGORY_DEFS],
        )

        self.assertEqual(Product.objects.count(), len(seed.PRODUCT_DEFS))
        # Every product is on sale, so a fresh server has a shop rather than a
        # drawer full of drafts.
        self.assertFalse(Product.objects.exclude(status=Status.PUBLISHED).exists())

        expected_images = sum(len(d["images"]) for d in seed.PRODUCT_DEFS)
        expected_variants = sum(len(d["variants"]) for d in seed.PRODUCT_DEFS)
        self.assertEqual(ProductImage.objects.count(), expected_images)
        self.assertEqual(ProductVariant.objects.count(), expected_variants)

        for definition in seed.PRODUCT_DEFS:
            product = Product.objects.get(slug=definition["slug"])
            self.assertEqual(product.name, definition["name"])
            self.assertEqual(product.base_price, definition["base_price"])
            self.assertEqual(product.category.slug, definition["category"])
            self.assertEqual(product.images.count(), len(definition["images"]))
            self.assertEqual(product.variants.count(), len(definition["variants"]))

            # Every photograph is a real file on disk, not just a row naming
            # one — the whole point of shipping them in the repository.
            for image in product.images.all():
                self.assertTrue(image.image.name.startswith("product_images/seed/"))
                self.assertTrue(
                    default_storage.exists(image.image.name),
                    f"{definition['slug']} is missing {image.image.name}",
                )
                self.assertGreater(image.image.size, 0)

    def test_reseeding_does_not_duplicate_photographs_or_variants(self):
        self._seed()
        self._seed()

        self.assertEqual(
            ProductImage.objects.count(),
            sum(len(d["images"]) for d in seed.PRODUCT_DEFS),
        )
        self.assertEqual(
            ProductVariant.objects.count(),
            sum(len(d["variants"]) for d in seed.PRODUCT_DEFS),
        )
        self.assertEqual(ProductCategory.objects.count(), len(seed.PRODUCT_CATEGORY_DEFS))


class SeedDataAssetTests(TestCase):
    """Covers the download path with a stubbed HTTP client, so the assertions
    hold on a machine with no outbound network access."""

    def setUp(self):
        self._media = tempfile.TemporaryDirectory()
        self.addCleanup(self._media.cleanup)
        overrider = override_settings(MEDIA_ROOT=self._media.name)
        overrider.enable()
        self.addCleanup(overrider.disable)

    def _seed_with_assets(self):
        """A full seed with the network stubbed out. The portraits and course
        photographs are copied from the repository, so they are real either
        way; only the thumbnail/lesson downloads are faked."""
        response = type(
            "Response", (), {"content": b"stub-bytes", "raise_for_status": lambda self: None}
        )
        with patch.object(seed.requests, "get", return_value=response()):
            call_command("seeddata", noinput=True)

    def test_each_teacher_gets_the_portrait_named_after_them(self):
        """A portrait is matched to a teacher by name, not by their position in
        the seeding loop — position is what used to put a man's photograph on a
        woman's name."""
        self._seed_with_assets()

        for teacher in demo_teachers():
            expected = instructor_images.media_path(
                instructor_images.file_name_for(teacher.first_name, teacher.last_name)
            )
            self.assertEqual(teacher.profile.avatar.name, expected, teacher.email)

    def test_reseeding_keeps_a_photo_a_teacher_uploaded_themselves(self):
        """A teacher's own upload survives a reseed while one of ours is
        refreshed in place — the whole point of `is_seeded_avatar`."""
        self._seed_with_assets()

        mine, theirs = list(demo_teachers().order_by("pk")[:2])
        seeded_name = mine.profile.avatar.name
        theirs.profile.avatar = "avatars/their-own-headshot.jpg"
        theirs.profile.save()

        self._seed_with_assets()

        mine.profile.refresh_from_db()
        theirs.profile.refresh_from_db()
        self.assertEqual(mine.profile.avatar.name, seeded_name)
        self.assertEqual(theirs.profile.avatar.name, "avatars/their-own-headshot.jpg")

    def test_downloads_each_asset_once_and_attaches_it(self):
        response = type("Response", (), {"content": b"stub-bytes", "raise_for_status": lambda self: None})

        with patch.object(seed.requests, "get", return_value=response()) as mock_get:
            call_command("seeddata", noinput=True)

        # One request per thumbnail, plus one per shared lesson file — the PDF and
        # DOCX are fetched once each and reused across every PDF/DOCX lesson.
        # The course photographs, the advisory council's portraits and the
        # instructor portraits are shipped in the repository, so none of them
        # is a request.
        self.assertEqual(
            mock_get.call_count,
            sum(1 for url in seed.PROVIDER_THUMBNAILS.values() if url)
            + len(seed.LESSON_ASSET_URLS),
        )

        # Providers with no logo on file are seeded without a thumbnail by design.
        providers_with_logo = {
            name for name, url in seed.PROVIDER_THUMBNAILS.items() if url
        }
        for course_def in seed.COURSE_DEFS:
            if course_def["provider"] in providers_with_logo:
                course = Course.objects.get(code=course_def["code"])
                self.assertTrue(course.thumbnail, course.code)

        # Copied out of the repository rather than downloaded, so they are here
        # even on the stubbed-network run above.
        for teacher in demo_teachers():
            self.assertTrue(teacher.profile.avatar, teacher.email)

        # The shared demo files back a course that has no written curriculum.
        # An authored course's handout is generated per module, not downloaded,
        # and is covered by the test below.
        #
        # These two sets are currently EMPTY, and that is the correct result
        # rather than a gap: every def in COURSE_DEFS now either carries authored
        # curriculum or is `catalog_only` (which seeds no modules at all), so
        # `_create_modules` builds nothing on a default seed. The files are still
        # downloaded because the shell is what the next unwritten def gets, which
        # is how every pathway in this catalog started — so the rule being pinned
        # is the one that survives that: however many generated PDF/DOCX lessons
        # exist, they all share the ONE downloaded file rather than fetching
        # their own. A subset assertion holds in both states; an equality one
        # only held while something was unwritten.
        generated = Lesson.objects.exclude(module__course__code__in=seed.COURSE_CONTENT)
        pdf_files = set(
            generated.filter(content_type=Lesson.ContentType.PDF).values_list("file", flat=True)
        )
        doc_files = set(
            generated.filter(content_type=Lesson.ContentType.DOCUMENT).values_list(
                "file", flat=True
            )
        )
        self.assertLessEqual(pdf_files, {seed.LESSON_ASSET_PATHS["pdf"]})
        self.assertLessEqual(doc_files, {seed.LESSON_ASSET_PATHS["docx"]})
        self.assertFalse(
            Lesson.objects.filter(content_type=Lesson.ContentType.VIDEO).exclude(file="").exists()
        )

    def test_every_authored_module_gets_its_own_rendered_handout(self):
        """The written courses do not share the demo document: each module's
        worksheet is rendered from the same file that authored the module."""
        response = type("Response", (), {"content": b"stub-bytes", "raise_for_status": lambda self: None})

        with patch.object(seed.requests, "get", return_value=response()):
            call_command("seeddata", noinput=True)

        shared = set(seed.LESSON_ASSET_PATHS.values())
        seen = set()

        for code, modules_def in seed.COURSE_CONTENT.items():
            for order, module_def in enumerate(modules_def, start=1):
                lesson_def = next(
                    (
                        lesson
                        for lesson in module_def["lessons"]
                        if lesson["type"] in seed.AUTHORED_HANDOUT_TYPES
                    ),
                    None,
                )
                if lesson_def is None:
                    # A short-shape module: text-only, so there is no handout to
                    # render and nothing here to check.
                    continue
                lesson = Lesson.objects.get(
                    module__course__code=code, module__title=module_def["title"],
                    title=lesson_def["title"],
                )
                where = f"{code} / {module_def['title']}"

                self.assertEqual(
                    lesson.file.name, seed.handout_path(code, order, lesson_def["type"]), where
                )
                self.assertNotIn(lesson.file.name, shared, where)
                self.assertNotIn(lesson.file.name, seen, f"{where} shares a file with another module")
                seen.add(lesson.file.name)

                with lesson.file.open("rb") as handle:
                    content = handle.read()
                self.assertGreater(len(content), 1000, where)
                if lesson_def["type"] == Lesson.ContentType.PDF:
                    self.assertTrue(content.startswith(b"%PDF"), where)
                else:
                    # .docx is a zip container; PK is its signature.
                    self.assertTrue(content.startswith(b"PK"), where)

        self.assertEqual(
            len(seen),
            sum(
                1
                for modules_def in seed.COURSE_CONTENT.values()
                for module_def in modules_def
                if any(
                    lesson["type"] in seed.AUTHORED_HANDOUT_TYPES
                    for lesson in module_def["lessons"]
                )
            ),
        )

    def test_a_handout_that_cannot_be_rendered_does_not_abort_the_seed(self):
        response = type("Response", (), {"content": b"stub-bytes", "raise_for_status": lambda self: None})

        with patch.object(seed.requests, "get", return_value=response()):
            with patch.object(seed, "build_handout_pdf", side_effect=ValueError("boom")):
                call_command("seeddata", noinput=True)

        self.assertEqual(Course.objects.count(), len(seed.COURSE_DEFS))
        # The DOCX handouts still rendered; the PDF lessons simply have no file.
        self.assertTrue(
            Lesson.objects.filter(
                module__course__code__in=seed.COURSE_CONTENT,
                content_type=Lesson.ContentType.DOCUMENT,
            )
            .exclude(file="")
            .exists()
        )

    def test_a_failed_download_does_not_abort_the_seed(self):
        with patch.object(seed.requests, "get", side_effect=seed.requests.RequestException("boom")):
            call_command("seeddata", noinput=True)

        self.assertEqual(Course.objects.count(), len(seed.COURSE_DEFS))
        # The two shared lesson files are fetched over the network, so no
        # lesson carries one. (Handouts are *rendered* locally rather than
        # downloaded, so authored courses still have their files — which is
        # why this asserts on the downloaded pair rather than on `file`.)
        for path in seed.LESSON_ASSET_PATHS.values():
            self.assertFalse(Lesson.objects.filter(file=path).exists())
        # The course photographs are the exception, and the reason they ship in
        # the repository rather than being downloaded: a seed run on a server
        # with no outbound network still ends with a catalog that has pictures.
        # This used to assert the opposite, back when a thumbnail could only
        # come from a download.
        self.assertEqual(
            Course.objects.exclude(thumbnail="").count(), len(seed.COURSE_DEFS)
        )


class SeedDataQuestTests(TestCase):
    """The Daily Quest catalog seeds like every other upsert here: it adds and
    refreshes the seeded set, and never removes anything else."""

    def test_seeds_the_starter_quest_catalog(self):
        seed_offline()

        self.assertEqual(Quest.objects.count(), len(seed.QUEST_DEFS))
        self.assertTrue(Quest.objects.filter(title="Audit your last 30 posts").exists())

    def test_reseeding_preserves_hand_made_quests_and_student_progress(self):
        seed_offline()

        hand_made = Quest.objects.create(
            title="Admin-authored quest", instructions="Added through the portal.", points_reward=5
        )
        student = User.objects.filter(role=User.Roles.STUDENT).first()
        seeded = Quest.objects.get(title="Audit your last 30 posts")
        assignment = DailyQuestAssignment.objects.create(
            student=student,
            quest=seeded,
            assigned_date="2026-01-01",
            status=DailyQuestAssignment.AssignmentStatus.COMPLETED,
            points_awarded=15,
        )

        seed_offline()

        self.assertTrue(Quest.objects.filter(pk=hand_made.pk).exists())
        self.assertTrue(Quest.objects.filter(pk=seeded.pk).exists())
        assignment.refresh_from_db()
        self.assertEqual(assignment.points_awarded, 15)
        self.assertEqual(assignment.status, DailyQuestAssignment.AssignmentStatus.COMPLETED)


class SeedDataRewardTests(TestCase):
    """The rewards catalog seeds like every other upsert here: it adds and
    refreshes the seeded set, and never removes anything else."""

    def test_seeds_the_starter_reward_catalog(self):
        seed_offline()

        self.assertEqual(Reward.objects.count(), len(seed.REWARD_DEFS))
        for reward_def in seed.REWARD_DEFS:
            reward = Reward.objects.get(name=reward_def["name"])
            self.assertEqual(reward.points_required, reward_def["points_required"])
            self.assertEqual(reward.fulfillment_type, reward_def["fulfillment_type"])
            self.assertEqual(reward.status, Status.ACTIVE)

    def test_a_session_reward_carries_the_duration_its_scheduling_needs(self):
        """`schedule_redemption` derives a fulfillment's end_time from the
        reward's duration_minutes, so a SCHEDULED_SESSION reward without one
        books a session with no end."""
        seed_offline()

        for reward in Reward.objects.filter(
            fulfillment_type=Reward.FulfillmentType.SCHEDULED_SESSION
        ):
            self.assertTrue(reward.duration_minutes, reward.name)

    def test_reseeding_preserves_hand_made_rewards_and_redemption_history(self):
        seed_offline()

        hand_made = Reward.objects.create(name="Admin-authored reward", points_required=50)
        student = User.objects.filter(role=User.Roles.STUDENT).first()
        seeded = Reward.objects.get(name=seed.REWARD_DEFS[0]["name"])
        redemption = RewardRedemption.objects.create(
            student=student, reward=seeded, points_cost=seeded.points_required
        )

        seed_offline()

        self.assertTrue(Reward.objects.filter(pk=hand_made.pk).exists())
        redemption.refresh_from_db()
        self.assertEqual(redemption.reward_id, seeded.pk)
        self.assertEqual(redemption.points_cost, seed.REWARD_DEFS[0]["points_required"])

    def test_reseeding_leaves_a_deactivated_reward_deactivated(self):
        """Reward uses Status rather than a boolean precisely so an admin can
        retire one without losing its redemption history — a reseed that
        switched it back on would undo that silently."""
        seed_offline()
        seeded = Reward.objects.get(name=seed.REWARD_DEFS[0]["name"])
        seeded.status = Status.ARCHIVED
        seeded.save(update_fields=["status"])

        seed_offline()

        seeded.refresh_from_db()
        self.assertEqual(seeded.status, Status.ARCHIVED)


class SeedDataWarRoomLiveTests(TestCase):
    def test_seeds_the_speaker_roster_and_session_series(self):
        seed_offline()

        self.assertEqual(SessionSpeaker.objects.count(), len(seed.SPEAKER_DEFS))
        self.assertEqual(LiveSession.objects.count(), len(seed.LIVE_SESSION_DEFS))

        # One finished session with a recording, two still ahead of it.
        past = LiveSession.objects.get(title="Mistakes I Made Posting Online")
        self.assertTrue(past.recording_url)
        self.assertTrue(past.recap)
        self.assertEqual([s.name for s in past.speakers.all()], ["Deshawn Carter"])

        upcoming = LiveSession.objects.get(title="Building Your Brand in High School")
        self.assertEqual(upcoming.speakers.count(), 2)
        self.assertIn("What worked for me in high school", upcoming.talking_points)

    def test_reseeding_never_moves_an_already_scheduled_session(self):
        """A session students may have RSVP'd to must keep its time — sending
        people to the wrong hour would be worse than stale copy."""
        seed_offline()
        session = LiveSession.objects.get(title="Building Your Brand in High School")
        session.scheduled_at = session.scheduled_at + timedelta(days=3)
        session.save(update_fields=["scheduled_at"])
        rescheduled_to = session.scheduled_at

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(session.scheduled_at, rescheduled_to)
        self.assertEqual(LiveSession.objects.count(), len(seed.LIVE_SESSION_DEFS))

    def test_seeded_sessions_run_on_this_platforms_own_room(self):
        """A seeded session that nobody can join demonstrates nothing — the
        card would read "Link coming soon" forever."""
        seed_offline()

        for session in LiveSession.objects.all():
            self.assertEqual(
                session.meeting_method, LiveSession.MeetingMethod.AGORA
            )
            self.assertTrue(session.channel_name)

        # Every session gets a channel of its own: an Agora channel is
        # joinable by anyone holding a token for it, so two sessions sharing
        # one would be a way into the wrong room.
        channels = LiveSession.objects.values_list("channel_name", flat=True)
        self.assertEqual(len(set(channels)), len(channels))

    def test_reseeding_moves_an_unjoinable_seeded_session_onto_our_room(self):
        """Seeded before War Room Live ran here, and never touched since: a
        Zoom session with no Zoom link is one nobody can join and nobody
        deliberately created."""
        seed_offline()
        session = LiveSession.objects.get(title="Landing Your First Local Sponsor")
        LiveSession.objects.filter(pk=session.pk).update(
            meeting_method=LiveSession.MeetingMethod.ZOOM, meeting_url=None
        )

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(session.meeting_method, LiveSession.MeetingMethod.AGORA)

    def test_reseeding_never_overrules_a_real_join_link(self):
        """An admin who pasted a Zoom link, or picked another platform, has
        made a decision a reseed must leave alone."""
        seed_offline()
        session = LiveSession.objects.get(title="Landing Your First Local Sponsor")
        LiveSession.objects.filter(pk=session.pk).update(
            meeting_method=LiveSession.MeetingMethod.ZOOM,
            meeting_url="https://zoom.us/j/55555",
        )

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(session.meeting_method, LiveSession.MeetingMethod.ZOOM)
        self.assertEqual(session.meeting_url, "https://zoom.us/j/55555")

    def test_reseeding_preserves_hand_made_sessions_and_speakers(self):
        seed_offline()
        hand_made = LiveSession.objects.create(
            title="Admin-scheduled AMA", scheduled_at=timezone.now() + timedelta(days=5)
        )
        guest = SessionSpeaker.objects.create(name="Guest Coach")

        seed_offline()

        self.assertTrue(LiveSession.objects.filter(pk=hand_made.pk).exists())
        self.assertTrue(SessionSpeaker.objects.filter(pk=guest.pk).exists())


class SeedDataLiveClassTests(TestCase):
    """The demo classes in `class_sessions`.

    They exist so both halves of the feature have something to exercise the
    moment a server is seeded — including the states that are awkward to
    produce by hand: a class live right now, one whose host door is open
    while its students' is still shut, a cancelled one, and finished ones
    with and without a register.
    """

    LIVE_NOW = "Live Workshop: Building Your First OKR Sheet"
    UPCOMING_SOON = "Capstone Clinic: Your Post-Career Venture, Out Loud"
    CANCELLED = "Guest Session: An Admissions Officer Answers"
    FINISHED_WITH_REGISTER = "Office Hours: Time & Energy Management"
    FINISHED_EMPTY = "Content Monetization Walkthrough"

    def test_every_class_is_hosted_by_an_instructor_of_its_own_course(self):
        """Hosting is resolved from the course's instructor list, not from
        `session.teacher` — a seeded class whose teacher does not instruct its
        course could never actually be opened."""
        seed_offline()

        self.assertEqual(ClassSession.objects.count(), len(seed.CLASS_SESSION_DEFS))

        hosts = Counter()
        for session in ClassSession.objects.select_related("course", "teacher"):
            self.assertTrue(
                is_course_instructor(session.teacher, session.course), session.title
            )
            hosts[session.teacher.email] += 1

        # Teachers are dealt out to courses by list index, so this also pins
        # the course codes in CLASS_SESSION_DEFS to particular teachers:
        # reordering COURSE_DEFS moves them, and this is what says so. Every
        # demo teacher hosts something, because signing in as any of them and
        # finding an empty timetable is the thing this data exists to prevent.
        self.assertEqual(
            dict(hosts),
            {
                "teacher1@example.com": 3,
                "teacher2@example.com": 3,
                "teacher3@example.com": 3,
                "teacher4@example.com": 2,
                "teacher5@example.com": 2,
                "teacher6@example.com": 2,
                "teacher7@example.com": 2,
                "teacher8@example.com": 2,
                "teacher9@example.com": 2,
            },
        )

    def test_no_demo_teacher_is_double_booked(self):
        """Seeding writes rows directly, so `assert_no_clash` never runs here.

        Defs for *different* teachers overlap on purpose — several classes
        have to be live at once — so what has to hold is the narrower rule:
        no teacher is ever in two rooms at the same hour. Checked against the
        seeded rows rather than the defs, because it is the course→teacher
        mapping (which a catalog reorder moves) that decides it.
        """
        seed_offline()

        by_teacher = defaultdict(list)
        for session in ClassSession.objects.select_related("teacher"):
            ends_at = session.scheduled_at + timedelta(minutes=session.duration_minutes)
            by_teacher[session.teacher.email].append(
                (session.scheduled_at, ends_at, session.title)
            )

        for email, slots in by_teacher.items():
            slots.sort()
            for earlier, later in zip(slots, slots[1:]):
                self.assertLessEqual(
                    earlier[1],
                    later[0],
                    f"{email} hosts {earlier[2]!r} and {later[2]!r} at the same time",
                )

    def test_covers_live_upcoming_cancelled_and_finished_states(self):
        seed_offline()
        student = User.objects.get(email="student1@example.com")

        live = ClassSession.objects.get(title=self.LIVE_NOW)
        self.assertEqual(class_services.live_state(live), class_services.LIVE)
        self.assertTrue(class_services.can_join_now(live, student))

        # Due in forty minutes. Both doors stand at the scheduled start, so
        # this one is shut to its host exactly as it is to the students.
        soon = ClassSession.objects.get(title=self.UPCOMING_SOON)
        self.assertEqual(class_services.live_state(soon), class_services.UPCOMING)
        self.assertFalse(class_services.can_join_now(soon, student))
        self.assertFalse(class_services.can_join_now(soon, soon.teacher))

        cancelled = ClassSession.objects.get(title=self.CANCELLED)
        self.assertEqual(cancelled.status, ClassSession.SessionStatus.CANCELLED)
        self.assertTrue(cancelled.cancellation_reason)
        self.assertEqual(class_services.live_state(cancelled), class_services.CANCELLED)

        finished = ClassSession.objects.get(title=self.FINISHED_WITH_REGISTER)
        self.assertEqual(class_services.live_state(finished), class_services.ENDED)

    def test_a_finished_class_has_an_honest_register(self):
        seed_offline()

        finished = ClassSession.objects.get(title=self.FINISHED_WITH_REGISTER)
        attendance = finished.attendances.all()
        # The four demo students the def asks for, plus the host.
        self.assertEqual(attendance.count(), 5)
        self.assertEqual(
            attendance.filter(role=ClassSessionAttendance.ParticipantRole.HOST).count(), 1
        )
        # A reconnection and a laptop closed without ever reporting a leave —
        # both are what the real data looks like.
        self.assertTrue(attendance.filter(join_count=2).exists())
        self.assertTrue(attendance.filter(left_at__isnull=True).exists())

        # And a finished class nobody turned up to, for the empty state.
        self.assertEqual(
            ClassSession.objects.get(title=self.FINISHED_EMPTY).attendances.count(), 0
        )

    def test_enrols_a_roster_on_every_course_that_carries_a_class(self):
        seed_offline()

        for code in {d["course_code"] for d in seed.CLASS_SESSION_DEFS}:
            self.assertEqual(
                Enrollment.objects.filter(
                    course__code=code,
                    status=Enrollment.EnrollmentStatus.ACTIVE,
                    student__email__startswith="student",
                ).count(),
                seed.CLASS_DEMO_STUDENT_COUNT,
                code,
            )

        # Which is what makes every seeded class visible to a demo student.
        student = User.objects.get(email="student1@example.com")
        self.assertEqual(
            class_services.student_sessions(student).count(), len(seed.CLASS_SESSION_DEFS)
        )

    def test_no_teacher_is_ever_double_booked(self):
        """The defs are laid out so they never overlap — a clash would only
        surface later, as a rejected edit to a class that seeded fine."""
        seed_offline()

        for session in ClassSession.objects.filter(
            status=ClassSession.SessionStatus.SCHEDULED
        ):
            try:
                class_services.assert_no_clash(
                    teacher=session.teacher,
                    scheduled_at=session.scheduled_at,
                    duration_minutes=session.duration_minutes,
                    exclude_pk=session.pk,
                )
            except SessionScheduleError as error:
                self.fail(f"{session.title}: {error}")

    def test_reseeding_repositions_a_class_nobody_joined(self):
        """Their whole value is being relative to now — a "live now" demo
        class left three weeks in the past is worth nothing."""
        seed_offline()
        session = ClassSession.objects.get(title=self.LIVE_NOW)
        ClassSession.objects.filter(pk=session.pk).update(
            scheduled_at=session.scheduled_at - timedelta(days=30)
        )

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(class_services.live_state(session), class_services.LIVE)
        self.assertEqual(ClassSession.objects.count(), len(seed.CLASS_SESSION_DEFS))

    def test_reseeding_moves_a_finished_class_register_and_all(self):
        """A repositioned class takes its register with it — otherwise a
        finished class reseeded a week forward shows people who arrived
        before it started."""
        seed_offline()
        session = ClassSession.objects.get(title=self.FINISHED_WITH_REGISTER)
        ClassSession.objects.filter(pk=session.pk).update(
            scheduled_at=session.scheduled_at - timedelta(days=40)
        )
        for attendance in session.attendances.all():
            ClassSessionAttendance.objects.filter(pk=attendance.pk).update(
                first_joined_at=attendance.first_joined_at - timedelta(days=40),
                last_joined_at=attendance.last_joined_at - timedelta(days=40),
            )

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(class_services.live_state(session), class_services.ENDED)
        for attendance in session.attendances.all():
            self.assertGreaterEqual(
                attendance.first_joined_at, session.scheduled_at - timedelta(minutes=10)
            )
            self.assertLessEqual(
                attendance.first_joined_at,
                session.scheduled_at + timedelta(minutes=session.duration_minutes),
            )

    def test_reseeding_never_moves_a_class_a_real_participant_joined(self):
        """A non-demo attendance row is evidence a real person was told to be
        in that room at that hour: moving the class would falsify the register
        and send them somewhere else."""
        seed_offline()
        session = ClassSession.objects.get(title=self.UPCOMING_SOON)
        real_student = User.objects.create(
            username="real.student@school.example",
            email="real.student@school.example",
            first_name="Real",
            last_name="Student",
            role=User.Roles.STUDENT,
            is_verified=True,
        )
        joined_at = timezone.now()
        ClassSessionAttendance.objects.create(
            session=session,
            user=real_student,
            first_joined_at=joined_at,
            last_joined_at=joined_at,
        )
        slot = session.scheduled_at

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(session.scheduled_at, slot)

    def test_a_demo_account_joining_does_not_cost_the_next_reseed_its_live_class(self):
        """Opening the demo classroom is the testing this data exists for —
        it must not be what stops the command handing back a live class."""
        seed_offline()
        session = ClassSession.objects.get(title=self.LIVE_NOW)
        joined_at = timezone.now()
        ClassSessionAttendance.objects.create(
            session=session,
            user=User.objects.get(email="teacher1@example.com"),
            role=ClassSessionAttendance.ParticipantRole.HOST,
            first_joined_at=joined_at,
            last_joined_at=joined_at,
        )
        ClassSession.objects.filter(pk=session.pk).update(
            scheduled_at=session.scheduled_at - timedelta(days=30)
        )

        seed_offline()

        session.refresh_from_db()
        self.assertEqual(class_services.live_state(session), class_services.LIVE)

    def test_reseeding_preserves_a_class_a_teacher_scheduled_by_hand(self):
        seed_offline()
        hand_made = ClassSession.objects.create(
            course=Course.objects.get(code="CEO-101"),
            teacher=User.objects.get(email="teacher1@example.com"),
            title="Admin-scheduled catch-up",
            scheduled_at=timezone.now() + timedelta(days=9),
        )

        seed_offline()

        self.assertTrue(ClassSession.objects.filter(pk=hand_made.pk).exists())
        self.assertEqual(
            ClassSession.objects.count(), len(seed.CLASS_SESSION_DEFS) + 1
        )


class SeedDataWargamerTests(TestCase):
    """The LS-302 catalog upserts by scenario code like every other catalog
    here; the demo runs exist only so a fresh environment has something on
    every Tactical Wargamer screen."""

    def test_seeds_the_scenario_catalog_by_code(self):
        seed_offline()

        self.assertEqual(RolePlayScenario.objects.count(), len(seed.ROLEPLAY_SCENARIO_DEFS))
        scenario = RolePlayScenario.objects.get(code="LS-302-S1")
        self.assertEqual(scenario.persona, RolePlayScenario.Persona.GUILT_TRIP)
        self.assertTrue(scenario.opening_message)
        self.assertTrue(scenario.ideal_boundary)

    def test_every_persona_is_represented_so_all_four_are_testable(self):
        seed_offline()

        personas = set(RolePlayScenario.objects.values_list("persona", flat=True))
        self.assertEqual(personas, set(RolePlayScenario.Persona.values))

    def test_demo_runs_cover_every_state_the_ui_renders(self):
        seed_offline()

        statuses = set(RolePlaySession.objects.values_list("status", flat=True))
        self.assertEqual(
            statuses,
            {
                RolePlaySession.SessionStatus.COMPLETED,
                RolePlaySession.SessionStatus.IN_PROGRESS,
                RolePlaySession.SessionStatus.ABANDONED,
                RolePlaySession.SessionStatus.EVALUATING,
            },
        )
        self.assertEqual(RolePlaySession.objects.count(), len(seed.ROLEPLAY_RUN_DEFS))
        self.assertTrue(RolePlaySession.objects.filter(passed=True).exists())
        self.assertTrue(RolePlaySession.objects.filter(passed=False, overall_score__isnull=False).exists())
        self.assertTrue(RolePlaySession.objects.filter(used_fabricated_excuse=True).exists())

    def test_a_demo_transcript_opens_on_the_scenarios_own_authored_line(self):
        seed_offline()

        session = RolePlaySession.objects.filter(
            scenario__code="LS-302-S1", status=RolePlaySession.SessionStatus.COMPLETED
        ).first()
        opening = session.turns.order_by("order").first()

        self.assertEqual(opening.order, 0)
        self.assertEqual(opening.speaker, RolePlayTurn.Speaker.COUNTERPART)
        self.assertEqual(opening.content, session.scenario.opening_message)

    def test_a_demo_score_is_derived_the_same_way_evaluate_session_derives_it(self):
        seed_offline()

        for session in RolePlaySession.objects.filter(
            status=RolePlaySession.SessionStatus.COMPLETED
        ):
            expected = round(
                (
                    session.time_to_boundary_score
                    + session.tone_control_score
                    + session.deflection_to_policy_score
                )
                / 3
            )
            self.assertEqual(session.overall_score, expected)
            self.assertEqual(
                session.passed,
                session.overall_score >= settings.ROLEPLAY_PASS_SCORE_PERCENT,
            )

    def test_a_demo_pass_is_paid_through_the_shared_ledger(self):
        seed_offline()

        passed = RolePlaySession.objects.filter(passed=True).first()
        transaction = PointsTransaction.objects.get(roleplay_session=passed)

        self.assertEqual(transaction.amount, passed.points_awarded)
        self.assertEqual(
            transaction.transaction_type, PointsTransaction.TransactionType.ROLEPLAY_REWARD
        )
        # The balance is what the student actually sees, so it has to match
        # the sum of what the seeded runs claim to have paid them.
        account = StudentPointsAccount.objects.get(student=passed.student)
        their_paid_runs = RolePlaySession.objects.filter(student=passed.student, passed=True)
        self.assertEqual(
            account.balance, sum(their_paid_runs.values_list("points_awarded", flat=True))
        )

    def test_a_failed_run_is_scored_but_never_paid(self):
        seed_offline()

        failed = RolePlaySession.objects.filter(
            status=RolePlaySession.SessionStatus.COMPLETED, passed=False
        ).first()

        self.assertIsNotNone(failed.overall_score)
        self.assertEqual(failed.points_awarded, 0)
        self.assertFalse(PointsTransaction.objects.filter(roleplay_session=failed).exists())

    def test_reseeding_never_duplicates_a_run_or_pays_twice(self):
        seed_offline()
        before = RolePlaySession.objects.count()
        balances = dict(StudentPointsAccount.objects.values_list("student_id", "balance"))

        seed_offline()

        self.assertEqual(RolePlaySession.objects.count(), before)
        self.assertEqual(
            dict(StudentPointsAccount.objects.values_list("student_id", "balance")), balances
        )

    def test_reseeding_preserves_hand_made_scenarios_and_real_runs(self):
        seed_offline()

        hand_made = RolePlayScenario.objects.create(
            code="LS-302-X1",
            title="Added through the portal",
            relationship=RolePlayScenario.Relationship.FAMILY,
            pressure_type=RolePlayScenario.PressureType.TIME,
            key_skill="Time boundaries",
            counterpart_role="An aunt",
            setup="Something an admin wrote.",
            opening_message="Come on, just this once.",
            exercise="Say no.",
        )
        student = User.objects.filter(role=User.Roles.STUDENT).last()
        seeded = RolePlayScenario.objects.get(code="LS-302-S6")
        real_run = RolePlaySession.objects.create(
            student=student,
            scenario=seeded,
            persona=seeded.persona,
            status=RolePlaySession.SessionStatus.COMPLETED,
            started_at=timezone.now(),
            overall_score=91,
            passed=True,
            points_awarded=60,
        )

        seed_offline()

        self.assertTrue(RolePlayScenario.objects.filter(pk=hand_made.pk).exists())
        real_run.refresh_from_db()
        self.assertEqual(real_run.overall_score, 91)
        self.assertEqual(real_run.points_awarded, 60)

    def test_fresh_rebuilds_the_demo_runs_from_scratch(self):
        seed_offline()
        seed_offline_fresh()

        self.assertEqual(RolePlaySession.objects.count(), len(seed.ROLEPLAY_RUN_DEFS))
        self.assertEqual(RolePlayScenario.objects.count(), len(seed.ROLEPLAY_SCENARIO_DEFS))


class ReseedPreservesUploadedMediaTests(TestCase):
    """A reseed must never take away a video an admin uploaded or linked.

    The command is an upsert, not a rebuild, and the one thing an admin adds
    through the portal that a seed def has no opinion about is media: a
    course's introduction, a pathway's, and a module's overview. Each is
    checked in both of its halves (a pasted link and an uploaded file),
    because they are separate columns and a guard that reads only one of them
    protects only half the admins.
    """

    def _upload(self):
        return SimpleUploadedFile("intro.mp4", b"not really a video", content_type="video/mp4")

    def test_reseeding_keeps_a_course_intro_video(self):
        seed_offline()
        # A course the demo casts (CEO-101 is teacher-led) and one it does
        # not, since the two reach different code paths.
        linked = Course.objects.get(code="STU-102")
        linked.intro_video_url = "https://example.com/my-own-intro"
        linked.save(update_fields=["intro_video_url"])

        uploaded = Course.objects.get(code="CEO-101")
        uploaded.intro_video_url = ""
        uploaded.intro_video_file = self._upload()
        uploaded.save(update_fields=["intro_video_url", "intro_video_file"])

        seed_offline()

        linked.refresh_from_db()
        uploaded.refresh_from_db()
        self.assertEqual(linked.intro_video_url, "https://example.com/my-own-intro")
        self.assertTrue(uploaded.intro_video_file)
        self.assertEqual(uploaded.intro_video_url, "")

    def test_reseeding_keeps_a_pathway_intro_video(self):
        seed_offline()
        linked = Pathway.objects.get(name="The Coaching Pathway")
        linked.intro_video_url = "https://example.com/pathway-intro"
        linked.save(update_fields=["intro_video_url"])

        uploaded = Pathway.objects.get(name="The Parent Pathway")
        uploaded.intro_video_file = self._upload()
        uploaded.save(update_fields=["intro_video_file"])

        seed_offline()

        linked.refresh_from_db()
        uploaded.refresh_from_db()
        self.assertEqual(linked.intro_video_url, "https://example.com/pathway-intro")
        self.assertTrue(uploaded.intro_video_file)

    def test_reseeding_keeps_a_module_overview_video(self):
        seed_offline()
        module = Module.objects.filter(course__code="LS-101").first()
        self.assertIsNotNone(module)
        module.overview_video_url = "https://example.com/module-overview"
        module.save(update_fields=["overview_video_url"])

        seed_offline()

        module.refresh_from_db()
        self.assertEqual(module.overview_video_url, "https://example.com/module-overview")

    def test_reseeding_keeps_a_video_an_admin_added_to_an_authored_lesson(self):
        """`_create_authored_lesson` used to write `video_url=None` into the
        update defaults, so a video an admin added to a seeded lesson was
        cleared on every single run."""
        seed_offline()
        lesson = Lesson.objects.filter(
            module__course__code="PAR-101", content_type=Lesson.ContentType.TEXT
        ).first()
        self.assertIsNotNone(lesson)
        lesson.video_url = "https://example.com/our-own-lesson-video"
        lesson.save(update_fields=["video_url"])

        seed_offline()

        lesson.refresh_from_db()
        self.assertEqual(lesson.video_url, "https://example.com/our-own-lesson-video")
        # The prose is still refreshed from the def — only the video is spared.
        self.assertTrue(lesson.content_data)

    def test_reseeding_keeps_a_pathway_an_admin_renamed(self):
        """A rename used to make a seeded pathway invisible to its own def:
        `_reset_catalog` deleted it as stale and `_seed_pathways` built an
        empty replacement, so the intro video, the artwork and every
        hand-attached course went with it."""
        seed_offline()
        pathway = Pathway.objects.get(name="The Parent Pathway")
        pathway_id = pathway.pk
        pathway.name = "Our Parent Programme"
        pathway.intro_video_url = "https://example.com/parent-intro"
        pathway.save(update_fields=["name", "intro_video_url"])
        course_ids = set(pathway.pathway_courses.values_list("course_id", flat=True))

        seed_offline()

        self.assertTrue(Pathway.objects.filter(pk=pathway_id).exists())
        pathway.refresh_from_db()
        self.assertEqual(pathway.intro_video_url, "https://example.com/parent-intro")
        self.assertEqual(
            set(pathway.pathway_courses.values_list("course_id", flat=True)), course_ids
        )
        # Exactly one row, not the original plus a rebuilt twin.
        self.assertEqual(
            Pathway.objects.filter(is_custom=False, slug=pathway.slug).count(), 1
        )
        # The sheet owns the name, so it is restored rather than duplicated.
        self.assertEqual(pathway.name, "The Parent Pathway")

    def test_reseeding_keeps_pathway_copy_an_admin_owns(self):
        """The def says nothing about these, so neither does the reseed."""
        seed_offline()
        pathway = Pathway.objects.get(name="The Coaching Pathway")
        pathway.purpose = "Written by us"
        pathway.who_is_for = ["Our own audience note"]
        pathway.duration_weeks = 30
        pathway.save(update_fields=["purpose", "who_is_for", "duration_weeks"])

        seed_offline()

        pathway.refresh_from_db()
        self.assertEqual(pathway.purpose, "Written by us")
        self.assertEqual(pathway.who_is_for, ["Our own audience note"])
        self.assertEqual(pathway.duration_weeks, 30)
