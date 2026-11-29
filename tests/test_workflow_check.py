#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مدقق سير عمل CI — النمط 4.14 (``lib/workflow_check``).

مكتبة قياسية فقط، بلا شبكة: كل workflow يُكتب في ملف مؤقت.
"""
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import workflow_check

STUDIO_ROOT = Path(__file__).resolve().parent.parent


def _workflow(checkout=True, run="python script.py", job="test",
              extra_jobs=""):
    steps = []
    if checkout:
        steps.append("      - uses: actions/checkout@v5")
    steps.append("      - name: Run it\n        run: %s" % run)
    return (
        "name: CI\n"
        "on: [push]\n"
        "jobs:\n"
        "  %s:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n%s\n%s"
        % (job, "\n".join(steps), extra_jobs)
    )


class WorkflowCheckTest(unittest.TestCase):
    def _check_text(self, text):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".yml", delete=False, encoding="utf-8") as handle:
            handle.write(text)
            path = handle.name
        try:
            return workflow_check.check_workflows([path])
        finally:
            os.unlink(path)

    def test_rejects_repo_script_without_checkout(self):
        errors = self._check_text(_workflow(checkout=False))
        self.assertTrue(errors, "يجب رفض run: python script.py بلا checkout")
        self.assertIn("script.py", errors[0])
        self.assertIn("checkout", errors[0])

    def test_rejects_shell_script_without_checkout(self):
        errors = self._check_text(
            _workflow(checkout=False, run="./deploy.sh"))
        self.assertTrue(errors, "يجب رفض run: ./deploy.sh بلا checkout")
        self.assertIn("deploy.sh", errors[0])

    def test_rejects_repo_module_without_checkout(self):
        errors = self._check_text(
            _workflow(checkout=False, run="python -m lib.smoke_report"))
        self.assertTrue(
            errors, "يجب رفض run: python -m lib.smoke_report بلا checkout")
        self.assertIn("lib.smoke_report", errors[0])

    def test_accepts_repo_script_with_checkout(self):
        errors = self._check_text(_workflow(checkout=True))
        self.assertEqual([], errors)

    def test_accepts_plain_shell_without_checkout(self):
        errors = self._check_text(
            _workflow(checkout=False, run="echo hello"))
        self.assertEqual([], errors, "أمر shell عادي بلا سكربت لا يحتاج checkout")

    def test_accepts_stdlib_module_without_checkout(self):
        errors = self._check_text(
            _workflow(checkout=False,
                      run="python -m unittest discover -s tests -v"))
        self.assertEqual([], errors, "وحدة مكتبة قياسية ليست سكربت مستودع")

    def test_checkout_in_other_job_does_not_count(self):
        text = _workflow(checkout=False, job="build")
        text += (
            "  other:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - uses: actions/checkout@v5\n"
        )
        errors = self._check_text(text)
        self.assertTrue(errors, "checkout في مهمة أخرى لا يغطي هذه المهمة")
        self.assertIn("build", errors[0])

    def test_rejects_duplicate_yaml_key(self):
        text = (
            "name: CI\n"
            "name: CI again\n"
            "on: [push]\n"
            "jobs:\n"
            "  test:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - uses: actions/checkout@v5\n"
        )
        errors = self._check_text(text)
        self.assertTrue(errors, "يجب رفض مفتاح YAML مكرر")
        self.assertIn("name", errors[0])
        self.assertIn("مكرر", errors[0])

    def test_rejects_duplicate_nested_key(self):
        text = (
            "name: CI\n"
            "on: [push]\n"
            "jobs:\n"
            "  test:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - uses: actions/checkout@v5\n"
            "      - name: dup\n"
            "        run: echo a\n"
            "        run: echo b\n"
        )
        errors = self._check_text(text)
        self.assertTrue(errors, "يجب رفض مفتاح مكرر داخل mapping متداخل")
        self.assertIn("run", errors[0])

    def test_accepts_current_ci_yml(self):
        errors = workflow_check.check_workflows(
            [STUDIO_ROOT / ".github/workflows/ci.yml"])
        self.assertEqual([], errors, "ci.yml الحالي يجب أن يجتاز فحصه الذاتي")

    def test_missing_file_is_error(self):
        errors = workflow_check.check_workflows(["/tmp/no-such-workflow.yml"])
        self.assertTrue(errors)

    def test_invalid_yaml_is_error(self):
        errors = self._check_text("name: [unclosed\n")
        self.assertTrue(errors)

    def test_main_exit_codes(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".yml", delete=False, encoding="utf-8") as handle:
            handle.write(_workflow(checkout=False))
            bad_path = handle.name
        with tempfile.NamedTemporaryFile(
                "w", suffix=".yml", delete=False, encoding="utf-8") as handle:
            handle.write(_workflow(checkout=True))
            good_path = handle.name
        try:
            self.assertEqual(1, workflow_check.main([bad_path]))
            self.assertEqual(0, workflow_check.main([good_path]))
        finally:
            os.unlink(bad_path)
            os.unlink(good_path)


if __name__ == "__main__":
    unittest.main()
