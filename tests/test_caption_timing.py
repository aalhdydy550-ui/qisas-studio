#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات توقيت الكلمات المقاس (lib.caption_timing).

حتمية بلا نموذج وبلا صوت حقيقي: ترقّع ``_transcribe_words``
بستب يرجع طوابع ثابتة، و``detect_silences`` بفواصل ثابتة،
و``_audio_duration`` بمدة ثابتة.
"""
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import caption_timing

LEADING = [(0.0, 0.2, 0.2)]


def _run(text, heard, silences=LEADING, duration=3.0, **kw):
    """شغّل measured_word_timings بكل شيء مرقّع."""
    with mock.patch.object(caption_timing, "detect_silences",
                           return_value=list(silences)), \
        mock.patch.object(caption_timing, "_audio_duration",
                          return_value=duration), \
        mock.patch.object(caption_timing, "_transcribe_words",
                          return_value=(heard, "")):
        return caption_timing.measured_word_timings("fake.wav", text,
                                                   **kw)


def _heard(*triples):
    return [{"w": w, "start": s, "end": e} for (w, s, e) in triples]


class TestMeasuredWordTimings(unittest.TestCase):
    def test_matched_word_takes_whisper_timestamps(self):
        # (أ) كلمة مطابقة تأخذ طابع Whisper حرفيًا.
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4),
                       ("جميلا", 2.0, 2.6))
        timed, source = _run("قال كلاما جميلا", heard)
        self.assertEqual(source, "measured")
        self.assertEqual(len(timed), 3)
        for entry in timed:
            self.assertEqual(set(entry),
                             {"word", "startMs", "endMs",
                              "pageBreakAfter"})
        self.assertEqual(timed[1]["startMs"], 1000)
        self.assertEqual(timed[1]["endMs"], 1400)
        self.assertEqual(timed[0]["startMs"], 200)
        self.assertEqual(timed[0]["endMs"], 600)

    def test_unmatched_word_interpolated_between_anchors(self):
        # (ب) كلمة غير مسموعة تُستوفى بين مرسيين ولا تتجاوزهما.
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4),
                       ("جدا", 2.2, 2.6))
        timed, source = _run("قال كلاما جميلا جدا", heard)
        self.assertEqual(source, "measured")
        mid = timed[2]
        self.assertEqual(mid["word"], "جميلا")
        # استيفاء خطي بالفهرس: البداية منتصف 1.0 و2.2، والنهاية
        # منتصف 1.4 و2.6.
        self.assertEqual(mid["startMs"], 1600)
        self.assertEqual(mid["endMs"], 2000)
        self.assertGreaterEqual(mid["startMs"], 1000)
        self.assertLessEqual(mid["startMs"], 2200)
        self.assertGreaterEqual(mid["endMs"], 1400)
        self.assertLessEqual(mid["endMs"], 2600)

    def test_phrase_first_word_takes_silence_anchor(self):
        # (ج) أول كلمة في عبارة تأخذ مرسى الصمت حتى لو طابع
        # Whisper أبكر (Whisper مطّ «ثم» إلى 6.26 داخل صمت
        # 6.15–6.67؛ الكلام يبدأ 6.67).
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4),
                       ("ثم", 6.26, 7.06), ("سكت", 7.2, 7.6),
                       ("طويلا", 7.8, 8.4))
        silences = [(0.0, 0.2, 0.2), (6.15, 6.67, 0.52)]
        timed, _ = _run("قال كلاما… ثم سكت طويلا", heard,
                        silences=silences, duration=9.0)
        then = timed[2]
        self.assertEqual(then["word"], "ثم")
        self.assertEqual(then["startMs"], 6670)
        # نهايتها تبقى طابع Whisper (المطّ في البداية فقط).
        self.assertEqual(then["endMs"], 7060)
        # فاصل العبارة الأولى على آخر كلمتها.
        self.assertTrue(timed[1]["pageBreakAfter"])
        self.assertFalse(timed[2]["pageBreakAfter"])

    def test_monotonic_and_last_word_ends_at_endN(self):
        # (د) الترتيب رتيب والنهاية عند endN.
        heard = _heard(("قال", 0.2, 0.9), ("كلاما", 0.8, 1.4),
                       ("جميلا", 1.3, 2.0))
        timed, _ = _run("قال كلاما جميلا", heard)
        starts = [e["startMs"] for e in timed]
        ends = [e["endMs"] for e in timed]
        self.assertEqual(starts, sorted(starts))
        self.assertEqual(ends, sorted(ends))
        for s, e in zip(starts, ends):
            self.assertLessEqual(s, e)
        self.assertEqual(starts, [200, 900, 1400])
        self.assertEqual(ends, [900, 1400, 3000])
        self.assertEqual(timed[-1]["endMs"], 3000)

    def test_break_after_splits_like_reference(self):
        # (هـ) break_after يقسم كما في المرجع.
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4),
                       ("جميلا", 2.0, 2.6), ("جدا", 2.7, 2.9))
        timed, _ = _run("قال كلاما جميلا جدا", heard,
                        break_after="كلاما")
        self.assertEqual([e["pageBreakAfter"] for e in timed],
                         [False, True, False, True])

    def test_chunk_breaks_at_ellipsis(self):
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4),
                       ("ثم", 2.0, 2.4), ("سكت", 2.5, 2.9))
        timed, _ = _run("قال كلاما… ثم سكت", heard)
        self.assertEqual([e["pageBreakAfter"] for e in timed],
                         [False, True, False, True])

    def test_chunk_breaks_at_ascii_ellipsis(self):
        # (و) «...» ASCII فاصل مثل «…»: يقسّم العبارة ويُبقي
        # علامة القطع مع المقطع السابق (نصوص «حسن الظن» كلها
        # بـ«...» ASCII لا «…»).
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4),
                       ("ثم", 2.0, 2.4), ("سكت", 2.5, 2.9))
        timed, _ = _run("قال كلاما... ثم سكت", heard)
        self.assertEqual([e["pageBreakAfter"] for e in timed],
                         [False, True, False, True])
        self.assertEqual(
            caption_timing.split_chunks("قال كلاما... ثم سكت"),
            ["قال كلاما...", "ثم سكت"])
        # مختلط: «...» و«…» معًا، ونقطة مفردة لا تقسّم.
        self.assertEqual(
            caption_timing.split_chunks("أ... ب… ج. د"),
            ["أ...", "ب…", "ج. د"])

    def test_fallback_on_whisper_failure_is_reported(self):
        # (و) مسار الاحتياط التناسبي يعمل عند فشل Whisper
        # ويُبلَّغ عنه (المصدر + تحذير مطبوع).
        err = io.StringIO()
        with mock.patch.object(caption_timing, "detect_silences",
                               return_value=list(LEADING)), \
            mock.patch.object(caption_timing, "_audio_duration",
                              return_value=3.0), \
            mock.patch.object(caption_timing, "_transcribe_words",
                              side_effect=RuntimeError("لا نموذج")), \
            contextlib.redirect_stderr(err):
            timed, source = caption_timing.measured_word_timings(
                "fake.wav", "قال كلاما")
        self.assertEqual(source, "estimated-fallback")
        self.assertIn("مقدَّر", err.getvalue())
        # توزيع تناسبي بطول الحروف على [0.2, 3.0]: قال 3 أحرف
        # من 8 → 1.05ث؛ كلاما 5 أحرف → 1.75ث.
        self.assertEqual(
            [(e["startMs"], e["endMs"]) for e in timed],
            [(200, 1250), (1250, 3000)])
        self.assertTrue(timed[-1]["pageBreakAfter"])

    def test_normalization_matches_diacritics_and_hamza(self):
        # تطبيع: تشكيل وهمزة وألف مقصورة لا تمنع المطابقة.
        heard = _heard(("قال", 0.2, 0.6), ("اخوانك", 1.0, 1.4),
                       ("اليوم", 2.0, 2.5))
        timed, source = _run("قَالَ إخوانك اليوم", heard)
        self.assertEqual(source, "measured")
        self.assertEqual(timed[0]["startMs"], 200)
        self.assertEqual(timed[1]["startMs"], 1000)
        self.assertEqual(timed[1]["endMs"], 1400)
        self.assertEqual(timed[0]["word"], "قَالَ")
        self.assertEqual(timed[1]["word"], "إخوانك")

    def test_start_offset_shifts_all_times(self):
        heard = _heard(("قال", 0.2, 0.6), ("كلاما", 1.0, 1.4))
        timed, _ = _run("قال كلاما", heard, start_offset=10.0)
        self.assertEqual(timed[0]["startMs"], 10200)
        self.assertEqual(timed[1]["startMs"], 11000)
        self.assertEqual(timed[1]["endMs"], 13000)


if __name__ == "__main__":
    unittest.main()
