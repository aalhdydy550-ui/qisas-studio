#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات المساعدة العربية (lib.help_ar).

تعمل بـ `python3 -m unittest discover -s tests -v`.
تتحقق فقط من أن نص المساعدة يغطي كل الأوامر الرئيسية
بالعربية مع مثال لكل أمر — بلا شبكة.
"""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import command_groups, help_ar


class TestHelpAr(unittest.TestCase):
    def test_text_covers_main_commands(self):
        text = help_ar.help_text()
        for cmd in ("run", "status", "doctor", "demo", "publish",
                    "queue add", "long-video", "long-narration",
                    "analyze", "thumbnail", "quote-cards", "assemble",
                    "client-run", "help-ar", "init", "check"):
            self.assertIn(cmd, text, "الأمر %s غائب من المساعدة" % cmd)

    def test_text_is_arabic_and_has_examples(self):
        text = help_ar.help_text()
        self.assertIn("python3 studio.py", text)
        self.assertIn("مثال:", text)
        # على الأقل عنوان عربي لكل أمر.
        self.assertIn("أوامر studio", text)
        self.assertIn("ملاحظات:", text)

    def test_every_command_has_description_and_example(self):
        for name, desc, example in help_ar.COMMANDS:
            self.assertTrue(name, "أمر بلا اسم")
            self.assertTrue(desc, "الأمر %s بلا وصف" % name)
            self.assertTrue(example, "الأمر %s بلا مثال" % name)
            self.assertIn("studio.py", example)

    def test_no_leading_numeral_in_examples(self):
        # قاعدة الفيديو: الهوك بلا رقم بادئ — والأمثلة كذلك.
        for name, desc, example in help_ar.COMMANDS:
            self.assertFalse(example.lstrip().startswith(
                ("1", "2", "3", "4", "5")))


class TestExperimentalHiddenAndGroupFilter(unittest.TestCase):
    """بندا 2026-12-14: التجريبية الستة غائبة عن الملخص
    الافتراضي (--help/help-ar) وحاضرة معلَّمة في الكامل
    (--all)، وتصفية --group تعرض مجموعة واحدة فقط."""

    def test_summary_hides_experimental_names(self):
        text = help_ar.summary_text()
        for cmd in command_groups.EXPERIMENTAL:
            self.assertNotIn(cmd, text, cmd)
        # الملخص يرشد للكامل وللتصفية بدل إغراق القارئ.
        self.assertIn("help-ar --all", text)
        self.assertIn("help-ar --group", text)

    def test_full_help_shows_experimental_labelled(self):
        text = help_ar.help_text()
        for cmd in command_groups.EXPERIMENTAL:
            self.assertIn("%s (تجريبي)" % cmd, text, cmd)

    def test_print_help_default_vs_full(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(help_ar.print_help())
        for cmd in command_groups.EXPERIMENTAL:
            self.assertNotIn(cmd, out.getvalue(), cmd)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(help_ar.print_help(full=True))
        for cmd in command_groups.EXPERIMENTAL:
            self.assertIn(cmd, out.getvalue(), cmd)

    def test_group_filter_shows_one_group_only(self):
        text = help_ar.group_help_text("audio")
        self.assertIsNotNone(text)
        self.assertIn("voice-roster", text)
        self.assertIn("arabic-text", text)
        # لا أوامر من مجموعات أخرى، ولا جدار الكامل.
        self.assertNotIn("  daily\n", text)
        self.assertNotIn("  doctor\n", text)
        self.assertLess(len(text.splitlines()),
                        len(help_ar.help_text().splitlines()) // 4)

    def test_group_filter_hides_experimental_until_all(self):
        text = help_ar.group_help_text("ai")
        for cmd in ("agent-ui", "mcp-kit", "flow-graph"):
            self.assertNotIn(cmd, text, cmd)
        self.assertIn("local-ai", text)
        full = help_ar.group_help_text(
            "ai", include_experimental=True)
        for cmd in ("agent-ui", "mcp-kit", "flow-graph"):
            self.assertIn("%s (تجريبي)" % cmd, full, cmd)

    def test_group_filter_unknown_group_is_none(self):
        self.assertIsNone(help_ar.group_help_text("nope"))
        self.assertIsNone(help_ar.group_help_text(None))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertFalse(help_ar.print_help(group="nope"))
        self.assertEqual(out.getvalue(), "")

    def test_every_group_filter_covers_its_entries(self):
        # مجموع إدخالات المجموعات الثماني (مع التجريبية)
        # يساوي كل COMMANDS — التصفية لا تفقد إدخالًا.
        total = 0
        for group in command_groups.GROUPS:
            text = help_ar.group_help_text(
                group, include_experimental=True)
            header = text.splitlines()[0]
            count = int(header.rsplit("— ", 1)[1]
                        .split(" ")[0])
            total += count
        self.assertEqual(total, len(help_ar.COMMANDS))


if __name__ == "__main__":
    unittest.main()
