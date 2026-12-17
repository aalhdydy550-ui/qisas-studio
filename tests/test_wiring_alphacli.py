#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات ربط CLI لجولة AlphaCLI (الدفعة ب — T-wire): الأوامر
الجديدة — release-guard وworkflow-check وdep-audit وarabic-text —
والأمر الفرعي الرابع ``publish-guard matrix``، وتمرير runs_dir
في ``publish-guard check|verify``، وعرض «غير محدودة» في
``model-router usage`` عند ميزانية غير مضبوطة.

بلا شبكة وبلا توليد حي: دخان CLI فعلي عبر main() بإعداد مؤقت
(نمط test_ibrahim_cli)؛ وdep-audit يُختبر على requirements
وهمي مبني من إصدار مثبّت فعلًا لأن requirements.txt المحلي
قد ينحرف عن البيئة.
"""
import importlib.metadata
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(STUDIO_DIR, "tests", "fixtures",
                        "release-guard")
CI_YML = os.path.join(STUDIO_DIR, ".github", "workflows", "ci.yml")


def _cfg(td):
    """إعداد أدنى بمجلدات مؤقتة (نمط test_hermes_cli)."""
    cfg = json.loads(json.dumps(studio.DEFAULTS))
    cfg["paths"]["runs_dir"] = td
    cfg["paths"]["videos_dir"] = td
    cfg["paths"]["queue_file"] = os.path.join(td, "queue.md")
    return cfg


def _write(td, name, data):
    path = os.path.join(td, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(data)
    return path


class _MainMixin(unittest.TestCase):
    def _main(self, td, argv):
        cfg = _cfg(td)
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", argv), \
                mock.patch.object(studio, "load_config",
                                  return_value=cfg), \
                redirect_stdout(buf):
            rc = studio.main()
        return rc, buf.getvalue()

    def _main_json(self, td, argv):
        rc, out = self._main(td, argv)
        lines = [ln for ln in out.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1,
                         "expected one JSON line, got: %r" % out[:500])
        return rc, json.loads(lines[0])


class TestWiringSchema(_MainMixin):
    def test_schema_lists_new_commands_and_count_163(self):
        # جولة AlphaCLI (الدفعة ب): 134 + 4 أوامر جديدة = 138؛
        # وجولة يوتيوب للربح: + أمر واحد (subscribe-cta) = 139؛
        # وجولة أنماط المشاريع v0.1.68: + 6 أوامر داخلية صغيرة
        # (generate-clip/check-job/show-latest/build-storyboard/
        # rank-ideas/review-draft) = 145؛
        # وجولة أنماط Mimvox: + 7 أوامر جديدة
        # (narration-gate/voice-roster/audiobook/redub/
        # phoneme-coverage/tts-serve/tts-mcp) = 152؛ +6 جولة التكييف الشامل (caption-qc/notify-outbox/quote-video/trend-watch/settings/transcode) = 158؛ +4 توصيل وحدات مكتبية 2026-12-12 (compress-output/tools-compact/puppet/stage-gate) = 163.
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(td, ["studio.py", "schema"])
            self.assertEqual(rc, 0)
            doc = json.loads(out)
            names = [c["name"] for c in doc["commands"]]
            self.assertEqual(len(names), 212)
            self.assertEqual(len(names), len(set(names)))
            for want in ("release-guard", "workflow-check",
                         "dep-audit", "arabic-text", "subscribe-cta"):
                self.assertIn(want, names)
            guard = next(c for c in doc["commands"]
                         if c["name"] == "publish-guard")
            self.assertEqual([s["name"] for s in
                              guard["subcommands"]],
                             ["check", "verify", "watch", "matrix"])


class TestReleaseGuardCli(_MainMixin):
    def test_clean_fixture_passes(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "release-guard",
                     os.path.join(FIXTURES, "clean.txt")])
            self.assertEqual(rc, 0)
            self.assertIn("pass", out)

    def test_tainted_fixture_fails(self):
        # الـfixture يحوي حرفيًا "/home/hatch"؛ مرّرها صراحةً
        # لتظل الهوية مطابَقة على أي مضيف (على CI لا يغطيها
        # default_identities() فيرجع الأمر 0 خطأً).
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "release-guard",
                     os.path.join(FIXTURES, "tainted-ascii.bin"),
                     "--identity", "/home/hatch"])
            self.assertEqual(rc, 1)
            self.assertIn("fail", out)

    def test_clean_apk_passes_and_no_version_apk_fails(self):
        with tempfile.TemporaryDirectory() as td:
            rc, _ = self._main(
                td, ["studio.py", "release-guard",
                     os.path.join(FIXTURES, "clean.apk")])
            self.assertEqual(rc, 0)
            rc, out = self._main(
                td, ["studio.py", "release-guard",
                     os.path.join(FIXTURES, "no-version.apk")])
            self.assertEqual(rc, 1)
            self.assertIn("fail", out)

    def test_identity_flag(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write(td, "bin.dat",
                          "built by MYBUILDERID on this machine\n")
            rc, _ = self._main(
                td, ["studio.py", "release-guard", path,
                     "--identity", "MYBUILDERID"])
            self.assertEqual(rc, 1)
            rc, _ = self._main(
                td, ["studio.py", "release-guard", path,
                     "--identity", "SOMEONE-ELSE"])
            self.assertEqual(rc, 0)


class TestWorkflowCheckCli(_MainMixin):
    def test_ci_yml_passes(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "workflow-check", CI_YML])
            self.assertEqual(rc, 0)
            self.assertIn("لا أخطاء", out)

    def test_default_workflows_dir(self):
        with tempfile.TemporaryDirectory() as td:
            workflows = os.path.join(td, ".github", "workflows")
            os.makedirs(workflows)
            shutil.copy(CI_YML, os.path.join(workflows, "ci.yml"))
            old = os.getcwd()
            try:
                os.chdir(td)
                rc, out = self._main(td, ["studio.py",
                                          "workflow-check"])
            finally:
                os.chdir(old)
            self.assertEqual(rc, 0)
            self.assertIn("لا أخطاء", out)

    def test_script_without_checkout_rejected(self):
        bad = ("name: bad\non: [push]\njobs:\n  job1:\n"
               "    runs-on: ubuntu-latest\n    steps:\n"
               "      - run: python3 script.py\n")
        with tempfile.TemporaryDirectory() as td:
            path = _write(td, "bad.yml", bad)
            rc, _ = self._main(td, ["studio.py", "workflow-check",
                                    path])
            self.assertEqual(rc, 1)


class TestDepAuditCli(_MainMixin):
    def test_fake_requirements_pass(self):
        # متطلب واحد مثبّت بإصداره فعلًا (يُقرأ من البيئة نفسها
        # التي يراها dep-audit، فلا ينحرف).
        version = importlib.metadata.version("pyyaml")
        with tempfile.TemporaryDirectory() as td:
            req = _write(td, "req.txt", "pyyaml==%s\n" % version)
            rc, out = self._main(td, ["studio.py", "dep-audit",
                                      req])
            self.assertEqual(rc, 0)
            self.assertIn("كل المتطلبات", out)

    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            rc, _ = self._main(
                td, ["studio.py", "dep-audit",
                     os.path.join(td, "nope.txt")])
            self.assertEqual(rc, 1)


class TestArabicTextCli(_MainMixin):
    def test_normalize_ellipsis(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "arabic-text", "--normalize",
                     "قصة… طويلة"])
            self.assertEqual(rc, 0)
            self.assertIn("...", out)
            self.assertNotIn("…", out)

    def test_truncate(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "arabic-text", "--truncate",
                     "قصة طويلة جدًا عن الأمانة",
                     "--max-chars", "8", "--ellipsis", "..."])
            self.assertEqual(rc, 0)
            self.assertIn("قصة", out)
            self.assertIn("...", out)

    def test_check_clean(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "arabic-text", "--check",
                     "نص عربي سليم بلا مشاكل"])
            self.assertEqual(rc, 0)
            self.assertIn("سليم", out)


class TestPublishGuardMatrixCli(_MainMixin):
    def test_matrix_json_default_checks(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard",
                     "matrix", "--asset", "story1",
                     "--runs-dir", os.path.join(td, "runs")])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["checks"],
                             ["facebook", "youtube", "tiktok",
                              "instagram"])
            self.assertEqual(doc["cells"]["story1"]["facebook"],
                             "never_reached")
            self.assertEqual(len(doc["gaps"]), 4)
            self.assertEqual(doc["summary"]["total"], 4)

    def test_matrix_custom_checks(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard",
                     "matrix", "--asset", "a", "--asset", "b",
                     "--check", "facebook", "--check", "youtube",
                     "--runs-dir", os.path.join(td, "runs")])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["checks"],
                             ["facebook", "youtube"])
            self.assertEqual(len(doc["gaps"]), 4)
            self.assertEqual(doc["summary"]["never_reached"], 4)


class TestPublishGuardRunsDirWiring(_MainMixin):
    def test_check_passes_runs_dir(self):
        with tempfile.TemporaryDirectory() as td:
            video = _write(td, "v.mp4", "fake-video")
            image = _write(td, "i.jpg", "fake-image")
            runs = os.path.join(td, "runs")
            result = {"ok": True, "platform": "facebook",
                      "checks": ["scope"]}
            with mock.patch("lib.publish_guard.check",
                            return_value=result) as patched:
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "publish-guard",
                         "check", "--platform", "facebook",
                         "--video", video, "--caption", "قصة قصيرة.",
                         "--image", image, "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(patched.call_args.kwargs.get("runs_dir"),
                             runs)

    def test_verify_passes_runs_dir(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            result = {"status": "verified", "platform": "facebook",
                      "post_id": "123"}
            with mock.patch("lib.publish_guard.verify",
                            return_value=result) as patched:
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "publish-guard",
                         "verify", "--platform", "facebook",
                         "--post-id", "123",
                         "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(patched.call_args.kwargs.get("runs_dir"),
                             runs)


class TestModelRouterUsageUnlimited(_MainMixin):
    def test_usage_shows_unlimited_for_unset_budget(self):
        summary = {
            "gemini": {"model": "gemini-3-flash-preview",
                       "calls_today": 0, "remaining": None,
                       "daily_limit": None},
            "nemotron": {"model": "nvidia/nemotron-3-ultra-550b-a55b:free",
                      "calls_today": 3, "remaining": 47,
                      "daily_limit": 50},
        }
        with tempfile.TemporaryDirectory() as td:
            with mock.patch("lib.model_router.usage_summary",
                            return_value=summary):
                rc, out = self._main(
                    td, ["studio.py", "model-router", "usage"])
            self.assertEqual(rc, 0)
            self.assertIn("غير محدودة", out)
            self.assertIn("47 من 50", out)


class TestEveryCommandHasDispatch(unittest.TestCase):
    """نهاية main() لا نجاح صامت: أمر بلا dispatch يخرج 2 عربيًا."""

    def test_all_212_commands_have_dispatch_and_tail_errors(self):
        import re
        with open(os.path.join(STUDIO_DIR, "studio.py"),
                  encoding="utf-8") as fh:
            src = fh.read()
        handled = set(re.findall(r'args\.cmd == "([^"]+)"', src))
        for group in re.findall(r"args\.cmd in \(([^)]*)\)", src):
            handled |= set(re.findall(r'"([^"]+)"', group))
        from lib.command_groups import GROUPS
        names = {c for members in GROUPS.values() for c in members}
        self.assertEqual(len(names), 212)
        self.assertEqual(names - handled, set())
        tail = src.rsplit('if args.cmd == "shorts-cut":', 1)[1]
        self.assertIn("مسجَّل بلا معالج تنفيذ", tail)
        self.assertIn("code=2", tail)
        self.assertNotIn("\n    return 0\n", tail)


if __name__ == "__main__":
    unittest.main()
