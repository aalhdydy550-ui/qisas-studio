#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import rea_video_patterns as rv


def shot(a, b, kind="ai", obs="مشهد"):
    return rv.shot_record(a, b, kind, obs, confidence=0.8)


class ShotRecordTest(unittest.TestCase):
    def test_observed_inferred_separate(self):
        r = rv.shot_record(0, 2.5, "ai", "وجه قريب",
                           inferred="إضاءة سينمائية",
                           confidence=0.7)
        self.assertTrue(r["ok"])
        self.assertEqual(r["observed"], "وجه قريب")
        self.assertEqual(r["inferred"], "إضاءة سينمائية")

    def test_kind_without_confidence_rejected(self):
        r = rv.shot_record(0, 2, "filmed", "شارع")
        self.assertFalse(r["ok"])

    def test_unknown_needs_no_confidence(self):
        r = rv.shot_record(0, 2, "unknown", "شارع")
        self.assertTrue(r["ok"])

    def test_bad_range(self):
        self.assertFalse(shot(3, 3)["ok"])


class BreakdownAuditTest(unittest.TestCase):
    def test_first10_three_shots(self):
        shots = [shot(0, 3), shot(3, 6), shot(6, 10),
                 shot(10, 50)]
        r = rv.breakdown_audit(shots, 50)
        self.assertTrue(r["ok"])
        self.assertEqual(r["first10_shots"], 3)
        self.assertEqual(r["first10_long_holds"], 1)

    def test_gap_detected(self):
        r = rv.breakdown_audit([shot(0, 3), shot(5, 9)], 9)
        self.assertFalse(r["ok"])
        self.assertTrue(r["gaps"])


class LayeredSummaryTest(unittest.TestCase):
    def test_card_shorter_than_timeline(self):
        shots = [shot(i * 5, i * 5 + 5, obs="مشهد طويل " * 3)
                 for i in range(6)]
        r = rv.layered_summary(shots, "مرجع", "إيقاع سريع")
        self.assertTrue(r["ok"])
        self.assertLess(r["card_chars"], r["full_chars"])


class RemakePlanTest(unittest.TestCase):
    def test_rights_gate(self):
        r = rv.remake_plan([shot(0, 3)], rights_confirmed=False)
        self.assertFalse(r["ok"])

    def test_routes_own_assets(self):
        shots = [shot(0, 3, "code"), shot(3, 6, "ai"),
                 shot(6, 9, "filmed")]
        r = rv.remake_plan(shots, rights_confirmed=True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["routes"],
                         {"code": 1, "ai": 1, "ours": 1})


class ReversePromptTest(unittest.TestCase):
    def test_draft_labelled_inference(self):
        r = rv.reverse_prompt_draft(shot(0, 3, "ai"))
        self.assertTrue(r["ok"])
        self.assertIn("ليست", r["label_ar"])

    def test_filmed_rejected(self):
        r = rv.reverse_prompt_draft(shot(0, 3, "filmed"))
        self.assertFalse(r["ok"])


class StarClaimTest(unittest.TestCase):
    def test_undated_rejected(self):
        self.assertFalse(rv.star_claim_audit(21000, None)["ok"])

    def test_dated_ok(self):
        r = rv.star_claim_audit(15389, "2 ديسمبر 2026")
        self.assertTrue(r["ok"])


class PlanTest(unittest.TestCase):
    def test_plan_no_network(self):
        r = rv.plan_rea_video_patterns()
        self.assertTrue(r["ok"])
        self.assertFalse(r["network"])


if __name__ == "__main__":
    unittest.main()
