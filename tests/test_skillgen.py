#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مولّد مرجع أوامر SKILL.md (جولة CLI-Anything، المرحلة 3).

بلا شبكة وبلا استيراد ``studio.py``: مخطط وهمي من
``lib.command_schema.export_schema`` على محلل وهمي يحاكي بنية
المحلل الحقيقي (أوامر ورقية، وأوامر مجمّعة متداخلة مرتين مثل
``usage caps show``)، وقائمة COMMANDS وهمية جزئية — بعض
الأوامر فيها وبعضها غائب عمدًا.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import skillgen
from lib import test_contract
from lib.command_schema import export_schema
from lib.skillgen import (
    NEEDS_ARABIC_REVIEW,
    check_routed_ids,
    drift_report,
    render_command_entries,
    render_skill_commands_section,
    render_version_header,
)

VERSION = "0.1.63"

# أوامر بلا إدخال عربي عمدًا: queue وusage وusage caps (مجمّعة).
MOCK_COMMANDS = [
    ("doctor", "فحص بيئة studio كاملة",
     "python3 studio.py doctor"),
    ("run", "خط الإنتاج الكامل: قصة ← فيديو عمودي جاهز للنشر",
     "python3 studio.py run --story anza --out out.mp4"),
    ("queue add", "إضافة قصة جديدة إلى ملف الطابور بسطر واحد",
     "python3 studio.py queue add --title \"قصة جديدة\" --text-file story.txt"),
    ("queue validate", "تحقق بنية الطابور (قراءة فقط)",
     "python3 studio.py queue validate"),
    ("usage caps show", "اعرض حدود الاستخدام",
     "python3 studio.py usage caps show"),
    # صيغة بلا إدخال بالأمر المجرد: توصف الأمر schedule نفسه.
    ("schedule --watch", "مراقبة منشور مجدول ونشر أول تعليق عليه فور نشره",
     "python3 studio.py schedule --watch --post-id 1 --story anza --execute"),
]

# كل مسارات المخطط الوهمي — بما فيها المجمّعة نفسها.
EXPECTED_PATHS = [
    "doctor", "run", "queue", "queue add", "queue validate",
    "usage", "usage caps", "usage caps show", "schedule",
]

FULL_SKILL_TEXT = """\
> نسخة الاستوديو: v0.1.63 — أوامر حقيقية فقط من `studio.py`.

```bash
python3 studio.py doctor
python3 studio.py run --story anza --out out.mp4
python3 studio.py queue add --title "قصة" --text-file story.txt
python3 studio.py queue validate
python3 studio.py usage caps show
python3 studio.py schedule --watch --post-id 1 --story anza --execute
```

والأوامر الكاملة: `queue` و`usage` و`usage caps`.
"""


def build_mock_parser():
    """محلل وهمي يحاكي بنية محلل studio.py في main()."""
    ap = argparse.ArgumentParser(prog="studio")
    ap.add_argument("--json", action="store_true",
                    help="اطبع نتيجة الأمر JSON واحدًا")
    ap.add_argument("--quiet", action="store_true",
                    help="أسقط سطور التقدّم")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="Check the studio environment")
    p = sub.add_parser("run", help="Run the full production pipeline")
    p.add_argument("--demo", action="store_true", help="Demo mode")

    q = sub.add_parser("queue", help="Manage the story queue")
    qsub = q.add_subparsers(dest="queue_cmd")
    qsub.add_parser("add", help="Add a story to the queue")
    qsub.add_parser("validate", help="Validate the queue structure")

    u = sub.add_parser("usage", help="Usage limits and spending caps")
    usub = u.add_subparsers(dest="usage_cmd")
    caps = usub.add_parser("caps", help="Spending caps")
    csub = caps.add_subparsers(dest="caps_cmd")
    csub.add_parser("show", help="Show the current caps")

    sub.add_parser("schedule", help="Schedule posts and watch them")
    return ap


def build_mock_schema():
    """مخطط وهمي من المصدّر نفسه على المحلل الوهمي."""
    return export_schema(build_mock_parser(), VERSION)


def entry_names(entries_text):
    """أسماء الإدخالات من سطورها الأولى (``- `name` — ...``)."""
    return re.findall(r"^- `([^`]+)` — ", entries_text, re.MULTILINE)


class TestVersionHeader(unittest.TestCase):
    def test_header_exact_line(self):
        self.assertEqual(
            render_version_header("0.1.63"),
            "> نسخة الاستوديو: v0.1.63 — أوامر حقيقية فقط من `studio.py`.")

    def test_header_accepts_v_prefix_without_doubling(self):
        self.assertEqual(render_version_header("v0.1.63"),
                         render_version_header("0.1.63"))

    def test_header_contains_passed_version(self):
        self.assertIn("9.9.9", render_version_header("9.9.9"))

    def test_header_rejects_empty_version(self):
        with self.assertRaises(ValueError):
            render_version_header("  ")


class TestCommandEntries(unittest.TestCase):
    def setUp(self):
        self.schema = build_mock_schema()
        self.entries = render_command_entries(self.schema, MOCK_COMMANDS)

    def test_every_schema_command_has_exactly_one_entry(self):
        names = entry_names(self.entries)
        self.assertEqual(sorted(names), sorted(EXPECTED_PATHS))
        self.assertEqual(len(names), len(set(names)))

    def test_no_entry_for_command_outside_schema(self):
        names = entry_names(self.entries)
        for name in names:
            self.assertIn(name, EXPECTED_PATHS)

    def test_entries_follow_schema_order(self):
        self.assertEqual(entry_names(self.entries), EXPECTED_PATHS)

    def test_nested_paths_use_full_path(self):
        self.assertIn("- `usage caps show` — ", self.entries)
        self.assertIn("- `usage caps` — ", self.entries)
        self.assertIn("- `queue add` — ", self.entries)

    def test_entries_use_commands_help_description_and_example(self):
        self.assertIn("فحص بيئة studio كاملة", self.entries)
        self.assertIn("`python3 studio.py doctor`", self.entries)
        self.assertIn("إضافة قصة جديدة إلى ملف الطابور بسطر واحد",
                      self.entries)
        self.assertIn("`python3 studio.py queue add --title \"قصة جديدة\" "
                      "--text-file story.txt`", self.entries)

    def test_variant_entry_describes_bare_command(self):
        # «schedule --watch» في COMMANDS توصف الأمر schedule نفسه.
        self.assertIn("مراقبة منشور مجدول ونشر أول تعليق عليه فور نشره",
                      self.entries)
        self.assertIn("`python3 studio.py schedule --watch --post-id 1 "
                      "--story anza --execute`", self.entries)
        schedule_block = self.entries.split("- `schedule` — ")[1]
        schedule_block = schedule_block.split("\n- `")[0]
        self.assertNotIn(NEEDS_ARABIC_REVIEW, schedule_block)

    def test_missing_command_gets_generated_entry_from_schema_help(self):
        # queue وusage وusage caps غائبة عن COMMANDS: وصفها من
        # نص help في المخطط مع علامة المراجعة العربية — ولا
        # وصف عربي مخترع.
        for path, schema_help in [
                ("queue", "Manage the story queue"),
                ("usage", "Usage limits and spending caps"),
                ("usage caps", "Spending caps")]:
            block = self.entries.split("- `%s` — " % path)[1]
            block = block.split("\n- `")[0]
            self.assertIn(schema_help, block)
            self.assertIn(NEEDS_ARABIC_REVIEW, block)
            self.assertIn("`python3 studio.py %s`" % path, block)

    def test_subcommand_entry_does_not_describe_group_command(self):
        # إدخال «queue add» لا يوصف الأمر المجمّع «queue».
        queue_block = self.entries.split("- `queue` — ")[1]
        queue_block = queue_block.split("\n- `")[0]
        self.assertNotIn("إضافة قصة جديدة", queue_block)

    def test_commands_help_as_dict(self):
        entries = render_command_entries(
            self.schema,
            {"doctor": ("فحص البيئة", "python3 studio.py doctor")})
        self.assertIn("فحص البيئة", entries)
        self.assertIn(NEEDS_ARABIC_REVIEW, entries)  # باقي الأوامر مولّدة

    def test_no_commands_help_means_all_generated(self):
        entries = render_command_entries(self.schema, None)
        self.assertEqual(len(entry_names(entries)), len(EXPECTED_PATHS))
        self.assertEqual(entries.count(NEEDS_ARABIC_REVIEW),
                         len(EXPECTED_PATHS))

    def test_empty_schema_has_no_entries(self):
        self.assertEqual(
            render_command_entries({"commands": []}, MOCK_COMMANDS), "")

    def test_schema_must_be_dict(self):
        with self.assertRaises(TypeError):
            render_command_entries(["doctor"], MOCK_COMMANDS)


class TestDriftReport(unittest.TestCase):
    def setUp(self):
        self.schema = build_mock_schema()

    def test_fully_documented_skill_is_ok(self):
        report = drift_report(self.schema, FULL_SKILL_TEXT)
        self.assertEqual(report, {"missing": [], "extra": [], "version": VERSION,
                          "documented_version": VERSION,
                          "version_ok": True, "ok": True})

    def test_missing_command_detected(self):
        text = FULL_SKILL_TEXT.replace(
            "python3 studio.py run --story anza --out out.mp4\n", "")
        report = drift_report(self.schema, text)
        self.assertEqual(report["missing"], ["run"])
        self.assertEqual(report["extra"], [])
        self.assertFalse(report["ok"])

    def test_extra_command_detected(self):
        text = FULL_SKILL_TEXT + "\npython3 studio.py frobnicate --json\n"
        report = drift_report(self.schema, text)
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["extra"], ["frobnicate"])
        self.assertFalse(report["ok"])

    def test_missing_and_extra_together(self):
        text = FULL_SKILL_TEXT.replace(
            "python3 studio.py run --story anza --out out.mp4\n", "")
        text += "\npython3 studio.py frobnicate --json\n"
        report = drift_report(self.schema, text)
        self.assertEqual(report["missing"], ["run"])
        self.assertEqual(report["extra"], ["frobnicate"])
        self.assertFalse(report["ok"])

    def test_missing_nested_command_detected(self):
        text = FULL_SKILL_TEXT.replace(
            "python3 studio.py usage caps show\n", "")
        report = drift_report(self.schema, text)
        self.assertEqual(report["missing"], ["usage caps show"])

    def test_bare_backticked_names_count_as_documented(self):
        # الأوامر المجمّعة موثقة بأسماء منفردة فقط (بلا استدعاء).
        text = FULL_SKILL_TEXT
        for invocation in [
                "python3 studio.py queue add --title \"قصة\" --text-file story.txt\n",
                "python3 studio.py queue validate\n"]:
            text = text.replace(invocation, "")
        text += "\nالأوامر المجمّعة: `queue add` و`queue validate`.\n"
        report = drift_report(self.schema, text)
        self.assertEqual(report, {"missing": [], "extra": [], "version": VERSION,
                          "documented_version": VERSION,
                          "version_ok": True, "ok": True})

    def test_non_command_backticked_words_are_ignored(self):
        # `halign` و`ask` و`cwd` أسماء في النص ليست أوامر — لا
        # تُحسب زائدة ولا تُسقط التقرير.
        text = FULL_SKILL_TEXT + "\nالحقل `cwd` والمستوى `ask` والخاصية `halign`.\n"
        report = drift_report(self.schema, text)
        self.assertEqual(report, {"missing": [], "extra": [], "version": VERSION,
                          "documented_version": VERSION,
                          "version_ok": True, "ok": True})

    def test_positional_args_do_not_change_documented_path(self):
        text = FULL_SKILL_TEXT.replace(
            "python3 studio.py queue add --title \"قصة\" --text-file story.txt\n",
            "python3 studio.py queue add story.txt\n")
        report = drift_report(self.schema, text)
        self.assertEqual(report, {"missing": [], "extra": [], "version": VERSION,
                          "documented_version": VERSION,
                          "version_ok": True, "ok": True})

    def test_stale_version_header_is_drift(self):
        # انحدار 2026-12-14: SKILL.md بترويسة v0.2.0 مقابل
        # VERSION 0.2.1 وكان skillgen --check يقول «لا انحراف»
        # لأن drift_report لم يقارن النسخة أصلًا.
        text = FULL_SKILL_TEXT.replace(
            "v" + VERSION, "v0.0.1")
        report = drift_report(self.schema, text)
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["extra"], [])
        self.assertEqual(report["documented_version"], "0.0.1")
        self.assertEqual(report["version"], VERSION)
        self.assertFalse(report["version_ok"])
        self.assertFalse(report["ok"])

    def test_missing_version_header_is_drift(self):
        text = FULL_SKILL_TEXT.replace(
            "> نسخة الاستوديو: v%s — أوامر حقيقية فقط من "
            "`studio.py`.\n" % VERSION, "")
        report = drift_report(self.schema, text)
        self.assertIsNone(report["documented_version"])
        self.assertFalse(report["version_ok"])
        self.assertFalse(report["ok"])

    def test_empty_skill_text_reports_all_missing(self):
        report = drift_report(self.schema, "")
        self.assertEqual(report["missing"], sorted(EXPECTED_PATHS))
        self.assertEqual(report["extra"], [])
        self.assertFalse(report["ok"])


class TestSkillCommandsSection(unittest.TestCase):
    def test_section_combines_header_and_entries(self):
        section = render_skill_commands_section(build_mock_schema(),
                                                MOCK_COMMANDS, VERSION)
        self.assertTrue(section.startswith(
            "> نسخة الاستوديو: v0.1.63 — أوامر حقيقية فقط من `studio.py`."))
        self.assertIn("## مرجع الأوامر", section)
        self.assertIn("- `doctor` — فحص بيئة studio كاملة", section)
        self.assertIn("- `usage caps show` — اعرض حدود الاستخدام", section)
        self.assertIn(NEEDS_ARABIC_REVIEW, section)
        self.assertTrue(section.endswith("\n"))

    def test_section_header_uses_passed_version(self):
        section = render_skill_commands_section(build_mock_schema(),
                                                MOCK_COMMANDS, "9.9.9")
        self.assertIn("v9.9.9", section)


class TestRoutedIds(unittest.TestCase):
    """اختبار انحدار 4.10: كل معرّف موجَّه يحلّ إلى مفتاح مضمّن.

    لا «كل المفاتيح موجودة» فقط، بل «كل معرّف موجَّه يحلّ» —
    فئة عطل AlphaCLI (4 من 137 معرّفًا موجَّهًا فقط كانت تحلّ)
    ونفس فئة انحراف SKILL.md الذي أصاب الاستوديو (20 أمرًا
    غائبة أُصلحت بإعادة التوليد). المعرّفات الموجَّهة هنا:
    مفاتيح COMMANDS (بما فيها الصيغية ذات الرايات) وأعضاء
    المجموعات الاسمية (يجب أن تكون أسماء عليا في المخطط).
    """

    def setUp(self):
        self.schema = build_mock_schema()

    def test_mock_commands_all_resolve(self):
        result = check_routed_ids(self.schema, MOCK_COMMANDS)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["unresolved"], [])
        self.assertEqual(result["routed"], len(MOCK_COMMANDS))
        self.assertTrue(result["detail"].strip())

    def test_variant_key_resolves_to_bare_command(self):
        # «schedule --watch» في MOCK_COMMANDS يحلّ إلى «schedule».
        result = check_routed_ids(
            self.schema,
            [("schedule --watch", "مراقبة منشور مجدول",
              "python3 studio.py schedule --watch")])
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["routed"], 1)

    def test_unresolved_command_key_is_reported_by_name(self):
        bad = list(MOCK_COMMANDS) + [
            ("frobnicate", "أمر وصفي لا وجود له",
             "python3 studio.py frobnicate")]
        result = check_routed_ids(self.schema, bad)
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["unresolved"]), 1)
        self.assertIn("frobnicate", result["unresolved"][0])
        self.assertEqual(result["routed"], len(bad))

    def test_flag_only_key_does_not_resolve(self):
        result = check_routed_ids(
            self.schema, [("--watch", "راية بلا أمر", "x")])
        self.assertFalse(result["ok"])
        self.assertIn("--watch", result["unresolved"][0])

    def test_groups_all_resolve(self):
        groups = {"video": ["run", "queue"],
                  "reliability": ["doctor"]}
        result = check_routed_ids(self.schema, MOCK_COMMANDS, groups)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["routed"],
                         len(MOCK_COMMANDS) + 3)

    def test_unresolved_group_member_is_reported_by_name(self):
        groups = {"video": ["run", "frobnicate"]}
        result = check_routed_ids(self.schema, MOCK_COMMANDS, groups)
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["unresolved"]), 1)
        self.assertIn("frobnicate", result["unresolved"][0])
        self.assertNotIn("run", result["unresolved"][0])

    def test_subcommand_name_is_not_a_top_level_key(self):
        # «add» اسم معقول ظاهريًا لكنه أمر فرعي تحت «queue»
        # فقط — ليس مفتاحًا علويًا مضمّنًا، فلا يحلّ.
        result = check_routed_ids(self.schema, MOCK_COMMANDS,
                                  {"video": ["add"]})
        self.assertFalse(result["ok"])
        self.assertIn("add", result["unresolved"][0])

    def test_nested_group_member_is_not_a_top_level_key(self):
        # «caps» مجموعة تحت «usage» — ليست أمرًا علويًا.
        result = check_routed_ids(self.schema, MOCK_COMMANDS,
                                  {"video": ["caps"]})
        self.assertFalse(result["ok"])

    def test_groups_none_checks_commands_only(self):
        result = check_routed_ids(self.schema, MOCK_COMMANDS, None)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["routed"], len(MOCK_COMMANDS))

    def test_empty_inputs_are_ok(self):
        result = check_routed_ids({"commands": []}, None, {})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["unresolved"], [])
        self.assertEqual(result["routed"], 0)

    def test_non_dict_schema_raises(self):
        with self.assertRaises(TypeError):
            check_routed_ids(["doctor"], MOCK_COMMANDS)

    def test_non_dict_groups_raises(self):
        with self.assertRaises(TypeError):
            check_routed_ids(self.schema, MOCK_COMMANDS, ["video"])

    def test_contract_wrapper_matches_skillgen_on_mock(self):
        groups = {"video": ["run", "queue"]}
        expected = check_routed_ids(self.schema, MOCK_COMMANDS,
                                    groups)
        result = test_contract.check_routed_ids(
            self.schema, MOCK_COMMANDS, groups)
        self.assertEqual(result, expected)

    def test_contract_wrapper_returns_not_ok_without_exception(self):
        result = test_contract.check_routed_ids("not-a-schema")
        self.assertFalse(result["ok"])
        self.assertEqual(result["unresolved"], [])
        self.assertEqual(result["routed"], 0)
        self.assertTrue(result["detail"].strip())


class TestRoutedIdsLive(unittest.TestCase):
    """حارس 4.10 على البيانات الحية: المخطط الحقيقي من
    ``studio.py schema`` + ``lib.help_ar.COMMANDS`` +
    ``lib.command_groups.GROUPS`` — كل معرّف موجَّه في الشجرة
    الحية يجب أن يحلّ إلى مفتاح مضمّن حقيقي.

    بلا شبكة وبلا استيراد ``studio.py``: المخطط يُبنى عبر
    عملية فرعية (كما في ``tests/test_core_json_contract.py``).
    """

    def test_live_tables_all_resolve(self):
        studio_root = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))
        proc = subprocess.run(
            [sys.executable, "studio.py", "schema"],
            cwd=studio_root, capture_output=True, text=True,
            timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        schema = json.loads(proc.stdout)
        result = test_contract.check_routed_ids(schema)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["unresolved"], [])
        # الجداول الحية كبيرة (عشرات المفاتيح والأعضاء) —
        # فأي عدد صغير يعني أن الجداول لم تُحمَّل أصلًا.
        self.assertGreater(result["routed"], 100)


if __name__ == "__main__":
    unittest.main()
