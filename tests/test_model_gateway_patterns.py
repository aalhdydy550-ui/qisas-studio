# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import model_gateway_patterns as mg  # noqa: E402


def _request(**over):
    req = {"explicit_user_request": True,
           "task": "script_review",
           "model": "arena-auto", "target": "router",
           "cost_ceiling_usd": 0.05,
           "credit_scope": "router_only",
           "key_source": "secure_vault"}
    req.update(over)
    return req


class TestModelGatewayPatterns(unittest.TestCase):
    def test_banned_rejected(self):
        for m in mg.REJECTED:
            self.assertFalse(mg.reject_banned(m)["allowed"], m)
        self.assertTrue(
            mg.reject_banned("explicit_call_gate")["allowed"])

    def test_inventory_router_not_counted_as_direct(self):
        ids = ["m-%d" % i for i in range(41)] + ["arena-auto"]
        inv = mg.gateway_inventory(42, ids,
                                   router_ids=["arena-auto"])
        self.assertEqual(inv["verdict"], "matches_verified")
        self.assertEqual(inv["direct_models"], 41)
        self.assertEqual(inv["routers"], ["arena-auto"])

    def test_inventory_claimed_exceeds_and_unverified(self):
        inv = mg.gateway_inventory(42, ["a", "b", "a"])
        self.assertEqual(inv["verdict"],
                         "claimed_exceeds_verified")
        self.assertEqual(inv["duplicates_removed"], 1)
        self.assertFalse(inv["ok"])
        empty = mg.gateway_inventory(42, [])
        self.assertEqual(empty["verdict"],
                         "unverified_no_inventory")
        self.assertFalse(empty["ok"])

    def test_router_credit_cannot_pay_direct(self):
        gate = mg.credit_scope_gate("router_only", "direct")
        self.assertFalse(gate["ok"])
        self.assertEqual(
            gate["verdict"],
            "router_credit_cannot_pay_direct")
        self.assertTrue(
            mg.credit_scope_gate("router_only", "router")["ok"])
        self.assertTrue(
            mg.credit_scope_gate("all_models", "direct")["ok"])
        self.assertFalse(mg.credit_scope_gate(
            "all_models", "direct", expired=True)["ok"])

    def test_free_credit_75_components(self):
        audit = mg.free_credit_claim_audit(
            75, [50, 25], limits_disclosed=True)
        self.assertEqual(
            audit["verdict"],
            "documented_components_disclosed")
        self.assertTrue(audit["ok"])
        self.assertFalse(audit["guaranteed_for_others"])
        hidden = mg.free_credit_claim_audit(
            75, [50, 25], limits_disclosed=False)
        self.assertFalse(hidden["ok"])
        excess = mg.free_credit_claim_audit(
            75, [50], limits_disclosed=True)
        self.assertEqual(excess["verdict"],
                         "claimed_exceeds_documented")
        self.assertFalse(excess["ok"])

    def test_explicit_call_gate_allows_named_capped(self):
        gate = mg.explicit_call_gate(_request())
        self.assertTrue(gate["allowed"], gate)

    def test_explicit_call_gate_fail_closed(self):
        cases = [
            ({"explicit_user_request": False},
             "no_explicit_user_request"),
            ({"explicit_user_request": 1},
             "no_explicit_user_request"),
            ({"task": "video_generation"},
             "gateway_not_for_video_or_voice"),
            ({"task": "voice_clone"},
             "gateway_not_for_video_or_voice"),
            ({"model": ""}, "model_or_router_not_named"),
            ({"cost_ceiling_usd": 0},
             "no_positive_cost_ceiling"),
            ({"cost_ceiling_usd": float("inf")},
             "no_positive_cost_ceiling"),
            ({"target": "direct"},
             "router_credit_cannot_pay_direct"),
            ({"key_source": "chat"},
             "key_not_from_secure_vault"),
        ]
        for over, reason in cases:
            gate = mg.explicit_call_gate(_request(**over))
            self.assertFalse(gate["allowed"], over)
            self.assertIn(reason, gate["reasons"], over)

    def test_cost_report_needs_actual_model(self):
        bad = mg.cost_report_gate(
            {"input_tokens": 10, "output_tokens": 5,
             "cost_usd": 0.001}, cost_ceiling_usd=0.05)
        self.assertFalse(bad["ok"])
        self.assertIn("actual_model", bad["missing"])
        good = mg.cost_report_gate(
            {"actual_model": "qwen-x", "input_tokens": 10,
             "output_tokens": 5, "cost_usd": 0.0044},
            cost_ceiling_usd=0.05)
        self.assertTrue(good["ok"], good)
        over = mg.cost_report_gate(
            {"actual_model": "qwen-x", "input_tokens": 10,
             "output_tokens": 5, "cost_usd": 0.5},
            cost_ceiling_usd=0.05)
        self.assertEqual(over["verdict"],
                         "complete_but_over_ceiling")
        self.assertFalse(over["ok"])

    def test_compare_plan_caps_total_and_never_executes(self):
        plan = mg.compare_plan(
            ["a", "b"], ["هوك", "عبرة"], 0.02, True)
        self.assertTrue(plan["allowed"], plan)
        self.assertEqual(plan["total_ceiling_usd"], 0.04)
        self.assertFalse(plan["executes"])
        self.assertFalse(mg.compare_plan(
            ["a"], ["هوك", "عبرة"], 0.02, True)["allowed"])
        self.assertFalse(mg.compare_plan(
            ["a", "b"], ["هوك"], 0.02, True)["allowed"])
        self.assertFalse(mg.compare_plan(
            ["a", "b"], ["هوك", "عبرة"], 0.02,
            False)["allowed"])

    def test_key_hygiene(self):
        good = mg.key_hygiene_gate(
            {"key_source": "secure_vault",
             "hosts": ["https://api.arena.ai"],
             "allow_redirects": False})
        self.assertTrue(good["ok"], good)
        bad = mg.key_hygiene_gate(
            {"key_source": "env",
             "hosts": ["https://a.example",
                       "https://b.example"],
             "allow_redirects": True, "key_in_log": True})
        self.assertFalse(bad["ok"])
        self.assertIn("key_in_log", bad["reasons"])

    def test_plan_shape(self):
        plan = mg.plan_model_gateway_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("explicit_call_gate", plan["gates"])
        self.assertIn("عمر", plan["voice_rule_ar"])


if __name__ == "__main__":
    unittest.main()
