#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import ai_series_patterns as a


class FreeEpisodesClaim(unittest.TestCase):
    def test_supported_claim(self):
        r = a.free_episodes_claim_gate(
            claimed_episodes=10, credits_total=1000,
            credits_per_clip=10, clips_per_episode=5,
            credit_expiry_days=30, watermark=False,
            commercial_license=True, account_required=True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["max_episodes_from_credits"], 20)

    def test_hundred_episodes_overstated(self):
        # Flow-like: 50 credits, 10/clip, 5 clips/episode.
        r = a.free_episodes_claim_gate(
            claimed_episodes=100, credits_total=50,
            credits_per_clip=10, clips_per_episode=5,
            credit_expiry_days=1, watermark=False,
            commercial_license=True, account_required=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["max_episodes_from_credits"], 1)
        self.assertIn("credits_short", r["blockers"])

    def test_missing_units_unverified_not_zero(self):
        r = a.free_episodes_claim_gate(claimed_episodes=100)
        self.assertEqual(r["verdict"], "unverified")
        self.assertEqual(r["missing_ar"], "غير متاح")
        self.assertIn("credits_total", r["missing"])

    def test_watermark_and_no_license_block(self):
        r = a.free_episodes_claim_gate(
            claimed_episodes=1, credits_total=1000,
            credits_per_clip=10, clips_per_episode=5,
            credit_expiry_days=7, watermark=True,
            commercial_license=False, account_required=True)
        self.assertFalse(r["ok"])
        self.assertIn("watermarked_free", r["blockers"])
        self.assertIn("no_commercial_license", r["blockers"])

    def test_bool_is_not_a_number(self):
        r = a.free_episodes_claim_gate(
            claimed_episodes=True, credits_total=1000,
            credits_per_clip=10, clips_per_episode=5,
            credit_expiry_days=7, watermark=False,
            commercial_license=True, account_required=True)
        self.assertEqual(r["verdict"], "unverified")


class EpisodeTrueCost(unittest.TestCase):
    def test_cost_with_retries(self):
        r = a.episode_true_cost(10, 5, 1.4, 0.02)
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["credits_per_episode"], 70.0)
        self.assertAlmostEqual(r["money_cost"], 1.4)

    def test_missing_price_unavailable_not_zero(self):
        r = a.episode_true_cost(10, 5, 1)
        self.assertTrue(r["ok"])
        self.assertIsNone(r["money_cost"])
        self.assertEqual(r["money_cost_ar"], "غير متاح")

    def test_missing_units_rejected(self):
        self.assertFalse(a.episode_true_cost(10, None, 1)["ok"])

    def test_attempts_below_one_rejected(self):
        r = a.episode_true_cost(10, 5, 0.5)
        self.assertEqual(r["reason"], "attempts_below_one")


class Publishable(unittest.TestCase):
    def test_credits_bind(self):
        r = a.publishable_episodes(500, 50, 30, 2)
        self.assertEqual(r["publishable"], 10)
        self.assertEqual(r["binding"], "credits")

    def test_expiry_binds(self):
        r = a.publishable_episodes(100000, 50, 7, 1)
        self.assertEqual(r["publishable"], 7)
        self.assertEqual(r["binding"], "expiry")

    def test_missing_unavailable(self):
        r = a.publishable_episodes(500, 50, None, 1)
        self.assertFalse(r["ok"])
        self.assertEqual(r["publishable_ar"], "غير متاح")


class DisclosureOriginality(unittest.TestCase):
    def _ok(self, **kw):
        base = dict(platform="youtube", realistic=True,
                    ai_voice=False, omar_original=True,
                    disclosure_done=True,
                    materially_varied=True, human_vision=True,
                    presented_as_human=False)
        base.update(kw)
        return a.disclosure_originality_gate(**base)

    def test_all_documented_ok(self):
        self.assertTrue(self._ok()["ok"])

    def test_ai_voice_replacing_omar_rejected(self):
        r = self._ok(ai_voice=True, omar_original=False)
        self.assertEqual(r["reason"],
                         "ai_voice_replaces_omar")

    def test_ai_as_human_rejected(self):
        r = self._ok(presented_as_human=True)
        self.assertEqual(r["reason"], "ai_as_human")

    def test_realistic_without_disclosure_blocked(self):
        r = self._ok(disclosure_done=False)
        self.assertEqual(r["reason"], "disclosure_required")

    def test_template_series_inauthentic_risk(self):
        r = self._ok(materially_varied=False)
        self.assertEqual(r["reason"], "inauthentic_risk")

    def test_missing_checks_blocked(self):
        r = a.disclosure_originality_gate(platform="tiktok")
        self.assertEqual(r["reason"], "missing_checks")


class CharacterConsistency(unittest.TestCase):
    def test_fixed_reference_checked_ok(self):
        r = a.character_consistency_gate(True, True, 12, False)
        self.assertTrue(r["ok"])
        self.assertEqual(r["episodes_checked"], 12)

    def test_no_reference_rejected(self):
        r = a.character_consistency_gate(False, True, 12, False)
        self.assertEqual(r["reason"], "no_fixed_reference")

    def test_unchecked_drift_unverified(self):
        r = a.character_consistency_gate(True, False, None,
                                         False)
        self.assertEqual(r["reason"], "drift_unchecked")

    def test_drift_found_blocked(self):
        r = a.character_consistency_gate(True, True, 3, True)
        self.assertEqual(r["reason"], "drift_found")


class SingleToolDependency(unittest.TestCase):
    def test_export_fallback_owned_ok(self):
        self.assertTrue(a.single_tool_dependency_gate(
            True, True, True)["ok"])

    def test_single_tool_rejected(self):
        r = a.single_tool_dependency_gate(False, False, True)
        self.assertFalse(r["ok"])
        self.assertIn("no_export", r["blockers"])
        self.assertIn("no_fallback", r["blockers"])


class Plan(unittest.TestCase):
    def test_plan_shape(self):
        r = a.plan_ai_series_patterns()
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertIn("gates", r)


if __name__ == "__main__":
    unittest.main()
