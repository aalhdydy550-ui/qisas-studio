# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import muse_glimmer_patterns as m


class TestMuseGlimmerPatterns(unittest.TestCase):
    def test_vm_no_quant_fits(self):
        vm = m.device_plan("studio_vm")
        self.assertIsNone(vm["chosen"])
        self.assertEqual(
            vm["reason"],
            "no_quant_above_quality_floor_fits_budget")
        smallest = m.quant_fit("IQ2_XXS", 7.8, 79.0)
        self.assertFalse(smallest["fits_budget"])
        self.assertFalse(smallest["fits_ram_at_all"])
        self.assertEqual(smallest["quality_risk"], "high")

    def test_kaggle_chooses_smallest_above_floor(self):
        kaggle = m.device_plan("kaggle_t4")
        self.assertEqual(kaggle["chosen"], "IQ3_XXS")
        self.assertTrue(kaggle["fit"]["fits_budget"])

    def test_quality_floor_never_silently_lowered(self):
        choice = m.choose_quant(7.8, 79.0)
        self.assertIsNone(choice["chosen"])
        self.assertTrue(choice["quality_floor_kept"])
        self.assertEqual(choice["fit"]["quant"], "IQ3_XXS")

    def test_edition_separable_components(self):
        text = m.edition_plan(text_only=True, lora_strength=0.5)
        self.assertEqual(text["vision_projector_gb"], 0.0)
        self.assertEqual(text["lora_adapter_gb"], 0.01)
        vision = m.edition_plan(text_only=False)
        self.assertEqual(vision["vision_projector_gb"], 3.85)
        with self.assertRaises(ValueError):
            m.edition_plan(lora_strength=1.2)
        with self.assertRaises(ValueError):
            m.edition_plan(text_only="false")

    def test_context_budget(self):
        self.assertGreater(m.kv_cache_gb(4096), 0)
        self.assertEqual(m.max_context_tokens(7.96, 4.68), 0)
        self.assertGreater(m.max_context_tokens(2.5, 4.68), 4096)

    def test_gates_fail_closed(self):
        self.assertFalse(m.lawful_gate()["allowed"])
        self.assertFalse(m.lawful_gate(
            affirmed="true", local_only=True)["allowed"])
        self.assertTrue(m.lawful_gate(
            affirmed=True, local_only=True)["allowed"])
        self.assertFalse(m.language_gate("ar")["allowed"])
        self.assertTrue(m.language_gate(
            "ar", measured=True)["allowed"])
        with self.assertRaises(ValueError):
            m.language_gate("fr")

    def test_download_single_quant_only(self):
        plan = m.download_plan("IQ3_XXS", 79.0)
        self.assertTrue(plan["single_quant_only"])
        self.assertGreater(plan["all_quants_gb"], 180)
        self.assertFalse(plan["allowed"])
        allowed = m.download_plan(
            "IQ3_XXS", 79.0, affirmed=True, local_only=True)
        self.assertTrue(allowed["allowed"])
        self.assertTrue(allowed["checksum_verify_before_use"])

    def test_invalid_numbers_rejected(self):
        for bad in (True, float("nan"), float("inf"), "7.8"):
            with self.assertRaises(ValueError):
                m.quant_fit("Q4_K_M", bad, 79.0)
        with self.assertRaises(ValueError):
            m.quant_fit("Q9", 7.8, 79.0)

    def test_daily_plan_shape(self):
        plan = m.plan_muse_glimmer_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("presenting_as_refusal_free_tool",
                      plan["rejected"])
        self.assertIn("muse_glimmer", m.manifest_json(plan))


if __name__ == "__main__":
    unittest.main()
