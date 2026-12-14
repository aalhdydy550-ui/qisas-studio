#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات شاشة اليوم `today` (تحسينات UX 2026-12-14 بند 1).

قراءة فقط وبلا شبكة: كل المصادر ملفات مؤقتة محقونة.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import today as today_lib

NOW = datetime(2026, 12, 14, 8, 0, tzinfo=timezone.utc)
QUEUE = ("# طابور\n\n## في الانتظار\n\n"
         "3. **عائشة الأرملة** — أرض قاحلة وبئر مدفون. "
         "تحتاج 3 أجزاء.\n"
         "4. **العنزة المباركة** — من الجبرتي. تحتاج جزأين.\n")


def _cfg(**over):
    cfg = {"paths": {},
           "veo": {"balance_units": 680,
                   "updated_at": "2026-12-14T07:00:00+02:00",
                   "renews": "2027-01-13"},
           "metrics": {"facebook_page_id": "123"},
           "publish": {}}
    cfg.update(over)
    return cfg


class TestToday(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.qpath = os.path.join(self.tmp.name, "queue.md")
        with open(self.qpath, "w", encoding="utf-8") as fh:
            fh.write(QUEUE)
        self.history = os.path.join(self.tmp.name, "hist.jsonl")
        self.perf = os.path.join(self.tmp.name, "perf.jsonl")
        # ثنائي فيسبوك وهمي موجود — فحص محلي فقط.
        self.fb_bin = os.path.join(self.tmp.name, "facebook-cli")
        open(self.fb_bin, "w").close()

    def _build(self, cfg=None, **kw):
        kw.setdefault("queue_path", self.qpath)
        kw.setdefault("history_path", self.history)
        kw.setdefault("perf_path", self.perf)
        kw.setdefault("fb_binary", self.fb_bin)
        return today_lib.build_today(cfg=cfg or _cfg(), now=NOW, **kw)

    def test_ready_verdict_first_and_single_action(self):
        report = self._build()
        self.assertEqual(report["next_story"]["title"],
                         "عائشة الأرملة")
        self.assertEqual(report["next_story"]["parts"], 3)
        self.assertTrue(report["next_story"]["ready"])
        self.assertEqual(report["blockers"], [])
        self.assertIn("أنتج القصة التالية", report["next_action"])
        text = today_lib.format_today(report)
        self.assertTrue(text.startswith("الحكم: جاهز"))
        self.assertIn("الفعل التالي:", text.splitlines()[1])
        # دخول فيسبوك مجهول محليًا — يُسمّى لا يُدّعى.
        self.assertIn("غير معروف محليًا", text)

    def test_stale_veo_is_warning_not_hard_block(self):
        cfg = _cfg(veo={"balance_units": 680,
                        "updated_at": "2026-11-22T14:50:36+02:00",
                        "renews": "2026-12-13"})
        report = self._build(cfg=cfg)
        kinds = {b["kind"]: b["severity"]
                 for b in report["blockers"]}
        self.assertEqual(kinds["veo_age"], "تحذير")
        self.assertEqual(kinds["veo_renews_past"], "تحذير")
        self.assertIn("أنتج القصة التالية", report["next_action"])
        self.assertIn("تنبيه:", report["verdict"])

    def test_empty_queue_is_hard_blocker_with_action(self):
        with open(self.qpath, "w", encoding="utf-8") as fh:
            fh.write("# طابور\n\n## في الانتظار\n")
        report = self._build()
        self.assertIsNone(report["next_story"])
        self.assertIn("queue add", report["next_action"])
        self.assertTrue(report["verdict"].startswith("الحكم:"))

    def test_missing_queue_file_named(self):
        report = self._build(
            queue_path=os.path.join(self.tmp.name, "nope.md"))
        self.assertEqual(report["blockers"][0]["kind"],
                         "queue_missing")

    def test_fb_page_unset_and_cli_missing_are_blockers(self):
        cfg = _cfg(metrics={}, publish={})
        report = self._build(
            cfg=cfg,
            fb_binary=os.path.join(self.tmp.name, "missing-cli"))
        kinds = [b["kind"] for b in report["blockers"]]
        self.assertIn("fb_page_unset", kinds)
        self.assertIn("fb_cli_missing", kinds)
        self.assertEqual(report["unknowns"], [])

    def test_metrics_delta_two_snapshots(self):
        with open(self.history, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"date": "2026-12-07", "facebook_views_7d": 10000,
                 "youtube_median_views": 50}) + "\n")
            fh.write(json.dumps(
                {"date": "2026-12-14", "facebook_views_7d": 7500,
                 "youtube_median_views": 75}) + "\n")
        report = self._build()
        delta = report["metrics_delta"]
        self.assertTrue(delta["available"])
        fb = delta["deltas"]["facebook_views_7d"]
        self.assertEqual(fb["diff"], -2500)
        self.assertEqual(fb["pct"], -25.0)
        text = today_lib.format_today(report)
        self.assertIn("-25.0%", text)
        self.assertIn("2026-12-07", text)

    def test_single_snapshot_no_delta_invented(self):
        with open(self.history, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"date": "2026-12-13",
                 "facebook_views_7d": 7396}) + "\n")
        report = self._build()
        self.assertFalse(report["metrics_delta"]["available"])
        self.assertIn("لقطة واحدة",
                      report["metrics_delta"]["reason"])

    def test_missing_story_text_is_hard_blocker(self):
        with open(self.qpath, "w", encoding="utf-8") as fh:
            fh.write("## في الانتظار\n\n"
                     "1. **قصة** — منشور واحد (النص: queue/1-x.txt)\n")
        report = self._build()
        self.assertFalse(report["next_story"]["ready"])
        self.assertEqual(report["blockers"][0]["kind"],
                         "story_text_missing")

    def _write_history(self, rows):
        with open(self.history, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")

    def test_fb_success_signal_shown_with_date_not_current(self):
        self._write_history([
            {"date": "2026-12-14",
             "ts": "2026-12-14T07:44:11+00:00",
             "facebook_views_7d": 7399.0,
             "youtube_median_views": 120.0}])
        report = self._build()
        signal = report["facebook_signal"]
        self.assertEqual(signal["kind"], "success")
        self.assertEqual(signal["date"], "2026-12-14")
        text = today_lib.format_today(report)
        self.assertIn("[آخر إشارة محلية]", text)
        self.assertIn("آخر إشارة محلية: قراءة أرقام فيسبوك "
                      "ناجحة", text)
        self.assertIn("بتاريخ 2026-12-14", text)
        # لا ادعاء حالة حالية، ولا بقاء لتسمية المجهول.
        self.assertIn("لا تثبت الحالة الحالية", text)
        self.assertNotIn("[غير معروف محليًا]", text)

    def test_fb_newer_failure_signal_wins_over_older_success(self):
        self._write_history([
            {"date": "2026-12-13",
             "ts": "2026-12-13T19:43:04+00:00",
             "facebook_views_7d": 7396.0,
             "youtube_median_views": 59.5},
            {"date": "2026-12-14",
             "ts": "2026-12-14T07:44:11+00:00",
             "facebook_views_7d": None,
             "youtube_median_views": 120.0}])
        report = self._build()
        signal = report["facebook_signal"]
        self.assertEqual(signal["kind"], "failure")
        self.assertEqual(signal["date"], "2026-12-14")
        text = today_lib.format_today(report)
        self.assertIn("آخر إشارة محلية: لقطة أرقام مسجلة بلا "
                      "رقم فيسبوك", text)
        self.assertIn("بتاريخ 2026-12-14", text)
        self.assertIn("لا تثبت الحالة الحالية", text)
        # اللقطة لا تسجل سببًا — لا ادعاء فشل دخول.
        self.assertNotIn("فشل دخول", text)

    def test_fb_perf_success_newer_than_failure_wins(self):
        self._write_history([
            {"date": "2026-12-13",
             "ts": "2026-12-13T19:43:04+00:00",
             "facebook_views_7d": None,
             "youtube_median_views": 59.5}])
        with open(self.perf, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "platform": "facebook", "title": "قصة",
                "hook": "خطاف", "source": "facebook-cli:test",
                "views": 100, "duration_s": 55,
                "published_at": "2026-12-13T19:19:15+00:00",
                "measured_at": "2026-12-14T07:43:45+00:00"})
                + "\n")
        report = self._build()
        signal = report["facebook_signal"]
        self.assertEqual(signal["kind"], "success")
        self.assertEqual(signal["date"], "2026-12-14")
        self.assertIn("قياس منشور فيسبوك",
                      today_lib.format_today(report))

    def test_fb_no_signal_keeps_unknown_locally(self):
        # لا سجل لقطات ولا ذاكرة أداء (ملفات غير موجودة).
        report = self._build()
        self.assertIsNone(report["facebook_signal"])
        text = today_lib.format_today(report)
        self.assertIn("[غير معروف محليًا] دخول فيسبوك", text)
        self.assertIn("ولا إشارة محلية مسجلة بعد", text)
        self.assertNotIn("آخر إشارة محلية", text)

    def test_read_only_no_files_written(self):
        before = sorted(os.listdir(self.tmp.name))
        self._build()
        self.assertEqual(sorted(os.listdir(self.tmp.name)), before)


if __name__ == "__main__":
    unittest.main()
