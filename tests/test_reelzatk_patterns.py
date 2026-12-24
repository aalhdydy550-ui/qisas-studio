#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط Reelzatk — حساب مسارات وبوابات BYOK."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(__file__), ".."))
from lib import reelzatk_patterns as rz  # noqa: E402


class TokenEstimateTest(unittest.TestCase):
    def test_official_formula_5s_720p(self):
        self.assertEqual(rz.token_estimate(5, 1280, 720), 108000)

    def test_vertical_equals_horizontal(self):
        self.assertEqual(rz.token_estimate(5, 720, 1280),
                         rz.token_estimate(5, 1280, 720))

    def test_reference_video_adds_input_seconds(self):
        self.assertEqual(
            rz.token_estimate(5, 1280, 720, input_seconds=5),
            216000)

    def test_bad_numbers_rejected(self):
        for bad in (True, math.nan, math.inf, 0, -1, "5"):
            with self.assertRaises(ValueError):
                rz.token_estimate(bad, 1280, 720)


class RouteCostTest(unittest.TestCase):
    def test_direct_token_route(self):
        cost = rz.route_cost(rz.PRICE_SNAPSHOT[0])
        self.assertAlmostEqual(cost["usd_per_clip"], 1.1556, 4)
        self.assertEqual(cost["tokens"], 108000)
        self.assertFalse(cost["stale"])

    def test_reference_video_lower_rate_higher_total(self):
        plain = rz.route_cost(rz.PRICE_SNAPSHOT[0])
        ref = rz.route_cost(rz.PRICE_SNAPSHOT[0], input_seconds=5)
        self.assertGreater(ref["usd_per_clip"],
                           plain["usd_per_clip"])
        self.assertAlmostEqual(ref["usd_per_clip"], 1.3824, 4)

    def test_credits_route_and_tries(self):
        cost = rz.route_cost(rz.PRICE_SNAPSHOT[1], tries=3)
        self.assertAlmostEqual(cost["usd_per_clip"], 1.7208, 4)
        self.assertAlmostEqual(cost["usd_total"], 5.1625, 4)

    def test_stale_price_flagged(self):
        old = dict(rz.PRICE_SNAPSHOT[0], checked="2026-01-01")
        self.assertTrue(rz.route_cost(old)["stale"])
        nodate = dict(rz.PRICE_SNAPSHOT[0], checked="")
        self.assertTrue(rz.route_cost(nodate)["stale"])

    def test_unknown_kind_rejected(self):
        with self.assertRaises(ValueError):
            rz.route_cost({"name": "x", "kind": "magic"})


class ClaimAuditTest(unittest.TestCase):
    def test_double_claim_not_supported_monthly(self):
        audit = rz.claim_audit(2.0, list(rz.PRICE_SNAPSHOT))
        self.assertFalse(audit["supported"])
        self.assertAlmostEqual(audit["measured_ratio"], 1.489, 3)
        self.assertEqual(audit["cheapest"],
                         "byteplus-seedance-2.5-720p")

    def test_annual_plan_flips_cheapest(self):
        annual = dict(rz.PRICE_SNAPSHOT[1],
                      name="higgsfield-plus-annual",
                      plan_usd=30)
        compared = rz.compare_routes(
            [rz.PRICE_SNAPSHOT[0], annual])
        self.assertEqual(compared["cheapest"],
                         "higgsfield-plus-annual")

    def test_supported_when_measured_reaches_claim(self):
        audit = rz.claim_audit(1.4, list(rz.PRICE_SNAPSHOT))
        self.assertTrue(audit["supported"])


class DraftFirstTest(unittest.TestCase):
    def test_expected_cost(self):
        plan = rz.draft_first_plan(0.51, 1.16, 0.5)
        self.assertAlmostEqual(plan["expected_usd"], 1.09, 4)
        self.assertTrue(plan["worth_it"])

    def test_not_worth_it_said_plainly(self):
        plan = rz.draft_first_plan(0.51, 1.16, 1.0)
        self.assertFalse(plan["worth_it"])
        self.assertLess(plan["saves_usd"], 0)


class ByokGateTest(unittest.TestCase):
    GOOD = {"service": "BytePlus ModelArk",
            "approved_amount_usd": 5,
            "commercial_use_confirmed": True,
            "watermark": "none", "voice": "omar_original"}

    def test_good_manifest_passes(self):
        self.assertTrue(rz.byok_gate(dict(self.GOOD))["ok"])

    def test_paid_without_approval_blocked(self):
        bad = dict(self.GOOD, approved_amount_usd=None)
        result = rz.byok_gate(bad)
        self.assertFalse(result["ok"])

    def test_secret_value_rejected_not_echoed(self):
        bad = dict(self.GOOD, note="sk-live-1234567890")
        result = rz.byok_gate(bad)
        self.assertFalse(result["ok"])
        self.assertNotIn("sk-live", str(result))

    def test_tts_voice_and_watermark_blocked(self):
        bad = dict(self.GOOD, voice="elevenlabs",
                   watermark="present")
        result = rz.byok_gate(bad)
        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["problems"]), 2)


class PlanTest(unittest.TestCase):
    def test_plan_shape_and_banned(self):
        plan = rz.plan_reelzatk_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("claim_audit", plan["gates"])
        for method in ("elevenlabs_voiceover", "voice_clone",
                       "paid_without_approval",
                       "copy_repo_code", "region_bypass"):
            self.assertFalse(rz.reject_banned(method)["allowed"])


if __name__ == "__main__":
    unittest.main()
