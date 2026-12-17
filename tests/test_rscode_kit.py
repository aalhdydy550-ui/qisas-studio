#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import rscode_kit as rk


class TestRscodeKit(unittest.TestCase):
    def test_benchmark_median(self):
        runs = [
            {"name": "a", "ready_s": 2.0, "rss_mib": 300},
            {"name": "a", "ready_s": 4.0, "rss_mib": 500},
            {"name": "b", "ready_s": 12.0, "rss_mib": 1900},
        ]
        out = rk.benchmark(runs)
        self.assertEqual(out["summary"]["a"]["ready_s"], 3.0)
        self.assertEqual(out["warnings"], [])

    def test_benchmark_unfair_warnings(self):
        runs = [{"name": "a", "ready_s": 1.0}]
        out = rk.benchmark(runs, warm_cache=False, same_window=False)
        self.assertEqual(len(out["warnings"]), 2)

    def test_memory_saving(self):
        self.assertEqual(rk.memory_saving_pct(1000, 200), 80.0)
        with self.assertRaises(ValueError):
            rk.memory_saving_pct(0, 1)

    def test_parity_ledger(self):
        out = rk.parity_ledger([("editor", True), ("terminal", False)])
        self.assertEqual(out["pct"], 50.0)
        self.assertEqual(out["missing"], ["terminal"])

    def test_port_plan_isolated(self):
        plan = rk.port_plan("vscode", "rust")
        self.assertIn("معزول", plan["extension_host_note"])
        with self.assertRaises(ValueError):
            rk.port_plan("x", "y", extension_host="magic")

    def test_telemetry_audit(self):
        self.assertEqual(rk.telemetry_audit(), [])
        self.assertEqual(len(rk.telemetry_audit(telemetry=True)), 1)

    def test_cost_ledger(self):
        out = rk.cost_ledger(100, 1.5, 1000)
        self.assertEqual(out["usd_per_session"], 10.0)
        self.assertIn("ليس مبلغًا", out["note"])

    def test_adoption_gate(self):
        self.assertEqual(rk.adoption_gate(tried_locally=True), [])
        reasons = rk.adoption_gate(signed=False, preview=True)
        self.assertTrue(len(reasons) >= 3)

    def test_dispatch_gate_and_human(self):
        import argparse
        args = argparse.Namespace(
            action="gate", baseline=1000.0, candidate=500.0,
            telemetry=False, vendor=False, unsigned=False,
            preview=False, marketplace_broken=False, tried=True,
            license_unclear=False, sessions=1, tokens=0.0,
            price=0.0)
        out = rk.dispatch(args)
        self.assertEqual(out["reasons"], [])
        self.assertIn("مقبول", rk._human(out))

    def test_nan_inputs_rejected(self):
        nan = float("nan")
        with self.assertRaises(ValueError):
            rk.memory_saving_pct(nan, 10)
        with self.assertRaises(ValueError):
            rk.cost_ledger(nan, 1, 100)
        with self.assertRaises(ValueError):
            rk.benchmark([{"name": "a", "ready_s": nan}])
        with self.assertRaises(ValueError):
            rk.benchmark([{"name": "a", "rss_mib": -5}])

if __name__ == "__main__":
    unittest.main()
