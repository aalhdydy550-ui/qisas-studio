# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import ypp_funnel_patterns as y


class TestYppFunnel(unittest.TestCase):
    def test_retention_math(self):
        self.assertEqual(y.views_needed(4000, 1), 240000)
        self.assertEqual(y.views_needed(4000, 6), 40000)
        with self.assertRaises(ValueError):
            y.views_needed(4000, 0)
        with self.assertRaises(ValueError):
            y.views_needed(4000, float("nan"))
        with self.assertRaises(ValueError):
            y.views_needed(True, 6)

    def test_current_channel_not_feasible_old(self):
        p = y.progress(
            {"subscribers": 70, "watch_hours": 2,
             "shorts_views_90d": 5800}, today="2026-12-20")
        self.assertEqual(p["days_left"], 42)
        self.assertFalse(p["old_threshold_feasible"])
        self.assertEqual(p["plan_on"], "new")
        self.assertAlmostEqual(
            p["required_per_day"]["watch_hours"], 95.19, places=2)

    def test_near_threshold_feasible(self):
        p = y.progress(
            {"subscribers": 990, "watch_hours": 3950},
            today="2026-12-20")
        self.assertTrue(p["old_threshold_feasible"])
        self.assertEqual(p["plan_on"], "old")

    def test_funnel_roles_and_rejected(self):
        f = y.funnel_plan()
        self.assertFalse(f["shorts_views_count_watch_hours"])
        self.assertTrue(
            f["related_video_link"]["required_per_short"])
        plan = y.plan_ypp_funnel(today="2026-12-20")
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("buy_subscribers_or_views",
                      plan["rejected"])
        self.assertIn("sub4sub_groups", plan["rejected"])


if __name__ == "__main__":
    unittest.main()
