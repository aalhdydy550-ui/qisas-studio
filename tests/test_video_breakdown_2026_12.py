#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات video-breakdown — أنماط rea-video من الصفر (2026-12-13)."""
import unittest

from lib import video_breakdown as vb


class ClassifyShotTest(unittest.TestCase):
    def test_hard_evidence_decides(self):
        r = vb.classify_shot(["aigc_tag"])
        self.assertEqual(r["kind"], "مولَّد بالذكاء")
        self.assertEqual(r["confidence"], "عالية")
        self.assertFalse(r["needs_visual_review"])

    def test_hard_conflict_needs_review(self):
        r = vb.classify_shot(["aigc_tag", "camera_sensor_noise"])
        self.assertEqual(r["kind"], "غير محسوم")
        self.assertTrue(r["needs_visual_review"])

    def test_soft_only_low_confidence(self):
        r = vb.classify_shot(["fake_text", "extra_fingers"])
        self.assertEqual(r["kind"], "مولَّد بالذكاء")
        self.assertEqual(r["confidence"], "منخفضة")
        self.assertTrue(r["needs_visual_review"])

    def test_no_evidence_unresolved(self):
        r = vb.classify_shot([])
        self.assertEqual(r["kind"], "غير محسوم")

    def test_unknown_evidence_arabic_error(self):
        with self.assertRaises(vb.BreakdownError):
            vb.classify_shot(["magic"])


class CardTest(unittest.TestCase):
    def test_layers_separate_observed_inferred(self):
        card = vb.build_card(
            {"duration": 55.0, "width": 720, "height": 1280,
             "has_audio": True},
            cuts=[10.0, 25.0],
            evidence_by_shot={1: ["own_manifest"], 2: ["aigc_tag"]})
        self.assertEqual(card["observed"]["shot_count"], 3)
        self.assertEqual(card["timeline"][0]["kind"], "مبني بالكود")
        self.assertEqual(card["timeline"][1]["kind"], "مولَّد بالذكاء")
        self.assertEqual(card["timeline"][2]["kind"], "غير محسوم")
        self.assertEqual(card["overview"]["needs_visual_review"], [3])
        self.assertEqual(len(card["layers"]), 3)
        self.assertTrue(all(l["chars"] > 0 for l in card["layers"]))

    def test_bad_duration(self):
        with self.assertRaises(vb.BreakdownError):
            vb.shot_timeline([], 0)


class RemakePlanTest(unittest.TestCase):
    def test_batches_within_veo_cap(self):
        plan = vb.remake_plan(12, rights_declared=True)
        self.assertTrue(plan["executable"])
        self.assertEqual(plan["veo_lite"]["days_needed"], 3)
        self.assertEqual(plan["veo_lite"]["total_credits"], 120)

    def test_rights_gate_blocks(self):
        plan = vb.remake_plan(5)
        self.assertFalse(plan["executable"])
        self.assertIn("حقوقك", plan["blocked_reason"])

    def test_outside_format_rejected(self):
        with self.assertRaises(vb.BreakdownError):
            vb.remake_plan(5, target_seconds=90, rights_declared=True)


if __name__ == "__main__":
    unittest.main()
