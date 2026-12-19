# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import seedance_motion as sm  # noqa: E402


class TestSeedanceMotion(unittest.TestCase):
    def test_budget_math(self):
        self.assertEqual(sm.clip_cost(6), 30)
        self.assertEqual(sm.MAX_CLIPS_PER_DAY, 4)

    def test_no_clip_falls_back_still(self):
        r = sm.plan_daily_motion(today="2026-12-18")
        self.assertEqual(r["mode"], "still")
        self.assertEqual(r["reason"], "seedance_not_monetized")
        self.assertFalse(r["paid"])

    def test_generation_failure_falls_back(self):
        r = sm.plan_daily_motion(cfg={"motion": {"monetized_line": False}}, generation_error="unusual activity",
                                 today="2026-12-18")
        self.assertEqual((r["mode"], r["reason"]),
                         ("still", "generation_failed"))

    def test_exhausted_credits_fall_back(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = os.path.join(d, "ledger.json")
            with open(ledger, "w", encoding="utf-8") as fh:
                json.dump({"date": "2026-12-18", "spent": 120,
                           "clips": []}, fh)
            clip = os.path.join(d, "clip.mp4")
            open(clip, "wb").write(b"x")
            r = sm.plan_daily_motion(
                cfg={"motion": {"monetized_line": False}},
                clip_path=clip, today="2026-12-18",
                ledger_path=ledger)
            self.assertEqual(r["reason"], "free_credits_exhausted")

    def test_clip_within_budget_approved_and_spend_capped(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = os.path.join(d, "ledger.json")
            clip = os.path.join(d, "clip.mp4")
            open(clip, "wb").write(b"x")
            r = sm.plan_daily_motion(
                cfg={"motion": {"monetized_line": False}},
                clip_path=clip, today="2026-12-18",
                ledger_path=ledger)
            self.assertEqual(r["mode"], "seedance")
            for _ in range(4):
                self.assertTrue(sm.record_spend(
                    ledger, today="2026-12-18")["recorded"])
            self.assertFalse(sm.record_spend(
                ledger, today="2026-12-18")["recorded"])
            # يوم جديد يصفّر الدفتر
            r2 = sm.plan_daily_motion(clip_path=clip,
                                      today="2026-12-19",
                                      ledger_path=ledger)
            self.assertEqual(r2["remaining_today"], 120)


if __name__ == "__main__":
    unittest.main()
