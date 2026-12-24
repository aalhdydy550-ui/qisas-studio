#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات بوابة إخراج الحركة (lib.motion_direction)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import motion_direction as md


def good_plan():
    return {
        "personality": "tense_reveal",
        "signature_easing": "ease_out_back",
        "seed": 42,
        "zone": "supporting_strip",
        "video_duration_s": 55,
        "has_reveal_moment": True,
        "reveal": {"anticipation_s": 0.15, "freeze_s": 0.1,
                   "recovery_s": 0.3},
        "elements": [
            {"kind": "enter", "easing": "ease_out_back",
             "duration_s": 0.3, "start_s": 0.0, "overshoot_pct": 8,
             "group": "strip"},
            {"kind": "enter", "easing": "ease_out_back",
             "duration_s": 0.3, "start_s": 0.06, "overshoot_pct": 8,
             "group": "strip"},
            {"kind": "enter", "easing": "ease_out_back",
             "duration_s": 0.3, "start_s": 0.12, "overshoot_pct": 8,
             "group": "strip"},
            {"kind": "enter", "easing": "ease_out_back",
             "duration_s": 0.3, "start_s": 0.18, "overshoot_pct": 8,
             "group": "strip"},
            {"kind": "counter", "easing": "linear", "duration_s": 1.0,
             "start_s": 0.2},
        ],
        "transitions": [{"family": "fade", "duration_s": 0.3}],
    }


class TestEase(unittest.TestCase):
    def test_endpoints_and_purity(self):
        for name in md.EASINGS:
            self.assertAlmostEqual(md.ease(name, 0.0), 0.0, places=6)
            self.assertAlmostEqual(md.ease(name, 1.0), 1.0, places=6)
            self.assertEqual(md.ease(name, 0.5), md.ease(name, 0.5))

    def test_back_overshoots_only_with_pct(self):
        self.assertGreater(md.ease("ease_out_back", 0.8, 10), 1.0)
        self.assertLessEqual(md.ease("ease_out_back", 0.8, 0), 1.0)

    def test_bad_input_fails_closed(self):
        with self.assertRaises(ValueError):
            md.ease("bounce", 0.5)
        with self.assertRaises(ValueError):
            md.ease("linear", 1.5)


class TestValidate(unittest.TestCase):
    def test_good_plan_ok(self):
        result = md.validate_motion_plan(good_plan())
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["stats"]["signature_share"], 1.0)

    def test_linear_spatial_and_missing_seed_rejected(self):
        plan = good_plan()
        del plan["seed"]
        plan["elements"][0]["easing"] = "linear"
        result = md.validate_motion_plan(plan)
        self.assertFalse(result["ok"])
        self.assertTrue(any("بذرة" in e for e in result["errors"]))
        self.assertTrue(any("خطي" in e for e in result["errors"]))

    def test_signature_share_below_80_rejected(self):
        plan = good_plan()
        for el in plan["elements"][:3]:
            el["easing"] = "ease_out_cubic"
        result = md.validate_motion_plan(plan)
        self.assertFalse(result["ok"])
        self.assertTrue(any("80" in e for e in result["errors"]))

    def test_overshoot_cap_by_personality(self):
        plan = good_plan()
        plan["personality"] = "calm_story"
        plan["signature_easing"] = "ease_out_cubic"
        for el in plan["elements"]:
            if el["kind"] == "enter":
                el["easing"] = "ease_out_cubic"
                el["duration_s"] = 0.45
        result = md.validate_motion_plan(plan)
        self.assertFalse(result["ok"])
        self.assertTrue(any("تجاوز" in e for e in result["errors"]))

    def test_exit_must_be_fast_and_accelerating(self):
        plan = good_plan()
        plan["elements"].append(
            {"kind": "exit", "easing": "ease_out_back",
             "duration_s": 0.9, "start_s": 3.0})
        result = md.validate_motion_plan(plan)
        self.assertFalse(result["ok"])

    def test_local_character_and_top_text_banned(self):
        plan = good_plan()
        plan["local_character_animation"] = True
        plan["text_zone"] = "top"
        result = md.validate_motion_plan(plan)
        self.assertFalse(result["ok"])
        self.assertEqual(len([e for e in result["errors"]
                              if "ممنوع" in e]), 2)

    def test_two_transition_families_rejected(self):
        plan = good_plan()
        plan["transitions"].append({"family": "wipe", "duration_s": 0.2})
        self.assertFalse(md.validate_motion_plan(plan)["ok"])

    def test_reveal_phases_required_in_bounds(self):
        plan = good_plan()
        plan["reveal"]["freeze_s"] = 0.0
        result = md.validate_motion_plan(plan)
        self.assertFalse(result["ok"])
        self.assertTrue(any("freeze_s" in e for e in result["errors"]))

    def test_stagger_step_bounds(self):
        plan = good_plan()
        plan["elements"][1]["start_s"] = 0.4
        self.assertFalse(md.validate_motion_plan(plan)["ok"])


class TestReviewAndRoute(unittest.TestCase):
    def test_review_needs_contact_sheet_and_recheck(self):
        self.assertFalse(md.review_loop_verdict([])["ready"])
        self.assertFalse(md.review_loop_verdict(
            [{"contact_sheet": False, "worst_fix": "x",
              "rechecked": True}])["ready"])
        self.assertFalse(md.review_loop_verdict(
            [{"contact_sheet": True, "worst_fix": "قصّ الكابشن",
              "rechecked": False}])["ready"])
        self.assertTrue(md.review_loop_verdict(
            [{"contact_sheet": True, "worst_fix": "قصّ الكابشن",
              "rechecked": True}])["ready"])

    def test_route_never_installs_and_names_license(self):
        route = md.route_engine("product_promo", team_size=5)
        self.assertFalse(route["install"])
        self.assertIn("Remotion", route["license_note_ar"])
        self.assertIn(">3", route["license_note_ar"])
        self.assertEqual(md.route_engine("story_film")["engine"],
                         "flow_veo_lite")
        with self.assertRaises(ValueError):
            md.route_engine("unknown_job")


if __name__ == "__main__":
    unittest.main()
