#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عزل عمال بوابة الدفع وسجل إصابتها (2026-12-24).

حدّان موثقان أُغلقا داخل الموجود بلا أمر جديد:
1. عزل العامل كان TMPDIR فقط — الآن XDG_CACHE_HOME/
   XDG_CONFIG_HOME/XDG_DATA_HOME/XDG_STATE_HOME و
   PYTHONPYCACHEPREFIX وMPLCONFIGDIR خاصة بكل عامل،
   وHOME الحقيقي باقٍ قصدًا (حزم ~/.local وحارس HOME
   المؤقت) فحالة expanduser القديمة حدّ باقٍ موثق في
   _clean_env لا ادعاء فوقه.
2. سجل إصابة JSONL (أنماط garak في token_claim_guard)
   كان بلا مستدعي إنتاجي — الآن run_gate يسجل كل رفض
   (وحدة فاشلة/نطاق مجهول) وسكربت البوابة يسجل تعذر
   التحقق من البعيد، منقّح الأسرار دائمًا.
"""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

from lib import pre_push_gate as gate
from lib import token_claim_guard as tg

ISOLATION_VARS = (
    "TMPDIR", "TEMP", "TMP",
    "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
    "XDG_STATE_HOME", "PYTHONPYCACHEPREFIX", "MPLCONFIGDIR",
)


class TestWorkerIsolation(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = self._td.name
        self.addCleanup(self._td.cleanup)

    def test_env_isolated_per_worker_home_kept(self):
        seen = []
        lock = threading.Lock()

        def fake(module, cmd, cwd, env):
            with lock:
                seen.append(dict(env))
            return 0

        parent_env = {
            "PYTHONNOUSERSITE": "1",
            "QISAS_CHECK_CACHE_DIR": "/shared/check-cache",
            "XDG_CACHE_HOME": "/shared/cache",
            "PYTHONPYCACHEPREFIX": "/shared/pycache",
        }
        with mock.patch.dict(os.environ, parent_env):
            home_before = os.environ.get("HOME")
            with contextlib.redirect_stdout(io.StringIO()):
                result = gate.run_gate(
                    self.root, ["studio.py"], max_workers=4,
                    module_runner=fake)
        self.assertTrue(result["ok"])
        self.assertEqual(len(seen), len(result["modules"]))
        for var in ISOLATION_VARS:
            values = [env[var] for env in seen]
            # قيمة مختلفة لكل عامل، ولا واحدة هي المشتركة
            # الموروثة من بيئة الأب.
            self.assertEqual(len(set(values)), len(values), var)
            self.assertNotIn("/shared/cache", values)
            self.assertNotIn("/shared/pycache", values)
        for env in seen:
            tmpdir = env["TMPDIR"]
            self.assertEqual(env["TEMP"], tmpdir)
            self.assertEqual(env["TMP"], tmpdir)
            for var in ISOLATION_VARS[3:]:
                # مجلد العزل داخل مجلد العامل المؤقت وموجود
                # فعلًا أثناء التشغيل.
                self.assertTrue(
                    env[var].startswith(tmpdir + os.sep),
                    (var, env[var], tmpdir))
            # HOME الحقيقي باقٍ: حزم ~/.local وحارس HOME
            # المؤقت — العزل لا يكسر البوابة.
            self.assertEqual(env.get("HOME"), home_before)
            self.assertNotIn("PYTHONNOUSERSITE", env)
            # كاش فحص مشترك مفروض من الأب لا يلغي عزل
            # XDG_CACHE_HOME الخاص بالعامل.
            self.assertNotIn("QISAS_CHECK_CACHE_DIR", env)
            self.assertEqual(env["STUDIO_ENV_RESTORED"], "1")

    def test_real_subprocess_uses_worker_dirs_and_pycache(self):
        tests_dir = os.path.join(self.root, "tests")
        os.makedirs(tests_dir)
        with open(os.path.join(tests_dir, "__init__.py"),
                  "w", encoding="utf-8") as f:
            f.write("")
        with open(os.path.join(self.root, "mini_helper.py"),
                  "w", encoding="utf-8") as f:
            f.write("VALUE = 41\n")
        body = (
            "import os, unittest\n"
            "import mini_helper\n"
            "class T(unittest.TestCase):\n"
            "    def test_isolated(self):\n"
            "        self.assertEqual(mini_helper.VALUE, 41)\n"
            "        tmpdir = os.environ['TMPDIR']\n"
            "        for var in ('XDG_CACHE_HOME',"
            " 'XDG_CONFIG_HOME', 'XDG_DATA_HOME',"
            " 'XDG_STATE_HOME', 'PYTHONPYCACHEPREFIX',"
            " 'MPLCONFIGDIR'):\n"
            "            path = os.environ[var]\n"
            "            self.assertTrue(path.startswith("
            "tmpdir + os.sep), (var, path))\n"
            "            self.assertTrue(os.path.isdir(path),"
            " (var, path))\n"
            "        mark = os.path.join("
            "os.environ['XDG_CACHE_HOME'], 'mark')\n"
            "        with open(mark, 'w') as f:\n"
            "            f.write('x')\n"
            "        pycs = []\n"
            "        for base, _dirs, files in os.walk("
            "os.environ['PYTHONPYCACHEPREFIX']):\n"
            "            pycs += [n for n in files"
            " if n.endswith('.pyc')]\n"
            "        self.assertTrue(pycs, 'بايت كود خارج العزل')\n")
        for name in ("test_mini_iso_a", "test_mini_iso_b"):
            with open(os.path.join(tests_dir, name + ".py"),
                      "w", encoding="utf-8") as f:
                f.write(body)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = gate._run_modules_parallel(
                ["tests.test_mini_iso_a",
                 "tests.test_mini_iso_b"],
                self.root, max_workers=2)
        self.assertTrue(result["ok"], out.getvalue())
        # لا __pycache__ جديد في شجرة الجذر من العمال.
        self.assertFalse(os.path.exists(
            os.path.join(self.root, "__pycache__")))


class TestGateHitLog(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = self._td.name
        self.addCleanup(self._td.cleanup)
        self.hit_log = os.path.join(self.root, "hits.jsonl")

    def _read_hits(self, path=None):
        return tg.read_gate_hits(path or self.hit_log)

    def test_failed_module_logged_success_not(self):
        bad = "tests.test_help_ar"

        def fake(module, cmd, cwd, env):
            return 3 if module == bad else 0

        with contextlib.redirect_stdout(io.StringIO()):
            result = gate.run_gate(
                self.root, ["studio.py"], max_workers=4,
                module_runner=fake,
                hit_log_path=self.hit_log)
        self.assertFalse(result["ok"])
        self.assertEqual(result["gate_hits_logged"], 1)
        self.assertEqual(result["hit_log_path"], self.hit_log)
        self.assertEqual(result["returncodes"][bad], 3)
        out = self._read_hits()
        self.assertEqual(out["bad_lines"], 0)
        self.assertEqual(len(out["hits"]), 1)
        hit = out["hits"][0]
        self.assertEqual(hit["gate"], "pre_push_gate")
        self.assertEqual(hit["verdict"], "rejected")
        self.assertIn(bad, hit["input"])
        self.assertIn("3", hit["reason"])

        # نجاح كامل لا يكتب سطرًا جديدًا.
        with contextlib.redirect_stdout(io.StringIO()):
            ok = gate.run_gate(
                self.root, ["studio.py"], max_workers=4,
                module_runner=lambda *a: 0,
                hit_log_path=self.hit_log)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["gate_hits_logged"], 0)
        self.assertEqual(len(self._read_hits()["hits"]), 1)

    def test_unknown_scope_logged_and_redacted(self):
        secret = "super" + "secretvalue123"
        with self.assertRaises(gate.PrePushGateError):
            gate.run_gate(
                self.root, ["studio.py"],
                scope="tok" + "en=" + secret,
                module_runner=lambda *a: 0,
                hit_log_path=self.hit_log)
        with open(self.hit_log, encoding="utf-8") as f:
            raw = f.read()
        self.assertNotIn(secret, raw)
        self.assertIn("[منقّح]", raw)
        hits = self._read_hits()["hits"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["verdict"], "rejected")

    def test_injected_harness_no_default_write_env_opt_in(self):
        default_log = os.path.join(self.root, "default.jsonl")
        env = {k: v for k, v in os.environ.items()
               if k != gate.GATE_HIT_LOG_ENV}
        with mock.patch.object(gate, "DEFAULT_GATE_HIT_LOG",
                               default_log), \
                mock.patch.dict(os.environ, env, clear=True):
            result = gate.run_gate(
                self.root, ["studio.py"],
                runner=lambda cmd, cwd, env=None: 1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["gate_hits_logged"], 0)
        self.assertIsNone(result["hit_log_path"])
        self.assertFalse(os.path.exists(default_log))

        # متغير البيئة يفعّل التسجيل حتى مع الحقن،
        # وقيمته الفارغة تعطيل صريح.
        with mock.patch.dict(
                os.environ,
                {gate.GATE_HIT_LOG_ENV: self.hit_log}):
            result = gate.run_gate(
                self.root, ["studio.py"],
                runner=lambda cmd, cwd, env=None: 1)
        self.assertEqual(result["gate_hits_logged"], 1)
        self.assertEqual(len(self._read_hits()["hits"]), 1)
        with mock.patch.dict(
                os.environ, {gate.GATE_HIT_LOG_ENV: ""}):
            result = gate.run_gate(
                self.root, ["studio.py"],
                runner=lambda cmd, cwd, env=None: 1,
                hit_log_path="")
        self.assertEqual(result["gate_hits_logged"], 0)
        self.assertEqual(len(self._read_hits()["hits"]), 1)

    def test_record_rejection_redacts_and_never_raises(self):
        secret = "abcd" + "efgh" + "ijkl" + "mnop"
        path = gate.record_gate_rejection(
            "input api" + "_key: " + secret, "سبب الرفض",
            hit_log_path=self.hit_log)
        self.assertEqual(path, self.hit_log)
        with open(self.hit_log, encoding="utf-8") as f:
            self.assertNotIn(secret, f.read())
        # مسار مستحيل (أبوه ملف): تحذير وNone، لا استثناء
        # يخفي حكم البوابة.
        blocker = os.path.join(self.root, "blocker")
        with open(blocker, "w", encoding="utf-8") as f:
            f.write("x")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            path = gate.record_gate_rejection(
                "x", "y",
                hit_log_path=os.path.join(
                    blocker, "hits.jsonl"))
        self.assertIsNone(path)
        self.assertIn("سجل إصابة", err.getvalue())

    def test_script_cli_logs_unverified_remote_rejection(self):
        # المستدعي الإنتاجي في scripts/pre_push_gate.py:
        # تعذر التحقق من البعيد = رفض مسجل وخروج 1.
        studio_root = os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))
        spec = importlib.util.spec_from_file_location(
            "pre_push_gate_script",
            os.path.join(studio_root, "scripts",
                         "pre_push_gate.py"))
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        with mock.patch.dict(
                os.environ,
                {gate.GATE_HIT_LOG_ENV: self.hit_log}), \
                mock.patch.object(
                    gate, "resolve_changed",
                    side_effect=gate.PrePushGateError(
                        "لم يُتحقق من البعيد (محاكاة)")), \
                contextlib.redirect_stdout(io.StringIO()):
            rc = script.main(["--root", self.root])
        self.assertEqual(rc, 1)
        hits = self._read_hits()["hits"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["gate"], "pre_push_gate")
        self.assertIn("resolve_changed", hits[0]["input"])
        self.assertIn("لم يُتحقق", hits[0]["reason"])
        # سطر JSONL سليم قابل للقراءة آليًا.
        with open(self.hit_log, encoding="utf-8") as f:
            self.assertEqual(
                json.loads(f.readline())["verdict"],
                "rejected")


if __name__ == "__main__":
    unittest.main()
