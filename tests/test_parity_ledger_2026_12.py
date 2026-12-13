#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات parity-ledger — أنماط مسح vsrustium/rscode (2026-12-13)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import parity_ledger as pl  # noqa: E402


class TestParityLedger(unittest.TestCase):
    def test_coverage_from_ledger_left_out_excluded(self):
        r = pl.check_ledger([
            {"name": "أ", "status": "matched", "check": "اختبار أ"},
            {"name": "ب", "status": "adapted", "check": "فحص ب"},
            {"name": "ج", "status": "open"},
            {"name": "د", "status": "left_out", "reason": "قرار مالك"},
        ])
        self.assertEqual(r["done"], 2)
        self.assertEqual(r["denominator"], 3)
        self.assertAlmostEqual(r["coverage_pct"], 66.7)

    def test_done_without_named_check_demoted(self):
        r = pl.check_ledger([{"name": "أ", "status": "matched"}])
        self.assertEqual(r["counts"]["open"], 1)
        self.assertEqual(r["demoted_no_check"], ["أ"])
        self.assertEqual(r["coverage_pct"], 0.0)

    def test_left_out_needs_reason_and_bad_status_named(self):
        with self.assertRaises(ValueError):
            pl.check_ledger([{"name": "أ", "status": "left_out"}])
        with self.assertRaises(ValueError):
            pl.check_ledger([{"name": "أ", "status": "done"}])
        with self.assertRaises(ValueError):
            pl.check_ledger([])

    def test_bench_median_needs_three_samples(self):
        r = pl.bench([1.10, 0.83, 0.90, 0.85, 1.02], method="دافئ، وسيط 5")
        self.assertEqual(r["median"], 0.90)
        self.assertEqual(r["n"], 5)
        with self.assertRaises(ValueError):
            pl.bench([0.83])
        with self.assertRaises(ValueError):
            pl.bench([1, -1, 2])

    def test_card_verdict_no_adoption(self):
        self.assertIn("لا اعتماد", pl.card()["verdict"])


if __name__ == "__main__":
    unittest.main()
