#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import llmfit_kit as lk  # noqa: E402

HW = lk.hardware_profile(6, cpu_cores=2)  # جهازنا تقريبًا
SMALL = lk.model_entry("qwen2.5:1.5b", 1.5, use_cases=("arabic",),
                       license_name="Apache-2.0")
BIG = lk.model_entry("big-32b", 32, license_name="MIT")
MOE = lk.model_entry("moe-30b-a3b", 30, active_b=3,
                     license_name="MIT")


class LlmfitKitTest(unittest.TestCase):
    def test_hardware_missing_named(self):
        hw = lk.hardware_profile(6)
        self.assertIn("cpu_cores", hw["missing"])
        self.assertEqual(hw["usable_gb"], 6)

    def test_small_fits_big_does_not(self):
        self.assertEqual(lk.fit(SMALL, HW)["verdict"],
                         "comfortable")
        row = lk.fit(BIG, HW)
        self.assertEqual(row["verdict"], "no")
        self.assertTrue(row["reasons"])

    def test_moe_memory_total_speed_active(self):
        fp = lk.footprint_gb(MOE)
        self.assertGreater(fp["weights_gb"], 10)
        self.assertGreater(lk.speed_estimate(MOE, HW)["tok_s"],
                           lk.speed_estimate(BIG, HW)["tok_s"])

    def test_recommend_hides_incompatible_by_default(self):
        out = lk.recommend([SMALL, BIG], HW, use_case="arabic")
        self.assertEqual([m["name"] for m in out["models"]],
                         ["qwen2.5:1.5b"])
        shown = lk.recommend([SMALL, BIG], HW,
                             show_incompatible=True)
        self.assertEqual(shown["models"][-1]["verdict"], "no")

    def test_simulate_bigger_ram(self):
        out = lk.simulate([BIG], HW, ram_gb=64)
        self.assertNotEqual(out["models"][0]["verdict"], "no")

    def test_storage_plan(self):
        plan = lk.storage_plan([SMALL, BIG], keep=1,
                               selection="largest", free_gb=100)
        self.assertEqual(plan["keep"], ["big-32b"])
        self.assertTrue(plan["fits_free"])
        self.assertGreater(plan["total_gb"], plan["files_gb"])

    def test_measured_replaces_estimate(self):
        row = lk.fit(SMALL, HW)
        rec = lk.bench_record("qwen2.5:1.5b", 9.5, "vm-cpu")
        out = lk.apply_measured(row, rec)
        self.assertTrue(out["speed"]["measured"])
        self.assertEqual(out["speed"]["tok_s"], 9.5)
        self.assertFalse(lk.share_plan(rec)["share"])
        self.assertTrue(
            lk.share_plan(rec, explicit_opt_in=True)["share"])

    def test_download_gate(self):
        self.assertFalse(lk.download_gate(SMALL, 50)["ok"])
        self.assertTrue(lk.download_gate(
            SMALL, 50, approved_gb=5)["ok"])
        self.assertFalse(lk.download_gate(
            SMALL, 50, approved_gb=5, cookies=True)["ok"])

    def test_pack_nodes_and_doctor_and_info(self):
        packed = lk.pack_nodes(
            [SMALL, BIG],
            [{"name": "n1", "gb": 8}, {"name": "n2", "gb": 24}])
        self.assertEqual(len(packed["placed"]), 2)
        self.assertFalse(lk.doctor(HW)["complete"])  # bandwidth
        card = lk.info_card(SMALL, HW)
        self.assertIn("assumptions",
                      card["fit"]["footprint"])

    def test_dispatch_fit_and_human(self):
        import argparse
        args = argparse.Namespace(
            action="fit", ram=6.0, cores=2, vram=0.0,
            backend="cpu", model="m", params=1.5, quant="q4",
            context=8, license="Apache-2.0", free=50.0,
            approved=5.0)
        out = lk.dispatch(args)
        self.assertEqual(out["verdict"], "comfortable")
        self.assertIn("ملاءمة", lk._human(out))

    def test_nan_and_negative_inputs_rejected(self):
        # NaN كان يفتح بوابة التنزيل (كل مقارنة معه False)
        # والسياق السالب كان يصغّر البصمة صامتًا.
        nan = float("nan")
        with self.assertRaises(ValueError):
            lk.download_gate(SMALL, nan, approved_gb=nan)
        with self.assertRaises(ValueError):
            lk.hardware_profile(nan)
        with self.assertRaises(ValueError):
            lk.model_entry("x", 7, context_k=-100)
        with self.assertRaises(ValueError):
            lk.model_entry("x", 7, active_b=0)
        with self.assertRaises(ValueError):
            lk.bench_record("x", float("inf"))

if __name__ == "__main__":
    unittest.main()
