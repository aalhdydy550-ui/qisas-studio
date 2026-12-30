#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import vivix_patterns as vp


class CreditMathTest(unittest.TestCase):
    def test_240_gems_about_40_seconds(self):
        # 7,000 gems ≈ 1,166s → ~6 gems/s
        r = vp.credit_math(240, 7000 / 1166, 15, expiry_days=7)
        self.assertTrue(r["ok"])
        self.assertEqual(r["full_clips"], 2)
        self.assertAlmostEqual(r["total_seconds"], 40.0,
                               delta=0.2)
        self.assertIn("7", r["warning_ar"])

    def test_invalid(self):
        self.assertFalse(vp.credit_math(-1, 6, 15)["ok"])
        self.assertFalse(vp.credit_math(240, 0, 15)["ok"])


class CurrencyTest(unittest.TestCase):
    def test_gems_do_not_pay_api(self):
        self.assertFalse(
            vp.currency_scope_gate("gems", "w_credits")["ok"])

    def test_same_currency_ok(self):
        self.assertTrue(
            vp.currency_scope_gate("gems", "gems")["ok"])


class CostTest(unittest.TestCase):
    def test_base_15s_720p(self):
        r = vp.cost_estimate(15)
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["total_usd"], 0.075)
        self.assertTrue(r["temporary_pricing"])

    def test_reference_video_dominates(self):
        r = vp.cost_estimate(15, ref_video_seconds=15)
        self.assertAlmostEqual(r["reference_usd"], 0.9)
        self.assertGreater(r["reference_usd"],
                           r["base_usd"] * 10)

    def test_duration_and_limits(self):
        self.assertFalse(vp.cost_estimate(20)["ok"])
        self.assertFalse(vp.cost_estimate(10, ref_images=9)["ok"])

    def test_speed_costs_more(self):
        slow = vp.cost_estimate(10)["total_usd"]
        fast = vp.cost_estimate(10, speed="ultrafast")["total_usd"]
        self.assertGreater(fast, slow)


class ModeBindingTest(unittest.TestCase):
    def test_frames_and_refs_exclusive(self):
        self.assertFalse(vp.mode_gate(True, False, 2)["ok"])
        self.assertEqual(vp.mode_gate(True)["mode"], "frames")

    def test_unbound_reference_fails(self):
        r = vp.prompt_binding([{"role": "وجه", "subject": ""}])
        self.assertFalse(r["ok"])
        ok = vp.prompt_binding(
            [{"role": "وجه البطل", "subject": "الرجل"}])
        self.assertTrue(ok["ok"])


class AudioJobTest(unittest.TestCase):
    def test_no_omar_no_publish(self):
        self.assertFalse(vp.native_audio_gate(True, False)["ok"])
        r = vp.native_audio_gate(True, True)
        self.assertTrue(r["ok"])
        self.assertTrue(r["mute_generated"])

    def test_failed_job_no_auto_paid_retry(self):
        r = vp.job_next_action("failed")
        self.assertTrue(r["ok"])
        self.assertFalse(r["auto_retry_paid"])
        self.assertFalse(vp.job_next_action("???")["ok"])


class UnlimitedTest(unittest.TestCase):
    def test_screenshot_unlimited_unverified(self):
        r = vp.unlimited_claim_gate(screenshot_only=True,
                                    days_left=22)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"],
                         "unlimited_unverified")

    def test_seller_pm_rejected(self):
        r = vp.unlimited_claim_gate(seller_pm_only=True)
        self.assertFalse(r["ok"])

    def test_official_priced_ok(self):
        r = vp.unlimited_claim_gate(
            official_source=True, price_known=True,
            days_left=22)
        self.assertTrue(r["ok"])


class EpisodeIngredientsTest(unittest.TestCase):
    def test_episode_clips_and_unknown_gen_time(self):
        r = vp.episode_clip_plan(60)
        self.assertTrue(r["ok"])
        self.assertEqual(r["clips"], 4)
        self.assertIsNone(r["gen_minutes_total"])
        self.assertIn("لم أتحقق", r["warning_ar"])

    def test_episode_gen_time_measured(self):
        r = vp.episode_clip_plan(55, gen_minutes_per_clip=2)
        self.assertEqual(r["clips"], 4)
        self.assertEqual(r["gen_minutes_total"], 8)

    def test_ingredient_rights_required(self):
        bad = vp.ingredients_gate(
            [{"role": "وجه", "subject": "البطل"}])
        self.assertFalse(bad["ok"])
        ok = vp.ingredients_gate(
            [{"role": "وجه", "subject": "البطل",
              "rights": True}])
        self.assertTrue(ok["ok"])


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        p = vp.plan_vivix_patterns()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertIn("detail_ar", p)


if __name__ == "__main__":
    unittest.main()
