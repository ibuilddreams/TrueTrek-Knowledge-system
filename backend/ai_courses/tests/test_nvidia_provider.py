"""NVIDIA course-provider request shaping. No network: requests.post is mocked."""

import json
from unittest.mock import patch

from django.test import SimpleTestCase

from ai_courses.prompts.course import RESPONSE_SCHEMA
from ai_courses.providers.base import ProviderError
from ai_courses.providers.nvidia import (
    NvidiaProvider,
    gemini_schema_to_json_schema,
    plan_has_modules,
    _extract_json_object,
)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text or json.dumps(self._payload)

    def json(self):
        return self._payload


def _choice(content):
    return {
        "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 11, "completion_tokens": 22},
    }


class NvidiaSchemaTests(SimpleTestCase):
    def test_gemini_schema_becomes_json_schema_and_requires_a_module(self):
        schema = gemini_schema_to_json_schema(RESPONSE_SCHEMA)
        self.assertEqual(schema["type"], "object")
        self.assertEqual(schema["properties"]["summary"]["type"], "string")
        self.assertEqual(schema["properties"]["modules"]["type"], "array")
        self.assertEqual(schema["properties"]["modules"]["minItems"], 1)
        self.assertIn("modules", schema["required"])

    def test_summary_only_json_has_no_modules(self):
        self.assertFalse(plan_has_modules('{"summary": "too short"}'))
        self.assertTrue(plan_has_modules('{"modules": [{"title": "M1", "items": []}]}'))

    def test_extracts_json_after_reasoning_prose(self):
        text = 'thinking...\n{"summary": "ok", "modules": []}\ntrailing'
        self.assertEqual(
            json.loads(_extract_json_object(text)),
            {"summary": "ok", "modules": []},
        )


class NvidiaCourseRequestTests(SimpleTestCase):
    def setUp(self):
        self.provider = NvidiaProvider(api_key="test-key", model="nvidia/test-model")

    @patch("ai_courses.providers.nvidia.requests.post")
    def test_course_call_asks_for_json_schema_and_disables_thinking(self, post):
        plan = {
            "summary": "s",
            "objectives": ["o"],
            "learning_outcomes": ["l"],
            "modules": [{"title": "M1", "items": [{"kind": "lesson", "title": "L1", "body": "b"}]}],
        }
        post.return_value = FakeResponse(payload=_choice(json.dumps(plan)))

        result = self.provider.generate_course("build a course", RESPONSE_SCHEMA, timeout=30)

        self.assertEqual(json.loads(result.text)["modules"][0]["title"], "M1")
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertEqual(body["response_format"]["json_schema"]["name"], "course_plan")
        self.assertEqual(body["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(
            body["response_format"]["json_schema"]["schema"]["properties"]["modules"]["minItems"],
            1,
        )

    @patch("ai_courses.providers.nvidia.requests.post")
    def test_health_check_returns_false_on_timeout(self, post):
        import requests

        post.side_effect = requests.Timeout("read timed out")
        self.assertFalse(self.provider.model_responds(timeout=5))

    @patch("ai_courses.providers.nvidia.requests.post")
    def test_non_json_course_reply_raises(self, post):
        post.return_value = FakeResponse(payload=_choice("not json at all"))
        with self.assertRaises(ProviderError) as caught:
            self.provider.generate_course("build a course", RESPONSE_SCHEMA, timeout=30)
        self.assertIn("non-JSON", str(caught.exception))
