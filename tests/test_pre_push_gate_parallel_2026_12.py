#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات توازي بوابة ما قبل الدفع الآمن (2026-12-23).

البوابة كانت عملية unittest واحدة متسلسلة (15–17 دقيقة)
وتوازيها بلا عزل غير آمن. الآن كل وحدة في عملية مستقلة
بحد عمال وTMPDIR خاص. هذه الاختبارات لا تشغّل المجموعة
الكاملة: runner وهمي عبر منفذ module_runner المحقون،
ووحدات مصغرة مؤقتة للمسار الحقيقي subprocess.
"""
import contextlib
import io
import os
import tempfile
import threading
import time
import unittest
from unittest import mock

from lib import pre_push_gate as gate


class TestParallelGate(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = self._td.name
        self.addCleanup(self._td.cleanup)

    def test_parallel_runs_every_module_concurrently(self):
        calls = []
        lock = threading.Lock()
        active = [0]
        peak = [0]

        def fake(module, cmd, cwd, env):
            with lock:
                calls.append(module)
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.05)
            with lock:
                active[0] -= 1
            return 0

        with contextlib.redirect_stdout(io.StringIO()):
            result = gate.run_gate(
                self.root, ["studio.py"], max_workers=3,
                module_runner=fake)
        self.assertTrue(result["ok"])
        self.assertTrue(result["parallel"])
        self.assertEqual(result["workers"], 3)
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["failed_modules"], [])
        # كل الوحدات شُغّلت — لا إضعاف للبوابة بالتوازي.
        self.assertEqual(sorted(calls), result["modules"])
        self.assertEqual(set(result["timings"]),
                         set(result["modules"]))
        self.assertGreaterEqual(peak[0], 2)

    def test_failed_module_named_and_gate_fails(self):
        calls = []
        bad = "tests.test_help_ar"

        def fake(module, cmd, cwd, env):
            calls.append(module)
            return 1 if module == bad else 0

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = gate.run_gate(
                self.root, ["studio.py"], max_workers=4,
                module_runner=fake)
        self.assertFalse(result["ok"])
        self.assertNotEqual(result["returncode"], 0)
        self.assertEqual(result["failed_modules"], [bad])
        # اسم الفاشل ظاهر في المخرجات فورًا.
        self.assertIn(bad, out.getvalue())
        # فشل وحدة لا يلغي بقية الوحدات.
        self.assertEqual(sorted(calls), result["modules"])

    def test_tmpdir_isolated_per_worker_and_cleaned(self):
        seen = []
        lock = threading.Lock()

        def fake(module, cmd, cwd, env):
            with lock:
                seen.append((module, env["TMPDIR"],
                             os.path.isdir(env["TMPDIR"]),
                             env.get("STUDIO_ENV_RESTORED"),
                             "PYTHONNOUSERSITE" in env))
            return 0

        with mock.patch.dict(os.environ,
                             {"PYTHONNOUSERSITE": "1"}):
            with contextlib.redirect_stdout(io.StringIO()):
                result = gate.run_gate(
                    self.root, ["studio.py"], max_workers=4,
                    module_runner=fake)
        self.assertTrue(result["ok"])
        tmpdirs = [row[1] for row in seen]
        self.assertEqual(len(tmpdirs), len(result["modules"]))
        # مجلد مؤقت مختلف لكل عامل/وحدة، موجود أثناء التشغيل.
        self.assertEqual(len(set(tmpdirs)), len(tmpdirs))
        self.assertTrue(all(row[2] for row in seen))
        # بيئة نظيفة كما قبل التوازي.
        self.assertTrue(all(row[3] == "1" for row in seen))
        self.assertTrue(all(not row[4] for row in seen))
        # المجلد الجامع نُظّف كله بعد الانتهاء.
        parents = {os.path.dirname(d) for d in tmpdirs}
        self.assertEqual(len(parents), 1)
        self.assertFalse(os.path.exists(parents.pop()))

    def test_injected_runner_unchanged(self):
        seen = []

        def runner(cmd, cwd, env):
            seen.append((cmd, cwd, env))
            return 1

        result = gate.run_gate(self.root, ["studio.py"],
                               runner=runner)
        self.assertFalse(result["ok"])
        self.assertFalse(result["parallel"])
        self.assertEqual(result["returncode"], 1)
        # نداء واحد بالأمر الكامل وenv=None كما كان حرفيًا.
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0],
                         gate.build_command(result["modules"]))
        self.assertEqual(seen[0][1], os.path.abspath(self.root))
        self.assertIsNone(seen[0][2])

    def test_default_workers_capped(self):
        self.assertEqual(gate._default_workers(),
                         min(4, os.cpu_count() or 1))

    def test_real_mini_modules_in_subprocesses(self):
        tests_dir = os.path.join(self.root, "tests")
        os.makedirs(tests_dir)
        with open(os.path.join(tests_dir, "__init__.py"),
                  "w", encoding="utf-8") as f:
            f.write("")
        body = (
            "import os, tempfile, unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_tmpdir_own(self):\n"
            "        d = os.environ['TMPDIR']\n"
            "        self.assertTrue(os.path.isdir(d))\n"
            "        self.assertEqual(tempfile.gettempdir(), d)\n"
            "        with open(os.path.join(d, 'mark'), 'w') as f:\n"
            "            f.write('x')\n")
        for name in ("test_mini_a", "test_mini_b"):
            with open(os.path.join(tests_dir, name + ".py"),
                      "w", encoding="utf-8") as f:
                f.write(body)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = gate._run_modules_parallel(
                ["tests.test_mini_a", "tests.test_mini_b"],
                self.root, max_workers=2)
        self.assertTrue(result["ok"], out.getvalue())
        self.assertEqual(result["failed_modules"], [])
        self.assertIn("tests.test_mini_a", out.getvalue())


class TestTagsAndScope(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = self._td.name
        self.addCleanup(self._td.cleanup)

    def test_every_always_module_tagged(self):
        for module in gate.ALWAYS_TESTS:
            tag = gate.tag_for(module)
            self.assertTrue(tag["risk"], module)
            self.assertTrue(tag["checklist"], module)
            self.assertIn(module, gate.MODULE_TAGS)
        # وحدة متأثرة بلا وسم صريح تأخذ وسمًا افتراضيًا.
        self.assertEqual(
            gate.tag_for("tests.test_whatever")["risk"],
            "affected")
        self.assertIn("license", gate.risk_categories())

    def test_dev_scope_narrow_full_is_default(self):
        calls = []

        def fake(module, cmd, cwd, env):
            calls.append(module)
            return 0

        changed = ["tests/test_mini_a.py"]
        with contextlib.redirect_stdout(io.StringIO()):
            dev = gate.run_gate(self.root, changed,
                                scope="dev",
                                module_runner=fake)
            full = gate.run_gate(self.root, changed,
                                 module_runner=fake)
        # الضيق: المتأثر فقط؛ الافتراضي: الكامل مع ALWAYS.
        self.assertEqual(dev["modules"], ["tests.test_mini_a"])
        self.assertEqual(dev["scope"], "dev")
        self.assertEqual(full["scope"], "full")
        for module in gate.ALWAYS_TESTS:
            self.assertIn(module, full["modules"])
        self.assertIn("tests.test_mini_a", full["modules"])
        self.assertEqual(full["tags"]["tests.test_mini_a"]
                         ["risk"], "affected")

    def test_risk_category_scope_and_unknown_fails_closed(self):
        calls = []

        def fake(module, cmd, cwd, env):
            calls.append(module)
            return 0

        with contextlib.redirect_stdout(io.StringIO()):
            result = gate.run_gate(
                self.root, ["studio.py"], scope="license",
                module_runner=fake)
        self.assertEqual(result["modules"],
                         ["tests.test_license_headers"])
        self.assertEqual(calls, result["modules"])
        with self.assertRaises(gate.PrePushGateError):
            gate.run_gate(self.root, ["studio.py"],
                          scope="no-such-risk",
                          module_runner=fake)


class TestSourceReferenceScope(unittest.TestCase):
    """ثقب CI #530: حارس يقرأ مصدرًا نصيًا دون استيراده."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = self._td.name
        self.addCleanup(self._td.cleanup)
        os.makedirs(os.path.join(self.root, "tests"))
        os.makedirs(os.path.join(self.root, "lib"))
        with open(os.path.join(self.root, "tests",
                               "test_guard.py"), "w") as f:
            f.write('import os\n'
                    'src = open(os.path.join("lib", "daily.py"))\n')
        with open(os.path.join(self.root, "tests",
                               "test_studio_guard.py"), "w") as f:
            f.write('src = open("studio.py")\n')

    def test_lib_change_pulls_source_reading_guard(self):
        modules, _ = gate.map_tests(self.root, ["lib/daily.py"])
        self.assertIn("tests.test_guard", modules)

    def test_studio_change_pulls_source_reading_guard(self):
        modules, _ = gate.map_tests(self.root, ["studio.py"])
        self.assertIn("tests.test_studio_guard", modules)


if __name__ == "__main__":
    unittest.main()
