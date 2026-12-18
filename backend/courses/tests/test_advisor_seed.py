"""The advisory council: the two copies of the roster agreeing, and `syncadvisors`.

The council reaches students by two routes: the public homepage renders a
static list (`frontend/src/data/advisoryCouncil.js`), and the student portal's
advisor picker reads the database, which `syncadvisors` fills from
`_advisor_defs.ADVISOR_DEFS`. The duplication is deliberate — a marketing page
that waited on an API call to render its advisory section would render an empty
one — and these tests are what stop the two drifting into two different
rosters, which is the kind of failure nobody sees until a visitor asks why the
advisor on the homepage is not in the portal.

The rest pins the rules that exist because these are **real people**: an
admin's corrections survive a re-run, and a photograph is never put on an
advisor the directory did not confirm one for.

`manage.py syncadvisors` is now the only thing that writes these accounts, so
`SyncAdvisorsCommandTests` builds its own fixture with `--skip-assets` (which
creates every account and stores no portrait) rather than leaning on a seed
command.
"""

import json
import re
import tempfile
from io import StringIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings

from advisor.council import definition_for
from advisor.models import AdvisorInquiry
from courses.management.commands._advisor_defs import (
    ADVISOR_DEFS,
    ASSET_DIR,
    advisor_email,
    legacy_advisor_emails,
    advisor_headline,
    advisor_skills,
    is_seeded_advisor_avatar,
)
from instructors.models import InstructorProfile
from messaging.services import advisor_queryset

User = get_user_model()

COUNCIL_FILE = (
    Path(__file__).resolve().parents[3]
    / "frontend"
    / "src"
    / "data"
    / "advisoryCouncil.js"
)


def _frontend_council():
    """The council as the homepage holds it: [(slug, name, topic, photo)].

    Read with a regex rather than a JS parser, because the file is hand-written
    ES module source with template literals in it and there is no JavaScript
    runtime in the test environment. Each advisor's four facts are pulled from
    their own object literal, and `test_the_frontend_file_is_readable` fails
    loudly if a reformat ever puts them out of reach — a silently empty parse
    would make every comparison below pass against nothing.
    """
    source = COUNCIL_FILE.read_text(encoding="utf-8")
    body = source.split("export const ADVISORY_COUNCIL = [", 1)[-1]
    entries = []
    for block in re.split(r"\n  \{\n", body)[1:]:
        def field(name):
            match = re.search(rf'^\s*{name}: (.+?),$', block, re.MULTILINE)
            if match is None:
                return None
            raw = match.group(1)
            return None if raw == "null" else json.loads(raw)

        entries.append(
            (field("slug"), field("name"), field("topic"), field("photo"))
        )
    return entries


class CouncilAlignmentTests(SimpleTestCase):
    def test_the_frontend_file_is_readable(self):
        """The parse above must actually find people, or every other test here
        compares two empty lists and passes."""
        council = _frontend_council()
        self.assertEqual(len(council), len(ADVISOR_DEFS))
        self.assertTrue(all(slug for slug, _, _, _ in council))

    def test_the_homepage_and_the_seed_hold_the_same_roster(self):
        from_frontend = [(slug, name) for slug, name, _, _ in _frontend_council()]
        from_seed = [
            (d["slug"], f"{d['first_name']} {d['last_name']}") for d in ADVISOR_DEFS
        ]
        self.assertEqual(from_frontend, from_seed)

    def test_the_two_agree_on_every_advisor_category(self):
        """An advisor whose category is unconfirmed carries None in both —
        inventing one on either side is what this is here to catch."""
        from_frontend = {slug: topic for slug, _, topic, _ in _frontend_council()}
        from_seed = {d["slug"]: d["category"] for d in ADVISOR_DEFS}
        self.assertEqual(from_frontend, from_seed)

    def test_the_two_agree_on_who_has_a_photograph(self):
        from_frontend = {
            slug: bool(photo) for slug, _, _, photo in _frontend_council()
        }
        from_seed = {d["slug"]: bool(d["image"]) for d in ADVISOR_DEFS}
        self.assertEqual(from_frontend, from_seed)

    def test_every_named_photograph_is_actually_in_the_repository(self):
        """Both copies name files rather than carrying them, so a renamed or
        forgotten portrait is a blank card on one surface and a broken image
        on the other."""
        for definition in ADVISOR_DEFS:
            if not definition["image"]:
                continue
            with self.subTest(advisor=definition["slug"]):
                self.assertTrue((ASSET_DIR / definition["image"]).exists())
                self.assertTrue(
                    (
                        COUNCIL_FILE.parents[2]
                        / "public"
                        / "images"
                        / "advisors"
                        / definition["image"]
                    ).exists()
                )

    def test_a_photograph_is_named_after_its_advisor(self):
        """The file name is the slug, which is what makes a photograph against
        the wrong name visible in a diff rather than only on the page."""
        for definition in ADVISOR_DEFS:
            if definition["image"]:
                with self.subTest(advisor=definition["slug"]):
                    self.assertEqual(definition["image"], f"{definition['slug']}.jpg")

    def test_slugs_and_emails_are_unique(self):
        slugs = [d["slug"] for d in ADVISOR_DEFS]
        self.assertEqual(len(slugs), len(set(slugs)))
        emails = [advisor_email(slug) for slug in slugs]
        self.assertEqual(len(emails), len(set(emails)))

    def test_the_placeholder_addresses_are_on_our_own_domain(self):
        """These stand in for addresses the client has not supplied. The
        guarantee that matters is that mail cannot reach somebody who merely
        happens to own a domain we invented, so they sit under the
        programme's own. An advisor whose real address the client *did* give
        us carries it on the def and is keyed on that instead."""
        for definition in ADVISOR_DEFS:
            with self.subTest(advisor=definition["slug"]):
                email = advisor_email(definition["slug"])
                if definition.get("email"):
                    self.assertEqual(email, definition["email"])
                else:
                    self.assertTrue(email.endswith("@advisors.coolnerdz.com"))

    def test_an_advisor_is_never_left_behind_on_an_old_domain(self):
        """A legacy address has to be one this advisor really held and never
        the one they hold now, or the rename in `_seed_advisors` would move
        the wrong account — or move an account onto itself."""
        every_current = {advisor_email(d["slug"]) for d in ADVISOR_DEFS}
        for definition in ADVISOR_DEFS:
            slug = definition["slug"]
            written_down = set(definition.get("legacy_emails") or [])
            for legacy in legacy_advisor_emails(slug):
                with self.subTest(advisor=slug, legacy=legacy):
                    self.assertTrue(
                        legacy in written_down or legacy.startswith(f"{slug}@")
                    )
                    self.assertNotIn(legacy, every_current)

    def test_a_headline_never_states_more_than_the_directory_does(self):
        for definition in ADVISOR_DEFS:
            headline = advisor_headline(definition)
            skills = advisor_skills(definition)
            with self.subTest(advisor=definition["slug"]):
                if definition["category"]:
                    self.assertIn(definition["category"], headline)
                    self.assertEqual(skills, [definition["category"]])
                else:
                    self.assertEqual(headline, "Cool Nerdz advisor")
                    self.assertEqual(skills, [])
                self.assertLessEqual(
                    len(headline),
                    InstructorProfile._meta.get_field("headline").max_length,
                )


class SyncAdvisorsCommandTests(TestCase):
    """`manage.py syncadvisors` — the roster's own repair.

    The roster changes on its own schedule: the client corrects how a name is
    spelled, confirms a category, or sends a photograph that was outstanding.
    This command is how that reaches the accounts, and it goes through
    `_advisor_roster`, which holds the rules in one place so a second caller
    could not drift from it.

    The third test below is the exact state a real environment was found in
    after the 3 Dec 2026 roster change: the account still sitting on the
    address the roster had replaced, still under the name it had replaced,
    with no portrait — so the admin's advisor roster showed a stale name and
    an initial where the homepage showed the corrected name and a face.
    """

    @classmethod
    def setUpTestData(cls):
        call_command("syncadvisors", "--skip-assets", stdout=StringIO())

    @staticmethod
    def _a_slug_with_a_portrait():
        return next(d["slug"] for d in ADVISOR_DEFS if d.get("image"))

    def test_the_command_fills_in_a_portrait_that_is_missing(self):
        """An environment seeded before a photograph arrived holds that
        advisor blank, and nothing else would ever fill it in."""
        slug = self._a_slug_with_a_portrait()
        advisor = User.objects.get(email=advisor_email(slug))
        self.assertFalse(advisor.profile.avatar)

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                call_command("syncadvisors", stdout=StringIO())

                advisor.profile.refresh_from_db()
                stored = advisor.profile.avatar.name
                self.assertTrue(is_seeded_advisor_avatar(stored), stored)
                self.assertTrue(stored.endswith(definition_for(slug)["image"]))

    def test_the_command_leaves_a_photograph_from_the_portal_alone(self):
        """The one guard between an advisor's own photograph and the shipped
        one — the same rule the seed follows, re-pinned on this entry point
        because it is a second way in."""
        slug = self._a_slug_with_a_portrait()
        advisor = User.objects.get(email=advisor_email(slug))
        profile = advisor.profile
        profile.avatar = "avatars/their-own-photo.jpg"
        profile.save(update_fields=["avatar"])

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                call_command("syncadvisors", stdout=StringIO())

        profile.refresh_from_db()
        self.assertEqual(profile.avatar.name, "avatars/their-own-photo.jpg")

    def test_the_command_moves_an_account_off_an_address_the_roster_replaced(self):
        """The account keeps its primary key, so the questions people sent it
        follow — and the corrected spelling of the name travels with it, which
        is the whole reason an address becomes legacy in the first place."""
        slug = next(
            (d["slug"] for d in ADVISOR_DEFS if legacy_advisor_emails(d["slug"])),
            None,
        )
        if slug is None:  # pragma: no cover - only once every domain is retired
            self.skipTest("No advisor on the roster has a legacy address left.")

        definition = definition_for(slug)
        legacy = legacy_advisor_emails(slug)[0]
        advisor = User.objects.get(email=advisor_email(slug))
        advisor_pk = advisor.pk

        # Put the account back where a stale environment really had it.
        advisor.email = legacy
        advisor.username = legacy
        advisor.first_name = "Stale"
        advisor.last_name = "Spelling"
        advisor.save(update_fields=["email", "username", "first_name", "last_name"])

        inquiry = AdvisorInquiry.objects.create(
            advisor=advisor,
            asker_name="A Parent",
            asker_email="parent@example.com",
            question="Sent before the rename.",
        )

        call_command("syncadvisors", "--skip-assets", stdout=StringIO())

        advisor.refresh_from_db()
        self.assertEqual(advisor.pk, advisor_pk, "the rename must not create a second account")
        self.assertEqual(advisor.email, advisor_email(slug))
        self.assertEqual(advisor.first_name, definition["first_name"])
        self.assertEqual(advisor.last_name, definition["last_name"])

        inquiry.refresh_from_db()
        self.assertEqual(inquiry.advisor_id, advisor_pk)

        self.assertEqual(
            User.objects.filter(email__iexact=legacy).count(),
            0,
            "nothing may be left behind on the old address",
        )

    def test_running_it_twice_changes_nothing(self):
        before = set(advisor_queryset().values_list("pk", "email", "first_name", "last_name"))
        call_command("syncadvisors", "--skip-assets", stdout=StringIO())
        call_command("syncadvisors", "--skip-assets", stdout=StringIO())
        after = set(advisor_queryset().values_list("pk", "email", "first_name", "last_name"))
        self.assertEqual(before, after)
