#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار لجولة تقييم المستخدم الجديد 2026-12-07 — ج6.

فحص `doctor` «مفاتيح الإعداد» كان يحذّر كذبًا من مفاتيح `veo`
الافتراضية الخاصة بالاستوديو نفسه (`renews` و`daily_cost_min`
و`daily_cost_max`) — لأن المكمّل اليدوي في `_known_config_keys`
نسيها، والمثال بلا قسم `veo` إطلاقًا. الآن: كل مفتاح في
`DEFAULTS` (مسطحًا) يجب أن يكون معروفًا لدى الفحص.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio
from lib import doctor


def _flatten(cfg):
    keys = set()
    for key, value in cfg.items():
        keys.add(str(key))
        if isinstance(value, dict):
            for sub in value:
                keys.add("%s.%s" % (key, sub))
    return keys


class TestDoctorKnownKeysCoverDefaults(unittest.TestCase):
    def test_every_default_key_is_known(self):
        known = doctor._known_config_keys()
        unknown = sorted(_flatten(studio.DEFAULTS) - known)
        self.assertEqual(unknown, [])

    def test_config_keys_check_passes_on_defaults(self):
        result = doctor._config_keys_check(studio.DEFAULTS)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["level"], "warn")

    def test_veo_keys_known(self):
        known = doctor._known_config_keys()
        for key in ("veo", "veo.balance_units", "veo.renews",
                    "veo.daily_cost_min", "veo.daily_cost_max",
                    "veo.cap_units", "veo.updated_at"):
            self.assertIn(key, known)

    def test_real_typo_still_flagged(self):
        cfg = dict(studio.DEFAULTS)
        cfg["veo"] = dict(cfg["veo"])
        cfg["veo"]["balanc_units"] = 5  # خطأ مطبعي مقصود
        result = doctor._config_keys_check(cfg)
        self.assertFalse(result["ok"])
        self.assertIn("balanc_units", result["detail"])


if __name__ == "__main__":
    unittest.main()
