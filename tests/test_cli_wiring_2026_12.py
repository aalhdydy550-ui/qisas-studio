#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات توصيلة CLI لسبعة أوامر (جولة اختبار كامل v0.1.68).

الأوامر: ``debug-config`` و``ab-results`` (بلا أي اختبار يذكرهما
من قبل) و``clean-audio`` و``karaoke-ass`` و``tiktok-bundle`` و
``tiktok-long`` و``tiktok-status`` (دوالّها مختبَرة لكن توصيلة
CLI — التسجيل في ``--help``/المخطط وتمرير الوسائط — بلا اختبار).

طبقتان، بلا أي تعديل لكود إنتاجي وبلا شبكة وبلا ريندر وبلا رفع:
1. عملية فرعية عبر نقطة دخول CLI الحقيقية
   (``python3 studio.py <الأمر> ...``): التسجيل في ``--help``،
   و``--help`` لكل أمر، والوسائط المفقودة (خروج 2 من argparse)،
   والاستدعاءات الآمنة/المصغّرة (تجريبي أو ملف دخل مفقود).
2. توصيلة التوزيع داخل العملية: ``studio.main()`` مع محاكاة
   (mock) لدالة الأمر، للتأكد أن الوسائط المحلَّلة تصل إلى
   الدالة كما هي — فكسرٌ في التسجيل أو التمرير يكشفه الاختبار.

ملحوظة: ``ab-results`` بلا ``--ab-file`` يقرأ أحدث سجل في
``runs/`` ويحاول جلب مشاهدات يوتيوب عبر الشبكة، لذا لا يُستدعى
بلا وسائط هنا؛ يُغطّى بملف سجل مفقود (خروج 1) وباستدعاء
مباشر لـ``cmd_ab_results`` مع محاكاة الجلب.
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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio

STUDIO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO_PY = os.path.join(STUDIO_ROOT, "studio.py")

COMMANDS = (
    "debug-config",
    "ab-results",
    "clean-audio",
    "karaoke-ass",
    "tiktok-bundle",
    "tiktok-long",
    "tiktok-status",
)

# وسائط يتوقع ظهورها في ``<أمر> --help`` لكل أمر.
HELP_FLAGS = {
    "debug-config": ("--profile", "--set"),
    "ab-results": ("--ab-file",),
    "clean-audio": ("--input", "--out", "--threshold", "--margin",
                    "--force"),
    "karaoke-ass": ("--audio", "--out", "--model", "--max-chars",
                    "--lang"),
    "tiktok-bundle": ("--video", "--title", "--caption", "--moral",
                      "--out-dir", "--dry-run"),
    "tiktok-long": ("--video-a", "--video-b", "--title",
                    "--max-seconds", "--dry-run"),
    "tiktok-status": (),
}


def _approval_env():
    """بيئة موافقة معزولة تسمح بالنشر (إصلاح CI #494).

    بوابة الموافقة تقرأ ``~/.qisas-studio/approval.json``؛
    محليًا مستوى المستخدم custom يسمح بـpublish_tiktok فيصل
    tiktok-bundle إلى فحص الملف، أما في CI نظيف الـHOME
    فالافتراضي ask فيُحجب الأمر قبل فحص «ملف الفيديو غير
    موجود» ويفشل الاختبار. العزل هنا يجعل النتيجة واحدة في
    البيئتين ولا يمس إعداد المستخدم الحقيقي.
    """
    approval_dir = tempfile.mkdtemp(prefix="cli-wiring-approval-")
    with open(os.path.join(approval_dir, "approval.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"level": "custom",
                   "custom": {"publish_tiktok": "allow",
                              "publish_youtube": "allow",
                              "publish_facebook": "allow",
                              "publish": "allow"},
                   "grants": [], "mode": "normal", "drafts": [],
                   "settings_version": 1}, fh)
    env = dict(os.environ)
    env["QISAS_APPROVAL_DIR"] = approval_dir
    env["QISAS_APPROVAL_RUNS_DIR"] = tempfile.mkdtemp(
        prefix="cli-wiring-runs-")
    return env


def _run_cli(args, timeout=120):
    """شغّل نقطة دخول CLI الحقيقية، وارجع العملية الفرعية."""
    return subprocess.run(
        [sys.executable, STUDIO_PY] + list(args),
        cwd=STUDIO_ROOT, capture_output=True, text=True,
        timeout=timeout, env=_approval_env())


def _combined(proc):
    return (proc.stdout or "") + (proc.stderr or "")


class TestCliWiringHelp(unittest.TestCase):
    """التسجيل: الأوامر السبعة في ``--help`` ولكل منها ``--help``."""

    def test_all_seven_commands_listed_in_top_help(self):
        proc = _run_cli(["help-ar","--all"])
        self.assertEqual(proc.returncode, 0, _combined(proc)[-500:])
        for cmd in COMMANDS:
            self.assertIn(cmd, proc.stdout,
                          "الأمر %s غير مسجَّل في --help" % cmd)

    def test_each_command_help_exits_zero_and_lists_its_flags(self):
        for cmd, flags in HELP_FLAGS.items():
            with self.subTest(cmd=cmd):
                proc = _run_cli([cmd, "--help"])
                self.assertEqual(proc.returncode, 0,
                                 _combined(proc)[-500:])
                for flag in flags:
                    self.assertIn(flag, proc.stdout,
                                  "%s: الراية %s غائبة من --help"
                                  % (cmd, flag))

    def test_unknown_flag_is_argparse_error_not_crash(self):
        # تُوفَّر الوسائط المطلوبة حتى يصل argparse إلى الراية
        # المجهولة (وإلا أبلغ عن المفقود أولًا).
        required = {
            "clean-audio": ["--input", "x.wav", "--out", "y.wav"],
            "karaoke-ass": ["--audio", "x.wav", "--out", "y.ass"],
            "tiktok-bundle": ["--video", "x.mp4", "--title", "t"],
            "tiktok-long": ["--video-a", "a.mp4", "--video-b",
                            "b.mp4", "--title", "t"],
        }
        for cmd in COMMANDS:
            with self.subTest(cmd=cmd):
                proc = _run_cli([cmd] + required.get(cmd, [])
                                + ["--no-such-flag-xyz"])
                self.assertEqual(proc.returncode, 2,
                                 _combined(proc)[-500:])
                self.assertIn("وسيط غير معروف",
                              _combined(proc))
                self.assertNotIn("Traceback", _combined(proc))


class TestCliWiringMissingArgs(unittest.TestCase):
    """الوسائط المطلوبة: غيابها خروج 2 برسالة argparse، بلا انهيار."""

    def test_missing_required_args_exit_2(self):
        cases = [
            ("clean-audio", []),
            ("karaoke-ass", []),
            ("tiktok-bundle", []),
            ("tiktok-long", []),
            ("clean-audio", ["--input", "x.wav"]),
            ("karaoke-ass", ["--audio", "x.wav"]),
            ("tiktok-bundle", ["--video", "x.mp4"]),
            ("tiktok-long", ["--video-a", "a.mp4", "--video-b",
                             "b.mp4"]),
        ]
        for cmd, args in cases:
            with self.subTest(cmd=cmd, args=args):
                proc = _run_cli([cmd] + args)
                self.assertEqual(proc.returncode, 2,
                                 _combined(proc)[-500:])
                self.assertIn("ينقص وسيط مطلوب", _combined(proc))
                self.assertNotIn("Traceback", _combined(proc))


class TestApprovalIsolation(unittest.TestCase):
    """انحدار CI #494: بيئة الاختبار لا تعتمد على approval.json
    المستخدم المحلي — المعزولة تسمح بالنشر، والفارغة (ask
    الافتراضي في CI نظيف) تحجب قبل فحص الملف."""

    def test_isolated_approval_env_allows_publish_tiktok(self):
        from lib import approval as approval_lib
        env = _approval_env()
        gate = approval_lib.ApprovalGate(
            config_dir=env["QISAS_APPROVAL_DIR"],
            runs_directory=env["QISAS_APPROVAL_RUNS_DIR"])
        self.assertEqual(gate.check("publish_tiktok"), "allow")

    def test_empty_approval_dir_defaults_to_ask(self):
        from lib import approval as approval_lib
        with tempfile.TemporaryDirectory() as tmp:
            gate = approval_lib.ApprovalGate(
                config_dir=tmp, runs_directory=tmp)
            self.assertEqual(gate.check("publish_tiktok"), "ask")


class TestCliWiringSafeRuns(unittest.TestCase):
    """استدعاءات آمنة/مصغّرة عبر CLI الحقيقي (بلا ريندر وبلا شبكة
    وبلا كتابة خارج مجلد مؤقت)."""

    def test_debug_config_exits_zero(self):
        proc = _run_cli(["debug-config"])
        self.assertEqual(proc.returncode, 0, _combined(proc)[-500:])
        self.assertIn("البروفايل", proc.stdout)

    def test_debug_config_unknown_profile_exits_2(self):
        proc = _run_cli(["debug-config", "--profile",
                         "no-such-profile"])
        self.assertEqual(proc.returncode, 2, _combined(proc)[-500:])
        self.assertIn("غير موجود", _combined(proc))

    def test_debug_config_set_override_passes_through(self):
        proc = _run_cli(["debug-config", "--set", "effort=high"])
        self.assertEqual(proc.returncode, 0, _combined(proc)[-500:])
        self.assertIn("effort", proc.stdout)

    def test_tiktok_status_exits_zero_read_only(self):
        proc = _run_cli(["tiktok-status"])
        self.assertEqual(proc.returncode, 0, _combined(proc)[-500:])
        self.assertIn("@qisaswaebareg", proc.stdout)
        self.assertIn("طريقة الرفع", proc.stdout)

    def test_ab_results_missing_record_file_exits_1(self):
        proc = _run_cli(["ab-results", "--ab-file",
                         "/tmp/no-such-ab-record-2026-12.json"])
        self.assertEqual(proc.returncode, 1, _combined(proc)[-500:])
        self.assertIn("لا يوجد سجل اختبار A/B", _combined(proc))
        self.assertNotIn("Traceback", _combined(proc))

    def test_tiktok_bundle_dry_run_exits_zero_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "bundle")
            proc = _run_cli(["tiktok-bundle", "--video",
                             "/tmp/nope-video-2026-12.mp4",
                             "--title", "عنوان اختبار التوصيلة",
                             "--caption", "قصة اختبار",
                             "--moral", "العبرة اختبار",
                             "--out-dir", out_dir, "--dry-run"])
            self.assertEqual(proc.returncode, 0,
                             _combined(proc)[-500:])
            self.assertIn("عنوان اختبار التوصيلة", proc.stdout)
            self.assertIn("عدد حروف الكابشن", proc.stdout)
            self.assertFalse(os.path.exists(out_dir),
                             "وضع --dry-run يجب ألا يكتب أي ملف")

    def test_tiktok_bundle_missing_video_exits_1(self):
        proc = _run_cli(["tiktok-bundle", "--video",
                         "/tmp/nope-video-2026-12.mp4",
                         "--title", "عنوان اختبار التوصيلة"])
        self.assertEqual(proc.returncode, 1, _combined(proc)[-500:])
        self.assertIn("ملف الفيديو غير موجود", _combined(proc))
        self.assertNotIn("Traceback", _combined(proc))

    def test_tiktok_long_dry_run_missing_videos_exits_1(self):
        proc = _run_cli(["tiktok-long", "--video-a",
                         "/tmp/nope-a-2026-12.mp4", "--video-b",
                         "/tmp/nope-b-2026-12.mp4",
                         "--title", "عنوان اختبار التوصيلة",
                         "--dry-run"])
        self.assertEqual(proc.returncode, 1, _combined(proc)[-500:])
        self.assertIn("فشل فحص النسخة الطويلة", _combined(proc))
        self.assertNotIn("Traceback", _combined(proc))

    def test_tiktok_long_missing_videos_exits_1(self):
        proc = _run_cli(["tiktok-long", "--video-a",
                         "/tmp/nope-a-2026-12.mp4", "--video-b",
                         "/tmp/nope-b-2026-12.mp4",
                         "--title", "عنوان اختبار التوصيلة"])
        self.assertEqual(proc.returncode, 1, _combined(proc)[-500:])
        self.assertIn("فشل بناء النسخة الطويلة", _combined(proc))
        self.assertNotIn("Traceback", _combined(proc))

    def test_clean_audio_missing_input_exits_1(self):
        proc = _run_cli(["clean-audio", "--input",
                         "/tmp/nope-audio-2026-12.wav",
                         "--out", "/tmp/nope-out-2026-12.wav"])
        self.assertEqual(proc.returncode, 1, _combined(proc)[-500:])
        self.assertIn("ملف الصوت غير موجود", _combined(proc))
        self.assertNotIn("Traceback", _combined(proc))

    def test_karaoke_ass_missing_audio_exits_1_without_traceback(self):
        proc = _run_cli(["karaoke-ass", "--audio",
                         "/tmp/nope-audio-2026-12.wav",
                         "--out", "/tmp/nope-out-2026-12.ass"])
        self.assertEqual(proc.returncode, 1, _combined(proc)[-500:])
        self.assertIn("فشل", _combined(proc))
        self.assertNotIn("Traceback", _combined(proc))


class TestCliWiringDispatch(unittest.TestCase):
    """تمرير الوسائط: ``main()`` يوزّع على دالة الأمر بالوسائط
    المحلَّلة نفسها (الدوال محاكاة — بلا عمل ثقيل)."""

    def _run_main(self, argv, patch_target, return_value=0):
        """شغّل main() بوسائط مصطنعة ودالة أمر محاكاة؛ ارجع
        (رمز الخروج، كائن المحاكاة)."""
        target = mock.Mock(return_value=return_value)
        buf = io.StringIO()
        with mock.patch.object(studio, patch_target, target), \
                mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(buf):
            code = studio.main()
        return code, target

    def test_debug_config_dispatch_passes_profile_and_set(self):
        code, target = self._run_main(
            ["studio.py", "debug-config", "--profile", "render",
             "--set", "effort=high", "--set", "x=1"],
            "cmd_debug_config")
        self.assertEqual(code, 0)
        target.assert_called_once_with(
            "render", ["effort=high", "x=1"])

    def test_ab_results_dispatch_passes_ab_file(self):
        code, target = self._run_main(
            ["studio.py", "ab-results", "--ab-file", "/tmp/x.json"],
            "cmd_ab_results")
        self.assertEqual(code, 0)
        self.assertEqual(target.call_count, 1)
        _cfg, ab_file = target.call_args.args
        self.assertEqual(ab_file, "/tmp/x.json")

    def test_ab_results_dispatch_defaults_ab_file_to_none(self):
        code, target = self._run_main(
            ["studio.py", "ab-results"], "cmd_ab_results")
        self.assertEqual(code, 0)
        _cfg, ab_file = target.call_args.args
        self.assertIsNone(ab_file)

    def test_clean_audio_dispatch_passes_all_args(self):
        code, target = self._run_main(
            ["studio.py", "clean-audio", "--input", "/tmp/in.wav",
             "--out", "/tmp/out.wav", "--threshold", "0.05",
             "--margin", "0.3", "--force"],
            "cmd_clean_audio", return_value={"output": "/tmp/out.wav",
                                             "seconds": 0.0})
        self.assertEqual(code, 0)
        _cfg, inp, out, threshold, margin, force = \
            target.call_args.args
        self.assertEqual(inp, "/tmp/in.wav")
        self.assertEqual(out, "/tmp/out.wav")
        self.assertAlmostEqual(threshold, 0.05)
        self.assertAlmostEqual(margin, 0.3)
        self.assertTrue(force)

    def test_clean_audio_dispatch_passes_defaults(self):
        code, target = self._run_main(
            ["studio.py", "clean-audio", "--input", "/tmp/in.wav",
             "--out", "/tmp/out.wav"],
            "cmd_clean_audio", return_value={"output": "/tmp/out.wav",
                                             "seconds": 0.0})
        self.assertEqual(code, 0)
        _cfg, _inp, _out, threshold, margin, force = \
            target.call_args.args
        self.assertAlmostEqual(threshold, 0.02)
        self.assertAlmostEqual(margin, 0.2)
        self.assertFalse(force)

    def test_karaoke_ass_dispatch_passes_all_args(self):
        code, target = self._run_main(
            ["studio.py", "karaoke-ass", "--audio", "/tmp/a.wav",
             "--out", "/tmp/o.ass", "--model", "tiny",
             "--max-chars", "20"],
            "cmd_karaoke_ass", return_value=[])
        self.assertEqual(code, 0)
        _cfg, audio, ass, model, max_chars = target.call_args.args
        self.assertEqual(audio, "/tmp/a.wav")
        self.assertEqual(ass, "/tmp/o.ass")
        self.assertEqual(model, "tiny")
        self.assertEqual(max_chars, 20)
        self.assertEqual(target.call_args.kwargs.get("lang"), "ar")

    def test_tiktok_bundle_dispatch_passes_all_args(self):
        code, target = self._run_main(
            ["studio.py", "tiktok-bundle", "--video", "/tmp/v.mp4",
             "--title", "عنوان", "--caption", "قصة",
             "--moral", "عبرة", "--next-part",
             "--next-part-time", "بكرة 8 مساءً", "--ai-voice",
             "--out-dir", "/tmp/bundle", "--dry-run"],
            "cmd_tiktok_bundle")
        self.assertEqual(code, 0)
        _cfg, video, title = target.call_args.args
        self.assertEqual(video, "/tmp/v.mp4")
        self.assertEqual(title, "عنوان")
        kwargs = target.call_args.kwargs
        self.assertEqual(kwargs["caption"], "قصة")
        self.assertEqual(kwargs["moral"], "عبرة")
        self.assertTrue(kwargs["next_part"])
        self.assertEqual(kwargs["next_part_time"], "بكرة 8 مساءً")
        self.assertTrue(kwargs["ai_voice"])
        self.assertEqual(kwargs["out_dir"], "/tmp/bundle")
        self.assertTrue(kwargs["dry_run"])

    def test_tiktok_long_dispatch_passes_all_args(self):
        code, target = self._run_main(
            ["studio.py", "tiktok-long", "--video-a", "/tmp/a.mp4",
             "--video-b", "/tmp/b.mp4", "--title", "عنوان",
             "--caption", "قصة", "--moral", "عبرة",
             "--out-dir", "/tmp/long",
             "--max-seconds", "100", "--dry-run",
             "--part-tags", "#الجزء_الأول #الجزء_الثاني"],
            "cmd_tiktok_long")
        self.assertEqual(code, 0)
        _cfg, video_a, video_b, title = target.call_args.args
        self.assertEqual(video_a, "/tmp/a.mp4")
        self.assertEqual(video_b, "/tmp/b.mp4")
        self.assertEqual(title, "عنوان")
        kwargs = target.call_args.kwargs
        self.assertEqual(kwargs["caption"], "قصة")
        self.assertEqual(kwargs["moral"], "عبرة")
        self.assertNotIn("kind", kwargs)
        self.assertEqual(kwargs["out_dir"], "/tmp/long")
        self.assertAlmostEqual(kwargs["max_seconds"], 100.0)
        self.assertTrue(kwargs["dry_run"])
        self.assertEqual(kwargs["part_tags"],
                         "#الجزء_الأول #الجزء_الثاني")

    def test_tiktok_status_dispatch_calls_handler(self):
        code, target = self._run_main(
            ["studio.py", "tiktok-status"], "cmd_tiktok_status")
        self.assertEqual(code, 0)
        self.assertEqual(target.call_count, 1)


class TestAbResultsFunction(unittest.TestCase):
    """``cmd_ab_results`` الحقيقية مع سجل مصغّر وجلب محاكى
    (بلا شبكة): تقرأ السجل وتطبع المقارنة وتخرج 0."""

    def test_ab_results_with_record_and_mocked_fetch_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = {
                "video": "/tmp/demo-2026-12.mp4",
                "title": "قصة اختبار",
                "hook_a": "هوك أول",
                "hook_b": "هوك ثانٍ",
            }
            path = os.path.join(tmp, "ab-20261201-000000.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(record, f, ensure_ascii=False)
            cfg = {"paths": {"runs_dir": tmp},
                   "publish": {"page_id": "123",
                               "youtube_channel_id": "UCtest"}}
            buf = io.StringIO()
            with mock.patch.object(
                    studio.publish, "find_facebook_bin",
                    return_value=None), \
                    mock.patch.object(
                        studio.ab_lib, "fetch_yt_uploads",
                        return_value=([], "")), \
                    contextlib.redirect_stdout(buf):
                code = studio.cmd_ab_results(cfg, ab_file=path)
            self.assertEqual(code, 0)
            self.assertIn("نتيجة اختبار A/B", buf.getvalue())
            self.assertIn("غير منشورة بعد", buf.getvalue())

    def test_ab_results_missing_file_returns_1(self):
        cfg = {"paths": {"runs_dir": "/tmp"},
               "publish": {}}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = studio.cmd_ab_results(
                cfg, ab_file="/tmp/no-such-ab-record-2026-12.json")
        self.assertEqual(code, 1)
        self.assertIn("لا يوجد سجل اختبار A/B", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
