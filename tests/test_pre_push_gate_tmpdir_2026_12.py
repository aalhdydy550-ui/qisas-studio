#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""TMPDIR البوابة على قرص مساحة العمل (26 ديسمبر 2026).

/tmp عندنا tmpfs ‏512M امتلأ مرتين في يوم فعطّل بوابة
ما قبل الدفع، ونجحت يدويًا بـTMPDIR على قرص مساحة
العمل. الافتراضي أولًا كان <root>/.gate-tmp فالتقطته
فحوص الشجرة الحية نسخًا متداخلة وأسقطت test_doctor
وtest_license_headers؛ الآن القاعدة شقيقة للجذر خارج
شجرته (<parent>/.<root-name>-gate-tmp) على القرص نفسه،
بلا مخلفات بعد التشغيل، وتنظيف مخلفاتنا القديمة وحدها
بلا لمس ملفات غيرنا، وأي تجاوز داخل الشجرة يُتجاهل.
"""
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import pre_push_gate as gate


def _sibling_base(root):
    root_abs = os.path.abspath(root)
    return os.path.join(
        os.path.dirname(root_abs),
        ".%s-gate-tmp" % os.path.basename(root_abs))


class TestGateTmpBase(unittest.TestCase):
    def test_default_base_is_sibling_outside_tree(self):
        with tempfile.TemporaryDirectory() as root:
            base = gate.gate_tmp_base(root, environ={})
            self.assertEqual(base, _sibling_base(root))
            # خارج الشجرة: لا الجذر ولا داخله، فلا تلتقطه
            # فحوص الشجرة الحية ولا يُنسخ متداخلًا.
            self.assertFalse(gate._inside_tree(base, root))
            self.assertEqual(os.path.dirname(base),
                             os.path.dirname(
                                 os.path.abspath(root)))

    def test_override_inside_tree_ignored(self):
        with tempfile.TemporaryDirectory() as root:
            inside = os.path.join(root, ".gate-tmp")
            self.assertEqual(
                gate.gate_tmp_base(
                    root,
                    environ={"QISAS_GATE_TMPDIR": inside}),
                _sibling_base(root))
            env = {"TMPDIR": inside}
            base = gate.ensure_gate_tmpdir(root, environ=env)
            self.addCleanup(shutil.rmtree, base,
                            ignore_errors=True)
            self.assertEqual(base, _sibling_base(root))
            self.assertEqual(env["TMPDIR"], base)

    def test_env_override_wins_and_blank_ignored(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(
                gate.gate_tmp_base(
                    root, environ={"QISAS_GATE_TMPDIR": "/data/x"}),
                "/data/x")
            self.assertEqual(gate.gate_tmp_base(
                root, environ={"QISAS_GATE_TMPDIR": "  "}),
                _sibling_base(root))

    def test_ensure_replaces_missing_and_tmp(self):
        with tempfile.TemporaryDirectory() as root:
            env = {}
            base = gate.ensure_gate_tmpdir(root, environ=env)
            self.addCleanup(shutil.rmtree, base,
                            ignore_errors=True)
            self.assertEqual(env["TMPDIR"], base)
            self.assertEqual(env["TEMP"], base)
            self.assertEqual(env["TMP"], base)
            self.assertTrue(os.path.isdir(base))
            env2 = {"TMPDIR": "/tmp"}
            self.assertEqual(
                gate.ensure_gate_tmpdir(root, environ=env2), base)
            self.assertEqual(env2["TMPDIR"], base)

    def test_ensure_respects_explicit_outside_tmp(self):
        with tempfile.TemporaryDirectory() as root:
            env = {"TMPDIR": "/data/manual-tmp"}
            self.assertEqual(
                gate.ensure_gate_tmpdir(root, environ=env),
                "/data/manual-tmp")
            self.assertEqual(env["TMPDIR"], "/data/manual-tmp")
            self.assertFalse(os.path.exists(
                os.path.join(root, ".gate-tmp")))


class TestGateTmpCleanup(unittest.TestCase):
    def test_parallel_run_uses_base_and_leaves_nothing(self):
        seen = {}

        def runner(module, cmd, cwd, env):
            seen[module] = env["TMPDIR"]
            # ملف كبير نسبيًا داخل TMPDIR العامل: مكانه
            # قاعدة مساحة العمل لا tmpfs.
            with open(os.path.join(env["TMPDIR"], "blob"),
                      "wb") as fh:
                fh.write(b"x" * 1024)
            return 0

        with tempfile.TemporaryDirectory() as root:
            result = gate._run_modules_parallel(
                ["tests.test_x"], root, module_runner=runner)
            base = _sibling_base(root)
            self.addCleanup(shutil.rmtree, base,
                            ignore_errors=True)
            self.assertTrue(result["ok"])
            self.assertEqual(result["tmp_base"], base)
            self.assertTrue(seen["tests.test_x"].startswith(
                base + os.sep))
            # لا مخلفات: القاعدة فارغة بعد الانتهاء.
            self.assertEqual(os.listdir(base), [])

    def test_stale_cleanup_touches_only_own_old_dirs(self):
        with tempfile.TemporaryDirectory() as root:
            base = gate.gate_tmp_base(root, environ={})
            self.addCleanup(shutil.rmtree, base,
                            ignore_errors=True)
            os.makedirs(base)
            old_own = os.path.join(base, "pre-push-gate-old")
            recent_own = os.path.join(base, "pre-push-gate-new")
            other = os.path.join(base, "someone-elses")
            for path in (old_own, recent_own, other):
                os.makedirs(path)
                with open(os.path.join(path, "keep"), "w") as fh:
                    fh.write("x")
            stale = time.time() - gate.GATE_TMP_STALE_SECONDS - 60
            os.utime(old_own, (stale, stale))
            os.utime(other, (stale, stale))
            gate._prepare_gate_tmp_base(base)
            self.assertFalse(os.path.exists(old_own))
            self.assertTrue(os.path.isfile(
                os.path.join(recent_own, "keep")))
            self.assertTrue(os.path.isfile(
                os.path.join(other, "keep")))

    def test_gate_tmp_excluded_from_changed_files(self):
        with tempfile.TemporaryDirectory() as root:
            # قاعدة جديدة خارج الشجرة + مخلفات قديمة
            # داخلها (.gate-tmp/pre-push-gate-*): لا شيء
            # منهما تغيير قابل للدفع.
            base = gate._prepare_gate_tmp_base(
                gate.gate_tmp_base(root, environ={}))
            self.addCleanup(shutil.rmtree, base,
                            ignore_errors=True)
            legacy = os.path.join(
                root, ".gate-tmp", "pre-push-gate-old")
            os.makedirs(legacy)
            for folder in (base, legacy):
                with open(os.path.join(folder, "leftover.py"),
                          "w") as fh:
                    fh.write("x")
            changed = gate.changed_since(root, 0)
            self.assertFalse(any(
                "gate-tmp" in path for path in changed))


if __name__ == "__main__":
    unittest.main()
