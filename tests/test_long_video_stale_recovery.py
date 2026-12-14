#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار 2026-12-14: long-video عالق «running» في الموجز.

الدليل الحي: run-20261213-180704-long-video بدأ 20:07 قاهرة
ومات مع ريستارت VM (boot_id مختلف عن تشغيل 20:15 المكتمل
وعن الحالي)، لكنه بقي running في موجز 14 ديسمبر لأن كشف
الانقطاع كان مربوطًا ببدء `run` وحده وlong-video لا
يستدعيه. الإصلاح: begin_record يسترد العالق قبل إنشاء
سجله (كل الأوامر)، وdetect_crashed يعلّم القديم بلا
boot/PID بمهلة العالق — والحديث الحي لا يُمس.
على مجلدات مؤقتة فقط.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import run_record

CAIRO = ZoneInfo("Africa/Cairo")


def _settings():
    return run_record.resolve_settings(
        {}, {"backend": "long-video", "story": "long-video"})


def _rewrite(path, **fields):
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    record.update(fields)
    Path(path).write_text(
        json.dumps(record, ensure_ascii=False, indent=2),
        encoding="utf-8")
    return record


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _ago(**kwargs):
    return (datetime.now(tz=CAIRO)
            - timedelta(**kwargs)).isoformat(timespec="seconds")


class TestStaleRecoveryOnNextBegin(unittest.TestCase):
    def test_boot_changed_long_video_recovered_by_next_begin(self):
        # محاكاة حادثة 13 ديسمبر حرفيًا: عالق من boot سابق،
        # والتشغيل التالي long-video نفسه يسترده عند بدئه.
        with tempfile.TemporaryDirectory() as td:
            stuck, _ = run_record.begin_record(
                td, "long-video", _settings(),
                run_id="long-video-20261213-180704")
            _rewrite(stuck, boot_id="boot-قبل-الريستارت",
                     started_at=_ago(hours=14))
            nxt, _ = run_record.begin_record(
                td, "long-video", _settings(),
                run_id="long-video-20261213-181542")
            old = _read(stuck)
            self.assertEqual(old["status"], "crashed")
            self.assertEqual(old["crash_reason"], "boot-changed")
            self.assertIn("boot-changed", old["error"])
            self.assertIn("recovered_at", old)
            self.assertIn("finished_at", old)
            # الجديد نفسه حديث حي: لا يُمس.
            self.assertEqual(_read(nxt)["status"], "running")

    def test_old_record_without_boot_or_pid_marked_stale(self):
        # سجل قديم (قبل pid/boot) عالق منذ أيام: لا «جارٍ»
        # أبدية — يُعلَّم stale-timeout عند التشغيل التالي.
        with tempfile.TemporaryDirectory() as td:
            stuck, _ = run_record.begin_record(
                td, "demo", _settings(), run_id="demo-old")
            _rewrite(stuck, boot_id=None, pid=None,
                     started_at=_ago(days=22))
            run_record.begin_record(
                td, "long-video", _settings(), run_id="lv-next")
            old = _read(stuck)
            self.assertEqual(old["status"], "crashed")
            self.assertEqual(old["crash_reason"], "stale-timeout")
            self.assertIn("عالق منذ", old["error"])

    def test_fresh_running_untouched_by_next_begin(self):
        # حالة جارية حديثة (نفس boot، عملية حية، داخل
        # المهلة) لا تُمس ولو بدأ تشغيل آخر بجانبها.
        with tempfile.TemporaryDirectory() as td:
            live, _ = run_record.begin_record(
                td, "long-video", _settings(), run_id="lv-live")
            run_record.begin_record(
                td, "long-video", _settings(), run_id="lv-next")
            record = _read(live)
            self.assertEqual(record["status"], "running")
            self.assertNotIn("crash_reason", record)
            self.assertEqual(run_record.detect_crashed(td), [])

    def test_recent_checkpoint_heartbeat_keeps_running(self):
        # بدأ منذ 3 ساعات لكن آخر checkpoint منذ دقائق:
        # النبضة حديثة فلا تعليم بالمهلة.
        with tempfile.TemporaryDirectory() as td:
            live, _ = run_record.begin_record(
                td, "run", _settings(), run_id="run-long")
            _rewrite(live, started_at=_ago(hours=3),
                     checkpoint={"step": "produce",
                                 "saved_at": _ago(minutes=5)})
            self.assertEqual(run_record.detect_crashed(td), [])
            self.assertEqual(_read(live)["status"], "running")

    def test_dead_pid_recovered_even_inside_threshold(self):
        with tempfile.TemporaryDirectory() as td:
            stuck, _ = run_record.begin_record(
                td, "long-video", _settings(), run_id="lv-dead")
            _rewrite(stuck, pid=999999)
            crashed = run_record.detect_crashed(td)
            self.assertEqual(len(crashed), 1)
            self.assertEqual(crashed[0][1]["crash_reason"],
                             "process-gone")

    def test_terminal_records_never_remarked(self):
        with tempfile.TemporaryDirectory() as td:
            done, _ = run_record.begin_record(
                td, "long-video", _settings(), run_id="lv-done")
            run_record.finish_record(done, "done",
                                     outputs=["/tmp/x.mp4"])
            _rewrite(done, started_at=_ago(days=30),
                     boot_id="boot-قديم")
            run_record.begin_record(
                td, "long-video", _settings(), run_id="lv-next")
            self.assertEqual(_read(done)["status"], "done")


if __name__ == "__main__":
    unittest.main()
