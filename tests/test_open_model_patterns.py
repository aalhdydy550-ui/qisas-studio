#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import open_model_patterns as om


class TestLicencePin(unittest.TestCase):
    def test_unknown_fails_closed(self):
        self.assertFalse(om.licence_pin_gate("unknown", True,
                                             "2026-12-26")["ok"])

    def test_unpinned_claim_unverified(self):
        r = om.licence_pin_gate("mit", False, None)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "licence_unpinned")

    def test_mit_with_dated_snapshot_commercial(self):
        r = om.licence_pin_gate("mit", False, "2026-12-26")
        self.assertTrue(r["ok"])
        self.assertTrue(r["commercial"])


class TestHardwareFit(unittest.TestCase):
    def test_ling_weights_too_large(self):
        r = om.hardware_fit_gate(566.7, 8 * 141)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "weights_too_large")

    def test_unverified_hardware(self):
        self.assertFalse(om.hardware_fit_gate(None, 8)["ok"])

    def test_small_model_fits_cpu(self):
        self.assertTrue(om.hardware_fit_gate(2.6, 0)["ok"])

    def test_vram_insufficient(self):
        r = om.hardware_fit_gate(3.0, 24, available_vram_gb=0)
        self.assertEqual(r["reason"], "vram_insufficient")


class TestBenchmarkAudit(unittest.TestCase):
    def test_ling_flags(self):
        r = om.benchmark_audit(True, True, False, "2026-12-25")
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["flags"]), 3)

    def test_independent_score_ok(self):
        self.assertTrue(om.benchmark_audit(
            False, False, True, "2026-12-25")["ok"])

    def test_undated_unverified(self):
        self.assertFalse(om.benchmark_audit(
            False, False, True, None)["ok"])


class TestRemoteCodeAndArabic(unittest.TestCase):
    def test_unreviewed_remote_code_rejected(self):
        self.assertFalse(om.remote_code_gate(True, False)["ok"])

    def test_reviewed_remote_code_ok(self):
        self.assertTrue(om.remote_code_gate(True, True)["ok"])

    def test_arabic_unverified(self):
        self.assertFalse(om.arabic_gate(["en", "zh"], False)["ok"])

    def test_arabic_tested_ok(self):
        self.assertTrue(om.arabic_gate(["en"], True)["ok"])


class TestQaAndContext(unittest.TestCase):
    def test_qa_plan_omar_only(self):
        r = om.multimodal_qa_plan(["f1"], ["no_top_text"])
        self.assertTrue(r["ok"])
        self.assertEqual(r["voice"], "omar_original_only")

    def test_qa_unknown_check(self):
        self.assertFalse(om.multimodal_qa_plan(
            ["f1"], ["beauty"])["ok"])

    def test_context_fits_with_reserve(self):
        r = om.context_budget_plan(1_000_000, 200_000)
        self.assertTrue(r["fits"])
        self.assertEqual(r["usable_tokens"], 800_000)

    def test_context_overflow(self):
        self.assertFalse(om.context_budget_plan(
            1_000_000, 900_000)["fits"])


class TestPlan(unittest.TestCase):
    def test_plan_ling_state(self):
        p = om.plan_open_model_patterns()
        self.assertTrue(p["licence"]["ok"])
        self.assertFalse(p["hardware"]["ok"])
        self.assertFalse(p["benchmark"]["ok"])
        self.assertFalse(p["arabic"]["ok"])
        self.assertEqual(p["voice"], "omar_original_only")


if __name__ == "__main__":
    unittest.main()
