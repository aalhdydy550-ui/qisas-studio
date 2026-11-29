#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات ملف حالة الجولة — جولة Hermes v0.1.66 (المرحلة 1).

على مجلدات مؤقتة في /tmp فقط — بلا لمس لملف حالة الجولة
الحي أو بيانات العمل. كل اختبار حتمي بلا شبكة وبلا عشوائية
وبلا اعتماد على زمن (الطوابع الزمنية تُفحص وجودًا فقط)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import round_state
from lib import run_record


def _tasks():
    """مهام جولة Hermes معقّمة (نفس بنية ملف الحالة الحي T0–T6)."""
    return [
        {"id": "T0", "title": "بوابة الأساس + ملف الحالة الأولي",
         "owner": "المنسق",
         "files": ["round-state.json", "gate-report.md"],
         "depends_on": []},
        {"id": "T1", "title": "المرحلة 0: مُقيّم المقاطع",
         "owner": "worker-a",
         "files": ["lib/clip_evaluator.py", "tests/test_clip_evaluator.py",
                   "docs/clip-eval-measure.md"],
         "depends_on": ["T0"]},
        {"id": "T2", "title": "المرحلة 1: ملف حالة الجولة",
         "owner": "worker-b",
         "files": ["lib/round_state.py", "tests/test_round_state.py"],
         "depends_on": ["T0"]},
        {"id": "T3", "title": "المرحلة 2: قوالب نصوص لكل منصة",
         "owner": "worker-c",
         "files": ["lib/caption_templates.py",
                   "tests/test_caption_templates.py",
                   "lib/publish.py", "lib/social_publish.py"],
         "depends_on": ["T0"]},
        {"id": "T4", "title": "ربط أوامر CLI الثلاثة",
         "owner": "worker-d",
         "files": ["studio.py", "tests/test_hermes_cli.py"],
         "depends_on": ["T1", "T2", "T3"]},
        {"id": "T5", "title": "دمج وتحقق كامل",
         "owner": "المنسق",
         "files": ["REPORT.md", "VERIFICATION.md"],
         "depends_on": ["T4"]},
        {"id": "T6", "title": "إصدار v0.1.66",
         "owner": "المنسق",
         "files": ["studio.py", "CHANGELOG.md", "README-AR.md"],
         "depends_on": ["T5"]},
    ]


def _live_like_state():
    """نسخة معقّمة من ملف حالة الجولة الحي: T0 منجز والباقي مخطط."""
    state = round_state.init_state("hermes-0.1.66", _tasks())
    state["tasks"][0]["status"] = "منجز"
    state["tasks"][0]["result"] = {
        "summary": "بوابة ناجحة",
        "report": "gate-report.md",
        "tests": "149/149 OK",
    }
    state["tasks"][0]["note"] = "البوابة ناجحة"
    state["status"] = "جارٍ"
    return state


def _write_state(td, state=None):
    """اكتب حالة في ملف مؤقت ذريًا؛ ارجع المسار."""
    path = os.path.join(td, "round-state.json")
    run_record._atomic_write_json(path, state or _live_like_state())
    return path


def _read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


class TestInitState(unittest.TestCase):
    def test_init_builds_schema_v1(self):
        state = round_state.init_state("hermes-0.1.66", _tasks())
        self.assertEqual(state["round"], "hermes-0.1.66")
        self.assertEqual(state["version"], 1)
        self.assertEqual(state["status"], "مخطط")
        self.assertEqual(state["merge"],
                         {"status": "لم يبدأ", "report": None,
                          "commit": None})
        self.assertEqual(len(state["tasks"]), 7)
        for task in state["tasks"]:
            self.assertEqual(task["status"], "مخطط")
            self.assertIsNone(task["result"])
            self.assertEqual(task["note"], "")
        self.assertEqual(round_state.validate_state(state), [])

    def test_init_requires_round_name(self):
        with self.assertRaises(round_state.RoundStateError) as cm:
            round_state.init_state("   ", _tasks())
        self.assertIn("اسم الجولة", str(cm.exception))

    def test_init_rejects_missing_owner(self):
        tasks = _tasks()
        del tasks[1]["owner"]
        with self.assertRaises(round_state.RoundStateError) as cm:
            round_state.init_state("hermes-0.1.66", tasks)
        self.assertIn("مالك المهمة T1 مفقود", str(cm.exception))

    def test_init_rejects_duplicate_id(self):
        tasks = _tasks()
        tasks.append(dict(tasks[1]))
        with self.assertRaises(round_state.RoundStateError) as cm:
            round_state.init_state("hermes-0.1.66", tasks)
        self.assertIn("مكرر", str(cm.exception))

    def test_init_rejects_unknown_dependency(self):
        tasks = _tasks()
        tasks[1]["depends_on"] = ["T9"]
        with self.assertRaises(round_state.RoundStateError) as cm:
            round_state.init_state("hermes-0.1.66", tasks)
        self.assertIn("اعتمادية مجهولة", str(cm.exception))

    def test_init_defaults_files_and_depends(self):
        state = round_state.init_state(
            "r", [{"id": "T0", "title": "بوابة", "owner": "المنسق"}])
        self.assertEqual(state["tasks"][0]["files"], [])
        self.assertEqual(state["tasks"][0]["depends_on"], [])


class TestValidateState(unittest.TestCase):
    def test_live_like_state_is_valid(self):
        self.assertEqual(round_state.validate_state(_live_like_state()),
                         [])

    def test_wrong_version_rejected(self):
        state = _live_like_state()
        state["version"] = 2
        errors = round_state.validate_state(state)
        self.assertTrue(any("إصدار" in e for e in errors))

    def test_bad_task_status_rejected(self):
        state = _live_like_state()
        state["tasks"][1]["status"] = "قيد التنفيذ"
        errors = round_state.validate_state(state)
        self.assertTrue(any("خارج المجموعة" in e for e in errors))

    def test_bad_round_status_rejected(self):
        state = _live_like_state()
        state["status"] = "انتهت"
        errors = round_state.validate_state(state)
        self.assertTrue(any("حالة الجولة خارج المجموعة" in e
                            for e in errors))

    def test_missing_owner_rejected(self):
        state = _live_like_state()
        state["tasks"][2]["owner"] = ""
        errors = round_state.validate_state(state)
        self.assertTrue(any("مالك المهمة T2 مفقود" in e for e in errors))

    def test_done_without_result_rejected(self):
        state = _live_like_state()
        state["tasks"][1]["status"] = "منجز"
        state["tasks"][1]["result"] = None
        errors = round_state.validate_state(state)
        self.assertTrue(any("بلا نص" in e for e in errors))

    def test_done_with_partial_result_rejected(self):
        state = _live_like_state()
        state["tasks"][1]["status"] = "منجز"
        state["tasks"][1]["result"] = {"summary": "تم", "report": "r"}
        errors = round_state.validate_state(state)
        self.assertTrue(any("tests" in e for e in errors))

    def test_blocked_without_reason_rejected(self):
        state = _live_like_state()
        state["tasks"][1]["status"] = "محظور"
        state["tasks"][1]["result"] = {"blocked_by": "T0"}
        errors = round_state.validate_state(state)
        self.assertTrue(any("reason" in e for e in errors))

    def test_result_on_planned_task_rejected(self):
        state = _live_like_state()
        state["tasks"][1]["result"] = {"summary": "x", "report": "y",
                                       "tests": "z"}
        errors = round_state.validate_state(state)
        self.assertTrue(any("لا تحمل نتيجة" in e for e in errors))

    def test_unknown_dependency_rejected(self):
        state = _live_like_state()
        state["tasks"][4]["depends_on"] = ["T1", "T9"]
        errors = round_state.validate_state(state)
        self.assertTrue(any("اعتمادية مجهولة" in e for e in errors))

    def test_duplicate_id_rejected(self):
        state = _live_like_state()
        state["tasks"].append(dict(state["tasks"][1]))
        errors = round_state.validate_state(state)
        self.assertTrue(any("مكرر" in e for e in errors))

    def test_not_a_dict_rejected(self):
        errors = round_state.validate_state(["ليست حالة"])
        self.assertTrue(errors)


class TestLoadState(unittest.TestCase):
    def test_show_round_trip(self):
        """show = load_state: يرجع الحالة كاملة للعرض."""
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            state = round_state.load_state(path)
            self.assertEqual(state["round"], "hermes-0.1.66")
            self.assertEqual(state["status"], "جارٍ")
            self.assertEqual([t["id"] for t in state["tasks"]],
                             ["T0", "T1", "T2", "T3", "T4", "T5", "T6"])
            self.assertEqual(state["tasks"][0]["status"], "منجز")

    def test_missing_file_raises_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.load_state(os.path.join(td, "غائب.json"))
            self.assertIn("غير موجود", str(cm.exception))

    def test_corrupt_file_raises_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "round-state.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('{"round": "hermes-0.1.66", "version": 1, ')
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.load_state(path)
            self.assertIn("تالف", str(cm.exception))

    def test_invalid_schema_raises_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            with open(path, encoding="utf-8") as fh:
                state = json.load(fh)
            state["tasks"][1]["status"] = "انتهت"
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(state, fh, ensure_ascii=False)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.load_state(path)
            self.assertIn("غير صالح", str(cm.exception))


class TestUpdateTask(unittest.TestCase):
    def test_update_to_running(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            state = round_state.update_task(path, "T1", "جارٍ",
                                            note="بدأ العامل")
            task = [t for t in state["tasks"] if t["id"] == "T1"][0]
            self.assertEqual(task["status"], "جارٍ")
            self.assertEqual(task["note"], "بدأ العامل")
            self.assertIsNone(task["result"])
            self.assertEqual(state["status"], "جارٍ")
            self.assertEqual(round_state.load_state(path)["tasks"][1],
                             task)

    def test_update_to_done_requires_full_result(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            result = {"summary": "المُقيّم جاهز",
                      "report": "REPORT.md", "tests": "42/42 OK"}
            state = round_state.update_task(path, "T1", "منجز",
                                            result=result, note="تم")
            task = [t for t in state["tasks"] if t["id"] == "T1"][0]
            self.assertEqual(task["result"], result)
            self.assertEqual(state["status"], "جارٍ")

    def test_update_to_blocked_requires_reason(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            result = {"blocked_by": "T0", "reason": "البوابة لم تكتمل"}
            state = round_state.update_task(path, "T1", "محظور",
                                            result=result)
            task = [t for t in state["tasks"] if t["id"] == "T1"][0]
            self.assertEqual(task["result"], result)
            self.assertEqual(state["status"], "محظور")

    def test_update_unknown_task_raises(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.update_task(path, "T9", "جارٍ")
            self.assertIn("مهمة مجهولة", str(cm.exception))
            self.assertIn("T9", str(cm.exception))

    def test_update_bad_status_raises(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.update_task(path, "T1", "انتهت")
            self.assertIn("خارج المجموعة", str(cm.exception))

    def test_update_done_without_result_raises(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.update_task(path, "T1", "منجز")
            self.assertIn("بلا نص", str(cm.exception))

    def test_update_blocked_without_result_raises(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.update_task(path, "T1", "محظور",
                                        result={"blocked_by": "T0"})
            self.assertIn("reason", str(cm.exception))

    def test_update_running_with_result_raises(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.update_task(
                    path, "T1", "جارٍ",
                    result={"summary": "x", "report": "y", "tests": "z"})
            self.assertIn("لا تحمل نتيجة", str(cm.exception))

    def test_failed_update_leaves_file_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            before = _read_bytes(path)
            with self.assertRaises(round_state.RoundStateError):
                round_state.update_task(path, "T9", "جارٍ")
            with self.assertRaises(round_state.RoundStateError):
                round_state.update_task(path, "T1", "منجز")
            self.assertEqual(_read_bytes(path), before)

    def test_all_done_derives_round_done(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            result = {"summary": "تم", "report": "r", "tests": "1/1 OK"}
            for task_id in ["T1", "T2", "T3", "T4", "T5", "T6"]:
                state = round_state.update_task(path, task_id, "منجز",
                                                result=result)
            self.assertEqual(state["status"], "منجز")

    def test_update_never_overwrites_corrupt_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "round-state.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('{"round": "hermes-0.1.66", "version": 1, ')
            before = _read_bytes(path)
            with self.assertRaises(round_state.RoundStateError) as cm:
                round_state.update_task(path, "T1", "جارٍ")
            self.assertIn("تالف", str(cm.exception))
            self.assertEqual(_read_bytes(path), before)


class TestResumePlan(unittest.TestCase):
    def test_resume_returns_exactly_unfinished(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            plan = round_state.resume_plan(path)
            self.assertEqual(plan["round"], "hermes-0.1.66")
            self.assertEqual(plan["completed"], ["T0"])
            self.assertEqual(plan["blocked"], [])
            self.assertEqual([t["id"] for t in plan["remaining"]],
                             ["T1", "T2", "T3", "T4", "T5", "T6"])
            t4 = [t for t in plan["remaining"] if t["id"] == "T4"][0]
            self.assertEqual(t4["files"],
                             ["studio.py", "tests/test_hermes_cli.py"])
            self.assertEqual(t4["depends_on"], ["T1", "T2", "T3"])

    def test_resume_after_progress(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            result = {"summary": "تم", "report": "r", "tests": "1/1 OK"}
            round_state.update_task(path, "T1", "منجز", result=result)
            round_state.update_task(path, "T2", "منجز", result=result)
            round_state.update_task(
                path, "T3", "محظور",
                result={"blocked_by": "T0", "reason": "تعارض ملفات"})
            plan = round_state.resume_plan(path)
            self.assertEqual(plan["completed"], ["T0", "T1", "T2"])
            self.assertEqual(plan["blocked"], ["T3"])
            # المحظورة غير منجزة فتبقى في بقية DAG مع سبب حظرها.
            self.assertEqual([t["id"] for t in plan["remaining"]],
                             ["T3", "T4", "T5", "T6"])

    def test_resume_empty_when_all_done(self):
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            result = {"summary": "تم", "report": "r", "tests": "1/1 OK"}
            for task_id in ["T1", "T2", "T3", "T4", "T5", "T6"]:
                round_state.update_task(path, task_id, "منجز",
                                        result=result)
            plan = round_state.resume_plan(path)
            self.assertEqual(plan["remaining"], [])
            self.assertEqual(plan["status"], "منجز")

    def test_resume_on_corrupt_file_raises(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "round-state.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("ليس JSON")
            with self.assertRaises(round_state.RoundStateError):
                round_state.resume_plan(path)


class TestAtomicWrite(unittest.TestCase):
    def test_crash_mid_write_leaves_original_intact(self):
        """محاكاة انقطاع أثناء الكتابة (على نمط
        run_resume.simulate_crash): json.dump ينقطع وسط الكتابة
        الذرية فيبقى الملف الأصلي سليمًا وقابلًا للتحميل."""
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            before = _read_bytes(path)
            real_dump = json.dump

            def _crashing_dump(*args, **kwargs):
                real_dump(*args, **kwargs)
                raise RuntimeError("محاكاة انهيار: انقطاع وسط الكتابة")

            with mock.patch.object(run_record.json, "dump",
                                   side_effect=_crashing_dump):
                with self.assertRaises(RuntimeError):
                    round_state.update_task(path, "T1", "جارٍ")
            # الملف الأصلي بايتًا بايتًا كما كان، وقابل للتحميل.
            self.assertEqual(_read_bytes(path), before)
            state = round_state.load_state(path)
            self.assertEqual(state["tasks"][1]["status"], "مخطط")

    def test_stale_tmp_file_does_not_break_load(self):
        """ملف مؤقت متروك من كتابة منقطعة لا يفسد القراءة."""
        with tempfile.TemporaryDirectory() as td:
            path = _write_state(td)
            tmp = "%s.tmp-%d" % (path, os.getpid())
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write('{"round": "نصف مكتوب", "version": 1, ')
            state = round_state.load_state(path)
            self.assertEqual(state["round"], "hermes-0.1.66")
            # والتحديث التالي ينجح فوق الملف السليم.
            updated = round_state.update_task(path, "T1", "جارٍ")
            self.assertEqual(updated["tasks"][1]["status"], "جارٍ")


if __name__ == "__main__":
    unittest.main()
