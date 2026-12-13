#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""رسائل خطأ عربية للأوامر الجديدة (إصلاح عيوب 13 ديسمبر 2026).

موجات المسح المتوازية طبعت str(e) خامًا: «[Errno 2] No such
file or directory: 'None'» عند غياب --file، وJSON إنجليزيًا.
_friendly_error يترجم أخطاء الملف/JSON ويترك أخطاء المكتبات
العربية كما هي.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
import studio  # noqa: E402


class TestFriendlyError(unittest.TestCase):
    def test_missing_file_named_in_arabic(self):
        e = FileNotFoundError(2, "No such file", "/x/y.json")
        msg = studio._friendly_error(e)
        self.assertIn("الملف غير موجود", msg)
        self.assertIn("/x/y.json", msg)
        self.assertNotIn("Errno", msg)

    def test_no_file_passed_says_so(self):
        for name in (None, "None"):
            e = FileNotFoundError(2, "No such file", name)
            self.assertIn("يحتاج --file",
                          studio._friendly_error(e))

    def test_json_error_arabic_with_position(self):
        try:
            json.loads("notjson")
        except json.JSONDecodeError as e:
            msg = studio._friendly_error(e)
        self.assertIn("JSON غير صالح", msg)
        self.assertIn("سطر 1", msg)

    def test_json_none_typeerror_arabic(self):
        try:
            json.loads(None)
        except TypeError as e:
            msg = studio._friendly_error(e)
        self.assertIn("قيمة JSON ناقصة", msg)

    def test_arabic_library_error_passes_through(self):
        self.assertEqual(
            studio._friendly_error(ValueError("إجراء مجهول: x")),
            "إجراء مجهول: x")


if __name__ == "__main__":
    unittest.main()
