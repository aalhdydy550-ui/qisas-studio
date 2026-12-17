#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""السؤال المفتوح الخاص بالقصة في أول تعليق (2026-12-17).

بديل صيغة «اكتب 1 أو 2» المحذوفة نهائيًا بصفر إجابات:
أول تعليق (daily + schedule_watch) يحمل دائمًا سؤالًا
مفتوحًا — صريح صالح يُحترم، وبصيغة 1/2 أو بوابة يُستبدل،
وغائب يُولَّد من عنوان/عبرة/ملاحظة القصة فتختلف الصياغة
باختلاف القصة. العبرة أول سطر وموعد الجزء/دعوة القصة
محفوظان، وبلا بوابة متابعة وبلا طلب تعليق بكلمة.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import caption_check, daily, schedule_watch


def _question_line(text):
    """سطر السؤال في أول تعليق: الثاني (بعد العبرة)."""
    lines = text.splitlines()
    assert len(lines) >= 3, text
    return lines[1]


class TestDailyOpenQuestion(unittest.TestCase):
    def test_absent_question_generated_from_story(self):
        text = daily.build_first_comment(
            "العنزة المباركة", "الصبر يحوّل الأرض البور إلى جنة.",
            "", 2, note="قصة صبر وابتلاء — تحتاج جزأين")
        self.assertEqual(
            text.splitlines()[0],
            "«الصبر يحوّل الأرض البور إلى جنة.»")
        question = _question_line(text)
        self.assertTrue(question.endswith("؟"), question)
        self.assertIn("العنزة المباركة", question)
        self.assertIn("الجزء الثاني بكرة 8:30 مساءً", text)
        self.assertNotIn("اكتب 1 أو 2", text)

    def test_absent_question_final_part_invite_preserved(self):
        text = daily.build_first_comment(
            "قصة الميزان", "الحق لا يموت.", "", 1,
            note="رجل اتظلم وراح للقاضي — منشور واحد")
        self.assertTrue(_question_line(text).endswith("؟"))
        self.assertIn("ابعتها في رسائل الصفحة", text)
        self.assertNotIn("الجزء الثاني", text)

    def test_explicit_valid_question_respected(self):
        text = daily.build_first_comment(
            "العنزة", "عبرة.", "لو كنت مكانه، كنت عملت إيه؟", 2)
        self.assertEqual(_question_line(text),
                         "لو كنت مكانه، كنت عملت إيه؟")

    def test_explicit_question_with_real_number_respected(self):
        # عدد حقيقي في السؤال ليس صيغة ثنائية.
        text = daily.build_first_comment(
            "قصة", "عبرة.", "لو معاك 100 جنيه تعمل إيه؟", 1)
        self.assertEqual(_question_line(text),
                         "لو معاك 100 جنيه تعمل إيه؟")

    def test_binary_formula_replaced(self):
        for bad in ("اكتب 1 أو 2: 1 = الصبر، 2 = الاستسلام",
                    "1 ولا 2؟",
                    "١ أو ٢؟",
                    "واحد ولا اتنين؟",
                    "اكتب رقمك في التعليقات"):
            text = daily.build_first_comment(
                "العنزة المباركة", "الصبر مفتاح الفرج.", bad, 2)
            question = _question_line(text)
            self.assertNotIn("اكتب 1", text, bad)
            self.assertNotIn("1 ولا 2", text, bad)
            self.assertNotIn("١ أو ٢", text, bad)
            self.assertTrue(question.endswith("؟"), (bad, question))
            self.assertIn("العنزة المباركة", question, bad)

    def test_gated_question_replaced(self):
        for bad in ("اكتب كلمة تم عشان يوصلك الجزء الثاني؟",
                    "اعمل متابعة عشان تعرف النهاية؟"):
            text = daily.build_first_comment(
                "قصة الميزان", "الحق لا يموت.", bad, 2,
                note="ظلم وقاضٍ")
            self.assertNotIn("اكتب كلمة", text, bad)
            self.assertNotIn("اعمل متابعة", text, bad)
            self.assertTrue(
                _question_line(text).endswith("؟"), bad)

    def test_two_stories_get_different_questions(self):
        first = daily.build_first_comment(
            "العنزة المباركة", "الصبر يحوّل الأرض البور إلى جنة.",
            "", 2, note="صبر وابتلاء")
        second = daily.build_first_comment(
            "المرأة والميزان", "الحق لا يموت.", "", 1,
            note="امرأة اتظلمت وراحت للقاضي")
        self.assertNotEqual(_question_line(first),
                            _question_line(second))
        self.assertIn("العنزة المباركة", _question_line(first))
        self.assertIn("المرأة والميزان", _question_line(second))

    def test_same_theme_different_titles_differ(self):
        first = daily.resolve_open_question(
            title="صبر أيوب", moral="الصبر مفتاح الفرج.")
        second = daily.resolve_open_question(
            title="صبر الأم", moral="الصبر مفتاح الفرج.")
        self.assertNotEqual(first, second)


class TestScheduleWatchOpenQuestion(unittest.TestCase):
    def test_absent_question_generated_moral_first(self):
        text = schedule_watch.build_first_comment({
            "title": "المرأة والميزان",
            "moral": "الظلم مهما طال ليله، الحق بيظهر.",
            "note": "امرأة اتظلمت وراحت للقاضي"})
        lines = text.splitlines()
        self.assertEqual(
            lines[0], "«الظلم مهما طال ليله، الحق بيظهر.»")
        self.assertTrue(lines[1].endswith("؟"), lines[1])
        self.assertIn("المرأة والميزان", lines[1])
        self.assertIn(
            caption_check.approved_invite(
                caption_check.DEFAULT_NEXT_PART_TIME), text)

    def test_absent_question_moral_only_still_asks(self):
        text = schedule_watch.build_first_comment(
            {"moral": "الظلم مهما طال ليله، الحق بيظهر."})
        self.assertTrue(_question_line(text).endswith("؟"))
        self.assertNotIn("اكتب 1 أو 2", text)

    def test_explicit_valid_question_respected(self):
        text = schedule_watch.build_first_comment({
            "moral": "عبرة.",
            "question": "لو كنت مكانه، كنت عملت إيه؟"})
        self.assertEqual(_question_line(text),
                         "لو كنت مكانه، كنت عملت إيه؟")

    def test_binary_formula_replaced(self):
        text = schedule_watch.build_first_comment({
            "title": "العنزة المباركة",
            "moral": "الصبر مفتاح الفرج.",
            "question": "اكتب 1 أو 2: 1 = أ، 2 = ب"})
        self.assertNotIn("اكتب 1 أو 2", text)
        question = _question_line(text)
        self.assertTrue(question.endswith("؟"), question)
        self.assertIn("العنزة المباركة", question)

    def test_two_stories_get_different_questions(self):
        first = schedule_watch.build_first_comment({
            "title": "العنزة المباركة",
            "moral": "الصبر يحوّل الأرض البور إلى جنة."})
        second = schedule_watch.build_first_comment({
            "title": "المرأة والميزان",
            "moral": "الظلم مهما طال ليله، الحق بيظهر."})
        self.assertNotEqual(_question_line(first),
                            _question_line(second))

    def test_generated_comment_passes_caption_check(self):
        text = schedule_watch.build_first_comment({
            "title": "العنزة المباركة",
            "moral": "الصبر يحوّل الأرض البور إلى جنة.",
            "note": "صبر وابتلاء — تحتاج جزأين"})
        for sentence in caption_check.split_sentences(text):
            self.assertIsNone(
                caption_check.sentence_issue(sentence),
                "جملة مرفوضة: %s" % sentence)


class TestDailyPlanOpenQuestion(unittest.TestCase):
    def _plan(self, tmp, question=""):
        queue = os.path.join(tmp, "queue.md")
        with open(queue, "w", encoding="utf-8") as f:
            f.write("# طابور\n\n## في الانتظار\n\n"
                    "1. **المرأة والميزان** — امرأة اتظلمت "
                    "وراحت للقاضي — تحتاج جزأين\n")
        cfg = {"paths": {"queue_file": queue, "videos_dir": tmp},
               "publish": {"page_id": "1"},
               "veo": {"balance_units": 0}}
        return daily.plan_daily(cfg, "evening",
                                moral="الحق لا يموت.",
                                question=question)

    def test_plan_passes_story_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = self._plan(tmp)
        self.assertTrue(plan["open_question"].endswith("؟"))
        self.assertIn("المرأة والميزان", plan["open_question"])
        self.assertIn(plan["open_question"], plan["first_comment"])
        self.assertEqual(plan["first_comment"].splitlines()[0],
                         "«الحق لا يموت.»")
        self.assertIn("الجزء الثاني بكرة 8:30 مساءً",
                      plan["first_comment"])
        self.assertNotIn("اكتب 1 أو 2", plan["first_comment"])

    def test_plan_binary_question_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = self._plan(tmp, question="اكتب 1 أو 2؟")
        self.assertNotIn("اكتب 1 أو 2", plan["first_comment"])
        self.assertTrue(plan["open_question"].endswith("؟"))
        self.assertIn(plan["open_question"], plan["first_comment"])


if __name__ == "__main__":
    unittest.main()
