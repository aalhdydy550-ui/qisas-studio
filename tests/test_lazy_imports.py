#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار بند UX 7: استيراد كسول في studio.py.

استيراد studio وحده لا يستورد وحدات lib الثقيلة ولا
urllib.request (عدا lib.thumbnail: افتراضيات cmd_thumbnail
تلمس ثوابته وقت التعريف)؛ وأول لمس يستورد الوحدة الحقيقية
ويستبدل الوكيل بها فتعمل الهوية والـmonkeypatch كما قبل.
الفحص في عملية فرعية نظيفة حتى لا تلوثه استيرادات الاختبارات.
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run(code):
    env = dict(os.environ)
    env.pop("PYTHONNOUSERSITE", None)
    env["STUDIO_ENV_RESTORED"] = "1"
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=env,
        capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


class TestLazyImports(unittest.TestCase):
    def test_import_studio_loads_no_heavy_libs(self):
        out = _run(
            "import studio, sys\n"
            "loaded = sorted(m for m in sys.modules\n"
            "                if m.startswith('lib.'))\n"
            "print(loaded)\n"
            "print('urllib.request' in sys.modules)\n")
        self.assertEqual(out.splitlines()[0], "['lib.thumbnail']")
        self.assertEqual(out.splitlines()[1], "False")

    def test_first_touch_loads_real_module_and_rebinds(self):
        out = _run(
            "import studio, sys\n"
            "print(repr(studio.job_registry_lib))\n"
            "fn = studio.job_registry_lib.list_jobs\n"
            "import lib.job_registry as real\n"
            "print(studio.job_registry_lib is real)\n"
            "print(fn is real.list_jobs)\n")
        lines = out.splitlines()
        self.assertIn("not loaded", lines[0])
        self.assertEqual(lines[1:], ["True", "True"])

    def test_urllib_lazy_and_patchable_shape(self):
        out = _run(
            "import studio\n"
            "req = studio.urllib.request.Request\n"
            "import urllib.request\n"
            "print(req is urllib.request.Request)\n"
            "print(studio.urllib is __import__('urllib'))\n")
        self.assertEqual(out.splitlines(), ["True", "True"])

    def test_setattr_delegates_to_real_module(self):
        # patch.object(studio.<lib>, ...) يعتمد على هذا التفويض.
        out = _run(
            "import studio\n"
            "studio.help_ar.marker_xyz = 7\n"
            "import lib.help_ar as real\n"
            "print(real.marker_xyz)\n"
            "del studio.help_ar.marker_xyz\n"
            "print(hasattr(real, 'marker_xyz'))\n")
        self.assertEqual(out.splitlines(), ["7", "False"])

    def test_unknown_command_still_suggests(self):
        env = dict(os.environ)
        env.pop("PYTHONNOUSERSITE", None)
        env["STUDIO_ENV_RESTORED"] = "1"
        result = subprocess.run(
            [sys.executable, "studio.py", "statsu"], cwd=ROOT,
            env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 2)
        self.assertIn("غير معروف", result.stderr)
        self.assertIn("status", result.stderr)


if __name__ == "__main__":
    unittest.main()
