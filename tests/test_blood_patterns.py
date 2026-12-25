#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib.blood_patterns import (
    adoption_gate, agent_guide, benchmark_claim_audit, effects_declaration,
    incremental_test_plan, model_check, property_shrink, service_substitution,
    structured_scope,
)


class BloodPatternsTest(unittest.TestCase):
    def test_incremental_skips_unchanged_deps(self):
        plan = incremental_test_plan(
            ["lib/a.py"],
            {"test_a": ["lib/a.py"], "test_b": ["lib/b.py"]})
        self.assertEqual([r["test"] for r in plan["run"]], ["test_a"])
        self.assertEqual([s["test"] for s in plan["skip"]], ["test_b"])

    def test_incremental_unknown_deps_and_always_run(self):
        plan = incremental_test_plan(
            [], {"test_x": [], "test_y": ["lib/y.py"]},
            always=["test_y", "test_z"])
        names = [r["test"] for r in plan["run"]]
        self.assertIn("test_x", names)
        self.assertIn("test_y", names)
        self.assertIn("test_z", names)
        self.assertEqual(plan["skip_count"], 0)

    def test_effects_undeclared_blocked(self):
        bad = effects_declaration("f", ["Fs"], ["Fs", "Clock"])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["undeclared"], ["Clock"])
        good = effects_declaration("f", ["Fs", "Clock"], ["Fs"],
                                   fails=["IoError"])
        self.assertTrue(good["ok"])

    def test_property_shrink_to_minimal(self):
        out = property_shrink(535, lambda n: n >= 1)
        self.assertTrue(out["ok"])
        self.assertEqual(out["value"], 1)

    def test_property_shrink_not_failing(self):
        out = property_shrink(3, lambda n: n > 10)
        self.assertFalse(out["ok"])

    def test_model_check_counterexample_path(self):
        out = model_check("a", {"a": ["b"], "b": ["c"]},
                          lambda s: s != "c")
        self.assertFalse(out["ok"])
        self.assertEqual(out["path"], ["a", "b", "c"])

    def test_model_check_all_reachable_ok(self):
        out = model_check(0, {0: [1, 2], 1: [2], 2: []},
                          lambda s: s <= 2)
        self.assertTrue(out["ok"])
        self.assertEqual(out["checked"], 3)

    def test_structured_scope_orphan_and_race(self):
        bad = structured_scope([
            {"name": "a", "orphan": True},
            {"name": "b", "mode": "race"}])
        self.assertFalse(bad["ok"])
        good = structured_scope([
            {"name": "a"}, {"name": "b", "mode": "race",
                            "cancels_others": True, "timeout_s": 5}])
        self.assertTrue(good["ok"])
        self.assertTrue(good["waits_for_all"])

    def test_service_substitution_live_blocked(self):
        bad = service_substitution(["Fs", "Clock"], {"Fs": "MemFs"})
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["missing"], ["Clock"])
        live = service_substitution(["Clock"], {"Clock": "Clock.Live"})
        self.assertFalse(live["ok"])
        good = service_substitution(["Clock"],
                                    {"Clock": "Clock.Deterministic"})
        self.assertTrue(good["ok"])

    def test_adoption_gate_pre_alpha(self):
        bad = adoption_gate("pre-alpha", True, True, False, False)
        self.assertFalse(bad["ok"])
        self.assertIn("pre-alpha-in-production", bad["problems"])
        self.assertIn("unaudited-crypto", bad["problems"])
        trial = adoption_gate("pre-alpha", False, False, False, False)
        self.assertTrue(trial["ok"])

    def test_benchmark_claim_labels(self):
        vendor = benchmark_claim_audit("0.2s check", True, False)
        self.assertEqual(vendor["label"], "vendor-claim")
        self.assertFalse(vendor["usable_as_fact"])
        indep = benchmark_claim_audit("0.2s check", True, True)
        self.assertTrue(indep["usable_as_fact"])

    def test_agent_guide_one_screen(self):
        out = agent_guide(["fn a()", "fn b()"] * 40, max_lines=60)
        self.assertEqual(len(out["lines"]), 60)
        self.assertTrue(out["truncated"])


if __name__ == "__main__":
    unittest.main()
