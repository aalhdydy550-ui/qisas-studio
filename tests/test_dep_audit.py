#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تدقيق التبعيات — النمط 4.17 (``lib.dep_audit``).

مكتبة قياسية فقط، بلا شبكة: المتطلبات تُكتب في ملفات مؤقتة،
والإصدارات المثبّتة تُقرأ حيًا من البيئة نفسها عبر importlib.metadata
(فالاختبار يقارن بالمثبّت فعلًا لا بإصدار مكتوب مسبقًا).
"""
from importlib import metadata as importlib_metadata
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import dep_audit


def _installed_version(name):
    return importlib_metadata.version(name)


class DepAuditTest(unittest.TestCase):
    def _audit_text(self, text):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".txt", delete=False, encoding="utf-8") as handle:
            handle.write(text)
            path = handle.name
        try:
            return dep_audit.audit(path)
        finally:
            os.unlink(path)

    def test_flags_unpinned_requirement(self):
        report = self._audit_text("PyYAML\n")
        self.assertIn("pyyaml", report["unpinned"])
        self.assertTrue(report["problems"])

    def test_flags_unpinned_range(self):
        report = self._audit_text("PyYAML>=6.0\n")
        self.assertIn("pyyaml", report["unpinned"])

    def test_detects_version_mismatch(self):
        installed = _installed_version("PyYAML")
        report = self._audit_text("PyYAML==0.0.1\n")
        self.assertEqual(1, len(report["mismatches"]))
        mismatch = report["mismatches"][0]
        self.assertEqual("pyyaml", mismatch["name"])
        self.assertEqual("0.0.1", mismatch["required"])
        self.assertEqual(installed, mismatch["installed"])

    def test_detects_missing_package(self):
        report = self._audit_text("no-such-package-xyz==1.0\n")
        self.assertIn("no-such-package-xyz", report["missing"])
        self.assertTrue(report["problems"])

    def test_pinned_matching_is_ok(self):
        installed = _installed_version("PyYAML")
        report = self._audit_text("PyYAML==%s\n" % installed)
        self.assertEqual([], report["problems"])
        self.assertEqual("ok", report["requirements"][0]["status"])
        self.assertEqual(installed, report["requirements"][0]["installed"])

    def test_lists_licenses(self):
        installed = _installed_version("PyYAML")
        report = self._audit_text("PyYAML==%s\n" % installed)
        self.assertIn("pyyaml", report["licenses"])
        self.assertNotEqual("unknown", report["licenses"]["pyyaml"])
        self.assertIn("MIT", report["licenses"]["pyyaml"])

    def test_lists_drift(self):
        # PyYAML بلا تبعيات: أي حزمة مثبّتة أخرى انحراف، ومنها pip.
        installed = _installed_version("PyYAML")
        report = self._audit_text("PyYAML==%s\n" % installed)
        self.assertIn("pip", report["drift"])
        self.assertNotIn("pyyaml", report["drift"])

    def test_parses_extras_and_comments(self):
        requirements = dep_audit.parse_requirements(
            "# تعليق\n"
            "mcp[cli]==2.3.0\n"
            "\n"
            "Pillow==13.0.0  # تعليق سطري\n")
        self.assertEqual(["mcp", "pillow"],
                         [req["name"] for req in requirements])
        self.assertTrue(all(req["pinned"] for req in requirements))
        self.assertEqual("2.3.0", requirements[0]["required_version"])
        self.assertEqual("cli", requirements[0]["extras"])

    def test_real_requirements_file(self):
        # requirements.txt الحقيقي: mcp مثبّت مطابق؛ Pillow قد ينحرف
        # في هذه البيئة (12.1.1/10.2.0 مقابل 13.0.0) فيُسجَّل فقط.
        root = Path(__file__).resolve().parent.parent
        report = dep_audit.audit(root / "requirements.txt")
        names = [req["name"] for req in report["requirements"]]
        self.assertEqual(["pillow", "mcp", "fonttools", "pyyaml"], names)
        self.assertTrue(all(req["pinned"] for req in report["requirements"]))
        mcp = [req for req in report["requirements"]
               if req["name"] == "mcp"][0]
        self.assertEqual("ok", mcp["status"])
        self.assertIn("mcp", report["licenses"])
        self.assertNotEqual("unknown", report["licenses"]["mcp"])

    def test_main_exit_codes(self):
        installed = _installed_version("PyYAML")
        with tempfile.NamedTemporaryFile(
                "w", suffix=".txt", delete=False, encoding="utf-8") as handle:
            handle.write("PyYAML==%s\n" % installed)
            good_path = handle.name
        with tempfile.NamedTemporaryFile(
                "w", suffix=".txt", delete=False, encoding="utf-8") as handle:
            handle.write("PyYAML\n")
            bad_path = handle.name
        try:
            self.assertEqual(0, dep_audit.main([good_path]))
            self.assertEqual(1, dep_audit.main([bad_path]))
            self.assertEqual(1, dep_audit.main(["/tmp/no-such-reqs.txt"]))
        finally:
            os.unlink(good_path)
            os.unlink(bad_path)


if __name__ == "__main__":
    unittest.main()
