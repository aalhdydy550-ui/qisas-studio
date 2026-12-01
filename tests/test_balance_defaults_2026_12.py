#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات افتراضيات Veo المحايدة (ن4 — 2026-12-01).

DEFAULT_BALANCE وDEFAULT_RENEWS هما None («غير مضبوط») بدل
أرقام المالك؛ ورصيد غير مضبوط يرفض الحساب برسالة صريحة،
وتاريخ تجديد غير مضبوط يُعرض «غير مضبوط» بلا مقارنة معه.

تعمل بـ `python3 -m unittest discover -s tests -v`.
حسابات بحتة بتواريخ ثابتة — بلا شبكة وبلا ملفات.
"""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import accounts
from lib import balance

TODAY = datetime.date(2026, 11, 22)
UNSET_MSG = "لم تُسجَّل قراءة رصيد بعد"


class TestNeutralDefaults(unittest.TestCase):
    def test_defaults_are_none_not_owner_numbers(self):
        self.assertIsNone(balance.DEFAULT_BALANCE)
        self.assertIsNone(balance.DEFAULT_RENEWS)

    def test_no_owner_numbers_in_balance_module_docstring(self):
        self.assertNotIn("750", balance.__doc__)
        self.assertNotIn("2026-12-13", balance.__doc__)


class TestForecastWithUnsetValues(unittest.TestCase):
    def test_unset_balance_raises_with_unset_message(self):
        with self.assertRaises(ValueError) as cm:
            balance.forecast(None, "2026-12-13", 100, 140,
                             today=TODAY)
        self.assertIn(UNSET_MSG, str(cm.exception))

    def test_unset_balance_and_unset_renews_raises(self):
        with self.assertRaises(ValueError) as cm:
            balance.forecast(None, None, 100, 140, today=TODAY)
        self.assertIn(UNSET_MSG, str(cm.exception))

    def test_unset_renews_still_forecasts_days_from_real_balance(self):
        out = balance.forecast(680, None, 100, 140, today=TODAY)
        self.assertEqual(out["balance_units"], 680)
        self.assertIsNone(out["renews"])
        self.assertIsNone(out["days_to_renew"])
        # «كم يوم يكفي» يُحسب من الرصيد الحقيقي وحده.
        self.assertAlmostEqual(out["days_avg"], 680 / 120.0, places=1)
        self.assertIn("غير مضبوط", out["recommendation"])
        self.assertNotIn("2026-12-13", out["recommendation"])

    def test_format_forecast_unset_renews_shows_unset(self):
        out = balance.forecast(680, None, 100, 140, today=TODAY)
        text = balance.format_forecast(out)
        self.assertIn("680", text)
        self.assertIn("غير مضبوط", text)
        self.assertNotIn("2026-12-13", text)
        self.assertNotIn("None", text)

    def test_format_forecast_unset_balance_shows_unset_message(self):
        text = balance.format_forecast({"balance_units": None,
                                        "renews": None,
                                        "updated_at": None})
        self.assertIn(UNSET_MSG, text)
        self.assertNotIn("يكفي", text)


class TestCheckCapWithUnsetBalance(unittest.TestCase):
    def test_cap_only_checks_cap_not_balance(self):
        ok, reason = balance.check_cap(120, {"cap_units": 200})
        self.assertTrue(ok)
        self.assertIn("ضمن السقف", reason)
        self.assertIn("غير مضبوط", reason)
        self.assertNotIn("ضمن السقف والرصيد", reason)

    def test_cap_only_still_refuses_over_cap(self):
        ok, reason = balance.check_cap(120, {"cap_units": 100})
        self.assertFalse(ok)
        self.assertIn("يتجاوز سقف", reason)

    def test_balance_only_checks_balance_not_cap(self):
        ok, reason = balance.check_cap(120, {"balance_units": 680})
        self.assertTrue(ok)
        self.assertIn("ضمن الرصيد", reason)
        self.assertNotIn("ضمن السقف والرصيد", reason)

    def test_neither_cap_nor_balance_stays_honest(self):
        ok, reason = balance.check_cap(120, {})
        self.assertTrue(ok)
        self.assertIn("لم يُفحص", reason)


class TestAccountsWithUnsetValues(unittest.TestCase):
    def test_explicit_none_balance_warns_unset(self):
        cfg = {"veo": {"balance_units": None,
                       "renews": "2026-12-13"}}
        c = accounts.check_veo_balance(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")
        self.assertIn("غير مضبوط", c["detail"])
        self.assertIn(UNSET_MSG, c["detail"])
        self.assertNotIn("750", c["detail"])

    def test_missing_renews_shows_unset_not_owner_date(self):
        fresh = (datetime.datetime.now(datetime.timezone.utc)
                 - datetime.timedelta(hours=1)).isoformat()
        cfg = {"veo": {"balance_units": 680,
                       "daily_cost_min": 100,
                       "daily_cost_max": 140,
                       "updated_at": fresh}}
        c = accounts.check_veo_balance(cfg, today=TODAY)
        self.assertTrue(c["ok"])
        self.assertIn("680", c["detail"])
        self.assertIn("غير مضبوط", c["detail"])
        self.assertNotIn("2026-12-13", c["detail"])
        self.assertNotIn("None", c["detail"])


if __name__ == "__main__":
    unittest.main()
