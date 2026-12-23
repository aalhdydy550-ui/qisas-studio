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


class TestDropRoute(unittest.TestCase):
    """موجّه «اسحب أي ملف» (JellyKit، 23 ديسمبر 2026)."""

    def test_each_type_one_tool_one_task_local(self):
        from lib.capabilities import drop_route
        cases = {"صورة.PNG": "grade", "clip.mp4":
                 "compress-output", "صوت.wav": "whisper-ass",
                 "قصة.txt": "script-check", "sub.srt": "srt-ass"}
        for name, command in cases.items():
            result = drop_route(name)
            self.assertTrue(result["ok"], name)
            self.assertEqual(result["command"], command)
            self.assertTrue(result["task"])
            self.assertIs(result["local"], True)

    def test_unknown_extension_rejected_no_external(self):
        from lib.capabilities import drop_route
        for name in ("book.pdf", "archive.zip", "noext", "", None):
            result = drop_route(name)
            self.assertFalse(result["ok"], name)
            self.assertIsNone(result["command"])

    def test_spoofed_content_rejected(self):
        from lib.capabilities import drop_route
        self.assertFalse(drop_route(
            "photo.png", header=b"MZ\x90\x00")["ok"])
        self.assertTrue(drop_route(
            "photo.png", header=b"\x89PNG\r\n\x1a\nrest")["ok"])


class TestCapabilityIndex(unittest.TestCase):
    """فهرس مقروء آليًا متزامن مع الأوامر الفعلية."""

    def test_index_built_from_schema_and_in_sync(self):
        from lib.capabilities import (build_capability_index,
                                      check_index_sync)
        schema = build_mock_schema(REFERENCED_COMMANDS)
        index = build_capability_index(schema)
        self.assertTrue(index["ok"], index)
        self.assertEqual(
            {e["command"] for e in index["entries"]},
            set(REFERENCED_COMMANDS))
        self.assertTrue(check_index_sync(index, schema)["ok"])
        grade = [e for e in index["entries"]
                 if e["command"] == "grade"][0]
        self.assertIn("lut-grading", grade["capabilities"])

    def test_drift_fails_missing_extra_duplicate(self):
        from lib.capabilities import (build_capability_index,
                                      check_index_sync)
        schema = build_mock_schema(REFERENCED_COMMANDS)
        index = build_capability_index(schema)
        index["entries"] = index["entries"][:-1]
        result = check_index_sync(index, schema)
        self.assertFalse(result["ok"])
        self.assertTrue(result["missing"])
        index = build_capability_index(schema)
        index["entries"].append(dict(index["entries"][0]))
        result = check_index_sync(index, schema)
        self.assertFalse(result["ok"])
        self.assertTrue(result["duplicates"])
        index = build_capability_index(schema)
        index["entries"][0]["command"] = "ghost-command"
        result = check_index_sync(index, schema)
        self.assertFalse(result["ok"])
        self.assertEqual(result["extra"], ["ghost-command"])

    def test_invalid_schema_fails_closed(self):
        from lib.capabilities import (build_capability_index,
                                      check_index_sync)
        self.assertFalse(build_capability_index(None)["ok"])
        self.assertFalse(build_capability_index(
            {"commands": [{"name": "x"}, {"name": "x"}]})["ok"])
        self.assertFalse(check_index_sync(None, None)["ok"])


class TestSaveBenefitGate(unittest.TestCase):
    """لا حفظ بلا منفعة مسماة."""

    def test_save_with_named_benefit_passes(self):
        from lib.capabilities import save_benefit_gate
        result = save_benefit_gate(
            ["احفظ القصة دي", "يرجع لها لما ابنك يخاف من الظلمة"])
        self.assertTrue(result["ok"], result)
        self.assertIn("يخاف", result["benefit"])
        self.assertTrue(save_benefit_gate(
            ["احفظ الفيديو"],
            benefit="لما تحتاج قصة قبل النوم لأولادك")["ok"])

    def test_generic_save_rejected(self):
        from lib.capabilities import save_benefit_gate
        for lines in (["احفظ الفيديو"], ["احفظ لأنه سينفعك"],
                      ["حطها في المفضلة"]):
            self.assertFalse(save_benefit_gate(lines)["ok"], lines)
        self.assertFalse(save_benefit_gate(
            ["احفظ الفيديو"], benefit="سينفعك")["ok"])

    def test_no_save_line_is_not_failure(self):
        from lib.capabilities import save_benefit_gate
        result = save_benefit_gate(["سؤال مفتوح عن القصة؟"])
        self.assertTrue(result["ok"])
        self.assertFalse(result["save"])


if __name__ == "__main__":
    unittest.main()
