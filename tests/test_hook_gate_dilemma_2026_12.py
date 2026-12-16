#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة الهوك المقاسة + صيغة المعضلة القصيرة v2 (2026-12-16).

الدليل: هوكات 15 ديسمبر انتهت 3.641/4.878/3.199ث وتلتها
خلفية فانهار فيديوان تحت 8%؛ وإجابات «1 أو 2» صفر.
"""
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from lib import daily, hook_gate as hg, perf_memory as pm


def seg(text, start, end):
    return {"text": text, "start": start, "end": end}


PASSING = [
    seg("حطوه في التابوت وهو حي!", 0.0, 1.8),
    seg("12 واحد من أهله سابوه", 2.0, 4.0),
    seg("إلا أمه وقفت على الباب", 4.2, 6.5),
    seg("يُحكى إن راجل ثري مات فجأة", 11.0, 14.0),
]
# نمط 15 ديسمبر الفاشل: هوك طويل + خلفية مباشرة.
FAILING = [
    seg("مشت اتناشر يوم في الصحرا عشان ابنها يشوف النور", 0.0, 3.641),
    seg("يُحكى أن أمًّا في دارفور فقدت بصر ابنها", 3.891, 7.0),
    seg("وبعد 12 يوم وصلت المستشفى", 7.2, 10.0),
]


class TestHookGate(unittest.TestCase):
    def test_passing_hook(self):
        report = hg.evaluate(PASSING)
        self.assertTrue(report["passed"], report["failures"])
        self.assertEqual(report["hook_words"], 5)
        self.assertEqual(report["second_beat_start_s"], 2.0)
        self.assertIn("اجتازت البوابة", hg.format_report(report))

    def test_dec15_pattern_fails_all_three(self):
        report = hg.evaluate(FAILING)
        self.assertFalse(report["passed"])
        joined = "؛ ".join(report["failures"])
        self.assertIn("كلمات", joined)
        self.assertIn("3.64", joined)
        self.assertIn("تمهيد", joined)

    def test_second_beat_late_or_absent(self):
        late = [seg("دفنوه وهو حي!", 0, 1.5),
                seg("أمه بس اللي فضلت", 2.0, 4.0),
                seg("بعد 30 سنة رجع", 6.0, 8.0)]
        self.assertFalse(hg.evaluate(late)["passed"])
        none = [seg("دفنوه وهو حي!", 0, 1.5),
                seg("أمه بس اللي فضلت واقفة", 2.0, 4.0)]
        report = hg.evaluate(none)
        self.assertFalse(report["passed"])
        self.assertIsNone(report["second_beat_start_s"])

    def test_background_definition_before_10s_fails(self):
        segs = [seg("سمع عيال بيعيطوا جوع!", 0, 1.9),
                seg("شال 3 شكاير دقيق", 2.1, 4.5),
                seg("عمر بن الخطاب كان بيتفقد الناس", 5.328, 8.0)]
        report = hg.evaluate(segs)
        self.assertFalse(report["passed"])
        self.assertEqual(report["first_preamble_start_s"], 5.328)

    def test_missing_timing_is_unmeasured_not_pass(self):
        report = hg.evaluate_file("/nonexistent/timing.json")
        self.assertFalse(report["passed"])
        self.assertFalse(report["measured"])
        self.assertIn("غير مقاسة", hg.format_report(report))
        with self.assertRaises(hg.HookGateError):
            hg.evaluate([])

    def test_find_and_evaluate_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = os.path.join(tmp, "v.mp4")
            open(video, "w").close()
            with open(os.path.join(tmp, "timing.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(PASSING, fh, ensure_ascii=False)
            found = hg.find_timing_file(video)
            self.assertTrue(hg.evaluate_file(found)["passed"])


class TestDilemmaShortV2(unittest.TestCase):
    def test_default_line_shorter_than_v1(self):
        line = daily.dilemma_line("")
        self.assertEqual(line, "اكتب 1 أو 2 👇 1: زيّه — 2: غيره")
        self.assertLess(hg.word_count(line), 9)

    def test_custom_options_clipped_short(self):
        line = daily.dilemma_line(
            "اكتب 1 أو 2: 1 = يسامح أخوه اللي ظلمه سنين طويلة، "
            "2 = ينتقم منه قدام الناس كلها؟")
        self.assertTrue(line.startswith("اكتب 1 أو 2 👇 1: يسامح"))
        self.assertIn("2: ينتقم", line)
        self.assertLessEqual(hg.word_count(line), 12)

    def test_surfaces_four_below_picture(self):
        surfaces = hg.dilemma_surfaces("")
        self.assertEqual(surfaces["opening_overlay_first_2s"],
                         "1 ولا 2؟ 👇")
        self.assertEqual(surfaces["opening_overlay_zone"],
                         "below-picture")
        self.assertEqual(surfaces["caption_first_line"],
                         surfaces["first_comment_first_line"])
        self.assertIn("اكتب رقمك", surfaces["end_card_last_2s"])


def record(**kw):
    base = {"platform": "facebook", "video_id": "v1",
            "title": "تابوت", "hook": "حطوه في التابوت وهو حي",
            "duration_s": 55, "views": 220,
            "published_at": "2026-12-15T21:04:00+02:00",
            "measured_at": "2026-12-16T07:18:00+02:00",
            "source": "test"}
    base.update(kw)
    return pm.validate_record(base)


class TestPerfLinkage(unittest.TestCase):
    def test_hook_and_dilemma_fields_validated(self):
        rec = record(hook_end_s=1.8, hook_words=5,
                     hook_gate_passed=True,
                     hook_formula=hg.HOOK_FORMULA,
                     dilemma_formula=hg.DILEMMA_FORMULA,
                     dilemma_answers=0, comments=1)
        self.assertEqual(rec["hook_end_s"], 1.8)
        with self.assertRaises(pm.PerfMemoryError):
            record(hook_end_s=-1)

    def test_24h_measurement_inherits_formula(self):
        published = record(hook_end_s=1.8,
                           hook_formula=hg.HOOK_FORMULA,
                           dilemma_formula=hg.DILEMMA_FORMULA,
                           measured_at="2026-12-15T21:10:00+02:00")
        measured = record(views=754,
                          measured_at="2026-12-16T21:30:00+02:00",
                          dilemma_answers=3)
        enriched = pm.enrich_from_history(measured, [published])
        self.assertEqual(enriched["hook_end_s"], 1.8)
        self.assertEqual(enriched["dilemma_formula"],
                         hg.DILEMMA_FORMULA)
        self.assertTrue(pm.is_24h_measurement(enriched))

    def test_due_for_24h_and_dilemma_rate(self):
        old = record(measured_at="2026-12-15T21:10:00+02:00",
                     dilemma_formula="v1", dilemma_answers=0)
        now = datetime(2026, 12, 16, 22, 0, tzinfo=timezone.utc)
        due = pm.due_for_24h([old], now)
        self.assertEqual(len(due), 1)
        self.assertEqual(due[0]["dilemma_formula"], "v1")
        done = record(measured_at="2026-12-16T21:30:00+02:00")
        self.assertEqual(pm.due_for_24h([old, done], now), [])
        rate = pm.dilemma_rate([old, record(
            dilemma_formula=hg.DILEMMA_FORMULA, dilemma_answers=2,
            views=500)])
        self.assertEqual(rate["v1"]["per_1000"], 0.0)
        self.assertEqual(rate[hg.DILEMMA_FORMULA]["per_1000"], 4.0)


if __name__ == "__main__":
    unittest.main()
