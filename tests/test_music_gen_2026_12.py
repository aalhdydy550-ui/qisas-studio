#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط توليد الموسيقى المحلي (مسح ACE-Music 2026-12-13)."""
import os
import tempfile
import unittest

from lib import music_gen as mg


class TestMusicGen(unittest.TestCase):
    def test_card_configs_include_shared_weights(self):
        card = mg.model_card()
        self.assertEqual(card["configs"]["lm-int4"]["weights_gb"], 8.6)
        self.assertEqual(card["commercial_revenue_cap_usd"], 500000)

    def test_fit_no_gpu_nothing_runnable(self):
        report = mg.hardware_fit(ram_gb=7, vram_gb=None,
                                 disk_free_gb=50)
        self.assertEqual(report["runnable"], [])

    def test_fit_big_gpu_maybe(self):
        report = mg.hardware_fit(ram_gb=32, vram_gb=24,
                                 disk_free_gb=100)
        self.assertIn("lm-int4", report["runnable"])

    def test_license_gates(self):
        self.assertTrue(mg.license_gate(annual_revenue_usd=1000)["ok"])
        self.assertFalse(mg.license_gate(hosted_service=True)["ok"])
        self.assertFalse(
            mg.license_gate(annual_revenue_usd=600000)["ok"])
        self.assertFalse(mg.license_gate(imitates_singer=True)["ok"])
        self.assertTrue(mg.license_gate(
            imitates_singer=True, singer_consent=True)["ok"])

    def test_plan_background_instrumental(self):
        plan = mg.plan_background("حزين", 55)
        self.assertTrue(plan["instrumental"])
        self.assertIn("no vocals", plan["prompt"])
        with self.assertRaises(mg.MusicGenError):
            mg.plan_background("مجهول", 55)
        with self.assertRaises(mg.MusicGenError):
            mg.plan_background("حزين", 900)

    def test_pack_check_rights_gate(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "prompt.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("instrumental calm oud background, slow")
            with open(os.path.join(d, "rights.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("source: original\nvoice-imitation: none\n")
            self.assertTrue(mg.check_pack(d)["ok"])
            with open(os.path.join(d, "rights.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("source: copied\n")
            with self.assertRaises(mg.MusicGenError):
                mg.check_pack(d)

    def test_negative_hardware_rejected(self):
        with self.assertRaises(mg.MusicGenError):
            mg.hardware_fit(ram_gb=-5)

    def test_paid_gate_blocks_without_approval(self):
        with self.assertRaises(mg.MusicGenError):
            mg.paid_plan_gate("acemusic-hosted", 7.9)
        self.assertTrue(
            mg.paid_plan_gate("acemusic-hosted", 7.9, 7.9)["approved"])


if __name__ == "__main__":
    unittest.main()
