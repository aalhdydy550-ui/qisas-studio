#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة السكربت قبل الإنتاج (2026-12-17).

الدليل: احتفاظ فيسبوك انهار إلى متوسط 7.22% في 16 ديسمبر
رغم هوكات نحو ثانيتين، لأن الخلفية «يُحكى…» بدأت عند
2.485 و4.279 و2.436 ثانية. البوابة صلبة في `check_script`
قبل التسجيل/التجميع: هوك ≤7 كلمات، جملة/مقطع ثانٍ ضربة
ملموسة (رقم/اسم/مكان أو سؤال جديد)، ولا تمهيد/خلفية/
تعريف شخصية قبل الثانية 10 — مقاسًا من timed_phrases، أو
مقدّرًا من narration_wpm، أو بقاعدة أول 3 جمل المحافظة
المعلنة غير المقاسة زمنيًا.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import hook_gate as hg
from lib import script_check


def base_script():
    """سكريبت سليم: هوك عبارتين (4 كلمات + ضربة برقم) وجملة
    ثانية ضربة — فيكستشر هذا الملف وحده."""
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


def with_sentences(second=None, third=None):
    """السكريبت الأساسي مع استبدال الجملة الثانية/الثالثة."""
    script = base_script()
    sentences = [
        "ليه أخي وقّعني على ورقة تنازل عن الميراث وأنا مش عارفة؟",
        second or "صبرت ثلاث سنين والناس كلها شايفة وساكتة — "
                  "مين كان يقدر يساعدني؟",
        third or "وفي يوم لقيت الورقة الأصلية في درج قديم — "
                 "تفتكروا إيه اللي لقيته فيها؟",
        "الورقة أثبتت إن التوقيع مزوّر — فجأة انكشف السر كله، "
        "تفتكروا إيه اللي حصل بعدها؟",
        "رجّع أخي كل حاجة واعتذر قدام العيلة كلها — هل كان "
        "الندم حقيقيًا؟",
        "العبرة: الظلم مهما طال ليله، الحق بيظهر في الآخر.",
    ]
    script["text"] = " ".join(sentences)
    return script


def gate_check(result):
    for check in result["checks"]:
        if check["name"] == "بوابة السكربت قبل الإنتاج":
            return check
    raise AssertionError("فحص البوابة غائب")


def issue_ids(result):
    return [i["id"] for i in result["issues"]]


class TestPreambleDetection(unittest.TestCase):
    def test_background_forms(self):
        for text in (
                "يُحكى إن نورة كانت تعيش في قرية بعيدة.",
                "يحكى أن أمًّا فقدت بصر ابنها.",
                "كان سالم يعمل حارسًا على الباب.",
                "كان فلان يعمل في السوق.",
                "كانت نورة تعمل في المستشفى منذ سنين.",
                "نورة كانت تعيش في قرية بعيدة.",
                "عمر بن الخطاب كان بيتفقد الناس.",
                "اسمه سالم وكان فلاحًا معروفًا.",
                "عمرها عشرين سنة وتعيش وحدها.",
                "نورة فتاة في العشرين من عمرها.",
                "في قرية بعيدة عاشت نورة مع أمها.",
                "سالم كان فلاحًا معروفًا في القرية."):
            self.assertTrue(hg.is_preamble(text), text)
            self.assertFalse(hg.is_second_beat(text), text)

    def test_ordinary_event_verbs_not_rejected(self):
        for text in (
                "كانت نورة تجري نحو الباب.",
                "كان الباب يخبط بقوة.",
                "نورة فتحت الباب وصرخت.",
                "كان سالم يمشي في السوق لما سمع الصوت.",
                "لما وصل كان يعرف إن الباب مقفول."):
            self.assertFalse(hg.is_preamble(text), text)

    def test_second_beat_concrete_forms(self):
        for text in (
                "شال 3 شكاير دقيق.",
                "بعد عشر سنين انكشف السر.",
                "نورة فتحت باب المستشفى وجرت.",
                "وصلت مكة قبل الفجر.",
                "مين كان يقدر يساعدها؟",
                "ليه سكت الجميع عنه"):
            self.assertTrue(hg.is_second_beat(text), text)
        for text in (
                "أمه بس اللي فضلت واقفة.",
                "فتحت الباب وجرت بسرعة.",
                "كان سالم يعمل في السوق."):
            self.assertFalse(hg.is_second_beat(text), text)


class TestScriptGateTextual(unittest.TestCase):
    def test_valid_script_passes_unmeasured_labelled(self):
        result = script_check.check_script(base_script())
        self.assertTrue(result["ok"], result["issues"])
        gate = result["script_gate"]
        self.assertTrue(gate["passed"])
        self.assertEqual(gate["mode"], "unmeasured_first3")
        self.assertEqual(gate["hook_words"], 4)
        self.assertIn("ثلاث", gate["second_beat_text"])
        # بلا قياس: لا زمن مُدّعى للجملة الثانية.
        self.assertIsNone(gate["second_beat_start_s"])
        self.assertIsNone(gate["first_preamble"])
        self.assertTrue(gate_check(result)["ok"])
        report = script_check.format_report(result)
        self.assertIn("بوابة السكربت قبل الإنتاج", report)
        self.assertIn("غير مقاسة زمنيًا", report)
        json.dumps(result, ensure_ascii=False)

    def test_hook_clause_over_7_words_fails_hard(self):
        script = base_script()
        script["hook"] = ("ليه أخي سرق ميراثي ووقّعني على ورقة "
                          "تنازل وأنا نايمة؟")
        result = script_check.check_script(script)
        self.assertFalse(result["ok"])
        self.assertFalse(result["script_gate"]["passed"])
        self.assertGreater(result["script_gate"]["hook_words"], 7)
        self.assertIn("SC-GATE-001", issue_ids(result))
        self.assertFalse(gate_check(result)["ok"])

    def test_second_sentence_background_fails(self):
        result = script_check.check_script(with_sentences(
            second="يُحكى إن نورة كانت تعيش في قرية بعيدة."))
        self.assertFalse(result["ok"])
        gate = result["script_gate"]
        self.assertFalse(gate["passed"])
        self.assertIn("يُحكى", gate["first_preamble_text"])
        self.assertIsNone(gate["first_preamble_start_s"])
        self.assertIn("SC-GATE-002", issue_ids(result))
        self.assertIn("SC-GATE-003", issue_ids(result))
        self.assertIn("يُحكى", script_check.format_report(result))

    def test_early_definition_third_sentence_fails_unmeasured(self):
        result = script_check.check_script(with_sentences(
            third="سالم كان فلاحًا معروفًا في القرية."))
        self.assertFalse(result["ok"])
        self.assertIn("SC-GATE-003", issue_ids(result))
        self.assertNotIn("SC-GATE-002", issue_ids(result))

    def test_second_sentence_plain_event_without_detail_fails(self):
        result = script_check.check_script(with_sentences(
            second="فتحت الباب وجرت بسرعة."))
        self.assertFalse(result["ok"])
        self.assertIn("SC-GATE-002", issue_ids(result))
        self.assertNotIn("SC-GATE-003", issue_ids(result))

    def test_second_sentence_name_place_event_passes(self):
        result = script_check.check_script(with_sentences(
            second="نورة فتحت باب المستشفى وجرت بسرعة."))
        self.assertTrue(result["script_gate"]["passed"],
                        result["script_gate"]["failures"])
        self.assertTrue(result["ok"], result["issues"])


class TestScriptGateTimed(unittest.TestCase):
    def _timed(self, preamble_start):
        return [
            {"start": 0.0, "end": 1.9,
             "text": "حطوه في التابوت وهو حي!"},
            {"start": 2.0, "end": 2.4,
             "text": "12 واحد من أهله سابوه."},
            {"start": preamble_start, "end": preamble_start + 3.0,
             "text": "يُحكى إن راجل ثري مات فجأة."},
            {"start": 20.0, "end": 50.0,
             "text": "مين كان يقدر يساعده؟"},
        ]

    def test_measured_preamble_at_2_485_fails_with_time(self):
        result = script_check.check_script(
            base_script(), timed_phrases=self._timed(2.485))
        gate = result["script_gate"]
        self.assertEqual(gate["mode"], "measured")
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["first_preamble_start_s"], 2.485)
        self.assertEqual(gate["second_beat_start_s"], 2.0)
        self.assertIn("SC-GATE-003", issue_ids(result))
        self.assertIn("2.485", script_check.format_report(result))

    def test_measured_preamble_after_10_passes(self):
        result = script_check.check_script(
            base_script(), timed_phrases=self._timed(11.0))
        gate = result["script_gate"]
        self.assertTrue(gate["passed"], gate["failures"])
        self.assertIsNone(gate["first_preamble"])

    def test_measured_background_definition_at_4_279_fails(self):
        phrases = self._timed(4.279)
        phrases[2]["text"] = "كان سالم يعمل حارسًا على الباب."
        result = script_check.check_script(
            base_script(), timed_phrases=phrases)
        self.assertFalse(result["script_gate"]["passed"])
        self.assertEqual(
            result["script_gate"]["first_preamble_start_s"], 4.279)

    def test_timed_phrases_without_text_stay_unmeasured(self):
        result = script_check.check_script(
            base_script(),
            timed_phrases=[{"start": 0.0, "end": 25.0},
                           {"start": 25.0, "end": 50.0}])
        self.assertEqual(result["script_gate"]["mode"],
                         "unmeasured_first3")
        self.assertTrue(result["ok"], result["issues"])


class TestScriptGateWpmEstimate(unittest.TestCase):
    def test_wpm_estimate_labels_and_window(self):
        # جملة أولى 10 كلمات + ثانية 11 كلمة: عند 150 كلمة/دقيقة
        # تبدأ الثالثة (الخلفية) ~8.4ث مقدّرة فتفشل؛ وعند 60
        # تبدأ ~21ث مقدّرة فتجتاز نافذة الخلفية.
        script = with_sentences(
            third="سالم كان فلاحًا معروفًا في القرية.")
        fast = script_check.check_script(script, narration_wpm=150)
        gate = fast["script_gate"]
        self.assertEqual(gate["mode"], "estimated_wpm")
        self.assertFalse(gate["passed"])
        self.assertIsNotNone(gate["first_preamble_start_s"])
        self.assertLess(gate["first_preamble_start_s"], 10.0)
        self.assertEqual(gate["first_preamble"]["timing"],
                         "estimated_wpm")
        report = script_check.format_report(fast)
        self.assertIn("مقدّر من narration_wpm", report)
        self.assertIn("تقدير لا قياس صوتي", report)

        slow = script_check.check_script(script, narration_wpm=60)
        gate = slow["script_gate"]
        self.assertTrue(gate["passed"], gate["failures"])
        self.assertIsNone(gate["first_preamble"])
        self.assertIsNotNone(gate["second_beat_start_s"])


class TestMeasuredGateUnchanged(unittest.TestCase):
    def test_evaluate_still_uses_expanded_detection(self):
        segs = [
            {"text": "سمع عيال بيعيطوا جوع!", "start": 0.0,
             "end": 1.9},
            {"text": "شال 3 شكاير دقيق", "start": 2.1, "end": 4.5},
            {"text": "كان سالم يعمل حارسًا", "start": 4.279,
             "end": 7.0},
        ]
        report = hg.evaluate(segs)
        self.assertFalse(report["passed"])
        self.assertEqual(report["first_preamble_start_s"], 4.279)

    def test_evaluate_event_verb_not_preamble(self):
        segs = [
            {"text": "دفنوه وهو حي!", "start": 0.0, "end": 1.5},
            {"text": "12 واحد سابوه", "start": 2.0, "end": 4.0},
            {"text": "كان الباب يخبط بقوة", "start": 4.2,
             "end": 6.0},
        ]
        self.assertTrue(hg.evaluate(segs)["passed"])


if __name__ == "__main__":
    unittest.main()
