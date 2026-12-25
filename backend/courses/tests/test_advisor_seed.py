"""The advisory council: the two copies of the roster agreeing.

The council reaches students by two routes: the public homepage renders a
static list (`frontend/src/data/advisoryCouncil.js`), and the student portal's
advisor picker reads the database. Both are written from one roster,
`advisor.council.ADVISOR_DEFS`. The duplication is deliberate — a marketing page
that waited on an API call to render its advisory section would render an empty
one — and these tests are what stop the two drifting into two different
rosters, which is the kind of failure nobody sees until a visitor asks why the
advisor on the homepage is not in the portal.

The rest pins the rules that exist because these are **real people**: a
headline never states more than the directory does, a placeholder address can
never reach somebody who merely happens to own a domain we invented, and a
photograph is never put on an advisor the directory did not confirm one for.

Portraits are checked against the copy the homepage serves
(`frontend/public/images/advisors/`); the backend no longer ships a pool of
its own.
"""

import json
import re
from pathlib import Path

from django.test import SimpleTestCase

from advisor.council import (
    ADVISOR_DEFS,
    advisor_email,
    advisor_headline,
    advisor_skills,
    legacy_advisor_emails,
)
from instructors.models import InstructorProfile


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
        """The roster names files rather than carrying them, so a renamed or
        forgotten portrait is a broken image on the homepage."""
        for definition in ADVISOR_DEFS:
            if not definition["image"]:
                continue
            with self.subTest(advisor=definition["slug"]):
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
