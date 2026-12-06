#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مُقيّم المقاطع قبل القص (lib.clip_evaluator).

تعمل بـ `env -u PYTHONNOUSERSITE python3 -m unittest
tests.test_clip_evaluator` من مجلد studio. حتمية بلا شبكة
وبلا عشوائية وبلا اعتماد على زمن — عبارات موقوتة ثابتة فقط.
"""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import clip_evaluator
from lib import scene_shorts
from lib import shorts_cut
from lib.dna import score_hook as real_score_hook

# مقطع قوي 0–90ث: سؤال صادم + ظلم، انقلاب في الوسط، عبرة.
STRONG_PHRASES = [
    {"start": 1.0, "end": 5.0, "text": "لماذا خان الرجل صديقه؟"},
    {"start": 10.0, "end": 15.0, "text": "ظلم أخاه وسرق ماله في ليلة مظلمة."},
    {"start": 40.0, "end": 45.0, "text": "فجأة انكشف السر أمام الجميع."},
    {"start": 70.0, "end": 75.0, "text": "تعلم الرجل الدرس وعرف العبرة."},
]
STRONG = {"start": 0.0, "end": 90.0}

# مقطع ضعيف 100–190ث: سرد عادي بلا سؤال ولا انقلاب ولا عبرة.
PLAIN_PHRASES = [
    {"start": 101.0, "end": 105.0, "text": "كان الرجل يعمل في الحقل كل يوم."},
    {"start": 130.0, "end": 135.0, "text": "يعود إلى بيته في المساء."},
    {"start": 160.0, "end": 165.0, "text": "يجلس مع أولاده ويأكلون معا."},
]
PLAIN = {"start": 100.0, "end": 190.0}

ALL_PHRASES = STRONG_PHRASES + PLAIN_PHRASES


class TestHookDimension(unittest.TestCase):
    def test_strong_hook_beats_plain(self):
        strong = clip_evaluator.evaluate_clip(STRONG, ALL_PHRASES)
        plain = clip_evaluator.evaluate_clip(PLAIN, ALL_PHRASES)
        self.assertGreater(strong["dimensions"]["hook"],
                           plain["dimensions"]["hook"])
        self.assertAlmostEqual(strong["dimensions"]["hook"], 0.6)
        self.assertAlmostEqual(plain["dimensions"]["hook"], 0.2)

    def test_hook_calls_dna_score_hook_with_full_text(self):
        calls = []

        def spy(hook, story_text=None):
            calls.append((hook, story_text))
            return real_score_hook(hook, story_text=story_text)

        with mock.patch("lib.clip_evaluator.score_hook",
                        side_effect=spy):
            clip_evaluator.evaluate_clip(STRONG, ALL_PHRASES)
        self.assertEqual(len(calls), 1)
        opening, story_text = calls[0]
        self.assertEqual(opening, "لماذا خان الرجل صديقه؟")
        self.assertEqual(story_text, " ".join(
            p["text"] for p in STRONG_PHRASES))

    def test_no_phrases_hook_is_zero_not_error(self):
        entry = clip_evaluator.evaluate_clip(STRONG)
        self.assertEqual(entry["dimensions"]["hook"], 0.0)


class TestSelfContainedDimension(unittest.TestCase):
    def test_setup_plus_resolution_is_full(self):
        entry = clip_evaluator.evaluate_clip(STRONG, ALL_PHRASES)
        self.assertEqual(entry["dimensions"]["self_contained"], 1.0)

    def test_setup_only_is_half(self):
        phrases = [
            {"start": 1.0, "end": 5.0,
             "text": "لماذا ترك الرجل بيته؟"},
            {"start": 40.0, "end": 45.0,
             "text": "مشى في الطريق الطويل حتى المساء."},
            {"start": 70.0, "end": 75.0,
             "text": "وصل إلى قرية بعيدة ونام."},
        ]
        entry = clip_evaluator.evaluate_clip(STRONG, phrases)
        self.assertEqual(entry["dimensions"]["self_contained"], 0.5)

    def test_resolution_only_is_half(self):
        phrases = [
            {"start": 1.0, "end": 5.0,
             "text": "كان الرجل يعمل في الحقل كل يوم."},
            {"start": 30.0, "end": 35.0,
             "text": "يعود إلى بيته في المساء."},
            {"start": 70.0, "end": 75.0,
             "text": "تعلم الرجل الدرس وعرف العبرة."},
        ]
        entry = clip_evaluator.evaluate_clip(STRONG, phrases)
        self.assertEqual(entry["dimensions"]["self_contained"], 0.5)

    def test_dangling_reference_zeroes_dimension(self):
        phrases = STRONG_PHRASES + [
            {"start": 80.0, "end": 85.0,
             "text": "زي ما قلنا في الجزء اللي فات."},
        ]
        entry = clip_evaluator.evaluate_clip(STRONG, phrases)
        self.assertEqual(entry["dimensions"]["self_contained"], 0.0)

    def test_neither_setup_nor_resolution_is_zero(self):
        entry = clip_evaluator.evaluate_clip(PLAIN, ALL_PHRASES)
        self.assertEqual(entry["dimensions"]["self_contained"], 0.0)

    def test_no_phrases_is_zero(self):
        entry = clip_evaluator.evaluate_clip(STRONG)
        self.assertEqual(entry["dimensions"]["self_contained"], 0.0)


class TestValuePeakDimension(unittest.TestCase):
    def test_peak_in_middle_is_full(self):
        entry = clip_evaluator.evaluate_clip(STRONG, ALL_PHRASES)
        self.assertEqual(entry["dimensions"]["value_peak"], 1.0)

    def test_peak_only_in_first_fifth_is_quarter(self):
        phrases = [
            {"start": 1.0, "end": 5.0,
             "text": "فجأة انكشف السر أمام الجميع."},
            {"start": 40.0, "end": 45.0,
             "text": "كان الرجل يعمل في الحقل كل يوم."},
            {"start": 70.0, "end": 75.0,
             "text": "يعود إلى بيته في المساء."},
        ]
        entry = clip_evaluator.evaluate_clip(STRONG, phrases)
        self.assertEqual(entry["dimensions"]["value_peak"], 0.25)

    def test_peak_only_in_last_tenth_is_half(self):
        phrases = [
            {"start": 1.0, "end": 5.0,
             "text": "كان الرجل يعمل في الحقل كل يوم."},
            {"start": 40.0, "end": 45.0,
             "text": "يعود إلى بيته في المساء."},
            {"start": 85.0, "end": 89.0,
             "text": "تعلم الرجل الدرس وعرف العبرة."},
        ]
        entry = clip_evaluator.evaluate_clip(STRONG, phrases)
        self.assertEqual(entry["dimensions"]["value_peak"], 0.5)

    def test_no_twist_or_payoff_is_zero(self):
        entry = clip_evaluator.evaluate_clip(PLAIN, ALL_PHRASES)
        self.assertEqual(entry["dimensions"]["value_peak"], 0.0)

    def test_no_phrases_is_zero(self):
        entry = clip_evaluator.evaluate_clip(STRONG)
        self.assertEqual(entry["dimensions"]["value_peak"], 0.0)


class TestWeightedScore(unittest.TestCase):
    def test_strong_clip_weighted_sum(self):
        entry = clip_evaluator.evaluate_clip(STRONG, ALL_PHRASES)
        # 0.40×0.6 + 0.30×1.0 + 0.30×1.0 = 0.84
        self.assertAlmostEqual(entry["score"], 0.84)
        self.assertEqual(entry["duration"], 90.0)

    def test_plain_clip_weighted_sum(self):
        entry = clip_evaluator.evaluate_clip(PLAIN, ALL_PHRASES)
        # 0.40×0.2 + 0.30×0.0 + 0.30×0.0 = 0.08
        self.assertAlmostEqual(entry["score"], 0.08)

    def test_reason_lists_all_three_dimensions(self):
        entry = clip_evaluator.evaluate_clip(STRONG, ALL_PHRASES)
        self.assertIn("هوك 0.60", entry["reason"])
        self.assertIn("اكتفاء ذاتي 1.00", entry["reason"])
        self.assertIn("ذروة قيمة 1.00", entry["reason"])

    def test_weights_are_fixed_contract(self):
        self.assertEqual((clip_evaluator.W_HOOK,
                          clip_evaluator.W_SELF_CONTAINED,
                          clip_evaluator.W_VALUE_PEAK),
                         (0.40, 0.30, 0.30))
        self.assertEqual((clip_evaluator.CLIP_MIN_SECONDS,
                          clip_evaluator.CLIP_MAX_SECONDS),
                         (shorts_cut.SHORT_MIN_SECONDS,
                          shorts_cut.SHORT_MAX_SECONDS))


class TestRankingAndDeterminism(unittest.TestCase):
    def test_strong_ranks_first(self):
        ranked = clip_evaluator.evaluate_candidates(
            [PLAIN, STRONG], ALL_PHRASES)
        self.assertEqual([r["rank"] for r in ranked], [1, 2])
        self.assertEqual(ranked[0]["start"], 0.0)
        self.assertEqual(ranked[1]["start"], 100.0)

    def test_tie_breaks_by_earlier_start(self):
        ranked = clip_evaluator.evaluate_candidates(
            [{"start": 100.0, "end": 190.0},
             {"start": 0.0, "end": 90.0}])
        self.assertEqual(ranked[0]["start"], 0.0)
        self.assertEqual(ranked[0]["score"], ranked[1]["score"])

    def test_deterministic_same_inputs(self):
        first = clip_evaluator.evaluate_candidates(
            [STRONG, PLAIN], ALL_PHRASES)
        second = clip_evaluator.evaluate_candidates(
            [STRONG, PLAIN], ALL_PHRASES)
        self.assertEqual(first, second)

    def test_empty_candidates_is_empty(self):
        self.assertEqual(clip_evaluator.evaluate_candidates([]), [])
        self.assertEqual(clip_evaluator.evaluate_candidates(None), [])

    def test_no_phrases_scores_zero_without_error(self):
        ranked = clip_evaluator.evaluate_candidates([STRONG, PLAIN])
        self.assertEqual([r["score"] for r in ranked], [0.0, 0.0])
        self.assertIn("بلا عبارات", ranked[0]["reason"])

    def test_attached_phrases_win_over_global(self):
        candidate = dict(STRONG, phrases=STRONG_PHRASES)
        entry = clip_evaluator.evaluate_clip(candidate, PLAIN_PHRASES)
        self.assertAlmostEqual(entry["score"], 0.84)


class TestDurationBounds(unittest.TestCase):
    def test_below_min_raises_arabic_error(self):
        with self.assertRaises(clip_evaluator.ClipEvaluatorError) as ctx:
            clip_evaluator.evaluate_clip({"start": 0.0, "end": 59.0})
        self.assertIn("60–100", str(ctx.exception))

    def test_above_max_raises_arabic_error(self):
        with self.assertRaises(clip_evaluator.ClipEvaluatorError):
            clip_evaluator.evaluate_clip({"start": 0.0, "end": 101.0})

    def test_exact_bounds_are_accepted(self):
        self.assertEqual(
            clip_evaluator.evaluate_clip(
                {"start": 0.0, "end": 60.0})["duration"], 60.0)
        self.assertEqual(
            clip_evaluator.evaluate_clip(
                {"start": 0.0, "end": 100.0})["duration"], 100.0)

    def test_end_before_start_raises(self):
        with self.assertRaises(clip_evaluator.ClipEvaluatorError):
            clip_evaluator.evaluate_clip({"start": 50.0, "end": 40.0})

    def test_missing_start_raises(self):
        with self.assertRaises(clip_evaluator.ClipEvaluatorError):
            clip_evaluator.evaluate_clip({"end": 90.0})


class TestAdaptersEquivalence(unittest.TestCase):
    def test_evaluate_windows_baseline_matches_score_window(self):
        segments = [(0.0, 70.0), (72.0, 142.0), (144.0, 210.0)]
        windows = shorts_cut.candidate_windows(segments)
        self.assertEqual(len(windows), 3)
        ranked = clip_evaluator.evaluate_windows(windows, segments,
                                                 ALL_PHRASES)
        self.assertEqual(len(ranked), 3)
        for entry, window in zip(
                sorted(ranked, key=lambda r: r["start"]), windows):
            baseline, _reason = shorts_cut.score_window(
                window, segments, ALL_PHRASES)
            self.assertEqual(entry["baseline_score"], baseline)

    def test_evaluate_windows_uses_candidate_windows_shape(self):
        segments = [(0.0, 70.0), (72.0, 142.0)]
        windows = shorts_cut.candidate_windows(segments)
        ranked = clip_evaluator.evaluate_windows(windows, segments)
        self.assertEqual([(r["start"], r["end"]) for r in ranked],
                         [(0.0, 70.0), (72.0, 142.0)])

    def test_evaluate_parts_baseline_matches_score_part(self):
        scenes = [{"start": s * 30.0, "end": (s + 1) * 30.0,
                   "title": "مشهد %d" % (s + 1)} for s in range(6)]
        plan = scene_shorts.plan_parts(scenes, 180.0, ALL_PHRASES)
        ranked = clip_evaluator.evaluate_parts(plan, ALL_PHRASES)
        self.assertEqual(len(ranked), 2)
        for entry, part in zip(
                sorted(ranked, key=lambda r: r["start"]),
                plan["parts"]):
            baseline, _reason = scene_shorts.score_part(
                part, ALL_PHRASES)
            self.assertEqual(entry["baseline_score"], baseline)

    def test_evaluate_parts_skips_incomplete_parts(self):
        scenes = [{"start": 0.0, "end": 30.0},
                  {"start": 30.0, "end": 50.0}]
        plan = scene_shorts.plan_parts(scenes, 50.0)
        self.assertEqual(plan["parts"][0]["status"], "غير مكتمل")
        self.assertEqual(clip_evaluator.evaluate_parts(plan), [])

    def test_evaluate_parts_accepts_plain_list(self):
        parts = [{"start": 0.0, "end": 90.0},
                 {"start": 90.0, "end": 180.0}]
        ranked = clip_evaluator.evaluate_parts(parts, ALL_PHRASES)
        self.assertEqual(len(ranked), 2)


class TestReportAndJson(unittest.TestCase):
    def test_format_report_lists_rank_and_dimensions(self):
        ranked = clip_evaluator.evaluate_candidates(
            [STRONG, PLAIN], ALL_PHRASES)
        report = clip_evaluator.format_report(ranked, "long.mp4")
        self.assertIn("عدد المرشحات: 2", report)
        self.assertIn("1) 0.0–90.0 ث (90.0 ث) — درجة 0.84", report)
        self.assertIn("هوك 0.60، اكتفاء ذاتي 1.00، ذروة قيمة 1.00",
                      report)
        self.assertIn("المصدر: long.mp4", report)

    def test_format_report_shows_baseline_when_present(self):
        segments = [(0.0, 70.0), (72.0, 142.0)]
        windows = shorts_cut.candidate_windows(segments)
        ranked = clip_evaluator.evaluate_windows(windows, segments)
        self.assertIn("الدرجة القديمة",
                      clip_evaluator.format_report(ranked))

    def test_format_report_empty(self):
        report = clip_evaluator.format_report([])
        self.assertIn("لا مرشحات", report)

    def test_to_json_round_trips_unified_contract(self):
        ranked = clip_evaluator.evaluate_candidates(
            [STRONG, PLAIN], ALL_PHRASES)
        data = json.loads(clip_evaluator.to_json(ranked))
        self.assertEqual(len(data), 2)
        self.assertEqual(list(data[0].keys()),
                         ["start", "end", "duration", "score",
                          "dimensions", "reason", "baseline_score",
                          "rank"])
        self.assertEqual(set(data[0]["dimensions"]),
                         {"hook", "self_contained", "value_peak"})


class TestLengthPoint(unittest.TestCase):
    """نقطة الطول في المُقيِّم (جولة 50–60ث): حدود النطاقات.

    50–60ث = 10 (كاملة)، 40–49ث = 5 (تحت المثالي — تُعلَّم)،
    60–100ث (مقطوع) = 7، والباقي كما كان.
    """

    def _score(self, duration):
        return clip_evaluator._score_length_point(duration)[0]

    def test_ideal_band_full_marks(self):
        for duration in (50.0, 55.0, 60.0):
            self.assertEqual(self._score(duration), 10, duration)

    def test_below_ideal_band_flagged(self):
        for duration in (40.0, 45.0, 49.9):
            self.assertEqual(self._score(duration), 5, duration)
        _score, detail = clip_evaluator._score_length_point(45.0)
        self.assertIn("تحت النطاق المثالي", detail)

    def test_cut_band_unchanged(self):
        for duration in (60.1, 80.0, 100.0):
            self.assertEqual(self._score(duration), 7, duration)

    def test_outer_bands_unchanged(self):
        self.assertEqual(self._score(35.0), 5)
        self.assertEqual(self._score(110.0), 5)
        self.assertEqual(self._score(25.0), 2)
        self.assertEqual(self._score(130.0), 2)
        self.assertEqual(self._score(None), 0)


if __name__ == "__main__":
    unittest.main()
