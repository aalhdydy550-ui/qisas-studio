#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import tempfile
import unittest

from lib import video_way_patterns as vw

ASS = """[Script Info]
PlayResX: 720
PlayResY: 1280

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hl,Noto,52,&HFFFFFF,&HFFFFFF,&H0,&H0,1,0,0,0,100,100,0,0,1,4,2,2,60,60,190,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:01.10,Hl,,0,0,0,,ماهر خسر إبراهيم؟
Dialogue: 0,0:00:03.60,0:00:05.00,Hl,,0,0,0,,بعد عشرين سنة
"""


class VideoWayPatternsTest(unittest.TestCase):
    def _pack(self, ass=ASS, script="ماهر خسر إبراهيم؟ بعد عشرين سنة"):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "x.ass"), "w", encoding="utf-8").write(ass)
        open(os.path.join(d, "script.txt"), "w",
             encoding="utf-8").write(script)
        open(os.path.join(d, "x-music.mp4"), "wb").write(b"1234")
        return d

    def test_real_pack_audit_measures(self):
        r = vw.audit_pack(self._pack())
        self.assertTrue(r["ok"])
        self.assertEqual(r["shaping_issues"], 0)
        self.assertEqual(r["positions"][0]["baseline_pct"], 85.16)
        self.assertEqual(r["frozen_text"]["caption_in_script_pct"], 100.0)
        self.assertEqual(r["hook_end_s"], 1.1)
        self.assertEqual(r["second_hit_start_s"], 3.6)

    def test_top_caption_fails_below_picture(self):
        r = vw.audit_pack(self._pack(ass=ASS.replace(",2,60,60,190,",
                                                     ",8,60,60,190,")))
        self.assertFalse(r["ok"])
        self.assertFalse(r["caption_below_picture"])

    def test_missing_ass_is_unavailable_not_pass(self):
        r = vw.audit_pack(tempfile.mkdtemp())
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "ass_unavailable")

    def test_hook_variants_ranked_by_name_pair(self):
        ranked = vw.score_hook_variants(
            ["رجل فقد أباه", "ماهر خسر إبراهيم بعد عشرين سنة؟"],
            "ماهر", "إبراهيم")
        self.assertEqual(ranked[0]["score"], 6)
        self.assertLess(ranked[1]["score"], ranked[0]["score"])

    def test_plan_without_pack_declares_unavailable(self):
        plan = vw.plan_video_way_patterns()
        self.assertFalse(plan["gates"][0]["ok"])
        self.assertIn("غير متاح", plan["gates"][0]["detail_ar"])


if __name__ == "__main__":
    unittest.main()
