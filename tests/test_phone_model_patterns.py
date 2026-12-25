#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import phone_model_patterns as pm

LAYERS = [
    {"kind": "base", "owner": "Qwen",
     "licence": "Apache-2.0"},
    {"kind": "distill", "owner": "xtools-at",
     "licence": "موثق"},
    {"kind": "uncensor", "owner": "xtools-at",
     "licence": "موثق"},
    {"kind": "quantize", "owner": "mradermacher",
     "licence": "موثق"},
]
QUANTS = [("Q2_K", 2.1), ("Q4_K_S", 2.7),
          ("Q4_K_M", 2.9), ("Q8_0", 4.7)]


class ProvenanceTest(unittest.TestCase):
    def test_derivative_name_flagged(self):
        out = pm.provenance_audit(
            LAYERS, "DeepSeek-V4-Pro-4B", "Qwen3.5")
        self.assertTrue(out["name_misleading"])
        self.assertEqual(out["layers"], 4)
        self.assertTrue(out["downloadable"])

    def test_missing_licence_blocks(self):
        layers = [dict(LAYERS[0], licence="")]
        out = pm.provenance_audit(layers, "Qwen", "Qwen")
        self.assertFalse(out["downloadable"])
        self.assertEqual(out["licence_missing"], ["base"])

    def test_bad_layer_raises(self):
        with self.assertRaises(ValueError):
            pm.provenance_audit([{"kind": "base"}],
                                "x", "y")


class QuantChoiceTest(unittest.TestCase):
    def test_32bit_rejected_before_size(self):
        out = pm.quant_choice(4, 8, 20, "armeabi-v7a",
                              QUANTS)
        self.assertFalse(out["fits"])
        self.assertIn("32-بت", out["reason_ar"])

    def test_ram_tier_blocks_4b_on_4gb(self):
        out = pm.quant_choice(4, 4, 20, "arm64-v8a",
                              QUANTS)
        self.assertFalse(out["fits"])

    def test_largest_fitting_with_mmproj(self):
        out = pm.quant_choice(4, 8, 7, "arm64-v8a",
                              QUANTS, mmproj_gb=0.5)
        self.assertTrue(out["fits"])
        self.assertEqual(out["chosen"], "Q8_0")
        self.assertEqual(out["total_gb"], 5.2)

    def test_storage_scratch_blocks(self):
        out = pm.quant_choice(4, 8, 3, "arm64-v8a",
                              QUANTS, mmproj_gb=0.5)
        self.assertFalse(out["fits"])

    def test_bool_rejected(self):
        with self.assertRaises(ValueError):
            pm.quant_choice(True, 8, 20, "arm64-v8a",
                            QUANTS)


class GateTest(unittest.TestCase):
    def test_uncensored_needs_affirmation(self):
        self.assertFalse(pm.uncensored_gate(
            True, False)["allowed"])
        self.assertTrue(pm.uncensored_gate(
            True, True)["allowed"])

    def test_base_passes_and_auto_never(self):
        self.assertTrue(pm.uncensored_gate(
            False, False)["allowed"])
        self.assertFalse(pm.uncensored_gate(
            False, True, auto_download=True)["allowed"])
        self.assertFalse(pm.uncensored_gate(
            True, True,
            platform_bypass=True)["allowed"])


class OfflineTest(unittest.TestCase):
    def test_measured_only(self):
        out = pm.offline_verify(True, 12.5, True)
        self.assertTrue(out["verified_offline"])
        out = pm.offline_verify(False, 12.5, True)
        self.assertFalse(out["verified_offline"])
        self.assertIn("لم أتحقق", out["label_ar"])


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        plan = pm.plan_phone_model_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("quant_choice", plan["gates"])
        self.assertTrue(plan["rejected"])


if __name__ == "__main__":
    unittest.main()
