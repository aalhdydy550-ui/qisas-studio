#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات ملف القدرات الآلي (lib.capabilities) — المرحلة 6،
جولة CLI-Anything.

بلا شبكة وبلا استيراد ``studio.py``: ملف
``lib/capabilities.json`` الحقيقي يُقرأ مباشرة، ومخطط وهمي
يبنيه الاختبار نفسه لفحص ``check_commands``.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import capabilities
from lib.capabilities import (
    check_commands,
    get_capability,
    list_capabilities,
)

# كل نقطة في قسم «الحدود» في README-AR.md (11 نقطة) —
# إدخال واحد لكل نقطة، لا أكثر ولا أقل.
EXPECTED_IDS = [
    "concat-no-generation",
    "omniroute-free-path",
    "export-slow-no-gpu",
    "backend-headless",
    "backend-mlt",
    "backend-openreel",
    "lut-grading",
    "limited-device",
    "analyze-ref-private-only",
    "audio-piper-only",
    "synced-captions",
]

# الأوامر التي تشير إليها القدرات — كلها أوامر عليا حقيقية
# في studio.py.
REFERENCED_COMMANDS = ["assemble", "script", "grade", "analyze-ref",
                       "run", "whisper-ass"]


def build_mock_schema(names):
    """مخطط وهمي بأسماء أوامر عليا معطاة."""
    return {
        "version": "0.1.63",
        "rootArgs": [],
        "commands": [{"name": name, "help": "", "args": [],
                      "subcommands": []} for name in names],
        "exitCodes": {},
    }


class TestCapabilitiesFile(unittest.TestCase):
    def test_file_is_valid_json_with_eleven_entries(self):
        path = os.path.join(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))),
            "lib", "capabilities.json")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(len(data["capabilities"]), 11)
        self.assertEqual([e["id"] for e in data["capabilities"]],
                         EXPECTED_IDS)

    def test_every_limits_point_is_covered(self):
        ids = {e["id"] for e in list_capabilities()}
        self.assertEqual(ids, set(EXPECTED_IDS))

    def test_ids_are_unique(self):
        ids = [e["id"] for e in list_capabilities()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_entry_has_exactly_the_required_fields(self):
        for entry in list_capabilities():
            self.assertEqual(set(entry),
                             {"id", "description", "status", "command"},
                             entry["id"])
            self.assertTrue(entry["id"].strip())
            self.assertTrue(entry["description"].strip())
            self.assertIn(entry["status"],
                          ("supported", "partial", "not-supported"),
                          entry["id"])
            self.assertTrue(entry["command"] is None or
                            (isinstance(entry["command"], str) and
                             entry["command"].strip()),
                            entry["id"])

    def test_statuses_match_the_limits_section(self):
        by_id = {e["id"]: e for e in list_capabilities()}
        self.assertEqual(by_id["concat-no-generation"]["status"],
                         "not-supported")
        self.assertEqual(by_id["backend-mlt"]["status"], "supported")
        self.assertEqual(by_id["backend-headless"]["status"], "supported")
        self.assertEqual(by_id["lut-grading"]["status"], "supported")
        self.assertEqual(by_id["analyze-ref-private-only"]["status"],
                         "supported")
        self.assertEqual(by_id["omniroute-free-path"]["status"], "partial")
        self.assertEqual(by_id["limited-device"]["status"], "partial")
        self.assertEqual(by_id["limited-device"]["command"], None)

    def test_commands_point_at_real_cli_commands(self):
        by_id = {e["id"]: e for e in list_capabilities()}
        self.assertEqual(by_id["backend-mlt"]["command"], "assemble")
        self.assertEqual(by_id["omniroute-free-path"]["command"], "script")
        self.assertEqual(by_id["lut-grading"]["command"], "grade")
        self.assertEqual(by_id["analyze-ref-private-only"]["command"],
                         "analyze-ref")
        self.assertEqual(by_id["audio-piper-only"]["command"], "run")
        self.assertEqual(by_id["synced-captions"]["command"],
                         "whisper-ass")


class TestListAndGet(unittest.TestCase):
    def test_list_returns_all_entries(self):
        entries = list_capabilities()
        self.assertEqual(len(entries), 11)
        self.assertEqual([e["id"] for e in entries], EXPECTED_IDS)

    def test_list_returns_copies(self):
        entries = list_capabilities()
        entries[0]["description"] = "معدَّل"
        again = list_capabilities()
        self.assertNotEqual(again[0]["description"], "معدَّل")

    def test_get_known_capability(self):
        entry = get_capability("backend-mlt")
        self.assertIsNotNone(entry)
        self.assertEqual(entry["id"], "backend-mlt")
        self.assertEqual(entry["command"], "assemble")
        self.assertEqual(entry["status"], "supported")
        entry["status"] = "معدَّل"
        self.assertEqual(get_capability("backend-mlt")["status"],
                         "supported")

    def test_unknown_id_returns_none(self):
        self.assertIsNone(get_capability("nope"))
        self.assertIsNone(get_capability(""))
        self.assertIsNone(get_capability("   "))
        self.assertIsNone(get_capability(None))
        self.assertIsNone(get_capability(123))


class TestCheckCommands(unittest.TestCase):
    def test_all_referenced_commands_present_is_ok(self):
        schema = build_mock_schema(REFERENCED_COMMANDS + ["run", "check"])
        result = check_commands(schema)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing"], [])

    def test_missing_command_is_detected(self):
        names = [c for c in REFERENCED_COMMANDS if c != "grade"]
        result = check_commands(build_mock_schema(names))
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing"],
                         [{"id": "lut-grading", "command": "grade"}])

    def test_null_command_is_skipped(self):
        # limited-device بلا أمر — مخطط بلا أي أوامر لا يشتكي منها.
        result = check_commands(build_mock_schema(["assemble"]))
        missing_ids = {m["id"] for m in result["missing"]}
        self.assertNotIn("limited-device", missing_ids)
        self.assertIn("omniroute-free-path", missing_ids)

    def test_non_dict_schema_is_not_ok_without_exception(self):
        result = check_commands(None)
        self.assertFalse(result["ok"])
        self.assertEqual(
            {m["command"] for m in result["missing"]},
            set(REFERENCED_COMMANDS))


if __name__ == "__main__":
    unittest.main()
