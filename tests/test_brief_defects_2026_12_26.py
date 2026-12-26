#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عيوب موجز 2026-12-26: تيك توك «غير متاح» رغم وجود الرقم،
قصّ بلا علامة/كسر كلمة، تكرار تنبيه التراجع، سطرا لقطة مكررا
المعنى."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from lib import cli_output, metrics_board as mb, runlog

NOW = datetime(2026, 12, 26, 5, 51, tzinfo=timezone.utc)


def _tiktok_dir(text, name="2026-12-26.md"):
    tmp = tempfile.mkdtemp()
    with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
        fh.write(text)
    return tmp


class TestTiktokParse(unittest.TestCase):
    def test_plain_numbers_without_bold_are_read(self):
        # صيغة سجلات 2026-12-24..26 الفعلية (بلا **عريض**).
        d = _tiktok_dir("- المتابعون: 24؛ تسجيلات الإعجاب: 116؛ "
                        "أتابعه: 0؛ السيرة الظاهرة: «No bio yet.».\n")
        section = mb.tiktok_section(directory=d, username="qisaswaebareg")
        self.assertEqual(section["followers"], 24)
        self.assertEqual(section["likes"], 116)
        line = mb._tiktok_lines(section)[0]
        self.assertIn("24 متابع، 116 إعجاب", line)
        self.assertNotIn("غير متاح", line)

    def test_bold_numbers_still_read(self):
        d = _tiktok_dir("- المتابعون: **23** (كانوا 23)؛ "
                        "تسجيلات الإعجاب: **113** (كانت 112، +1).\n")
        section = mb.tiktok_section(directory=d)
        self.assertEqual(section["followers"], 23)
        self.assertEqual(section["likes"], 113)

    def test_unavailable_record_says_reason_not_bare(self):
        # سجل كابتشا: لا رقم بعد النقطتين، وأرقام لاحقة في السطر
        # التالي لا تُلتقط خطأً.
        d = _tiktok_dir(
            "- المتابعون: غير متاح اليوم (الكابتشا منعت القراءة)؛ "
            "تسجيلات الإعجاب: غير متاحة.\n"
            "- آخر أرقام مقروءة: والمتابعون 24 والإعجابات 114.\n")
        section = mb.tiktok_section(directory=d)
        self.assertIsNone(section["followers"])
        self.assertIsNone(section["likes"])
        line = mb._tiktok_lines(section)[0]
        self.assertIn("غير متاح — الأرقام غير مذكورة", line)
        snap = mb.snapshot_from_board({"tiktok": section}, now=NOW)
        self.assertIn("غير مذكورة", snap["unavailable"]["tiktok"])


class TestClipWord(unittest.TestCase):
    def test_clip_word_boundary_and_ellipsis(self):
        text = ("كل سكربت جديد يحتاج تسجيل عمر محسن الأصلي للنص "
                "النهائي حرفيًا كما سيُنطق (الهوك + الجسم + العبرة)")
        cut = runlog._clip_word(text, 60)
        self.assertTrue(cut.endswith("…"))
        self.assertLessEqual(len(cut), 61)
        # آخر كلمة قبل «…» كلمة كاملة من الأصل.
        self.assertIn(cut[:-1].rsplit(" ", 1)[-1], text.split())
        self.assertEqual(runlog._clip_word("قصير", 60), "قصير")
        self.assertEqual(runlog._clip_word("x" * 200, 120),
                         "x" * 120 + "…")

    def test_daily_detail_ar_not_cut_mid_word(self):
        detail = ("مخزون عمر منخفض — " + "كلمة " * 60).strip()
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            (runs / "daily-20261226-090000-1-7.json").write_text(
                json.dumps({
                    "date": "2026-12-26 09:00:00", "slot": "morning",
                    "story": {"number": 7, "title": "قصة"},
                    "exit_code": 0,
                    "steps": {"omar_stock": {
                        "level": "critical",
                        "detail_ar": detail}}},
                    ensure_ascii=False), encoding="utf-8")
            entries = runlog.collect_runs(
                str(runs), today_only=False, include_jobs=False)
            shown = entries[0]["detail"]
            self.assertTrue(shown.endswith("…"))
            self.assertNotIn("كلم…", shown.replace("كلمة…", ""))

    def test_one_line_word_boundary(self):
        cut = cli_output.one_line(" ".join(["كلمة"] * 40), limit=30)
        self.assertTrue(cut.endswith("…"))
        self.assertTrue(cut[:-1].endswith("كلمة"))


class TestNoDuplication(unittest.TestCase):
    def _board_with_alert(self):
        board = {"generated_at": NOW.isoformat(),
                 "youtube": {"available": False, "reason": "x"},
                 "facebook": {"available": False, "reason": "x"},
                 "tiktok": {"available": True, "username": "u",
                            "record_date": "2026-12-26",
                            "followers": 24, "likes": 116},
                 "decline": {
                     "has_basis": True, "baseline_date": "2026-12-19",
                     "threshold_pct": -30.0,
                     "platforms": {"tiktok_followers": {
                         "label": "متابعو تيك توك", "current": 24,
                         "baseline": 40, "change_pct": -40.0,
                         "alert": True}},
                     "alerts": ["تنبيه تراجع: متابعو تيك توك نزلت "
                                "40.0% أسبوعيًا (40 ← 24)"]},
                 "snapshot": {"recorded": False,
                              "date": "2026-12-26",
                              "ts": "2026-12-26T05:51:00+00:00",
                              "reason": "لقطة 2026-12-26 مثبّتة من "
                                        "أول عرض اليوم ولا تُستبدل"}}
        return board

    def test_alert_full_text_once(self):
        text = mb.format_board(self._board_with_alert())
        self.assertEqual(text.count("نزلت 40.0%"), 1)
        self.assertTrue(text.startswith(
            "الحكم: ⚠ تنبيه تراجع أسبوعي (1)"))
        self.assertIn("تنبيه التراجع الأسبوعي (أساس 2026-12-19",
                      text)
        self.assertIn("⚠ تنبيه تراجع: متابعو تيك توك", text)

    def test_snapshot_one_line(self):
        text = mb.format_board(self._board_with_alert())
        snap_lines = [ln for ln in text.splitlines()
                      if "لقطة اليوم" in ln]
        self.assertEqual(len(snap_lines), 1)
        self.assertIn("2026-12-26T05:51", snap_lines[0])
        self.assertIn("لم تُستبدل", snap_lines[0])
        self.assertNotIn("ثابتة من عرض أبكر", text)

    def test_snapshot_write_failure_reason_alone(self):
        board = self._board_with_alert()
        board["snapshot"] = {
            "recorded": False, "date": "2026-12-26",
            "reason": "غير متاح: تعذّرت كتابة لقطة اليوم في "
                      "السجل (OSError)"}
        text = mb.format_board(board)
        snap_lines = [ln for ln in text.splitlines()
                      if "لقطة اليوم" in ln]
        self.assertEqual(len(snap_lines), 1)
        self.assertIn("تعذّرت كتابة", snap_lines[0])


if __name__ == "__main__":
    unittest.main()
