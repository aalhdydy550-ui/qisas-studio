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

class TestReviewerEyeAndAppeal(unittest.TestCase):
    def test_top_template_video_blocks_readiness(self):
        vids = [
            {"title": "old slideshow", "views": 9000,
             "watch_hours": 3000, "template_only": True,
             "human_fingerprint": False},
            {"title": "new original", "views": 100,
             "watch_hours": 5, "template_only": False,
             "human_fingerprint": True},
        ]
        audit = y.reviewer_eye_audit(vids)
        self.assertFalse(audit["ready"])
        self.assertEqual(audit["flagged"][0]["title"],
                         "old slideshow")

    def test_original_channel_ready(self):
        vids = [{"title": "a", "views": 10, "watch_hours": 1,
                 "template_only": False,
                 "human_fingerprint": True}]
        self.assertTrue(y.reviewer_eye_audit(vids)["ready"])
        self.assertFalse(y.reviewer_eye_audit([])["ready"])

    def test_appeal_only_when_original_and_in_window(self):
        a = y.appeal_path(0.9, 3)
        self.assertEqual(a["path"], "appeal")
        self.assertTrue(a["do_not_delete_before_appeal"])
        self.assertEqual(y.appeal_path(0.9, 22)["path"],
                         "fix_and_reapply")
        self.assertEqual(y.appeal_path(0.4, 3)["wait_days"],
                         30)
        self.assertEqual(
            y.appeal_path(0.4, 3, first_rejection=False)
            ["wait_days"], 90)


if __name__ == "__main__":
    unittest.main()
