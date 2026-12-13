#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات transcript-edit — أنماط hyperframes.studio من الصفر."""
import unittest

from lib import transcript_edit as te


def words(n=60):
    return [{"word": "كلمة%d" % i, "start": float(i), "end": float(i) + 0.9}
            for i in range(n)]


class TranscriptEditTest(unittest.TestCase):
    def test_card_facts_and_no_paid(self):
        self.assertIn("HeyGen", te.CARD["what"])
        self.assertIn("بوابة موافقة", te.CARD["pricing"])
        self.assertIn("لا اعتماد", te.CARD["verdict"])

    def test_delete_phrase_and_filler_plan(self):
        ws = words()
        ws[10]["word"] = "يعني"
        ws[20]["word"], ws[21]["word"] = "جزء", "زائد"
        r = te.plan(ws, phrases=["جزء زائد"], fillers=te.DEFAULT_FILLERS)
        self.assertEqual(r["words_deleted"], 3)
        self.assertLess(r["duration_after_seconds"],
                        r["duration_before_seconds"])
        self.assertTrue(r["cut_segments"])
        self.assertIn("الأصل لم يُمس", r["undo"])

    def test_missing_phrase_refused(self):
        with self.assertRaises(te.TranscriptEditError):
            te.plan(words(), phrases=["غير موجودة"])

    def test_invalid_words_and_all_deleted(self):
        with self.assertRaises(te.TranscriptEditError):
            te.plan([])
        with self.assertRaises(te.TranscriptEditError):
            te.plan([{"word": "أ", "start": 2, "end": 1}])
        with self.assertRaises(te.TranscriptEditError):
            te.plan(words(2), phrases=["كلمة0 كلمة1"])

    def test_hook_and_duration_warnings(self):
        ws = words(55)
        ws[0]["word"] = "يعني"
        r = te.plan(ws, fillers=["يعني"], target_min=58)
        self.assertTrue(any("الهوك" in w for w in r["warnings"]))
        self.assertTrue(any("تحت حد" in w for w in r["warnings"]))


if __name__ == "__main__":
    unittest.main()
