#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import claude_reel_patterns as cr


class ClaimGateTest(unittest.TestCase):
    def test_299_comment_price_unverified(self):
        r = cr.claim_gate(skill_price_usd=299)
        self.assertFalse(r["ok"])
        self.assertIn("لم أتحقق", r["detail_ar"])

    def test_official_price_ok(self):
        self.assertTrue(cr.claim_gate(
            skill_price_usd=299,
            skill_price_source="official")["ok"])


class ReferenceSetTest(unittest.TestCase):
    def test_14_120_study_ok(self):
        self.assertTrue(cr.reference_set_gate(14, 120)["ok"])

    def test_reuse_media_rejected(self):
        self.assertFalse(cr.reference_set_gate(
            14, 120, reuse_media=True)["ok"])

    def test_thin_set_rejected(self):
        self.assertFalse(cr.reference_set_gate(3, 10)["ok"])


class BreakdownPackTest(unittest.TestCase):
    def test_full_keys(self):
        self.assertTrue(cr.style_breakdown(
            cr.BREAKDOWN_KEYS)["ok"])

    def test_missing_key_named(self):
        r = cr.style_breakdown(("captions", "hooks"))
        self.assertFalse(r["ok"])
        self.assertIn("ui_pops", r["missing"])

    def test_pack_three_parts_own(self):
        self.assertTrue(cr.skill_pack_gate(
            True, True, True)["ok"])
        self.assertFalse(cr.skill_pack_gate(
            True, True, False)["ok"])
        self.assertFalse(cr.skill_pack_gate(
            True, True, True, own_assets=False)["ok"])


class ScenePlanTest(unittest.TestCase):
    def test_plan_4_options(self):
        self.assertTrue(cr.scene_plan_gate(12, 4, 15)["ok"])

    def test_build_before_plan_rejected(self):
        self.assertFalse(cr.scene_plan_gate(
            12, 4, 15, plan_before_build=False)["ok"])

    def test_single_option_rejected(self):
        self.assertFalse(cr.scene_plan_gate(12, 1, 15)["ok"])


class HookCaptionTest(unittest.TestCase):
    def test_hook_triple_below(self):
        self.assertTrue(cr.hook_triple(
            True, True, True)["ok"])

    def test_text_above_rejected(self):
        self.assertFalse(cr.hook_triple(
            True, True, True,
            text_below_picture=False)["ok"])

    def test_omar_only(self):
        self.assertFalse(cr.caption_style_gate(
            omar_original=False)["ok"])
        self.assertTrue(cr.caption_style_gate()["ok"])


class RevisionBudgetTest(unittest.TestCase):
    def test_measured_total(self):
        r = cr.revision_budget(40, 10, 2)
        self.assertTrue(r["ok"])
        self.assertEqual(r["total_minutes"], 60)

    def test_unmeasured_rejected(self):
        self.assertFalse(cr.revision_budget(
            40, 10, 2, measured=False)["ok"])


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        p = cr.plan_claude_reel_patterns()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertTrue(p["ok"])
        self.assertEqual(len(p["gates"]), 8)


if __name__ == "__main__":
    unittest.main()
