# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط CopilotKit/OpenBot: حدود/روتينات/تعليم وتسليم."""
import os
import tempfile
import unittest

from lib import boundary_policy as bp
from lib import routine_guard as rg
from lib import teach_handover as th

RULES = [
    {"id": "no-routine-publish", "effect": "forbid",
     "when": {"tool": "publish", "initiator": "routine"},
     "reason": "الروتين لا ينشر وحده"},
    {"id": "allow-publish", "effect": "permit",
     "when": {"tool": "publish"}},
    {"id": "allow-reads", "effect": "permit",
     "when": {"intent": "read"}},
]


class TestBoundary(unittest.TestCase):
    def test_forbid_before_permit_with_rule_named(self):
        v = bp.decide(RULES, {"tool": "publish",
                              "initiator": "routine"})
        self.assertFalse(v["allowed"])
        self.assertEqual(v["rule"], "no-routine-publish")

    def test_human_publish_permitted(self):
        v = bp.decide(RULES, {"tool": "publish",
                              "initiator": "human"})
        self.assertTrue(v["allowed"])

    def test_default_deny_fail_closed(self):
        v = bp.decide([], {"tool": "publish"})
        self.assertFalse(v["allowed"])
        self.assertEqual(v["effect"], "default-deny")

    def test_unknown_tool_is_write(self):
        self.assertEqual(bp.classify_tool("mcp/thing"), "write")
        self.assertEqual(bp.classify_tool("drive/search"), "read")

    def test_what_if_mismatch_reported(self):
        out = bp.what_if(RULES, [
            {"tool": "publish", "initiator": "routine",
             "expect": False},
            {"tool": "publish", "initiator": "human",
             "expect": False}])
        self.assertFalse(out["ok"])
        self.assertEqual(out["mismatches"], [1])

    def test_endpoint_private_and_metadata(self):
        self.assertFalse(bp.endpoint_check(
            "http://169.254.169.254/latest")["allowed"])
        self.assertFalse(bp.endpoint_check(
            "http://10.0.0.5:9000/agent")["allowed"])
        self.assertTrue(bp.endpoint_check(
            "http://10.0.0.5:9000/agent",
            ["10.0.0.5:9000"])["allowed"])
        self.assertTrue(bp.endpoint_check(
            "https://agents.example.com/agent")["allowed"])
        with self.assertRaises(bp.BoundaryError):
            bp.parse_allowlist(["*.example.com"])

    def test_endpoint_alternate_private_forms(self):
        # عيب مؤجل 3: بدائل inet_aton كانت «عامة» عند حارس الحدود.
        for host in ("0x7f000001", "2130706433", "0177.0.0.1",
                     "127.1", "127.0.0.1.", "localhost.", "0",
                     "100.64.0.1", "224.0.0.1", "256.0.0.1"):
            self.assertFalse(bp.endpoint_check(
                "http://%s/agent" % host)["allowed"], host)
        # بيانات الاعتماد بأي شكل مرفوضة حتى لو أُدرجت بدقة.
        for host in ("2852039166", "0xa9fea9fe",
                     "169.254.169.254.", "[::ffff:169.254.169.254]",
                     "[64:ff9b::a9fe:a9fe]"):
            self.assertFalse(bp.endpoint_check(
                "http://%s/latest" % host,
                [host.strip("[]")])["allowed"], host)
        # إدراج قانوني دقيق يطابق الشكل البديل لنفس العنوان الخاص.
        self.assertTrue(bp.endpoint_check(
            "http://0x0a000005:9000/agent",
            ["10.0.0.5:9000"])["allowed"])

    def test_audit_secret_length_only(self):
        line = bp.audit_line({"allowed": False, "rule": "r",
                              "reason": "x"},
                             {"tool": "publish"}, secret_length=12)
        self.assertIn('"secret_length": 12', line)


class TestRoutineGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.guard = rg.RoutineGuard(
            os.path.join(self.tmp.name, "routines.json"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_floor_and_cap(self):
        with self.assertRaises(rg.RoutineError):
            self.guard.add("fast", 5)
        for i in range(rg.MAX_ENABLED):
            self.guard.add("r%d" % i, 60)
        with self.assertRaises(rg.RoutineError):
            self.guard.add("one-more", 60)

    def test_ten_failures_auto_disable_then_human_reenable(self):
        self.guard.add("daily", 60)
        for _ in range(9):
            row = self.guard.record("daily", ok=False)
        self.assertTrue(row["enabled"])
        row = self.guard.record("daily", ok=False)
        self.assertFalse(row["enabled"])
        row = self.guard.set_enabled("daily", True)
        self.assertEqual(row["consecutive_failures"], 0)

    def test_success_resets_counter(self):
        self.guard.add("daily", 60)
        self.guard.record("daily", ok=False)
        row = self.guard.record("daily", ok=True)
        self.assertEqual(row["consecutive_failures"], 0)


class TestTeachHandover(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = th.TeachStore(
            os.path.join(self.tmp.name, "teach.json"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_draft_until_human_approval(self):
        self.store.record("claim", ["اقرأ الإيصال", "قارن"],
                          author="ayman")
        self.assertFalse(self.store.show("claim")["usable"])
        with self.assertRaises(th.TeachError):
            self.store.approve("claim", approved_by="")
        self.store.approve("claim", approved_by="ayman")
        shown = self.store.show("claim")
        self.assertTrue(shown["usable"])
        self.assertEqual(len(shown["steps"]), 2)

    def test_new_version_appends_not_replaces(self):
        self.store.record("claim", ["أ"], author="ayman")
        self.store.approve("claim", approved_by="ayman")
        self.store.record("claim", ["ب"], author="ayman")
        shown = self.store.show("claim")
        self.assertEqual(shown["versions"], 2)
        self.assertEqual(shown["steps"], ["أ"])  # المعتمد باقٍ

    def test_handover_refuses_bot_actions_while_driving(self):
        self.assertTrue(self.store.guard_action("publish")["allowed"])
        self.store.handover("request", who="bot", reason="2FA")
        self.store.handover("take", who="ayman")
        verdict = self.store.guard_action("publish")
        self.assertFalse(verdict["allowed"])
        self.store.handover("release", who="ayman")
        self.assertTrue(self.store.guard_action("publish")["allowed"])


if __name__ == "__main__":
    unittest.main()
