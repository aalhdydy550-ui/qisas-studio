#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس أرقام الوثائق: أي انحراف بين الأرقام الحية (النسخة + الأوامر
+ الاختبارات + فحوصات doctor) وما هو مكتوب في الوثائق الخمس يكسر
المجموعة حتى يُعاد تشغيل المزامنة
(``python3 scripts/sync_doc_numbers.py --write``).

قراءة فقط: يشغّل السكربت بوضع ``--check`` كعملية فرعية ولا يكتب
شيئًا. على غرار ``test_version_is_0143`` الذي يثبّت النسخة.

واختبارات وحدة للعدّاد الساكن (``count_tests_static``) على مصادر
اصطناعية — بلا اعتماد على حالة الوثائق الحية.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "sync_doc_numbers.py")

_spec = importlib.util.spec_from_file_location(
    "sync_doc_numbers", SCRIPT)
sync_doc_numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sync_doc_numbers)


class TestDocNumbers(unittest.TestCase):
    def test_doc_numbers_in_sync(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "--check"],
            cwd=ROOT, capture_output=True, text=True, timeout=600,
        )
        self.assertEqual(
            proc.returncode, 0,
            "أرقام الوثائق منحرفة عن الواقع الحيّ — شغّل:\n"
            "  python3 scripts/sync_doc_numbers.py --write\n"
            "ثم أعد تشغيل الاختبار.\n"
            "مخرجات --check:\n%s\n%s" % (proc.stdout, proc.stderr),
        )
        # حراسة الأنماط (إصلاح 15 ديسمبر 2026): كل قاعدة مزامنة
        # يجب أن تطابق موضع «الحالي» في ملفها فعلًا (قاعدة ميتة
        # تعني رقمًا ينحرف صامتًا)، وألا تطابق أرقامًا تاريخية
        # (الأنماط العامة القديمة كانت تعيد كتابتها).
        numbers = {"version": "0.2.1", "commands": 999,
                   "tests": 8888, "test_studio": 777,
                   "doctor": 66, "date": "2026-12-14"}
        paths = {"README.md": "README.md",
                 "README-AR.md": "README-AR.md",
                 "README_EN.md": "README_EN.md",
                 "getting-started.md": "docs/getting-started.md",
                 "getting-started-en.md":
                     "docs/getting-started-en.md"}
        historical = [
            "كان الاستوديو 178 أمرًا و39 فحصًا في جولة سابقة.",
            "The tool had 152 top-level commands; "
            "suite **4997/4997** then.",
            "Doctor: **39/39** checks passing (historical).",
        ]
        for name, rules in sync_doc_numbers.rules_for(
                numbers).items():
            with open(os.path.join(ROOT, paths[name]),
                      encoding="utf-8") as handle:
                text = handle.read()
            for rule in rules:
                self.assertTrue(
                    rule[1].search(text),
                    "قاعدة مزامنة ميتة في %s: %s" % (name, rule[0]))
                for sample in historical:
                    self.assertIsNone(
                        rule[1].search(sample),
                        "قاعدة %s في %s تمس رقمًا تاريخيًا: %s"
                        % (rule[0], name, sample))


class TestStaticTestCounter(unittest.TestCase):
    """العدّاد الساكن على مصادر اصطناعية — بلا اعتماد على الوثائق الحية."""

    def _write(self, directory, name, source):
        path = os.path.join(directory, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(source)
        return path

    def test_inherited_method_counts_once_per_concrete_subclass(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._write(tmp, "test_synth.py",
                        "import unittest\n"
                        "\n"
                        "class Base(unittest.TestCase):\n"
                        "    def test_shared(self):\n"
                        "        pass\n"
                        "\n"
                        "class ChildA(Base):\n"
                        "    pass\n"
                        "\n"
                        "class ChildB(Base):\n"
                        "    pass\n")
            total, _single = sync_doc_numbers.count_tests_static(tmp)
            # الأساسي نفسه (1) + كل فرعي يرث الطريقة (1 + 1).
            self.assertEqual(total, 3)

    def test_inherited_method_from_another_test_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._write(tmp, "test_base.py",
                        "import unittest\n"
                        "\n"
                        "class Base(unittest.TestCase):\n"
                        "    def test_shared(self):\n"
                        "        pass\n")
            self._write(tmp, "test_synth.py",
                        "from test_base import Base\n"
                        "\n"
                        "class Child(Base):\n"
                        "    pass\n")
            total, _single = sync_doc_numbers.count_tests_static(tmp)
            # الأساسي في وحدته (1) + الفرعي في وحدته (1).
            self.assertEqual(total, 2)

    def test_non_test_method_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._write(tmp, "test_synth.py",
                        "import unittest\n"
                        "\n"
                        "class Only(unittest.TestCase):\n"
                        "    def test_real(self):\n"
                        "        pass\n"
                        "\n"
                        "    def helper(self):\n"
                        "        pass\n"
                        "\n"
                        "class Helper:\n"
                        "    def test_not_a_case(self):\n"
                        "        pass\n")
            total, _single = sync_doc_numbers.count_tests_static(tmp)
            # طريقة test* واحدة في صنف TestCase؛ طريقة المساعدة
            # وصنف غير-TestCase لا يُعدّان.
            self.assertEqual(total, 1)

    def test_file_without_classes_counts_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._write(tmp, "test_synth.py",
                        "def helper():\n"
                        "    return 1\n")
            total, _single = sync_doc_numbers.count_tests_static(tmp)
            self.assertEqual(total, 0)

    def test_single_test_studio_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._write(tmp, "test_studio.py",
                        "import unittest\n"
                        "\n"
                        "class Studio(unittest.TestCase):\n"
                        "    def test_one(self):\n"
                        "        pass\n"
                        "\n"
                        "    def test_two(self):\n"
                        "        pass\n")
            total, single = sync_doc_numbers.count_tests_static(tmp)
            self.assertEqual(total, 2)
            self.assertEqual(single, 2)


if __name__ == "__main__":
    unittest.main()
