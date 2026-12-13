#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار لجولة تقييم المستخدم الجديد 2026-12-07 — ج3.

`balance --set N` و`balance --cap N` (والمسار القديم
`--balance N`) في نسخة بلا config.yaml أصلًا كانا يفشلان بـ
`[Errno 2] No such file or directory` خام. الآن يُنشأ
config.yaml من المثال المجاور (أو من حد أدنى سليم) ثم يُحفظ.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import balance as balance_lib

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestEnsureConfigFile(unittest.TestCase):
    def test_seeds_from_example_when_present(self):
        with tempfile.TemporaryDirectory() as td:
            shutil.copyfile(os.path.join(STUDIO_DIR, "config.example.yaml"),
                            os.path.join(td, "config.example.yaml"))
            target = os.path.join(td, "config.yaml")
            self.assertTrue(balance_lib.ensure_config_file(target))
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("omniroute:", text)
            # موجودًا لا يعيد الكتابة.
            self.assertFalse(balance_lib.ensure_config_file(target))

    def test_seeded_config_points_at_its_own_tree(self):
        # ج5: النسخة المنسوخة من المثال لا تبقى على مسارات
        # ~/workspace/studio بل تُضبط على مجلدها الفعلي.
        with tempfile.TemporaryDirectory() as td:
            shutil.copyfile(os.path.join(STUDIO_DIR, "config.example.yaml"),
                            os.path.join(td, "config.example.yaml"))
            target = os.path.join(td, "config.yaml")
            balance_lib.ensure_config_file(target)
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("~/workspace/studio", text)
            # runs_dir نسبي لمجلد الاستوديو منذ تدقيق 2026-12-12
            self.assertIn('runs_dir: "runs"', text)

    def test_minimal_seed_without_example(self):
        with tempfile.TemporaryDirectory() as td:
            target = os.path.join(td, "config.yaml")
            self.assertTrue(balance_lib.ensure_config_file(target))
            with open(target, encoding="utf-8") as f:
                self.assertIn("studio", f.read())


class TestSaveVeoValueNoConfig(unittest.TestCase):
    def test_set_creates_config_from_example(self):
        with tempfile.TemporaryDirectory() as td:
            shutil.copyfile(os.path.join(STUDIO_DIR, "config.example.yaml"),
                            os.path.join(td, "config.example.yaml"))
            target = os.path.join(td, "config.yaml")
            self.assertTrue(
                balance_lib.save_veo_value("balance_units", 100, target))
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("veo:", text)
            self.assertIn("balance_units: 100", text)
            # الحفظ الثاني يحدّث لا يكرر القسم.
            balance_lib.save_veo_value("balance_units", 250, target)
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertEqual(text.count("veo:"), 1)
            self.assertIn("balance_units: 250", text)

    def test_cap_creates_config_without_example(self):
        with tempfile.TemporaryDirectory() as td:
            target = os.path.join(td, "config.yaml")
            self.assertTrue(
                balance_lib.save_veo_value("cap_units", 600, target))
            with open(target, encoding="utf-8") as f:
                self.assertIn("cap_units: 600", f.read())

    def test_remove_key_on_missing_config_is_noop_success(self):
        with tempfile.TemporaryDirectory() as td:
            target = os.path.join(td, "config.yaml")
            self.assertTrue(balance_lib.remove_veo_key("cap_units", target))
            self.assertTrue(os.path.isfile(target))


if __name__ == "__main__":
    unittest.main()
