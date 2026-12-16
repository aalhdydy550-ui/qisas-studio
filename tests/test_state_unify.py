#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار بند UX 4: توحيد مصادر الحالة logs/jobs/show-latest/brief.

التناقضات المثبتة حيًا 2026-12-13/14: jobs فارغ وlogs مليء،
show-latest «لا مخرجات» رغم فيديوهات، brief فارغ في يوم نشر،
«جارٍ» عالقة للأبد، وتشغيل واحد يظهر مرتين. كلها على مجلدات
مؤقتة فقط.
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import sys
import tempfile
import unittest
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import daily_brief, job_registry, runlog, state_unify

CAIRO = ZoneInfo("Africa/Cairo")
NOW = datetime(2026, 12, 14, 0, 44, tzinfo=CAIRO)


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False),
                    encoding="utf-8")


def _record(runs, run_id, status, started, outputs=None,
            command="long-video"):
    _write(runs / ("run-%s.json" % run_id), {
        "run_id": run_id, "command": command, "status": status,
        "started_at": started, "settings": {"story": None},
        "outputs": outputs or [], "error": None,
        "checkpoint": {}})


class TestJobsFromLogs(unittest.TestCase):
    def test_jobs_not_empty_when_logs_has_runs(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            _record(runs, "long-video-20261213-181542", "done",
                    "2026-12-13T20:15:42+02:00",
                    outputs=["/tmp/x.mp4"])
            self.assertFalse((runs / "jobs.jsonl").exists())
            jobs = job_registry.list_jobs(str(runs), now=NOW)
            self.assertEqual(len(jobs), 1)
            self.assertEqual(jobs[0]["status"], "done")
            self.assertTrue(jobs[0]["synthesized"])
            self.assertIn("من سجل التشغيلات",
                          job_registry.format_jobs(jobs))
            # jobs show يقبل نفس المعرّف المعروض في list.
            shown = job_registry.get_job(
                str(runs), "long-video-20261213-181542")
            self.assertEqual(shown["status"], "done")

    def test_raw_registry_read_stays_raw(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            _record(runs, "r1", "done", "2026-12-13T20:00:00+02:00")
            self.assertEqual(job_registry.list_jobs(
                str(runs), include_synthesized=False), [])

    def test_same_run_not_duplicated(self):
        # run-record + run-log بنفس run_id = تشغيل واحد.
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            _record(runs, "story-20261213-181542", "done",
                    "2026-12-13T20:15:42+02:00")
            _write(runs / "story-20261213-181542" / "run-log.json",
                   {"run": "story-20261213-181542", "story": "story",
                    "started": "2026-12-13T18:15:42",
                    "status": "done",
                    "steps": {"render": {"status": "ok"}}})
            entries = runlog.collect_runs(str(runs), now=NOW)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["status"], "ناجح")
            self.assertEqual(
                len(job_registry.list_jobs(str(runs), now=NOW)), 1)

    def test_logs_includes_registry_only_job(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            job = job_registry.register_job(
                str(runs), "batch", story="anza", title="العنزة")
            job_registry.update_job(str(runs), job["job_id"],
                                    status="done")
            entries = runlog.collect_runs(str(runs), now=NOW)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["kind"], "مهمة")
            self.assertEqual(entries[0]["status"], "ناجح")


class TestStaleRunning(unittest.TestCase):
    def test_stale_marked_in_logs_and_jobs(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            _record(runs, "stuck-1", "running",
                    "2026-12-13T20:07:04+02:00")
            entries = runlog.collect_runs(str(runs), now=NOW)
            self.assertTrue(entries[0]["stale"])
            self.assertIn("عالقة", runlog.format_runs(entries))
            jobs = job_registry.list_jobs(str(runs), now=NOW)
            self.assertTrue(jobs[0]["stale"])
            self.assertIn("عالقة", job_registry.format_jobs(jobs))

    def test_fresh_running_not_stale(self):
        started = (NOW - timedelta(minutes=20)).isoformat()
        self.assertFalse(state_unify.is_stale_running(
            "running", started, now=NOW))
        old = (NOW - timedelta(hours=3)).isoformat()
        self.assertTrue(state_unify.is_stale_running(
            "running", old, now=NOW))
        self.assertFalse(state_unify.is_stale_running(
            "done", old, now=NOW))

    def test_registry_running_job_marked_stale(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            job = job_registry.register_job(str(runs), "run",
                                            story="anza")
            later = datetime.now(tz=CAIRO) + timedelta(hours=5)
            jobs = job_registry.list_jobs(str(runs), now=later)
            mine = [j for j in jobs
                    if j["job_id"] == job["job_id"]][0]
            self.assertTrue(mine["stale"])


class TestShowLatest(unittest.TestCase):
    def test_falls_back_to_disk_video(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "studio" / "runs"
            runs.mkdir(parents=True)
            (Path(td) / "studio" / "studio.py").write_text(
                "# علامة جذر الاستوديو\n", encoding="utf-8")
            videos = Path(td) / "videos"
            videos.mkdir()
            video = videos / "story.mp4"
            video.write_bytes(b"fake")
            latest = job_registry.show_latest(
                kind="video", runs_dir=str(runs))
            self.assertIsNotNone(latest)
            self.assertEqual(latest["file_path"], str(video))

    def test_job_output_preferred_and_missing_file_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            real = Path(td) / "real.mp4"
            real.write_bytes(b"fake")
            _record(runs, "r1", "done", "2026-12-13T20:00:00+02:00",
                    outputs=["/nonexistent/gone.mp4", str(real)])
            latest = job_registry.show_latest(
                kind="video", runs_dir=str(runs))
            self.assertEqual(latest["file_path"], str(real))

    def test_none_only_when_truly_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            self.assertIsNone(job_registry.show_latest(
                kind="video", runs_dir=str(runs)))


class TestBriefFromRuns(unittest.TestCase):
    def test_brief_not_empty_on_publish_day(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            _record(runs, "r1", "done", "2026-12-13T20:15:42+02:00")
            # عالق غير مستعاد: أمر مختلف لم ينجح بعده (نجاح نفس
            # الأمر لاحقًا يكتم التنبيه — مغطى في test_daily_brief).
            _record(runs, "r2", "running",
                    "2026-12-13T20:07:04+02:00",
                    command="other-job")
            brief = daily_brief.build_brief_from_runs(
                str(runs), date="2026-12-13", now=NOW)
            self.assertFalse(daily_brief.is_empty(brief))
            self.assertTrue(brief["sections"]["your_day"])
            needs = brief["sections"]["needs_you"]
            self.assertTrue(any("عالق" in r["title"]
                                for r in needs))

    def test_brief_early_morning_shows_last_activity(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            _record(runs, "r1", "done", "2026-12-13T20:15:42+02:00")
            brief = daily_brief.build_brief_from_runs(
                str(runs), date="2026-12-14", now=NOW)
            self.assertFalse(daily_brief.is_empty(brief))
            self.assertEqual(brief["shown_day"], "2026-12-13")

    def test_brief_empty_only_without_any_activity(self):
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            brief = daily_brief.build_brief_from_runs(
                str(runs), date="2026-12-14", now=NOW)
            self.assertTrue(daily_brief.is_empty(brief))


class TestTodayCairo(unittest.TestCase):
    def test_today_only_uses_cairo_not_device(self):
        # 00:44 قاهرة 14 ديسمبر = 22:44 UTC 13 ديسمبر؛ «اليوم»
        # يجب أن يكون 14 لا 13 (الجهاز على UTC).
        with tempfile.TemporaryDirectory() as td:
            runs = Path(td) / "runs"
            runs.mkdir()
            _record(runs, "r1", "done", "2026-12-13T20:15:42+02:00")
            entries = runlog.collect_runs(
                str(runs), today_only=True,
                today=NOW.date(), now=NOW)
            self.assertEqual(entries, [])


if __name__ == "__main__":
    unittest.main()
