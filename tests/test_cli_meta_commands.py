#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات معالجات CLI لقدرات «لا أمر CLI» (جولة CLI-Anything،
المرحلة 5 — `lib/cli_meta_commands.py`).

بلا شبكة وبلا ملفات خارج الشجرة: كل معالج يُستدعى مع
`Output` حقيقي في وضع JSON ويُلتقط stdout، ويُتحقق من
وثيقة JSON واحدة صالحة لكل استدعاء.
"""
import contextlib
import io
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import cli_meta_commands
from lib import scene_plan as scene_plan_lib
from lib.cli_output import Output


def _run_json(fn, *args, **kwargs):
    """شغّل معالجًا مع Output JSON حقيقي، وارجع (رمز، وثيقة،
    نص stdout الخام)."""
    out = Output(json_mode=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn(*args, out=out, **kwargs)
    raw = buf.getvalue()
    lines = [line for line in raw.splitlines() if line.strip()]
    assert len(lines) == 1, \
        "وثيقة JSON واحدة متوقعة، وصل %d سطرًا: %r" % (len(lines), raw)
    doc = json.loads(lines[0])
    return code, doc, raw


def _run_human(fn, *args, **kwargs):
    """شغّل معالجًا مع Output بشري، وارجع (رمز، نص stdout)."""
    out = Output(json_mode=False)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn(*args, out=out, **kwargs)
    return code, buf.getvalue()


class TestPublishMeta(unittest.TestCase):
    def test_local_fallback_single_json_document(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_publish_meta,
            "قصة عائشة الأرملة", 1, 1)
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["source"], "local")
        self.assertIn("عائشة", doc["title"])
        self.assertIn("قصة حقيقية", doc["title"])
        self.assertTrue(doc["description"].startswith("قصة حقيقية"))
        self.assertIn("قصص وعبر", doc["tags"])
        self.assertIn("#قصص_وعبر", doc["hashtags"])

    def test_multi_part_title(self):
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_publish_meta,
            "قصة عائشة الأرملة", 2, 3)
        self.assertTrue(doc["ok"])
        self.assertIn("الجزء 2 من 3", doc["title"])

    def test_dict_story_uses_its_part(self):
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_publish_meta,
            {"title": "قصة عائشة", "text": "ظلمتها حماتها.",
             "part": 2, "parts": 2}, 1, 1)
        self.assertTrue(doc["ok"])
        self.assertIn("الجزء 2 من 2", doc["title"])

    def test_llm_chat_fn_source(self):
        def fake_chat(prompt):
            self.assertIn("عائشة", prompt)
            return ("عائشة الأرملة | قصة حقيقية مؤثرة\n"
                    "ظلمتها حماتها وطردتها، لكن الحق ظهر في النهاية.\n"
                    "#قصص_وعبر #قصص_واقعية")
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_publish_meta,
            "قصة عائشة الأرملة", 1, 1, chat_fn=fake_chat)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["source"], "llm")
        self.assertEqual(doc["title"],
                         "عائشة الأرملة | قصة حقيقية مؤثرة")

    def test_failing_chat_fn_falls_back_local(self):
        def boom(prompt):
            raise RuntimeError("no network")
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_publish_meta,
            "قصة عائشة", 1, 1, chat_fn=boom)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["source"], "local")

    def test_invalid_parts_exit_8(self):
        for part, parts in ((0, 1), (2, 1), (1, 0)):
            code, doc, _raw = _run_json(
                cli_meta_commands.cmd_publish_meta,
                "قصة عائشة", part, parts)
            self.assertEqual(code, 8, (part, parts))
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 8)
            self.assertIn("hint", doc)

    def test_empty_story_exit_8(self):
        for story in ("", "   ", None, {}, {"title": "  "}):
            code, doc, _raw = _run_json(
                cli_meta_commands.cmd_publish_meta, story, 1, 1)
            self.assertEqual(code, 8, repr(story))
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 8)

    def test_human_mode_lines(self):
        code, text = _run_human(
            cli_meta_commands.cmd_publish_meta,
            "قصة عائشة الأرملة", 1, 1)
        self.assertEqual(code, 0)
        self.assertIn("العنوان:", text)
        self.assertIn("الكابشن:", text)
        self.assertIn("الوسوم:", text)


class TestTemplates(unittest.TestCase):
    def test_list_ar(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "list", None, "ar")
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["count"], 3)
        names = [t["name"] for t in doc["templates"]]
        self.assertEqual(names, ["relatives_injustice", "parents",
                                 "honesty_charity"])
        self.assertEqual(doc["templates"][1]["label"],
                         "برّ/عقوق الوالدين")

    def test_list_en(self):
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "list", None, "en")
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["templates"][1]["label"],
                         "Honoring / disobeying parents")

    def test_list_invalid_lang_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "list", None, "fr")
        self.assertEqual(code, 8)
        self.assertFalse(doc["ok"])
        self.assertEqual(doc["exitCode"], 8)

    def test_show_known(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "show", "parents", "ar")
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["name"], "parents")
        self.assertIn("برّ", doc["label"])
        self.assertIn("hook", doc["beats"])
        self.assertIn("moral", doc["beats"])

    def test_show_unknown_exit_7(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "show", "nope", "ar")
        self.assertEqual(code, 7)
        self.assertFalse(doc["ok"])
        self.assertEqual(doc["exitCode"], 7)
        self.assertIn("nope", doc["error"])

    def test_show_missing_name_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "show", None, "ar")
        self.assertEqual(code, 8)
        self.assertEqual(doc["exitCode"], 8)

    def test_outline_builds_scenes_and_story_text(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "outline", "parents", "ar",
            title="قصة أحمد", hero="أحمد",
            situation="ابتعد عن أهله عشر سنوات")
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["template"], "parents")
        self.assertEqual(len(doc["scenes"]), 5)
        self.assertEqual(doc["scenes"][0]["beat"], "hook")
        self.assertEqual(doc["scenes"][-1]["beat"], "moral")
        self.assertEqual(doc["total_duration_seconds"], 40)
        self.assertIn("أحمد", doc["story_text"])
        self.assertIn(doc["closing_question"], doc["story_text"])

    def test_outline_unknown_template_exit_7(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "outline", "nope", "ar",
            title="قصة أحمد", hero="أحمد",
            situation="ابتعد عن أهله")
        self.assertEqual(code, 7)
        self.assertEqual(doc["exitCode"], 7)

    def test_outline_missing_inputs_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "outline", "parents", "ar",
            title="قصة أحمد", hero="أحمد", situation="   ")
        self.assertEqual(code, 8)
        self.assertEqual(doc["exitCode"], 8)

    def test_unknown_action_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_templates, "delete", "parents", "ar")
        self.assertEqual(code, 8)
        self.assertEqual(doc["exitCode"], 8)


class TestScenePlan(unittest.TestCase):
    def test_build_from_story_dict(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            {"number": 1, "title": "قصة عائشة"}, None, None, None,
            None)
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["story_title"], "قصة عائشة")
        self.assertEqual(doc["clips"], 5)
        self.assertEqual(doc["total_units"], 50)
        self.assertEqual(len(doc["scenes"]), 5)
        self.assertTrue(doc["draft_prompts"])
        self.assertIs(doc["approved"], False)

    def test_build_from_title_string(self):
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            "قصة عائشة", None, None, None, None)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["story_title"], "قصة عائشة")

    def test_build_auto_approve_flag_recorded(self):
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            {"title": "قصة عائشة"}, None, None, None, None,
            auto_approve=True)
        self.assertTrue(doc["ok"])
        self.assertIs(doc["approved"], True)

    def test_build_with_template(self):
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            {"title": "قصة أحمد"}, "parents", "قصة أحمد", "أحمد",
            "ابتعد عن أهله عشر سنوات")
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["template"], "parents")
        self.assertEqual(doc["template_beats"][0], "hook")
        self.assertEqual(doc["template_beats"][-1], "moral")

    def test_build_missing_story_exit_7(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            None, None, None, None, None)
        self.assertEqual(code, 7)
        self.assertEqual(doc["exitCode"], 7)

    def test_build_unknown_template_exit_7(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            {"title": "قصة أحمد"}, "nope", "قصة أحمد", "أحمد",
            "ابتعد عن أهله")
        self.assertEqual(code, 7)
        self.assertEqual(doc["exitCode"], 7)

    def test_build_cap_error_exit_1(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "build",
            {"title": "قصة عائشة"}, None, None, None, None,
            cfg={"veo": {"cap_units": 10}})
        self.assertEqual(code, 1)
        self.assertFalse(doc["ok"])
        self.assertEqual(doc["exitCode"], 1)

    def test_from_template(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "from-template",
            None, "parents", "قصة أحمد", "أحمد",
            "ابتعد عن أهله عشر سنوات")
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["template"], "parents")
        self.assertEqual(doc["story_title"], "قصة أحمد")
        self.assertEqual(len(doc["scenes"]), 5)
        self.assertIs(doc["approved"], False)

    def test_from_template_unknown_exit_7(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "from-template",
            None, "nope", "قصة أحمد", "أحمد", "ابتعد عن أهله")
        self.assertEqual(code, 7)
        self.assertEqual(doc["exitCode"], 7)

    def test_from_template_missing_fields_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "from-template",
            None, "parents", "قصة أحمد", None, "ابتعد عن أهله")
        self.assertEqual(code, 8)
        self.assertEqual(doc["exitCode"], 8)

    def test_format_built_plan(self):
        plan = scene_plan_lib.build_scene_plan(
            {}, {"title": "قصة عائشة"}, clips=6)
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "format",
            None, None, None, None, None, plan=plan)
        self.assertEqual(code, 0)
        self.assertTrue(doc["ok"])
        self.assertIn("قصة عائشة", doc["plan_text"])
        self.assertIn("60 وحدة", doc["plan_text"])  # clips=6 صراحة × 10 Lite
        self.assertEqual(doc["story_title"], "قصة عائشة")

    def test_format_plan_via_story_dict(self):
        plan = scene_plan_lib.build_scene_plan(
            {}, {"title": "قصة عائشة"}, clips=6)
        _code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "format",
            plan, None, None, None, None)
        self.assertTrue(doc["ok"])
        self.assertIn("قصة عائشة", doc["plan_text"])

    def test_format_without_plan_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "format",
            None, None, None, None, None)
        self.assertEqual(code, 8)
        self.assertEqual(doc["exitCode"], 8)

    def test_unknown_action_exit_8(self):
        code, doc, _raw = _run_json(
            cli_meta_commands.cmd_scene_plan, "explode",
            {"title": "قصة عائشة"}, None, None, None, None)
        self.assertEqual(code, 8)
        self.assertEqual(doc["exitCode"], 8)

    def test_human_mode_lines(self):
        code, text = _run_human(
            cli_meta_commands.cmd_scene_plan, "from-template",
            None, "parents", "قصة أحمد", "أحمد",
            "ابتعد عن أهله عشر سنوات")
        self.assertEqual(code, 0)
        self.assertIn("خطة مشاهد Veo", text)
        self.assertIn("الموافقة: معلّقة", text)


class TestNoDirectOutput(unittest.TestCase):
    def test_module_has_no_direct_print(self):
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "lib", "cli_meta_commands.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        self.assertNotIn("print(", source)
        self.assertNotIn("sys.stdout", source)
        self.assertNotIn("sys.stderr", source)

    def test_module_never_calls_interactive_approval(self):
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "lib", "cli_meta_commands.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        self.assertNotRegex(source, r"request_approval\s*\(")


if __name__ == "__main__":
    unittest.main()
