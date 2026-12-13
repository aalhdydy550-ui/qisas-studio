#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تجربة مستخدم `balance` (2026-12-13).

افتراضيات التكلفة على تسعيرة Veo Lite المعتمدة (10–50)،
وتحذير عمر واحد لا مكرر، وتوصية مشروطة صراحةً حين يكون
الرقم أقدم من 7 أيام أو مجهول العمر.
"""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import balance

NOW = datetime.datetime.now(datetime.timezone.utc)
TODAY = NOW.date()
RENEWS = (TODAY + datetime.timedelta(days=30)).isoformat()


class TestBalanceUx(unittest.TestCase):
    def test_default_cost_is_lite_pricing(self):
        self.assertEqual(balance.DEFAULT_COST_MIN, 10)
        self.assertEqual(balance.DEFAULT_COST_MAX, 50)

    def test_old_balance_single_warning_conditional(self):
        old = (NOW - datetime.timedelta(days=21)).isoformat()
        out = balance.forecast(680, RENEWS, 10, 50,
                               today=TODAY, updated_at=old, now=NOW)
        text = balance.format_forecast(out)
        self.assertNotIn("أكثر من 24 ساعة", text)
        self.assertIn("غير موثوق إطلاقًا", text)
        self.assertIn("حسابي فقط على رقم غير موثوق", text)
        self.assertIn("التوصية (مشروطة بتحديث الرقم):", text)

    def test_unknown_age_is_conditional(self):
        out = balance.forecast(680, RENEWS, 10, 50,
                               today=TODAY)
        text = balance.format_forecast(out)
        self.assertIn("التوصية (مشروطة بتحديث الرقم):", text)

    def test_fresh_balance_plain_recommendation(self):
        fresh = (NOW - datetime.timedelta(hours=1)).isoformat()
        out = balance.forecast(680, RENEWS, 10, 50,
                               today=TODAY, updated_at=fresh, now=NOW)
        text = balance.format_forecast(out)
        self.assertIn("التوصية: ", text)
        self.assertNotIn("مشروطة", text)
        self.assertNotIn("غير موثوق", text)


if __name__ == "__main__":
    unittest.main()
