#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات lib/caption_edit.py — مفتّش الكابشنات (مسح Concat
0.2.14، 2026-12-13): بحث/استبدال، إعادة توقيت، تقسيم/دمج،
كلمة-بكلمة، واستيراد/تصدير SRT على عبارات الاستوديو.

تعمل بـ `python3 -m unittest tests.test_caption_edit -v`
من مجلد studio.
"""
import copy
import unittest

from lib import caption_edit
from lib.caption_edit import CaptionEditError

PHRASES = [
    {"text": "خرج الرجل من بيته في الصباح", "start": 0.0, "end": 3.0},
    {"text": "فحمل الماء إلى جاره العجوز", "start": 3.2, "end": 6.0},
    {"text": "فعاد إليه الخير أضعافًا", "start": 6.1, "end": 8.5},
]


class TestValidate(unittest.TestCase):
    def test_ok(self):
        self.assertIs(caption_edit.validate_phrases(PHRASES), PHRASES)

    def test_overlap_refused(self):
        bad = [dict(PHRASES[0]), dict(PHRASES[1], start=2.0)]
        with self.assertRaises(CaptionEditError):
            caption_edit.validate_phrases(bad)

    def test_empty_text_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.validate_phrases(
                [{"text": " ", "start": 0.0, "end": 1.0}])

    def test_bad_span_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.validate_phrases(
                [{"text": "نص", "start": 2.0, "end": 2.0}])


class TestFindReplace(unittest.TestCase):
    def test_replace_all_and_count(self):
        out, n = caption_edit.find_replace(PHRASES, "الماء", "الخبز")
        self.assertEqual(n, 1)
        self.assertIn("الخبز", out[1]["text"])
        self.assertEqual(out[1]["start"], PHRASES[1]["start"])

    def test_input_not_mutated(self):
        before = copy.deepcopy(PHRASES)
        caption_edit.find_replace(PHRASES, "الرجل", "الشيخ")
        self.assertEqual(PHRASES, before)

    def test_count_limit(self):
        phrases = [{"text": "باب باب باب", "start": 0.0, "end": 2.0}]
        out, n = caption_edit.find_replace(phrases, "باب", "دار",
                                           count=2)
        self.assertEqual((out[0]["text"], n), ("دار دار باب", 2))

    def test_empty_old_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.find_replace(PHRASES, "", "x")


class TestRetime(unittest.TestCase):
    def test_shift(self):
        out = caption_edit.retime(PHRASES, shift=0.5)
        self.assertEqual(out[0]["start"], 0.5)
        self.assertEqual(out[-1]["end"], 9.0)

    def test_scale_around_anchor(self):
        out = caption_edit.retime(PHRASES, scale=2.0, anchor=0.0)
        self.assertEqual(out[1]["start"], 6.4)
        self.assertEqual(out[1]["end"], 12.0)

    def test_negative_start_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.retime(PHRASES, shift=-1.0)

    def test_bad_scale_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.retime(PHRASES, scale=0)


class TestSplitMerge(unittest.TestCase):
    def test_split_at_word(self):
        out = caption_edit.split_phrase(PHRASES, 0, at_word=2)
        self.assertEqual(len(out), 4)
        self.assertEqual(out[0]["text"], "خرج الرجل")
        self.assertEqual(out[1]["text"], "من بيته في الصباح")
        self.assertEqual(out[0]["end"], out[1]["start"])
        self.assertEqual(out[1]["end"], 3.0)

    def test_split_after_function_word_refused(self):
        # «خرج الرجل من» تنتهي بحرف جر — ممنوع.
        with self.assertRaises(CaptionEditError):
            caption_edit.split_phrase(PHRASES, 0, at_word=3)

    def test_split_out_of_range_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.split_phrase(PHRASES, 9)
        with self.assertRaises(CaptionEditError):
            caption_edit.split_phrase(PHRASES, 0, at_word=99)

    def test_merge(self):
        out = caption_edit.merge_phrases(PHRASES, 1)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[1]["start"], 3.2)
        self.assertEqual(out[1]["end"], 8.5)
        self.assertIn("العجوز فعاد", out[1]["text"])

    def test_merge_across_long_silence_refused(self):
        phrases = [dict(PHRASES[0]),
                   {"text": "بعد صمت طويل", "start": 20.0, "end": 22.0}]
        with self.assertRaises(CaptionEditError):
            caption_edit.merge_phrases(phrases, 0)

    def test_merge_last_refused(self):
        with self.assertRaises(CaptionEditError):
            caption_edit.merge_phrases(PHRASES, 2)


class TestExplodeWords(unittest.TestCase):
    def test_one_word_at_a_time(self):
        out = caption_edit.explode_words([PHRASES[2]])
        self.assertEqual([p["text"] for p in out],
                         ["فعاد", "إليه", "الخير", "أضعافًا"])
        self.assertEqual(out[0]["start"], 6.1)
        self.assertEqual(out[-1]["end"], 8.5)
        for a, b in zip(out, out[1:]):
            self.assertEqual(a["end"], b["start"])

    def test_short_words_merged_not_flashing(self):
        phrases = [{"text": "في بيت كبير جدًا عاش رجل صالح",
                    "start": 0.0, "end": 1.4}]
        out = caption_edit.explode_words(phrases,
                                         min_word_seconds=0.3)
        self.assertLess(len(out), 7)
        for p in out[:-1]:
            self.assertGreaterEqual(p["end"] - p["start"], 0.3)


class TestSrt(unittest.TestCase):
    SRT = ("1\n00:00:00,000 --> 00:00:03,000\n"
           "خرج الرجل من بيته\nفي الصباح\n\n"
           "2\n00:00:03,200 --> 00:00:06,000\n"
           "<b>فحمل الماء</b> إلى جاره\n")

    def test_parse(self):
        out = caption_edit.parse_srt(self.SRT)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["text"], "خرج الرجل من بيته في الصباح")
        self.assertEqual(out[1]["text"], "فحمل الماء إلى جاره")
        self.assertEqual(out[1]["start"], 3.2)

    def test_parse_bom_crlf(self):
        out = caption_edit.parse_srt("﻿" + self.SRT.replace("\n", "\r\n"))
        self.assertEqual(len(out), 2)

    def test_parse_bad_block_named(self):
        with self.assertRaises(CaptionEditError) as cm:
            caption_edit.parse_srt("1\nبلا توقيت\nنص\n")
        self.assertIn("رقم 1", str(cm.exception))

    def test_roundtrip(self):
        out = caption_edit.parse_srt(caption_edit.phrases_to_srt(PHRASES))
        self.assertEqual(len(out), len(PHRASES))
        for a, b in zip(out, PHRASES):
            self.assertEqual(a["text"], b["text"])
            self.assertAlmostEqual(a["start"], b["start"], places=3)
            self.assertAlmostEqual(a["end"], b["end"], places=3)


class TestCaptionEditCli(unittest.TestCase):
    """توصيل أمر caption-edit: كتابة لملف جديد فقط، والأصل لا يُمس."""

    def _run(self, td, action, **kw):
        import argparse
        import studio
        args = argparse.Namespace(
            cmd="caption-edit", caption_edit_cmd=action,
            file=kw.pop("file"), out=kw.pop("out", None),
            old=kw.pop("old", ""), new=kw.pop("new", ""),
            count=kw.pop("count", None), shift=kw.pop("shift", 0.0),
            scale=kw.pop("scale", 1.0), anchor=kw.pop("anchor", 0.0),
            index=kw.pop("index", 1), at_word=kw.pop("at_word", None),
            min_word_seconds=kw.pop("min_word_seconds", 0.18))
        captured = {}

        class _Out:
            def result(self, report, human_lines=None):
                captured["report"] = report
                captured["lines"] = human_lines or []

        rc = studio.cmd_caption_edit(args, _Out())
        return rc, captured, studio._is_readonly_invocation(args)

    def test_replace_srt_writes_new_file_only(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "in.srt")
            dst = os.path.join(td, "out.srt")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(caption_edit.phrases_to_srt(PHRASES))
            rc, cap, readonly = self._run(
                td, "replace", file=src, out=dst,
                old="الماء", new="الخبز")
            self.assertEqual(rc, 0)
            self.assertFalse(readonly)
            self.assertEqual(cap["report"]["replacements"], 1)
            with open(dst, encoding="utf-8") as fh:
                self.assertIn("الخبز", fh.read())
            with open(src, encoding="utf-8") as fh:
                self.assertIn("الماء", fh.read())

    def test_overwrite_input_refused_and_no_out_is_readonly(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "in.srt")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(caption_edit.phrases_to_srt(PHRASES))
            rc, cap, _ = self._run(td, "replace", file=src, out=src,
                                   old="الماء", new="الخبز")
            self.assertEqual(rc, 1)
            self.assertIn("مرفوضة", cap["report"]["error"])
            rc, cap, readonly = self._run(td, "check", file=src)
            self.assertEqual(rc, 0)
            self.assertTrue(readonly)
            self.assertEqual(cap["report"]["phrases_after"], 3)

    def test_malformed_json_types_named_in_arabic(self):
        import json
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "bad.json")
            with open(src, "w", encoding="utf-8") as fh:
                json.dump([{"text": "نص", "start": "0", "end": 1}], fh)
            rc, cap, _ = self._run(td, "check", file=src)
            self.assertEqual(rc, 1)
            self.assertIn("مشوّهة", cap["report"]["error"])


if __name__ == "__main__":
    unittest.main()
