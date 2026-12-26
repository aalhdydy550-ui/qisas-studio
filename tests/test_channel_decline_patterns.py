#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تشخيص انحدار قناة — 2026-12-26."""
import unittest

from lib import channel_decline_patterns as cd


class TestDeclineAudit(unittest.TestCase):
    def test_spike_regression_not_collapse(self):
        # قمة 250 ألفًا/يوم وأساس 4 آلاف وحالي 5 آلاف:
        # رجوع من انفجار لا انهيار (حالة المنشور تقريبًا).
        r = cd.decline_audit(250000, 5000, 4000)
        self.assertEqual(r["verdict"], "spike_regression")

    def test_real_decline_below_baseline(self):
        r = cd.decline_audit(250000, 2000, 4000)
        self.assertEqual(r["verdict"], "real_decline")
        self.assertEqual(r["vs_baseline_pct"], -50.0)

    def test_missing_is_unavailable_not_zero(self):
        self.assertFalse(cd.decline_audit(None, 5000)["ok"])
        self.assertFalse(cd.decline_audit(100, None)["ok"])


class TestTrafficSplit(unittest.TestCase):
    def test_worst_source_named(self):
        r = cd.traffic_source_split(
            {"browse": 1000, "search": 500, "shorts": 2000},
            {"browse": 200, "search": 480, "shorts": 1900})
        self.assertEqual(r["worst_source"], "browse")

    def test_missing_source_unavailable(self):
        r = cd.traffic_source_split({"browse": 100}, {})
        self.assertFalse(r["ok"])


class TestRetentionCliff(unittest.TestCase):
    def test_cliff_second_named(self):
        r = cd.retention_cliff([(0, 100), (3, 60), (10, 55),
                                (30, 50)])
        self.assertTrue(r["is_cliff"])
        self.assertEqual(r["cliff_to_s"], 3.0)

    def test_gradual_no_cliff(self):
        r = cd.retention_cliff([(0, 100), (10, 95), (30, 90)])
        self.assertFalse(r["is_cliff"])

    def test_bad_curve_unavailable(self):
        self.assertFalse(cd.retention_cliff([(0, 100)])["ok"])
        self.assertFalse(cd.retention_cliff("x")["ok"])


class TestWinnerReplication(unittest.TestCase):
    def test_winners_above_double_median(self):
        vids = [{"topic": "أ", "views": 243},
                {"topic": "ب", "views": 81},
                {"topic": "ج", "views": 21},
                {"topic": "د", "views": 11},
                {"topic": "هـ", "views": 19}]
        r = cd.winner_replication(vids)
        self.assertIn("أ", r["winner_topics"])

    def test_small_sample_unavailable(self):
        self.assertFalse(cd.winner_replication(
            [{"topic": "أ", "views": 10}])["ok"])


class TestShortsFunnel(unittest.TestCase):
    def test_sound_funnel(self):
        self.assertTrue(cd.shorts_funnel_gate(
            "قصة جريج", "قصة جريج", True)["ok"])

    def test_missing_link_and_repost_rejected(self):
        r = cd.shorts_funnel_gate("أ", "أ", False,
                                  same_story=True)
        self.assertFalse(r["ok"])
        self.assertIn("related_link_missing", r["issues"])
        self.assertIn("same_story_repost", r["issues"])


class TestPolicyClaim(unittest.TestCase):
    def test_speculation_unverified(self):
        self.assertFalse(cd.policy_claim_gate()["ok"])

    def test_notice_is_evidence(self):
        r = cd.policy_claim_gate(limited_ads=True)
        self.assertTrue(r["ok"])
        self.assertIn("limited_ads", r["evidence"])


class TestPlan(unittest.TestCase):
    def test_plan_shape(self):
        r = cd.plan_channel_decline_patterns()
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertIn("retention_cliff", r["gates"])


if __name__ == "__main__":
    unittest.main()
