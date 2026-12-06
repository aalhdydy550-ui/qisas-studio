#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عدّاد doctor البشري (ن8 — 2026-12-01).

سطر النتيجة يحمل العدّاد الإجمالي الحقيقي للفحوصات
المقيَّمة (ناجحة/كلية) في الفروع الثلاثة — نجاح وتحذيرات
وأخطاء — دون تغيير منطق PASS/FAIL. فحوص المضيف الأربع
تُلحق بالتقرير الرئيسي (فيه فحص الترخيص) فتكون «39/39»
حقيقية (34 أساسية + ترخيص + 4 مضيف، بعد جولة أنماط
المشاريع v0.1.68)؛ وأقسام --accounts و--llm (بلا ترخيص)
تبقى بعدّادها الخاص. بلا شبكة: فحوص المضيف تُحقن أو تُحاكى.

تعمل بـ `python3 -m unittest discover -s tests -v`.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import doctor


def _check(name, ok=True, level="error"):
    return {"name": name, "ok": ok, "level": level,
            "detail": "تفصيل", "fix": ""}


def _host_checks(ok=True):
    return [_check("الشبكة (اتصال إنترنت)", ok=ok, level="warn"),
            _check("مساحة القرص", ok=ok, level="warn"),
            _check("أداة المضيف melt/MLT", ok=ok, level="warn"),
            _check("أداة المضيف Piper", ok=ok, level="warn")]


class TestCounterBranches(unittest.TestCase):
    def test_success_branch_carries_total_counter(self):
        checks = [_check("أ"), _check("ب"), _check("ج")]
        text, errors, warnings = doctor.format_report(checks)
        self.assertEqual((errors, warnings), (0, 0))
        self.assertIn("النتيجة: 3/3 فحصًا سليمًا — النظام جاهز", text)

    def test_warnings_branch_carries_total_counter(self):
        checks = [_check("أ"), _check("ب"),
                  _check("ج", ok=False, level="warn")]
        text, errors, warnings = doctor.format_report(checks)
        self.assertEqual((errors, warnings), (0, 1))
        self.assertIn("النتيجة: 2/3 فحصًا سليمًا", text)
        self.assertIn("1 تحذير", text)
        self.assertIn("التجربة جاهزة", text)

    def test_failure_branch_carries_counter_and_never_claims_success(self):
        checks = [_check("س", ok=False, level="error")]
        text, errors, _ = doctor.format_report(checks)
        self.assertEqual(errors, 1)
        self.assertNotIn("كل الفحوصات سليمة", text)
        self.assertIn("النتيجة: 0/1 فحصًا سليمًا", text)
        self.assertIn("خطأ أساسي", text)


class TestHostChecksCounter(unittest.TestCase):
    def test_main_report_with_injected_host_checks_is_39_of_39(self):
        # جولة أنماط المشاريع v0.1.68: 29 + 5 فحوصات تغطية = 34
        # أساسية؛ + ترخيص + 4 مضيف = 39.
        base = [_check("فحص %02d" % i) for i in range(34)]
        base.append(_check("الترخيص (license)"))
        text, errors, warnings = doctor.format_report(
            base, host_checks=_host_checks())
        self.assertEqual((errors, warnings), (0, 0))
        self.assertEqual(text.count("[PASS]"), 39)
        self.assertIn("النتيجة: 39/39 فحصًا سليمًا — النظام جاهز",
                      text)

    def test_host_warning_counts_in_warnings_branch(self):
        base = [_check("فحص %02d" % i) for i in range(34)]
        base.append(_check("الترخيص (license)"))
        host = _host_checks()
        host[0] = _check("الشبكة (اتصال إنترنت)", ok=False,
                         level="warn")
        text, errors, warnings = doctor.format_report(
            base, host_checks=host)
        self.assertEqual((errors, warnings), (0, 1))
        self.assertIn("النتيجة: 38/39 فحصًا سليمًا", text)

    def test_host_checks_auto_evaluated_for_main_report_only(self):
        base = [_check("فحص %02d" % i) for i in range(34)]
        base.append(_check("الترخيص (license)"))
        with mock.patch.object(doctor, "run_host_checks",
                               return_value=_host_checks()) as run:
            text, _, _ = doctor.format_report(base)
        run.assert_called_once_with()
        self.assertIn("النتيجة: 39/39 فحصًا سليمًا — النظام جاهز",
                      text)

    def test_sections_without_license_do_not_run_host_checks(self):
        # قسم --accounts (5 فحوصات) وقسم --llm: بعدّادهما الخاص
        # وبلا أي تقييم لفحوص المضيف.
        acc = [_check("فحص حساب %d" % i) for i in range(5)]
        with mock.patch.object(
                doctor, "run_host_checks",
                side_effect=AssertionError("must not run")):
            text, errors, warnings = doctor.format_report(acc)
        self.assertEqual((errors, warnings), (0, 0))
        self.assertIn("النتيجة: 5/5 فحصًا سليمًا — النظام جاهز",
                      text)


if __name__ == "__main__":
    unittest.main()
