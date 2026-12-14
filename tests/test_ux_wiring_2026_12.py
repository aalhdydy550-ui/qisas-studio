#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""توصيل تحسينات UX (2026-12-14) في studio.py — المنسّق.

يغطي ما بناه العمال في المكتبات بعد ربطه فعليًا: today،
queue list --limit، check --quick/--no-cache/--samples،
brief من التشغيلات، show-latest بمسار ملف، groups/help-ar
بعلامة تجريبي، أخطاء argparse العربية، version/status،
routines، طفرة metrics-board، معدل yt_official الحديث،
scene-plan بلا حشو، وخريطة بوابة ما قبل الدفع.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import help_ar, metrics_board, pre_push_gate, yt_official

STUDIO_DIR = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))


def _capture(fn, *args, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn(*args, **kwargs)
    return rc, buf.getvalue()


def _cli(*argv):
    env = dict(os.environ, STUDIO_ENV_RESTORED="1")
    env.pop("PYTHONNOUSERSITE", None)
    return subprocess.run(
        [sys.executable, "studio.py"] + list(argv),
        cwd=STUDIO_DIR, capture_output=True, text=True, env=env,
        timeout=120)


class TestTodayQueuePerfWiring(unittest.TestCase):
    def test_today_command_registered_and_readonly(self):
        self.assertIn("today", studio._READONLY_COMMANDS)
        text = help_ar.command_help("today")
        self.assertIn("لوحة اليوم", text)

    def test_queue_list_limit_and_negative_exit2(self):
        with tempfile.TemporaryDirectory() as td:
            queue = os.path.join(td, "queue.md")
            with open(queue, "w", encoding="utf-8") as f:
                f.write("# طابور\n\n## في الانتظار\n\n")
                for i in range(1, 16):
                    f.write("%d. **قصة %d** — منشور واحد\n" % (i, i))
            cfg = {"paths": {"queue_file": queue}}
            rc, out = _capture(studio.cmd_queue_list, cfg)
            self.assertEqual(rc, 0)
            self.assertIn("عرض 10 من 15", out)
            self.assertIn("التالي", out)
            self.assertIn("--limit 0", out)
            rc, out = _capture(studio.cmd_queue_list, cfg, limit=0)
            self.assertIn("قصة 15", out)
            rc, out = _capture(studio.cmd_queue_list, cfg, limit=-1)
            self.assertEqual(rc, 2)
            self.assertIn("حد عرض غير صالح", out)


class TestCheckWiring(unittest.TestCase):
    def test_check_flags_in_help(self):
        proc = _cli("check", "--help")
        self.assertEqual(proc.returncode, 0)
        for flag in ("--quick", "--no-cache", "--samples"):
            self.assertIn(flag, proc.stdout)

    def test_cmd_check_passes_cache_quick_progress(self):
        result = {"passed": True, "checks": [], "cached": True,
                  "quick": True}
        cfg = json.loads(json.dumps(studio.DEFAULTS))
        with mock.patch.object(studio.check_lib, "run_checks",
                               return_value=result) as run, \
                mock.patch.object(studio.manifest_lib,
                                  "verify_manifest",
                                  return_value=("ok", [])), \
                mock.patch.object(studio.manifest_lib,
                                  "load_manifest",
                                  return_value=None), \
                mock.patch.object(studio.narration_gate_lib,
                                  "check_narration_gate",
                                  return_value=None):
            from lib import cli_output
            out = cli_output.Output(json_mode=True)
            rc, text = _capture(
                studio.cmd_check, cfg, "v.mp4", quick=True,
                use_cache=True, samples=True, out=out)
        self.assertEqual(rc, 0)
        kwargs = run.call_args.kwargs
        self.assertTrue(kwargs["use_cache"])
        self.assertTrue(kwargs["quick"])
        self.assertTrue(kwargs["progress"])
        self.assertTrue(kwargs["json_mode"])
        doc = json.loads(text)
        self.assertTrue(doc["cached"])
        self.assertTrue(doc["quick"])


class TestBriefShowGroupsRoutines(unittest.TestCase):
    def test_brief_show_builds_from_runs(self):
        from lib import daily_brief
        cfg = json.loads(json.dumps(studio.DEFAULTS))
        brief = daily_brief.build_brief(
            your_day=[{"title": "نشر قصة", "detail": ""}])
        from lib import cli_output
        out = cli_output.Output(json_mode=False)
        with mock.patch.object(daily_brief, "build_brief_from_runs",
                               return_value=brief) as build:
            rc, text = _capture(studio.cmd_brief, cfg,
                                mock.Mock(brief_cmd="show"), out)
        self.assertEqual(rc, 0)
        build.assert_called_once()
        self.assertIn("نشر قصة", text)

    def test_show_latest_prints_file_path(self):
        from lib import concat_mcp
        stub = {"job_id": "j1", "status": "succeeded",
                "file_path": "/tmp/latest.mp4"}
        with mock.patch.object(concat_mcp, "call_tool",
                               return_value=stub):
            rc, text = _capture(studio.cmd_show_latest)
        self.assertEqual(rc, 0)
        self.assertIn("/tmp/latest.mp4", text)

    def test_show_latest_falls_back_to_disk(self):
        from lib import concat_mcp
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            os.makedirs(runs)
            video = os.path.join(runs, "out.mp4")
            with open(video, "wb") as f:
                f.write(b"x")
            cfg = {"paths": {"runs_dir": runs}}
            with mock.patch.object(concat_mcp, "call_tool",
                                   return_value=None):
                rc, text = _capture(studio.cmd_show_latest, cfg=cfg)
            self.assertEqual(rc, 0)
            self.assertIn(video, text)

    def test_groups_human_marks_experimental(self):
        proc = _cli("groups", "show", "reliability")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("run-policy (تجريبي)", proc.stdout)
        self.assertIn("today", proc.stdout)

    def test_routines_missed_arabic(self):
        from lib import cli_output, schedule_watch
        cfg = json.loads(json.dumps(studio.DEFAULTS))
        entries = [{"ts": "2026-12-14T09:00:00", "routine": "daily",
                    "state": "missed", "reason": "previous_active",
                    "count": 2}]
        out = cli_output.Output(json_mode=False)
        args = mock.Mock(routines_cmd="missed", routine=None,
                         limit=None)
        with mock.patch.object(schedule_watch, "read_ledger",
                               return_value=entries):
            rc, text = _capture(studio.cmd_routines, cfg, args, out)
        self.assertEqual(rc, 0)
        self.assertIn("المواعيد الفائتة", text)
        self.assertNotIn("منهار", text)


class TestArabicArgparseAndHelp(unittest.TestCase):
    def test_subcommand_error_arabic_with_suggestion(self):
        proc = _cli("queue", "lst")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("ليس أمرًا معروفًا", proc.stderr)
        self.assertIn("هل تقصد «list»؟", proc.stderr)

    def test_root_help_is_summary(self):
        proc = _cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("ملخص", proc.stdout)
        self.assertIn("today", proc.stdout)
        self.assertIn("help-ar --all", proc.stdout)

    def test_help_ar_summary_vs_all(self):
        proc = _cli("help-ar")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("المجموعات الثماني", proc.stdout)
        proc = _cli("help-ar", "--all")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("run-policy (تجريبي)", proc.stdout)
        self.assertGreater(len(proc.stdout), 10000)


class TestVersionStatusMetricsScene(unittest.TestCase):
    def test_version_json_shape(self):
        rc, text = _capture(studio.cmd_version, as_json=True)
        self.assertEqual(rc, 0)
        doc = json.loads(text)
        self.assertEqual(doc["version"], studio.VERSION)
        self.assertIn("update", doc)
        self.assertNotIn("remote", doc)

    def test_metrics_outlier_label(self):
        summary = {"available": True, "title": "قناة",
                   "subscribers": 1, "video_count": 2,
                   "latest_video": None,
                   "median_views_latest": 100,
                   "outliers": [{"multiplier": 5, "title": "ضارب",
                                 "views": 500,
                                 "views_per_day": 10,
                                 "fresh": False, "rate_note": ""}],
                   "quota": {"used_today": 3, "studio_cap": 1000}}
        text = metrics_board.format_pre_upload(summary)
        self.assertIn("فيديو طفرة (أعلى بكثير من المعتاد)", text)
        self.assertNotIn("شاذ", text)

    def test_yt_format_videos_hides_fresh_rate(self):
        fresh = [{"title": "جديد", "channel": "ق", "views": 10,
                  "views_per_day": 9999, "url": "u",
                  "published_at": "2999-01-01T00:00:00Z"}]
        text = yt_official.format_videos(fresh)
        self.assertIn("حديث", text)
        self.assertNotIn("9999", text)
        old = [dict(fresh[0], views_per_day=5,
                    published_at="2020-01-01T00:00:00Z")]
        self.assertIn("5/يوم", yt_official.format_videos(old))

    def test_scene_plan_direct_no_filler(self):
        with tempfile.TemporaryDirectory() as td:
            queue = os.path.join(td, "queue.md")
            with open(queue, "w", encoding="utf-8") as f:
                f.write("# طابور\n\n## في الانتظار\n\n"
                        "1. **قصة يتيم** — منشور واحد، بطل صغير "
                        "يبحث عن أمه في السوق الكبير كل صباح\n")
            cfg = json.loads(json.dumps(studio.DEFAULTS))
            cfg["paths"]["queue_file"] = queue
            cfg["paths"]["runs_dir"] = td
            cfg["veo"] = {"balance_units": 500, "cap_units": 50}
            rc, text = _capture(studio.cmd_scene_plan, cfg,
                                story="1", clips=3)
            self.assertEqual(rc, 0, text)
            self.assertNotIn("مشهد 1 من قصة", text)
            self.assertIn("لا يوجد نص قصة", text)


class TestPrePushGateMap(unittest.TestCase):
    def test_new_libs_linked_to_tests(self):
        for lib, module in (
                ("today", "tests.test_today_2026_12"),
                ("argparse_ar", "tests.test_ux_six_2026_12"),
                ("version_info", "tests.test_ux_six_2026_12"),
                ("status_ar", "tests.test_ux_six_2026_12"),
                ("state_unify", "tests.test_state_unify"),
                ("progress", "tests.test_progress"),
                ("check_cache", "tests.test_check_cache")):
            modules, uncovered = pre_push_gate.map_tests(
                STUDIO_DIR, ["lib/%s.py" % lib])
            self.assertIn(module, modules, lib)
            self.assertNotIn("lib/%s.py" % lib, uncovered)


if __name__ == "__main__":
    unittest.main()
