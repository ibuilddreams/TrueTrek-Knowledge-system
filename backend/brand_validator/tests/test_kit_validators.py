"""Questionnaire validation, and the two invariants the builder enforces
rather than instructs: the audience numbers and contact details come from the
athlete, and an invented contact detail never reaches a sponsor match."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import serializers

from ..kit_validators import (
    REDACTION,
    first_incomplete_step,
    normalize_kit_payload,
    normalize_matches_payload,
    redact_invented_contacts,
    validate_questionnaire_answers,
)
from ..models import BrandKit
from ..sponsor_prompts import SAFETY_NOTES

UserModel = get_user_model()


COMPLETE_ANSWERS = {
    "full_name": "Jordan Ellis",
    "sport": "Basketball",
    "position": "Point guard",
    "graduation_year": "2027",
    "school": "Westside High",
    "location": "Atlanta, GA",
    "achievements": "All-Region first team 2025.",
    "season_goals": "",
    "academics": "3.8 GPA.",
    "social_accounts": [
        {"platform": "Instagram", "handle": "@jordan", "followers": "4200", "engagement": "6%"}
    ],
    "audience_description": "Mostly 13-24 in Atlanta.",
    "content_style": "Highlights and workouts.",
    "deliverables": "Two posts a month.",
    "past_partnerships": "",
    "ideal_sponsors": "Local gyms.",
    "brand_words": "Relentless, coachable, local",
    "why_you": "",
    "email": "jordan@example.com",
    "phone": "",
    "website": "",
}


class QuestionnaireValidationTests(TestCase):
    def test_accepts_a_complete_set_of_answers(self):
        cleaned = validate_questionnaire_answers(COMPLETE_ANSWERS)
        self.assertEqual(cleaned["full_name"], "Jordan Ellis")
        self.assertEqual(cleaned["social_accounts"][0]["platform"], "Instagram")

    def test_reports_every_missing_required_field_at_once(self):
        with self.assertRaises(serializers.ValidationError) as caught:
            validate_questionnaire_answers({})

        reported = set(caught.exception.detail)
        self.assertEqual(
            reported,
            {
                "full_name",
                "sport",
                "location",
                "achievements",
                "deliverables",
                "brand_words",
                "email",
            },
        )

    def test_rejects_an_invalid_email(self):
        answers = {**COMPLETE_ANSWERS, "email": "not-an-email"}
        with self.assertRaises(serializers.ValidationError) as caught:
            validate_questionnaire_answers(answers)
        self.assertIn("email", caught.exception.detail)

    def test_adds_a_scheme_to_a_bare_website(self):
        answers = {**COMPLETE_ANSWERS, "website": "hudl.com/jordan"}
        self.assertEqual(
            validate_questionnaire_answers(answers)["website"], "https://hudl.com/jordan"
        )

    def test_drops_an_empty_social_row_but_refuses_a_nameless_one(self):
        answers = {
            **COMPLETE_ANSWERS,
            "social_accounts": [
                {"platform": "", "handle": "", "followers": "", "engagement": ""},
                {"platform": "TikTok", "handle": "@j", "followers": "900", "engagement": ""},
            ],
        }
        self.assertEqual(len(validate_questionnaire_answers(answers)["social_accounts"]), 1)

        answers["social_accounts"] = [{"platform": "", "followers": "1000000"}]
        with self.assertRaises(serializers.ValidationError):
            validate_questionnaire_answers(answers)

    def test_ignores_keys_that_are_not_questions(self):
        cleaned = validate_questionnaire_answers({**COMPLETE_ANSWERS, "retired_field": "x"})
        self.assertNotIn("retired_field", cleaned)

    def test_first_incomplete_step_points_at_the_earliest_gap(self):
        self.assertIsNone(first_incomplete_step(COMPLETE_ANSWERS))
        self.assertEqual(
            first_incomplete_step({**COMPLETE_ANSWERS, "deliverables": ""}), "offer"
        )
        self.assertEqual(first_incomplete_step({}), "identity")


class KitPayloadTests(TestCase):
    """The no-invention rule, where it is enforced rather than instructed."""

    def test_audience_numbers_come_from_the_athlete_not_the_model(self):
        payload = {
            "athlete_name": "Jordan Ellis",
            "social_platforms": [
                {"platform": "Instagram", "handle": "@jordan", "followers": "450000"},
                {"platform": "YouTube", "handle": "@invented", "followers": "90000"},
            ],
            "contact": {"email": "someone-else@example.com", "phone": "555-867-5309"},
        }

        fields = normalize_kit_payload(payload, answers=COMPLETE_ANSWERS)

        self.assertEqual(
            fields["social_platforms"],
            [
                {
                    "platform": "Instagram",
                    "handle": "@jordan",
                    "followers": "4200",
                    "engagement": "6%",
                }
            ],
        )
        self.assertEqual(fields["contact"]["email"], "jordan@example.com")
        self.assertEqual(fields["contact"]["phone"], "")

    def test_the_profile_line_always_names_the_sport(self):
        """The line under the name is composed from the answers, not the model.

        Left to the model it dropped the sport whenever a position was also
        given, which is how a real kit came out reading "2 · Class of 2026 · la".
        """
        fields = normalize_kit_payload(
            {"sport_line": "2 · Class of 2026 · la"}, answers=COMPLETE_ANSWERS
        )
        self.assertEqual(
            fields["sport_line"], "Basketball · Point guard · Class of 2027 · Atlanta, GA"
        )

    def test_the_profile_line_skips_what_was_not_answered(self):
        answers = {**COMPLETE_ANSWERS, "position": "", "graduation_year": ""}
        fields = normalize_kit_payload({}, answers=answers)
        self.assertEqual(fields["sport_line"], "Basketball · Atlanta, GA")

    def test_the_profile_line_falls_back_to_the_model_with_nothing_to_build_from(self):
        answers = {"sport": "", "position": "", "graduation_year": "", "location": ""}
        fields = normalize_kit_payload({"sport_line": "Track · Class of 2028"}, answers=answers)
        self.assertEqual(fields["sport_line"], "Track · Class of 2028")

    def test_falls_back_to_a_readable_palette(self):
        fields = normalize_kit_payload({"color_palette": ["not a colour"]}, answers=COMPLETE_ANSWERS)
        self.assertTrue(all(entry["hex"].startswith("#") for entry in fields["color_palette"]))

    def test_tolerates_bare_strings_where_objects_were_asked_for(self):
        fields = normalize_kit_payload(
            {"deliverables": ["Two posts a month"], "achievements": [{"title": "All-Region"}]},
            answers=COMPLETE_ANSWERS,
        )
        self.assertEqual(fields["deliverables"][0]["title"], "Two posts a month")
        self.assertEqual(fields["achievements"], ["All-Region"])

    def test_raises_only_when_the_payload_is_not_an_object(self):
        with self.assertRaises(ValueError):
            normalize_kit_payload(["nope"], answers=COMPLETE_ANSWERS)


class MatchRedactionTests(TestCase):
    def setUp(self):
        self.student = UserModel.objects.create_user(
            username="matchstudent",
            email="matchstudent@example.com",
            password="StrongPass123!",
            role=UserModel.Roles.STUDENT,
        )
        self.kit = BrandKit.objects.create(
            student=self.student,
            answers=COMPLETE_ANSWERS,
            status=BrandKit.KitStatus.COMPLETED,
            contact={"email": "jordan@example.com", "phone": "", "website": "", "socials": []},
        )

    def test_keeps_the_athletes_own_address_and_removes_any_other(self):
        allowed = {"jordan@example.com"}
        text = "Write from jordan@example.com, not from owner@madeup-gym.com."
        redacted = redact_invented_contacts(text, allowed)
        self.assertIn("jordan@example.com", redacted)
        self.assertNotIn("owner@madeup-gym.com", redacted)
        self.assertIn(REDACTION, redacted)

    def test_removes_an_invented_phone_number_and_link(self):
        redacted = redact_invented_contacts(
            "Call 404-555-0199 or visit https://madeup-gym.example", set()
        )
        self.assertNotIn("404-555-0199", redacted)
        self.assertNotIn("madeup-gym", redacted)

    def test_leaves_ordinary_numbers_alone(self):
        text = "18.4 points per game across 2024 2025 2026, audience 13-24."
        self.assertEqual(redact_invented_contacts(text, set()), text)

    def test_normalize_strips_contacts_and_always_attaches_the_safety_notes(self):
        payload = {
            "headline": "You're ready for local deals.",
            "matches": [
                {
                    "business_type": "Independent gym",
                    "why_fit": "Your audience trains.",
                    "pitch_angle": "Local faces sell memberships.",
                    "deliverables": ["Two posts a month"],
                    "where_to_find": "Search for gyms near your school.",
                    "outreach_subject": "Partnering this season",
                    "outreach_body": "Reply to me at jordan@example.com or the owner at "
                    "owner@madeup-gym.com.",
                }
            ],
        }

        fields = normalize_matches_payload(payload, kit=self.kit)

        body = fields["matches"][0]["outreach_body"]
        self.assertIn("jordan@example.com", body)
        self.assertNotIn("owner@madeup-gym.com", body)
        self.assertEqual(fields["safety_notes"], SAFETY_NOTES)

    def test_drops_a_match_with_no_business_type(self):
        fields = normalize_matches_payload({"matches": [{"why_fit": "x"}]}, kit=self.kit)
        self.assertEqual(fields["matches"], [])
