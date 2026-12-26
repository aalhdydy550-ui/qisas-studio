#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات فحص البيئة (doctor) — بلا شبكة وبلا أدوات حقيقية.

كل ما يحتاج نظامًا يُستبدل بمحاكاة (mock): which، وملفات مؤقتة،
وخادم OmniRoute الوهمي.
"""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio
from lib import doctor

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _fake_response(status=200):
    resp = mock.MagicMock()
    resp.status = status
    resp.__enter__ = mock.MagicMock(return_value=resp)
    resp.__exit__ = mock.MagicMock(return_value=False)
    return resp


class TestRunChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # ملفات وهمية لكل ما يفحصه doctor
        (self.root / "model.onnx").write_text("x")
        (self.root / "editor.py").write_text("x")
        (self.root / "badge.png").write_text("x")
        (self.root / "config.yaml").write_text("x")
        (self.root / "openmontage").mkdir()
        (self.root / "concat-bin").write_text("x")
        (self.root / "ensure-env.sh").write_text("x")
        (self.root / "yt-python").write_text("x")
        self.cfg = {
            "openmontage": {"root": str(self.root / "openmontage")},
            "concat": {"bin": str(self.root / "concat-bin")},
            "headless": {"editor": str(self.root / "editor.py")},
            "paths": {"videos_dir": str(self.root / "videos"),
                      "runs_dir": str(self.root / "runs")},
        }

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, which_map=None, fallbacks=None):
        # بيئة محكمة: كل أداة يفحصها doctor حاضرة افتراضيًا ما لم
        # يُصرَّح بغيابها في which_map — وإلا اعتمد الاختبار على
        # آلة المطوّر (فيفشل على CI حيث لا piper ولا omniroute).
        defaults = {cmd: "/usr/bin/%s" % cmd for cmd in
                    ("ffmpeg", "ffprobe", "git", "node", "npm", "melt",
                     "yt-dlp", "piper", "omniroute")}
        defaults.update(which_map or {})
        which_map = defaults
        real_which = doctor.shutil.which

        def fake_which(cmd):
            if cmd in which_map:
                return which_map[cmd]
            return real_which(cmd)

        fb = doctor._WHICH_FALLBACKS if fallbacks is None else fallbacks
        with mock.patch("lib.doctor.shutil.which", side_effect=fake_which), \
             mock.patch("lib.doctor._WHICH_FALLBACKS", fb), \
             mock.patch("lib.doctor.urllib.request.urlopen",
                        return_value=_fake_response(200)), \
             mock.patch("lib.doctor.long_narration.PIPER_MODEL",
                        str(self.root / "model.onnx")), \
             mock.patch("lib.doctor.DEFAULT_PATHS", {
                 **doctor.DEFAULT_PATHS,
                 "logo_badge": str(self.root / "badge.png"),
                 "config": str(self.root / "config.yaml"),
                 "ensure_env": str(self.root / "ensure-env.sh"),
                 "youtube_venv": str(self.root / "yt-python"),
             }), \
             mock.patch("lib.doctor.subprocess.run") as run_mock:
            run_mock.return_value = mock.MagicMock(stdout="Noto Naskh Arabic")
            return doctor.run_checks(self.cfg)

    def test_all_core_checks_pass(self):
        checks = self._run()
        by_name = {c["name"]: c for c in checks}
        self.assertTrue(by_name["ffmpeg (أساسي للريندر)"]["ok"])
        self.assertTrue(by_name["موديل صوت Piper "
                                "(ar_JO-kareem-medium)"]["ok"])
        self.assertTrue(by_name["محرر headless-editor "
                                "(خلفية التجربة)"]["ok"])
        self.assertTrue(by_name["شارة شعار «قصص وعبر»"]["ok"])
        text, errors, warnings = doctor.format_report(checks)
        self.assertEqual(errors, 0)
        # السطر الأخير يعتمد على وجود تحذيرات اختيارية (مثل ملف
        # طابور غائب في بيئة عارية — تحذير مقصود لا فشل): إما
        # «النظام جاهز» بلا تحذيرات، أو «الفحوصات الأساسية
        # سليمة» مع تحذير واحد أو أكثر.
        self.assertTrue(
            "النظام جاهز" in text
            or "الفحوصات الأساسية سليمة" in text, text[-300:])
        self.assertNotIn("[FAIL]", text)
        # مسبار الكتابة فريد لكل عملية ولا يترك أثرًا (تشغيلا
        # doctor متوازيان كانا يتسابقان على اسم ثابت واحد).
        for sub in ("videos", "runs"):
            leftovers = [name for name in
                         os.listdir(self.root / sub)
                         if "doctor-write-test" in name]
            self.assertEqual(leftovers, [])

    def test_missing_piper_model_is_warning(self):
        # جولة v0.1.68: غياب موديل Piper تحذير لا خطأ — لا يمنع
        # المجموعة الكاملة (الاختبارات تحاكي السرد)، وكان مستوى
        # error يُسقط `doctor --json` في CI برمز 7.
        (self.root / "model.onnx").unlink()
        checks = self._run()
        bad = [c for c in checks
               if "موديل صوت Piper" in c["name"]][0]
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["level"], "warn")
        _, errors, _ = doctor.format_report(checks)
        self.assertEqual(errors, 0)

    def test_missing_optional_tool_is_warning_only(self):
        checks = self._run(which_map={"yt-dlp": None},
                           fallbacks={})
        bad = [c for c in checks if "yt-dlp" in c["name"]][0]
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["level"], "warn")

    def test_home_fallback_counts_when_path_link_missing(self):
        # بعد إعادة تشغيل الـVM تُمسح روابط /usr/local/bin فيغيب piper
        # عن PATH رغم وجود ثنائيه في ~/.local/bin — يجب أن يجده doctor.
        fake_piper = self.root / "piper"
        fake_piper.write_text("x")
        checks = self._run(which_map={"piper": None},
                           fallbacks={"piper": (str(fake_piper),)})
        good = [c for c in checks if c["name"].startswith("Piper (")][0]
        self.assertTrue(good["ok"])
        self.assertEqual(good["detail"], str(fake_piper))

    def test_no_path_no_fallback_is_warning(self):
        # جولة v0.1.68: غياب ثنائي Piper تحذير لا فشل — كغياب
        # موديله (انظر test_missing_piper_model_is_warning).
        checks = self._run(which_map={"piper": None}, fallbacks={})
        bad = [c for c in checks if c["name"].startswith("Piper (")][0]
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["level"], "warn")

    def test_missing_piper_model_fix_has_huggingface_url(self):
        (self.root / "model.onnx").unlink()
        checks = self._run()
        bad = [c for c in checks
               if "موديل صوت Piper" in c["name"]][0]
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["level"], "warn")
        self.assertIn("https://huggingface.co/rhasspy/piper-voices/"
                      "resolve/main/ar/ar_JO/kareem/medium/"
                      "ar_JO-kareem-medium.onnx", bad["fix"])

    def test_missing_headless_editor_fix_is_private_core_with_backend(self):
        (self.root / "editor.py").unlink()
        checks = self._run()
        bad = [c for c in checks
               if "headless-editor" in c["name"]][0]
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["level"], "warn")
        self.assertIn("غير متاحة علنًا", bad["fix"])
        self.assertIn("--backend mlt", bad["fix"])
        self.assertNotIn("استنسخ", bad["fix"])

    def test_missing_piper_model_and_headless_are_warnings_not_failures(self):
        # جولة v0.1.68: غياب الثلاثة معًا (ثنائي Piper + موديله +
        # headless-editor) تحذيرات فقط — تقرير JSON سليم وخروج 0.
        (self.root / "model.onnx").unlink()
        (self.root / "editor.py").unlink()
        checks = self._run(which_map={"piper": None}, fallbacks={})
        piper = [c for c in checks
                 if c["name"].startswith("Piper (")][0]
        self.assertFalse(piper["ok"])
        self.assertEqual(piper["level"], "warn")
        model = [c for c in checks
                 if "موديل صوت Piper" in c["name"]][0]
        self.assertFalse(model["ok"])
        self.assertEqual(model["level"], "warn")
        headless = [c for c in checks
                    if "headless-editor" in c["name"]][0]
        self.assertFalse(headless["ok"])
        self.assertEqual(headless["level"], "warn")
        _, errors, _ = doctor.format_report(checks)
        self.assertEqual(errors, 0)
        self.assertEqual(doctor.json_exit_code(checks), 0)

    def test_queue_check_without_config_says_no_queue_yet(self):
        check = doctor._queue_check({})
        self.assertFalse(check["ok"])
        self.assertEqual(check["level"], "warn")
        self.assertIn("لا طابور بعد", check["detail"])
        self.assertNotIn("goals/goal", check["detail"])
        self.assertNotIn("goals/goal", check.get("fix", ""))

    def test_queue_check_with_configured_missing_file_keeps_path(self):
        # الطابور المُعدّ صراحةً ما زال يُفحص بمساره كما هو.
        check = doctor._queue_check(
            {"paths": {"queue_file": "/tmp/no-such-queue.md"}})
        self.assertFalse(check["ok"])
        self.assertEqual(check["level"], "warn")
        self.assertIn("/tmp/no-such-queue.md", check["detail"])

    def test_run_checks_count_is_35_with_canary_and_loopback(self):
        # جولة v0.1.65 (أنماط AlphaCLI 4.6 و4.16): 27 + فحصا
        # الكناري وloopback = 29؛ وجولة أنماط المشاريع v0.1.68
        # (flow-agent §6.8 + shorts §6.14): + 5 فحوصات تغطية
        # (الإصدار، سجل المهام، الرصيد المخزَّن، مفاتيح API
        # الرسمية، مفاتيح الإعداد) = 34.
        # بوابة العتاد (W5، جولة أنماط Mimvox): +1 فحص موارد = 35 — تغيير مقصود.
        checks = self._run()
        self.assertEqual(len(checks), 35)
        canary = [c for c in checks if "كناري" in c["name"]]
        self.assertEqual(len(canary), 1)
        self.assertTrue(canary[0]["ok"])
        self.assertEqual(canary[0]["level"], "error")
        loopback = [c for c in checks if "loopback" in c["name"]]
        self.assertEqual(len(loopback), 1)
        # الخادم متوقف في بيئة الاختبار فيُتخطى الفحص نظيفًا.
        self.assertTrue(loopback[0]["ok"])

    def test_format_report_never_claims_success_on_failure(self):
        checks = [{"name": "x", "ok": False, "level": "error",
                   "detail": "غائب", "fix": ""}]
        text, errors, _ = doctor.format_report(checks)
        self.assertEqual(errors, 1)
        self.assertNotIn("كل الفحوصات سليمة", text)
        self.assertIn("خطأ أساسي", text)


_PROC_HEADER = ("  sl  local_address rem_address   st tx_queue "
                "rx_queue tr tm->when retrnsmt   uid  timeout inode")


def _proc_line(local, state="0A"):
    return ("   0: %s 00000000:0000 %s 00000000:00000000 00:00000000 "
            "00000000     0        0 1 1 0000000000000000 100 0 0 10 0"
            % (local, state))


def _proc_reader(tcp="", tcp6=""):
    """قارئ /proc/net مزيف للحقن: يرجع نص tcp/tcp6 حسب المسار."""
    def read(path):
        if path == "/proc/net/tcp":
            return _PROC_HEADER + "\n" + tcp
        if path == "/proc/net/tcp6":
            return _PROC_HEADER + "\n" + tcp6
        raise OSError("لا يوجد")
    return read


class TestCanaryCheck(unittest.TestCase):
    def test_passes_on_known_good_file(self):
        with tempfile.TemporaryDirectory() as d:
            gold = Path(d, "story.txt")
            gold.write_text(doctor._CANARY_EXPECTED_STORY,
                            encoding="utf-8")
            check = doctor._canary_check(path=str(gold))
            self.assertTrue(check["ok"])
            self.assertEqual(check["level"], "error")
            self.assertIn("كناري", check["name"])

    def test_fails_on_corrupted_content(self):
        with tempfile.TemporaryDirectory() as d:
            gold = Path(d, "story.txt")
            gold.write_text("قصة مفسودة ليست القصة الذهبية",
                            encoding="utf-8")
            check = doctor._canary_check(path=str(gold))
            self.assertFalse(check["ok"])
            self.assertEqual(check["level"], "error")
            self.assertIn("كناري", check["detail"])
            self.assertTrue(check["fix"])

    def test_fails_on_missing_file(self):
        check = doctor._canary_check(path="/tmp/no-such-golden.txt")
        self.assertFalse(check["ok"])
        self.assertEqual(check["level"], "error")
        self.assertIn("كناري", check["detail"])

    def test_default_golden_file_passes(self):
        # يثبّت الثابت على الملف الذهبي الحقيقي demo/story.txt:
        # أي تغيير غير معلن في القصة يكسر هذا الاختبار عمدًا.
        check = doctor._canary_check()
        self.assertTrue(check["ok"])
        self.assertIn("demo/story.txt", check["detail"])


class TestOmnirouteLoopbackCheck(unittest.TestCase):
    def test_loopback_ipv4_passes(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp=_proc_line("0100007F:4EA0")))
        self.assertTrue(check["ok"])
        self.assertIn("127.0.0.1", check["detail"])

    def test_wildcard_ipv4_fails_as_error(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp=_proc_line("00000000:4EA0")))
        self.assertFalse(check["ok"])
        self.assertEqual(check["level"], "error")
        self.assertIn("0.0.0.0", check["detail"])
        self.assertTrue(check["fix"])

    def test_server_stopped_skips_cleanly(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader())
        self.assertTrue(check["ok"])
        self.assertIn("متوقف", check["detail"])

    def test_non_listen_state_is_ignored(self):
        # اتصال قائم (لا LISTEN) على 0.0.0.0 ليس ربط خادم.
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp=_proc_line("00000000:4EA0", state="01")))
        self.assertTrue(check["ok"])

    def test_other_port_is_ignored(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp=_proc_line("00000000:1F90")))
        self.assertTrue(check["ok"])

    def test_loopback_ipv6_passes(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp6=_proc_line(
                    "00000000000000000000000001000000:4EA0")))
        self.assertTrue(check["ok"])
        self.assertIn("::1", check["detail"])

    def test_wildcard_ipv6_fails(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp6=_proc_line("00000000000000000000000000000000:4EA0")))
        self.assertFalse(check["ok"])
        self.assertEqual(check["level"], "error")

    def test_mixed_listeners_one_exposed_fails(self):
        check = doctor._omniroute_loopback_check(
            read_text=_proc_reader(
                tcp=_proc_line("0100007F:4EA0") + "\n"
                    + _proc_line("00000000:4EA0")))
        self.assertFalse(check["ok"])
        self.assertIn("0.0.0.0", check["detail"])

    def test_unreadable_proc_net_skips_cleanly(self):
        def boom(path):
            raise OSError("لا /proc هنا")
        check = doctor._omniroute_loopback_check(read_text=boom)
        self.assertTrue(check["ok"])


class TestEnsureConfig(unittest.TestCase):
    def test_creates_from_example_once(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "config.example.yaml").write_text("a: 1\n")
            self.assertTrue(doctor.ensure_config(d))
            self.assertTrue(os.path.isfile(os.path.join(d, "config.yaml")))
            # إعادة التشغيل آمنة: لا يعيد الكتابة
            self.assertFalse(doctor.ensure_config(d))

    def test_no_example_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(doctor.ensure_config(d))


class TestCmdDoctor(unittest.TestCase):
    def test_returns_zero_when_no_errors(self):
        fake = [{"name": "x", "ok": True, "level": "error",
                 "detail": "ok", "fix": ""}]
        with mock.patch("lib.doctor.run_checks", return_value=fake):
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                self.assertEqual(studio.cmd_doctor({}), 0)

    def test_returns_one_on_error(self):
        fake = [{"name": "x", "ok": False, "level": "error",
                 "detail": "غائب", "fix": ""}]
        with mock.patch("lib.doctor.run_checks", return_value=fake):
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                self.assertEqual(studio.cmd_doctor({}), 1)


class TestDoctorBareEnv(unittest.TestCase):
    """انحدار CI (جولة v0.1.68): `studio.py doctor --json` في بيئة
    عارية تحاكي حاوية CI (HOME مؤقت فارغ + PATH فيه python
    وffmpeg/ffprobe فقط، على أسلوب
    tests/test_ci_skips.py::_run_test_in_bare_env) يخرج 0 —
    فـPiper وموديله وheadless-editor تحذيرات لا أخطاء، والطابور
    والحماية تحذيران أيضًا في البيئة العارية."""

    def _bare_env(self):
        home = tempfile.mkdtemp(prefix="ci-home-")
        bindir = tempfile.mkdtemp(prefix="ci-bin-")
        os.symlink(sys.executable, os.path.join(bindir, "python3"))
        os.symlink(sys.executable, os.path.join(bindir, "python"))
        for tool in ("ffmpeg", "ffprobe"):
            found = shutil.which(tool)
            if found:
                os.symlink(found, os.path.join(bindir, tool))
        return {"HOME": home, "PATH": bindir,
                "STUDIO_ENV_RESTORED": "1"}

    def _run_doctor_json(self, cwd):
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("ffmpeg/ffprobe غير مثبّتين — وهما أساسيان "
                          "لـdoctor (مثبّتان في CI)")
        proc = subprocess.run(
            [sys.executable, "studio.py", "doctor", "--json"],
            cwd=cwd, capture_output=True, text=True,
            env=self._bare_env(), timeout=300)
        return proc

    def _assert_doctor_json_ok(self, proc):
        report = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0,
                         proc.stdout + proc.stderr)
        self.assertTrue(report["ok"], proc.stdout)
        self.assertEqual(report["problems"], 0, proc.stdout)
        return report

    def test_bare_env_doctor_json_exits_zero(self):
        proc = self._run_doctor_json(STUDIO_DIR)
        self._assert_doctor_json_ok(proc)

    def test_bare_env_pruned_checkout_doctor_json_exits_zero(self):
        # محاكاة checkout نظيف في CI: بلا config.yaml (غير
        # متعقَّب) وبلا runs/ وbackups/ و.venv-* و*.log.
        tree = tempfile.mkdtemp(prefix="ci-tree-")
        ignore = shutil.ignore_patterns(
            "__pycache__", "*.pyc", ".venv-*", ".ruff_cache",
            "runs", "backups", "queue", "client-orders",
            "*.log", "config.yaml", "config.yml",
            "client_secrets.json", "youtube-token.json",
            "*.sqlite", "*.db", "storage",
            ".gate-tmp", ".*-gate-tmp", "pre-push-gate-*")
        shutil.copytree(STUDIO_DIR, tree, dirs_exist_ok=True,
                        ignore=ignore)
        proc = self._run_doctor_json(tree)
        report = self._assert_doctor_json_ok(proc)
        fails = [c for c in report["checks"]
                 if c["status"] == "fail"]
        self.assertEqual(fails, [])


if __name__ == "__main__":
    unittest.main()
