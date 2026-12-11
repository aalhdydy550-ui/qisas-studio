#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مولّد التعليمات المضغوطة (نمط Compact، مسح
MCP-SuperAssistant-G §3 بند 2).

بلا شبكة: محلل وهمي صغير يبنيه الاختبار نفسه يحاكي بنية
محلل الاستوديو (أوامر ورقية، أوامر مجمّعة متداخلة مثل
``usage caps``، معاملات إلزامية واختيارية وخيارات)؛
واختبار واحد فقط يستدعي مخطط الاستوديو الحقيقي بلا
محلل (عبر أمر ``studio.py schema`` للقراءة فقط) ليثبت
أن قائمة «الأساسية» الافتراضية حاضرة فعلًا فيه.
"""
import argparse
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import compact_tools
from lib.compact_tools import (
    DEFAULT_CORE,
    UnknownToolError,
    compact_instructions,
    describe_tool,
    list_tool_names,
)


def _fake_parser():
    """محلل وهمي صغير بمحاكاة بنية محلل الاستوديو."""
    parser = argparse.ArgumentParser(prog="studio")
    parser.add_argument("--json", action="store_true",
                        help="اطبع JSON")
    sub = parser.add_subparsers(dest="cmd")
    p = sub.add_parser("check", help="فحص جودة فيديو قبل النشر")
    p.add_argument("--video", required=True,
                   help="مسار الفيديو")
    p.add_argument("--title", help="عنوان بديل")
    p = sub.add_parser("doctor", help="فحص بيئة studio")
    p.add_argument("--fix", action="store_true",
                   help="أنشئ config.yaml إن غاب")
    p = sub.add_parser("script", help="توليد هوك/كابشن")
    p.add_argument("--story", required=True, help="ملف القصة")
    p.add_argument("--lang", choices=["ar", "en"], default="ar",
                   help="لغة الإخراج")
    sub.add_parser("produce", help="تجهيز أصول المشروع")
    sub.add_parser("assemble", help="تجميع وتصدير")
    sub.add_parser("publish", help="نشر الفيديو")
    sub.add_parser("run", help="خط الإنتاج الكامل")
    sub.add_parser("daily", help="أمر اليوم الواحد")
    sub.add_parser("status", help="فحص حالة الطبقات")
    p = sub.add_parser("usage", help="استخدام النماذج")
    nested = p.add_subparsers(dest="usage_cmd")
    q = nested.add_parser("caps", help="حدود الاستخدام")
    q.add_argument("--limit", type=int, required=True,
                   help="الحد اليومي")
    return parser


class TestCompactInstructions(unittest.TestCase):
    def test_core_only_required_only(self):
        text = compact_instructions(parser=_fake_parser())
        for name in ("check", "doctor", "script", "produce",
                     "assemble", "publish", "run", "daily"):
            self.assertIn(name, text)
        # المعاملات الإلزامية حاضرة بصيغتها الموجزة.
        self.assertIn("--video <str>", text)
        self.assertIn("--story <str>", text)
        # المعاملات الاختيارية مستبعدة تمامًا.
        self.assertNotIn("--title", text)
        self.assertNotIn("--fix", text)
        self.assertNotIn("--lang", text)
        self.assertNotIn("--json", text)
        # أمر غير أساسي مستبعد.
        self.assertNotIn("status", text)
        # الأوصاف المطوّلة مستبعدة: سطر المساعدة وحده.
        self.assertNotIn("مسار الفيديو", text)

    def test_core_override(self):
        text = compact_instructions(parser=_fake_parser(),
                                    core=("status", "doctor"))
        self.assertIn("status", text)
        self.assertIn("doctor", text)
        self.assertNotIn("check", text)

    def test_core_missing_name_skipped(self):
        text = compact_instructions(parser=_fake_parser(),
                                    core=("no-such-command",))
        self.assertIn("مضغوطة", text)
        self.assertNotIn("no-such-command", text)

    def test_deterministic(self):
        parser = _fake_parser()
        self.assertEqual(compact_instructions(parser=parser),
                         compact_instructions(parser=parser))

    def test_bad_parser_type(self):
        with self.assertRaises(TypeError):
            compact_instructions(parser="not-a-parser")


class TestDescribeTool(unittest.TestCase):
    def test_known_tool_full_detail(self):
        text = describe_tool("check", parser=_fake_parser())
        self.assertIn("أداة: check", text)
        self.assertIn("فحص جودة فيديو قبل النشر", text)
        # التفصيل الكامل: الإلزامي والاختياري معًا.
        self.assertIn("--video", text)
        self.assertIn("(إلزامي)", text)
        self.assertIn("--title", text)
        self.assertIn("(اختياري)", text)
        self.assertIn("مسار الفيديو", text)
        self.assertIn("عنوان بديل", text)

    def test_known_tool_choices_and_default(self):
        text = describe_tool("script", parser=_fake_parser())
        self.assertIn("خيارات: ar, en", text)
        self.assertIn("افتراضي: ar", text)

    def test_nested_tool(self):
        text = describe_tool("usage caps", parser=_fake_parser())
        self.assertIn("أداة: usage caps", text)
        self.assertIn("--limit", text)
        self.assertIn("(إلزامي)", text)

    def test_parent_lists_subcommands(self):
        text = describe_tool("usage", parser=_fake_parser())
        self.assertIn("الأوامر الفرعية:", text)
        self.assertIn("caps", text)

    def test_unknown_tool_error(self):
        with self.assertRaises(UnknownToolError):
            describe_tool("no-such-tool", parser=_fake_parser())

    def test_bad_name_error(self):
        with self.assertRaises(UnknownToolError):
            describe_tool("", parser=_fake_parser())
        with self.assertRaises(UnknownToolError):
            describe_tool(None, parser=_fake_parser())

    def test_deterministic(self):
        parser = _fake_parser()
        self.assertEqual(describe_tool("doctor", parser=parser),
                         describe_tool("doctor", parser=parser))


class TestListToolNames(unittest.TestCase):
    def test_all_names_no_detail(self):
        names = list_tool_names(parser=_fake_parser())
        for name in ("check", "doctor", "script", "usage",
                     "usage caps", "status"):
            self.assertIn(name, names)
        # أسماء فقط — بلا أوصاف ولا معاملات.
        self.assertNotIn("فحص", " ".join(names))
        self.assertNotIn("--video", " ".join(names))

    def test_parent_before_subcommand(self):
        names = list_tool_names(parser=_fake_parser())
        self.assertLess(names.index("usage"),
                        names.index("usage caps"))

    def test_returns_copy(self):
        names = list_tool_names(parser=_fake_parser())
        names.append("mutated")
        self.assertNotIn("mutated",
                         list_tool_names(parser=_fake_parser()))

    def test_deterministic(self):
        parser = _fake_parser()
        self.assertEqual(list_tool_names(parser=parser),
                         list_tool_names(parser=parser))


class TestDefaultCore(unittest.TestCase):
    def test_default_core_is_daily_cycle(self):
        # دورة الإنتاج اليومية + بوابة البيئة + الخط الكامل.
        self.assertEqual(DEFAULT_CORE,
                         ("script", "check", "produce", "assemble",
                          "publish", "doctor", "run", "daily"))


class TestRealStudioSchema(unittest.TestCase):
    def test_no_parser_uses_real_schema(self):
        # بلا محلل: المخطط الحقيقي من studio.py — كل
        # الأساسية حاضرة، والمعاملات الإلزامية حاضرة.
        text = compact_instructions()
        for name in DEFAULT_CORE:
            self.assertIn(name, text)
        self.assertIn("--video <str>", text)
        self.assertIn("--title <str>", text)
        self.assertNotIn("--accounts", text)  # اختياري في doctor

    def test_real_schema_nested_names(self):
        names = list_tool_names()
        self.assertIn("usage caps", names)
        self.assertIn("queue add", names)


if __name__ == "__main__":
    unittest.main()
