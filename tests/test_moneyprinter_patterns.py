#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط موضوع-إلى-فيديو (من الصفر، 24 ديسمبر 2026)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lib import moneyprinter_patterns as mp


def _route(**over):
    base = [
        {"stage": "script", "name": "سكربت مجمّد"},
        {"stage": "voice", "name": "عمر", "voice_kind": "omar_original"},
        {"stage": "subtitles", "name": "whisper محلي"},
        {"stage": "materials", "name": "محلي", "rights": "local_original"},
        {"stage": "compose", "name": "ffmpeg محلي"},
    ]
    for p in base:
        p.update(over.get(p["stage"], {}))
    return base


class TestBrief(unittest.TestCase):
    def test_keyword_alone_not_production(self):
        r = mp.topic_to_brief("الصدقة")
        self.assertFalse(r["ready_for_script"])
        self.assertFalse(r["ready_for_production"])

    def test_full_brief_ready(self):
        r = mp.topic_to_brief("دين", antagonist="الدائن",
                              stakes="السجن غدًا",
                              search_phrase="سداد الدين",
                              moral_family="وفاء",
                              script_frozen=True,
                              omar_recording_ref="rec/dein.wav")
        self.assertTrue(r["ready_for_production"], r)

    def test_no_omar_no_production(self):
        r = mp.topic_to_brief("دين", antagonist="x", stakes="y",
                              search_phrase="z", moral_family="وفاء",
                              script_frozen=True)
        self.assertTrue(r["ready_for_script"])
        self.assertFalse(r["ready_for_production"])


class TestStagePlan(unittest.TestCase):
    def test_fingerprint_change_invalidates_downstream(self):
        done = {s: {"valid": True, "fingerprint": "a"}
                for s in mp.STAGES}
        r = mp.stage_plan(done, {"voice": "b"})
        self.assertEqual(r["reuse"], ["script", "terms"])
        self.assertEqual(r["next_stage"], "voice")
        self.assertIn("subtitles", r["invalidated"])
        self.assertIn("compose", r["redo"])

    def test_stop_at_truncates(self):
        r = mp.stage_plan({}, stop_at="subtitles")
        self.assertEqual(r["redo"],
                         ["script", "terms", "voice", "subtitles"])

    def test_all_valid_reused(self):
        r = mp.stage_plan({s: True for s in mp.STAGES})
        self.assertEqual(r["redo"], [])
        self.assertIsNone(r["next_stage"])

    def test_unknown_stage_fail_closed(self):
        self.assertFalse(mp.stage_plan({"upload": True})["ok"])
        self.assertFalse(mp.stage_plan({}, stop_at="upload")["ok"])

    def test_gap_breaks_chain(self):
        r = mp.stage_plan({"script": True, "voice": True})
        self.assertEqual(r["reuse"], ["script"])
        self.assertIn("voice", r["invalidated"])


class TestZeroKey(unittest.TestCase):
    def test_clean_route_ok(self):
        self.assertTrue(mp.zero_key_route(_route())["ok"])

    def test_key_paid_cookie_account_rejected(self):
        for over in ({"script": {"needs_key": True}},
                     {"compose": {"paid": True}},
                     {"materials": {"uses_cookies": True}},
                     {"subtitles": {"needs_account": True}}):
            self.assertFalse(mp.zero_key_route(_route(**over))["ok"], over)

    def test_tts_voice_rejected(self):
        r = mp.zero_key_route(_route(voice={"voice_kind": "tts"}))
        self.assertFalse(r["ok"])

    def test_missing_stage_and_rights(self):
        self.assertFalse(mp.zero_key_route(_route()[:2])["ok"])
        self.assertFalse(mp.zero_key_route(
            _route(materials={"rights": "unknown"}))["ok"])


class TestTermsRightsSubtitles(unittest.TestCase):
    def test_terms_strip_stopwords_dedupe(self):
        r = mp.material_terms(["الدائن طالب الرجل بالدين في السوق"])
        self.assertNotIn("في", r[0]["terms"])
        self.assertLessEqual(len(r[0]["terms"]), 3)
        self.assertTrue(r[0]["needs_visual"])

    def test_empty_phrase_fallback(self):
        r = mp.material_terms(["في من إلى"])
        self.assertFalse(r[0]["needs_visual"])
        self.assertIsNotNone(r[0]["fallback_ar"])

    def test_rights_gate(self):
        self.assertTrue(mp.rights_gate(
            [{"name": "a", "rights": "cc0"}])["ok"])
        self.assertFalse(mp.rights_gate(
            [{"name": "a", "rights": "stock"}])["ok"])
        self.assertFalse(mp.rights_gate([])["ok"])
        self.assertFalse(mp.rights_gate([{
            "name": "a", "rights": "licensed",
            "attribution_required": True}])["ok"])

    def test_subtitle_priority(self):
        self.assertEqual(mp.subtitle_source(
            {"frozen_phrases_asr_timing": True,
             "whisper_local": True})["chosen"],
            "frozen_phrases_asr_timing")
        self.assertTrue(mp.subtitle_source(
            {"frozen_phrases_asr_timing": True})["publishable"])
        # نص ASR وحده مسودة لا نشر (24 ديسمبر 2026: يخد/سكة).
        self.assertFalse(mp.subtitle_source(
            {"whisper_local": True})["publishable"])
        self.assertFalse(mp.subtitle_source(
            {"proportional_estimate": True})["publishable"])
        self.assertFalse(mp.subtitle_source(
            {"tts_timing": True, "whisper_local": True})["ok"])
        self.assertFalse(mp.subtitle_source({})["ok"])


class TestFrozenCaptionAlignment(unittest.TestCase):
    # مقتطف تجربة «هدية قبل الحكم» 24 ديسمبر 2026: إشارات
    # ASR بأخطاء «سكة/يخد» وعبارة مدمجة، والسكربت مجمّد.
    SCRIPT = ("الست الفقيرة ممكن تخسر أرضها لو القاضي سكت. "
              "الست اشتكت إن الوالي خد أرضها الصغيرة وضمها لقصره. "
              "وطلب ورق الأرض، ولقى الحق مع الست.")
    ASR_SRT = (
        "1\n00:00:05,820 --> 00:00:08,500\n"
        "الست الفقيرة ممكن تخسر أرضها لو القاضي سكة\n\n"
        "2\n00:00:09,060 --> 00:00:11,980\n"
        "الست اشتكت إن الوالي يخد أرضها صغيرة وضمها لقصره\n\n"
        "3\n00:00:28,160 --> 00:00:30,660\n"
        "وطلب ورق الأرض ولقي الحق مع ست\n")

    def test_frozen_text_verbatim_no_asr_errors(self):
        r = mp.frozen_caption_srt(
            self.SCRIPT, mp.parse_srt_cues(self.ASR_SRT))
        self.assertTrue(r["ok"], r)
        self.assertFalse(r["asr_text_used"])
        texts = [c["text"] for c in r["cues"]]
        self.assertEqual(texts, mp.split_frozen_phrases(
            self.SCRIPT))
        self.assertIn("سكت", r["srt"])
        self.assertIn("خد أرضها الصغيرة", r["srt"])
        self.assertNotIn("يخد", r["srt"])
        self.assertNotIn("سكة", r["srt"])

    def test_phrase_count_mismatch_and_timing_from_audio(self):
        # 4 عبارات مجمّدة مقابل 3 إشارات ASR (دمج وطلب/ولقى)
        # — ما أسقط تصحيح الأداة الداخلي لا يكسر المحاذاة.
        r = mp.align_frozen_phrases(
            self.SCRIPT, mp.parse_srt_cues(self.ASR_SRT))
        self.assertEqual(len(r["cues"]), 4)
        starts = [c["start"] for c in r["cues"]]
        self.assertEqual(starts, sorted(starts))
        self.assertAlmostEqual(r["cues"][0]["start"], 5.82,
                               places=2)
        for c in r["cues"]:
            self.assertGreater(c["end"], c["start"])
        # العبارتان المدمجتان في إشارة واحدة تتقاسمان توقيتها
        self.assertGreaterEqual(r["cues"][2]["start"], 28.16)
        self.assertLessEqual(r["cues"][3]["end"], 30.66 + 0.4)

    def test_fail_closed_without_phrases_or_timing(self):
        cues = mp.parse_srt_cues(self.ASR_SRT)
        self.assertFalse(mp.align_frozen_phrases("", cues)["ok"])
        self.assertFalse(mp.align_frozen_phrases(
            self.SCRIPT, [])["ok"])
        self.assertEqual(mp.frozen_caption_srt(
            self.SCRIPT, [])["srt"], "")


class TestBatchManifest(unittest.TestCase):
    def _task(self, **over):
        t = {"topic": "دين الرجل", "slot": "20:30",
             "day": "2026-12-25", "moral_family": "وفاء",
             "script_frozen": True,
             "omar_recording_ref": "rec/a.wav",
             "platforms": ["facebook", "youtube"]}
        t.update(over)
        return t

    def test_jsonl_ready_and_waiting(self):
        text = "\n".join(json.dumps(t, ensure_ascii=False) for t in [
            self._task(),
            self._task(topic="كرم الجار", slot="09:00",
                       moral_family="كرم", omar_recording_ref=None)])
        r = mp.batch_manifest(text)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["ready"], 1)
        self.assertEqual(len(r["waiting_voice"]), 1)

    def test_secret_in_manifest_rejected(self):
        r = mp.batch_manifest(json.dumps(
            [self._task(api_key="x")], ensure_ascii=False))
        self.assertFalse(r["ok"])

    def test_same_family_same_day_rejected(self):
        r = mp.batch_manifest(json.dumps(
            [self._task(), self._task(topic="قصة أخرى",
                                      slot="09:00")],
            ensure_ascii=False))
        self.assertFalse(r["ok"])

    def test_duplicate_platform_and_unfrozen(self):
        r = mp.batch_manifest(json.dumps(
            [self._task(platforms=["facebook", "facebook"],
                        script_frozen=False)], ensure_ascii=False))
        self.assertFalse(r["ok"])

    def test_garbage_and_cap(self):
        self.assertFalse(mp.batch_manifest("ليس بيانًا")["ok"])
        many = [self._task(topic="قصة %d" % i,
                           moral_family="عائلة %d" % i)
                for i in range(mp.MAX_BATCH_TASKS + 1)]
        self.assertFalse(mp.batch_manifest(
            json.dumps(many, ensure_ascii=False))["ok"])


if __name__ == "__main__":
    unittest.main()
