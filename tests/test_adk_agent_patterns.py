#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import adk_agent_patterns as ap


class StartSmallTest(unittest.TestCase):
    def test_single_measurable_ok(self):
        self.assertTrue(ap.start_small_gate(
            ["باحث"], "3 مصادر موثقة")["ok"])

    def test_multi_before_stable_rejected(self):
        self.assertFalse(ap.start_small_gate(
            ["أ", "ب"], "قياس")["ok"])
        self.assertTrue(ap.start_small_gate(
            ["أ", "ب"], "قياس", stable_single=True)["ok"])

    def test_unmeasurable_rejected(self):
        self.assertFalse(ap.start_small_gate(["أ"], "")["ok"])


class RolePlanTest(unittest.TestCase):
    def test_roles_ok(self):
        r = ap.role_plan([
            {"name": "بحث", "role": "مصادر",
             "output_key": "sources"},
            {"name": "نقد", "role": "مراجعة",
             "output_key": "critique"}])
        self.assertTrue(r["ok"])
        self.assertEqual(r["output_keys"],
                         ["sources", "critique"])

    def test_missing_role_and_duplicate(self):
        self.assertFalse(ap.role_plan(
            [{"name": "أ", "output_key": "x"}])["ok"])
        self.assertFalse(ap.role_plan([
            {"name": "أ", "role": "ر", "output_key": "x"},
            {"name": "أ", "role": "ر", "output_key": "y"},
        ])["ok"])


class OrchestrationTest(unittest.TestCase):
    def test_parallel_dependent_rejected(self):
        self.assertFalse(ap.orchestration_choice(
            "parallel", dependent=True)["ok"])

    def test_loop_needs_cap(self):
        self.assertFalse(ap.orchestration_choice(
            "loop", iterative=True)["ok"])
        self.assertTrue(ap.orchestration_choice(
            "loop", iterative=True, max_iterations=3)["ok"])

    def test_unknown_rejected(self):
        self.assertFalse(ap.orchestration_choice("swarm")["ok"])


class ToolSchemaTest(unittest.TestCase):
    def test_typed_tool_ok(self):
        self.assertTrue(ap.tool_schema_gate({
            "name": "search", "kind": "function",
            "params": {"query": {"type": "string"}}})["ok"])

    def test_shell_and_untyped_rejected(self):
        self.assertFalse(ap.tool_schema_gate({
            "name": "sh", "kind": "shell",
            "params": {"cmd": {"type": "string"}}})["ok"])
        self.assertFalse(ap.tool_schema_gate({
            "name": "x", "params": {"a": {}}})["ok"])


class EvalGateTest(unittest.TestCase):
    def test_three_kinds_required(self):
        self.assertFalse(ap.eval_before_real_gate(
            [{"kind": "happy"}])["ok"])
        self.assertTrue(ap.eval_before_real_gate([
            {"kind": "happy"}, {"kind": "failure"},
            {"kind": "tool_error"}])["ok"])


class DelegationTest(unittest.TestCase):
    def test_unknown_remote_rejected(self):
        self.assertFalse(ap.delegation_gate("وكيل بعيد")["ok"])

    def test_reserved_needs_human(self):
        self.assertFalse(ap.delegation_gate(
            "وكيلنا", known_owner=True,
            reserved_action="publish")["ok"])
        self.assertTrue(ap.delegation_gate(
            "وكيلنا", known_owner=True,
            reserved_action="publish",
            human_approved=True)["ok"])


class CostKeyTest(unittest.TestCase):
    def test_key_needs_vault_and_amount(self):
        self.assertFalse(ap.cost_key_gate(needs_key=True)["ok"])
        self.assertFalse(ap.cost_key_gate(
            needs_key=True, key_in_vault=True)["ok"])
        self.assertTrue(ap.cost_key_gate(
            needs_key=True, key_in_vault=True,
            amount_approved=True)["ok"])
        self.assertTrue(ap.cost_key_gate()["ok"])


if __name__ == "__main__":
    unittest.main()
