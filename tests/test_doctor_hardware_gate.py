#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات بوابة العتاد/الموارد في doctor (جولة أنماط Mimvox،
النمطان #10 و#9 — W5).

بوابة مهذبة مغلقة-عند-الفشل: تسمّي الحد الأدنى والمتاح
بالعربية، وغياب GPU حقيقة لا خطأ بحد ذاته. الرام تُحقن
عبر ملف meminfo مؤقت، والقرص عبر محاكاة shutil.disk_usage،
وGPU عبر محاكاة _gpu_present — بلا اعتماد على آلة المطوّر.
"""
import os
import sys
import tempfile
import unittest
from collections import namedtuple
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import doctor

Usage = namedtuple("Usage", ["total", "used", "free"])

GB = 1024 ** 3


def _meminfo_file(testcase, total_kb):
    """ملف meminfo مؤقت بسطر MemTotal فقط."""
    fd, path = tempfile.mkstemp(prefix="meminfo-", suffix=".txt")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write("MemTotal:       %d kB\n" % total_kb)
        fh.write("MemFree:        1024 kB\n")
    testcase.addCleanup(os.unlink, path)
    return path


def _disk(free_gb):
    """سياق يحاكي shutil.disk_usage بمساحة حرة معطاة."""
    free = int(free_gb * GB)
    return mock.patch.object(
        doctor.shutil, "disk_usage",
        return_value=Usage(total=10 * GB, used=10 * GB - free,
                           free=free))


def _gate(testcase, requirements, ram_kb=8 * 1024 * 1024,
          disk_gb=10.0, gpu=False):
    """بوابة بحقن كامل: رام وقرص وGPU."""
    meminfo = _meminfo_file(testcase, ram_kb)
    with _disk(disk_gb), \
            mock.patch.object(doctor, "_gpu_present",
                              return_value=gpu):
        return doctor.hardware_gate(requirements,
                                    meminfo_path=meminfo,
                                    disk_path="/tmp")


class TestHardwareGateOk(unittest.TestCase):
    def test_enough_resources_passes(self):
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": False})
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["missing"], [])
        self.assertIn("كافية", result["detail"])

    def test_exact_minimums_pass(self):
        # الحد نفسه كافٍ: 4GB رام و1GB قرص بالضبط.
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": False},
                       ram_kb=4 * 1024 * 1024, disk_gb=1.0)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing"], [])

    def test_gpu_absent_is_not_an_error_when_not_required(self):
        # غياب GPU حقيقة لا خطأ — الاستوديو يعمل على CPU.
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": False}, gpu=False)
        self.assertTrue(result["ok"], result)
        self.assertNotIn("gpu", result["missing"])
        self.assertIn("بلا بطاقة رسوميات", result["detail"])

    def test_gpu_present_passes_when_required(self):
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": True}, gpu=True)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["missing"], [])


class TestHardwareGateFail(unittest.TestCase):
    def test_ram_below_minimum_fails_politely_in_arabic(self):
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": False},
                       ram_kb=int(3.9 * 1024 * 1024))
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["verdict"], "fail")
        self.assertIn("ram", result["missing"])
        # الرسالة تسمّي الحد الأدنى والمتاح حرفيًا.
        self.assertIn("يحتاج 4.0 GB رام على الأقل — المتاح 3.9 GB",
                      result["detail"])

    def test_disk_below_minimum_fails_politely_in_arabic(self):
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": False}, disk_gb=0.5)
        self.assertFalse(result["ok"], result)
        self.assertIn("disk", result["missing"])
        self.assertIn("يحتاج 1.0 GB مساحة حرة على الأقل — "
                      "المتاح 0.5 GB", result["detail"])

    def test_gpu_required_but_absent_fails(self):
        result = _gate(self, {"min_ram_gb": 4, "min_disk_gb": 1,
                              "needs_gpu": True}, gpu=False)
        self.assertFalse(result["ok"], result)
        self.assertIn("gpu", result["missing"])
        self.assertIn("بطاقة رسوميات", result["detail"])

    def test_unreadable_meminfo_is_fail_closed(self):
        # قيمة لا يمكن قياسها تُعامل كمفقودة حتى يُتحقق منها.
        with _disk(10.0), \
                mock.patch.object(doctor, "_gpu_present",
                                  return_value=False):
            result = doctor.hardware_gate(
                {"min_ram_gb": 4, "min_disk_gb": 1,
                 "needs_gpu": False},
                meminfo_path="/tmp/no-such-meminfo-xyz",
                disk_path="/tmp")
        self.assertFalse(result["ok"], result)
        self.assertIn("ram", result["missing"])
        self.assertIn("تعذّر قراءة", result["detail"])

    def test_multiple_missing_listed_together(self):
        result = _gate(self, {"min_ram_gb": 16, "min_disk_gb": 5,
                              "needs_gpu": True},
                       ram_kb=8 * 1024 * 1024, disk_gb=1.0,
                       gpu=False)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["missing"], ["ram", "disk", "gpu"])


class TestHardwareGateCheckWiring(unittest.TestCase):
    def test_gate_check_is_warn_not_error(self):
        # تحذير دائمًا: ضعف الجهاز لا يُسقط `doctor` في CI.
        result = doctor._hardware_gate_check()
        self.assertEqual(result["name"], doctor.HARDWARE_GATE_NAME)
        self.assertEqual(result["level"], "warn")
        self.assertIn("ok", result)
        self.assertIn("detail", result)
        self.assertIn("fix", result)

    def test_gate_check_live_machine_is_well_formed(self):
        # دخان حي على هذه الآلة (7.7GB رام، ~98GB حرة):
        # البنية سليمة والمستوى تحذير مهما كانت النتيجة.
        result = doctor._hardware_gate_check()
        self.assertEqual(result["level"], "warn")
        self.assertTrue(result["detail"])
        if result["ok"]:
            self.assertEqual(result["fix"], "")
        else:
            self.assertTrue(result["fix"])

    def test_run_checks_now_35_including_hardware_gate(self):
        # بوابة العتاد (W5، جولة أنماط Mimvox): +1 فحص موارد = 35 — تغيير مقصود.
        checks = doctor.run_checks({})
        self.assertEqual(len(checks), 35)
        names = [c["name"] for c in checks]
        self.assertIn(doctor.HARDWARE_GATE_NAME, names)
        gate = [c for c in checks
                if c["name"] == doctor.HARDWARE_GATE_NAME][0]
        self.assertEqual(gate["level"], "warn")

    def test_llm_checks_still_6(self):
        # قسم LLM لم يتغير — الفحص الجديد في doctor الأساسية فقط.
        self.assertEqual(len(doctor.run_llm_checks()), 6)


if __name__ == "__main__":
    unittest.main()
