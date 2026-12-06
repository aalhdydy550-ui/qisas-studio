#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار جولة أنماط المشاريع (v0.1.68):

1. الصوت أولًا + حارس الطول فوق 60 ثانية (ai-shorts §6.4).
2. أمر doctor موحَّد — تغطية الإصدار/قاعدة البيانات/الرصيد
   المخزَّن/مفاتيح API الرسمية/مجلدات الإخراج + إيقاف دفعة
   الإنتاج عند error (flow-agent §6.8).
3. أوامر داخلية صغيرة مسماة بأفعال (google-flow-mcp §6.10 +
   §8.3.1): generate-clip / check-job / show-latest /
   build-storyboard / rank-ideas / review-draft.
4. doctor يقترح الأقرب عند خطأ مطبعي في إعداد (shorts §6.14).

بلا شبكة وبلا إنفاق: دوال العمال الآخرين (guard_duration و
start_job وcheck_job وshow_latest وbuild_storyboard و
rank_story_ideas وreview_draft) تُحاكى هنا — فهي واجهات مطلوبة
من عمال آخرين في الجولة نفسها؛ والاختبار يثبت الربط بها
بالأسماء والتوقيعات المتفق عليها بالضبط، لا وجودها.
"""
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio
from lib import balance as balance_lib
from lib import check as check_lib
from lib import concat_mcp
from lib import doctor
from lib import job_registry


def _capture(fn, *args, **kwargs):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = fn(*args, **kwargs)
    return rc, buf.getvalue()


def _run_main_split(argv):
    """شغّل studio.main()؛ ارجع (رمز الخروج، stdout، stderr) منفصلين.

    فصل القناتين مقصود: stdout قناة الآلة (JSON في `schema`)،
    وstderr قناة التشخيص (تحذيرات البيئة — انظر docstring لـ
    _ensure_environment)، فدمجهما يكسر قراءة JSON في بيئة
    متدهورة (عيب CI #363 على v0.1.69: تحذير أدوات الحماية
    الغائبة في حاوية CI أُلحق بـJSON فكسر json.loads).
    """
    buf = io.StringIO()
    err = io.StringIO()
    with mock.patch.object(sys, "argv", argv), \
         mock.patch("sys.stdout", buf), \
         mock.patch("sys.stderr", err), \
         mock.patch.object(studio.license_lib, "record_first_run"), \
         mock.patch.object(studio.license_lib, "commercial_allowed",
                           return_value=(True, "")), \
         mock.patch.object(studio.star_gate_lib, "check_star_gate",
                           return_value=True):
        try:
            rc = studio.main()
        except SystemExit as e:
            return e.code, buf.getvalue(), err.getvalue()
    return rc, buf.getvalue(), err.getvalue()


def _run_main(argv):
    """شغّل studio.main() بالوسائط المعطاة؛ ارجع (رمز الخروج، المخرجات)."""
    rc, out, err = _run_main_split(argv)
    return rc, out + err


def _quick_cfg(td):
    return {"paths": {"runs_dir": os.path.join(td, "runs"),
                      "videos_dir": os.path.join(td, "videos")},
            "video": {"width": 720, "height": 1280, "fps": 30},
            "omniroute": {"model": "m", "fallback_model": "f",
                          "base_url": "http://localhost:20128",
                          "retries": 1, "retry_delay_seconds": 5}}


def _fake_response(status=200):
    resp = mock.MagicMock()
    resp.status = status
    resp.__enter__ = mock.MagicMock(return_value=resp)
    resp.__exit__ = mock.MagicMock(return_value=False)
    return resp


def _fast_run_checks(cfg):
    """run_checks بلا شبكة وبلا shell نظيفة بطيئة (كما في
    test_doctor.py): fc-list + urlopen محاكيان."""
    with mock.patch("lib.doctor.subprocess.run") as run_mock, \
         mock.patch("lib.doctor.urllib.request.urlopen",
                    return_value=_fake_response(200)):
        run_mock.return_value = mock.MagicMock(
            stdout="Noto Naskh Arabic")
        return doctor.run_checks(cfg)


class TestDurationGuardWiring(unittest.TestCase):
    """حارس الطول: الربط بـ guard_duration بالاسم والتوقيع المتفق
    عليهما بالضبط."""

    def test_guard_called_with_exact_signature(self):
        calls = []

        def fake_guard(total_seconds, limit=60.0, allow_long=False):
            calls.append((total_seconds, limit, allow_long))

        with mock.patch.object(check_lib, "guard_duration",
                               fake_guard, create=True):
            studio._guard_total_duration(49.5)
        self.assertEqual(calls, [(49.5, 60.0, False)])

    def test_guard_allow_long_passes_through(self):
        calls = []

        def fake_guard(total_seconds, limit=60.0, allow_long=False):
            calls.append((total_seconds, limit, allow_long))

        with mock.patch.object(check_lib, "guard_duration",
                               fake_guard, create=True):
            studio._guard_total_duration(75.0, allow_long=True)
        self.assertEqual(calls, [(75.0, 60.0, True)])

    def test_guard_error_propagates(self):
        def fake_guard(total_seconds, limit=60.0, allow_long=False):
            raise ValueError(
                "الفيديو %.1f ثانية يتجاوز حد 60 ثانية"
                % total_seconds)

        with mock.patch.object(check_lib, "guard_duration",
                               fake_guard, create=True):
            with self.assertRaises(ValueError) as ctx:
                studio._guard_total_duration(75.0)
        self.assertIn("60", str(ctx.exception))

    def test_guard_real_contract(self):
        # guard_duration موجود فعلًا في lib/check.py (عامل آخر
        # في الجولة نفسها) بالتوقيع المتفق عليه بالضبط — فهذا
        # الاختبار يثبت العقد الحقيقي لا غيابه.
        from lib.check import CheckError
        self.assertTrue(check_lib.guard_duration(49.5))
        self.assertTrue(check_lib.guard_duration(60.0))
        self.assertTrue(check_lib.guard_duration(75.0,
                                                 allow_long=True))
        with self.assertRaises(CheckError) as ctx:
            check_lib.guard_duration(75.0)
        self.assertIn("تتجاوز", str(ctx.exception))
        self.assertIn("60", str(ctx.exception))
        with self.assertRaises(CheckError):
            check_lib.guard_duration("طويل")


class TestQuickVoiceFirst(unittest.TestCase):
    """quick: الصوت أولًا ثم الحارس ثم الصور ثم الريندر."""

    def _run_quick(self, td, durations, guard=None, **kwargs):
        cfg = _quick_cfg(td)
        order = []

        def fake_synth(text, out_path, **kw):
            order.append("voice")
            if "intro.wav" in out_path:
                dur = durations[0]
            elif "chapter.wav" in out_path:
                dur = durations[1]
            else:
                dur = durations[2]
            return {"output": out_path, "duration": dur}

        def fake_image(path, width, height, hue=None, seed=None):
            order.append("image")

        story = {"hook": "هوك", "body": "جسم القصة.",
                 "moral": "العبرة.", "question": "السؤال؟",
                 "source": "test"}
        patches = [
            mock.patch.object(studio, "_quick_llm_story",
                              return_value=story),
            mock.patch.object(studio.long_narration, "synthesize_long",
                              side_effect=fake_synth),
            mock.patch.object(studio.demo, "make_scene_image",
                              side_effect=fake_image),
            mock.patch.object(studio.long_video, "chapter_from_text",
                              return_value={"title": "t"}),
            mock.patch.object(studio.long_video, "build_fast_draft",
                              return_value={"output": "out.mp4",
                                            "duration": 49.0,
                                            "report": {}}),
            mock.patch.object(studio, "_finish_video",
                              return_value="out.mp4"),
        ]
        if guard is not None:
            patches.append(mock.patch.object(
                check_lib, "guard_duration", guard, create=True))
        with mock.patch("sys.stdout", io.StringIO()):
            for p in patches:
                p.start()
            try:
                rc = studio.cmd_quick(cfg, "عنوان تجريبي", **kwargs)
            finally:
                for p in reversed(patches):
                    p.stop()
        return rc, order

    def test_voice_before_images_and_guard_sees_total(self):
        guard_calls = []

        def fake_guard(total_seconds, limit=60.0, allow_long=False):
            guard_calls.append((total_seconds, limit, allow_long))

        with tempfile.TemporaryDirectory() as td:
            rc, order = self._run_quick(td, (12.0, 30.0, 7.0),
                                        guard=fake_guard)
        self.assertEqual(rc, 0)
        self.assertEqual(guard_calls, [(49.0, 60.0, False)])
        first_image = order.index("image")
        self.assertTrue(all(step == "voice"
                            for step in order[:first_image]),
                        "كل الصوت قبل أول صورة: %s" % order)
        self.assertEqual(order.count("voice"), 3)
        self.assertEqual(order.count("image"), 3)

    def test_overlong_stops_before_any_image(self):
        seen = {"images": 0}

        def fake_guard(total_seconds, limit=60.0, allow_long=False):
            raise ValueError(
                "الفيديو %.1f ثانية يتجاوز حد 60 ثانية"
                % total_seconds)

        orig_image = studio.demo.make_scene_image

        def counting_image(path, width, height, hue=None, seed=None):
            seen["images"] += 1
            return orig_image(path, width, height, hue=hue, seed=seed)

        with tempfile.TemporaryDirectory() as td:
            cfg = _quick_cfg(td)
            story = {"hook": "هوك", "body": "جسم.",
                     "moral": "العبرة.", "question": "السؤال؟",
                     "source": "test"}
            with mock.patch.object(studio, "_quick_llm_story",
                                  return_value=story), \
                 mock.patch.object(studio.long_narration,
                                   "synthesize_long",
                                   return_value={"output": "n.wav",
                                                 "duration": 25.0}), \
                 mock.patch.object(studio.demo, "make_scene_image",
                                   side_effect=counting_image), \
                 mock.patch.object(check_lib, "guard_duration",
                                   fake_guard, create=True):
                rc, out = _capture(studio.cmd_quick, cfg,
                                   "عنوان تجريبي")
        self.assertEqual(rc, 1)
        self.assertEqual(seen["images"], 0)
        self.assertIn("60", out)

    def test_allow_long_reaches_guard(self):
        guard_calls = []

        def fake_guard(total_seconds, limit=60.0, allow_long=False):
            guard_calls.append((total_seconds, limit, allow_long))

        with tempfile.TemporaryDirectory() as td:
            rc, _order = self._run_quick(td, (25.0, 30.0, 20.0),
                                         guard=fake_guard,
                                         allow_long=True)
        self.assertEqual(rc, 0)
        self.assertEqual(guard_calls, [(75.0, 60.0, True)])

    def test_dry_run_mentions_guard(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(studio.cmd_quick, _quick_cfg(td),
                               "عنوان تجريبي", dry_run=True)
        self.assertEqual(rc, 0)
        self.assertIn("حارس الطول", out)
        self.assertIn("--allow-long", out)

    def test_quick_help_lists_allow_long(self):
        _rc, out = _run_main(["studio.py", "quick", "--help"])
        self.assertIn("--allow-long", out)


class TestDoctorCoverage(unittest.TestCase):
    """doctor الموحَّد: التغطية الخمس + العدّاد."""

    def test_run_checks_count_is_35_and_covers_five(self):
        # بوابة العتاد (W5، جولة أنماط Mimvox): +1 فحص موارد = 35 — تغيير مقصود.
        checks = _fast_run_checks({})
        self.assertEqual(len(checks), 35)
        names = [c["name"] for c in checks]
        for want in ("إصدار الاستوديو (VERSION)",
                     "قاعدة البيانات (سجل المهام jobs.jsonl)",
                     "الرصيد المخزَّن (Veo)",
                     "مفاتيح API الرسمية (OmniRoute/Groq)",
                     "مفاتيح الإعداد (بلا أخطاء مطبعية)"):
            self.assertIn(want, names)

    def test_fast_mode_skips_only_slow_warn_checks(self):
        # بوابة العتاد (W5، جولة أنماط Mimvox): 35 − فحصان بطيئان = 33 في الوضع السريع — تغيير مقصود.
        checks = _fast_run_checks({})
        fast = doctor.run_checks({}, fast=True)
        self.assertEqual(len(fast), 33)
        names = [c["name"] for c in fast]
        self.assertNotIn(
            "PATH في shell جديدة (piper/ffmpeg/omniroute)", names)
        self.assertNotIn(
            "خادم OmniRoute ‏(127.0.0.1:20128)", names)
        for want in ("إصدار الاستوديو (VERSION)",
                     "قاعدة البيانات (سجل المهام jobs.jsonl)",
                     "الرصيد المخزَّن (Veo)",
                     "مفاتيح API الرسمية (OmniRoute/Groq)",
                     "مفاتيح الإعداد (بلا أخطاء مطبعية)"):
            self.assertIn(want, names)

    def test_version_check_ok_and_bad(self):
        check = doctor._version_check()
        self.assertTrue(check["ok"])
        self.assertIn("0.1.70", check["detail"])
        with tempfile.NamedTemporaryFile(
                "w", suffix=".py", delete=False,
                encoding="utf-8") as f:
            f.write('VERSION = "x"\n')
            path = f.name
        try:
            bad = doctor._version_check(studio_py=path)
        finally:
            os.unlink(path)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["level"], "error")
        self.assertIn("semver", bad["detail"])

    def test_jobs_registry_missing_valid_corrupt(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {"paths": {"runs_dir": td}}
            missing = doctor._jobs_registry_check(cfg)
            self.assertFalse(missing["ok"])
            self.assertEqual(missing["level"], "warn")
            path = os.path.join(td, job_registry.REGISTRY_FILENAME)
            with open(path, "w", encoding="utf-8") as f:
                f.write('{"job_id": "job-1", "status": "done"}\n')
                f.write('{"job_id": "job-2", "status": "done"}\n')
            ok = doctor._jobs_registry_check(cfg)
            self.assertTrue(ok["ok"])
            self.assertIn("2", ok["detail"])
            with open(path, "w", encoding="utf-8") as f:
                f.write('{"job_id": "job-1"}\n')
                f.write('{bad json\n')
                f.write('{"job_id": "job-3"}\n')
            bad = doctor._jobs_registry_check(cfg)
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["level"], "error")
            self.assertIn("سطر 2", bad["detail"])

    def test_stored_balance_missing_fresh_stale(self):
        missing = doctor._stored_balance_check({})
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["level"], "warn")
        self.assertIn("لم تُسجَّل", missing["detail"])
        fresh = doctor._stored_balance_check(
            {"veo": {"balance_units": 100,
                     "updated_at": balance_lib.now_iso_cairo()}})
        self.assertTrue(fresh["ok"])
        self.assertIn("100", fresh["detail"])
        old = (datetime.datetime.now(datetime.timezone.utc)
               - datetime.timedelta(days=10))
        stale = doctor._stored_balance_check(
            {"veo": {"balance_units": 100,
                     "updated_at": balance_lib.now_iso_cairo(old)}})
        self.assertFalse(stale["ok"])
        self.assertEqual(stale["level"], "warn")
        self.assertIn("100", stale["detail"])
        nonnum = doctor._stored_balance_check(
            {"veo": {"balance_units": "كثير"}})
        self.assertFalse(nonnum["ok"])

    def test_official_api_keys_presence_only(self):
        none = doctor._official_api_keys_check(environ={})
        self.assertFalse(none["ok"])
        self.assertEqual(none["level"], "warn")
        ok = doctor._official_api_keys_check(
            environ={"OMNIROUTE_API_KEY": "sk-SECRET-VALUE"})
        self.assertTrue(ok["ok"])
        self.assertIn("OMNIROUTE_API_KEY", ok["detail"])
        self.assertNotIn("sk-SECRET-VALUE", ok["detail"])
        ok2 = doctor._official_api_keys_check(
            environ={"GROQ_API_KEY": "gsk-x"})
        self.assertTrue(ok2["ok"])


class TestDoctorSuggestsNearest(unittest.TestCase):
    """doctor يقترح الأقرب عند خطأ مطبعي في إعداد (shorts §6.14)."""

    def test_typo_suggests_nearest_setting(self):
        check = doctor._config_keys_check(
            {"paths": {"videos_dr": "x", "runs_dir": "y"}})
        self.assertFalse(check["ok"])
        self.assertEqual(check["level"], "warn")
        self.assertIn("paths.videos_dr", check["detail"])
        self.assertIn("هل تقصد", check["detail"])
        self.assertIn("paths.videos_dir", check["detail"])

    def test_top_level_typo_suggests_nearest(self):
        check = doctor._config_keys_check(
            {"vedio": {"width": 720}})
        self.assertFalse(check["ok"])
        self.assertIn("هل تقصد", check["detail"])
        self.assertIn("video.width", check["detail"])

    def test_unknown_with_no_close_match_names_problem(self):
        check = doctor._config_keys_check({"zzzzqq": 1})
        self.assertFalse(check["ok"])
        self.assertIn("zzzzqq", check["detail"])
        self.assertIn("لا يوجد إعداد قريب", check["detail"])

    def test_clean_config_passes(self):
        check = doctor._config_keys_check(
            {"video": {"width": 720, "height": 1280},
             "paths": {"videos_dir": "x", "runs_dir": "y"},
             "veo": {"balance_units": 10}})
        self.assertTrue(check["ok"])

    def test_known_keys_include_example_and_veo(self):
        known = doctor._known_config_keys()
        for key in ("paths.videos_dir", "paths.runs_dir",
                    "video.width", "omniroute.model",
                    "veo.balance_units", "veo.cap_units",
                    "narration.voice"):
            self.assertIn(key, known)


class TestDoctorGate(unittest.TestCase):
    """بوابة doctor: توقف دفعة الإنتاج عند error (flow-agent §6.8)."""

    def _ok_check(self, name="فحص"):
        return {"name": name, "ok": True, "level": "error",
                "detail": "سليم", "fix": ""}

    def _err_check(self, name="ffmpeg (أساسي للريندر)"):
        return {"name": name, "ok": False, "level": "error",
                "detail": "غير موجود في PATH",
                "fix": "sudo apt-get install -y ffmpeg"}

    def test_gate_open_when_no_errors(self):
        with mock.patch.object(
                doctor, "run_checks",
                return_value=[self._ok_check()]), \
             mock.patch.object(studio.license_lib, "doctor_check",
                               return_value=self._ok_check("الترخيص")):
            self.assertEqual(studio._doctor_gate({}), [])

    def test_gate_closed_on_error(self):
        with mock.patch.object(
                doctor, "run_checks",
                return_value=[self._ok_check(), self._err_check()]), \
             mock.patch.object(studio.license_lib, "doctor_check",
                               return_value=self._ok_check("الترخيص")):
            errors = studio._doctor_gate({})
        self.assertEqual(len(errors), 1)
        self.assertIn("ffmpeg", studio._doctor_gate_error(errors))

    def test_gate_ignores_warnings(self):
        warn = {"name": "تحذير", "ok": False, "level": "warn",
                "detail": "اختياري", "fix": ""}
        with mock.patch.object(
                doctor, "run_checks",
                return_value=[self._ok_check(), warn]), \
             mock.patch.object(studio.license_lib, "doctor_check",
                               return_value=self._ok_check("الترخيص")):
            self.assertEqual(studio._doctor_gate({}), [])

    def _daily_cfg(self, td):
        queue = os.path.join(td, "queue.md")
        with open(queue, "w", encoding="utf-8") as f:
            f.write("## في الانتظار\n")
        return {"paths": {"queue_file": queue,
                          "videos_dir": os.path.join(td, "videos"),
                          "runs_dir": os.path.join(td, "runs")}}

    def test_daily_execute_stopped_by_gate(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = self._daily_cfg(td)
            with mock.patch.object(
                    doctor, "run_checks",
                    return_value=[self._err_check()]), \
                 mock.patch.object(studio.license_lib, "doctor_check",
                                   return_value=self._ok_check("الترخيص")), \
                 mock.patch.object(studio.daily, "plan_daily",
                                   return_value={"slot": "morning"}), \
                 mock.patch.object(studio.daily, "execute_daily",
                                   return_value=(0, {})) as exec_daily:
                rc, out = _capture(studio.cmd_daily, cfg,
                                   slot="morning", execute=True)
            self.assertEqual(rc, doctor.DOCTOR_FAIL_EXIT)
            self.assertIn("توقفت الدفعة", out)
            self.assertIn("ffmpeg", out)
            exec_daily.assert_not_called()

    def test_daily_execute_proceeds_when_gate_open(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = self._daily_cfg(td)
            with mock.patch.object(
                    doctor, "run_checks",
                    return_value=[self._ok_check()]), \
                 mock.patch.object(studio.license_lib, "doctor_check",
                                   return_value=self._ok_check("الترخيص")), \
                 mock.patch.object(studio.daily, "plan_daily",
                                   return_value={"slot": "morning"}), \
                 mock.patch.object(studio.daily, "execute_daily",
                                   return_value=(0, {})) as exec_daily:
                rc, _out = _capture(studio.cmd_daily, cfg,
                                    slot="morning", execute=True)
            self.assertEqual(rc, 0)
            exec_daily.assert_called_once()

    def test_batch_execute_stopped_by_gate(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = self._daily_cfg(td)
            plan_path = os.path.join(td, "plan.json")
            with open(plan_path, "w", encoding="utf-8") as f:
                json.dump({"name": "دفعة", "tasks": []}, f)
            with mock.patch.object(
                    doctor, "run_checks",
                    return_value=[self._err_check()]), \
                 mock.patch.object(studio.license_lib, "doctor_check",
                                   return_value=self._ok_check("الترخيص")), \
                 mock.patch.object(studio.batch_lib,
                                   "plan_batch_from_json",
                                   return_value={"stories": []}), \
                 mock.patch.object(studio.batch_lib, "execute_batch",
                                   return_value=(0, {})) as exec_batch:
                rc, out = _capture(studio.cmd_batch, cfg,
                                   execute=True, from_json=plan_path)
            self.assertEqual(rc, doctor.DOCTOR_FAIL_EXIT)
            self.assertIn("توقفت الدفعة", out)
            exec_batch.assert_not_called()

    def test_batch_dry_run_not_gated(self):
        # الوضع التجريبي بلا تنفيذ: البوابة لا تُفحص أصلًا.
        with tempfile.TemporaryDirectory() as td:
            cfg = self._daily_cfg(td)
            with mock.patch.object(
                    doctor, "run_checks",
                    side_effect=AssertionError("must not run")), \
                 mock.patch.object(studio.batch_lib, "plan_batch",
                                   return_value={"stories": []}), \
                 mock.patch.object(studio.batch_lib, "format_plan",
                                   return_value="خطة"):
                rc, _out = _capture(studio.cmd_batch, cfg)
            self.assertEqual(rc, 0)

    def _run_queue_cfg(self, td):
        """طابور فيه قصة جاهزة واحدة (العنزة — مشروع anza-part1)."""
        cfg = self._daily_cfg(td)
        cfg["openmontage"] = {"projects_dir":
                              os.path.join(td, "projects")}
        with open(cfg["paths"]["queue_file"], "w",
                  encoding="utf-8") as f:
            f.write("## في الانتظار\n\n"
                    "4. **العنزة المباركة** — أولى.\n")
        os.makedirs(os.path.join(td, "projects", "anza-part1"))
        return cfg

    def test_run_queue_stopped_by_gate(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = self._run_queue_cfg(td)
            with mock.patch.object(
                    doctor, "run_checks",
                    return_value=[self._err_check()]), \
                 mock.patch.object(studio.license_lib, "doctor_check",
                                   return_value=self._ok_check("الترخيص")), \
                 mock.patch.object(studio, "cmd_run",
                                   return_value=0) as run:
                rc, out = _capture(studio.cmd_run_queue, cfg)
            self.assertEqual(rc, doctor.DOCTOR_FAIL_EXIT)
            self.assertIn("توقفت الدفعة", out)
            self.assertIn("ffmpeg", out)
            run.assert_not_called()
            self.assertFalse(os.path.exists(
                os.path.join(td, "runs")))

    def test_run_queue_proceeds_when_gate_open(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = self._run_queue_cfg(td)
            with mock.patch.object(
                    doctor, "run_checks",
                    return_value=[self._ok_check()]), \
                 mock.patch.object(studio.license_lib, "doctor_check",
                                   return_value=self._ok_check("الترخيص")), \
                 mock.patch.object(studio, "cmd_run",
                                   return_value=0) as run:
                rc, _out = _capture(studio.cmd_run_queue, cfg)
            self.assertEqual(rc, 0)
            run.assert_called_once()
            self.assertEqual(run.call_args.args[1:3],
                             ("anza", "anza-part1"))

    def test_run_queue_dry_run_not_gated(self):
        # الوضع التجريبي بلا تنفيذ: البوابة لا تُفحص أصلًا.
        with tempfile.TemporaryDirectory() as td:
            cfg = self._run_queue_cfg(td)
            with mock.patch.object(
                    doctor, "run_checks",
                    side_effect=AssertionError("must not run")):
                rc, _out = _capture(studio.cmd_run_queue, cfg,
                                    dry_run=True)
            self.assertEqual(rc, 0)


class TestInternalTools(unittest.TestCase):
    """الأدوات الداخلية الست: العقود والربط بدوال العمال."""

    def test_list_tools_has_six_verbs(self):
        tools = concat_mcp.list_tools()
        self.assertEqual(
            [t["name"] for t in tools],
            ["generate-clip", "check-job", "show-latest",
             "build-storyboard", "rank-ideas", "review-draft"])
        for tool in tools:
            self.assertTrue(tool["description"])
            self.assertTrue(tool["args"])

    def test_call_tool_unknown_and_missing_arg(self):
        with self.assertRaises(concat_mcp.ConcatError) as ctx:
            concat_mcp.call_tool("no-such-tool")
        self.assertIn("غير معروفة", str(ctx.exception))
        with self.assertRaises(concat_mcp.ConcatError) as ctx:
            concat_mcp.call_tool("generate-clip")
        self.assertIn("prompt", str(ctx.exception))

    def test_generate_clip_calls_start_job_exactly(self):
        # التوقيع الفعلي (جولة الأنماط): start_job(kind, payload)
        # — kind="video" وحمولة قاموس؛ ويرجع job_id سلسلة.
        stub = mock.Mock(return_value="job-1")
        with mock.patch.object(job_registry, "start_job", stub,
                               create=True):
            result = concat_mcp.call_tool(
                "generate-clip", prompt="قصة عن النجار")
        self.assertEqual(result, "job-1")
        stub.assert_called_once_with(
            "video", {"prompt": "قصة عن النجار", "aspect": "9:16",
                      "duration_seconds": 8})

    def test_check_job_calls_check_job_with_45s_default(self):
        stub = mock.Mock(return_value={"job_id": "j1",
                                       "status": "done"})
        with mock.patch.object(job_registry, "check_job", stub,
                               create=True):
            concat_mcp.call_tool("check-job", job_id="j1")
        stub.assert_called_once_with("j1", wait_seconds=45)
        stub.reset_mock()
        with mock.patch.object(job_registry, "check_job", stub,
                               create=True):
            concat_mcp.call_tool("check-job", job_id="j1",
                                 wait_seconds=10)
        stub.assert_called_once_with("j1", wait_seconds=10)

    def test_show_latest_calls_show_latest(self):
        stub = mock.Mock(return_value={"kind": "clip",
                                       "path": "x.mp4"})
        with mock.patch.object(job_registry, "show_latest", stub,
                               create=True):
            concat_mcp.call_tool("show-latest")
        stub.assert_called_once_with(kind=None)
        stub.reset_mock()
        with mock.patch.object(job_registry, "show_latest", stub,
                               create=True):
            concat_mcp.call_tool("show-latest", kind="clip")
        stub.assert_called_once_with(kind="clip")

    def test_build_storyboard_normalizes_shots(self):
        shots = [
            {"frame_prompt": "f1", "motion_prompt": "m1",
             "narrator_text": "n1", "duration_seconds": 10,
             "extra": "ignored"},
            {"frame_prompt": "f2", "motion_prompt": "m2",
             "narrator_text": "n2", "duration_seconds": 12},
        ]
        import lib.scene_plan as scene_plan
        stub = mock.Mock(return_value=shots)
        with mock.patch.object(scene_plan, "build_storyboard", stub,
                               create=True):
            result = concat_mcp.call_tool(
                "build-storyboard", brief="قصة قصيرة")
        stub.assert_called_once_with("قصة قصيرة", target_seconds=50)
        # القاموس يُنسخ كاملًا (الحقول الأربعة + أي إضافي
        # مثل shot/first_frame) بعد التحقق من الأربعة.
        self.assertEqual(result, shots)

    def test_build_storyboard_rejects_shot_missing_field(self):
        import lib.scene_plan as scene_plan
        stub = mock.Mock(return_value=[{"frame_prompt": "f1"}])
        with mock.patch.object(scene_plan, "build_storyboard", stub,
                               create=True):
            with self.assertRaises(concat_mcp.ConcatError) as ctx:
                concat_mcp.call_tool("build-storyboard",
                                     brief="قصة قصيرة")
        self.assertIn("motion_prompt", str(ctx.exception))

    def test_rank_ideas_calls_rank_story_ideas(self):
        # lib/story_picker.py موجود فعلًا (عامل آخر في الجولة)
        # — بلا حقن موديول وهمي.
        import lib.story_picker as story_picker
        stub = mock.Mock(return_value=["b", "a"])
        with mock.patch.object(story_picker, "rank_story_ideas", stub,
                               create=True):
            result = concat_mcp.call_tool("rank-ideas",
                                          ideas=["a", "b"])
        self.assertEqual(result, ["b", "a"])
        stub.assert_called_once_with(["a", "b"])

    def test_worker_error_becomes_arabic_concat_error(self):
        # خطأ العامل (JobRegistryError عربي) يتحول إلى
        # ConcatError بالرسالة نفسها — بلا تتبّع مكدس في CLI.
        stub = mock.Mock(
            side_effect=job_registry.JobRegistryError(
                "مدة الكليب غير مدعومة: 7 (المدعوم: 4/6/8/10 ثوانٍ)"))
        with mock.patch.object(job_registry, "start_job", stub,
                               create=True):
            with self.assertRaises(concat_mcp.ConcatError) as ctx:
                concat_mcp.call_tool("generate-clip", prompt="قصة",
                                     duration_seconds=7)
        self.assertIn("مدة الكليب غير مدعومة", str(ctx.exception))

    def test_review_draft_calls_review_draft(self):
        import lib.publish_guard as publish_guard
        stub = mock.Mock(return_value={"draft_id": "d1",
                                       "decision": "approve"})
        with mock.patch.object(publish_guard, "review_draft", stub,
                               create=True):
            result = concat_mcp.call_tool(
                "review-draft", draft_id="d1", decision="approve",
                note="تمام")
        stub.assert_called_once_with("d1", "approve", note="تمام")
        self.assertEqual(result["decision"], "approve")

    def test_review_draft_rejects_bad_decision_before_call(self):
        import lib.publish_guard as publish_guard
        stub = mock.Mock()
        with mock.patch.object(publish_guard, "review_draft", stub,
                               create=True):
            with self.assertRaises(concat_mcp.ConcatError):
                concat_mcp.call_tool("review-draft", draft_id="d1",
                                     decision="maybe")
        stub.assert_not_called()

    def test_missing_interface_still_loud_if_worker_absent(self):
        # إن غابت دالة عامل مستقبلًا (حذف/تراجع): الخطأ يسمّي
        # الواجهة المطلوبة بدل فشل صامت. يُحاكى بغياب مؤقت
        # لـ rank_story_ideas عن الموديول الحقيقي.
        import lib.story_picker as story_picker
        real = story_picker.rank_story_ideas
        try:
            delattr(story_picker, "rank_story_ideas")
            with self.assertRaises(concat_mcp.ConcatError) as ctx:
                concat_mcp.call_tool("rank-ideas",
                                     ideas=[{"title": "أ"}])
        finally:
            story_picker.rank_story_ideas = real
        self.assertIn("واجهة مطلوبة", str(ctx.exception))
        self.assertIn("rank_story_ideas", str(ctx.exception))


class TestSmallVerbCommands(unittest.TestCase):
    """أوامر CLI الستة: تحليل الوسائط + المخرجات."""

    def test_commands_in_schema(self):
        # عقد `schema`: JSON على stdout فقط؛ تحذيرات البيئة على
        # stderr لا تُقرأ ضمنه (عيب CI #363: تحذير أدوات الحماية
        # الغائبة في حاوية CI كان يُلحق بـJSON فيكسر json.loads).
        _rc, out, _err = _run_main_split(["studio.py", "schema"])
        doc = json.loads(out)
        names = [c["name"] for c in doc["commands"]]
        for want in ("generate-clip", "check-job", "show-latest",
                     "build-storyboard", "rank-ideas", "review-draft"):
            self.assertIn(want, names)

    def test_schema_is_readonly_command(self):
        # `schema` قراءة فقط: بلا استرداد بيئة ولا فحص أدوات حماية
        # ولا تشغيل خادم — وإلا كسر تحذير البيئة JSON في حاوية
        # نظيفة (عيب CI #363).
        self.assertIn("schema", studio._READONLY_COMMANDS)

    def test_help_lists_each_commands_flags(self):
        cases = [
            ("generate-clip", ["--prompt", "--aspect",
                               "--duration-seconds"]),
            ("check-job", ["--job-id", "--wait-seconds"]),
            ("show-latest", ["--kind"]),
            ("build-storyboard", ["--brief", "--target-seconds"]),
            ("rank-ideas", ["--ideas-file"]),
            ("review-draft", ["--draft-id", "--decision", "--note"]),
        ]
        for cmd, flags in cases:
            with self.subTest(cmd=cmd):
                _rc, out = _run_main(["studio.py", cmd, "--help"])
                for flag in flags:
                    self.assertIn(flag, out)

    def test_generate_clip_cmd_prints_job(self):
        stub = mock.Mock(return_value="job-9")
        with mock.patch.object(job_registry, "start_job", stub,
                               create=True):
            rc, out = _capture(studio.cmd_generate_clip,
                               "قصة عن النجار")
        self.assertEqual(rc, 0)
        self.assertIn("job-9", out)

    def test_check_job_cmd_prints_status(self):
        stub = mock.Mock(return_value={"job_id": "j1",
                                       "status": "done"})
        with mock.patch.object(job_registry, "check_job", stub,
                               create=True):
            rc, out = _capture(studio.cmd_check_job, "j1")
        self.assertEqual(rc, 0)
        self.assertIn("done", out)

    def test_show_latest_cmd_empty(self):
        stub = mock.Mock(return_value=None)
        with mock.patch.object(job_registry, "show_latest", stub,
                               create=True):
            rc, out = _capture(studio.cmd_show_latest)
        self.assertEqual(rc, 0)
        self.assertIn("لا مخرجات بعد", out)

    def test_build_storyboard_cmd_prints_shots(self):
        import lib.scene_plan as scene_plan
        shots = [{"frame_prompt": "غابة", "motion_prompt": "دفع بطيء",
                  "narrator_text": "كان يا ما كان",
                  "duration_seconds": 25}]
        stub = mock.Mock(return_value=shots)
        with mock.patch.object(scene_plan, "build_storyboard", stub,
                               create=True):
            rc, out = _capture(studio.cmd_build_storyboard,
                               "قصة قصيرة")
        self.assertEqual(rc, 0)
        self.assertIn("الستوريبورد: 1 لقطة", out)
        self.assertIn("غابة", out)
        self.assertIn("كان يا ما كان", out)

    def test_rank_ideas_cmd_reads_json_file(self):
        import lib.story_picker as story_picker
        stub = mock.Mock(return_value=["ب", "أ"])
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ideas.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump([{"title": "أ"}, {"title": "ب"}], f,
                          ensure_ascii=False)
            with mock.patch.object(story_picker, "rank_story_ideas",
                                   stub, create=True):
                rc, out = _capture(studio.cmd_rank_ideas,
                                   ideas_file=path)
        self.assertEqual(rc, 0)
        self.assertIn("1) ب", out)
        self.assertIn("2) أ", out)

    def test_rank_ideas_cmd_missing_file_is_error(self):
        rc, out = _capture(studio.cmd_rank_ideas,
                           ideas_file="/tmp/no-such-ideas.json")
        self.assertEqual(rc, 1)
        self.assertIn("تعذّرت قراءة ملف الأفكار", out)

    def test_review_draft_cmd_prints_decision(self):
        import lib.publish_guard as publish_guard
        stub = mock.Mock(return_value={"draft_id": "d1",
                                       "decision": "fix"})
        with mock.patch.object(publish_guard, "review_draft", stub,
                               create=True):
            rc, out = _capture(studio.cmd_review_draft, "d1", "fix",
                               note="أصلح الهوك")
        self.assertEqual(rc, 0)
        self.assertIn("d1", out)
        self.assertIn("fix", out)

    def test_cmd_worker_error_returns_1_with_arabic_message(self):
        # مدة غير مدعومة (7) يرفضها العامل الحقيقي برسالة
        # عربية — الأمر يرجع 1 بها بلا تتبّع مكدس.
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(job_registry, "_default_runs_dir",
                                   return_value=td):
                rc, out = _capture(studio.cmd_generate_clip, "قصة",
                                   duration_seconds=7)
        self.assertEqual(rc, 1)
        self.assertIn("مدة الكليب غير مدعومة", out)


class TestRealWorkerBinding(unittest.TestCase):
    """ربط حقيقي بدوال العمال (بلا محاكاة) — يثبت أن الأسماء
    والتوقيعات المتفق عليها تعمل فعلًا بعد تسليم العمال.
    الكتابة معزولة في مجلد runs مؤقت (بلا لمس runs الحقيقي)."""

    def test_real_generate_then_check_job(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(job_registry, "_default_runs_dir",
                                   return_value=td):
                job_id = concat_mcp.call_tool(
                    "generate-clip", prompt="قصة عن النجار الأمين")
                self.assertTrue(job_id.startswith("job-"))
                status = concat_mcp.call_tool(
                    "check-job", job_id=job_id, wait_seconds=0)
                self.assertEqual(status["job_id"], job_id)
                self.assertEqual(status["status"], "queued")
                self.assertTrue(status["timed_out"])
                latest = concat_mcp.call_tool("show-latest")
                self.assertIsNone(latest)

    def test_real_build_storyboard_sums_to_target(self):
        board = concat_mcp.call_tool(
            "build-storyboard",
            brief="قصة قصيرة عن نجار أمين يعيد مالًا ضائعًا "
                  "لصاحبه فيتعلم أهل القرية الأمانة.")
        self.assertTrue(len(board) >= 1)
        total = 0
        for shot in board:
            for field in ("frame_prompt", "motion_prompt",
                          "narrator_text", "duration_seconds"):
                self.assertIn(field, shot)
            total += shot["duration_seconds"]
        self.assertAlmostEqual(total, 50, places=6)

    def test_real_rank_ideas(self):
        scores_a = {"معضلة أخلاقية": 5, "عبرة": 5, "مكان مألوف": 4,
                    "شخصية يُتعاطف معها": 5, "التفاتة": 4}
        scores_b = {"معضلة أخلاقية": 4, "عبرة": 4, "مكان مألوف": 3,
                    "شخصية يُتعاطف معها": 4, "التفاتة": 3}
        ranked = concat_mcp.call_tool(
            "rank-ideas",
            ideas=[{"title": "النجار الأمين", "scores": scores_a},
                   {"title": "بئر النداء", "scores": scores_b}])
        self.assertEqual(len(ranked), 2)
        for entry in ranked:
            for field in ("rank", "title", "total", "reason"):
                self.assertIn(field, entry)
        totals = [e["total"] for e in ranked]
        self.assertEqual(totals, sorted(totals, reverse=True))
        self.assertEqual(ranked[0]["title"], "النجار الأمين")
        self.assertEqual(ranked[0]["total"], 23)

    def test_real_review_draft_approve_and_reject(self):
        import lib.publish_guard as publish_guard
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(publish_guard,
                                   "default_runs_dir",
                                   return_value=td):
                approved = concat_mcp.call_tool(
                    "review-draft", draft_id="d1",
                    decision="approve", note="تمام")
                self.assertEqual(approved["decision"], "approve")
                self.assertEqual(approved["status"], "approved")
                rejected = concat_mcp.call_tool(
                    "review-draft", draft_id="d2",
                    decision="reject", note="الهوك ضعيف")
                self.assertEqual(rejected["decision"], "reject")
                self.assertEqual(rejected["status"], "rejected")
                # الرفض بلا enforce_blocking: تحذير مسجَّل لا منع.
                self.assertFalse(rejected["blocking"])


if __name__ == "__main__":
    unittest.main()
