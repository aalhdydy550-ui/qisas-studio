#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس تغطية المساعدة العربية (lib.help_ar) — جولة إصلاح 2026-12-01 (ن1).

يقرأ الأوامر العلوية الحية من مخطط `studio.py schema` (أو من مخرجات
`--help` عند تعذّره) ويؤكد أن كل أمر منها موجود في `help_ar.COMMANDS`،
حتى لا تتجمد `help-ar` مجددًا عند أي جولة تضيف أمرًا.

قراءة فقط: لا يعدّل أي ملف، ولا شبكة — استدعاء محلي لـ `studio.py`.
"""
import json
import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import help_ar

STUDIO_PY = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "studio.py")


def live_commands():
    """الأوامر العلوية الحية من المخطط، مع بديل من مخرجات --help."""
    try:
        out = subprocess.run(
            [sys.executable, STUDIO_PY, "schema"],
            capture_output=True, text=True, timeout=120, check=True)
        data = json.loads(out.stdout)
        names = [c["name"] for c in data["commands"]]
        if names:
            return sorted(set(names))
    except Exception:
        pass
    out = subprocess.run(
        [sys.executable, STUDIO_PY, "--help"],
        capture_output=True, text=True, timeout=120, check=True)
    groups = re.findall(r"\{([^{}]+)\}", out.stdout)
    biggest = max(groups, key=len)
    return sorted(set(c.strip() for c in biggest.split(",")))


def covered_top_levels():
    """الأوامر العلوية المغطاة في COMMANDS.

    إدخال «queue add» يغطي الأمر العلوي «queue»، وإدخال
    «run --demo» يغطي «run» — التغطية باسم الأمر أو ببدايته
    متبوعة بمسافة.
    """
    tops = set()
    for name, _desc, _example in help_ar.COMMANDS:
        tops.add(name.split()[0])
    return tops


class TestHelpArCoverage(unittest.TestCase):
    def test_every_live_command_covered(self):
        live = live_commands()
        self.assertTrue(live, "لم تُقرأ أي أوامر حية من المخطط")
        covered = covered_top_levels()
        missing = [c for c in live if c not in covered]
        self.assertEqual(
            missing, [],
            "أوامر حية غائبة من help_ar.COMMANDS: %s "
            "(أضفها إلى lib/help_ar.py قبل الدفع)" % ", ".join(missing))

    def test_no_stale_entries(self):
        live = set(live_commands())
        stale = sorted(
            name for name, _d, _e in help_ar.COMMANDS
            if name.split()[0] not in live)
        self.assertEqual(
            stale, [],
            "إدخالات في help_ar.COMMANDS لأوامر لم تعد حية: %s"
            % ", ".join(stale))

    def test_no_duplicate_entry_names(self):
        names = [name for name, _d, _e in help_ar.COMMANDS]
        dupes = sorted(set(n for n in names if names.count(n) > 1))
        self.assertEqual(dupes, [], "أسماء مكررة في COMMANDS: %s"
                         % ", ".join(dupes))

    def test_doctor_count_matches_live(self):
        desc = dict((n, d) for n, d, _e in help_ar.COMMANDS)["doctor"]
        # جولة أنماط Mimvox (W5): بوابة العتاد +1 → 40 فحصًا في JSON
        # (36 أساسية: 35 في run_checks + الترخيص، + 4 فحوص مضيف).
        self.assertIn("40", desc, "وصف doctor يجب أن يذكر 40 فحصًا (الحي)")
        self.assertNotIn("28 فحصًا", desc)

    def test_every_live_command_has_standalone_entry(self):
        """مدخل مستقل (اسم كامل بلا مسافة) لكل أمر حي.

        التغطية ببداية الاسم وحدها لا تكفي: إدخال «queue add» يغطي
        «queue» في test_every_live_command_covered لكنه لا يعطي
        الأمر مدخلًا مستقلًا يصل إليه القارئ مباشرةً في help-ar —
        فكل أمر حي يجب أن يظهر باسمه الكامل وحده في COMMANDS.
        """
        live = live_commands()
        self.assertTrue(live, "لم تُقرأ أي أوامر حية من المخطط")
        exact = set(
            name for name, _d, _e in help_ar.COMMANDS if " " not in name)
        missing = [c for c in live if c not in exact]
        self.assertEqual(
            missing, [],
            "أوامر حية بلا مدخل مستقل في help_ar.COMMANDS: %s "
            "(أضف مدخلًا باسمه الكامل إلى lib/help_ar.py قبل الدفع)"
            % ", ".join(missing))


if __name__ == "__main__":
    unittest.main()
