#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import tts_direction_patterns as t


class DirectingSheetTests(unittest.TestCase):
    def test_sheet_separate_from_script(self):
        sheet = t.directing_sheet("راوٍ مصري حماسي")
        self.assertTrue(sheet["separate_from_script"])
        self.assertEqual(sheet["dialect"], "cairo")

    def test_unknown_dialect_rejected(self):
        with self.assertRaises(ValueError):
            t.directing_sheet("راوٍ", dialect="gulf")

    def test_empty_persona_rejected(self):
        with self.assertRaises(ValueError):
            t.directing_sheet("  ")


class PronunciationAidTests(unittest.TestCase):
    def test_aid_does_not_change_frozen(self):
        out = t.pronunciation_aid(
            "قال انت جوّه مش شغلك في Google",
            diacritics={"جوّه": "جُوَّه"},
            transliterations={"Google": "جوجل"})
        self.assertEqual(out["frozen_script"],
                         "قال انت جوّه مش شغلك في Google")
        self.assertIn("جُوَّه", out["reading_aid"])
        self.assertIn("جوجل", out["reading_aid"])
        self.assertFalse(out["aid_for_caption"])
        self.assertEqual(len(out["frozen_sha256"]), 64)

    def test_absent_word_not_applied(self):
        out = t.pronunciation_aid("قصة قصيرة",
                                  diacritics={"غائب": "غَائِب"})
        self.assertEqual(out["applied"], [])
        self.assertEqual(out["reading_aid"], "قصة قصيرة")


class HardestFirstTests(unittest.TestCase):
    def test_numbers_and_length_first(self):
        out = t.hardest_first(
            ["جملة قصيرة", "في سنة 1999 دفع 45000 جنيه وخسر"])
        self.assertIn("1999", out["first"])

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            t.hardest_first([])


class SectionPlanTests(unittest.TestCase):
    def test_sections_fixed_voice_style(self):
        out = t.section_plan(150, "Charon", "warm fast")
        self.assertEqual(out["sections"], 3)
        self.assertTrue(out["fixed_across_sections"])

    def test_bad_duration_rejected(self):
        for bad in (0, -5, float("nan"), True):
            with self.assertRaises(ValueError):
                t.section_plan(bad, "Charon", "warm")


class GateTests(unittest.TestCase):
    def test_publish_without_omar_blocked(self):
        out = t.tts_use_gate("نشر يومي", publish=True)
        self.assertFalse(out["allowed"])

    def test_publish_with_omar_allowed(self):
        out = t.tts_use_gate("نشر يومي", publish=True,
                             omar_recording=True)
        self.assertTrue(out["allowed"])

    def test_explicit_exception_allowed_with_disclosure(self):
        out = t.tts_use_gate("تجربة", publish=True,
                             explicit_exception=True)
        self.assertTrue(out["allowed"])
        self.assertIn("إفصاح", out["disclosure_ar"])

    def test_confidential_free_tier_blocked(self):
        out = t.tts_use_gate("مسودة", confidential=True,
                             free_tier=True)
        self.assertFalse(out["allowed"])

    def test_presented_as_human_always_blocked(self):
        out = t.tts_use_gate("تجربة", presented_as_human=True,
                             explicit_exception=True)
        self.assertFalse(out["allowed"])

    def test_unpublished_trial_allowed(self):
        out = t.tts_use_gate("تجربة داخلية")
        self.assertTrue(out["allowed"])


class FreeClaimTests(unittest.TestCase):
    def test_unlimited_rejected(self):
        out = t.free_claim_audit("مجاني تمام بدون اي ليمت")
        self.assertFalse(out["accepted"])

    def test_bounded_free_accepted(self):
        out = t.free_claim_audit("مجاني داخل حدود يومية")
        self.assertTrue(out["accepted"])


class PlanTests(unittest.TestCase):
    def test_plan_shape(self):
        plan = t.plan_tts_direction_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertIn("عمر", plan["voice_rule_ar"])
        self.assertTrue(plan["rejected"])
        self.assertTrue(plan["gates"])


if __name__ == "__main__":
    unittest.main()
