#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حارس دفعة الدفع وترتيب البطاقات (2026-12-26).

يعيد إنتاج حادثتين بفشل ونجاح:
- CI #541: توصيل pcp_link_patterns في daily/wiring_guard
  دُفع دون الوحدة نفسها فانكسر البعيد.
- cli_parser_tail: studio.py يستوردها؛ دفع studio.py قبلها
  في بطاقة أولى يترك حالة وسيطة مكسورة، والعكس آمن.
الحالتان تُختبَران على الشجرة الحقيقية وعلى أشجار اصطناعية
صغيرة تثبّت القواعد (خطوات فقط، استيراد محروس بـtry،
وحدة مفقودة في كل مكان، بطاقة فارغة/مكررة...).
"""
import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import push_batch_guard as guard

ROOT = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))


def _all_local_paths(root=ROOT):
    """كل مسارات lib/*.py وstudio.py بصيغة posix نسبية."""
    paths = {"studio.py"}
    lib_dir = os.path.join(root, "lib")
    for name in os.listdir(lib_dir):
        if name.endswith(".py"):
            paths.add("lib/" + name)
    return paths


class _TreeCase(unittest.TestCase):
    """شجرة استوديو اصطناعية صغيرة في مجلد مؤقت."""

    def setUp(self):
        self.root = tempfile.mkdtemp(
            prefix="push-batch-guard-")
        self.addCleanup(shutil.rmtree, self.root,
                        ignore_errors=True)

    def write(self, rel_path, text):
        full = os.path.join(self.root, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)
        return rel_path


class TestWiredModulesInBatch(_TreeCase):
    """فحص «كل موصول موجود في الدفعة أو على البعيد»."""

    def _wiring_tree(self):
        self.write("lib/pcp_link_patterns.py",
                   "def plan():\n    return {}\n")
        self.write("lib/daily.py",
                   "def run(result):\n"
                   "    try:\n"
                   "        from lib import "
                   "pcp_link_patterns as _pcp\n"
                   "        result['steps']"
                   "['pcp_link_patterns'] = _pcp.plan()\n"
                   "    except Exception:\n"
                   "        result['steps']"
                   "['pcp_link_patterns'] = {'error': 1}\n")
        self.write("lib/wiring_guard.py",
                   "STEPS_EXCEPTIONS = "
                   "{'pcp_link_patterns': 'plan only'}\n")

    def test_ci541_reproduced_wiring_without_module(self):
        self._wiring_tree()
        report = guard.check_wired_modules_in_batch(
            self.root,
            ["lib/daily.py", "lib/wiring_guard.py"],
            remote_files={"lib/daily.py",
                          "lib/wiring_guard.py"})
        self.assertFalse(report["ok"])
        self.assertEqual(
            [entry["module"] for entry in report["missing"]],
            ["pcp_link_patterns"])
        entry = report["missing"][0]
        self.assertEqual(entry["path"],
                         "lib/pcp_link_patterns.py")
        self.assertEqual(entry["referenced_by"],
                         ["lib/daily.py",
                          "lib/wiring_guard.py"])
        self.assertIn("import", entry["via"])
        self.assertIn("steps", entry["via"])
        self.assertTrue(any("CI #541" in problem
                            for problem in report["problems"]))
        with self.assertRaises(guard.PushBatchGuardError):
            guard.require_ok(report)

    def test_module_in_same_batch_passes(self):
        self._wiring_tree()
        report = guard.check_wired_modules_in_batch(
            self.root,
            ["lib/daily.py", "lib/wiring_guard.py",
             "lib/pcp_link_patterns.py"],
            remote_files=set())
        self.assertTrue(report["ok"], report["problems"])
        self.assertIs(guard.require_ok(report), report)

    def test_module_already_on_remote_passes(self):
        self._wiring_tree()
        # remote_files قاموس بصمات كما ترجعه البوابة.
        report = guard.check_wired_modules_in_batch(
            self.root,
            ["lib/daily.py", "lib/wiring_guard.py"],
            remote_files={"lib/pcp_link_patterns.py": "abc"})
        self.assertTrue(report["ok"], report["problems"])

    def test_steps_registration_alone_counts_as_wiring(self):
        self.write("lib/only_steps.py", "X = 1\n")
        self.write("lib/daily.py",
                   "def run(result):\n"
                   "    result['steps']['only_steps'] = {}\n")
        report = guard.check_wired_modules_in_batch(
            self.root, ["lib/daily.py"], remote_files=set())
        self.assertFalse(report["ok"])
        self.assertEqual(report["missing"][0]["via"],
                         ["steps"])

    def test_wiring_file_outside_batch_not_checked(self):
        # توصيل محلي لم يحن دوره: بطاقة لا تحمل ملف التوصيل
        # لا تُمنع بسببه — ترتيب البطاقات فحص آخر.
        self._wiring_tree()
        self.write("lib/other.py", "X = 1\n")
        report = guard.check_wired_modules_in_batch(
            self.root, ["lib/other.py"], remote_files=set())
        self.assertTrue(report["ok"], report["problems"])
        self.assertEqual(report["wiring_files"], [])

    def test_explicit_wiring_files_forces_check(self):
        self._wiring_tree()
        report = guard.check_wired_modules_in_batch(
            self.root, ["lib/other.py"], remote_files=set(),
            wiring_files=["lib/daily.py"])
        self.assertFalse(report["ok"])

    def test_module_missing_everywhere_fails(self):
        self.write("lib/daily.py",
                   "from lib import ghost_module\n")
        report = guard.check_wired_modules_in_batch(
            self.root, ["lib/daily.py"], remote_files=set())
        self.assertFalse(report["ok"])
        self.assertEqual(report["missing"][0]["path"],
                         "lib/ghost_module.py")

    def test_stdlib_bare_import_not_counted(self):
        self.write("lib/queue.py", "X = 1\n")
        self.write("lib/daily.py", "import queue\n")
        report = guard.check_wired_modules_in_batch(
            self.root, ["lib/daily.py"], remote_files=set())
        self.assertTrue(report["ok"], report["problems"])


class TestCardPlan(_TreeCase):
    """فحص ترتيب البطاقات بلا حالة وسيطة مكسورة."""

    def _tail_tree(self):
        self.write("lib/cli_parser_tail.py",
                   "def register_tail_commands(sub, cls):\n"
                   "    pass\n")
        self.write("studio.py",
                   "def main():\n"
                   "    from lib.cli_parser_tail import "
                   "register_tail_commands\n")

    def test_studio_before_tail_breaks_intermediate(self):
        self._tail_tree()
        report = guard.check_card_plan(
            self.root,
            [["studio.py"], ["lib/cli_parser_tail.py"]],
            remote_files=set())
        self.assertFalse(report["ok"])
        self.assertFalse(report["cards"][0]["ok"])
        self.assertTrue(report["cards"][1]["ok"])
        entry = report["cards"][0]["missing"][0]
        self.assertEqual(entry["module"], "cli_parser_tail")
        self.assertEqual(entry["later_card"], 2)
        self.assertEqual(entry["referenced_by"], ["studio.py"])

    def test_tail_before_studio_is_safe(self):
        self._tail_tree()
        report = guard.check_card_plan(
            self.root,
            [["lib/cli_parser_tail.py"], ["studio.py"]],
            remote_files=set())
        self.assertTrue(report["ok"], report["problems"])

    def test_tail_already_on_remote_is_safe(self):
        self._tail_tree()
        report = guard.check_card_plan(
            self.root, [["studio.py"]],
            remote_files={"lib/cli_parser_tail.py"})
        self.assertTrue(report["ok"], report["problems"])

    def test_same_card_is_safe(self):
        self._tail_tree()
        report = guard.check_card_plan(
            self.root,
            [["studio.py", "lib/cli_parser_tail.py"]],
            remote_files=set())
        self.assertTrue(report["ok"], report["problems"])

    def test_missing_from_plan_and_remote_fails(self):
        self._tail_tree()
        report = guard.check_card_plan(
            self.root, [["studio.py"]], remote_files=set())
        self.assertFalse(report["ok"])
        entry = report["cards"][0]["missing"][0]
        self.assertIsNone(entry["later_card"])

    def test_relative_import_ordering(self):
        self.write("lib/a.py", "from . import b\n")
        self.write("lib/b.py", "X = 1\n")
        bad = guard.check_card_plan(
            self.root, [["lib/a.py"], ["lib/b.py"]],
            remote_files=set())
        self.assertFalse(bad["ok"])
        good = guard.check_card_plan(
            self.root, [["lib/b.py"], ["lib/a.py"]],
            remote_files=set())
        self.assertTrue(good["ok"], good["problems"])

    def test_empty_duplicate_and_missing_local_fail(self):
        self.write("lib/a.py", "X = 1\n")
        report = guard.check_card_plan(
            self.root,
            [[], ["lib/a.py"], ["lib/a.py", "lib/nope.py"]],
            remote_files=set())
        self.assertFalse(report["ok"])
        text = "\n".join(report["problems"])
        self.assertIn("فارغة", text)
        self.assertIn("مكرر", text)
        self.assertIn("lib/nope.py", text)


class TestRealTree(unittest.TestCase):
    """الحادثتان على ملفات الشجرة الحقيقية نفسها."""

    def test_real_ci541_batch_without_pcp_module(self):
        remote = _all_local_paths() - {
            "lib/pcp_link_patterns.py"}
        report = guard.check_wired_modules_in_batch(
            ROOT, ["lib/daily.py", "lib/wiring_guard.py"],
            remote_files=remote)
        self.assertFalse(report["ok"])
        self.assertEqual(
            [entry["module"] for entry in report["missing"]],
            ["pcp_link_patterns"])

    def test_real_batch_with_pcp_module_passes(self):
        remote = _all_local_paths() - {
            "lib/pcp_link_patterns.py"}
        report = guard.check_wired_modules_in_batch(
            ROOT,
            ["lib/daily.py", "lib/wiring_guard.py",
             "lib/pcp_link_patterns.py"],
            remote_files=remote)
        self.assertTrue(report["ok"], report["problems"])

    def test_real_studio_before_cli_parser_tail_breaks(self):
        remote = _all_local_paths() - {
            "studio.py", "lib/cli_parser_tail.py"}
        report = guard.check_card_plan(
            ROOT,
            [["studio.py"], ["lib/cli_parser_tail.py"]],
            remote_files=remote)
        self.assertFalse(report["ok"])
        self.assertEqual(
            [entry["module"]
             for entry in report["cards"][0]["missing"]],
            ["cli_parser_tail"])
        self.assertEqual(
            report["cards"][0]["missing"][0]["later_card"], 2)

    def test_real_cli_parser_tail_before_studio_safe(self):
        remote = _all_local_paths() - {
            "studio.py", "lib/cli_parser_tail.py"}
        report = guard.check_card_plan(
            ROOT,
            [["lib/cli_parser_tail.py"], ["studio.py"]],
            remote_files=remote)
        self.assertTrue(report["ok"], report["problems"])


class TestGateWiring(_TreeCase):
    """توصيل الحارس ببوابة ما قبل الدفع (جولة «كلها» بند 1)."""

    def test_always_tests_and_tag_registered(self):
        from lib import pre_push_gate as gate
        self.assertIn("tests.test_push_batch_guard_2026_12",
                      gate.ALWAYS_TESTS)
        self.assertEqual(
            gate.tag_for("tests.test_push_batch_guard_2026_12")
            ["risk"], "push-batch")
        # مستورد إنتاجي فعلي لا ذكر نصي.
        self.assertIs(gate._push_batch_guard, guard)

    def test_completeness_unverified_and_card_mismatch(self):
        from lib import pre_push_gate as gate
        self.write("lib/tail.py", "X = 1\n")
        self.write("studio.py", "from lib import tail\n")
        unverified = gate.check_batch_completeness(
            self.root, ["studio.py"], None)
        self.assertFalse(unverified["ok"])
        self.assertIn("لم يُتحقق من البعيد",
                      unverified["problems"][0])
        mismatch = gate.check_batch_completeness(
            self.root, ["studio.py"], [],
            cards=[["lib/tail.py"], ["studio.py"]])
        self.assertFalse(mismatch["ok"])
        self.assertTrue(any("لا تطابق الدفعة" in problem
                            for problem in mismatch["problems"]))

    def test_script_cards_plan_rejects_bad_order(self):
        # سكربت البوابة: --cards بترتيب مكسور يرفض قبل أي
        # اختبار/بطاقة، والترتيب الآمن يمر في وضع جاف.
        self.write("lib/tail.py", "X = 1\n")
        self.write("studio.py", "from lib import tail\n")
        spec = importlib.util.spec_from_file_location(
            "pre_push_gate_script_guard",
            os.path.join(ROOT, "scripts", "pre_push_gate.py"))
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        self.assertEqual(
            script._parse_cards("lib/tail.py;studio.py"),
            [["lib/tail.py"], ["studio.py"]])
        info = {"source": "live", "cache_age_seconds": 0}
        with mock.patch.dict(
                os.environ, {"QISAS_GATE_HIT_LOG": ""}), \
                mock.patch.object(
                    script.gate, "fetch_remote_shas_info",
                    return_value=({}, info)):
            with contextlib.redirect_stdout(io.StringIO()):
                bad = script.main([
                    "--root", self.root,
                    "--files", "studio.py,lib/tail.py",
                    "--cards", "studio.py;lib/tail.py",
                    "--dry-run"])
                good = script.main([
                    "--root", self.root,
                    "--files", "studio.py,lib/tail.py",
                    "--cards", "lib/tail.py;studio.py",
                    "--dry-run"])
        self.assertEqual(bad, 1)
        self.assertEqual(good, 0)


if __name__ == "__main__":
    unittest.main()
