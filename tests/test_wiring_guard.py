# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حارس التوصيل وعقد steps (lib.wiring_guard).

شجرة اصطناعية مؤقتة للحالات (موصول/ميت/مستثنى صار موصولًا)
+ اختبار حي على الاستوديو نفسه: أي وحدة ميتة جديدة أو مفتاح
steps جديد بلا مستهلك يفشل هنا، والراتشت يضيق في الاتجاهين.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import wiring_guard as wg  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class SyntheticTree(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="wiring-guard-")
        self.addCleanup(shutil.rmtree, self.root, True)
        _write(self.root, "lib/__init__.py", "")
        _write(self.root, "lib/daily.py",
               "def run(result):\n"
               "    result = {'steps': {'initial': {}}}\n"
               "    result['steps']['alpha'] = {'status': 'done'}\n"
               "    result['steps']['beta'] = {}\n"
               "    result['steps'].setdefault('gamma', [])\n"
               "    steps = result['steps']\n"
               "    steps['delta'] = {}\n"
               "    result['steps'].update({'epsilon': {}})\n"
               "    return result\n")
        _write(self.root, "lib/wired_mod.py", "VALUE = 1\n")
        _write(self.root, "lib/lazy_mod.py", "VALUE = 2\n")
        _write(self.root, "lib/path_mod.py", "VALUE = 3\n")
        _write(self.root, "lib/dead_mod.py", "VALUE = 4\n")
        _write(self.root, "lib/mentioned_mod.py",
               '"""يُذكر lib.dead_mod هنا نصيًا فقط."""\nVALUE = 5\n')
        _write(self.root, "studio.py",
               "from lib import wired_mod\n"
               "from lib import daily\n"
               "lazy = _LazyModule('lib.lazy_mod', 'lazy')\n"
               "path = 'path_mod.py'\n"
               "note = 'mentioned_mod يظهر في نص مساعدة فقط'\n"
               "def main(result):\n"
               "    return result['steps']['delta']\n")
        _write(self.root, "tests/test_daily.py",
               "def check(result):\n"
               "    assert result['steps']['alpha']['status']\n"
               "    assert 'initial' in result['steps']\n")

    def test_unwired_detection_forms(self):
        # موصول: استيراد صريح + سلسلة تحميل كسول + اسم ملف بالمسار.
        # ميت: بلا مرجع، ومذكور في docstring/نص مساعدة فقط.
        self.assertEqual(
            wg.unwired_modules(self.root),
            ["dead_mod", "mentioned_mod"])

    def test_ratchet_new_dead_and_now_wired_and_missing(self):
        report = wg.wiring_report(
            self.root,
            allowlist={"dead_mod": "سبب", "wired_mod": "سبب قديم",
                       "gone_mod": "سبب قديم"})
        self.assertFalse(report["ok"])
        self.assertEqual(report["new_dead"], ["mentioned_mod"])
        self.assertEqual(report["allowlist_now_wired"], ["wired_mod"])
        self.assertEqual(report["allowlist_missing"], ["gone_mod"])

    def test_ratchet_ok_when_allowlist_exact(self):
        report = wg.wiring_report(
            self.root,
            allowlist={"dead_mod": "سبب", "mentioned_mod": "سبب"})
        self.assertTrue(report["ok"], report["problems"])
        self.assertEqual(report["unwired"],
                         ["dead_mod", "mentioned_mod"])

    def test_self_import_does_not_wire(self):
        _write(self.root, "lib/dead_mod.py",
               "from lib import dead_mod\nVALUE = dead_mod\n")
        self.assertIn("dead_mod", wg.unwired_modules(self.root))

    def test_steps_contract_forms(self):
        contract = wg.steps_contract(
            self.root,
            exceptions={"beta": "سبب", "gamma": "سبب"})
        self.assertEqual(
            sorted(contract["written"]),
            ["alpha", "beta", "delta", "epsilon", "gamma",
             "initial"])
        # alpha/initial من اختبار daily، delta من مستهلك إنتاجي.
        self.assertEqual(sorted(contract["consumed"]),
                         ["alpha", "delta", "initial"])
        self.assertEqual(contract["unconsumed"],
                         ["beta", "epsilon", "gamma"])
        self.assertEqual(contract["new_unconsumed"], ["epsilon"])
        self.assertFalse(contract["ok"])
        self.assertEqual(
            contract["inner_keys_literal"].get("alpha"), ["status"])

    def test_steps_ratchet_both_ways(self):
        contract = wg.steps_contract(
            self.root,
            exceptions={"beta": "سبب", "gamma": "سبب",
                        "epsilon": "سبب", "alpha": "سبب قديم",
                        "never_written": "سبب قديم"})
        self.assertEqual(contract["new_unconsumed"], [])
        self.assertEqual(contract["exception_now_consumed"], ["alpha"])
        self.assertEqual(contract["exception_not_written"],
                         ["never_written"])
        self.assertFalse(contract["ok"])

    def test_steps_ok_when_exceptions_exact(self):
        contract = wg.steps_contract(
            self.root,
            exceptions={"beta": "سبب", "gamma": "سبب",
                        "epsilon": "سبب"})
        self.assertTrue(contract["ok"], contract["problems"])


class LiveStudio(unittest.TestCase):
    def test_live_wiring_ratchet(self):
        report = wg.wiring_report(ROOT)
        self.assertEqual(report["problems"], [])
        self.assertTrue(report["ok"])
        # الميت المقاس يساوي القائمة الموثقة تمامًا: لا جديد
        # بلا توصيل، ولا بند صار موصولًا وبقي في القائمة.
        self.assertEqual(report["unwired"],
                         sorted(wg.DEAD_ALLOWLIST))
        for name, reason in wg.DEAD_ALLOWLIST.items():
            self.assertTrue(reason.strip(), name)

    def test_live_steps_contract(self):
        contract = wg.steps_contract(ROOT)
        self.assertEqual(contract["problems"], [])
        self.assertTrue(contract["ok"])
        self.assertTrue(contract["written"])
        # مفاتيح أساسية مستهلكة بالاسم فعلًا في اختبارات daily.
        for key in ("produce", "check", "publish", "first_comment"):
            self.assertIn(key, contract["consumed"])
        self.assertEqual(contract["unconsumed"],
                         sorted(wg.STEPS_EXCEPTIONS))
        for key, reason in wg.STEPS_EXCEPTIONS.items():
            self.assertTrue(reason.strip(), key)


if __name__ == "__main__":
    unittest.main()
