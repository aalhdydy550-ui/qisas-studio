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
        self.shapes = {
            "alpha": wg._dict_shape({"status": "str"}),
            "beta": wg._dict_shape({}),
            "gamma": {"type": "list"},
            "delta": wg._dict_shape({}),
            "epsilon": wg._dict_shape({}),
            "initial": wg._dict_shape({}),
        }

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
            exceptions={"beta": "سبب", "gamma": "سبب"},
            shapes=self.shapes)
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
                        "never_written": "سبب قديم"},
            shapes=self.shapes)
        self.assertEqual(contract["new_unconsumed"], [])
        self.assertEqual(contract["exception_now_consumed"], ["alpha"])
        self.assertEqual(contract["exception_not_written"],
                         ["never_written"])
        self.assertFalse(contract["ok"])

    def test_steps_ok_when_exceptions_exact(self):
        contract = wg.steps_contract(
            self.root,
            exceptions={"beta": "سبب", "gamma": "سبب",
                        "epsilon": "سبب"},
            shapes=self.shapes)
        self.assertTrue(contract["ok"], contract["problems"])


class StaticShapeGate(unittest.TestCase):
    def setUp(self):
        SyntheticTree.setUp(self)

    def _contract(self, daily_text, shapes):
        _write(self.root, "lib/daily.py", daily_text)
        return wg.steps_contract(
            self.root,
            exceptions={"alpha": "سبب", "beta": "سبب",
                        "gamma": "سبب"},
            shapes=shapes)

    def test_literal_unknown_and_missing_required(self):
        # حادثة SFX ساكنًا: مفتاح داخلي خارج المخطط وكتابة
        # حرفية ناقصة مطلوبًا يُكشفان معًا.
        contract = self._contract(
            "def run(result):\n"
            "    result['steps']['alpha'] = {'kind': 'x'}\n"
            "    result['steps']['beta'] = {}\n"
            "    result['steps']['gamma'] = []\n",
            {"alpha": wg._dict_shape({"status": "str"}),
             "beta": wg._dict_shape({"detail_ar": "str"}),
             "gamma": {"type": "list"}})
        self.assertFalse(contract["ok"])
        joined = "\n".join(contract["shape_violations"])
        self.assertIn("'kind'", joined)
        self.assertIn("ناقصة مطلوبًا 'status'", joined)
        self.assertIn("ناقصة مطلوبًا 'detail_ar'", joined)

    def test_nested_and_append_item_literals(self):
        contract = self._contract(
            "def run(result):\n"
            "    result['steps']['alpha'] = {'status': 'x'}\n"
            "    result['steps']['alpha']['bogus'] = 1\n"
            "    result['steps'].setdefault('gamma', [])"
            ".append({'kind': 'hook_impact'})\n",
            {"alpha": wg._dict_shape({"status": "str"}),
             "gamma": {"type": "list",
                       "items": wg._item_shape(
                           {"event": "str"})}})
        joined = "\n".join(contract["shape_violations"])
        self.assertIn("متداخلة", joined)
        self.assertIn("'bogus'", joined)
        self.assertIn("مفتاح عنصر خارج المخطط 'kind'", joined)
        self.assertIn("عنصر حرفي ناقص مطلوبًا 'event'", joined)

    def test_shape_ratchet_both_ways(self):
        # مكتوب بلا مخطط + مخطط لم يعد يُكتب = مشكلتان.
        contract = self._contract(
            "def run(result):\n"
            "    result['steps']['alpha'] = {'status': 'x'}\n"
            "    result['steps']['beta'] = {}\n",
            {"alpha": wg._dict_shape({"status": "str"}),
             "stale_key": wg._dict_shape({})})
        self.assertEqual(contract["steps_without_shape"],
                         ["beta"])
        self.assertEqual(contract["shapes_not_written"],
                         ["stale_key"])
        self.assertFalse(contract["ok"])

    def test_literal_wrong_value_type(self):
        contract = self._contract(
            "def run(result):\n"
            "    result['steps']['alpha'] = 'نص'\n",
            {"alpha": wg._dict_shape({"status": "str"})})
        self.assertIn("كتابة حرفية بنوع str والمخطط dict",
                      "\n".join(contract["shape_violations"]))


class RuntimeShape(unittest.TestCase):
    def test_sfx_wrong_shape_detected(self):
        # شكل حادثة SFX: kind/hook_impact بدل event/hook_hit
        # في قيمة الخطوة نفسها — مجهولان ومطلوب مفقود.
        violations = wg.validate_steps_shape(
            {"sfx_kit": {"kind": "hook_impact", "time_s": 0.0}})
        joined = "\n".join(violations)
        self.assertIn("مفتاح داخلي مجهول 'kind'", joined)
        self.assertIn("مطلوب مفقود 'detail_ar'", joined)

    def test_sfx_cue_item_wrong_shape_detected(self):
        # والعنصر نفسه: cue بـkind بدل event يُكشف في items.
        violations = wg.validate_steps_shape({"sfx_kit": {
            "detail_ar": "خطة",
            "cues": [{"kind": "hook_impact"}],
            "skipped": [{"event": "hook_hit", "time_s": 0.0,
                         "reason_ar": "غائب"}]}})
        joined = "\n".join(violations)
        self.assertIn("steps.sfx_kit.cues[0]", joined)
        self.assertIn("مفتاح داخلي مجهول 'kind'", joined)
        self.assertIn("مطلوب مفقود 'event'", joined)
        self.assertNotIn("skipped", joined)

    def test_valid_shapes_pass(self):
        self.assertEqual(wg.validate_steps_shape({
            "produce": {"status": "done", "video": "v.mp4"},
            "check": {"passed": True, "checks": []},
            "probe_error": "خطأ",
            "post_state_warnings": [
                {"target": "final", "error": "x"}],
            "sfx_kit": {"paid": False, "network": False,
                        "reason": "sfx_kit_error",
                        "detail_ar": "تعذّرت"},
        }), [])

    def test_type_and_unknown_step_detected(self):
        violations = wg.validate_steps_shape({
            "check": {"passed": "نعم", "checks": []},
            "scene_plan": {"path": "p", "total_units": True},
            "mystery_step": {},
            "probe_error": {"error": "x"},
        })
        joined = "\n".join(violations)
        # bool لا يُحسب number، وstr لا يُحسب bool.
        self.assertIn("steps.check.passed: نوع bool", joined)
        self.assertIn("steps.scene_plan.total_units: نوع "
                      "number متوقع، وجد bool", joined)
        self.assertIn("mystery_step: مفتاح خطوة بلا مخطط",
                      joined)
        self.assertIn("steps.probe_error: نوع str", joined)

    def test_non_dict_steps_reported_not_raised(self):
        self.assertTrue(wg.validate_steps_shape(None))
        self.assertTrue(wg.validate_steps_shape([1, 2]))


class DailyShapeWiring(unittest.TestCase):
    def test_violations_recorded_outside_steps_and_saved(self):
        # توصيل daily: الانتهاك يُسجَّل في result خارج steps
        # ويُحفظ، ورمز الخروج لا يتغير (لا حجب نشر).
        import json
        from unittest import mock
        from lib import daily
        tmp = tempfile.mkdtemp(prefix="daily-shape-")
        self.addCleanup(shutil.rmtree, tmp, True)
        plan = {"slot": "morning",
                "story": {"number": 1},
                "path": "veo", "video": os.path.join(tmp, "v.mp4"),
                "video_ready": False,
                "path_reason": "اختبار", "slug": "s1"}
        fns = (lambda *a: 0,) * 4
        with mock.patch.object(
                wg, "validate_steps_shape",
                return_value=["steps.x: انتهاك تجريبي"]):
            rc, result = daily.execute_daily(
                {}, plan, *fns, runs_dir=tmp,
                idempotency_store=False)
        self.assertEqual(rc, 1)  # needs-flow كما هو
        self.assertEqual(result["steps_shape_violations"],
                         ["steps.x: انتهاك تجريبي"])
        self.assertNotIn("steps_shape_violations",
                         result["steps"])
        saved = [f for f in os.listdir(tmp)
                 if f.startswith("daily-")]
        self.assertEqual(len(saved), 1)
        with open(os.path.join(tmp, saved[0]),
                  encoding="utf-8") as fh:
            self.assertEqual(
                json.load(fh)["steps_shape_violations"],
                ["steps.x: انتهاك تجريبي"])

    def test_clean_steps_record_nothing(self):
        from lib import daily
        tmp = tempfile.mkdtemp(prefix="daily-shape-")
        self.addCleanup(shutil.rmtree, tmp, True)
        plan = {"slot": "morning",
                "story": {"number": 1},
                "path": "veo", "video": os.path.join(tmp, "v.mp4"),
                "video_ready": False,
                "path_reason": "اختبار", "slug": "s1"}
        rc, result = daily.execute_daily(
            {}, plan, *(lambda *a: 0,) * 4, runs_dir=tmp,
            idempotency_store=False)
        self.assertEqual(rc, 1)
        self.assertNotIn("steps_shape_violations", result)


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
        # omar_stock أُغلق 2026-12-24 بمستهلك حقيقي في runlog.
        self.assertNotIn("omar_stock", wg.STEPS_EXCEPTIONS)
        self.assertIn("lib/runlog.py",
                      contract["consumed"]["omar_stock"])
        self.assertEqual(contract["unconsumed"],
                         sorted(wg.STEPS_EXCEPTIONS))
        for key, reason in wg.STEPS_EXCEPTIONS.items():
            self.assertTrue(reason.strip(), key)
        # مخطط الشكل يغطي كل مكتوب تمامًا، بلا زيادة ولا نقص،
        # ولا انتهاك حرفي في daily الحالي.
        self.assertEqual(sorted(wg.STEP_SHAPES),
                         sorted(contract["written"]))
        self.assertEqual(contract["shape_violations"], [])
        self.assertEqual(contract["steps_without_shape"], [])
        self.assertEqual(contract["shapes_not_written"], [])


if __name__ == "__main__":
    unittest.main()
