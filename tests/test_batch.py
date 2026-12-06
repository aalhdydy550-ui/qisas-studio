#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات الدفعات الجماعية (lib.batch) — الجولة 7.

تعمل بـ `python3 -m unittest discover -s tests -v`.
كل الكتابة في مجلدات مؤقتة — لا يُمس الطابور الحقيقي ولا
أي منشور، وبلا أي إنفاق Veo (الإنتاج والفحص والمصغرة كلها
دوال مزيفة محقونة).
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import batch

QUEUE_TEXT = """# طابور قصص

## في الانتظار

4. **العنزة المباركة** — تحتاج جزأين
5. **عجائب الصدقة** — منشور واحد
"""


def _cfg(tmpdir, balance=680, cap=None):
    queue = os.path.join(tmpdir, "queue.md")
    with open(queue, "w", encoding="utf-8") as f:
        f.write(QUEUE_TEXT)
    veo = {"balance_units": balance, "renews": "2026-12-13"}
    if cap is not None:
        veo["cap_units"] = cap
    return {
        "paths": {
            "queue_file": queue,
            "videos_dir": os.path.join(tmpdir, "videos"),
            "runs_dir": os.path.join(tmpdir, "runs"),
        },
        "publish": {"page_id": "1048148471706586"},
        "veo": veo,
    }


def _ready(entry):
    if entry["number"] == 4:
        return (True, "anza", "anza-part1", "")
    return (False, None, None, "يحتاج تجهيز مشروع")


class TestPlanBatch(unittest.TestCase):
    def test_plan_openmontage(self):
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td), 2, source="openmontage",
                                    ready_fn=_ready)
            self.assertEqual(plan["source"], "openmontage")
            self.assertEqual(len(plan["stories"]), 2)
            self.assertTrue(plan["stories"][0]["ready"])
            self.assertEqual(plan["stories"][0]["slug"], "anza")
            self.assertFalse(plan["stories"][1]["ready"])
            self.assertEqual(plan["expected_units_per_video"], 0)

    def test_plan_count_limit(self):
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td), 1, source="openmontage",
                                    ready_fn=_ready)
            self.assertEqual(len(plan["stories"]), 1)
            self.assertEqual(plan["stories"][0]["number"], 4)

    def test_plan_invalid_count(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(batch.BatchError):
                batch.plan_batch(_cfg(td), 0, source="openmontage",
                                 ready_fn=_ready)

    def test_plan_invalid_source(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(batch.BatchError):
                batch.plan_batch(_cfg(td), 1, source="tiktok",
                                 ready_fn=_ready)

    def test_plan_veo_low_balance(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(batch.BatchError) as cm:
                batch.plan_batch(_cfg(td, balance=100), 1,
                                 source="veo", ready_fn=_ready)
            self.assertIn("أقل من 120", str(cm.exception))

    def test_plan_veo_cap_refused(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(batch.BatchError) as cm:
                batch.plan_batch(_cfg(td, cap=100), 1,
                                 source="veo", ready_fn=_ready)
            self.assertIn("يتجاوز سقف", str(cm.exception))

    def test_plan_veo_cap_ok(self):
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td, cap=200), 1,
                                    source="veo", ready_fn=_ready)
            self.assertEqual(plan["expected_units_per_video"], 120)
            self.assertEqual(plan["total_expected_units"], 120)
            self.assertIsNotNone(plan["stories"][0]["scene_plan"])

    def test_plan_veo_balance_total_not_single(self):
        """انحدار: رصيد 150 كان يقبل دفعة قصتين (إجمالي 240)
        لأن الفحص كان على فيديو واحد (120) فقط — فتُخطط دفعة
        لا يمكن توليدها."""
        def _ready_both(entry):
            return (True, "slug-%d" % entry["number"],
                    "proj-%d" % entry["number"], "")

        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(batch.BatchError) as cm:
                batch.plan_batch(_cfg(td, balance=150), 2,
                                 source="veo", ready_fn=_ready_both)
            self.assertIn("240", str(cm.exception))
            self.assertIn("150", str(cm.exception))

    def test_plan_veo_balance_total_ok(self):
        def _ready_both(entry):
            return (True, "slug-%d" % entry["number"],
                    "proj-%d" % entry["number"], "")

        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td, balance=240), 2,
                                    source="veo", ready_fn=_ready_both)
            self.assertEqual(plan["total_expected_units"], 240)

    def test_format_plan_shows_actual_count(self):
        """انحدار: طلب 5 قصص مع قصتين في الانتظار كان يعرض
        «خطة الدفعة — 5 قصص» مع سطرين فقط."""
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td), 5, source="openmontage",
                                    ready_fn=_ready)
            self.assertEqual(plan["count"], 2)
            text = batch.format_plan(plan)
            self.assertIn("2 قصص", text)
            self.assertNotIn("5 قصص", text)

    def test_format_plan(self):
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td), 2, source="openmontage",
                                    ready_fn=_ready)
            text = batch.format_plan(plan)
            self.assertIn("العنزة المباركة", text)
            self.assertIn("عجائب الصدقة", text)
            self.assertIn("جاهزة", text)
            self.assertIn("تُتخطى", text)

    def test_format_plan_veo_shows_required_units_and_cap_status(self):
        """انحدار (الجولة 9): خطة Veo كانت تطبع الرصيد والسقف
        والمجموع في سطر مدمج واحد بلا سطر صريح لـ«الرصيد
        المطلوب» ولا لحكم «حالة السقف»."""
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td, cap=200), 1,
                                    source="veo", ready_fn=_ready)
            text = batch.format_plan(plan)
            self.assertIn(
                "الرصيد المطلوب: 120 وحدة "
                "(الرصيد المسجَّل: 680 وحدة — ضمن الرصيد)", text)
            self.assertIn(
                "حالة السقف: ضمن السقف (المتوقع للفيديو 120 وحدة "
                "≤ سقف 200 وحدة)", text)

    def test_format_plan_veo_without_cap_shows_no_cap_status(self):
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td), 1,
                                    source="veo", ready_fn=_ready)
            text = batch.format_plan(plan)
            self.assertIn("الرصيد المطلوب: 120 وحدة", text)
            self.assertIn(
                "حالة السقف: بلا سقف مضبوط (المتوقع للفيديو "
                "120 وحدة — يُفحص الرصيد فقط)", text)

    def test_format_plan_openmontage_shows_zero_units_and_cap_status(self):
        """انحدار (الجولة 9): خطة OpenMontage كانت بلا أي سطر
        رصيد/سقف إطلاقًا — فلوحة التحكم تعرض الخطة حرفيًا
        كانت تبقى بلا هذين السطرين."""
        with tempfile.TemporaryDirectory() as td:
            plan = batch.plan_batch(_cfg(td), 2, source="openmontage",
                                    ready_fn=_ready)
            text = batch.format_plan(plan)
            self.assertIn(
                "الرصيد المطلوب: 0 وحدة (OpenMontage بلا رصيد)",
                text)
            self.assertIn(
                "حالة السقف: لا ينطبق "
                "(OpenMontage بلا رصيد ولا سقف)", text)


class TestExecuteBatch(unittest.TestCase):
    def _fns(self, produce_rc=0, check_passed=True):
        def produce_fn(cfg, slug, project, out_path):
            return produce_rc

        def check_fn(video):
            return {"passed": check_passed, "checks": []}

        def thumbnail_fn(video, hook, out):
            return out

        return produce_fn, check_fn, thumbnail_fn

    def test_execute_openmontage(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            plan = batch.plan_batch(cfg, 2, source="openmontage",
                                    ready_fn=_ready)
            produce_fn, check_fn, thumb_fn = self._fns()
            rc, result = batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"])
            self.assertEqual(rc, 0)
            self.assertEqual(result["stories"][0]["status"], "done")
            self.assertEqual(result["stories"][0]["output"],
                             plan["stories"][0]["video"])
            self.assertEqual(result["stories"][1]["status"], "skipped")
            files = os.listdir(cfg["paths"]["runs_dir"])
            self.assertTrue(any(f.startswith("batch-") for f in files))

    def test_execute_produce_fails_stops(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            produce_fn, check_fn, thumb_fn = self._fns(produce_rc=1)
            rc, result = batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"])
            self.assertEqual(rc, 1)
            self.assertEqual(result["stories"][0]["status"], "failed")

    def test_execute_veo_needs_flow(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            plan = batch.plan_batch(cfg, 1, source="veo",
                                    ready_fn=_ready)
            produce_fn, check_fn, thumb_fn = self._fns()
            rc, result = batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"])
            self.assertEqual(rc, 0)
            self.assertEqual(result["stories"][0]["status"],
                             "needs-flow")
            self.assertIsNotNone(
                result["stories"][0]["scene_plan"])


class TestExecuteBatchCacheAndJobs(unittest.TestCase):
    """كاش الريندر + سجل المهام في مسار batch (الجولة v0.1.39)."""

    def _probe_ok(self, video):
        return {"duration": 50.0, "width": 720, "height": 1280,
                "has_audio": True}

    def _fns(self, calls, check_passed=True):
        def produce_fn(cfg, slug, project, out_path):
            calls["produce"] += 1
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as fh:
                fh.write(b"fake-video")
            return 0

        def check_fn(video):
            return {"passed": check_passed, "checks": []}

        def thumbnail_fn(video, hook, out):
            return out

        return produce_fn, check_fn, thumbnail_fn

    def test_second_run_reuses_and_skips_produce(self):
        from lib import job_registry
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = self._fns(calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            rc, result = batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            self.assertEqual(rc, 0)
            self.assertEqual(result["stories"][0]["status"], "done")
            self.assertEqual(calls["produce"], 1)
            # الدفعة الثانية بنفس المدخلات: بلا إعادة ريندر.
            plan2 = batch.plan_batch(cfg, 1, source="openmontage",
                                     ready_fn=_ready)
            rc2, result2 = batch.execute_batch(
                cfg, plan2, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            self.assertEqual(rc2, 0)
            self.assertEqual(result2["stories"][0]["status"], "reused")
            self.assertTrue(result2["stories"][0]["reused"])
            self.assertEqual(calls["produce"], 1)
            # والسجل الدائم يوثّق المهمتين (done ثم reused).
            jobs = job_registry.list_jobs(
                cfg["paths"]["runs_dir"], story="4")
            statuses = sorted(j["status"] for j in jobs)
            self.assertEqual(statuses, ["done", "reused"])
            reused = [j for j in jobs if j["status"] == "reused"][0]
            self.assertTrue(reused["reused"])
            self.assertIsNotNone(reused["input_fingerprint"])

    def test_changed_fingerprint_rerenders(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = self._fns(calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            self.assertEqual(calls["produce"], 1)
            # بصمة مختلفة (مدخلات مختلفة) ← إعادة ريندر.
            plan2 = batch.plan_batch(cfg, 1, source="openmontage",
                                     ready_fn=_ready)
            rc, result = batch.execute_batch(
                cfg, plan2, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok,
                fingerprint_fn=lambda c, item: {
                    "script": "قصة مختلفة تمامًا"})
            self.assertEqual(result["stories"][0]["status"], "done")
            self.assertEqual(calls["produce"], 2)

    def test_deleted_cached_output_rerenders(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = self._fns(calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            os.unlink(plan["stories"][0]["video"])
            plan2 = batch.plan_batch(cfg, 1, source="openmontage",
                                     ready_fn=_ready)
            rc, result = batch.execute_batch(
                cfg, plan2, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            self.assertEqual(result["stories"][0]["status"], "done")
            self.assertEqual(calls["produce"], 2)

    def test_use_cache_false_always_produces(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = self._fns(calls)
            for _ in range(2):
                plan = batch.plan_batch(cfg, 1, source="openmontage",
                                        ready_fn=_ready)
                batch.execute_batch(
                    cfg, plan, produce_fn, check_fn, thumb_fn,
                    cfg["paths"]["runs_dir"], probe_fn=self._probe_ok,
                    use_cache=False,
                    # جولة أنماط v0.1.68: علامات الإنجاز تتخطى
                    # الإنتاج المكتمل عند إعادة التشغيل — وهنا
                    # المقصود قياس الكاش وحده، فتُلغى العلامات
                    # صراحةً ليبقى تأكيد «أنتج مرتين» قائمًا.
                    idempotency_store=False)
            self.assertEqual(calls["produce"], 2)

    def test_jobs_recorded_for_skipped_story(self):
        from lib import job_registry
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = self._fns(calls)
            plan = batch.plan_batch(cfg, 2, source="openmontage",
                                    ready_fn=_ready)
            batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            jobs = job_registry.list_jobs(cfg["paths"]["runs_dir"])
            by_story = {j["story"]: j["status"] for j in jobs}
            self.assertEqual(by_story.get("4"), "done")
            self.assertEqual(by_story.get("5"), "skipped")

    def test_veo_reuse_skips_spend(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            videos_dir = cfg["paths"]["videos_dir"]
            os.makedirs(videos_dir, exist_ok=True)
            # فيديو جاهز مسبقًا ليقبل مسار Veo (video_ready).
            with open(os.path.join(videos_dir, "anza-batch.mp4"),
                      "wb") as fh:
                fh.write(b"fake-video")
            calls = {"produce": 0, "spend": 0}

            def record_spend(units):
                calls["spend"] += 1
                return 680 - 120 * calls["spend"]

            produce_fn, check_fn, thumb_fn = self._fns(calls)
            for _ in range(2):
                plan = batch.plan_batch(cfg, 1, source="veo",
                                        ready_fn=_ready)
                batch.execute_batch(
                    cfg, plan, produce_fn, check_fn, thumb_fn,
                    cfg["paths"]["runs_dir"], probe_fn=self._probe_ok,
                    record_spend_fn=record_spend)
            # إنتاج مرة واحدة وخصم مرة واحدة؛ الثانية reused.
            self.assertEqual(calls["produce"], 1)
            self.assertEqual(calls["spend"], 1)


class TestSilentFailuresWarn(unittest.TestCase):
    """انحدار: أخطاء تسجيل المهام والكاش كانت تُبتلع بصمت
    (except: pass/return None) بلا أي أثر — فلا أحد يعرف أن
    مهمة لم تُسجَّل، أو أن كاشًا لم يُحفظ/يُبحث/يُبطل. كل فشل
    هنا يجب أن يترك تحذير stderr صريحًا مع بقاء الدفعة تعمل
    (fail-open — لا يكسر التحذير المسار الناجح)."""

    def _probe_ok(self, video):
        return {"duration": 50.0, "width": 720, "height": 1280,
                "has_audio": True}

    def test_safe_register_warns_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            err = io.StringIO()
            with mock.patch.object(
                    batch.job_registry_lib, "register_job",
                    side_effect=RuntimeError("قفل السجل مشغول")), \
                    contextlib.redirect_stderr(err):
                job_id = batch._safe_register(
                    td, "batch", story="4", title="العنزة المباركة",
                    fingerprint=None)
            self.assertIsNone(job_id)
            self.assertIn("تعذّر تسجيل", err.getvalue())
            self.assertIn("العنزة المباركة", err.getvalue())
            self.assertIn("قفل السجل مشغول", err.getvalue())

    def test_safe_update_warns_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            err = io.StringIO()
            with mock.patch.object(
                    batch.job_registry_lib, "update_job",
                    side_effect=RuntimeError("سجل تالف")), \
                    contextlib.redirect_stderr(err):
                # لا استثناء يصعد — الدفعة تستمر.
                batch._safe_update(td, "job-123", status="done")
            self.assertIn("تعذّر تحديث", err.getvalue())
            self.assertIn("job-123", err.getvalue())
            self.assertIn("done", err.getvalue())
            self.assertIn("سجل تالف", err.getvalue())

    def test_safe_update_no_job_id_stays_silent(self):
        # بلا معرّف مهمة لا يوجد ما يفشل أصلًا — فلا تحذير.
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            batch._safe_update("/tmp/nope", None, status="done")
            batch._safe_update("/tmp/nope", "", status="done")
        self.assertEqual(err.getvalue(), "")

    def test_fingerprint_failure_warns_and_still_produces(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}

            def produce_fn(cfg, slug, project, out_path):
                calls["produce"] += 1
                return 0

            def bad_fingerprint(cfg, item):
                raise RuntimeError("دالة البصمة معطوبة")

            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc, result = batch.execute_batch(
                    cfg, plan, produce_fn,
                    lambda v: {"passed": True, "checks": []},
                    lambda v, h, o: o, cfg["paths"]["runs_dir"],
                    fingerprint_fn=bad_fingerprint)
            self.assertEqual(rc, 0)
            self.assertEqual(result["stories"][0]["status"], "done")
            self.assertEqual(calls["produce"], 1)
            self.assertIn("تعذّر حساب بصمة", err.getvalue())
            self.assertIn("دالة البصمة معطوبة", err.getvalue())

    def test_cache_lookup_failure_warns_and_rerenders(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = \
                TestExecuteBatchCacheAndJobs._fns(self, calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            self.assertEqual(calls["produce"], 1)
            # الدفعة الثانية: البحث في الكاش يفشل — تحذير
            # وإعادة إنتاج بدل إعادة الاستخدام الصامتة.
            plan2 = batch.plan_batch(cfg, 1, source="openmontage",
                                     ready_fn=_ready)
            err = io.StringIO()
            with mock.patch.object(
                    batch.render_cache_lib, "lookup",
                    side_effect=RuntimeError("فهرس الكاش تالف")), \
                    contextlib.redirect_stderr(err):
                rc, result2 = batch.execute_batch(
                    cfg, plan2, produce_fn, check_fn, thumb_fn,
                    cfg["paths"]["runs_dir"],
                    probe_fn=self._probe_ok,
                    # جولة أنماط v0.1.68: المقصود هنا فشل البحث
                    # في الكاش وحده — فتُلغى علامات الإنجاز
                    # صراحةً (وإلا تخطت العلامة الإنتاج وأعادت
                    # "reused" بدل "done" المقصودة).
                    idempotency_store=False)
            self.assertEqual(rc, 0)
            self.assertEqual(result2["stories"][0]["status"], "done")
            self.assertEqual(calls["produce"], 2)
            self.assertIn("تعذّر البحث في كاش", err.getvalue())
            self.assertIn("فهرس الكاش تالف", err.getvalue())

    def test_cache_store_failure_warns_but_story_succeeds(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = \
                TestExecuteBatchCacheAndJobs._fns(self, calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            err = io.StringIO()
            with mock.patch.object(
                    batch.render_cache_lib, "store",
                    side_effect=RuntimeError("القرص ممتلئ")), \
                    contextlib.redirect_stderr(err):
                rc, result = batch.execute_batch(
                    cfg, plan, produce_fn, check_fn, thumb_fn,
                    cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            self.assertEqual(rc, 0)
            self.assertEqual(result["stories"][0]["status"], "done")
            self.assertIn("تعذّر حفظ", err.getvalue())
            self.assertIn("القرص ممتلئ", err.getvalue())

    def test_cache_invalidate_failure_warns(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, _, thumb_fn = \
                TestExecuteBatchCacheAndJobs._fns(self, calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            batch.execute_batch(
                cfg, plan, produce_fn,
                lambda v: {"passed": True, "checks": []}, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            # الدفعة الثانية تعيد الاستخدام لكن الفحص يفشل —
            # فإبطال الإدخال التالف يفشل هو الآخر.
            plan2 = batch.plan_batch(cfg, 1, source="openmontage",
                                     ready_fn=_ready)
            err = io.StringIO()
            with mock.patch.object(
                    batch.render_cache_lib, "invalidate",
                    side_effect=RuntimeError("تعذّرت الكتابة")), \
                    contextlib.redirect_stderr(err):
                rc, result2 = batch.execute_batch(
                    cfg, plan2, produce_fn,
                    lambda v: {"passed": False, "checks": []},
                    thumb_fn, cfg["paths"]["runs_dir"],
                    probe_fn=self._probe_ok)
            self.assertEqual(rc, 1)
            self.assertEqual(result2["stories"][0]["status"], "failed")
            self.assertIn("تعذّر إبطال", err.getvalue())
            self.assertIn("تعذّرت الكتابة", err.getvalue())

    def test_validate_lookup_failure_warns(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            calls = {"produce": 0}
            produce_fn, check_fn, thumb_fn = \
                TestExecuteBatchCacheAndJobs._fns(self, calls)
            plan = batch.plan_batch(cfg, 1, source="openmontage",
                                    ready_fn=_ready)
            batch.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn,
                cfg["paths"]["runs_dir"], probe_fn=self._probe_ok)
            # الفحص الجاف: كاش سليم موجود، لكن البحث يفشل.
            plan2 = batch.plan_batch(cfg, 1, source="openmontage",
                                     ready_fn=_ready)
            err = io.StringIO()
            with mock.patch.object(
                    batch.render_cache_lib, "lookup",
                    side_effect=RuntimeError("فهرس الكاش تالف")), \
                    contextlib.redirect_stderr(err):
                report = batch.validate_batch(
                    cfg, plan2, runs_dir=cfg["paths"]["runs_dir"],
                    probe_fn=self._probe_ok)
            self.assertIn("تعذّر البحث في كاش", err.getvalue())
            # الفحص نفسه يكمل — القصة تُخطَّط للإنتاج لا
            # لإعادة الاستخدام.
            self.assertEqual(report["tasks"][0]["reused"], False)
            self.assertEqual(report["tasks"][0]["status"], "ready")


if __name__ == "__main__":
    unittest.main()
