#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import earn_app_patterns as e


class ClaimAuditTest(unittest.TestCase):
    def test_full_claim_ok(self):
        r = e.claim_audit(3, ["PayPal"], True, True, True, True)
        self.assertTrue(r["ok"])

    def test_missing_minimum_rejected(self):
        r = e.claim_audit(None, ["PayPal"], True, True, True, True)
        self.assertIn("min_withdrawal_unverified", r["issues"])

    def test_unnamed_fees_and_policy(self):
        r = e.claim_audit(3, ["PayPal"], False, False, True, True)
        self.assertIn("fees_unnamed", r["issues"])
        self.assertIn("automation_policy_unnamed", r["issues"])

    def test_country_and_source_required(self):
        r = e.claim_audit(3, ["PayPal"], True, True, False, False)
        self.assertIn("country_support_unverified", r["issues"])
        self.assertIn("source_undated", r["issues"])


class HourlyTest(unittest.TestCase):
    def test_simple_hourly(self):
        self.assertEqual(e.hourly_return(0.5, 5)["hourly_usd"], 6.0)

    def test_screenout_lowers_hourly(self):
        plain = e.hourly_return(0.5, 5)["hourly_usd"]
        with_out = e.hourly_return(0.5, 5, 0.5, 2)["hourly_usd"]
        self.assertLess(with_out, plain)

    def test_unavailable_not_zero(self):
        self.assertFalse(e.hourly_return(None, 5)["available"])
        self.assertFalse(e.hourly_return(0.5, 0)["available"])

    def test_bool_rejected(self):
        self.assertFalse(e.hourly_return(True, 5)["available"])


class WorthTest(unittest.TestCase):
    def test_short_good_survey_worth(self):
        self.assertTrue(e.survey_worth(0.3, 3, stars=5)["worth"])

    def test_low_hourly_left(self):
        r = e.survey_worth(0.05, 10, stars=5)
        self.assertFalse(r["worth"])
        self.assertEqual(r["reason"], "hourly_low")

    def test_too_long_left(self):
        self.assertEqual(
            e.survey_worth(2, 30)["reason"], "too_long")

    def test_low_stars_left(self):
        self.assertEqual(
            e.survey_worth(0.5, 3, stars=2)["reason"],
            "low_match_stars")


class CashoutTest(unittest.TestCase):
    def test_at_minimum_ok(self):
        self.assertTrue(e.cashout_gate(3, 3, True, True)["ok"])

    def test_below_minimum_missing(self):
        r = e.cashout_gate(2.5, 3, True, True)
        self.assertEqual(r["missing_usd"], 0.5)

    def test_below_minimum_fee_warns(self):
        r = e.cashout_gate(2.5, 3, True, True, below_min_fee_usd=3)
        self.assertEqual(r["reason"], "below_minimum_fee")

    def test_own_account_only(self):
        self.assertEqual(
            e.cashout_gate(5, 3, True, False)["reason"],
            "not_own_account")

    def test_method_must_exist(self):
        self.assertEqual(
            e.cashout_gate(5, 3, False, True)["reason"],
            "method_unavailable")


class PlanTest(unittest.TestCase):
    def test_routine_cap(self):
        self.assertEqual(e.routine_plan(15)["daily_minutes_cap"], 15)
        self.assertEqual(e.routine_plan(0)["daily_minutes_cap"], 20)

    def test_plan_shape(self):
        p = e.plan_earn_app_patterns()
        self.assertTrue(p["ok"])
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])


class SponsorGateTest(unittest.TestCase):
    def test_fit_offer_ok(self):
        r = e.sponsor_offer_gate(True, True, True, True,
                                 "media_buyer")
        self.assertTrue(r["ok"])

    def test_values_misfit_say_no(self):
        r = e.sponsor_offer_gate(False, True, True, True,
                                 "inbound")
        self.assertIn("values_misfit_say_no", r["issues"])

    def test_disclosure_and_terms_required(self):
        r = e.sponsor_offer_gate(True, False, False, False,
                                 "unknown")
        self.assertEqual(len(r["issues"]), 4)


class GiveFirstTest(unittest.TestCase):
    def test_specific_short_ask_ok(self):
        self.assertTrue(
            e.give_first_ask_gate(True, True, 10, True)["ok"])

    def test_vague_long_ask_rejected(self):
        r = e.give_first_ask_gate(False, False, 60, False)
        self.assertEqual(len(r["issues"]), 4)


class MediocreGateTest(unittest.TestCase):
    def test_excellent_kept(self):
        self.assertEqual(e.mediocre_keep_gate(9)["action"],
                         "keep")

    def test_mediocre_help_once_then_stop(self):
        self.assertEqual(
            e.mediocre_keep_gate(8)["action"],
            "help_or_move_once")
        self.assertEqual(
            e.mediocre_keep_gate(7, True, True)["action"],
            "stop_after_help")

    def test_unavailable_not_zero(self):
        self.assertEqual(
            e.mediocre_keep_gate(None)["action"],
            "unavailable")


if __name__ == "__main__":
    unittest.main()
