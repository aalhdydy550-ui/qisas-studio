#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات persona-video-kit — شخصية موثقة + لقطات باستمرارية.

وقت مُحقن دائمًا؛ الحالة في مجلد مؤقت لكل اختبار.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import persona_video_kit as pv  # noqa: E402

T0 = 1_800_000_000.0
PASS = {c: True for c in pv.FRAME_CHECKS}


class TestPersonaVideoKit(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "kit.json")
        self.kit = pv.PersonaVideoKit(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def _persona(self, **kw):
        return self.kit.init("خبير الحكاية", T0,
                             purpose="expert_view", living=True, **kw)

    def _sourced(self):
        self._persona()
        self.kit.add_source("كتابه العلني", "https://example.com/b",
                            "book", T0)
        self.kit.add_source("حوار منشور", "https://example.com/i",
                            "interview", T0)
        self.kit.add_claim("fact", "نشر كتابه سنة كذا", T0,
                           source="كتابه العلني")
        self.kit.add_trait("limit", "لقطة حتى تاريخ البحث؛ "
                           "لا نعرف رأيه فيما لم ينشره", T0)

    def _planned(self):
        self._sourced()
        self.kit.init_plan("حكاية الصبر", 55, "رجل ستيني بلحية بيضاء",
                           "عباءة بنية", "ضوء فجر دافئ",
                           "سوق قديم", T0)
        for i, secs in enumerate((10, 15, 15, 15), 1):
            self.kit.add_shot("نبضة %d" % i, secs, "يمشي ويتأمل",
                              "لقطة متوسطة ثابتة", T0,
                              caption="عبارة أسفل %d" % i)

    # -- بوابة الانتحال ------------------------------------------
    def test_living_impersonation_without_consent_refused(self):
        with self.assertRaises(pv.PersonaError):
            self.kit.init("فلان", T0, purpose="impersonate",
                          living=True)
        with self.assertRaises(pv.PersonaError):
            self.kit.init("فلان", T0, living=True, voice_clone=True)
        with self.assertRaises(pv.PersonaError):
            self.kit.init("فلان", T0, living=True, style_mimic=True)

    def test_impersonation_with_consent_and_inspired_ok(self):
        result = self.kit.init(
            "فلان", T0, purpose="impersonate", living=True,
            consent="إذن مكتوب محفوظ بتاريخ كذا")
        self.assertEqual(result["purpose"], "impersonate")

    def test_expert_view_living_without_mimic_ok(self):
        self.assertEqual(self._persona()["state"],
                         "persona_incomplete")

    # -- المصادر والادعاءات --------------------------------------
    def test_source_must_be_public_documented(self):
        self._persona()
        with self.assertRaises(pv.PersonaError):
            self.kit.add_source("تسريب", "https://x.example/leak",
                                "leak", T0)
        with self.assertRaises(pv.PersonaError):
            self.kit.add_source("بلا رابط", "ملف محلي", "book", T0)

    def test_fact_and_opinion_need_registered_source(self):
        self._persona()
        with self.assertRaises(pv.PersonaError):
            self.kit.add_claim("fact", "حقيقة بلا مصدر", T0)
        with self.assertRaises(pv.PersonaError):
            self.kit.add_claim("opinion", "رأي مجهول", T0,
                               source="غير مسجل")

    def test_inference_never_a_quote(self):
        self._sourced()
        result = self.kit.add_claim("inference", "يبدو أنه يفضل "
                                    "البساطة", T0)
        self.assertEqual(result["claims_by_type"]["inference"], 1)
        with self.assertRaises(pv.PersonaError):
            self.kit.add_claim("inference", "قال حرفيًا…", T0,
                               source="كتابه العلني", quote=True)

    def test_trait_needs_source_limit_exempt(self):
        self._persona()
        with self.assertRaises(pv.PersonaError):
            self.kit.add_trait("mental_model", "يفكر بالعكس", T0)
        result = self.kit.add_trait("limit", "لا نعرف دوافعه", T0)
        self.assertEqual(result["traits_by_layer"]["limit"], 1)

    def test_persona_gaps_until_sourced_with_limit(self):
        self._persona()
        gaps = self.kit.show(T0)["persona_gaps"]
        self.assertEqual(len(gaps), 3)
        kit2 = pv.PersonaVideoKit(
            os.path.join(self.dir.name, "k2.json"))
        self.kit = kit2
        self._sourced()
        self.assertEqual(self.kit.show(T0)["persona_gaps"], [])

    # -- خطة اللقطات والبرومبتات ---------------------------------
    def test_total_must_be_50_to_60(self):
        self._sourced()
        with self.assertRaises(pv.PersonaError):
            self.kit.init_plan("طويل", 90, "أ", "ب", "ج", "د", T0)

    def test_shot_bounds_and_overflow(self):
        self._sourced()
        self.kit.init_plan("قصة", 50, "أ", "ب", "ج", "د", T0)
        with self.assertRaises(pv.PersonaError):
            self.kit.add_shot("ن", 20, "يفعل", "كاميرا", T0)
        self.kit.add_shot("ن", 15, "يفعل", "كاميرا", T0)
        self.kit.add_shot("ن", 15, "يفعل", "كاميرا", T0)
        self.kit.add_shot("ن", 15, "يفعل", "كاميرا", T0)
        with self.assertRaises(pv.PersonaError):
            self.kit.add_shot("ن", 10, "يفعل", "كاميرا", T0)

    def test_no_top_text_in_shot(self):
        self._sourced()
        self.kit.init_plan("قصة", 50, "أ", "ب", "ج", "د", T0)
        with self.assertRaises(pv.PersonaError):
            self.kit.add_shot("ن", 10, "نص أعلى الشاشة بالعنوان",
                              "كاميرا", T0)

    def test_prompts_carry_locked_continuity_and_rules(self):
        self._planned()
        out = self.kit.prompts()
        self.assertEqual(out["planned_seconds"], 55)
        for row in out["prompts"]:
            self.assertIn("عباءة بنية", row["prompt"])
            self.assertIn("ضوء فجر دافئ", row["prompt"])
            self.assertIn("9:16 vertical", row["prompt"])
            self.assertIn("face clearly visible", row["prompt"])
            self.assertIn("no text in image", row["prompt"])
            self.assertIn("bottom only", row["prompt"])
            self.assertTrue(row["caption_bottom"])

    # -- فحص الفريمات --------------------------------------------
    def test_ready_only_after_all_frames_pass(self):
        self._planned()
        self.assertEqual(self.kit.show(T0)["state"],
                         "plan_incomplete")
        for i in (1, 2, 3):
            self.kit.record_frame_check(i, PASS, T0)
        self.assertEqual(self.kit.show(T0)["unchecked_shots"], [4])
        result = self.kit.record_frame_check(4, PASS, T0)
        self.assertEqual(result["state"], "ready")

    def test_failed_frame_needs_drift_and_blocks(self):
        self._planned()
        bad = dict(PASS, wardrobe_match=False)
        with self.assertRaises(pv.PersonaError):
            self.kit.record_frame_check(1, bad, T0)
        result = self.kit.record_frame_check(
            1, bad, T0, drift="العباءة صارت زرقاء")
        self.assertEqual(result["regenerate"][0]["index"], 1)
        self.assertIn("wardrobe_match",
                      result["regenerate"][0]["failed_checks"])
        self.assertNotEqual(result["state"], "ready")

    def test_incomplete_frame_check_refused(self):
        self._planned()
        with self.assertRaises(pv.PersonaError):
            self.kit.record_frame_check(1, {"face_visible": True}, T0)

    # -- واجهة CLI والعرض ----------------------------------------
    def test_parse_helpers_and_render(self):
        src = pv.parse_source("عنوان|https://e.example|book")
        self.assertEqual(src["kind"], "book")
        claim = pv.parse_claim("fact|نص|عنوان")
        self.assertEqual(claim["source"], "عنوان")
        self._planned()
        text = pv.render_ar(self.kit.show(T0))
        self.assertIn("خبير الحكاية", text)
        self.assertIn("التالي:", text)
        self.assertIn("prompts", pv.ACTIONS)

    def test_persistence_reload(self):
        self._planned()
        again = pv.PersonaVideoKit(self.path)
        self.assertEqual(again.show(T0)["shots"], 4)
        with self.assertRaises(pv.PersonaError):
            again.init("آخر", T0)


if __name__ == "__main__":
    unittest.main()
