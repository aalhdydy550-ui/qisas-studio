#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import cue_agent_patterns as cp


class FreeTicketAuditTest(unittest.TestCase):
    def test_ticket_free_addons_paid_is_misleading(self):
        r = cp.free_ticket_audit(True, [
            {"name": "دخول مبكر", "price_usd": 0,
             "included": True},
            {"name": "Plus", "price_usd": 20,
             "included": True},
            {"name": "حاسوب سحابي", "price_usd": 39,
             "included": False},
            {"name": "رقم خاص", "price_usd": 9.99,
             "included": False}])
        self.assertTrue(r["misleading"])
        self.assertEqual(len(r["paid_addons"]), 2)
        self.assertEqual(r["included_value_usd"], 20.0)

    def test_all_included_not_misleading(self):
        r = cp.free_ticket_audit(True, [
            {"name": "دخول", "price_usd": 0,
             "included": True}])
        self.assertFalse(r["misleading"])

    def test_empty_components_rejected(self):
        with self.assertRaises(ValueError):
            cp.free_ticket_audit(True, [])

    def test_negative_price_rejected(self):
        with self.assertRaises(ValueError):
            cp.free_ticket_audit(True, [
                {"name": "x", "price_usd": -1}])


class AgentIdentityGateTest(unittest.TestCase):
    def _ok(self):
        return {"ai_disclosure": True,
                "revoke_immediate": True,
                "parts": {
                    "email": {"scope": "مهام فقط"},
                    "wallet": {"scope": "حجوزات",
                               "budget_cap_usd": 10,
                               "approval_per_payment": True}}}

    def test_scoped_identity_allowed(self):
        self.assertTrue(
            cp.agent_identity_gate(self._ok())["allowed"])

    def test_impersonation_blocked(self):
        i = self._ok()
        i["impersonates_user"] = True
        self.assertFalse(cp.agent_identity_gate(i)["allowed"])

    def test_wallet_without_cap_blocked(self):
        i = self._ok()
        i["parts"]["wallet"] = {"scope": "حجوزات"}
        r = cp.agent_identity_gate(i)
        self.assertFalse(r["allowed"])
        self.assertTrue(any("سقف" in p
                            for p in r["problems"]))

    def test_personal_accounts_blocked(self):
        i = self._ok()
        i["uses_personal_accounts"] = True
        self.assertFalse(cp.agent_identity_gate(i)["allowed"])


class ChannelReachPlanTest(unittest.TestCase):
    def test_one_channel_opt_in_allowed(self):
        r = cp.channel_reach_plan(["telegram"], True)
        self.assertTrue(r["allowed"])
        self.assertEqual(r["first_channel"], "telegram")

    def test_many_channels_blocked(self):
        r = cp.channel_reach_plan(
            ["whatsapp", "telegram", "slack"], True)
        self.assertFalse(r["allowed"])

    def test_referral_harvest_blocked(self):
        r = cp.channel_reach_plan(["web"], True,
                                  referral_codes=5)
        self.assertFalse(r["allowed"])

    def test_unknown_channel_rejected(self):
        with self.assertRaises(ValueError):
            cp.channel_reach_plan(["sms"], True)


class BackgroundTaskGateTest(unittest.TestCase):
    def _ok(self):
        return {"name": "متابعة", "log": True,
                "kill_switch": True, "timeout_minutes": 30,
                "actions": ["pay"], "human_approval": True}

    def test_gated_task_allowed(self):
        self.assertTrue(
            cp.background_task_gate(self._ok())["allowed"])

    def test_pay_without_approval_blocked(self):
        t = self._ok()
        t["human_approval"] = False
        self.assertFalse(cp.background_task_gate(t)["allowed"])

    def test_external_input_as_command_blocked(self):
        t = self._ok()
        t["external_input_as_command"] = True
        self.assertFalse(cp.background_task_gate(t)["allowed"])

    def test_no_kill_switch_blocked(self):
        t = self._ok()
        t["kill_switch"] = False
        self.assertFalse(cp.background_task_gate(t)["allowed"])


class InviteClaimAuditTest(unittest.TestCase):
    def test_comment_codes_and_no_country_list(self):
        r = cp.invite_claim_audit(True, 9, False)
        self.assertTrue(r["official_code_limited"])
        self.assertEqual(len(r["problems"]), 2)

    def test_clean_claim(self):
        r = cp.invite_claim_audit(True, 0, True)
        self.assertEqual(r["problems"], [])


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        p = cp.plan_cue_agent_patterns()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertEqual(p["checked"], "2026-12-25")
        self.assertIn("free_ticket_audit", p["gates"])
        self.assertTrue(p["rejected"])


if __name__ == "__main__":
    unittest.main()
