#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات ضاغط مخرجات الأوامر المطوّلة (lib.output_compress) — نمط م1.

من تقرير مسح MCP-SuperAssistant-G
(``~/workspace/studio-work/mcp-superassistant-g-survey/REPORT-AR.md`` §3 بند 1):
ملخّص حتمي يبقي الفشل والعدّادات والأسطر الحاسمة ويحذف ضجيج
النجاح، بقائمة سماح صارمة وضمانة إعادة التشغيل الخام.

تعمل بـ `python3 -m unittest tests.test_output_compress -v` من
~/workspace/studio/. بلا شبكة وبلا ملفات حقيقية.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import output_compress

# مخرجات unittest ناجحة بالكامل (5,822 اختبارًا كمثال رقمي).
UNITTEST_OK = """\
......................................................................
......................................................................
Ran 5822 tests in 123.456s

OK
"""

# مخرجات unittest فيها فشل واحد وسط ضجيج نجاح.
UNITTEST_ONE_FAILURE = """\
......................................................................
......................................................................
======================================================================
FAIL: test_doctor_reports_all_green (tests.test_doctor.TestDoctor)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/hatch/workspace/studio/tests/test_doctor.py", line 42, in test_doctor_reports_all_green
    self.assertEqual(result["green"], 40)
AssertionError: 39 != 40
----------------------------------------------------------------------
Ran 5822 tests in 123.456s

FAILED (failures=1)
"""

BUILD_LOG = """\
[build] compiling lib/foo.py
[build] compiling lib/bar.py
WARNING: lib/bar.py:12: unused import 'os'
ERROR: lib/baz.py:7: undefined name 'melt'
[build] 2 files compiled, 1 error, 1 warning
"""

FILE_LIST = """\
/home/hatch/workspace/studio/lib/arabic_text.py
/home/hatch/workspace/studio/lib/output_compress.py
/home/hatch/workspace/studio/tests/test_arabic_text.py
/home/hatch/workspace/studio/README.md
/home/hatch/workspace/studio/studio.py
/home/hatch/workspace/studio/docs/skill/SKILL.md
"""

ERROR_TEXT = """\
Traceback (most recent call last):
  File "/home/hatch/workspace/studio/studio.py", line 10, in main
    run()
  File "/home/hatch/workspace/studio/lib/check.py", line 5, in run
    raise RuntimeError("melt binary missing")
RuntimeError: melt binary missing
"""

GENERIC_TEXT = """\
line one
line two
line three
line four
line five
line six
line seven
line eight
"""


class TestDetectKind(unittest.TestCase):
    def test_detect_unittest_ok(self):
        self.assertEqual(output_compress.detect_kind(UNITTEST_OK), "unittest")

    def test_detect_unittest_failure(self):
        self.assertEqual(
            output_compress.detect_kind(UNITTEST_ONE_FAILURE), "unittest"
        )

    def test_detect_build(self):
        self.assertEqual(output_compress.detect_kind(BUILD_LOG), "build")

    def test_detect_file_list(self):
        self.assertEqual(output_compress.detect_kind(FILE_LIST), "file_list")

    def test_detect_error(self):
        self.assertEqual(output_compress.detect_kind(ERROR_TEXT), "error")

    def test_detect_generic(self):
        self.assertEqual(output_compress.detect_kind(GENERIC_TEXT), "generic")

    def test_detect_empty_is_generic(self):
        self.assertEqual(output_compress.detect_kind(""), "generic")


class TestCompressUnittest(unittest.TestCase):
    def test_all_pass_5822(self):
        result = output_compress.compress_output(UNITTEST_OK)
        self.assertEqual(result["kind"], "unittest")
        self.assertEqual(result["counts"]["tests_run"], 5822)
        self.assertEqual(result["counts"]["failures"], 0)
        self.assertEqual(result["counts"]["errors"], 0)
        self.assertEqual(result["counts"]["passed"], 5822)
        self.assertEqual(result["failures"], [])
        self.assertFalse(result["raw_needed"])
        self.assertGreater(result["dropped_lines"], 0)
        # سطرا النتيجة النهائية باقيان، ونقاط التقدم محذوفة.
        self.assertIn("Ran 5822 tests in 123.456s", result["kept_lines"])
        self.assertIn("OK", result["kept_lines"])
        self.assertNotIn("." * 70, result["kept_lines"])

    def test_one_failure_keeps_name_and_drops_noise(self):
        result = output_compress.compress_output(UNITTEST_ONE_FAILURE)
        self.assertEqual(result["kind"], "unittest")
        self.assertEqual(result["counts"]["tests_run"], 5822)
        self.assertEqual(result["counts"]["failures"], 1)
        self.assertEqual(result["counts"]["passed"], 5821)
        self.assertEqual(
            result["failures"],
            ["test_doctor_reports_all_green (tests.test_doctor.TestDoctor)"],
        )
        kept = "\n".join(result["kept_lines"])
        self.assertIn("test_doctor_reports_all_green", kept)
        self.assertIn("FAILED (failures=1)", kept)
        self.assertNotIn("." * 70, result["kept_lines"])
        self.assertGreater(result["dropped_lines"], 0)

    def test_explicit_kind_overrides_detection(self):
        result = output_compress.compress_output(UNITTEST_OK, kind="unittest")
        self.assertEqual(result["kind"], "unittest")
        self.assertEqual(result["counts"]["tests_run"], 5822)

    def test_deterministic(self):
        first = output_compress.compress_output(UNITTEST_ONE_FAILURE)
        second = output_compress.compress_output(UNITTEST_ONE_FAILURE)
        self.assertEqual(first, second)


class TestCompressOtherKinds(unittest.TestCase):
    def test_build_keeps_errors_and_warnings(self):
        result = output_compress.compress_output(BUILD_LOG, kind="build")
        self.assertEqual(result["kind"], "build")
        self.assertEqual(result["counts"]["errors"], 1)
        self.assertEqual(result["counts"]["warnings"], 1)
        self.assertEqual(len(result["failures"]), 1)
        self.assertIn("undefined name", result["failures"][0])
        kept = "\n".join(result["kept_lines"])
        self.assertIn("WARNING", kept)
        self.assertIn("ERROR", kept)
        self.assertNotIn("compiling lib/foo.py", kept)

    def test_file_list_counts_extensions_and_keeps_critical(self):
        result = output_compress.compress_output(FILE_LIST, kind="file_list")
        self.assertEqual(result["kind"], "file_list")
        self.assertEqual(result["counts"]["files"], 6)
        self.assertEqual(result["counts"]["extensions"][".py"], 4)
        self.assertEqual(result["counts"]["extensions"][".md"], 2)
        self.assertIn("6", result["summary"])
        kept = "\n".join(result["kept_lines"])
        self.assertIn("test_arabic_text.py", kept)
        self.assertLess(len(result["kept_lines"]), 6)

    def test_error_keeps_last_traceback_line(self):
        result = output_compress.compress_output(ERROR_TEXT, kind="error")
        self.assertEqual(result["kind"], "error")
        self.assertEqual(result["failures"], ["RuntimeError: melt binary missing"])
        self.assertIn("RuntimeError: melt binary missing", result["kept_lines"])
        self.assertGreater(result["dropped_lines"], 0)
        self.assertIn("RuntimeError", result["summary"])

    def test_generic_keeps_first_and_last_lines(self):
        result = output_compress.compress_output(GENERIC_TEXT, kind="generic")
        self.assertEqual(result["kind"], "generic")
        self.assertEqual(result["counts"]["lines"], 8)
        self.assertIn("line one", result["kept_lines"])
        self.assertIn("line eight", result["kept_lines"])
        self.assertGreater(result["dropped_lines"], 0)

    def test_empty_input(self):
        result = output_compress.compress_output("")
        self.assertEqual(result["kind"], "generic")
        self.assertEqual(result["counts"]["lines"], 0)
        self.assertEqual(result["kept_lines"], [])
        self.assertEqual(result["failures"], [])
        self.assertEqual(result["dropped_lines"], 0)
        self.assertFalse(result["raw_needed"])
        self.assertIn("فارغة", result["summary"])

    def test_none_input_is_empty(self):
        result = output_compress.compress_output(None)
        self.assertEqual(result["counts"]["lines"], 0)


class TestAllowlist(unittest.TestCase):
    def test_allowed_read_build_test_commands(self):
        for command in [
            "python3 -m unittest discover -s tests",
            "python3 -m unittest tests.test_output_compress -v",
            "make build",
            "ls -la lib/",
            "grep -rn TODO lib/",
            "git status",
            "git log --oneline",
            "python3 studio.py doctor",
        ]:
            with self.subTest(command=command):
                self.assertTrue(output_compress.should_compress(command))

    def test_reject_file_modification(self):
        for command in [
            "rm -rf build/",
            "mv old.py new.py",
            "cp a.py b.py",
            "sed -i s/x/y/ file.py",
            "touch new_file.py",
            "mkdir -p out",
            "git commit -m fix",
            "git push origin main",
            "git checkout main",
        ]:
            with self.subTest(command=command):
                self.assertFalse(output_compress.should_compress(command))

    def test_reject_python_c(self):
        self.assertFalse(output_compress.should_compress("python3 -c 'print(1)'"))
        self.assertFalse(output_compress.should_compress('python -c "import os"'))

    def test_reject_heredoc_redirect_pipe(self):
        for command in [
            "cat << 'EOF'",
            "python3 -m unittest > out.txt",
            "make build 2>&1",
            "ls lib/ | head -20",
            "grep foo lib/ < input.txt",
        ]:
            with self.subTest(command=command):
                self.assertFalse(output_compress.should_compress(command))

    def test_reject_machine_output_flags(self):
        self.assertFalse(
            output_compress.should_compress("git log --json")
        )
        self.assertFalse(
            output_compress.should_compress("git status --porcelain")
        )

    def test_reject_full_log_or_audit(self):
        for command in [
            "python3 studio.py check --full",
            "python3 studio.py audit",
            "tail -f studio.log",
            "python3 -m unittest --verbose",
        ]:
            with self.subTest(command=command):
                self.assertFalse(output_compress.should_compress(command))

    def test_reject_empty_command(self):
        self.assertFalse(output_compress.should_compress(""))
        self.assertFalse(output_compress.should_compress("   "))

    def test_refusal_raises_clear_error(self):
        with self.assertRaises(ValueError) as ctx:
            output_compress.compress_command_output(
                "rm -rf build/", "some output"
            )
        self.assertIn("أعد التشغيل خامًا", str(ctx.exception))

    def test_allowed_command_compresses(self):
        result = output_compress.compress_command_output(
            "python3 -m unittest discover -s tests", UNITTEST_OK
        )
        self.assertEqual(result["kind"], "unittest")
        self.assertEqual(result["counts"]["tests_run"], 5822)


class TestRawGuarantee(unittest.TestCase):
    def test_needs_raw_for_dropped_detail(self):
        result = output_compress.compress_output(UNITTEST_OK)
        # عدد الناجحين محفوظ في العدّادات فلا يحتاج خامًا.
        self.assertFalse(output_compress.needs_raw(result, "5822"))
        # تفصيل محذوف (سطر تقدم) يحتاج خامًا.
        self.assertTrue(output_compress.needs_raw(result, "...."))

    def test_needs_raw_for_dropped_file_path(self):
        result = output_compress.compress_output(FILE_LIST, kind="file_list")
        self.assertTrue(
            output_compress.needs_raw(result, "README.md")
        )
        self.assertFalse(
            output_compress.needs_raw(result, "test_arabic_text.py")
        )

    def test_request_raw_marks_result(self):
        result = output_compress.compress_output(UNITTEST_OK)
        raw = output_compress.request_raw(result, "عدد الناجحين بدقة")
        self.assertTrue(raw["raw_needed"])
        self.assertIn("أعد التشغيل خامًا", raw["summary"])
        self.assertIn("عدد الناجحين بدقة", raw["summary"])
        # الأصل لم يُمسّ.
        self.assertFalse(result["raw_needed"])

    def test_needs_raw_empty_detail_is_false(self):
        result = output_compress.compress_output(UNITTEST_OK)
        self.assertFalse(output_compress.needs_raw(result, ""))
        self.assertFalse(output_compress.needs_raw(result, None))


if __name__ == "__main__":
    unittest.main()
