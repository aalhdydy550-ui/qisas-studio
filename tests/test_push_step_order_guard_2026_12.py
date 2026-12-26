#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حارس ترتيب خطوات الدفع (2026-12-26، درس CI #545).

ci.yml الجديد وtest_ci_skips المتوقع نصه انفصلا على خطوتين
فبقي رأس أحمر ساعات. الحارس: الطرفان في خطة واحدة وخطوتين
مختلفتين = رفض أيًا كان الترتيب؛ الخطوة نفسها = سليم؛ طرف
واحد في الخطة = تحذير لا رفض. يُختبر على شجرة اصطناعية وعلى
حالة ci.yml/test_ci_skips الحقيقية في الشجرة.
"""
import importlib.util
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SPEC = importlib.util.spec_from_file_location(
    "push_step_order_guard",
    os.path.join(ROOT, "scripts", "push_step_order_guard.py"))
guard = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(guard)

CI = ".github/workflows/ci.yml"
TEST = "tests/test_ci_skips.py"


class _TreeCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="step-order-guard-")
        self.addCleanup(shutil.rmtree, self.root,
                        ignore_errors=True)
        self.write(CI, "jobs: {}\n")
        self.write(TEST,
                   "import os\n"
                   "path = os.path.join(STUDIO_DIR, '.github',\n"
                   "                    'workflows', 'ci.yml')\n"
                   "content = open(path).read()\n")

    def write(self, rel_path, text):
        full = os.path.join(self.root, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)


class TestStepOrder(_TreeCase):
    def test_extract_join_tail(self):
        with open(os.path.join(self.root, TEST),
                  encoding="utf-8") as handle:
            refs = guard.extract_text_references(handle.read())
        self.assertEqual(refs, {CI})

    def test_same_step_ok(self):
        report = guard.check_step_order(self.root, [[CI, TEST]])
        self.assertTrue(report["ok"], report["problems"])
        self.assertEqual(report["warnings"], [])

    def test_file_first_test_later_rejected(self):
        report = guard.check_step_order(
            self.root, [[CI], [TEST]])
        self.assertFalse(report["ok"])
        self.assertIn("CI #545", report["problems"][0])

    def test_test_first_file_later_rejected(self):
        report = guard.check_step_order(
            self.root, [[TEST], [CI]])
        self.assertFalse(report["ok"])
        self.assertIn(TEST, report["problems"][0])
        self.assertIn(CI, report["problems"][0])

    def test_one_side_only_warns_not_rejects(self):
        report = guard.check_step_order(self.root, [[CI]])
        self.assertTrue(report["ok"], report["problems"])
        self.assertTrue(any(TEST in warning
                            for warning in report["warnings"]))

    def test_duplicate_and_empty_step_rejected(self):
        report = guard.check_step_order(
            self.root, [[CI, TEST], [], [CI]])
        self.assertFalse(report["ok"])


class TestRealCiSkipsCase(unittest.TestCase):
    """حالة الحادثة نفسها على الشجرة الحقيقية."""

    def test_real_test_reads_ci_yml(self):
        with open(os.path.join(ROOT, TEST),
                  encoding="utf-8") as handle:
            refs = guard.extract_text_references(handle.read())
        self.assertIn(CI, refs)

    def test_real_split_rejected_both_orders(self):
        for steps in ([[CI], [TEST]], [[TEST], [CI]]):
            report = guard.check_step_order(ROOT, steps)
            self.assertFalse(report["ok"], steps)
            self.assertTrue(
                any("CI #545" in problem
                    for problem in report["problems"]),
                report["problems"])

    def test_real_same_step_ok(self):
        report = guard.check_step_order(ROOT, [[CI, TEST]])
        self.assertTrue(report["ok"], report["problems"])


if __name__ == "__main__":
    unittest.main()
