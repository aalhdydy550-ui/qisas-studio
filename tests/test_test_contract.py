#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عقد الاختبار المكشوف للوكيل (lib.test_contract) — المرحلة 6،
جولة CLI-Anything.

بلا شبكة وبلا استيراد ``studio.py``: مخطط وهمي يبنيه الاختبار
نفسه؛ و``check_eval_set`` يحمّل الملف الحقيقي
``lib/eval_set.json``؛ و``check_doctor`` يُحاكى (mock) لنجاح
وفشل وانتهاء مهلة — لا تشغيل حقيقي لـ``studio.py doctor``
داخل هذه الاختبارات.
"""
import copy
import os
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import test_contract
from lib.test_contract import (
    CORE_COMMANDS,
    META_COMMANDS,
    check_doctor,
    check_eval_set,
    check_schema,
    check_skill_drift,
    run_contract_checks,
)

EXPECTED_EXIT_CODES = {
    "ok": 0,
    "failure": 1,
    "bad_cli": 2,
    "needs_human": 3,
    "login_timeout": 4,
    "forbidden": 5,
    "busy": 6,
    "not_found": 7,
    "data_error": 8,
    "interrupted": 130,
}


def build_mock_schema(commands=None, exit_codes=None):
    """مخطط وهمي: الأوامر الأساسية + الميتا ورموز الخروج العشرة."""
    if commands is None:
        commands = list(CORE_COMMANDS) + list(META_COMMANDS)
    if exit_codes is None:
        exit_codes = dict(EXPECTED_EXIT_CODES)
    return {
        "version": "0.1.63",
        "rootArgs": [],
        "commands": [{"name": name, "help": "", "args": [],
                      "subcommands": []} for name in commands],
        "exitCodes": exit_codes,
    }


def build_full_skill_text(schema):
    """نص SKILL.md وهمي يوثّق كل أمر في المخطط + ترويسة نسخته.

    الترويسة جزء من العقد منذ مسح جودة 2026-12-14:
    drift_report يقارنها بـschema["version"].
    """
    header = ("> نسخة الاستوديو: v%s — أوامر حقيقية فقط من "
              "`studio.py`." % schema["version"])
    lines = ["python3 studio.py %s" % entry["name"]
             for entry in schema["commands"]]
    return header + "\n" + "\n".join(
        "`%s`" % line for line in lines)


class TestCheckSchema(unittest.TestCase):
    def test_full_schema_is_ok(self):
        result = check_schema(build_mock_schema())
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing_commands"], [])
        self.assertEqual(result["missing_exit_codes"], [])
        self.assertEqual(result["wrong_exit_codes"], [])
        self.assertTrue(result["detail"].strip())

    def test_missing_core_command_is_detected(self):
        commands = [c for c in CORE_COMMANDS if c != "run"]
        commands += list(META_COMMANDS)
        result = check_schema(build_mock_schema(commands))
        self.assertFalse(result["ok"])
        self.assertIn("run", result["missing_commands"])
        self.assertNotIn("produce", result["missing_commands"])

    def test_missing_meta_command_is_detected(self):
        commands = list(CORE_COMMANDS) + [c for c in META_COMMANDS
                                          if c != "skillgen"]
        result = check_schema(build_mock_schema(commands))
        self.assertFalse(result["ok"])
        self.assertIn("skillgen", result["missing_commands"])

    def test_missing_exit_code_is_detected(self):
        codes = dict(EXPECTED_EXIT_CODES)
        del codes["interrupted"]
        result = check_schema(build_mock_schema(exit_codes=codes))
        self.assertFalse(result["ok"])
        self.assertIn("interrupted", result["missing_exit_codes"])
        self.assertEqual(result["missing_commands"], [])

    def test_wrong_exit_code_value_is_detected(self):
        codes = dict(EXPECTED_EXIT_CODES)
        codes["ok"] = 99
        result = check_schema(build_mock_schema(exit_codes=codes))
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing_exit_codes"], [])
        self.assertEqual([w["name"] for w in result["wrong_exit_codes"]],
                         ["ok"])
        self.assertEqual(result["wrong_exit_codes"][0]["expected"], 0)
        self.assertEqual(result["wrong_exit_codes"][0]["actual"], 99)

    def test_non_dict_schema_is_not_ok_without_exception(self):
        for bad in (None, "schema", [1, 2]):
            result = check_schema(bad)
            self.assertFalse(result["ok"])
            self.assertEqual(result["missing_commands"],
                             list(CORE_COMMANDS) + list(META_COMMANDS))
            self.assertEqual(result["missing_exit_codes"],
                             sorted(EXPECTED_EXIT_CODES))


class TestCheckEvalSet(unittest.TestCase):
    def test_real_eval_set_loads(self):
        result = check_eval_set()
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["videos"], 5)
        self.assertTrue(result["sample_diffs"])
        self.assertTrue(all(not d["changed"]
                            for d in result["sample_diffs"]),
                        result["sample_diffs"])
        self.assertTrue(result["detail"].strip())

    def test_missing_file_is_not_ok_without_exception(self):
        result = check_eval_set(path="/tmp/no-such-eval-set.json")
        self.assertFalse(result["ok"])
        self.assertEqual(result["videos"], 0)
        self.assertEqual(result["sample_diffs"], [])


class TestCheckSkillDrift(unittest.TestCase):
    def test_fully_documented_schema_is_ok(self):
        schema = build_mock_schema()
        result = check_skill_drift(schema, build_full_skill_text(schema))
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["extra"], [])

    def test_undocumented_command_is_detected(self):
        schema = build_mock_schema()
        text = build_full_skill_text(schema).replace(
            "`python3 studio.py run`", "")
        result = check_skill_drift(schema, text)
        self.assertFalse(result["ok"])
        self.assertIn("run", result["missing"])

    def test_documented_unknown_command_is_extra(self):
        schema = build_mock_schema()
        text = (build_full_skill_text(schema)
                + "\n`python3 studio.py nope`\n")
        result = check_skill_drift(schema, text)
        self.assertFalse(result["ok"])
        self.assertIn("nope", result["extra"])


class TestCheckDoctor(unittest.TestCase):
    def _mock_run(self, returncode=0, stdout="doctor OK\n", stderr=""):
        proc = mock.Mock()
        proc.returncode = returncode
        proc.stdout = stdout
        proc.stderr = stderr
        return proc

    @mock.patch("lib.test_contract.subprocess.run")
    def test_success(self, mock_run):
        mock_run.return_value = self._mock_run(returncode=0)
        result = check_doctor(timeout=30)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["returncode"], 0)
        self.assertFalse(result["timed_out"])
        self.assertIn("doctor", result["stdout"])
        args, kwargs = mock_run.call_args
        self.assertEqual(args[0][-2:], ["studio.py", "doctor"])
        self.assertEqual(kwargs["timeout"], 30)

    @mock.patch("lib.test_contract.subprocess.run")
    def test_failure_returncode(self, mock_run):
        mock_run.return_value = self._mock_run(returncode=1,
                                               stdout="", stderr="FAIL\n")
        result = check_doctor()
        self.assertFalse(result["ok"])
        self.assertEqual(result["returncode"], 1)
        self.assertFalse(result["timed_out"])
        self.assertEqual(result["stderr"], "FAIL\n")

    @mock.patch("lib.test_contract.subprocess.run")
    def test_timeout(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            ["python3", "studio.py", "doctor"], timeout=5)
        result = check_doctor(timeout=5)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["returncode"])
        self.assertTrue(result["timed_out"])


class TestRunContractChecks(unittest.TestCase):
    def test_all_ok_with_mocked_doctor(self):
        schema = build_mock_schema()
        text = build_full_skill_text(schema)
        with mock.patch.object(
                test_contract, "check_doctor",
                return_value={"ok": True, "returncode": 0, "stdout": "",
                              "stderr": "", "timed_out": False,
                              "detail": "doctor ناجح (رمز 0)"}):
            result = run_contract_checks(schema, text)
        self.assertTrue(result["ok"], result)
        self.assertEqual(sorted(result["checks"]),
                         ["doctor", "eval_set", "schema", "skill_drift"])
        self.assertTrue(all(c["ok"]
                            for c in result["checks"].values()))

    def test_skill_drift_failure_makes_overall_not_ok(self):
        schema = build_mock_schema()
        with mock.patch.object(
                test_contract, "check_doctor",
                return_value={"ok": True, "returncode": 0, "stdout": "",
                              "stderr": "", "timed_out": False,
                              "detail": "doctor ناجح (رمز 0)"}):
            result = run_contract_checks(schema, "نص بلا أوامر")
        self.assertFalse(result["ok"])
        self.assertFalse(result["checks"]["skill_drift"]["ok"])
        self.assertTrue(result["checks"]["schema"]["ok"])
        self.assertTrue(result["checks"]["eval_set"]["ok"])
        self.assertTrue(result["checks"]["doctor"]["ok"])

    def test_doctor_failure_makes_overall_not_ok(self):
        schema = build_mock_schema()
        text = build_full_skill_text(schema)
        with mock.patch.object(
                test_contract, "check_doctor",
                return_value={"ok": False, "returncode": 1, "stdout": "",
                              "stderr": "", "timed_out": False,
                              "detail": "doctor فشل (رمز 1)"}):
            result = run_contract_checks(schema, text)
        self.assertFalse(result["ok"])
        self.assertFalse(result["checks"]["doctor"]["ok"])
        self.assertTrue(result["checks"]["schema"]["ok"])


if __name__ == "__main__":
    unittest.main()
