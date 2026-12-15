#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مجموعات الأوامر الاسمية (lib.command_groups) — المرحلة 6،
جولة CLI-Anything.

بلا شبكة وبلا استيراد ``studio.py``: مخطط وهمي يبنيه الاختبار
نفسه (قاموس ``export_schema``) يحوي كل أوامر المجموعات
الأربع + أوامر الميتا، ونسخ منه بحذف أوامر عمدًا لفحص
الاكتشاف عبر المخطط.
"""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import command_groups
from lib.command_groups import (
    GROUPS,
    commands_in_group,
    group_of,
    list_groups,
)

# كل الأوامر العليا في المخطط الوهمي الكامل: أوامر المجموعات
# + أوامر الميتا + بضعة أوامر خارج أي مجموعة.
MOCK_COMMANDS = sorted(
    {cmd for members in GROUPS.values() for cmd in members}
    | {"schema", "registry", "publish-meta", "templates", "skillgen",
       "doctor", "help-ar", "ask", "status"})


def build_mock_schema(names=None):
    """مخطط وهمي: قائمة أوامر عليا ورقية بأسماء معطاة."""
    if names is None:
        names = MOCK_COMMANDS
    return {
        "version": "0.1.63",
        "rootArgs": [],
        "commands": [{"name": name, "help": "", "args": [],
                      "subcommands": []} for name in names],
        "exitCodes": {"ok": 0, "failure": 1, "bad_cli": 2,
                      "needs_human": 3, "login_timeout": 4,
                      "forbidden": 5, "busy": 6, "not_found": 7,
                      "data_error": 8, "interrupted": 130},
    }


class TestGroupsDefinition(unittest.TestCase):
    def test_eight_groups_covering_all_182(self):
        self.assertEqual(sorted(GROUPS),
                         ["ai", "audio", "growth", "meta", "publish",
                          "reliability", "team", "video"])
        flat = [c for members in GROUPS.values() for c in members]
        self.assertEqual(len(flat), 200)

    def test_video_group_starts_with_core_commands(self):
        self.assertEqual(GROUPS["video"][:10],
                         ["run", "produce", "assemble", "publish",
                          "script", "check", "queue", "run-queue",
                          "batch", "daily"])

    def test_groups_are_disjoint(self):
        seen = set()
        for group, members in GROUPS.items():
            for cmd in members:
                self.assertNotIn(cmd, seen,
                                 "الأمر %s في مجموعتين" % cmd)
                seen.add(cmd)

    def test_no_group_is_empty_and_no_duplicates(self):
        for group, members in GROUPS.items():
            self.assertTrue(members, "المجموعة %s فارغة" % group)
            self.assertEqual(len(members), len(set(members)),
                             "تكرار في %s" % group)

    def test_growth_reliability_team_are_nonempty(self):
        for group in ("growth", "reliability", "team"):
            self.assertGreater(len(GROUPS[group]), 5, group)


class TestListGroups(unittest.TestCase):
    def test_full_schema_covers_every_group_command(self):
        groups = list_groups(build_mock_schema())
        for group, members in GROUPS.items():
            self.assertEqual(groups[group], members, group)

    def test_missing_commands_are_filtered_out(self):
        names = [n for n in MOCK_COMMANDS
                 if n not in ("daily", "batch", "doctor")]
        groups = list_groups(build_mock_schema(names))
        self.assertNotIn("daily", groups["video"])
        self.assertNotIn("batch", groups["video"])
        self.assertNotIn("doctor", groups["reliability"])
        self.assertIn("run", groups["video"])
        self.assertIn("team", groups)  # المجموعة تظهر ولو فارغة جزئيًا

    def test_group_with_no_commands_in_schema_is_empty(self):
        names = [n for n in MOCK_COMMANDS
                 if n not in GROUPS["team"]]
        groups = list_groups(build_mock_schema(names))
        self.assertEqual(groups["team"], [])
        self.assertEqual(groups["video"], GROUPS["video"])

    def test_results_are_copies(self):
        groups = list_groups(build_mock_schema())
        groups["video"].append("معدَّل")
        self.assertNotIn("معدَّل", GROUPS["video"])
        self.assertNotIn("معدَّل",
                         list_groups(build_mock_schema())["video"])

    def test_non_dict_schema_raises(self):
        for bad in (None, "schema", [1, 2]):
            with self.assertRaises(TypeError):
                list_groups(bad)


class TestGroupOf(unittest.TestCase):
    def setUp(self):
        self.schema = build_mock_schema()

    def test_core_commands_map_to_video(self):
        for cmd in GROUPS["video"]:
            self.assertEqual(group_of(cmd, self.schema), "video", cmd)

    def test_other_groups(self):
        self.assertEqual(group_of("seo-check", self.schema), "growth")
        self.assertEqual(group_of("doctor", self.schema), "reliability")
        self.assertEqual(group_of("team", self.schema), "team")
        self.assertEqual(group_of("usage", self.schema), "reliability")
        self.assertEqual(group_of("approval", self.schema), "team")

    def test_meta_commands_map_to_meta(self):
        self.assertEqual(group_of("help-ar", self.schema), "meta")
        self.assertEqual(group_of("schema", self.schema), "meta")
        self.assertIsNone(group_of("ask", self.schema))

    def test_unknown_command_is_none(self):
        self.assertIsNone(group_of("nope", self.schema))
        self.assertIsNone(group_of("", self.schema))
        self.assertIsNone(group_of("   ", self.schema))
        self.assertIsNone(group_of(None, self.schema))
        self.assertIsNone(group_of(123, self.schema))

    def test_full_path_uses_first_word(self):
        self.assertEqual(group_of("queue add", self.schema), "video")
        self.assertEqual(group_of("usage caps show", self.schema),
                         "reliability")
        self.assertEqual(group_of("team apply", self.schema), "team")

    def test_command_absent_from_schema_is_none(self):
        schema = build_mock_schema([n for n in MOCK_COMMANDS
                                    if n != "run"])
        self.assertIsNone(group_of("run", schema))
        self.assertEqual(group_of("produce", schema), "video")


class TestCommandsInGroup(unittest.TestCase):
    def setUp(self):
        self.schema = build_mock_schema()

    def test_video_group_commands(self):
        self.assertEqual(commands_in_group("video", self.schema),
                         GROUPS["video"])

    def test_filtered_by_schema(self):
        names = [n for n in MOCK_COMMANDS if n != "seo-check"]
        schema = build_mock_schema(names)
        self.assertNotIn("seo-check",
                         commands_in_group("growth", schema))
        self.assertIn("title-lint",
                      commands_in_group("growth", schema))

    def test_unknown_group_returns_empty(self):
        self.assertEqual(commands_in_group("nope", self.schema), [])
        self.assertEqual(commands_in_group("", self.schema), [])
        self.assertEqual(commands_in_group(None, self.schema), [])
        self.assertEqual(commands_in_group(123, self.schema), [])

    def test_result_is_a_copy(self):
        result = commands_in_group("video", self.schema)
        result.append("معدَّل")
        self.assertNotIn("معدَّل", GROUPS["video"])


class TestExperimentalHiddenByDefaultView(unittest.TestCase):
    """إخفاء التجريبية من عرض المساعدة الافتراضي (2026-12-14):
    التغطية الكاملة تبقى افتراضيًا في دوال المجموعات،
    وinclude_experimental=False يخفي الستة وحدهم."""

    def setUp(self):
        self.schema = build_mock_schema()

    def test_full_coverage_unchanged_by_default(self):
        groups = list_groups(self.schema)
        flat = [c for members in groups.values() for c in members]
        self.assertEqual(len(flat), 200)
        self.assertEqual(len(flat), len(set(flat)))
        for cmd in command_groups.EXPERIMENTAL:
            self.assertIn(cmd, flat)

    def test_hidden_view_excludes_only_experimental(self):
        groups = list_groups(self.schema,
                             include_experimental=False)
        flat = [c for members in groups.values() for c in members]
        self.assertEqual(len(flat), 200 - 6)
        for cmd in command_groups.EXPERIMENTAL:
            self.assertNotIn(cmd, flat)
        # لا أمر آخر نقص: الفرق هو الستة بالضبط.
        full = {c for members in list_groups(self.schema).values()
                for c in members}
        self.assertEqual(full - set(flat),
                         set(command_groups.EXPERIMENTAL))

    def test_detailed_and_commands_in_group_hidden_view(self):
        detailed = command_groups.list_groups_detailed(
            self.schema, include_experimental=False)
        names = [e["name"] for members in detailed.values()
                 for e in members]
        for cmd in command_groups.EXPERIMENTAL:
            self.assertNotIn(cmd, names)
        ai = commands_in_group("ai", self.schema,
                               include_experimental=False)
        self.assertNotIn("agent-ui", ai)
        self.assertIn("local-ai", ai)
        # ومع الشمول تظهر معلَّمة كما قبل.
        ai_full = commands_in_group("ai", self.schema)
        self.assertIn("agent-ui", ai_full)


if __name__ == "__main__":
    unittest.main()
