#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مزايا النمو 2026-12-17 الخمس داخل growth-kit."""
import os
import tempfile
import unittest

from lib import growth_kit as gk


class TestPronunciation(unittest.TestCase):
    def test_applies_seed_and_flags_suspects(self):
        r = gk.pronounce_check("سافر يوسف إلى مكة سنة 2020")
        self.assertIn("يُوسُف", r["text_for_tts"])
        self.assertIn("مَكَّة", r["text_for_tts"])
        self.assertEqual([s["word"] for s in r["suspects"]],
                         ["2020"])

    def test_add_accumulates(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "pron.json")
            gk.pronounce_add("الزقازيق", "الزَّقَازِيق", path=path)
            r = gk.pronounce_check("من الزقازيق", path=path)
            self.assertIn("الزَّقَازِيق", r["text_for_tts"])

    def test_empty_rejected(self):
        with self.assertRaises(gk.GrowthKitError):
            gk.pronounce_check("  ")


class TestRetentionLink(unittest.TestCase):
    def test_weakest_only_with_enough_sample(self):
        recs = ([{"retention_pct": 7,
                  "sentences": [{"kind": "background"}]}] * 6
                + [{"retention_pct": 20,
                    "sentences": [{"kind": "hook"}]}] * 2)
        r = gk.retention_sentence_link(recs)
        self.assertEqual(r["weakest"]["kind"], "background")
        hook = [x for x in r["by_kind"] if x["kind"] == "hook"][0]
        self.assertEqual(hook["verdict"], "عينة غير كافية للحكم")


class TestViralAlert(unittest.TestCase):
    def test_alert_with_action_pack(self):
        r = gk.viral_alert([
            {"title": "طفرة", "views": 900, "hours": 3},
            {"title": "ب", "views": 100, "hours": 10},
            {"title": "ج", "views": 120, "hours": 10}])
        self.assertEqual(len(r["alerts"]), 1)
        self.assertIn("next_slot", r["alerts"][0]["action_pack"])

    def test_needs_three_real_videos(self):
        with self.assertRaises(gk.GrowthKitError):
            gk.viral_alert([{"views": 10, "hours": 1}])


class TestFunnel(unittest.TestCase):
    def test_tag_and_report(self):
        self.assertIn("facebook", gk.funnel_tag(
            "قصة الصبر", "facebook", "2026-12-17"))
        r = gk.funnel_report([
            {"story": "أ", "platform": "facebook", "views": 1000,
             "visits": 20, "interested": 3},
            {"story": "ب", "platform": "youtube", "views": 500,
             "visits": 2, "interested": 0}])
        self.assertEqual(r["best"]["story"], "أ")
        self.assertEqual(r["totals"]["interested"], 3)


class TestQuestionBank(unittest.TestCase):
    def test_real_questions_and_objections_only(self):
        r = gk.question_bank([
            {"text": "ليه ظلم أخوه؟", "likes": 2},
            {"text": "القراءة غلط في الاسم", "likes": 1},
            {"text": "جميل جدًا", "likes": 50}])
        self.assertEqual(r["total"], 2)
        self.assertEqual({e["kind"] for e in r["bank"]},
                         {"سؤال", "اعتراض"})

    def test_empty_is_honest(self):
        r = gk.question_bank([{"text": "تم"}])
        self.assertEqual(r["total"], 0)
        self.assertIn("لا أسئلة", r["note"])



class TestVideoImprovementAudit(unittest.TestCase):
    def _audit(self, **kw):
        base = dict(
            segments=[
                {"start": 0, "end": 1.9, "text": "كلب واحد غفر ذنوب عمرها؟"},
                {"start": 2.2, "end": 7.5,
                 "text": "في يوم حار كلب يلهث عند البئر"},
                {"start": 36.7, "end": 41.2,
                 "text": "العبرة رحمة واحدة صادقة"},
                {"start": 41.6, "end": 45.0,
                 "text": "إيه أصغر عمل رحمة؟"}],
            captions=[
                {"start": 0, "end": 1.9,
                 "text": "كلب واحد غفر ذنوب عمرها؟"},
                {"start": 6.3, "end": 7.5,
                 "text": "وكاد يموت عطشًا، فماذا فعلت؟"}],
            scenes=[
                {"start": 0, "end": 7.9, "image": "scene1.jpg"},
                {"start": 7.9, "end": 15.6, "image": "scene2.jpg"},
                {"start": 15.6, "end": 23.1, "image": "scene1.jpg"}],
            probe={"duration": 45.0, "width": 720, "height": 1280,
                   "sample_rate": 22050, "channels": 1,
                   "source_width": 720, "source_height": 1280},
            audio={"loudness_lufs": -23.4, "true_peak_dbtp": -0.05},
            caption_style={"play_res_x": 720, "play_res_y": 1280,
                           "margin_l": 40, "margin_r": 40,
                           "margin_v": 64})  # موضع ما قبل الاعتماد: خط أساس 95%
        base.update(kw)
        return gk.video_improvement_audit(**base)

    def test_measures_real_defects(self):
        r = self._audit()
        codes = {w["code"] for w in r["warnings"]}
        self.assertEqual(r["narration"]["hook_end_s"], 1.9)
        self.assertGreater(r["captions"]["max_cps"], 17)
        self.assertIn("caption-flashing", codes)
        self.assertIn("static-hold", codes)
        self.assertIn("image-reuse", codes)
        self.assertIn("caption-safe-zone", codes)
        self.assertIn("loudness", codes)
        self.assertIn("true-peak", codes)
        self.assertIn("audio-sample-rate", codes)
        self.assertIn("long-tail", codes)
        self.assertTrue(r["rules"]["dilemma_absent"])

    def test_omar_original_is_report_only(self):
        r = self._audit(voice="omar")
        codes = {w["code"] for w in r["warnings"]}
        self.assertNotIn("loudness", codes)
        self.assertNotIn("true-peak", codes)
        self.assertIn("لا تطبيع", r["audio"]["action"])

    def test_motion_and_dilemma_are_errors(self):
        r = self._audit(
            scenes=[{"start": 0, "end": 3, "image": "a.jpg",
                     "motion": "zoom"}],
            caption_text="اكتب 1 أو 2")
        self.assertFalse(r["ok"])
        self.assertFalse(r["rules"]["still_images_only"])
        self.assertFalse(r["rules"]["dilemma_absent"])

    def test_scene_sync_and_repair_plans(self):
        r = self._audit()
        # مشهد 7.9 مقابل أقرب عبارة 2.2/36.7 = انحراف كبير
        codes = {w["code"] for w in r["warnings"]}
        self.assertIn("scene-voice-desync", codes)
        self.assertTrue(r["scene_sync"]["measured"])
        self.assertLess(r["scene_sync"]["coverage_pct"], 100)
        # نهاية على العبرة: payoff 41.2 + 2 = 43.2 من 45
        self.assertEqual(r["ending_plan"]["recommended_end_s"],
                         43.2)
        self.assertEqual(r["ending_plan"]["seconds_saved"], 1.8)
        # 3 خانات بصورتين فريدتين = عجز صورة
        self.assertEqual(r["image_plan"]["deficit"], 1)
        # عبارة وامضة تُقسَّم لقطع أقصر
        self.assertTrue(r["caption_repair_plan"])
        self.assertGreater(
            len(r["caption_repair_plan"][0]["chunks"]), 1)

    def test_synced_scenes_pass(self):
        segs = [{"start": 0, "end": 1.9, "text": "هوك"},
                {"start": 2.2, "end": 7.5, "text": "حدث"}]
        r = gk.video_improvement_audit(
            segs, captions=segs,
            scenes=[{"start": 0, "end": 2.2, "image": "a.jpg"},
                    {"start": 2.2, "end": 7.5,
                     "image": "b.jpg"}],
            probe={"duration": 7.5})
        self.assertEqual(r["scene_sync"]["coverage_pct"], 100.0)
        self.assertEqual(r["scene_sync"]["lagging"], [])

    def test_missing_inputs_are_unmeasured_not_success(self):
        r = gk.video_improvement_audit([])
        self.assertFalse(r["measured"])
        self.assertFalse(r["captions"]["measured"])
        self.assertFalse(r["visual"]["measured"])
        # الغائب ليس نجاحًا: تدقيق فارغ لا يقول ok.
        self.assertFalse(r["ok"])


class TestAuditEdgeCases(unittest.TestCase):
    """عيوب حدية مثبتة تجريبيًا 2026-12-18 قبل إصلاحها."""

    def test_dilemma_spelling_variants_caught(self):
        for text in ("اكتب ١ أو ٢", "اكتب  1  أو  2",
                     "اختر 1 أو 2", "اكتب واحد أو اثنين",
                     "١ ولا ٢", "اكتب (1) أو (2)",
                     "اكتب 1\nأو 2"):
            with self.subTest(text=text):
                self.assertTrue(gk.contains_dilemma_formula(text))
        # سؤال مفتوح خاص بالقصة ليس معضلة.
        self.assertFalse(gk.contains_dilemma_formula(
            "لو كنت مكانه، كنت عملت إيه؟"))

    def test_dilemma_in_scene_overlay_is_error(self):
        r = gk.video_improvement_audit(
            [{"start": 0, "end": 1.9, "text": "هوك"}],
            scenes=[{"start": 0, "end": 1.9, "image": "a.jpg",
                     "overlay": "اكتب ١ أو ٢"}])
        self.assertFalse(r["ok"])
        self.assertFalse(r["rules"]["dilemma_absent"])

    def test_motion_under_effect_key_is_error(self):
        r = gk.video_improvement_audit(
            [{"start": 0, "end": 1.9, "text": "هوك"}],
            scenes=[{"start": 0, "end": 1.9, "image": "a.jpg",
                     "effect": "kenburns"}])
        self.assertFalse(r["rules"]["still_images_only"])
        self.assertFalse(r["ok"])

    def test_negative_duration_and_payoff_not_measured(self):
        r = gk.video_improvement_audit(
            [{"start": 0, "end": 55, "text": "قصة"}],
            probe={"duration": -5, "width": -720},
            payoff_end=-10)
        self.assertGreater(
            r["narration"]["words_per_minute"], 0)
        self.assertFalse(r["ending_plan"]["measured"])
        self.assertIsNone(r["export"]["width"])
        self.assertIn("payoff-invalid",
                      {w["code"] for w in r["warnings"]})

    def test_omar_original_variants_report_only(self):
        for voice in ("omar", "omar-original", "عمر محسن"):
            with self.subTest(voice=voice):
                r = gk.video_improvement_audit(
                    [{"start": 0, "end": 1.9, "text": "هوك"}],
                    voice=voice,
                    audio={"loudness_lufs": -30,
                           "true_peak_dbtp": 0})
                codes = {w["code"] for w in r["warnings"]}
                self.assertNotIn("loudness", codes)
                self.assertNotIn("true-peak", codes)

    def test_empty_caption_not_in_median_or_coverage(self):
        r = gk.video_improvement_audit(
            [{"start": 0, "end": 5, "text": "هوك"}],
            captions=[{"start": 0, "end": 1, "text": ""},
                      {"start": 1, "end": 2,
                       "text": "عبارة طويلة جدا هنا الآن"}],
            probe={"duration": 5})
        self.assertEqual(r["captions"]["empty_phrases"], 1)
        self.assertEqual(r["captions"]["median_cps"], 24.0)
        self.assertEqual(r["captions"]["coverage_pct"], 20.0)

    def test_hook_delay_overlap_and_single_segment_warn(self):
        r = gk.video_improvement_audit(
            [{"start": 3, "end": 4, "text": "هوك متأخر"}])
        codes = {w["code"] for w in r["warnings"]}
        self.assertIn("hook-start-late", codes)
        self.assertIn("second-beat-missing", codes)
        r2 = gk.video_improvement_audit(
            [{"start": 0, "end": 10, "text": "أ"},
             {"start": 5, "end": 6, "text": "ب"}])
        self.assertIn("narration-overlap",
                      {w["code"] for w in r2["warnings"]})

    def test_pronounce_word_boundaries(self):
        r = gk.pronounce_check("عمرها طويل وسافر عمر إلى المكة")
        self.assertIn("عمرها", r["text_for_tts"])
        self.assertNotIn("عُمَرها", r["text_for_tts"])
        self.assertIn("عُمَر", r["text_for_tts"])
        self.assertIn("المَكَّة", r["text_for_tts"])

    def test_substring_false_positives_gone(self):
        self.assertEqual(gk.question_bank(
            [{"text": "أهلا وسهلا بالجميع"}])["total"], 0)
        self.assertEqual(gk.build_proposals(
            [{"text": "المنزل كبير وجميل", "likes": 1}]
        )["proposals"], [])

    def test_invalid_limits_rejected_not_sliced(self):
        with self.assertRaises(gk.GrowthKitError):
            gk.question_bank([{"text": "ليه؟"}], top=-1)
        with self.assertRaises(gk.GrowthKitError):
            gk.slot_experiment_plan([9, 12], days=1, per_day=3)
        with self.assertRaises(gk.GrowthKitError):
            gk.viral_alert(
                [{"views": 10, "hours": 1}] * 3, factor=1)
        with self.assertRaises(gk.GrowthKitError):
            gk.evaluate_slot_trials(
                [{"hour": 9, "views": 10, "source": "x"}] * 3,
                top=-1)

    def test_retention_and_funnel_dirty_rows(self):
        r = gk.retention_sentence_link(
            ["مشوّه", {"retention_pct": 150,
                       "sentences": [{"kind": "hook"}]},
             {"retention_pct": 10,
              "sentences": ["مشوّه", {"kind": "hook"}]}])
        self.assertEqual(r["videos"], 1)
        f = gk.funnel_report(
            [{"story": "أ", "views": -100, "visits": -5,
              "interested": -1}])
        self.assertEqual(f["totals"],
                         {"views": 0, "visits": 0, "interested": 0})


if __name__ == "__main__":
    unittest.main()
