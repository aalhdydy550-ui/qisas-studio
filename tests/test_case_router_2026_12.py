# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات case-router (أنماط مسح reverse-skill، تحليل ساكن فقط)."""
import hashlib
import unittest

from lib import case_router as cr


class TestRoute(unittest.TestCase):
    def test_apk_routes_static(self):
        r = cr.route_task("تحليل APK أندرويد")
        self.assertTrue(r["ok"])
        self.assertEqual(r["scenario"], "apk")

    def test_offensive_refused(self):
        for hint in ("pentest target", "تجاوز حماية التطبيق",
                      "exploit elf", "frida hook"):
            r = cr.route_task(hint)
            self.assertFalse(r["ok"], hint)
            self.assertIsNotNone(r["refused"], hint)

    def test_unknown_no_scenario(self):
        self.assertFalse(cr.route_task("شيء غامض")["ok"])


class TestScope(unittest.TestCase):
    def test_ready(self):
        r = cr.scope_check({"authorized": True, "ownership": "own",
                            "network_profile": "static",
                            "target": "app.apk"})
        self.assertTrue(r["ready"])

    def test_no_auth_no_act(self):
        r = cr.scope_check({"ownership": "own",
                            "network_profile": "none", "target": "x"})
        self.assertFalse(r["ready"])

    def test_network_target_rejected(self):
        r = cr.scope_check({"authorized": True, "ownership": "own",
                            "network_profile": "live", "target": "x"})
        self.assertFalse(r["ready"])


class TestEvidence(unittest.TestCase):
    def test_complete_chain(self):
        digest = hashlib.sha256(b"manifest").hexdigest()
        r = cr.evidence_check({
            "evidence": [{"id": "e1", "content": "manifest",
                          "sha256": digest}],
            "findings": [{"id": "f1", "evidence": ["e1"]}],
            "paths": [{"id": "p1", "findings": ["f1"]}]})
        self.assertTrue(r["ok"])

    def test_orphan_and_bad_fixity(self):
        r = cr.evidence_check({
            "evidence": [{"id": "e1", "content": "a",
                          "sha256": "0" * 64}],
            "findings": [{"id": "f1", "evidence": ["ghost"]}],
            "paths": []})
        self.assertFalse(r["ok"])
        self.assertEqual(r["orphan_findings"], ["f1"])
        self.assertEqual(r["bad_fixity"], ["e1"])


class TestMisc(unittest.TestCase):
    def test_tool_index_readonly(self):
        r = cr.tool_index(["python3", "no-such-tool-xyz"])
        self.assertIn("python3", r["present"])
        self.assertIn("no-such-tool-xyz", r["missing"])

    def test_regression(self):
        r = cr.routing_regression([
            {"hint": "APK android", "expect": "apk"},
            {"hint": "pentest", "expect": "refused"}])
        self.assertTrue(r["ok"])
        bad = cr.routing_regression(
            [{"hint": "APK android", "expect": "elf"}])
        self.assertFalse(bad["ok"])

    def test_journal_drops_secrets_and_dupes(self):
        r = cr.journal_lessons([
            {"lesson": "ابدأ بالبيان"}, {"lesson": "ابدأ بالبيان"},
            {"lesson": "api_key=abc123 لا يُحفظ"}])
        self.assertEqual(r["count"], 1)
        self.assertEqual(r["dropped_secrets"], 1)


if __name__ == "__main__":
    unittest.main()
