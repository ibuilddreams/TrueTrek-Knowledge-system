"""Didit gate: signature check and the switch that stays off without keys."""

import hashlib
import hmac
import json
import time

from django.test import SimpleTestCase, override_settings

from student_onboarding.didit import didit_configured, webhook_signature_valid


class DiditConfigTests(SimpleTestCase):
    @override_settings(DIDIT_API_KEY="", DIDIT_WORKFLOW_ID="")
    def test_missing_keys_leave_didit_off(self):
        self.assertFalse(didit_configured())

    @override_settings(DIDIT_API_KEY="key", DIDIT_WORKFLOW_ID="workflow")
    def test_both_keys_turn_didit_on(self):
        self.assertTrue(didit_configured())


class DiditWebhookSignatureTests(SimpleTestCase):
    @override_settings(DIDIT_WEBHOOK_SECRET="webhook-secret")
    def test_valid_signature_is_accepted(self):
        payload = {"status": "Approved", "session_id": "abc", "timestamp": 1}
        timestamp = str(int(time.time()))
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        signature = hmac.new(
            b"webhook-secret",
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        self.assertTrue(webhook_signature_valid(payload, signature, timestamp))

    @override_settings(DIDIT_WEBHOOK_SECRET="webhook-secret")
    def test_wrong_signature_is_rejected(self):
        payload = {"status": "Approved", "session_id": "abc"}
        self.assertFalse(
            webhook_signature_valid(payload, "nope", str(int(time.time())))
        )
