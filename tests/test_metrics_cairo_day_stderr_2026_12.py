# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيبين مؤجلين (تقرير hidden-defects 2026-12-20 بند 5 و6أ).

5: يوم قياس المقاييس كان يختلف بتمثيل المنطقة الزمنية
(UTC/offset/naive) — الآن دائمًا بتاريخ Africa/Cairo.
6أ: جمود أنبوب stderr في html_frame.render — عملية فرعية
تكتب stderr ضخمًا بينما الأب يغذّي stdin؛ الآن تصريف
متزامن ومهلة شاملة.
"""
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import html_frame as hf  # noqa: E402
from lib import metrics_board as mb  # noqa: E402
from lib import perf_feed as pf  # noqa: E402
from lib import weekly_report  # noqa: E402

UTC = timezone.utc
# 2026-12-20 23:30 UTC = 2026-12-21 01:30 القاهرة (شتاء +02)
INSTANT_UTC = datetime(2026, 12, 20, 23, 30, tzinfo=UTC)


class TestCairoDay(unittest.TestCase):
    def test_same_instant_any_representation_same_day(self):
        reps = [
            INSTANT_UTC,
            INSTANT_UTC.astimezone(timezone(timedelta(hours=2))),
            INSTANT_UTC.astimezone(timezone(timedelta(hours=-5))),
            datetime(2026, 12, 21, 1, 30),  # naive = حائط القاهرة
            "2026-12-20T23:30:00Z",
            "2026-12-20T23:30:00+00:00",
            "2026-12-21T01:30:00+02:00",
            "2026-12-20T18:30:00-05:00",
            "2026-12-21T01:30:00",  # ISO ساذج
        ]
        for rep in reps:
            self.assertEqual(mb.cairo_day(rep), "2026-12-21", rep)

    def test_cairo_midnight_boundary_winter_and_summer(self):
        # شتاء (+02): منتصف ليل القاهرة = 22:00 UTC
        self.assertEqual(
            mb.cairo_day(datetime(2026, 12, 20, 21, 59, 59,
                                  tzinfo=UTC)), "2026-12-20")
        self.assertEqual(
            mb.cairo_day(datetime(2026, 12, 20, 22, 0, 0,
                                  tzinfo=UTC)), "2026-12-21")
        # صيف (+03 توقيت صيفي): منتصف الليل = 21:00 UTC
        self.assertEqual(
            mb.cairo_day(datetime(2026, 7, 1, 20, 59, 59,
                                  tzinfo=UTC)), "2026-07-01")
        self.assertEqual(
            mb.cairo_day(datetime(2026, 7, 1, 21, 0, 0,
                                  tzinfo=UTC)), "2026-07-02")

    def test_snapshot_and_ledger_day_are_cairo(self):
        snap = mb.snapshot_from_board({}, now=INSTANT_UTC)
        self.assertEqual(snap["date"], "2026-12-21")
        with tempfile.TemporaryDirectory() as td:
            ledger = os.path.join(td, "ledger.jsonl")
            mb.ledger_record(10, "search", ledger, INSTANT_UTC)
            plus2 = INSTANT_UTC.astimezone(
                timezone(timedelta(hours=2)))
            self.assertEqual(mb.ledger_today(ledger, plus2), 10)
            self.assertEqual(
                mb.quota_status(path=ledger, now=INSTANT_UTC)
                ["date"], "2026-12-21")
            # اليوم التالي قاهرة (22:00 UTC) يبدأ عدّاد جديد
            nxt = datetime(2026, 12, 21, 22, 0, tzinfo=UTC)
            self.assertEqual(mb.ledger_today(ledger, nxt), 0)

    def test_decline_baseline_uses_cairo_today(self):
        # اليوم قاهرة 2026-12-21: أساس 2026-12-10 عمره 11 يومًا
        # (خارج 5–10) رغم أنه 10 بيوم UTC — لا أساس.
        history = [{"date": "2026-12-10",
                    "facebook_views_7d": 1000.0}]
        report = mb.decline_report({}, history=history,
                                   now=INSTANT_UTC)
        self.assertFalse(report["has_basis"])
        history[0]["date"] = "2026-12-14"  # عمره 7 قاهرة
        report = mb.decline_report({}, history=history,
                                   now=INSTANT_UTC)
        self.assertTrue(report["has_basis"])
        self.assertEqual(report["baseline_date"], "2026-12-14")

    def test_perf_feed_measurement_day_dedup_across_reprs(self):
        rec = {"platform": "youtube", "video_id": "v1",
               "title": "t", "hook": "h", "source": "s",
               "views": 10, "duration_s": 55,
               "measured_at": "2026-12-21T01:30:00+02:00",
               "published_at": "2026-12-19T00:00:00+00:00"}
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "perf.jsonl")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            # اللحظة نفسها بتمثيل UTC: مكرر لا جديد
            added, skipped = pf._append_new(
                [dict(rec, measured_at=INSTANT_UTC.isoformat())],
                path, INSTANT_UTC)
            self.assertEqual((added, skipped), (0, 1))
            # يوم قاهرة تالٍ فعلًا: جديد
            later = datetime(2026, 12, 21, 22, 30, tzinfo=UTC)
            added, skipped = pf._append_new(
                [dict(rec, measured_at=later.isoformat())],
                path, later)
            self.assertEqual((added, skipped), (1, 0))

    def test_board_and_weekly_titles_use_cairo_day(self):
        board = {"generated_at": "2026-12-20T23:30:00+00:00"}
        self.assertIn("2026-12-21", mb.format_board(board))
        with tempfile.TemporaryDirectory() as td:
            text = weekly_report.build_weekly_report(
                board={}, records=[], backup_dir=td,
                now=INSTANT_UTC)
        self.assertIn("2026-12-21", text.splitlines()[0])


def _fake_ffmpeg(directory, body):
    path = os.path.join(directory, "ffmpeg")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("#!/usr/bin/env python3\n" + body)
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)


@unittest.skipUnless(hf.doctor()["ok"], "بيئة الرندر ناقصة")
class TestRenderStderrPipe(unittest.TestCase):
    def _render_with_fake(self, body, timeout=30):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        _fake_ffmpeg(td.name, body)
        out = os.path.join(td.name, "out.mp4")
        env = {"PATH": td.name + os.pathsep + os.environ["PATH"]}
        started = time.monotonic()
        with mock.patch.dict(os.environ, env):
            result = hf.render(hf.init_spec("عنوان", 5.0), out,
                               "preview", force=True,
                               timeout=timeout)
        return result, time.monotonic() - started

    def test_huge_stderr_does_not_deadlock(self):
        # 5MB stderr قبل قراءة stdin: كان يجمد الأنبوبين معًا
        body = (
            "import sys\n"
            "sys.stderr.write('x' * (5 * 1024 * 1024))\n"
            "sys.stderr.flush()\n"
            "sys.stdin.buffer.read()\n"
            "open(sys.argv[-1], 'wb').write(b'fake')\n")
        result, elapsed = self._render_with_fake(body)
        self.assertFalse(result["cached"])
        self.assertLess(elapsed, 25)

    def test_huge_stderr_failure_keeps_tail_marker(self):
        body = (
            "import sys\n"
            "sys.stderr.write('y' * (2 * 1024 * 1024))\n"
            "sys.stderr.write('TAIL-MARKER-42')\n"
            "sys.stderr.flush()\n"
            "sys.exit(3)\n")
        with self.assertRaises(ValueError) as ctx:
            self._render_with_fake(body)
        self.assertIn("TAIL-MARKER-42", str(ctx.exception))

    def test_timeout_kills_hung_child(self):
        body = (
            "import sys, time\n"
            "sys.stderr.write('z' * (1024 * 1024))\n"
            "sys.stderr.flush()\n"
            "time.sleep(60)\n")
        started = time.monotonic()
        with self.assertRaises(ValueError) as ctx:
            self._render_with_fake(body, timeout=2)
        self.assertIn("مهلة", str(ctx.exception))
        self.assertLess(time.monotonic() - started, 25)


class LedgerNegativeUnitsTest(unittest.TestCase):
    """بند 2 (دمج): دفتر حصة يوتيوب لا يقبل/يجمع سالبًا."""

    def test_negative_row_does_not_erase_spend(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = os.path.join(td, "ledger.jsonl")
            day = mb.cairo_day(INSTANT_UTC)
            with open(ledger, "w", encoding="utf-8") as fh:
                for units in (100, -100, -1000, True, 1.5, "50"):
                    fh.write(json.dumps(
                        {"date": day, "units": units}) + "\n")
                fh.write("[1, 2]\n")
            self.assertEqual(mb.ledger_today(ledger, INSTANT_UTC), 100)

    def test_record_rejects_negative_bool_fraction(self):
        with tempfile.TemporaryDirectory() as td:
            ledger = os.path.join(td, "ledger.jsonl")
            for bad in (-1, True, 1.5, "3", None):
                with self.assertRaises(mb.MetricsBoardError):
                    mb.ledger_record(bad, "x", ledger, INSTANT_UTC)
            self.assertFalse(os.path.exists(ledger))
            mb.ledger_record(0, "skip", ledger, INSTANT_UTC)
            mb.ledger_record(3, "search", ledger, INSTANT_UTC)
            self.assertEqual(mb.ledger_today(ledger, INSTANT_UTC), 3)


if __name__ == "__main__":
    unittest.main()
