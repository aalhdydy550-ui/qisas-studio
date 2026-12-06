#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات درجات الجهد المُصنَّفة لبناء أصول السرد
(جولة أنماط Mimvox، النمطان #10 و#9 — W5).

نموذج إعدادات نقي فقط (lib/grade_presets.py): بلا قرص
وبلا شبكة وبلا تغيير في سلوك أي أمر قائم.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.grade_presets import Preset, PRESETS, get_preset, list_presets


class TestPresetTiers(unittest.TestCase):
    def test_three_tiers_exist(self):
        self.assertEqual(list_presets(), ["quick", "standard", "pro"])
        self.assertEqual(set(PRESETS), {"quick", "standard", "pro"})

    def test_quick_is_trial(self):
        preset = get_preset("quick")
        self.assertEqual(preset.passes, 1)
        # مرجع قصير واحد (10–60 ثانية) للتجربة.
        self.assertEqual(preset.reference_seconds, 30)
        self.assertTrue(preset.validate())

    def test_standard_is_production(self):
        preset = get_preset("standard")
        self.assertEqual(preset.passes, 2)
        # مرجع 6–7 دقائق للإنتاج اليومي.
        self.assertTrue(360 <= preset.reference_seconds <= 420)
        self.assertTrue(preset.validate())

    def test_pro_is_best_quality(self):
        preset = get_preset("pro")
        self.assertEqual(preset.passes, 3)
        # مرجع 15–20 دقيقة لأفضل جودة.
        self.assertTrue(900 <= preset.reference_seconds <= 1200)
        self.assertTrue(preset.validate())

    def test_presets_are_frozen(self):
        preset = get_preset("standard")
        with self.assertRaises(AttributeError):
            preset.passes = 9

    def test_descriptions_are_arabic(self):
        for name in list_presets():
            preset = get_preset(name)
            self.assertTrue(preset.description_ar.strip())
            # وصف عربي: يحوي حرفًا عربيًا واحدًا على الأقل.
            self.assertTrue(any("؀" <= ch <= "ۿ"
                                for ch in preset.description_ar))


class TestGetPresetErrors(unittest.TestCase):
    def test_unknown_name_raises_arabic_error(self):
        with self.assertRaises(ValueError) as ctx:
            get_preset("ultra")
        message = str(ctx.exception)
        self.assertIn("غير معروفة", message)
        self.assertIn("ultra", message)
        self.assertIn("quick", message)
        self.assertIn("standard", message)
        self.assertIn("pro", message)

    def test_empty_name_raises_arabic_error(self):
        with self.assertRaises(ValueError) as ctx:
            get_preset("")
        self.assertIn("غير معروفة", str(ctx.exception))


class TestPresetValidation(unittest.TestCase):
    def test_reference_at_range_edges_validates(self):
        for low, high in ((10, 60), (360, 420), (900, 1200)):
            for seconds in (low, high):
                preset = Preset(name="edge",
                                reference_seconds=seconds,
                                passes=1, description_ar="اختبار",
                                min_reference_seconds=low,
                                max_reference_seconds=high)
                self.assertTrue(preset.validate())

    def test_reference_below_range_fails_in_arabic(self):
        preset = Preset(name="standard",
                        reference_seconds=359,
                        passes=2, description_ar="اختبار",
                        min_reference_seconds=360,
                        max_reference_seconds=420)
        with self.assertRaises(ValueError) as ctx:
            preset.validate()
        self.assertIn("خارج نطاقها", str(ctx.exception))
        self.assertIn("359", str(ctx.exception))

    def test_reference_above_range_fails_in_arabic(self):
        preset = Preset(name="pro",
                        reference_seconds=1201,
                        passes=3, description_ar="اختبار",
                        min_reference_seconds=900,
                        max_reference_seconds=1200)
        with self.assertRaises(ValueError) as ctx:
            preset.validate()
        self.assertIn("خارج نطاقها", str(ctx.exception))


class TestDescribe(unittest.TestCase):
    def test_describe_is_arabic_summary(self):
        text = get_preset("standard").describe()
        self.assertIn("standard", text)
        self.assertIn("دقيقة", text)
        self.assertIn("تمريرتان", text)
        self.assertIn(get_preset("standard").description_ar, text)

    def test_describe_quick_mentions_one_pass(self):
        text = get_preset("quick").describe()
        self.assertIn("تمريرة واحدة", text)
        self.assertIn("ثانية", text)

    def test_describe_pro_mentions_three_passes(self):
        text = get_preset("pro").describe()
        self.assertIn("3 تمريرات", text)


if __name__ == "__main__":
    unittest.main()
