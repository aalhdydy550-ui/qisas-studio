#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مصدّر مخطط الأوامر (جولة CLI-Anything، المرحلة 2).

بلا شبكة وبلا استيراد ``studio.py``: محلل وهمي يبنيه الاختبار
نفسه يحاكي بنية المحلل الحقيقي (رايات جذر، أوامر ورقية،
أوامر مجمّعة متداخلة مثل ``usage caps``، وسيط SUPPRESS،
أنواع فعل متنوعة)؛ والاختبار الحرفي يشتق المتوقع من أفعال
argparse مباشرة ويقارنه بالمخطط المصدَّر.
"""
import argparse
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import cli_output
from lib import command_schema
from lib.command_schema import export_schema, schema_to_json

VERSION = "0.1.63"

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


def build_mock_parser():
    """محلل وهمي يحاكي بنية محلل studio.py في main()."""
    ap = argparse.ArgumentParser(prog="studio")
    ap.add_argument("--version", action="version", version="studio 0.1.63")
    ap.add_argument("--lang", choices=["ar", "en"], default=None,
                    help="CLI language: ar or en")
    ap.add_argument("--noncommercial", action="store_true",
                    help="استخدام شخصي غير تجاري")
    ap.add_argument("--json", action="store_true",
                    help="اطبع نتيجة الأمر JSON واحدًا")
    ap.add_argument("--quiet", action="store_true",
                    help="أسقط سطور التقدّم")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("run", help="شغّل خط الإنتاج كاملًا")
    p.add_argument("script", help="ملف نص القصة")
    p.add_argument("--title", required=True, help="عنوان الفيديو")
    p.add_argument("--count", type=int, default=1,
                   help="عدد المحاولات")
    p.add_argument("--mode", choices=["fast", "full"], default="fast",
                   help="وضع التشغيل")
    p.add_argument("--tag", action="append", default=[],
                   help="وسم (يُكرَّر)")
    p.add_argument("--dry-run", action="store_true",
                   help="محاكاة بلا كتابة")

    p = sub.add_parser("ask", help="اسأل سؤالًا واحدًا (غير تفاعلي)")
    p.add_argument("text", nargs="?", help="نص السؤال (اختياري)")
    p.add_argument("--model", help="المحرك المستخدم")

    p = sub.add_parser("doctor", help="فحص بيئة studio (PASS/FAIL صادق)")
    p.add_argument("--fix", action="store_true",
                   help="أنشئ config.yaml من المثال إن غاب")
    p.add_argument("--json", action="store_true",
                   default=argparse.SUPPRESS,
                   help="اطبع التقرير JSON")

    p = sub.add_parser("approval", help="مستويات الموافقة: عرض أو ضبط")
    sp = p.add_subparsers(dest="approval_cmd", required=True)
    sp.add_parser("show", help="اعرض مستوى الموافقة والوضع والمنح")
    p = sp.add_parser("set", help="اضبط مستوى الموافقة أو الوضع")
    p.add_argument("--level",
                   choices=["ask", "edits", "auto", "full", "custom"],
                   help="مستوى الموافقة")
    p.add_argument("--mode", choices=["normal", "read-and-draft"],
                   help="وضع التشغيل")
    p.add_argument("--custom", action="append", default=[],
                   metavar="ACTION=DECISION",
                   help="قرار فعل في خريطة custom (يُكرَّر)")

    p = sub.add_parser("team", help="ملف الفريق الإعلاني: تطبيق/تصدير/فحص")
    sp = p.add_subparsers(dest="team_cmd", required=True)
    p = sp.add_parser("apply", help="اطبع الخطة ثم طبّق ملف فريق")
    p.add_argument("file", help="ملف team.yaml")
    p.add_argument("--dry-run", action="store_true",
                   help="الخطة فقط بلا أي تغيير")
    sp.add_parser("check", help="هل سيتغيّر شيء عند التطبيق؟")
    sp.add_parser("export", help="صدّر الحالة المحفوظة للفريق")

    p = sub.add_parser("usage", help="حدود الاستخدام")
    sp = p.add_subparsers(dest="usage_cmd", required=True)
    caps = sp.add_parser("caps", help="حدود الاستخدام: عرض أو ضبط")
    sp2 = caps.add_subparsers(dest="caps_cmd", required=True)
    sp2.add_parser("show", help="اعرض الحدود والمجاميع الجارية")
    p = sp2.add_parser("set", help="اضبط حدًا أو أكثر (0 يمسح الحد)")
    p.add_argument("--daily-usd", type=float, help="حد الدولار اليومي")
    p.add_argument("--daily-tokens", type=int, help="حد الرموز اليومي")

    p = sub.add_parser("models", help="محركات النماذج: قائمة أو صحة")
    sp = p.add_subparsers(dest="models_cmd", required=True)
    sp.add_parser("list", help="اسرد المحركات المسجلة")
    sp.add_parser("health", help="اعرض صحة كل محرك")

    p = sub.add_parser("keys", help="المفاتيح: كتابة فقط")
    sp = p.add_subparsers(dest="keys_cmd", required=True)
    p = sp.add_parser("set", help="احفظ مفتاحًا بعد اختبار واحد")
    p.add_argument("--name", required=True, help="اسم المفتاح")
    p.add_argument("--token-file", required=True,
                   help="ملف يحمل المفتاح (أبدًا --token)")
    sp.add_parser("list", help="اسرد المفاتيح (أسماء ووجود فقط)")

    p = sub.add_parser("routines", help="سجل وقوعات الروتينات")
    sp = p.add_subparsers(dest="routines_cmd", required=True)
    p = sp.add_parser("ledger", help="اعرض سطور سجل الوقوعات")
    p.add_argument("--limit", type=int, default=50,
                   help="أقصى سطور (الافتراضي: 50)")
    sp.add_parser("missed", help="لخّص الوقوعات الفائتة")

    p = sub.add_parser("round-pack", help="حزم الجولات: تصدير/استيراد/مراجعة")
    sp = p.add_subparsers(dest="pack_cmd", required=True)
    p = sp.add_parser("export", help="صدّر حزمة جولة إلى ملف .md واحد")
    p.add_argument("--dir", required=True, help="مجلد ملفات الحزمة")
    p.add_argument("--file", action="append", default=[], dest="files",
                   help="ملف نسبي في الحزمة (يُكرَّر)")
    p = sp.add_parser("import", help="استورد حزمة بعد مراجعتها")
    p.add_argument("--pack", required=True, help="ملف الحزمة .md")
    sp.add_parser("review", help="راجع حزمة بلا كتابة")
    return ap


def _walk_parser(parser, path=()):
    """اشتقاق مستقل من أفعال argparse: (مسار الأمر، أسماء الوسائط).

    يرجع قائمة (path, sorted option/positional names) لكل أمر،
    ومسار الجذر () لرايات الجذر — بلا استخدام كود المصدّر.
    """
    found = []
    sub_action = None
    arg_names = []
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            sub_action = action
            continue
        if action.option_strings:
            arg_names.append(max(action.option_strings, key=len))
        else:
            arg_names.append(action.dest)
    found.append((path, sorted(arg_names)))
    if sub_action is not None:
        seen = set()
        for name, sub in sub_action.choices.items():
            if id(sub) in seen:
                continue
            seen.add(id(sub))
            found.extend(_walk_parser(sub, path + (name,)))
    return found


def _walk_schema(schema):
    """اجمع (مسار الأمر، أسماء الوسائط) من مخطط مصدَّر."""
    found = [ ((), sorted(a["name"] for a in schema["rootArgs"])) ]

    def _recurse(commands, path):
        for cmd in commands:
            found.append((path + (cmd["name"],),
                          sorted(a["name"] for a in cmd["args"])))
            _recurse(cmd["subcommands"], path + (cmd["name"],))

    _recurse(schema["commands"], ())
    return found


def _find_command(schema, path):
    """ابحث عن أمر في المخطط بمساره (مثل ("usage", "caps", "set"))."""
    commands = schema["commands"]
    entry = None
    for name in path:
        entry = next((c for c in commands if c["name"] == name), None)
        if entry is None:
            return None
        commands = entry["subcommands"]
    return entry


def _find_arg(entry, name):
    return next((a for a in entry["args"] if a["name"] == name), None)


class TestExportMatchesParser(unittest.TestCase):
    def test_literal_match_every_command_and_flag_once(self):
        parser = build_mock_parser()
        schema = export_schema(parser, VERSION)
        expected = _walk_parser(parser)
        actual = _walk_schema(schema)
        self.assertEqual(sorted(actual), sorted(expected))
        # كل أمر/علم يظهر مرة واحدة: بلا تكرار في أي مسار.
        paths = [path for path, _ in actual]
        self.assertEqual(len(paths), len(set(paths)))
        for _, names in actual:
            self.assertEqual(len(names), len(set(names)))

    def test_nested_groups(self):
        schema = export_schema(build_mock_parser(), VERSION)
        top = [c["name"] for c in schema["commands"]]
        for name in ("run", "ask", "doctor", "approval", "team", "usage",
                     "models", "keys", "routines", "round-pack"):
            self.assertIn(name, top)
        approval = _find_command(schema, ("approval",))
        self.assertEqual([c["name"] for c in approval["subcommands"]],
                         ["show", "set"])
        self.assertIsNotNone(_find_arg(
            _find_command(schema, ("approval", "set")), "--level"))
        usage_caps = _find_command(schema, ("usage", "caps"))
        self.assertEqual([c["name"] for c in usage_caps["subcommands"]],
                         ["show", "set"])
        self.assertIsNotNone(_find_command(schema, ("usage", "caps", "set")))
        self.assertEqual([c["name"] for c in
                          _find_command(schema, ("round-pack",))["subcommands"]],
                         ["export", "import", "review"])
        # الأمر الورقي بلا أوامر فرعية.
        self.assertEqual(_find_command(schema, ("run",))["subcommands"], [])
        self.assertEqual(_find_command(schema, ("doctor",))["subcommands"], [])

    def test_help_texts_preserved(self):
        schema = export_schema(build_mock_parser(), VERSION)
        self.assertEqual(_find_command(schema, ("doctor",))["help"],
                         "فحص بيئة studio (PASS/FAIL صادق)")
        self.assertEqual(_find_command(schema, ("usage", "caps", "show"))["help"],
                         "اعرض الحدود والمجاميع الجارية")

    def test_version_field(self):
        self.assertEqual(export_schema(build_mock_parser(), VERSION)["version"],
                         VERSION)
        self.assertEqual(export_schema(build_mock_parser(), "9.9")["version"],
                         "9.9")


class TestRootFlags(unittest.TestCase):
    def test_root_flags_exported_once(self):
        schema = export_schema(build_mock_parser(), VERSION)
        names = [a["name"] for a in schema["rootArgs"]]
        for flag in ("--version", "--lang", "--noncommercial",
                     "--json", "--quiet"):
            self.assertIn(flag, names)
        self.assertEqual(len(names), len(set(names)))
        self.assertIn("--help", names)  # راية argparse التلقائية

    def test_root_flag_details(self):
        schema = export_schema(build_mock_parser(), VERSION)
        by_name = {a["name"]: a for a in schema["rootArgs"]}
        lang = by_name["--lang"]
        self.assertEqual(lang["choices"], ["ar", "en"])
        self.assertIsNone(lang["default"])
        self.assertEqual(lang["type"], "str")
        self.assertEqual(lang["action"], "store")
        self.assertFalse(lang["required"])
        self.assertFalse(lang["positional"])
        self.assertEqual(by_name["--json"]["action"], "store_true")
        self.assertEqual(by_name["--json"]["type"], "bool")
        self.assertFalse(by_name["--json"]["default"])
        self.assertEqual(by_name["--noncommercial"]["action"], "store_true")
        self.assertEqual(by_name["--version"]["action"], "version")
        self.assertIsNone(by_name["--version"]["type"])
        # فعلا help/version بلا قيمة: افتراضيهما الداخلي لا يُصدَّر.
        self.assertIsNone(by_name["--version"]["default"])
        help_arg = by_name["--help"]
        self.assertEqual(help_arg["action"], "help")
        self.assertIsNone(help_arg["default"])
        self.assertIsNone(help_arg["type"])


class TestArgDetails(unittest.TestCase):
    def setUp(self):
        self.schema = export_schema(build_mock_parser(), VERSION)

    def test_positional_vs_optional(self):
        run = _find_command(self.schema, ("run",))
        script = _find_arg(run, "script")
        self.assertIsNotNone(script)
        self.assertTrue(script["positional"])
        self.assertEqual(script["flags"], [])
        self.assertEqual(script["dest"], "script")
        self.assertEqual(script["type"], "str")
        title = _find_arg(run, "--title")
        self.assertFalse(title["positional"])
        self.assertEqual(title["flags"], ["--title"])
        self.assertTrue(title["required"])
        team_file = _find_arg(_find_command(self.schema, ("team", "apply")),
                              "file")
        self.assertTrue(team_file["positional"])
        self.assertEqual(team_file["help"], "ملف team.yaml")

    def test_action_types(self):
        run = _find_command(self.schema, ("run",))
        self.assertEqual(_find_arg(run, "--count")["action"], "store")
        self.assertEqual(_find_arg(run, "--count")["type"], "int")
        self.assertEqual(_find_arg(run, "--count")["default"], 1)
        self.assertEqual(_find_arg(run, "--tag")["action"], "append")
        self.assertEqual(_find_arg(run, "--tag")["default"], [])
        self.assertEqual(_find_arg(run, "--dry-run")["action"], "store_true")
        self.assertEqual(_find_arg(run, "--dry-run")["type"], "bool")
        self.assertEqual(_find_arg(run, "--mode")["choices"], ["fast", "full"])
        self.assertEqual(_find_arg(run, "--mode")["default"], "fast")
        daily = _find_arg(_find_command(self.schema, ("usage", "caps", "set")),
                          "--daily-usd")
        self.assertEqual(daily["type"], "float")
        self.assertIsNone(daily["default"])
        self.assertIsNone(daily["choices"])

    def test_optional_positional_nargs(self):
        ask = _find_command(self.schema, ("ask",))
        text = _find_arg(ask, "text")
        self.assertTrue(text["positional"])
        self.assertEqual(text["nargs"], "?")
        self.assertFalse(text["required"])
        self.assertEqual(text["flags"], [])

    def test_suppress_default(self):
        doctor = _find_command(self.schema, ("doctor",))
        json_arg = _find_arg(doctor, "--json")
        self.assertEqual(json_arg["default"], "SUPPRESS")
        self.assertEqual(json_arg["action"], "store_true")
        # راية الجذر --json الافتراضية False لا SUPPRESS.
        root_json = next(a for a in self.schema["rootArgs"]
                         if a["name"] == "--json")
        self.assertFalse(root_json["default"])

    def test_dest_override(self):
        export = _find_command(self.schema, ("round-pack", "export"))
        file_arg = _find_arg(export, "--file")
        self.assertEqual(file_arg["dest"], "files")
        self.assertEqual(file_arg["action"], "append")
        self.assertEqual(file_arg["default"], [])

    def test_defaults_and_choices(self):
        ledger = _find_command(self.schema, ("routines", "ledger"))
        self.assertEqual(_find_arg(ledger, "--limit")["default"], 50)
        level = _find_arg(_find_command(self.schema, ("approval", "set")),
                          "--level")
        self.assertEqual(level["choices"],
                         ["ask", "edits", "auto", "full", "custom"])
        self.assertIsNone(level["default"])


class TestExitCodes(unittest.TestCase):
    def test_exit_codes_complete(self):
        schema = export_schema(build_mock_parser(), VERSION)
        self.assertEqual(schema["exitCodes"], EXPECTED_EXIT_CODES)
        self.assertEqual(schema["exitCodes"], dict(cli_output.EXIT_CODES))
        for code in (0, 1, 2, 3, 4, 5, 6, 7, 8, 130):
            self.assertIn(code, schema["exitCodes"].values())

    def test_exit_codes_are_a_copy(self):
        schema = export_schema(build_mock_parser(), VERSION)
        schema["exitCodes"]["ok"] = 999
        self.assertEqual(cli_output.EXIT_CODES["ok"], 0)


class TestSchemaToJson(unittest.TestCase):
    def test_valid_json_roundtrip(self):
        parser = build_mock_parser()
        text = schema_to_json(parser, VERSION)
        self.assertIsInstance(text, str)
        loaded = json.loads(text)
        self.assertEqual(loaded, export_schema(parser, VERSION))

    def test_arabic_not_escaped(self):
        text = schema_to_json(build_mock_parser(), VERSION)
        self.assertIn("فحص بيئة studio", text)
        self.assertNotIn("\\u", text)

    def test_top_level_keys(self):
        loaded = json.loads(schema_to_json(build_mock_parser(), VERSION))
        self.assertEqual(set(loaded), {"version", "rootArgs", "commands",
                                       "exitCodes"})


class TestEdgeCases(unittest.TestCase):
    def test_parser_without_subcommands(self):
        ap = argparse.ArgumentParser(prog="plain")
        ap.add_argument("--verbose", action="store_true")
        schema = export_schema(ap, VERSION)
        self.assertEqual(schema["commands"], [])
        self.assertEqual([a["name"] for a in schema["rootArgs"]],
                         ["--help", "--verbose"])
        self.assertEqual(schema["exitCodes"], EXPECTED_EXIT_CODES)
        json.loads(schema_to_json(ap, VERSION))

    def test_invalid_parser_raises(self):
        with self.assertRaises(TypeError):
            export_schema("not a parser", VERSION)
        with self.assertRaises(TypeError):
            schema_to_json(None, VERSION)

    def test_alias_deduplicated(self):
        ap = argparse.ArgumentParser(prog="alias")
        sub = ap.add_subparsers(dest="cmd")
        p = sub.add_parser("run", aliases=["go"],
                           help="شغّل")
        p.add_argument("--fast", action="store_true")
        schema = export_schema(ap, VERSION)
        self.assertEqual([c["name"] for c in schema["commands"]], ["run"])


class TestRealStudioSchema(unittest.TestCase):
    """المخطط الحي لـstudio.py (عبر عملية فرعية، بلا استيراد
    studio): أوامر جولة AlphaCLI مربوطة فعلًا والعدد محدَّث.

    جولة AlphaCLI (الدفعة ب): 134 + 4 أوامر جديدة
    (release-guard وworkflow-check وdep-audit وarabic-text) = 138،
    والأمر الفرعي الرابع ``publish-guard matrix``.
    جولة يوتيوب للربح: 138 + أمر واحد (subscribe-cta) = 139.
    جولة أنماط المشاريع v0.1.68: 139 + 6 أوامر داخلية صغيرة
    (generate-clip/check-job/show-latest/build-storyboard/
    rank-ideas/review-draft) = 145.
    جولة أنماط Mimvox: 145 + 7 أوامر جديدة
    (narration-gate/voice-roster/audiobook/redub/
    phoneme-coverage/tts-serve/tts-mcp) = 152؛ +6 جولة التكييف الشامل (caption-qc/notify-outbox/quote-video/trend-watch/settings/transcode) = 158؛ +4 توصيل وحدات مكتبية 2026-12-12 (compress-output/tools-compact/puppet/stage-gate) = 163.
    """

    def _live_schema(self):
        root = os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))
        proc = subprocess.run(
            [sys.executable, "studio.py", "schema"],
            cwd=root, capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr[-500:])
        return json.loads(proc.stdout)

    def test_live_schema_lists_new_commands_and_count_163(self):
        doc = self._live_schema()
        names = [c["name"] for c in doc["commands"]]
        self.assertEqual(len(names), 174)
        self.assertEqual(len(names), len(set(names)))
        for want in ("release-guard", "workflow-check",
                     "dep-audit", "arabic-text", "subscribe-cta"):
            self.assertIn(want, names)
        guard = next(c for c in doc["commands"]
                     if c["name"] == "publish-guard")
        self.assertEqual([s["name"] for s in guard["subcommands"]],
                         ["check", "verify", "watch", "matrix"])


if __name__ == "__main__":
    unittest.main()
