#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات دمج الوسوم بحدود المنصات (نمط مسح Y2A-Auto)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import tag_merge


class TestParse(unittest.TestCase):
    def test_mixed_separators_and_hash(self):
        text = "#قصص، قصص_حقيقية؛قصة_وعبرة\nحكايات"
        self.assertEqual(tag_merge.parse_preset_tags(text),
                         ["قصص", "قصص_حقيقية", "قصة_وعبرة", "حكايات"])

    def test_empty(self):
        self.assertEqual(tag_merge.parse_preset_tags(""), [])
        self.assertEqual(tag_merge.parse_preset_tags(None), [])


class TestMerge(unittest.TestCase):
    def test_preset_first_generated_fills(self):
        merged = tag_merge.merge_tags(
            ["قصص", "عبرة"], ["جديد", "آخر"], "tiktok")
        self.assertEqual(merged[:2], ["قصص", "عبرة"])
        self.assertEqual(merged[2:], ["جديد", "آخر"])

    def test_platform_cap(self):
        generated = ["وسم%d" % i for i in range(20)]
        merged = tag_merge.merge_tags(["ثابت"], generated, "tiktok")
        self.assertEqual(len(merged), 8)
        self.assertEqual(merged[0], "ثابت")

    def test_dedup_case_insensitive_preset_wins(self):
        merged = tag_merge.merge_tags(
            ["Stories"], ["stories", "STORIES", "other"], "youtube")
        self.assertEqual(merged, ["Stories", "other"])

    def test_overlong_tag_excluded_not_truncated(self):
        merged = tag_merge.merge_tags(
            [], ["x" * 31, "قصير"], "tiktok")
        self.assertEqual(merged, ["قصير"])


if __name__ == "__main__":
    unittest.main()
