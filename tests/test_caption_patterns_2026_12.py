#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط جولة المشاريع (v0.1.68) — بلا شبكة وبلا صوت حقيقي.

يغطي ملف واحد الأنماط السبعة المنفذة في الجولة:
1. تحقق دلالي لحقول المزامنة بعد الصوت (ai-shorts §6.2).
2. تقطيع الكابشن بالمعنى (story-video §6.7).
3. الأرقام مرتين text/say (story-video §6.8).
4. عتبات كابشن BBC/Netflix كتحذيرات فقط (shorts §6.3).
5. مخطط قصة صارم يرفض الحقول المجهولة (ai-shorts §6.1).
6. تصدير SRT مع كل ريندر (ai-shorts §6.13).
7. تعريفات التراكبات المربوطة بالكلمات (ai-shorts §6.7).
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import arabic_text
from lib import caption_check
from lib import caption_readability
from lib import caption_templates
from lib import caption_timing
from lib import long_video
from lib import story_schema
from lib import story_templates


class TestSyncFields(unittest.TestCase):
    """النمط 1: atWord/impactWord/عنصر قائمة لا يُنطق → تحذير عربي."""

    def test_diacritized_spoken_word_matches(self):
        # عربية مشكّلة أولًا: «الحَقُّ» المنطوقة تطابق «الحق».
        spoken = ["قَالَ", "الرَّجُلُ", "الحَقُّ", "يَظْهَرُ"]
        warnings = caption_check.check_sync_fields(
            spoken, {"atWord": "الحق"}, scene="المشهد 1")
        self.assertEqual(warnings, [])

    def test_unspoken_field_warns_with_field_and_scene(self):
        spoken = ["قال", "الرجل", "الحق", "يظهر"]
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            warnings = caption_check.check_sync_fields(
                spoken,
                {"atWord": "الحق", "impactWord": "الظلم",
                 "list": ["الرجل", "الغائب"]},
                scene="المشهد 1")
        self.assertEqual(
            [(w["field"], w["value"]) for w in warnings],
            [("impactWord", "الظلم"), ("list", "الغائب")])
        err = buf.getvalue()
        self.assertIn("تحذير:", err)
        self.assertNotIn("WARNING", err)
        self.assertIn("impactWord", err)
        self.assertIn("الظلم", err)
        self.assertIn("المشهد 1", err)

    def test_multiword_list_item_needs_contiguous_match(self):
        spoken = ["الحق", "يظهر", "في", "النهاية"]
        warnings = caption_check.check_sync_fields(
            spoken, {"list": ["الحق يظهر", "يظهر النهاية"]},
            scene="م1")
        self.assertEqual([w["value"] for w in warnings],
                         ["يظهر النهاية"])

    def test_list_form_fields(self):
        spoken = ["قال"]
        warnings = caption_check.check_sync_fields(
            spoken, [{"field": "atWord", "name": "هوك",
                      "value": "الغائب"}], scene="م2")
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0]["name"], "هوك")


class TestCaptionChunks(unittest.TestCase):
    """النمط 2: تقطيع الكابشن بالمعنى."""

    def test_clean_chunks_no_warnings(self):
        warnings = caption_check.check_caption_chunks(
            [["قال", "الرجل"], ["الحق", "يظهر"]])
        self.assertEqual(warnings, [])

    def test_chunk_ends_with_preposition(self):
        warnings = caption_check.check_caption_chunks(
            [["قال", "الرجل", "في"], ["البيت"]])
        self.assertEqual([w["rule"] for w in warnings],
                         ["ends_with_function_word"])

    def test_chunk_ends_with_an_or_ma(self):
        warnings = caption_check.check_caption_chunks(
            [["قال", "أن"], ["الحق", "يظهر"]])
        self.assertEqual([w["rule"] for w in warnings],
                         ["ends_with_function_word"])

    def test_chunk_too_long(self):
        warnings = caption_check.check_caption_chunks(
            [["واحد", "اثنان", "ثلاثة", "أربعة"]])
        self.assertEqual([w["rule"] for w in warnings],
                         ["chunk_too_long"])

    def test_break_at_punctuation_inside_chunk(self):
        warnings = caption_check.check_caption_chunks(
            [["قال", "الرجل،", "ثم"], ["ذهب"]])
        self.assertIn("break_at_punct",
                      [w["rule"] for w in warnings])

    def test_time_split_across_chunks(self):
        warnings = caption_check.check_caption_chunks(
            [["وصل", "في", "11:58"], ["م"]])
        self.assertEqual([w["rule"] for w in warnings],
                         ["time_split"])

    def test_number_unit_split_across_chunks(self):
        warnings = caption_check.check_caption_chunks(
            [["شرب", "150"], ["لترًا"]])
        self.assertEqual([w["rule"] for w in warnings],
                         ["number_unit_split"])

    def test_number_unit_together_is_clean(self):
        warnings = caption_check.check_caption_chunks(
            [["شرب", "150", "لترًا"]])
        self.assertEqual(warnings, [])

    def test_mudaf_split_diacritized_only(self):
        # نص مشكّل: «بيتُ» بضمة و«الرجلِ» بكسر = مضاف منقسم.
        warnings = caption_check.check_caption_chunks(
            [["بيتُ"], ["الرجلِ", "كبير"]])
        self.assertEqual([w["rule"] for w in warnings],
                         ["ends_with_mudaf"])
        # بلا تشكيل لا يُكشف المضاف — بلا تحذير كاذب.
        warnings = caption_check.check_caption_chunks(
            [["بيت"], ["الرجل", "كبير"]])
        self.assertEqual(warnings, [])


class TestTextSay(unittest.TestCase):
    """النمط 3: الأرقام مرتين text/say."""

    def test_time_example_exact(self):
        self.assertEqual(
            arabic_text.spoken_form("وصل في 11:58 م"),
            "وصل في الحادية عشرة وثمانٍ وخمسون دقيقة مساءً")

    def test_number_with_unit(self):
        self.assertEqual(arabic_text.spoken_form("شرب 150 لترًا"),
                         "شرب مئة وخمسون لترًا")
        self.assertEqual(arabic_text.spoken_form("انتظر 3 سنوات"),
                         "انتظر ثلاث سنوات")

    def test_standalone_number_and_arabic_digits(self):
        self.assertEqual(arabic_text.spoken_form("رقم 7"),
                         "رقم سبعة")
        self.assertEqual(arabic_text.spoken_form("١١:٥٨ م"),
                         "الحادية عشرة وثمانٍ وخمسون دقيقة مساءً")

    def test_unknown_unit_stays_digits(self):
        # معدود مجهول الجنس لا يُخمَّن — يبقى أرقامًا.
        self.assertEqual(arabic_text.spoken_form("3 تفاحات"),
                         "3 تفاحات")

    def test_number_to_words_range(self):
        self.assertEqual(arabic_text.number_to_arabic_words(58, True),
                         "ثمانٍ وخمسون")
        self.assertEqual(arabic_text.number_to_arabic_words(2026),
                         "ألفان وستة وعشرون")
        self.assertIsNone(arabic_text.number_to_arabic_words(1000000))

    def test_phrase_say_attached_only_when_digits(self):
        phrases = [{"text": "وصل في 11:58 م"},
                   {"text": "بلا أرقام"},
                   {"text": "شرب 150 لترًا"}]
        long_video._attach_say(phrases)
        self.assertEqual(
            phrases[0]["say"],
            "وصل في الحادية عشرة وثمانٍ وخمسون دقيقة مساءً")
        self.assertEqual(phrases[0]["text"], "وصل في 11:58 م")
        self.assertNotIn("say", phrases[1])
        self.assertEqual(phrases[2]["say"], "شرب مئة وخمسون لترًا")

    def test_word_say_in_captions_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "captions.json")
            words = [
                {"word": "شرب", "startMs": 0, "endMs": 400,
                 "pageBreakAfter": False},
                {"word": "150", "startMs": 400, "endMs": 900,
                 "pageBreakAfter": True},
                {"word": "11:58", "startMs": 1000, "endMs": 1400,
                 "pageBreakAfter": True},
            ]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(words, f, ensure_ascii=False)
            groups = long_video._words_by_phrase(path)
        # كلمة الرقم تحمل say؛ ووقت مفرد بلا فترة لا يُخمَّن له.
        self.assertEqual(groups[0][1]["say"], "مئة وخمسون")
        self.assertNotIn("say", groups[0][0])
        self.assertNotIn("say", groups[1][0])


class TestBbcThresholds(unittest.TestCase):
    """النمط 4: عتبات BBC/Netflix تحذيرات فقط."""

    def test_clean_phrase_no_warnings(self):
        # 3 كلمات في 1.0 ث = 180 كلمة/دقيقة (حد النطاق)،
        # وسطر 14 حرفًا، وبقاء 1.0 ث — سليم.
        warnings = caption_readability.check_bbc_thresholds([
            {"text": "قال الرجل الحق", "start": 0.0, "end": 1.0}])
        self.assertEqual(warnings, [])

    def test_line_too_long_and_too_many_lines(self):
        warnings = caption_readability.check_bbc_thresholds([
            {"text": "سطر أول طويل جدا يتجاوز الحد\\Nسطر ثان\\Nسطر ثالث",
             "start": 0.0, "end": 3.0}])
        rules = [w["rule"] for w in warnings]
        self.assertIn("too_many_lines", rules)
        self.assertIn("line_too_long", rules)

    def test_reading_speed_out_of_range(self):
        warnings = caption_readability.check_bbc_thresholds([
            {"text": "كلمة واحدة فقط هنا الآن", "start": 0.0,
             "end": 1.0}])
        self.assertEqual([w["rule"] for w in warnings],
                         ["reading_speed"])

    def test_duration_out_of_range(self):
        warnings = caption_readability.check_bbc_thresholds([
            {"text": "كلمة واحدة فقط هنا الآن بسرعة", "start": 0.0,
             "end": 0.5}])
        rules = [w["rule"] for w in warnings]
        self.assertIn("duration_out_of_range", rules)


class TestStorySchema(unittest.TestCase):
    """النمط 5: مخطط قصة صارم."""

    def _outline(self):
        return story_templates.build_scene_outline(
            "parents", "عنوان", "أحمد", "ابتعد عن أهله")

    def test_built_outline_validates(self):
        self.assertTrue(story_templates.validate_outline(self._outline()))

    def test_unknown_field_fails_naming_it(self):
        bad = self._outline()
        bad["titel"] = "خطأ إملائي"
        with self.assertRaises(story_schema.StorySchemaError) as ctx:
            story_schema.validate_story(bad)
        self.assertIn("titel", str(ctx.exception))

    def test_missing_required_field_fails(self):
        bad = self._outline()
        del bad["hero"]
        with self.assertRaises(story_schema.StorySchemaError) as ctx:
            story_schema.validate_story(bad)
        self.assertIn("hero", str(ctx.exception))

    def test_bad_beat_value_names_path(self):
        bad = self._outline()
        bad["scenes"][1]["beat"] = "nope"
        with self.assertRaises(story_schema.StorySchemaError) as ctx:
            story_schema.validate_story(bad)
        self.assertIn("scenes[1].beat", str(ctx.exception))

    def test_unknown_scene_field_fails(self):
        bad = self._outline()
        bad["scenes"][0]["durations"] = 8
        with self.assertRaises(story_schema.StorySchemaError) as ctx:
            story_schema.validate_story(bad)
        self.assertIn("durations", str(ctx.exception))

    def test_non_dict_rejected(self):
        with self.assertRaises(story_schema.StorySchemaError):
            story_schema.validate_story(["ليست", "قصة"])

    def test_validate_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "story.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._outline(), f, ensure_ascii=False)
            self.assertTrue(story_schema.validate_story_file(path))
            with open(path, "w", encoding="utf-8") as f:
                f.write("{ليس json")
            with self.assertRaises(story_schema.StorySchemaError):
                story_schema.validate_story_file(path)


class TestWriteSrt(unittest.TestCase):
    """النمط 6: تصدير SRT من captions.json."""

    def _write_captions(self, directory, words):
        path = os.path.join(directory, "captions.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False)
        return path

    def test_srt_exact_output(self):
        words = [
            {"word": "قال", "startMs": 0, "endMs": 400,
             "pageBreakAfter": False},
            {"word": "الرجل", "startMs": 400, "endMs": 900,
             "pageBreakAfter": True},
            {"word": "الحق", "startMs": 1200, "endMs": 1600,
             "pageBreakAfter": False},
            {"word": "يظهر", "startMs": 1600, "endMs": 3661500,
             "pageBreakAfter": True},
        ]
        with tempfile.TemporaryDirectory() as d:
            src = self._write_captions(d, words)
            out = os.path.join(d, "captions.srt")
            self.assertEqual(caption_timing.write_srt(src, out), out)
            with open(out, encoding="utf-8") as f:
                text = f.read()
        self.assertEqual(
            text,
            "1\n00:00:00,000 --> 00:00:00,900\nقال الرجل\n\n"
            "2\n00:00:01,200 --> 01:01:01,500\nالحق يظهر\n")

    def test_empty_captions_writes_empty_srt(self):
        with tempfile.TemporaryDirectory() as d:
            src = self._write_captions(d, [])
            out = os.path.join(d, "captions.srt")
            caption_timing.write_srt(src, out)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), "")

    def test_broken_captions_raises(self):
        with tempfile.TemporaryDirectory() as d:
            src = self._write_captions(
                d, [{"word": "قال", "startMs": 0}])
            with self.assertRaises(ValueError):
                caption_timing.write_srt(
                    src, os.path.join(d, "captions.srt"))


class TestWordTimedOverlays(unittest.TestCase):
    """النمط 7: تراكبات مربوطة بالكلمات المقاسة."""

    TIMINGS = [
        {"word": "قال", "startMs": 0, "endMs": 400},
        {"word": "الرجل", "startMs": 400, "endMs": 900},
        {"word": "الحق", "startMs": 1200, "endMs": 1600},
        {"word": "يظهر", "startMs": 1600, "endMs": 2000},
    ]

    def test_hook_starts_at_frame_zero(self):
        ov = caption_templates.hook_overlay("الحق يظهر", self.TIMINGS)
        self.assertEqual(ov["kind"], "hook")
        self.assertEqual(ov["startMs"], 0)
        self.assertEqual(ov["endMs"], 400)

    def test_reveal_takes_measured_word_timing(self):
        ov = caption_templates.reveal_overlay("الحق", self.TIMINGS)
        self.assertEqual((ov["startMs"], ov["endMs"]), (1200, 1600))

    def test_reveal_unspoken_word_raises_naming_it(self):
        with self.assertRaises(caption_templates.CaptionTemplateError) \
                as ctx:
            caption_templates.reveal_overlay("الغائب", self.TIMINGS)
        self.assertIn("الغائب", str(ctx.exception))

    def test_list_items_appear_with_speech(self):
        ovs = caption_templates.list_overlay(
            ["الرجل", "الحق يظهر"], self.TIMINGS)
        self.assertEqual(
            [(o["startMs"], o["endMs"]) for o in ovs],
            [(400, 900), (1200, 2000)])

    def test_counter_spans_start_to_end_words(self):
        ov = caption_templates.counter_overlay(
            "3 قواعد", "قال", "يظهر", self.TIMINGS)
        self.assertEqual((ov["startMs"], ov["endMs"]), (0, 2000))

    def test_cta_above_platform_ui_at_spoken_word(self):
        ov = caption_templates.cta_overlay(
            "تابع", self.TIMINGS, at_word="يظهر")
        self.assertEqual(ov["startMs"], 1600)
        self.assertEqual(ov["top"], caption_templates.CTA_TOP)
        self.assertEqual(ov["position"], "above-platform-ui")

    def test_build_overlays_all_kinds_validate_against_schema(self):
        ovs = caption_templates.build_overlays(
            {"hook": "الحق يظهر", "reveal": "الحق",
             "list": ["الرجل", "الحق يظهر"],
             "counter": {"text": "3 قواعد", "start_word": "قال",
                         "end_word": "يظهر"},
             "cta": {"text": "تابع", "at_word": "يظهر"}},
            self.TIMINGS)
        self.assertEqual(
            [o["kind"] for o in ovs],
            ["hook", "reveal", "list", "list", "counter", "cta"])
        self.assertTrue(story_schema.validate_story({
            "title": "x", "hero": "y", "situation": "z",
            "scenes": [{"scene": 1, "beat": "hook", "prompt": "p"}],
            "overlays": ovs}))


if __name__ == "__main__":
    unittest.main()
