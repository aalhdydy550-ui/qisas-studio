# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط الحواس المحلية (2026-12-24)."""

import math
import unittest

from lib import senses_patterns as sp


class InventoryAndLicense(unittest.TestCase):
    def test_inventory_six_present_two(self):
        inv = sp.sense_inventory()
        self.assertEqual(len(inv), 6)
        self.assertEqual(sum(1 for s in inv if s["present"]), 2)

    def test_agpl_yolo_rejected_closed(self):
        self.assertFalse(sp.license_gate("YOLO")["passed"])

    def test_ambiguous_cosyvoice_rejected(self):
        self.assertFalse(sp.license_gate("CosyVoice")["passed"])

    def test_permissive_ocr_passes_unknown_fails(self):
        self.assertTrue(sp.license_gate("PaddleOCR")["passed"])
        self.assertFalse(sp.license_gate("أداة مجهولة")["passed"])
        self.assertFalse(sp.license_gate("")["passed"])


class Vad(unittest.TestCase):
    def _tone(self, seconds, rate=8000, amp=0.5):
        return [amp * math.sin(2 * math.pi * 200 * i / rate)
                for i in range(int(seconds * rate))]

    def test_two_speech_bursts(self):
        samples = (self._tone(0.5) + [0.0] * 4000
                   + self._tone(0.5) + [0.0] * 4000)
        out = sp.vad_segments(samples, 8000)
        self.assertTrue(out["passed"])
        self.assertEqual(len(out["segments"]), 2)
        self.assertGreater(out["silence_ratio"], 0.4)

    def test_silence_and_invalid(self):
        out = sp.vad_segments([0.0] * 8000, 8000)
        self.assertEqual(out["segments"], [])
        self.assertEqual(out["silence_ratio"], 1.0)
        self.assertFalse(sp.vad_segments([], 8000)["passed"])
        self.assertFalse(sp.vad_segments([float("nan")], 8000)["passed"])


class OcrAndPrivacy(unittest.TestCase):
    def test_ocr_gates(self):
        self.assertTrue(sp.ocr_text_gate(
            "هدية قبل الحكم", required=("هدية",))["passed"])
        self.assertFalse(sp.ocr_text_gate(
            "", required=("هدية",))["passed"])
        self.assertFalse(sp.ocr_text_gate(
            "اكتب 500", forbidden=("اكتب 500",))["passed"])
        self.assertFalse(sp.ocr_text_gate(
            "لوحة عربية", forbid_arabic=True)["passed"])
        self.assertTrue(sp.ocr_text_gate(
            "The Box", forbid_arabic=True)["passed"])

    def test_privacy_gate(self):
        self.assertTrue(sp.senses_privacy_gate(source="file")["passed"])
        self.assertFalse(sp.senses_privacy_gate(
            source="camera", always_on=True,
            explicit_session=True)["passed"])
        self.assertFalse(sp.senses_privacy_gate(
            source="microphone")["passed"])
        self.assertTrue(sp.senses_privacy_gate(
            source="microphone", explicit_session=True)["passed"])

    def test_plan_shape(self):
        plan = sp.plan_senses()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("detail_ar", plan)
        self.assertEqual(len(plan["inventory"]), 6)


if __name__ == "__main__":
    unittest.main()
