#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات فحص bakeoff الذاتي (lib/bakeoff) — جولة Ibrahim (T8).

بلا شبكة حقيقية إطلاقًا: حكم وهمي محقون عبر `generate_fn`.
تغطي: الحكم الأعمى؛ بروتوكول العينة الصغير؛ قاعدة القرار؛
التصريح الصريح بعدم بلوغ الدلالة عند العينة الصغيرة؛
وبلا دلالة مزيّفة.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import bakeoff as bo
from lib import model_router as mr

NOW = 1750000000.0


class _SpyJudge:
    """حكم وهمي يسجّل المطالبات ويرد باختيار معلّب."""

    def __init__(self, reply="تعادل"):
        self.reply = reply
        self.calls = []

    def __call__(self, prompt, task, provider=None, state=None,
                 drivers=None, now=None, **kwargs):
        self.calls.append({"prompt": prompt, "task": task,
                           "provider": provider})
        if callable(self.reply):
            return self.reply(prompt)
        return self.reply


def _judge_prefers_with(prompt):
    """حكم يختار الناتج الحامل لعلامة WITH أينما كان."""
    section_a = prompt.split("الناتج أ:")[1].split("الناتج ب:")[0]
    return "الفائز: أ" if "WITH-LAYER" in section_a else "الفائز: ب"


def _judge_prefers_without(prompt):
    section_a = prompt.split("الناتج أ:")[1].split("الناتج ب:")[0]
    return "الفائز: ب" if "WITH-LAYER" in section_a else "الفائز: أ"


class TestBlindJudgement(unittest.TestCase):
    def test_judge_is_blind_and_called_once_per_pair(self):
        judge = _SpyJudge(_judge_prefers_with)
        result = bo.bakeoff("مهمة-اختبار", ["ناتج WITH-LAYER"],
                            ["ناتج NO-LAYER"], generate_fn=judge,
                            now=NOW)
        self.assertEqual(len(judge.calls), 1)
        self.assertEqual(judge.calls[0]["provider"], "nemotron")
        prompt = judge.calls[0]["prompt"]
        self.assertIn("الناتج أ:", prompt)
        self.assertIn("الناتج ب:", prompt)
        # التسميتان لا تكشفان أي طرف بطبقة التحقق.
        self.assertNotIn("الناتج أ: ناتج WITH-LAYER", prompt)
        self.assertNotIn("الناتج ب: ناتج WITH-LAYER", prompt)
        self.assertTrue(result["blind"])

    def test_with_layer_win_counted_despite_blind_order(self):
        judge = _SpyJudge(_judge_prefers_with)
        result = bo.bakeoff("مهمة-اختبار",
                            ["ناتج WITH-LAYER"] * 3,
                            ["ناتج NO-LAYER"] * 3,
                            generate_fn=judge, now=NOW)
        self.assertEqual(result["wins_with_layer"], 3)
        self.assertEqual(result["wins_without_layer"], 0)
        self.assertEqual(result["n"], 3)

    def test_callable_layers_are_run(self):
        judge = _SpyJudge(_judge_prefers_with)
        result = bo.bakeoff(
            "مهمة-اختبار",
            lambda task: "ناتج WITH-LAYER عن " + task,
            lambda task: "ناتج NO-LAYER عن " + task,
            generate_fn=judge, now=NOW)
        self.assertEqual(result["wins_with_layer"], 1)


class TestStatisticalHonesty(unittest.TestCase):
    def test_single_pair_never_significant(self):
        judge = _SpyJudge(_judge_prefers_with)
        result = bo.bakeoff("مهمة-اختبار", ["ناتج WITH-LAYER"],
                            ["ناتج NO-LAYER"], generate_fn=judge,
                            now=NOW)
        self.assertEqual(result["wins_with_layer"], 1)
        self.assertFalse(result["significant"])
        self.assertEqual(result["decision"], "لا دلالة إحصائية")
        self.assertIn("أصغر من أن تبلغ الدلالة",
                      result["significance_note"])
        self.assertAlmostEqual(result["p_value"], 1.0)

    def test_five_unanimous_wins_still_not_significant(self):
        judge = _SpyJudge(_judge_prefers_with)
        result = bo.bakeoff("مهمة-اختبار",
                            ["ناتج WITH-LAYER"] * 5,
                            ["ناتج NO-LAYER"] * 5,
                            generate_fn=judge, now=NOW)
        self.assertAlmostEqual(result["p_value"], 0.0625)
        self.assertFalse(result["significant"])
        self.assertEqual(result["decision"], "لا دلالة إحصائية")
        self.assertIn("أصغر من أن تبلغ الدلالة",
                      result["significance_note"])

    def test_six_unanimous_wins_reach_significance(self):
        judge = _SpyJudge(_judge_prefers_with)
        result = bo.bakeoff("مهمة-اختبار",
                            ["ناتج WITH-LAYER"] * 6,
                            ["ناتج NO-LAYER"] * 6,
                            generate_fn=judge, now=NOW)
        self.assertAlmostEqual(result["p_value"], 0.03125)
        self.assertTrue(result["significant"])
        self.assertEqual(result["decision"], "مع الطبقة")
        self.assertNotIn("أصغر من أن تبلغ الدلالة",
                         result["significance_note"])

    def test_six_unanimous_wins_against_layer(self):
        judge = _SpyJudge(_judge_prefers_without)
        result = bo.bakeoff("مهمة-اختبار",
                            ["ناتج WITH-LAYER"] * 6,
                            ["ناتج NO-LAYER"] * 6,
                            generate_fn=judge, now=NOW)
        self.assertTrue(result["significant"])
        self.assertEqual(result["decision"], "بدون الطبقة")

    def test_all_ties_are_not_significant(self):
        judge = _SpyJudge("تعادل")
        result = bo.bakeoff("مهمة-اختبار",
                            ["ناتج WITH-LAYER"] * 4,
                            ["ناتج NO-LAYER"] * 4,
                            generate_fn=judge, now=NOW)
        self.assertEqual(result["ties"], 4)
        self.assertFalse(result["significant"])
        self.assertEqual(result["decision"], "لا دلالة إحصائية")

    def test_unclear_judgement_counts_as_tie(self):
        judge = _SpyJudge("لا أستطيع التمييز بينهما.")
        result = bo.bakeoff("مهمة-اختبار", ["ناتج WITH-LAYER"],
                            ["ناتج NO-LAYER"], generate_fn=judge,
                            now=NOW)
        self.assertEqual(result["ties"], 1)
        self.assertEqual(result["verdicts"][0]["winner"], "تعادل")


class TestSignTest(unittest.TestCase):
    def test_p_values(self):
        self.assertAlmostEqual(bo.sign_test_p_value(6, 6), 0.03125)
        self.assertAlmostEqual(bo.sign_test_p_value(5, 5), 0.0625)
        self.assertAlmostEqual(bo.sign_test_p_value(0, 0), 1.0)
        self.assertAlmostEqual(bo.sign_test_p_value(3, 6), 1.0)


class TestValidation(unittest.TestCase):
    def test_unbalanced_sample_rejected(self):
        with self.assertRaises(ValueError):
            bo.bakeoff("مهمة", ["أ", "ب"], ["أ"],
                       generate_fn=_SpyJudge(), now=NOW)

    def test_empty_task_rejected(self):
        with self.assertRaises(ValueError):
            bo.bakeoff(" ", ["أ"], ["ب"],
                       generate_fn=_SpyJudge(), now=NOW)

    def test_unknown_judge_rejected(self):
        with self.assertRaises(ValueError):
            bo.bakeoff("مهمة", ["أ"], ["ب"],
                       judge_provider="غير-موجود",
                       generate_fn=_SpyJudge(), now=NOW)

    def test_quota_error_propagates(self):
        def failing(prompt, task, provider=None, **kwargs):
            raise mr.QuotaError(
                "أبلغ المزود بنفاد الحصة (429) — توقفت المهمة "
                "ولم يُجرَّب مزود آخر.")
        with self.assertRaises(mr.QuotaError):
            bo.bakeoff("مهمة", ["أ"], ["ب"], generate_fn=failing,
                       now=NOW)


if __name__ == "__main__":
    unittest.main()
