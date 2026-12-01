#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس أرقام الوثائق: أي انحراف بين الأرقام الحية (النسخة + الأوامر
+ الاختبارات + فحوصات doctor) وما هو مكتوب في الوثائق الأربع يكسر
المجموعة حتى يُعاد تشغيل المزامنة
(``python3 scripts/sync_doc_numbers.py --write``).

قراءة فقط: يشغّل السكربت بوضع ``--check`` كعملية فرعية ولا يكتب
شيئًا. على غرار ``test_version_is_0143`` الذي يثبّت النسخة.
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "sync_doc_numbers.py")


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
