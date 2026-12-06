#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تحليل تغطية الفونيمات (lib.phoneme_coverage) — النمط 8
من مسح Mimvox (~/workspace/studio-work/mimvox-survey/REPORT-AR.md).

حتمية بلا شبكة وبلا صوت وبلا ملفات حقيقية — تحليل نص فقط.
تعمل بـ `python3 -m unittest tests.test_phoneme_coverage -v`
من ~/workspace/studio/.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import phoneme_coverage as pc


#: نص مشكّل يغطي الصوامت الـ28 + الهمزة + الحركات الست.
FULL_TEXT = (
    "بَ تَ ثَ جَ حَ خَ دَ ذَ رَ زَ سَ شَ صَ ضَ طَ ظَ عَ غَ فَ قَ "
    "كَ لَ مَ نَ هَ وَ يَ ءَ بَا بُو بِي"
)


class TestInventory(unittest.TestCase):
    def test_inventory_counts(self):
        self.assertEqual(len(pc.INVENTORY), 34)
        cons = [s for s, v in pc.INVENTORY.items()
                if v["kind"] == "consonant"]
        self.assertEqual(len(cons), 28)
        vowels = [s for s, v in pc.INVENTORY.items()
                  if v["kind"].startswith("vowel")]
        self.assertEqual(len(vowels), 6)

    def test_full_text_is_excellent(self):
        rep = pc.analyze(FULL_TEXT)
        self.assertEqual(rep["verdict"], "excellent")
        self.assertEqual(rep["consonants"], {"covered": 28, "total": 28,
                                             "pct": 1.0})
        self.assertEqual(rep["vowels"]["covered"], 6)
        self.assertEqual(rep["missing"], [])
        self.assertTrue(rep["diacritized"])
        self.assertTrue(rep["hamza"]["covered"])

    def test_short_text_is_too_short(self):
        rep = pc.analyze("السلام عليكم")
        self.assertEqual(rep["verdict"], "too_short")
        self.assertLess(rep["text_words"], 10)

    def test_empty_and_non_arabic_raise(self):
        with self.assertRaises(ValueError):
            pc.analyze("")
        with self.assertRaises(ValueError):
            pc.analyze("   ")
        with self.assertRaises(ValueError):
            pc.analyze("hello 123")


class TestHamzaAndAlif(unittest.TestCase):
    def test_hamza_variants(self):
        rep = pc.analyze(
            "أحمد إبراهيم آمنة مؤمن قارئ شيء اقرأ ابن الكتاب "
            "ذهب الولد إلى المدرسة صباحًا")
        self.assertTrue(rep["hamza"]["covered"])
        for var in ("أ", "إ", "آ", "ؤ", "ئ"):
            self.assertIn(var, rep["hamza"]["variants_seen"])

    def test_alif_of_al_is_silent(self):
        rep = pc.analyze(
            "الكتب القلم البيت المدرسة السوق الليل الرجل المرأة "
            "الولد البنت")
        self.assertNotIn("aa", rep["covered"])

    def test_alif_after_waw_is_silent(self):
        rep = pc.analyze(
            "ذهبوا كتبوا لعبوا جلسوا سمعوا رأوا عرفوا ذهبوا "
            "كتبوا لعبوا")
        # ألف الفارقة صامتة؛ والواو هنا صامت بلا تشكيل (غامضة).
        self.assertNotIn("aa", rep["covered"])
        self.assertIn("ذهبوا", rep["ambiguous_long_vowels"])

    def test_madda_alif_is_hamza_plus_aa(self):
        rep = pc.analyze(
            "آمنة قرآن مآذن مرآة ملآن ظمآن عطشان جوعان تعبان "
            "فرحان غضبان")
        self.assertIn("ʔ", rep["covered"])
        self.assertIn("aa", rep["covered"])

    def test_silent_alif_words(self):
        rep = pc.analyze(
            "هذا ذلك مائة لكن الرجل هذا في ذلك اليوم بعد مائة "
            "سنة هذا ذلك")
        # «هذا/ذلك/مائة» ألفها صامتة — ولا /aa/ في النص كله.
        self.assertNotIn("aa", rep["covered"])


class TestVowels(unittest.TestCase):
    def test_short_vowels_need_diacritics(self):
        rep = pc.analyze(
            "ذهب الولد إلى المدرسة في الصباح الباكر ثم عاد إلى "
            "البيت مسرعا")
        self.assertFalse(rep["diacritized"])
        self.assertIsNone(rep["vowels"]["pct"])
        self.assertTrue(any("بلا تشكيل" in n for n in rep["notes"]))

    def test_tanwin_counts_vowel_and_n(self):
        rep = pc.analyze(
            "كتابٌ قلمٍ بيتًا رجلٌ امرأةٍ ولدًا بنتٌ شارعٍ مدرسةً "
            "صباحٌ مساءٍ")
        self.assertIn("u", rep["covered"])
        self.assertIn("i", rep["covered"])
        self.assertIn("a", rep["covered"])
        self.assertIn("n", rep["covered"])

    def test_long_vowels_from_diacritics(self):
        rep = pc.analyze(
            "قَالَ بُو بِي جُو جِي سُو سِي نُو نِي مُو مِي لُو لِي "
            "كُو كِي")
        self.assertIn("aa", rep["covered"])
        self.assertIn("uu", rep["covered"])
        self.assertIn("ii", rep["covered"])

    def test_word_final_waw_yah_are_long(self):
        rep = pc.analyze(
            "يدعو يمشي يجري في الذي التي علي موسى عيسى يحيى "
            "الدنيا العليا")
        self.assertIn("uu", rep["covered"])
        self.assertIn("ii", rep["covered"])

    def test_huwa_and_ayya_are_consonants(self):
        rep = pc.analyze(
            "هو أي شيء هو قال أي رجل هو ذهب أي كتاب هو جاء "
            "أي ولد هو نام")
        self.assertIn("w", rep["covered"])
        self.assertIn("j", rep["covered"])
        self.assertNotIn("uu", rep["covered"])
        self.assertNotIn("ii", rep["covered"])

    def test_medial_waw_yah_undiacritized_is_ambiguous(self):
        rep = pc.analyze(
            "يوم بيت نور سوق قيل عين زيت لون موت صوت بيت "
            "نوم قوم")
        self.assertIn("نور", rep["ambiguous_long_vowels"])
        # حدّ أدنى: /uu/ و/ii/ غير مقاستين هنا.
        self.assertNotIn("uu", rep["covered"])
        self.assertNotIn("ii", rep["covered"])


class TestVerdicts(unittest.TestCase):
    def test_zero_shot_band(self):
        # نص متوسط الطول يغطي أكثر من نصف الصوامت وأقل من 80%.
        rep = pc.analyze(
            "ذهب الولد إلى المدرسة في الصباح ثم عاد إلى البيت "
            "مسرعًا وجلس مع أمه يشرب الشاي ويقرأ كتابًا")
        self.assertEqual(rep["verdict"], "zero_shot")
        self.assertGreaterEqual(rep["consonants"]["pct"], 0.5)
        self.assertLess(rep["consonants"]["pct"], 0.8)

    def test_trainable_band_missing_rare_consonants(self):
        # كل الصوامت إلا الظاء والثاء والذال — قابل للتدريب.
        rep = pc.analyze(
            "بَ تَ جَ حَ خَ دَ رَ زَ سَ شَ صَ ضَ طَ عَ غَ فَ قَ "
            "كَ لَ مَ نَ هَ وَ يَ ءَ بَا بُو بِي سَمِعَ كَتَبَ")
        self.assertEqual(rep["consonants"]["covered"], 25)
        self.assertEqual(rep["verdict"], "trainable")
        missing = [m["phoneme"]
                   for m in rep["missing_consonants"]]
        self.assertEqual(sorted(missing), ["ð", "ðˤ", "θ"])

    def test_excellent_needs_vowels_too(self):
        # 28 صامتًا لكن بلا /ii/ و/uu/ — قابل للتدريب لا ممتاز.
        rep = pc.analyze(
            "بَ تَ ثَ جَ حَ خَ دَ ذَ رَ زَ سَ شَ صَ ضَ طَ ظَ عَ غَ "
            "فَ قَ كَ لَ مَ نَ هَ وَ يَ ءَ بَا سَمِعَ كَتَبَ")
        self.assertEqual(rep["consonants"]["covered"], 28)
        self.assertEqual(rep["verdict"], "trainable")


class TestCli(unittest.TestCase):
    def test_main_text_json(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = pc.main(["--text", FULL_TEXT, "--json"])
        self.assertEqual(rc, 0)
        import json
        rep = json.loads(buf.getvalue())
        self.assertEqual(rep["verdict"], "excellent")

    def test_main_empty_returns_2(self):
        rc = pc.main(["--text", ""])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
