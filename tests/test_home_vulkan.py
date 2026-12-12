# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات Mesa Vulkan المنزلي (lib/home_vulkan.py — حل دائم
2026-12-12): VK_ICD_FILENAMES يُضبط على الـICD المنزلي عند
وجود ملفاته، والبيئة لا تتغير عند غيابها."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import home_vulkan


class TestHomeVulkan(unittest.TestCase):
    def _make_home(self, d, icd=True, lib=True):
        home = os.path.join(d, "mesa")
        lib_dir = os.path.join(
            home, "usr", "lib", "x86_64-linux-gnu")
        os.makedirs(lib_dir)
        if icd:
            with open(os.path.join(home, "lvp_icd.json"), "w",
                      encoding="utf-8") as f:
                f.write("{}\n")
        if lib:
            with open(os.path.join(lib_dir, "libvulkan_lvp.so"),
                      "w", encoding="utf-8") as f:
                f.write("x")
        return home

    def test_env_set_when_home_files_present(self):
        with tempfile.TemporaryDirectory() as d:
            home = self._make_home(d)
            with mock.patch.dict(os.environ,
                                 {"STUDIO_MESA_HOME": home}):
                env = home_vulkan.vulkan_env({"PATH": "/usr/bin"})
            self.assertEqual(env["VK_ICD_FILENAMES"],
                             os.path.join(home, "lvp_icd.json"))
            self.assertTrue(env["LD_LIBRARY_PATH"].startswith(
                os.path.join(home, "usr", "lib",
                             "x86_64-linux-gnu")))
            self.assertEqual(env["PATH"], "/usr/bin")

    def test_env_unchanged_when_home_missing(self):
        with tempfile.TemporaryDirectory() as d:
            home = self._make_home(d, icd=False, lib=False)
            with mock.patch.dict(os.environ,
                                 {"STUDIO_MESA_HOME": home}):
                env = home_vulkan.vulkan_env({"PATH": "/usr/bin"})
            self.assertEqual(env, {"PATH": "/usr/bin"})

    def test_env_unchanged_when_one_leg_missing(self):
        with tempfile.TemporaryDirectory() as d:
            home = self._make_home(d, lib=False)
            with mock.patch.dict(os.environ,
                                 {"STUDIO_MESA_HOME": home}):
                self.assertIsNone(home_vulkan.icd_path())
                env = home_vulkan.vulkan_env({})
            self.assertNotIn("VK_ICD_FILENAMES", env)

    def test_ld_library_path_prepends_existing(self):
        with tempfile.TemporaryDirectory() as d:
            home = self._make_home(d)
            with mock.patch.dict(os.environ,
                                 {"STUDIO_MESA_HOME": home}):
                env = home_vulkan.vulkan_env(
                    {"LD_LIBRARY_PATH": "/opt/mlt/lib"})
            self.assertTrue(
                env["LD_LIBRARY_PATH"].endswith(":/opt/mlt/lib"))


if __name__ == "__main__":
    unittest.main()
