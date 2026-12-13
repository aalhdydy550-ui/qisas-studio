# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حوكمة open.bot المحلية (2026-12-13)."""
import json
import os
import tempfile
import unittest

from lib import governance as gov


class TestPolicy(unittest.TestCase):
    RULES = [
        {"subject_kind": "bot", "subject": "ناشر",
         "tool": "publish", "decision": "allow"},
        {"subject_kind": "role", "subject": "محرر",
         "tool": "publish", "decision": "ask"},
        {"subject_kind": "person", "subject": "متدرب",
         "tool": "*", "decision": "block"},
    ]

    def test_most_restrictive_wins(self):
        r = gov.policy_decide(self.RULES, "publish",
                              {"bot": "ناشر", "role": "محرر"})
        self.assertEqual(r["decision"], "ask")
        r = gov.policy_decide(self.RULES, "publish",
                              {"bot": "ناشر", "person": "متدرب"})
        self.assertEqual(r["decision"], "block")

    def test_default_ask_and_prefix(self):
        self.assertEqual(gov.policy_decide([], "x", {})["decision"],
                         "ask")
        rules = [{"subject_kind": "bot", "subject": "b",
                  "tool": "yt:*", "decision": "allow"}]
        self.assertEqual(gov.policy_decide(
            rules, "yt:search", {"bot": "b"})["decision"], "allow")


class TestAccessRequests(unittest.TestCase):
    def test_human_decision_and_expiry(self):
        with tempfile.TemporaryDirectory() as td:
            store = gov.AccessRequests(os.path.join(td, "r.json"))
            req = store.request("bot", "ناشر", "publish", now=100)
            self.assertFalse(store.granted("bot", "ناشر", "publish",
                                           now=101))
            with self.assertRaises(gov.GovernanceError):
                store.decide(req["id"], True, "", now=102)
            store.decide(req["id"], True, "أيمن", ttl_seconds=50,
                         now=102)
            self.assertTrue(store.granted("bot", "ناشر", "publish",
                                          now=120))
            self.assertFalse(store.granted("bot", "ناشر", "publish",
                                           now=200))
            with self.assertRaises(gov.GovernanceError):
                store.decide(req["id"], False, "أيمن", now=201)


class TestSpendAuditRetention(unittest.TestCase):
    def test_spend_windows_and_breach(self):
        now = 1_000_000
        entries = [
            {"ts": now - 10, "amount": 6, "bot": "a", "team": "t"},
            {"ts": now - 90000, "amount": 6, "bot": "a",
             "person": "p"},
        ]
        r = gov.spend_report(entries, caps={"day": 5}, now=now)
        self.assertEqual(r["totals"]["bot"]["a"], 12)
        self.assertEqual(r["windows"]["day"], 6)
        self.assertEqual(len(r["breaches"]), 1)

    def test_audit_export_redacts_secrets(self):
        lines = gov.audit_export([
            {"ts": 5, "actor": "bot api_key=XYZ123",
             "action": "publish", "decision": "allow"}])
        self.assertIn("CEF:0|", lines[0])
        self.assertNotIn("XYZ123", lines[0])

    def test_retention_plan_is_dry_run(self):
        r = gov.retention_plan(
            [{"path": "a.log", "mtime": 0, "person": "x"},
             {"path": "b.log", "mtime": 9999999, "person": "y"}],
            max_age_days=30, person="y", now=10_000_000)
        self.assertEqual(r["count"], 2)
        self.assertTrue(all(p["dry_run"] for p in r["plan"]))


class TestAiLabelAndSkills(unittest.TestCase):
    def test_label_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "v.mp4")
            with open(path, "wb") as fh:
                fh.write(b"video-bytes")
            label = gov.ai_label(path, "veo-lite", now=7)
            self.assertTrue(label["ai_generated"])
            self.assertTrue(gov.verify_ai_label(path)["matches_file"])
            with open(path, "wb") as fh:
                fh.write(b"changed")
            self.assertFalse(
                gov.verify_ai_label(path)["matches_file"])

    def test_skill_proposals_need_repeats_and_human(self):
        runs = [{"task": "نشر", "steps": ["a", "b"], "ok": True}] * 3
        runs.append({"task": "نشر", "steps": ["a"], "ok": False})
        proposals = gov.skill_proposals(runs, min_repeats=3)
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0]["status"], "proposed")
        self.assertEqual(gov.skill_proposals(runs, min_repeats=4), [])


if __name__ == "__main__":
    unittest.main()
