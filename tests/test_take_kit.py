#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عدّة اللقطات وحزمة التسليم (أنماط من الصفر)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lib import take_kit as tk


class TestSession(unittest.TestCase):
    def test_estimate_and_phrases(self):
        r = tk.session("واحد اثنان ثلاثة|أربعة خمسة", wpm=150)
        self.assertEqual(r["total_words"], 5)
        self.assertAlmostEqual(r["estimated_s"], 2.0)
        self.assertEqual(len(r["phrases"]), 2)
        self.assertIn("take-report.md", r["take_folder"])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            tk.session("  | ")

    def test_bad_wpm_rejected(self):
        with self.assertRaises(ValueError):
            tk.session("نص", wpm=0)


class TestCandidate(unittest.TestCase):
    TAKES = [
        {"segment": "a", "take": "t1", "start_s": 1.0,
         "end_s": 4.0, "score": 5},
        {"segment": "a", "take": "t2", "start_s": 10.0,
         "end_s": 13.0, "score": 9},
        {"segment": "b", "take": "t1", "start_s": 20.0,
         "end_s": 25.0, "score": 7},
    ]

    def test_best_take_and_handles(self):
        r = tk.candidate(self.TAKES, handle_s=0.5)
        self.assertTrue(r["proposal_only"])
        self.assertEqual(r["plan"][0]["take"], "t2")
        self.assertEqual(r["plan"][0]["source_start_s"], 9.5)
        self.assertEqual(r["plan"][0]["source_end_s"], 13.5)

    def test_handle_clamps_at_zero(self):
        r = tk.candidate([{"segment": "a", "take": "t",
                           "start_s": 0.1, "end_s": 2.0,
                           "score": 1}], handle_s=0.5)
        self.assertEqual(r["plan"][0]["source_start_s"], 0.0)

    def test_empty_and_bad_interval_rejected(self):
        with self.assertRaises(ValueError):
            tk.candidate([])
        with self.assertRaises(ValueError):
            tk.candidate([{"segment": "a", "start_s": 5,
                           "end_s": 5, "score": 1}])


class TestDrift(unittest.TestCase):
    def test_offset_only(self):
        r = tk.drift(0, 2.0, 60, 62.0, at=30)
        self.assertEqual(r["offset_s"], 2.0)
        self.assertEqual(r["drift_ppm"], 0.0)
        self.assertEqual(r["corrected_s"], 32.0)

    def test_drift_detected(self):
        r = tk.drift(0, 0, 100, 100.1)
        self.assertAlmostEqual(r["drift_ppm"], 1000.0, places=1)

    def test_same_anchor_rejected(self):
        with self.assertRaises(ValueError):
            tk.drift(5, 5, 5, 6)


class TestHandoffReview(unittest.TestCase):
    def test_handoff_missing(self):
        r = tk.handoff(["approved_audio", "transcript"])
        self.assertFalse(r["complete"])
        self.assertIn("captions", r["missing"])

    def test_handoff_complete(self):
        r = tk.handoff([k for k, _ in tk.HANDOFF_EXPECTED])
        self.assertTrue(r["complete"])

    def test_review_flags(self):
        r = tk.review([
            {"edge": "e1", "silence_only": True, "handle_s": 0.2},
            {"edge": "e2", "handle_s": 0.2}])
        self.assertFalse(r["clean"])
        self.assertEqual(len(r["flagged"]), 1)

    def test_card_rejects_powershell(self):
        joined = " ".join(tk.CARD["rejected"])
        self.assertIn("PowerShell", joined)


if __name__ == "__main__":
    unittest.main()
