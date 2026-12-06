#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مراحل حركة المشاهد (lib.motion_phases).

حتمية بلا صوت وبلا ريندر: عبارات ثابتة بأزمنة ثابتة.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import motion_phases

PHRASES = [
    {"start": 0.0, "end": 2.0, "text": "كان ناسكًا طيبًا"},
    {"start": 2.5, "end": 5.0, "text": "في أرض جرجان"},
    {"start": 5.0, "end": 6.0, "text": "ربّى ابن عرس"},
]

PLAN = [{"element": "caption", "motion": "fade"},
        {"element": "image", "motion": "zoom_in"}]


class TestBuildPhases(unittest.TestCase):
    def test_phase_ordering_enter_hold_exit(self):
        phases = motion_phases.build_phases(PHRASES, PLAN)
        cap = motion_phases.phases_for_element(phases, "caption")
        first = [p for p in cap if p["phrase_index"] == 0]
        self.assertEqual([p["kind"] for p in first],
                         ["enter", "hold", "exit"])
        self.assertEqual(first[0]["start"], 0.0)
        self.assertEqual(first[-1]["end"], 2.0)

    def test_no_overlap_same_element(self):
        phases = motion_phases.build_phases(PHRASES, PLAN)
        for element in ("caption", "image"):
            own = motion_phases.phases_for_element(phases, element)
            for a, b in zip(own, own[1:]):
                self.assertLessEqual(a["end"], b["start"],
                                     "%s overlaps on %s" % (a, element))

    def test_motion_follows_speech_never_precedes(self):
        phases = motion_phases.build_phases(PHRASES, PLAN)
        for p in phases:
            if p["phrase_index"] is None:
                continue  # gap hold — starts at the previous phrase end
            phrase = PHRASES[p["phrase_index"]]
            self.assertGreaterEqual(
                p["start"], phrase["start"],
                "phase %s starts before its phrase" % p["kind"])
            self.assertLessEqual(p["end"], phrase["end"])

    def test_gaps_become_holds(self):
        phases = motion_phases.build_phases(PHRASES, PLAN)
        cap = motion_phases.phases_for_element(phases, "caption")
        gap = [p for p in cap
               if p["phrase_index"] is None]
        self.assertEqual(len(gap), 1)
        self.assertEqual((gap[0]["start"], gap[0]["end"]), (2.0, 2.5))
        self.assertEqual(gap[0]["kind"], "hold")
        self.assertEqual(gap[0]["motion"], "none")

    def test_adjacent_phrases_no_gap_hold(self):
        # العبارتان 2 و3 متلاصقتان (5.0) — بلا فجوة بلا hold.
        phases = motion_phases.build_phases(PHRASES, PLAN)
        cap_gap = [p for p in phases
                   if p["phrase_index"] is None
                   and p["element"] == "caption"]
        self.assertEqual(len(cap_gap), 1)  # الفجوة الوحيدة 2.0–2.5

    def test_phrase_scoped_shot_applies_to_one_phrase_only(self):
        plan = [{"element": "title", "motion": "slide_up", "phrase": 1}]
        phases = motion_phases.build_phases(PHRASES, plan)
        title = motion_phases.phases_for_element(phases, "title")
        self.assertTrue(title)
        self.assertTrue(all(p["phrase_index"] == 1 for p in title))
        self.assertEqual(title[0]["start"], 2.5)

    def test_short_phrase_still_fits_enter_hold_exit(self):
        # عبارة 0.5ث: الدخول والخروج مقيَّدان بثلث المدة
        # (0.1667ث لكل منهما) فتتسع المراحل الثلاث بلا تداخل.
        phrases = [{"start": 0.0, "end": 0.5, "text": "نعم"}]
        phases = motion_phases.build_phases(phrases, PLAN)
        cap = motion_phases.phases_for_element(phases, "caption")
        self.assertEqual([p["kind"] for p in cap],
                         ["enter", "hold", "exit"])
        self.assertAlmostEqual(cap[0]["end"], 0.5 / 3.0)
        self.assertAlmostEqual(cap[2]["start"], 0.5 - 0.5 / 3.0)
        self.assertEqual(cap[2]["end"], 0.5)

    def test_default_plan_without_shot_plan(self):
        phases = motion_phases.build_phases(PHRASES)
        elements = {p["element"] for p in phases}
        self.assertEqual(elements, {"caption", "image"})

    def test_to_frames_deterministic(self):
        phases = motion_phases.build_phases(PHRASES, PLAN)
        frames = motion_phases.to_frames(phases, fps=30)
        first = frames[0]
        self.assertEqual(first["start_frame"], 0)
        self.assertEqual(first["end_frame"], 12)  # 0.4s * 30
        for p in frames:
            self.assertLessEqual(p["start_frame"], p["end_frame"])


class TestInvalidInputs(unittest.TestCase):
    def test_empty_phrases_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases([])

    def test_end_not_after_start_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases(
                [{"start": 1.0, "end": 1.0, "text": "x"}])
        with self.assertRaises(ValueError):
            motion_phases.build_phases(
                [{"start": 2.0, "end": 1.0, "text": "x"}])

    def test_negative_start_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases(
                [{"start": -0.5, "end": 1.0, "text": "x"}])

    def test_overlapping_phrases_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases([
                {"start": 0.0, "end": 2.0, "text": "أ"},
                {"start": 1.5, "end": 3.0, "text": "ب"}])

    def test_missing_field_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases([{"start": 0.0, "end": 1.0}])

    def test_unknown_motion_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases(
                PHRASES, [{"element": "caption", "motion": "spin"}])

    def test_unknown_element_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases(
                PHRASES, [{"element": "subtitle", "motion": "fade"}])

    def test_phrase_index_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases(
                PHRASES,
                [{"element": "title", "motion": "fade", "phrase": 9}])

    def test_empty_shot_plan_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.build_phases(PHRASES, [])

    def test_bad_fps_rejected(self):
        phases = motion_phases.build_phases(PHRASES, PLAN)
        with self.assertRaises(ValueError):
            motion_phases.to_frames(phases, fps=0)


class TestPhrasesFromWordTimings(unittest.TestCase):
    def test_groups_on_page_break(self):
        timings = [
            {"word": "كان", "startMs": 0, "endMs": 400,
             "pageBreakAfter": False},
            {"word": "ناسكًا", "startMs": 400, "endMs": 900,
             "pageBreakAfter": True},
            {"word": "طيبًا", "startMs": 1200, "endMs": 1600,
             "pageBreakAfter": True},
        ]
        phrases = motion_phases.phrases_from_word_timings(timings)
        self.assertEqual(phrases, [
            {"start": 0.0, "end": 0.9, "text": "كان ناسكًا"},
            {"start": 1.2, "end": 1.6, "text": "طيبًا"},
        ])

    def test_empty_timings_rejected(self):
        with self.assertRaises(ValueError):
            motion_phases.phrases_from_word_timings([])

    def test_trailing_words_without_break_become_phrase(self):
        timings = [{"word": "أ", "startMs": 0, "endMs": 500,
                    "pageBreakAfter": False}]
        phrases = motion_phases.phrases_from_word_timings(timings)
        self.assertEqual(len(phrases), 1)
        self.assertEqual(phrases[0]["text"], "أ")


if __name__ == "__main__":
    unittest.main()
