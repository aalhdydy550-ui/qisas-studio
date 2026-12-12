#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات فحص الخط الزمني للكابشن (نمط مسح Y2A-Auto)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import caption_timeline_qc as qc


def cues(*spans):
    return [{"start": s, "end": e, "text": "عبارة"} for s, e in spans]


class TestTimeline(unittest.TestCase):
    def test_healthy_short_passes(self):
        spans = [(i * 3.0, i * 3.0 + 2.6) for i in range(19)]
        report = qc.check_timeline(cues(*spans), 57.0)
        self.assertEqual(report["outcome"], qc.PASS, report)

    def test_low_coverage_fails(self):
        report = qc.check_timeline(cues((0, 2), (10, 12)), 57.0)
        self.assertEqual(report["outcome"], qc.FAIL)
        self.assertIn("low_coverage", report["problems"])

    def test_long_gap_fails(self):
        spans = [(0, 20), (26, 55)]
        report = qc.check_timeline(cues(*spans), 57.0)
        self.assertIn("long_gap", report["problems"])

    def test_tail_blank_beyond_tolerance_fails(self):
        # ذيل 17ث في فيديو 57ث: فوق الأصغر من 3ث و15٪
        report = qc.check_timeline(cues((0, 40)), 57.0)
        self.assertIn("tail_blank", report["problems"])

    def test_malformed_counted_not_zeroed(self):
        bad = [{"start": "x", "end": 2, "text": ""},
               {"start": 5, "end": 4, "text": ""},
               {"start": float("inf"), "end": 9, "text": ""}]
        good = cues(*[(i * 3.0, i * 3.0 + 2.6) for i in range(19)])
        report = qc.check_timeline(good + bad, 57.0)
        self.assertEqual(report["malformed"], 3)
        self.assertIn("malformed_cues", report["problems"])

    def test_zero_duration_ratio_hard_fail(self):
        spans = [(i * 2.0, i * 2.0 + 1.8) for i in range(6)]
        spans += [(30 + i, 30 + i) for i in range(4)]  # 4/10 = 40٪
        report = qc.check_timeline(cues(*spans), 57.0)
        self.assertIn("zero_duration_fail", report["problems"])
        self.assertEqual(report["outcome"], qc.FAIL)

    def test_no_cues_unavailable(self):
        report = qc.check_timeline([], 57.0)
        self.assertEqual(report["outcome"], qc.UNAVAILABLE)


class TestBurnGate(unittest.TestCase):
    def test_disabled_passes_even_on_failure(self):
        ok, reason = qc.burn_gate(False, {"outcome": qc.FAIL})
        self.assertTrue(ok)
        self.assertEqual(reason, "qc_disabled_by_user")

    def test_unavailable_blocks(self):
        ok, reason = qc.burn_gate(True, {"outcome": qc.UNAVAILABLE})
        self.assertFalse(ok)
        self.assertEqual(reason, "qc_unavailable")

    def test_failed_blocks_pass_allows(self):
        self.assertFalse(qc.burn_gate(True, {"outcome": qc.FAIL})[0])
        self.assertTrue(qc.burn_gate(True, {"outcome": qc.PASS})[0])


class TestQuarantine(unittest.TestCase):
    def test_rename_preserves_content_and_avoids_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "caps.ass")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("محتوى")
            first = qc.quarantine_rejected(path)
            self.assertTrue(first.endswith(".rejected.ass"))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("ثانٍ")
            second = qc.quarantine_rejected(path)
            self.assertNotEqual(first, second)
            with open(first, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "محتوى")


if __name__ == "__main__":
    unittest.main()
