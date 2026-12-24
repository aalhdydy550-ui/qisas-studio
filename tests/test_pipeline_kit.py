#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عدّة خط إنتاج الفيديو (أنماط من الصفر)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lib import pipeline_kit as pk


class TestPlan(unittest.TestCase):
    def test_five_stages_with_our_tools(self):
        r = pk.plan("قصة البئر")
        self.assertEqual([s["stage"] for s in r["stages"]], list(pk.STAGES))
        self.assertIn("Piper", r["stages"][1]["tool"])
        self.assertEqual(r["size"], "720x1280")

    def test_empty_topic_rejected(self):
        with self.assertRaises(ValueError):
            pk.plan("  ")

    def test_bad_format_rejected(self):
        with self.assertRaises(ValueError):
            pk.plan("موضوع", fmt="square")


class TestQueue(unittest.TestCase):
    def test_sorted_queue(self):
        r = pk.queue([
            {"platform": "youtube", "slot": "21:00", "title": "أ"},
            {"platform": "facebook", "slot": "09:00", "title": "ب"},
        ])
        self.assertEqual(r["count"], 2)
        self.assertEqual(r["queue"][0]["slot"], "09:00")

    def test_double_publish_rejected(self):
        with self.assertRaises(ValueError):
            pk.queue([
                {"platform": "tiktok", "slot": "22:00", "title": "أ"},
                {"platform": "tiktok", "slot": "22:00", "title": "ب"},
            ])

    def test_off_slot_rejected(self):
        with self.assertRaises(ValueError):
            pk.queue([{"platform": "youtube", "slot": "09:00", "title": "أ"}])


class TestReview(unittest.TestCase):
    def test_strong_video_repeat_pattern(self):
        r = pk.review(views=2000, answers=10, baseline_views=1000)
        self.assertEqual(r["answers_per_1000_views"], 5.0)
        self.assertIn("كرّر", r["decision"])

    def test_weak_video_change_hook(self):
        r = pk.review(views=100, answers=0, baseline_views=1000)
        self.assertIn("غيّر", r["decision"])

    def test_bad_numbers_rejected(self):
        with self.assertRaises(ValueError):
            pk.review(views=-1, answers=0, baseline_views=100)


class TestGate(unittest.TestCase):
    def test_pass(self):
        r = pk.gate(5, 1.8, 55, True, True)
        self.assertTrue(r["pass"])

    def test_dilemma_present_fails_gate(self):
        # المعضلة محذوفة نهائيًا 2026-12-17: حضورها يُسقط.
        r = pk.gate(5, 1.8, 55, True, False)
        self.assertFalse(r["pass"])
        self.assertFalse(r["checks"]["dilemma_absent"])
        self.assertIn("none-2026-12-17", pk.plan("قصة")["dilemma"])

    def test_fail_names_checks(self):
        r = pk.gate(9, 3.0, 55, False, True)
        self.assertFalse(r["pass"])
        self.assertFalse(r["checks"]["hook_words_le_7"])
        self.assertFalse(r["checks"]["text_below_picture_only"])



class MoonReelPatterns(unittest.TestCase):
    def test_cookie_bridge_rejected(self):
        self.assertFalse(pk.session_bridge_gate(True, False)["pass"])
        self.assertTrue(pk.session_bridge_gate(False, True)["pass"])

    def test_package_needs_omar_first(self):
        m = pk.package_manifest("قصة الدين", False)
        self.assertFalse(m["ready"])
        self.assertTrue(m["review_before_production"])
        self.assertEqual(len(m["outputs"]), 2)

    def test_style_dna_measured_not_copied(self):
        d = pk.style_dna_profile(12.0, 4.5, 6)
        self.assertFalse(d["copy_content"])
        with self.assertRaises(ValueError):
            pk.style_dna_profile(0, 4.5, 6)


if __name__ == "__main__":
    unittest.main()
