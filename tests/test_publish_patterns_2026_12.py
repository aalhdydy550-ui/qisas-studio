#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار لأنماط جولة v0.1.68 (ملف واحد لكل الأنماط):

1. تصدير SRT مع كل ريندر (ai-shorts §6.13) — lib/publish.py.
2. نسخة هاتف + رئيسية + غلاف + post.md (story-video §6.14).
3. المنشور كحالة (shorts §6.8) — lib/story_index.py + lib/daily.py.
4. أمان إعادة التشغيل (shorts §6.15) — lib/idempotency.py +
   lib/daily.py + lib/batch.py.
5. فتحات الريندر والتوازي المسمّى (shorts §6.11) — lib/batch.py.
6. تحقق صارم من مدخلات التوليد + بوابة الميزانية (flow-agent
   §6.7 + google-flow-mcp §9.2.4) — lib/request_flow.py +
   lib/errors.py.
7. طابور دفعات «طلب واحد قيد التنفيذ» (flow-agent §9.4.5).
8. توحيد متغيرات بيئة التوليد (google-flow-mcp §9.6.2) —
   config.yaml وconfig.example.yaml.

كل الاختبارات بلا شبكة وبلا ffmpeg حقيقي (دوال محقونة)
وبلا استدعاء توليد مدفوع حقيقي (دوال تقدير/ميزانية محقونة).
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import batch as batch_lib
from lib import daily as daily_lib
from lib import errors as errors_lib
from lib import idempotency as idempotency_lib
from lib import publish as publish_lib
from lib import request_flow as request_flow_lib
from lib import social_publish as social_publish_lib
from lib import story_index as story_index_lib


def _write(path, data=b"fake-video-bytes"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def _fake_video(td, name="video.mp4"):
    return _write(os.path.join(td, name))


def _fake_captions(td, video):
    stem = os.path.splitext(video)[0]
    path = stem + ".captions.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"word": "قصة", "start": 0.0, "end": 0.5}], f,
                  ensure_ascii=False)
    return path


def _encode_fn_factory(sizes_by_crf):
    """دالة ترميب محقونة: لكل CRF حجم محدد — تكتب ملفًا وهميًا."""
    def encode(crf, src, dst):
        size = sizes_by_crf.get(crf, sizes_by_crf.get("default", 100))
        _write(dst, b"x" * size)
        return size
    return encode


def _frame_fn(video, out):
    return _write(out, b"fake-jpeg")


def _write_srt_fn(captions_path, srt_path):
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("1\n00:00:00,000 --> 00:00:00,500\nقصة\n")


# ---------------------------------------------------------- 1. SRT
class TestSrtExport(unittest.TestCase):
    def test_export_srt_uses_write_srt_signature(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            captions = _fake_captions(td, video)
            calls = []

            def spy(captions_path, srt_path):
                calls.append((captions_path, srt_path))
                _write_srt_fn(captions_path, srt_path)

            out = publish_lib.export_srt(video, write_srt_fn=spy)
            self.assertEqual(out, os.path.splitext(video)[0] + ".srt")
            self.assertEqual(calls, [(captions, out)])
            self.assertTrue(os.path.isfile(out))

    def test_export_srt_missing_captions_raises(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            with self.assertRaises(publish_lib.PublishError):
                publish_lib.export_srt(video, write_srt_fn=_write_srt_fn)

    def test_export_srt_missing_interface_raises_clear_error(self):
        # بلا write_srt في lib.caption_timing (لم يسلّمها عاملها
        # بعد) يجب أن يرفع خطأ يسمّي الواجهة المطلوبة — لا صمت.
        # تُخفى الدالة مؤقتًا إن وُجدت (قد يسلّمها عاملها قبل
        # تشغيل هذا الاختبار) ثم تُعاد.
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            _fake_captions(td, video)
            import lib.caption_timing as ct
            had = hasattr(ct, "write_srt")
            saved = getattr(ct, "write_srt", None)
            if had:
                delattr(ct, "write_srt")
            try:
                with self.assertRaises(publish_lib.PublishError) as cm:
                    publish_lib.export_srt(video)
                self.assertIn("write_srt", str(cm.exception))
            finally:
                if had:
                    ct.write_srt = saved


# ------------------------------------------- 2. حزمة الفيديو الكاملة
class TestVideoPackage(unittest.TestCase):
    def test_phone_version_escalates_crf_until_under_10mb(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            encode = _encode_fn_factory(
                {23: 11 * 1024 * 1024, 26: 9 * 1024 * 1024})
            out = publish_lib.build_phone_version(
                video, encode_fn=encode)
            self.assertEqual(out["crf"], 26)
            self.assertLess(out["size_bytes"], 10 * 1024 * 1024)
            self.assertTrue(os.path.isfile(out["path"]))

    def test_phone_version_refuses_when_nothing_fits(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            encode = _encode_fn_factory(
                {"default": 20 * 1024 * 1024})
            with self.assertRaises(publish_lib.PublishError):
                publish_lib.build_phone_version(video, encode_fn=encode)

    def test_master_version_high_quality(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            out = publish_lib.build_master_version(
                video, encode_fn=_encode_fn_factory({"default": 50}))
            self.assertEqual(out["crf"], publish_lib.MASTER_CRF)
            self.assertTrue(out["path"].endswith("-master.mp4"))

    def test_extract_cover_from_first_frame(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            out = publish_lib.extract_cover(video, frame_fn=_frame_fn)
            self.assertTrue(out.endswith("-cover.jpg"))
            self.assertTrue(os.path.isfile(out))

    def test_build_video_package_produces_all_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            video = _fake_video(td)
            _fake_captions(td, video)
            encode = _encode_fn_factory(
                {23: 11 * 1024 * 1024, 26: 9 * 1024 * 1024,
                 18: 50, "default": 50})
            package = publish_lib.build_video_package(
                video, "عنوان القصة", "كابشن القصة", moral="العبرة",
                encode_fn=encode, frame_fn=_frame_fn,
                write_srt_fn=_write_srt_fn,
                first_comment="لو كنت مكانه؟")
            for key in ("srt", "phone", "master", "cover", "post_md"):
                self.assertIn(key, package)
            self.assertTrue(os.path.isfile(package["srt"]))
            self.assertTrue(os.path.isfile(package["phone"]["path"]))
            self.assertTrue(os.path.isfile(package["master"]["path"]))
            self.assertTrue(os.path.isfile(package["cover"]))
            with open(package["post_md"], encoding="utf-8") as f:
                text = f.read()
            self.assertIn("عنوان القصة", text)
            self.assertIn("كابشن القصة", text)
            self.assertIn("العبرة", text)
            self.assertIn("لو كنت مكانه؟", text)

    def test_build_post_md_content(self):
        text = social_publish_lib.build_post_md(
            "العنوان", "الكابشن", moral="العبرة",
            video_name="video.mp4", first_comment="سؤال؟")
        self.assertIn("# العنوان", text)
        self.assertIn("الكابشن", text)
        self.assertIn("العبرة: العبرة", text)
        self.assertIn("سؤال؟", text)
        self.assertIn("فيسبوك", text)
        self.assertIn("يوتيوب", text)


# ------------------------------------------------ 3. المنشور كحالة
class TestPostStateMachine(unittest.TestCase):
    def test_full_progression_names_next_step_always(self):
        states = story_index_lib.POST_STATES
        self.assertEqual(states, ("audio", "images", "draft", "final",
                                  "published", "archived"))
        for state in states:
            step = story_index_lib.next_step_text(state)
            self.assertTrue(step.strip())

    def test_archived_is_immutable(self):
        with self.assertRaises(story_index_lib.PostStateError):
            story_index_lib.transition_post_state("archived", "draft")
        with self.assertRaises(story_index_lib.PostStateError):
            story_index_lib.transition_post_state("published",
                                                  "archived") \
                if False else story_index_lib.require_post_spendable(
                    "archived")

    def test_archived_refuses_spend(self):
        self.assertFalse(
            story_index_lib.post_state_allows_spend("archived"))
        self.assertTrue(
            story_index_lib.post_state_allows_spend("draft"))
        with self.assertRaises(story_index_lib.PostStateError):
            story_index_lib.require_post_spendable("archived")

    def test_jump_over_step_refused(self):
        with self.assertRaises(story_index_lib.PostStateError):
            story_index_lib.transition_post_state("audio", "final")

    def test_store_persists_and_archives(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "post-states.json")
            store = story_index_lib.PostStateStore(path=path)
            self.assertEqual(store.get_state("s1"), "audio")
            store.set_state("s1", "images")
            store.set_state("s1", "draft")
            self.assertIn("ركّب المسودة", store.next_step("s1"))
            store.archive("s1")
            self.assertEqual(store.get_state("s1"), "archived")
            self.assertFalse(store.spendable("s1"))
            with self.assertRaises(story_index_lib.PostStateError):
                store.set_state("s1", "draft")
            # مخزن جديد على الملف نفسه يقرأ الحالة المحفوظة.
            store2 = story_index_lib.PostStateStore(path=path)
            self.assertEqual(store2.get_state("s1"), "archived")

    def test_daily_next_step_text(self):
        self.assertIn("الراوي",
                      daily_lib.next_step_text("audio"))
        self.assertIn("مؤرشف",
                      daily_lib.next_step_text("archived"))


# --------------------------------------------- 4. أمان إعادة التشغيل
class TestIdempotency(unittest.TestCase):
    def test_run_once_skips_second_call(self):
        with tempfile.TemporaryDirectory() as td:
            store = idempotency_lib.IdempotencyStore(td)
            calls = []

            def work():
                calls.append(1)
                return {"video": "v.mp4"}

            skipped, result = store.run_once("k1", "produce", work)
            self.assertFalse(skipped)
            skipped, result = store.run_once("k1", "produce", work)
            self.assertTrue(skipped)
            self.assertEqual(result, {"video": "v.mp4"})
            self.assertEqual(len(calls), 1)

    def test_failed_step_leaves_no_marker(self):
        with tempfile.TemporaryDirectory() as td:
            store = idempotency_lib.IdempotencyStore(td)

            def boom():
                raise RuntimeError("انقطاع")

            with self.assertRaises(RuntimeError):
                store.run_once("k1", "produce", boom)
            self.assertIsNone(store.is_done("k1", "produce"))

    def test_run_keys_are_stable_and_distinct(self):
        self.assertEqual(
            idempotency_lib.daily_run_key("morning", 3, "2026-12-01"),
            "daily-2026-12-01-morning-3")
        self.assertNotEqual(
            idempotency_lib.daily_run_key("morning", 3, "2026-12-01"),
            idempotency_lib.daily_run_key("morning", 3, "2026-12-02"))
        self.assertTrue(idempotency_lib.batch_run_key(
            5, fingerprint="abc123").startswith("batch-5-"))

    def test_daily_rerun_skips_produce_and_publish(self):
        with tempfile.TemporaryDirectory() as td:
            runs_dir = os.path.join(td, "runs")
            os.makedirs(runs_dir)
            cfg = {"paths": {"queue_file": os.path.join(
                td, "queue.md"), "videos_dir": td},
                   "veo": {"balance_units": 40}}  # دون سقف Lite — مسار الإنتاج المجاني
            with open(cfg["paths"]["queue_file"], "w",
                      encoding="utf-8") as f:
                f.write("# طابور قصص\n\n## في الانتظار\n\n1. **قصة الاختبار** — منشور واحد\n")
            calls = {"produce": 0, "publish": 0}

            def ready_fn(story):
                return True, "story", "proj", ""

            def produce_fn(c, slug, project, out):
                calls["produce"] += 1
                _write(out)
                return 0

            def check_fn(v):
                return {"passed": True, "checks": []}

            def thumb_fn(v, hook, out):
                return out

            def publish_fn(c, v, t, cap, thumb):
                calls["publish"] += 1
                return 0

            plan = daily_lib.plan_daily(cfg, "morning",
                                        ready_fn=ready_fn)
            rc, _ = daily_lib.execute_daily(
                cfg, plan, produce_fn, check_fn, thumb_fn, publish_fn,
                runs_dir)
            self.assertEqual(rc, 0)
            rc, result = daily_lib.execute_daily(
                cfg, plan, produce_fn, check_fn, thumb_fn, publish_fn,
                runs_dir)
            self.assertEqual(rc, 0)
            self.assertEqual(calls, {"produce": 1, "publish": 1})
            self.assertEqual(result["steps"]["produce"]["status"],
                             "reused")
            self.assertTrue(result["steps"]["publish"]["reused"])

    def test_daily_archived_post_refuses_before_spend(self):
        with tempfile.TemporaryDirectory() as td:
            runs_dir = os.path.join(td, "runs")
            os.makedirs(runs_dir)
            cfg = {"paths": {"queue_file": os.path.join(
                td, "queue.md"), "videos_dir": td},
                   "veo": {"balance_units": 40}}  # دون سقف Lite — مسار الإنتاج المجاني
            with open(cfg["paths"]["queue_file"], "w",
                      encoding="utf-8") as f:
                f.write("# طابور قصص\n\n## في الانتظار\n\n1. **قصة الاختبار** — منشور واحد\n")
            store = story_index_lib.PostStateStore(
                path=os.path.join(td, "post-states.json"))
            store.set_state("story", "images")
            store.set_state("story", "draft")
            store.set_state("story", "final")
            store.set_state("story", "published")
            store.archive("story")

            def ready_fn(story):
                return True, "story", "proj", ""

            plan = daily_lib.plan_daily(cfg, "morning",
                                        ready_fn=ready_fn)
            with self.assertRaises(daily_lib.DailyError):
                daily_lib.execute_daily(
                    cfg, plan, lambda *a: 0, lambda v: {"passed": True},
                    lambda v, h, o: o, lambda *a: 0, runs_dir,
                    post_store=store)

    def test_batch_rerun_skips_produce_no_double_spend(self):
        with tempfile.TemporaryDirectory() as td:
            runs_dir = os.path.join(td, "runs")
            videos_dir = os.path.join(td, "videos")
            os.makedirs(videos_dir)
            cfg = {"paths": {"queue_file": os.path.join(
                td, "queue.md"), "videos_dir": videos_dir},
                   "veo": {"balance_units": 500}}
            with open(cfg["paths"]["queue_file"], "w",
                      encoding="utf-8") as f:
                f.write("# طابور قصص\n\n## في الانتظار\n\n1. **قصة الاختبار** — منشور واحد\n")
            calls = {"produce": 0, "spend": 0}

            def ready_fn(entry):
                return True, "story", "proj", ""

            def produce_fn(c, slug, project, out):
                calls["produce"] += 1
                _write(out)
                return 0

            def check_fn(v):
                return {"passed": True, "checks": []}

            def thumb_fn(v, hook, out):
                return out

            def spend_fn(units):
                calls["spend"] += 1
                return 380

            # فيديو Veo جاهز قبل التخطيط — وإلا سُجلت القصة
            # needs-flow ولم يُستدعَ الإنتاج أصلًا.
            _fake_video(videos_dir, "story-batch.mp4")
            plan = batch_lib.plan_batch(cfg, 1, source="veo",
                                        ready_fn=ready_fn)
            rc, _ = batch_lib.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn, runs_dir,
                record_spend_fn=spend_fn, use_cache=False)
            self.assertEqual(rc, 0)
            rc, result = batch_lib.execute_batch(
                cfg, plan, produce_fn, check_fn, thumb_fn, runs_dir,
                record_spend_fn=spend_fn, use_cache=False)
            self.assertEqual(rc, 0)
            self.assertEqual(calls["produce"], 1)
            self.assertEqual(calls["spend"], 1)
            self.assertEqual(result["total_spent_units"], 0)


# --------------------------- 5. فتحات الريندر والتوازي المسمّى
class TestRenderSlots(unittest.TestCase):
    def test_measured_slots_on_this_vm_is_one(self):
        # مقاسة 2026-12-01: الذاكرة الكلية 7934 ميجا < 8 جيجا.
        self.assertEqual(batch_lib.MAX_RENDER_SLOTS, 1)
        self.assertEqual(batch_lib.max_render_slots(8 * 1024 ** 3), 1)
        self.assertEqual(batch_lib.max_render_slots(16 * 1024 ** 3), 2)
        self.assertEqual(batch_lib.max_render_slots(4 * 1024 ** 3), 1)

    def test_provider_concurrency_default_three(self):
        self.assertEqual(batch_lib.MAX_PROVIDER_CONCURRENT, 3)
        self.assertEqual(batch_lib.max_provider_concurrent({}), 3)
        self.assertEqual(batch_lib.max_provider_concurrent(
            {"batch": {"max_provider_concurrent": 2}}), 2)
        with self.assertRaises(batch_lib.BatchError):
            batch_lib.max_provider_concurrent(
                {"batch": {"max_provider_concurrent": 0}})

    def test_slot_conflict_names_holder(self):
        with tempfile.TemporaryDirectory() as td:
            slots = batch_lib.RenderSlots(td, slots=1)
            ok, holder = slots.acquire("batch-1-story")
            self.assertTrue(ok)
            ok2, holder2 = slots.acquire("batch-2-other")
            self.assertFalse(ok2)
            self.assertEqual(holder2, "batch-1-story")
            slots.release("batch-1-story")
            ok3, _ = slots.acquire("batch-2-other")
            self.assertTrue(ok3)

    def test_execute_batch_reports_render_conflict(self):
        with tempfile.TemporaryDirectory() as td:
            runs_dir = os.path.join(td, "runs")
            videos_dir = os.path.join(td, "videos")
            os.makedirs(videos_dir)
            cfg = {"paths": {"queue_file": os.path.join(
                td, "queue.md"), "videos_dir": videos_dir},
                   "veo": {"balance_units": 40}}  # دون سقف Lite — مسار الإنتاج المجاني
            with open(cfg["paths"]["queue_file"], "w",
                      encoding="utf-8") as f:
                f.write("# طابور قصص\n\n## في الانتظار\n\n1. **قصة الاختبار** — منشور واحد\n")
            # احجز الفتحة الوحيدة بحائز آخر قبل التنفيذ.
            slots = batch_lib.RenderSlots(runs_dir, slots=1)
            slots.acquire("holder-outside")

            def ready_fn(entry):
                return True, "story", "proj", ""

            plan = batch_lib.plan_batch(cfg, 1, source="openmontage",
                                        ready_fn=ready_fn)
            rc, result = batch_lib.execute_batch(
                cfg, plan, lambda *a: 0,
                lambda v: {"passed": True, "checks": []},
                lambda v, h, o: o, runs_dir)
            self.assertEqual(rc, 1)
            self.assertEqual(result["stories"][0]["status"],
                             "render-conflict")
            self.assertIn("holder-outside",
                          result["stories"][0]["reason"])


# ----------------- 6. تحقق صارم + بوابة الميزانية قبل أي صرف
class TestGenerationValidation(unittest.TestCase):
    def test_supported_values_pass(self):
        out = request_flow_lib.validate_generation_inputs(
            duration_seconds="8s", quality="720p", aspect="9:16")
        self.assertEqual(out["duration_seconds"], 8)
        self.assertEqual(out["quality"], "720p")
        self.assertEqual(out["aspect"], "9:16")

    def test_duration_5s_rejected_no_silent_conversion(self):
        with self.assertRaises(
                request_flow_lib.GenerationInputError) as cm:
            request_flow_lib.validate_generation_inputs(
                duration_seconds="5s")
        self.assertEqual(cm.exception.exit_code, 2)
        self.assertIn("5", str(cm.exception))

    def test_quality_1080p_rejected(self):
        with self.assertRaises(
                request_flow_lib.GenerationInputError):
            request_flow_lib.validate_generation_inputs(
                duration_seconds=8, quality="1080p")

    def test_aspect_rejected(self):
        with self.assertRaises(
                request_flow_lib.GenerationInputError):
            request_flow_lib.validate_generation_inputs(
                duration_seconds=8, aspect="21:9")

    def test_budget_gate_accepts_within_budget(self):
        out = request_flow_lib.check_generation_budget(
            "veo-3.1-fast", 8, quality="720p",
            estimate_fn=lambda m, d, quality="720p": 20,
            check_budget_fn=lambda credits: (True, "ضمن الميزانية"))
        self.assertEqual(out["estimated_credits"], 20)

    def test_budget_gate_refuses_over_budget_before_spend(self):
        with self.assertRaises(
                request_flow_lib.BudgetExceededError) as cm:
            request_flow_lib.check_generation_budget(
                "veo-3.1-fast", 8, quality="720p",
                estimate_fn=lambda m, d, quality="720p": 100,
                check_budget_fn=lambda credits: (
                    False, "تجاوز سقف اليوم (80 وحدة)"))
        self.assertEqual(cm.exception.exit_code, 3)
        self.assertIn("80", str(cm.exception))

    def test_budget_checked_after_validation(self):
        # مدة مرفوضة لا تصل إلى تقدير التكلفة إطلاقًا.
        calls = []
        with self.assertRaises(
                request_flow_lib.GenerationInputError):
            request_flow_lib.check_generation_budget(
                "veo-3.1-fast", "5s",
                estimate_fn=lambda *a, **k: calls.append(1) or 20,
                check_budget_fn=lambda c: (True, ""))
        self.assertEqual(calls, [])

    def test_missing_cost_ledger_interface_fails_loud(self):
        # تُخفى الدالتان مؤقتًا إن وُجدتا (قد يسلّمهما عاملهما
        # قبل تشغيل هذا الاختبار) ثم تُعادان.
        import lib.cost_ledger as cl
        saved = {}
        for name in ("estimate_generation_cost", "check_budget"):
            if hasattr(cl, name):
                saved[name] = getattr(cl, name)
                delattr(cl, name)
        try:
            with self.assertRaises(
                    request_flow_lib.RequestFlowError) as cm:
                request_flow_lib.check_generation_budget(
                    "veo-3.1-fast", 8)
            self.assertIn("cost_ledger", str(cm.exception))
        finally:
            for name, fn in saved.items():
                setattr(cl, name, fn)

    def test_error_codes_are_stable(self):
        self.assertEqual(errors_lib.error_code(
            "generation_input_invalid"), "STUDIO-FLOW-001")
        self.assertEqual(errors_lib.error_code(
            "generation_budget_exceeded"), "STUDIO-FLOW-002")
        explained = errors_lib.explain_error(
            "مدة توليد غير مدعومة: 5 ثوانٍ")
        self.assertEqual(explained["category"],
                         "generation_input_invalid")
        explained2 = errors_lib.explain_error(
            "تجاوز ميزانية التوليد — التكلفة المقدَّرة 100 وحدة")
        self.assertEqual(explained2["category"],
                         "generation_budget_exceeded")


# --------------------------- 7. طابور «طلب واحد قيد التنفيذ»
class TestBatchQueue(unittest.TestCase):
    def test_one_running_blocks_next(self):
        with tempfile.TemporaryDirectory() as td:
            queue = batch_lib.BatchQueue(
                td, [{"number": 1, "title": "أ"},
                     {"number": 2, "title": "ب"}],
                max_concurrency=1)
            first = queue.next_item()
            self.assertEqual(first["number"], 1)
            self.assertIsNone(queue.next_item())
            queue.mark_done(first, status="done")
            second = queue.next_item()
            self.assertEqual(second["number"], 2)

    def test_drain_runs_sequentially_next_after_completion(self):
        with tempfile.TemporaryDirectory() as td:
            order = []
            queue = batch_lib.BatchQueue(
                td, [{"number": 1, "title": "أ"},
                     {"number": 2, "title": "ب"},
                     {"number": 3, "title": "ج"}],
                max_concurrency=1)
            results = queue.drain(
                lambda item: (order.append(item["number"]),
                              "done", None, None)[1:])
            self.assertEqual(order, [1, 2, 3])
            self.assertEqual([s for _, s, _ in results],
                             ["done", "done", "done"])

    def test_drain_stops_on_failure_without_continue(self):
        with tempfile.TemporaryDirectory() as td:
            queue = batch_lib.BatchQueue(
                td, [{"number": 1, "title": "أ"},
                     {"number": 2, "title": "ب"}],
                max_concurrency=1)

            def fn(item):
                return ("failed", "تعطل", None) \
                    if item["number"] == 1 else ("done", None, None)

            results = queue.drain(fn, continue_on_error=False)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0][1], "failed")

    def test_invalid_concurrency_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(batch_lib.BatchError):
                batch_lib.BatchQueue(td, [], max_concurrency=0)
            self.assertEqual(batch_lib.batch_max_concurrency({}), 1)
            self.assertEqual(batch_lib.batch_max_concurrency(
                {"batch": {"max_concurrency": 2}}), 2)


# --------------------------- 8. جدول متغيرات بيئة التوليد
class TestGenerationConfig(unittest.TestCase):
    def _load(self, name):
        import yaml
        root = os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))
        with open(os.path.join(root, name), encoding="utf-8") as f:
            return yaml.safe_load(f)

    def test_generation_table_documented_in_both_configs(self):
        # config.yaml ملف مستخدم محلي غير متتبَّع (غائب على CI) —
        # يُفحص فقط عند وجوده؛ أما config.example.yaml فيُفحص دائمًا.
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        names = ["config.example.yaml"]
        if os.path.isfile(os.path.join(root, "config.yaml")):
            names.insert(0, "config.yaml")
        for name in names:
            cfg = self._load(name)
            gen = cfg.get("generation") or {}
            self.assertEqual(gen.get("default_model"),
                             "veo-3.1-lite", name)
            self.assertEqual(gen.get("output_dir"),
                             "~/workspace/videos", name)
            self.assertEqual(gen.get("database_path"),
                             "runs/cost-ledger.jsonl", name)
            self.assertEqual(gen.get("credit_cap_file"),
                             "config/veo-budget.yaml", name)
            batch = cfg.get("batch") or {}
            self.assertEqual(batch.get("max_concurrency"), 1, name)
            self.assertEqual(batch.get("max_provider_concurrent"), 3,
                             name)
            self.assertEqual(batch.get("max_render_slots"), 1, name)


if __name__ == "__main__":
    unittest.main()
