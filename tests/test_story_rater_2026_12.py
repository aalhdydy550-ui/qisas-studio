#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار جولة أنماط المشاريع v0.1.68 (story-video +
shorts-studio): قائمة فحص القصة العشر + إيقاع الأسئلة +
قواعد تُدفع + ترشيح الأفكار + المُقيِّم 120 درجة + الإطار
الأول + الإيقاع + فحص الصوت قبل النشر + حارس الطول.

تعمل بـ `env -u PYTHONNOUSERSITE python3 -m unittest
tests.test_story_rater_2026_12` من مجلد studio. حتمية بلا
شبكة وبلا عشوائية؛ واختبارات الفيديو/الصوت تُتخطى عند غياب
ffmpeg/PIL.
"""
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import audio_profile
from lib import check as check_lib
from lib import clip_evaluator
from lib import script_check
from lib import story_picker
from lib.audio_profile import AudioProfileError
from lib.check import CheckError
from lib.clip_evaluator import RateClipError
from lib.script_check import ScriptCheckError
from lib.story_picker import StoryPickerError


# ------------------------------------------------------------------
# سكربتات اختبار
# ------------------------------------------------------------------

def base_script():
    """سكريبت سليم بقواعد v0.1.68: 5 أسئلة على 6 جمل."""
    return {
        "title": "أخي سرق ميراثي",
        "hook": "ليه أخي سرق ميراثي؟ انكشف السر بعد عشر سنين!",
        "text": (
            "ليه أخي وقّعني على ورقة تنازل عن الميراث وأنا مش "
            "عارفة؟ "
            "صبرت ثلاث سنين والناس كلها شايفة وساكتة — مين كان "
            "يقدر يساعدني؟ "
            "وفي يوم لقيت الورقة الأصلية في درج قديم — تفتكروا "
            "إيه اللي لقيته فيها؟ "
            "الورقة أثبتت إن التوقيع مزوّر — فجأة انكشف السر كله، "
            "تفتكروا إيه اللي حصل بعدها؟ "
            "رجّع أخي كل حاجة واعتذر قدام العيلة كلها — هل كان "
            "الندم حقيقيًا؟ "
            "العبرة: الظلم مهما طال ليله، الحق بيظهر في الآخر."),
        "moral": "الظلم مهما طال ليله، الحق بيظهر.",
        "closing_question": "لو كنت مكانه، كنت هتعمل إيه؟",
        "parts": 1,
        "scenes": [
            "أخي وقّعني على ورقة تنازل عن الميراث.",
            "صبرت ثلاث سنين والناس شايفة وساكتة.",
            "لقيت الورقة الأصلية في درج قديم.",
            "الورقة أثبتت إن التوقيع مزوّر.",
            "رجّع أخي كل حاجة واعتذر.",
            "العبرة: الظلم مهما طال ليله، الحق بيظهر.",
        ],
    }


def story_rich_script():
    """سكريبت بكل حقول قائمة القصة العشر معلنة وسليمة."""
    script = base_script()
    script["hook"] = ("ليه أخي سرق ميراثي؟ انكشف السر الساعة 2:14 "
                      "بعد منتصف الليل!")
    script["cold_open"] = {"moment": "يفتح الدرج في الظلام",
                           "clock": "الساعة 2:14 بعد منتصف الليل"}
    script["dilemma"] = {"cost": "ثقة أخي",
                         "text": "يساعده فيخسر ثقة أخيه"}
    script["twist_fraction"] = 0.5
    script["rules"] = [
        {"rule": "لا تفتح الدرج ليلًا",
         "payoff_scene": "يفتح الدرج ليلًا فيجد الورقة"},
        {"rule": "لا تصدّق التوقيع",
         "payoff_scene": "التوقيع مزوّر"},
        {"rule": "لا تسامح قبل الاعتذار",
         "payoff_scene": "يعتذر قدام العيلة"},
    ]
    script["numbered_fact"] = "150 لترًا من الماء"
    script["unpaid_price"] = "ثلاث سنين من عمره لن تعود"
    script["false_relief"] = "ظن أن الورقة ضاعت فارتاح"
    script["last_line"] = "«مش هسيب حقي.»"
    script["choice"] = {"options": ["يسامح أخاه",
                                    "يأخذ حقه بالقانون"]}
    script["kid_test"] = {"ok": True,
                          "note": "كل خيار مفهوم بلا شرح"}
    return script


def timed_50s_with_text():
    """عبارات موقوتة 50ث بنص: 5 أسئلة + ختام."""
    return [
        {"start": 0.0, "end": 8.0,
         "text": "لماذا خان الرجل صديقه؟"},
        {"start": 8.0, "end": 16.0,
         "text": "ظلم أخاه وسرق ماله — ليه سكت الجميع؟"},
        {"start": 16.0, "end": 24.0,
         "text": "مين كان يقدر يساعده؟"},
        {"start": 24.0, "end": 32.0,
         "text": "فجأة انكشف السر أمام الجميع."},
        {"start": 32.0, "end": 40.0,
         "text": "دفع ثمنًا 150 لترًا من الماء — هل يستحق؟"},
        {"start": 40.0, "end": 45.0,
         "text": "تعلم الرجل الدرس وعرف العبرة."},
        {"start": 45.0, "end": 50.0,
         "text": "لو كنت مكانه، كنت هتعمل إيه؟"},
    ]


def _issue_ids(result):
    return [i["id"] for i in result["issues"]]


def _checklist_item(result, name):
    for item in result["story_checklist"]["items"]:
        if item["name"] == name:
            return item
    raise AssertionError("بند قائمة غائب: %s" % name)


def _check_named(result, name):
    for check in result["checks"]:
        if check["name"] == name:
            return check
    raise AssertionError("فحص غائب: %s" % name)


# ------------------------------------------------------------------
# 1) قائمة فحص القصة من 10 بنود
# ------------------------------------------------------------------

class TestStoryChecklist(unittest.TestCase):
    def test_rich_script_passes_all_ten(self):
        result = script_check.check_script(
            story_rich_script(), timed_phrases=timed_50s_with_text())
        self.assertTrue(result["ok"])
        story = result["story_checklist"]
        self.assertEqual(len(story["items"]), 10)
        self.assertEqual(story["passed"], 10)
        self.assertEqual(story["failed"], 0)
        self.assertEqual(story["unmeasured"], 0)
        self.assertEqual(result["issues"], [])
        self.assertTrue(_check_named(result, "إيقاع الأسئلة")["ok"])

    def test_unmeasured_items_do_not_fail_gate(self):
        result = script_check.check_script(base_script())
        self.assertTrue(result["ok"])
        story = result["story_checklist"]
        self.assertEqual(story["failed"], 0)
        # البند 9 (بلا حشو) مقاس من النص؛ والباقي غير مقاس.
        self.assertEqual(story["passed"], 1)
        self.assertEqual(story["unmeasured"], 9)
        self.assertEqual(result["issues"], [])

    def test_rule_without_payoff_scene_fails(self):
        script = story_rich_script()
        script["rules"] = [
            {"rule": "لا تفتح الدرج ليلًا",
             "payoff_scene": "يفتح الدرج ليلًا فيجد الورقة"},
            {"rule": "لا تصدّق التوقيع"},  # بلا مشهد دفع
        ]
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        item = _checklist_item(result, "القواعد تُدفع")
        self.assertFalse(item["ok"])
        self.assertIn("SC-STORY-004", _issue_ids(result))

    def test_missing_numbered_fact_fails_rules(self):
        script = story_rich_script()
        del script["numbered_fact"]
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        self.assertFalse(
            _checklist_item(result, "القواعد تُدفع")["ok"])
        self.assertIn("SC-STORY-004", _issue_ids(result))

    def test_twist_outside_30_70_fails(self):
        script = story_rich_script()
        script["twist_fraction"] = 0.9
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        self.assertFalse(_checklist_item(result, "الانقلاب")["ok"])
        self.assertIn("SC-STORY-003", _issue_ids(result))

    def test_twist_at_70_percent_passes(self):
        script = story_rich_script()
        script["twist_fraction"] = 0.7
        result = script_check.check_script(script)
        self.assertTrue(_checklist_item(result, "الانقلاب")["ok"])

    def test_last_line_plain_statement_fails(self):
        script = story_rich_script()
        script["last_line"] = "وهكذا انتهت القصة اليوم."
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        self.assertFalse(
            _checklist_item(result, "السطر الأخير")["ok"])
        self.assertIn("SC-STORY-007", _issue_ids(result))

    def test_choice_with_one_option_fails(self):
        script = story_rich_script()
        script["choice"] = {"options": ["يسامح أخاه"]}
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        self.assertFalse(
            _checklist_item(result, "الخيار 50/50")["ok"])
        self.assertIn("SC-STORY-008", _issue_ids(result))

    def test_kid_test_false_fails(self):
        script = story_rich_script()
        script["kid_test"] = {"ok": False,
                              "note": "كلمة «تنازل» غير مفهومة"}
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        self.assertFalse(
            _checklist_item(result, "اختبار طفل 12 سنة")["ok"])
        self.assertIn("SC-STORY-010", _issue_ids(result))

    def test_invalid_story_fields_raise(self):
        script = story_rich_script()
        script["twist_fraction"] = 1.5
        with self.assertRaises(ScriptCheckError):
            script_check.check_script(script)
        script = story_rich_script()
        script["rules"] = "لا تفتح الدرج"
        with self.assertRaises(ScriptCheckError):
            script_check.check_script(script)
        script = story_rich_script()
        script["kid_test"] = {"ok": "نعم"}
        with self.assertRaises(ScriptCheckError):
            script_check.check_script(script)


# ------------------------------------------------------------------
# 2) سؤال جديد كل 10 ثوانٍ
# ------------------------------------------------------------------

class TestQuestionCadence(unittest.TestCase):
    def test_five_questions_over_50s_passes(self):
        cadence = script_check.check_question_cadence(
            base_script(), duration_seconds=50.0)
        self.assertTrue(cadence["ok"])
        self.assertEqual(cadence["question_count"], 5)
        self.assertEqual(cadence["gaps"], [])

    def test_long_gap_without_question_warns(self):
        script = base_script()
        script["text"] = ("ليه أخي سرق ميراثي؟ "
                          "صبرت ثلاث سنين والناس شايفة وساكتة. "
                          "وفي يوم لقيت الورقة الأصلية. "
                          "الورقة أثبتت إن التوقيع مزوّر. "
                          "رجّع أخي كل حاجة واعتذر. "
                          "العبرة: الظلم مهما طال ليله، الحق بيظهر.")
        cadence = script_check.check_question_cadence(
            script, duration_seconds=50.0)
        self.assertFalse(cadence["ok"])
        self.assertEqual(cadence["question_count"], 1)
        self.assertTrue(cadence["gaps"])
        self.assertGreater(cadence["gaps"][0]["seconds"], 20.0)

    def test_cadence_from_timed_phrases_with_text(self):
        cadence = script_check.check_question_cadence(
            base_script(), timed_phrases=timed_50s_with_text())
        self.assertTrue(cadence["ok"])
        self.assertEqual(cadence["question_count"], 5)
        # الأسئلة في العبارات الموقوتة: 0ث و8ث و16ث و32ث و45ث.
        times = [q["time"] for q in cadence["questions"]]
        self.assertEqual(times, [0.0, 8.0, 16.0, 32.0, 45.0])

    def test_cadence_unmeasured_without_duration(self):
        cadence = script_check.check_question_cadence(base_script())
        self.assertIsNone(cadence["ok"])
        self.assertIn("غير مقاس", cadence["detail"])

    def test_cadence_gap_is_issue_in_check_script(self):
        script = base_script()
        script["text"] = ("ليه أخي سرق ميراثي؟ "
                          "صبرت ثلاث سنين. "
                          "لقيت الورقة الأصلية. "
                          "التوقيع مزوّر. "
                          "رجّع أخي كل حاجة. "
                          "العبرة: الحق بيظهر.")
        result = script_check.check_script(
            script, timed_phrases=[{"start": 0.0, "end": 50.0}])
        self.assertFalse(result["ok"])
        self.assertFalse(_check_named(result, "إيقاع الأسئلة")["ok"])
        self.assertIn("SC-QUEST-001", _issue_ids(result))


# ------------------------------------------------------------------
# 3) ترشيح 10 أفكار وتسجيلها بخمسة معايير
# ------------------------------------------------------------------

def _idea(title, dilemma, moral, place, hero, twist):
    return {"title": title,
            "scores": {"معضلة أخلاقية": dilemma, "عبرة": moral,
                       "مكان مألوف": place,
                       "شخصية يُتعاطف معها": hero,
                       "التفاتة": twist}}


class TestStoryPicker(unittest.TestCase):
    def test_ranking_order_and_totals(self):
        ideas = [
            _idea("ج", 3, 3, 3, 3, 3),
            _idea("أ", 5, 5, 5, 5, 5),
            _idea("ب", 4, 4, 4, 4, 4),
        ]
        ranked = story_picker.rank_story_ideas(ideas)
        self.assertEqual([r["title"] for r in ranked],
                         ["أ", "ب", "ج"])
        self.assertEqual([r["rank"] for r in ranked], [1, 2, 3])
        self.assertEqual([r["total"] for r in ranked], [25, 20, 15])
        self.assertEqual(ranked[0]["max"], 25)
        self.assertIn("الأقوى", ranked[0]["reason"])

    def test_tie_breaks_by_title(self):
        ideas = [_idea("باء", 4, 4, 4, 4, 4),
                 _idea("ألف", 4, 4, 4, 4, 4)]
        ranked = story_picker.rank_story_ideas(ideas)
        self.assertEqual([r["title"] for r in ranked],
                         ["ألف", "باء"])

    def test_flat_scores_accepted(self):
        idea = {"title": "فكرة مسطحة", "معضلة أخلاقية": 5,
                "عبرة": 4, "مكان مألوف": 3,
                "شخصية يُتعاطف معها": 5, "التفاتة": 2}
        ranked = story_picker.rank_story_ideas([idea])
        self.assertEqual(ranked[0]["total"], 19)

    def test_passthrough_fields_kept(self):
        idea = _idea("أ", 5, 5, 5, 5, 5)
        idea["hero"] = "حاتم النحّات"
        idea["place"] = "قرية عين الزيتون"
        ranked = story_picker.rank_story_ideas([idea])
        self.assertEqual(ranked[0]["hero"], "حاتم النحّات")
        self.assertEqual(ranked[0]["place"], "قرية عين الزيتون")

    def test_missing_criterion_raises(self):
        idea = {"title": "ناقصة",
                "scores": {"معضلة أخلاقية": 5, "عبرة": 5}}
        with self.assertRaises(StoryPickerError):
            story_picker.rank_story_ideas([idea])

    def test_score_out_of_range_raises(self):
        with self.assertRaises(StoryPickerError):
            story_picker.rank_story_ideas(
                [_idea("أ", 6, 5, 5, 5, 5)])
        with self.assertRaises(StoryPickerError):
            story_picker.rank_story_ideas(
                [_idea("أ", 0, 5, 5, 5, 5)])
        with self.assertRaises(StoryPickerError):
            story_picker.rank_story_ideas(
                [_idea("أ", True, 5, 5, 5, 5)])

    def test_empty_list_returns_empty(self):
        self.assertEqual(story_picker.rank_story_ideas([]), [])

    def test_save_and_load_round_trip(self):
        ranked = story_picker.rank_story_ideas(
            [_idea("أ", 5, 5, 5, 5, 5), _idea("ب", 3, 3, 3, 3, 3)])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ranking.json")
            saved = story_picker.save_ranking(ranked, path)
            self.assertEqual(saved, os.path.abspath(path))
            loaded = story_picker.load_ranking(path)
            self.assertEqual(loaded["count"], 2)
            self.assertEqual(loaded["ideas"][0]["title"], "أ")
            self.assertEqual(loaded["max_total"], 25)

    def test_format_ranking_lists_titles(self):
        ranked = story_picker.rank_story_ideas(
            [_idea("أ", 5, 5, 5, 5, 5)])
        text = story_picker.format_ranking(ranked)
        self.assertIn("أ", text)
        self.assertIn("25/25", text)


# ------------------------------------------------------------------
# 4) المُقيِّم من 120 درجة + عتبات الهوك + الإيقاع
# ------------------------------------------------------------------

def _strong_metrics(frame_path):
    # عيار H4 ‏2026-12-06: ‏-18 LUFS و90 كلمة/دقيقة داخل
    # النطاقين المعايَرين على سرد Piper الإنتاجي (تراث
    # ‏-17.73 LUFS / 80.4 كلمة/دقيقة).
    return {
        "duration_seconds": 50.0,
        "cuts_per_10s": 4.0,
        "static_periods": [],
        "loudness_lufs": -18.0,
        "true_peak_dbfs": -3.5,
        "wpm": 90,
        "timed_text": timed_50s_with_text(),
        "first_frame_path": frame_path,
        "contact_sheet_path": "/tmp/no-contact-sheet.jpg",
        "last_6s_path": "/tmp/no-last-6s.mp4",
    }


def _weak_metrics(frame_path):
    # ضعيف تحت العيار الجديد أيضًا: جهارة -24 خارج -18 ±2
    # وسرعة 150 خارج 70–120 (القمة -1.0 تحذير فقط بلا خصم
    # منذ عيار H4، فالضعف هنا من الجهارة والسرعة لا منها).
    return {
        "duration_seconds": 30.0,
        "cuts_per_10s": 1.0,
        "static_periods": [{"start": 0.0, "end": 8.0, "duration": 8.0},
                           {"start": 20.0, "end": 26.0, "duration": 6.0}],
        "loudness_lufs": -24.0,
        "true_peak_dbfs": -1.0,
        "wpm": 150,
        "timed_text": [
            {"start": 1.0, "end": 5.0,
             "text": "كان الرجل يعمل في الحقل كل يوم."},
            {"start": 10.0, "end": 14.0,
             "text": "يعود إلى بيته في المساء."},
            {"start": 20.0, "end": 24.0,
             "text": "يجلس مع أولاده ويأكلون معا."},
        ],
        "first_frame_path": frame_path,
        "contact_sheet_path": "/tmp/no-contact-sheet.jpg",
        "last_6s_path": "/tmp/no-last-6s.mp4",
    }


def _point(result, name):
    for point in result["points"]:
        if point["name"] == name:
            return point
    raise AssertionError("نقطة غائبة: %s" % name)


class TestRateClip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PIL import Image
            cls.pil = Image
        except ImportError:
            cls.pil = None
        cls.tmp = tempfile.TemporaryDirectory()
        cls.busy = os.path.join(cls.tmp.name, "busy.png")
        cls.solid = os.path.join(cls.tmp.name, "solid.png")
        if cls.pil is not None:
            rng = random.Random(7)
            noise = bytes(rng.randrange(256)
                          for _ in range(720 * 1280))
            cls.pil.frombytes("L", (720, 1280), noise).save(cls.busy)
            cls.pil.new("L", (720, 1280), 40).save(cls.solid)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _write_metrics(self, metrics):
        path = os.path.join(self.tmp.name, "metrics.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, ensure_ascii=False)
        return path

    def test_strong_clip_is_good(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        result = clip_evaluator.rate_clip(
            self._write_metrics(_strong_metrics(self.busy)))
        self.assertEqual(result["verdict"], "GOOD")
        self.assertGreaterEqual(result["total"], 84)
        self.assertGreaterEqual(result["story_total"], 40)
        self.assertGreaterEqual(result["craft_total"], 40)
        self.assertEqual(len(result["points"]), 12)
        self.assertTrue(all(p["score"] >= 4
                            for p in result["points"]))
        self.assertEqual(len(result["top_fixes"]), 3)
        self.assertEqual(result["max"], 120)
        self.assertEqual(result["story_total"] + result["craft_total"],
                         result["total"])

    def test_weak_clip_is_ass(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        result = clip_evaluator.rate_clip(
            self._write_metrics(_weak_metrics(self.solid)))
        self.assertEqual(result["verdict"], "ASS")
        self.assertLess(result["total"], 84)
        self.assertLess(_point(result, "الإيقاع")["score"], 4)
        self.assertLess(_point(result, "الصوت")["score"], 4)
        self.assertEqual(_point(result, "ثبات الشخصيات")["score"], 5)
        self.assertTrue(_point(result, "ثبات الشخصيات")["manual"])

    def test_manual_character_score_overrides(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        result = clip_evaluator.rate_clip(
            self._write_metrics(_weak_metrics(self.solid)),
            manual={"character_consistency": 9})
        self.assertEqual(_point(result, "ثبات الشخصيات")["score"], 9)

    def test_robot_first_10s_caps_audio(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        result = clip_evaluator.rate_clip(
            self._write_metrics(_strong_metrics(self.busy)),
            manual={"first_10s": "robot"})
        self.assertEqual(_point(result, "الصوت")["score"], 4)
        self.assertIn("صوت آلي واضح",
                      _point(result, "الصوت")["detail"])

    def test_missing_metrics_file_raises(self):
        with self.assertRaises(RateClipError):
            clip_evaluator.rate_clip("/tmp/no-such-metrics.json")

    def test_missing_key_raises(self):
        metrics = _strong_metrics(self.busy)
        del metrics["wpm"]
        with self.assertRaises(RateClipError):
            clip_evaluator.rate_clip(self._write_metrics(metrics))

    def test_format_rater_report_mentions_warning_only(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        result = clip_evaluator.rate_clip(
            self._write_metrics(_strong_metrics(self.busy)))
        text = clip_evaluator.format_rater_report(result)
        self.assertIn("GOOD", text)
        self.assertIn("لا يمنع النشر", text)


class TestHookThresholds(unittest.TestCase):
    def test_good_hook_no_warnings(self):
        check = clip_evaluator.check_hook_thresholds(
            [{"start": 0.0, "end": 2.5,
              "text": "لماذا خان الرجل صديقه؟"}])
        self.assertTrue(check["ok"])
        self.assertEqual(check["hook_words"], 4)
        self.assertEqual(check["idea_seconds"], 2.5)
        self.assertEqual(check["warnings"], [])

    def test_hook_idea_late_warns(self):
        # أول قطعة 4 كلمات (سليمة) لكنها تنتهي عند 8ث — الفكرة
        # الأساسية خارج نافذة أول 3 ثوانٍ.
        check = clip_evaluator.check_hook_thresholds(
            timed_50s_with_text())
        self.assertFalse(check["ok"])
        self.assertEqual(check["hook_words"], 4)
        self.assertEqual(check["idea_seconds"], 8.0)
        self.assertTrue(any("الفكرة" in w
                            for w in check["warnings"]))

    def test_short_hook_warns(self):
        check = clip_evaluator.check_hook_thresholds(
            [{"start": 0.0, "end": 2.0, "text": "سرق المال."}])
        self.assertFalse(check["ok"])
        self.assertIn("2 كلمات", check["warnings"][0])

    def test_long_hook_warns(self):
        check = clip_evaluator.check_hook_thresholds(
            [{"start": 0.0, "end": 2.5,
              "text": "هذه قصة طويلة جدًا عن رجل سرق مال أخيه "
                      "في ليلة مظلمة"}])
        self.assertFalse(check["ok"])

    def test_empty_timed_text_unmeasured(self):
        check = clip_evaluator.check_hook_thresholds([])
        self.assertIsNone(check["ok"])


class TestPacingMetrics(unittest.TestCase):
    def test_fast_pacing_ok(self):
        pacing = clip_evaluator.check_pacing_metrics(
            {"cuts_per_10s": 4.0, "static_periods": []})
        self.assertTrue(pacing["ok"])

    def test_slow_pacing_warns(self):
        pacing = clip_evaluator.check_pacing_metrics(
            {"cuts_per_10s": 1.5, "static_periods": []})
        self.assertFalse(pacing["ok"])
        self.assertIn("1.50", pacing["warnings"][0])

    def test_static_period_warns_and_gap_warns(self):
        pacing = clip_evaluator.check_pacing_metrics(
            {"cuts_per_10s": 4.0,
             "static_periods": [
                 {"start": 5.0, "end": 8.0, "duration": 3.0},
                 {"start": 20.0, "end": 27.0, "duration": 7.0}]})
        self.assertFalse(pacing["ok"])
        self.assertEqual(len(pacing["static_warnings"]), 1)
        self.assertEqual(len(pacing["gap_warnings"]), 1)


# ------------------------------------------------------------------
# 5) الإطار الأول + الإيقاع + حارس الطول (lib.check)
# ------------------------------------------------------------------

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "ffmpeg/ffprobe غائب — بيئة CI")
class TestCheckVideoHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.busy_video = os.path.join(cls.tmp.name, "busy.mp4")
        cls.solid_video = os.path.join(cls.tmp.name, "solid.mp4")
        cls.cuts_video = os.path.join(cls.tmp.name, "cuts.mp4")
        _ffmpeg = ["ffmpeg", "-y", "-v", "error"]
        # فيديو مزدحم (testsrc) + كابشن أبيض أسفل.
        subprocess.run(
            _ffmpeg + ["-f", "lavfi", "-i",
                       "testsrc=s=720x1280:r=30:d=5",
                       "-vf", "drawtext=text='TEST':fontfile=/usr/share/"
                       "fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                       "fontsize=46:fontcolor=white:borderw=2:"
                       "bordercolor=black:x=100:y=1100",
                       "-t", "5", "-c:v", "libx264", "-preset",
                       "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                       cls.busy_video],
            check=True, timeout=300)
        # فيديو فارغ (لون ثابت) + نفس الكابشن.
        subprocess.run(
            _ffmpeg + ["-f", "lavfi", "-i",
                       "color=c=0x2a2a2a:s=720x1280:r=30:d=5",
                       "-vf", "drawtext=text='TEST':fontfile=/usr/share/"
                       "fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                       "fontsize=46:fontcolor=white:borderw=2:"
                       "bordercolor=black:x=100:y=1100",
                       "-t", "5", "-c:v", "libx264", "-preset",
                       "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                       cls.solid_video],
            check=True, timeout=300)
        # فيديو 5 ألوان × 1.5ث = 4 قطع حادة.
        subprocess.run(
            _ffmpeg + ["-f", "lavfi", "-i",
                       "color=c=red:s=720x1280:r=30:d=1.5",
                       "-f", "lavfi", "-i",
                       "color=c=blue:s=720x1280:r=30:d=1.5",
                       "-f", "lavfi", "-i",
                       "color=c=green:s=720x1280:r=30:d=1.5",
                       "-f", "lavfi", "-i",
                       "color=c=yellow:s=720x1280:r=30:d=1.5",
                       "-f", "lavfi", "-i",
                       "color=c=purple:s=720x1280:r=30:d=1.5",
                       "-filter_complex",
                       "[0:v][1:v][2:v][3:v][4:v]concat=n=5:v=1:a=0",
                       "-t", "7.5", "-c:v", "libx264", "-preset",
                       "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                       cls.cuts_video],
            check=True, timeout=300)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_first_frame_busy_passes(self):
        ok, detail = check_lib.check_first_frame(self.busy_video)
        self.assertTrue(ok, detail)

    def test_first_frame_solid_fails(self):
        ok, detail = check_lib.check_first_frame(self.solid_video)
        self.assertFalse(ok)
        self.assertIn("فارغ", detail)

    def test_first_frame_missing_video_raises(self):
        with self.assertRaises(CheckError):
            check_lib.check_first_frame("/tmp/no-video.mp4")

    def test_pacing_many_cuts_passes(self):
        ok, detail, info = check_lib.check_pacing(self.cuts_video)
        self.assertTrue(ok, detail)
        self.assertGreaterEqual(info["cuts_per_10s"], 3.3)
        self.assertEqual(info["static_periods"], [])


class TestGuardDuration(unittest.TestCase):
    def test_sixty_seconds_passes(self):
        self.assertTrue(check_lib.guard_duration(60.0))
        self.assertTrue(check_lib.guard_duration(45.5))

    def test_over_sixty_raises_arabic(self):
        with self.assertRaises(CheckError) as ctx:
            check_lib.guard_duration(60.1)
        self.assertIn("60", str(ctx.exception))
        self.assertIn("allow_long", str(ctx.exception))

    def test_allow_long_passes(self):
        self.assertTrue(check_lib.guard_duration(90.0, allow_long=True))

    def test_custom_limit(self):
        with self.assertRaises(CheckError):
            check_lib.guard_duration(61.0, limit=30.0)
        self.assertTrue(check_lib.guard_duration(25.0, limit=30.0))

    def test_invalid_input_raises(self):
        with self.assertRaises(CheckError):
            check_lib.guard_duration("60")
        with self.assertRaises(CheckError):
            check_lib.guard_duration(-1.0)
        with self.assertRaises(CheckError):
            check_lib.guard_duration(True)


class TestEvalPacing(unittest.TestCase):
    def test_even_cuts_pass(self):
        cuts = [2.5 * i for i in range(1, 20)]
        ok, _detail, info = check_lib.eval_pacing(cuts, 50.0)
        self.assertTrue(ok)
        self.assertAlmostEqual(info["cuts_per_10s"], 3.8, places=1)
        self.assertEqual(info["static_periods"], [])

    def test_slow_pacing_fails(self):
        ok, detail, info = check_lib.eval_pacing(
            [10.0, 20.0, 30.0, 40.0], 50.0)
        self.assertFalse(ok)
        self.assertLess(info["cuts_per_10s"], 3.3)
        self.assertEqual(len(info["static_periods"]), 5)
        self.assertIn("10.0", detail)

    def test_gap_over_5s_fails_even_if_fast(self):
        ok, _detail, info = check_lib.eval_pacing(
            [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0,
             20.0, 21.0, 22.0, 23.0, 24.0, 25.0], 30.0)
        self.assertFalse(ok)
        self.assertTrue(any(p["duration"] > 5.0
                            for p in info["static_periods"]))

    def test_static_2_5_to_5_is_warning_not_failure(self):
        ok, detail, info = check_lib.eval_pacing(
            [1.0, 2.0, 3.0, 4.0, 8.0, 9.0, 10.0, 11.0, 12.0,
             13.0, 14.0, 15.0], 16.0)
        self.assertTrue(ok, detail)
        self.assertEqual(len(info["static_periods"]), 1)
        self.assertAlmostEqual(info["static_periods"][0]["duration"],
                               4.0)

    def test_invalid_duration_raises(self):
        with self.assertRaises(CheckError):
            check_lib.eval_pacing([], 0)


class TestEvalFirstFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PIL import Image
            cls.pil = Image
        except ImportError:
            cls.pil = None
        cls.tmp = tempfile.TemporaryDirectory()
        cls.busy = os.path.join(cls.tmp.name, "busy.png")
        cls.solid = os.path.join(cls.tmp.name, "solid.png")
        if cls.pil is not None:
            rng = random.Random(7)
            noise = bytes(rng.randrange(256)
                          for _ in range(720 * 1280))
            cls.pil.frombytes("L", (720, 1280), noise).save(cls.busy)
            cls.pil.new("L", (720, 1280), 40).save(cls.solid)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_busy_frame_with_caption_passes(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        ok, detail = check_lib.eval_first_frame(
            self.busy, 720, 1280, caption_text="ليه سرق ميراثي؟")
        self.assertTrue(ok, detail)
        self.assertIn("فارغ بنسبة 0%", detail)

    def test_busy_frame_without_caption_fails(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        ok, detail = check_lib.eval_first_frame(self.busy, 720, 1280)
        self.assertFalse(ok)
        self.assertIn("بلا كابشن", detail)

    def test_solid_frame_fails_even_with_caption(self):
        if self.pil is None:
            self.skipTest("PIL غائبة")
        ok, detail = check_lib.eval_first_frame(
            self.solid, 720, 1280, caption_text="ليه سرق ميراثي؟")
        self.assertFalse(ok)
        self.assertIn("فارغ", detail)

    def test_missing_image_raises(self):
        with self.assertRaises(CheckError):
            check_lib.eval_first_frame("/tmp/no-frame.png", 720, 1280)


# ------------------------------------------------------------------
# 6) فحص الصوت قبل النشر (lib.audio_profile)
# ------------------------------------------------------------------

class TestEvalAudioMetrics(unittest.TestCase):
    def test_all_good_passes(self):
        # عيار H4 ‏2026-12-06: هذه القيم المقاسة من سرد
        # «حكايات التراث» الإنتاجي الحقيقي (-17.73 LUFS، قمة
        # 0.05، ‏80.4 كلمة/دقيقة) كانت تفشل على المحاور
        # الثلاثة بالعتبات القديمة (-14 LUFS و130–185) رغم
        # اجتياز الملف بوابة السرد الحية وفحص الاستوديو 6/6 —
        # فالعيار الجديد يثبّت أن ملفًا سليمًا كهذا يمرّ.
        result = audio_profile.eval_audio_metrics(
            loudness_lufs=-17.73, true_peak_dbfs=0.05, wpm=80.4,
            clarity=0.95, internal_silences=[])
        self.assertTrue(result["ok"])
        self.assertTrue(all(c["ok"] is True
                            for c in result["checks"]))
        peak = [c for c in result["checks"]
                if c["name"] == "القمة الحقيقية"][0]
        self.assertEqual(peak.get("severity"), "warn")

    def test_loudness_off_fails(self):
        # عيار H4 ‏2026-12-06: ‏-20.0 صارت داخل -18 ±2 فتمرّ؛
        # خارج النطاق الجديد (-24.0) ما زال يفشل — العتبة
        # انتقلت لا ضعفت.
        result = audio_profile.eval_audio_metrics(
            loudness_lufs=-24.0, true_peak_dbfs=-3.5, wpm=90,
            clarity=0.95, internal_silences=[])
        self.assertFalse(result["ok"])
        check = [c for c in result["checks"]
                 if c["name"] == "الجهارة"][0]
        self.assertFalse(check["ok"])
        self.assertIn("-24.0", check["detail"])

    def test_true_peak_above_minus_3_3_warns_not_fails(self):
        # عيار H4 ‏2026-12-06: القمة فوق -3.3 تحذير فقط لا
        # فشل — تعليق العتبات في lib/audio_profile.py يقول
        # ذلك منذ البداية والكود الآن يطابقه؛ ملف التراث
        # بقمة 0.05 dBFS اجتاز بوابة السرد بـ0 عينات مقصوصة.
        result = audio_profile.eval_audio_metrics(
            loudness_lufs=-18.0, true_peak_dbfs=-2.0, wpm=90,
            clarity=0.95, internal_silences=[])
        self.assertTrue(result["ok"])
        check = [c for c in result["checks"]
                 if c["name"] == "القمة الحقيقية"][0]
        self.assertTrue(check["ok"])
        self.assertEqual(check.get("severity"), "warn")
        self.assertIn("-3.3", check["detail"])

    def test_wpm_out_of_range_fails(self):
        # عيار H4 ‏2026-12-06: النطاق الجديد 70–120؛ ‏200
        # سريع جدًا و60 بطيء جدًا — كلاهما يفشل.
        for wpm in (200, 60):
            result = audio_profile.eval_audio_metrics(
                loudness_lufs=-18.0, true_peak_dbfs=-3.5, wpm=wpm,
                clarity=0.95, internal_silences=[])
            self.assertFalse(result["ok"], "wpm=%s" % wpm)

    def test_clarity_below_0_88_fails(self):
        result = audio_profile.eval_audio_metrics(
            loudness_lufs=-18.0, true_peak_dbfs=-3.5, wpm=90,
            clarity=0.5, internal_silences=[])
        self.assertFalse(result["ok"])

    def test_internal_silence_fails(self):
        result = audio_profile.eval_audio_metrics(
            loudness_lufs=-18.0, true_peak_dbfs=-3.5, wpm=90,
            clarity=0.95, internal_silences=[(2.0, 2.3, 0.3)])
        self.assertFalse(result["ok"])
        check = [c for c in result["checks"]
                 if c["name"] == "مسح الانقطاع"][0]
        self.assertFalse(check["ok"])

    def test_unmeasured_values_are_none_not_failure(self):
        result = audio_profile.eval_audio_metrics(
            loudness_lufs=-18.0, true_peak_dbfs=-3.5, wpm=90,
            clarity=None, internal_silences=None)
        self.assertIsNone(result["ok"])
        checks = {c["name"]: c["ok"] for c in result["checks"]}
        self.assertIsNone(checks["الوضوح"])
        self.assertIsNone(checks["مسح الانقطاع"])

    def test_nothing_measured_is_none(self):
        result = audio_profile.eval_audio_metrics()
        self.assertIsNone(result["ok"])


@unittest.skipUnless(shutil.which("ffmpeg"),
                     "ffmpeg غائب — بيئة CI")
class TestCheckAudioPrepublish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.wav = os.path.join(cls.tmp.name, "tone.wav")
        # نغمة 440Hz ‏6ث بسعة 0.306 (قمة ≈ -10.3 dBFS، وجهارة
        # قريبة من -14 LUFS).
        rate = 48000
        frames = []
        for i in range(rate * 6):
            value = 0.306 * math.sin(2.0 * math.pi * 440.0 * i / rate)
            frames.append(struct.pack("<h",
                                      int(value * 32767)))
        with wave.open(cls.wav, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(b"".join(frames))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_measures_loudness_peak_and_wpm(self):
        # عيار H4 ‏2026-12-06: ‏9 كلمات في 6ث = 90/دقيقة داخل
        # النطاق الجديد 70–120 (150 القديمة خارجه).
        text = " ".join(["كلمة"] * 9)  # 9 كلمات في 6ث = 90/دقيقة
        result = audio_profile.check_audio_prepublish(
            self.wav, text=text,
            phrases=[{"start": 0.0, "end": 6.0}], clarity=0.95)
        self.assertIsNotNone(result["loudness_lufs"])
        self.assertLess(result["loudness_lufs"], -11.0)
        self.assertGreater(result["loudness_lufs"], -17.0)
        self.assertIsNotNone(result["true_peak_dbfs"])
        self.assertLessEqual(result["true_peak_dbfs"], -3.3)
        self.assertEqual(result["wpm"], 90.0)
        self.assertEqual(result["internal_silences"], [])
        checks = {c["name"]: c["ok"] for c in result["checks"]}
        self.assertTrue(checks["الوضوح"])
        self.assertTrue(checks["مسح الانقطاع"])
        self.assertTrue(checks["سرعة الكلام"])
        # الجهارة تتبع قيمتها المقاسة بعتبة -18 ±2 (عيار H4).
        expected_loud = abs(result["loudness_lufs"] + 18.0) <= 2.0
        self.assertEqual(checks["الجهارة"], expected_loud)

    def test_missing_audio_raises(self):
        with self.assertRaises(AudioProfileError):
            audio_profile.check_audio_prepublish("/tmp/no-audio.wav")


if __name__ == "__main__":
    unittest.main()
