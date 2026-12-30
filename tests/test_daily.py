#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات الأمر اليومي الواحد (lib.daily).

تعمل بـ `python3 -m unittest discover -s tests -v`.
كل الكتابة في مجلدات مؤقتة — لا يُمس الطابور الحقيقي ولا
أي منشور، وبلا أي إنفاق Veo (الإنتاج والفحص والنشر كلها
دوال مزيفة محقونة).
"""
import json
import math
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import daily
from lib import publish

QUEUE_TEXT = """# طابور قصص

## في الانتظار

4. **العنزة المباركة** — تحتاج جزأين
5. **عجائب الصدقة** — منشور واحد
"""


def _cfg(tmpdir, balance=750):
    queue = os.path.join(tmpdir, "queue.md")
    with open(queue, "w", encoding="utf-8") as f:
        f.write(QUEUE_TEXT)
    return {
        "paths": {
            "queue_file": queue,
            "videos_dir": os.path.join(tmpdir, "videos"),
            "runs_dir": os.path.join(tmpdir, "runs"),
        },
        "publish": {"page_id": "1048148471706586",
                    "youtube_channel_id": "UCz5VeqN-eolCaCPGTpiWtJw"},
        "veo": {"balance_units": balance, "renews": "2026-12-13",
                "daily_cost_min": 100, "daily_cost_max": 140},
    }


def _ready(story):
    if story["number"] == 4:
        return True, "anza", "anza-part1", ""
    return False, None, None, "يحتاج تجهيز مشروع"


class TestDecidePath(unittest.TestCase):
    def test_morning_with_balance_is_veo(self):
        path, _reason = daily.decide_path("morning", 750)
        self.assertEqual(path, "veo")

    def test_morning_low_balance_falls_back(self):
        # سقف Veo Lite اليومي المعتمد 50 كريدت (2026-12-13).
        path, _reason = daily.decide_path("morning", 49)
        self.assertEqual(path, "openmontage")
        path, _reason = daily.decide_path("morning", 10)
        self.assertEqual(path, "openmontage")

    def test_morning_at_threshold_is_veo(self):
        path, _reason = daily.decide_path("morning", 50)
        self.assertEqual(path, "veo")

    def test_evening_always_openmontage(self):
        path, _reason = daily.decide_path("evening", 750)
        self.assertEqual(path, "openmontage")

    def test_unknown_balance_falls_back(self):
        path, _reason = daily.decide_path("morning", None)
        self.assertEqual(path, "openmontage")


class TestFirstComment(unittest.TestCase):
    def test_multi_part_comment(self):
        text = daily.build_first_comment(
            "العنزة", "الصبر يحوّل الأرض البور إلى جنة.",
            "لو كنت مكانه، كنت عملت إيه؟", 2)
        self.assertIn("الصبر يحوّل الأرض البور إلى جنة", text)
        self.assertIn("لو كنت مكانه، كنت عملت إيه؟", text)
        self.assertIn("الجزء الثاني بكرة 8:30 مساءً", text)

    def test_final_part_comment(self):
        text = daily.build_first_comment("قصة", "عبرة.", "سؤال؟", 1)
        self.assertIn("ابعتها في رسائل الصفحة", text)
        self.assertNotIn("الجزء الثاني", text)

    def test_story_parts(self):
        self.assertEqual(daily.story_parts("تحتاج 3 أجزاء"), 3)
        self.assertEqual(daily.story_parts("منشور واحد"), 1)
        self.assertEqual(daily.story_parts(""), 1)


class TestPlan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp)

    def test_morning_plan_dry_run(self):
        plan = daily.plan_daily(self.cfg, "morning",
                                ready_fn=_ready)
        self.assertEqual(plan["story"]["title"], "العنزة المباركة")
        self.assertEqual(plan["story"]["parts"], 2)
        self.assertEqual(plan["path"], "veo")
        self.assertTrue(plan["ready"])
        self.assertEqual(plan["project"], "anza-part1")
        self.assertIn("الجزء الثاني بكرة 8:30 مساءً",
                      plan["first_comment"])
        self.assertIn("#قصص_وعبر", plan["caption"])
        self.assertIsNone(plan["fb_argv"])  # بلا فيديو جاهز بعد
        self.assertIsNone(plan["yt_payload"])
        cinematic = plan["cinematic_animation"]
        self.assertEqual(cinematic["mode"],
                         "cinematic_animation")
        self.assertEqual(
            cinematic["allocation"]["generated_clip_budget"], 0)
        self.assertTrue(
            cinematic["allocation"]["reserve_for_evening"])

    def test_evening_plan_is_openmontage(self):
        plan = daily.plan_daily(self.cfg, "evening",
                                ready_fn=_ready)
        self.assertEqual(plan["path"], "openmontage")
        cinematic = plan["cinematic_animation"]
        self.assertEqual(
            cinematic["allocation"]["generated_clip_budget"], 5)
        self.assertIn("فيلم متحرك داخل الخط اليومي",
                      daily.format_plan(plan))

    def test_low_balance_morning_falls_back(self):
        cfg = _cfg(self.tmp, balance=49)
        plan = daily.plan_daily(cfg, "morning", ready_fn=_ready)
        self.assertEqual(plan["path"], "openmontage")

    @unittest.skipUnless(
        # جولة v0.1.41 (إصلاح CI) — السبب الجذري: plan_daily يبني
        # fb_argv عبر facebook_argv الذي يرفع PublishError إن غاب
        # ثنائي facebook-cli (في /opt/hatch/bin محليًا فقط، لا
        # يُثبَّت في CI) فيرجع fb_argv ‏None. الاختبار يفحص بناء
        # الحمولات على آلة مهيأة، لا في نسخة CI عارية.
        publish.find_facebook_bin() is not None,
        "facebook-cli غائب — بيئة CI")
    def test_ready_video_builds_payloads(self):
        videos = os.path.join(self.tmp, "videos")
        os.makedirs(videos, exist_ok=True)
        video = os.path.join(videos, "ready.mp4")
        with open(video, "wb") as f:
            f.write(b"fake")
        plan = daily.plan_daily(self.cfg, "morning", video=video,
                                ready_fn=_ready)
        self.assertTrue(plan["video_ready"])
        self.assertIsNotNone(plan["fb_argv"])
        self.assertIn("pages", plan["fb_argv"])
        self.assertIsNotNone(plan["yt_payload"])
        self.assertEqual(plan["yt_payload"]["method"],
                         "youtube.videos.insert")

    def test_empty_queue_raises(self):
        cfg = _cfg(self.tmp)
        with open(cfg["paths"]["queue_file"], "w",
                  encoding="utf-8") as f:
            f.write("# طابور\n\n## في الانتظار\n\n")
        with self.assertRaises(daily.DailyError):
            daily.plan_daily(cfg, "morning", ready_fn=_ready)

    def test_bad_slot_raises(self):
        with self.assertRaises(daily.DailyError):
            daily.plan_daily(self.cfg, "noon", ready_fn=_ready)


class TestExecute(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp)
        self.runs_dir = self.cfg["paths"]["runs_dir"]
        self.calls = []

    def _fakes(self, produce_rc=0, check_passed=True, publish_rc=0):
        def produce_fn(cfg, slug, project, out):
            self.calls.append(("produce", slug, project))
            return produce_rc

        def check_fn(video):
            self.calls.append(("check", video))
            return {"passed": check_passed, "checks": []}

        def thumbnail_fn(video, hook, out):
            self.calls.append(("thumbnail", video))
            return out

        def publish_fn(cfg, video, title, caption, thumb):
            self.calls.append(("publish", video))
            return publish_rc

        return produce_fn, check_fn, thumbnail_fn, publish_fn

    def test_execute_openmontage_full_flow(self):
        cfg = _cfg(self.tmp, balance=49)  # بديل OpenMontage
        plan = daily.plan_daily(cfg, "morning", ready_fn=_ready)
        fns = self._fakes()
        rc, result = daily.execute_daily(cfg, plan, *fns,
                                         runs_dir=self.runs_dir)
        self.assertEqual(rc, 0)
        self.assertEqual(result["steps"]["produce"]["status"], "done")
        self.assertTrue(result["steps"]["check"]["passed"])
        self.assertIn("thumbnail", result["steps"])
        self.assertEqual(result["steps"]["publish"]["status"], "done")
        self.assertIn("first_comment", result["steps"])
        self.assertEqual([c[0] for c in self.calls],
                         ["produce", "check", "thumbnail", "publish"])
        saved = [f for f in os.listdir(self.runs_dir)
                 if f.startswith("daily-")]
        self.assertEqual(len(saved), 1)
        with open(os.path.join(self.runs_dir, saved[0]),
                  encoding="utf-8") as f:
            self.assertEqual(json.load(f)["slot"], "morning")

    def test_execute_veo_without_video_stops(self):
        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        self.assertEqual(plan["path"], "veo")
        fns = self._fakes()
        rc, result = daily.execute_daily(self.cfg, plan, *fns,
                                         runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertEqual(result["steps"]["produce"]["status"],
                         "needs-flow")
        self.assertEqual(self.calls, [])  # لم يُستدعَ شيء

    def test_execute_check_failure_stops_before_publish(self):
        cfg = _cfg(self.tmp, balance=49)
        plan = daily.plan_daily(cfg, "morning", ready_fn=_ready)
        fns = self._fakes(check_passed=False)
        rc, result = daily.execute_daily(cfg, plan, *fns,
                                         runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertFalse(result["steps"]["check"]["passed"])
        self.assertNotIn("publish", result["steps"])
        self.assertEqual([c[0] for c in self.calls],
                         ["produce", "check"])


class TestAuditFixes20261218(unittest.TestCase):
    """عيوب تدقيق 2026-12-18: معضلة fail-open وحالات حدية."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp, balance=49)
        self.runs_dir = self.cfg["paths"]["runs_dir"]
        self.calls = []

    def _fakes(self, check_passed=True):
        def produce_fn(cfg, slug, project, out):
            self.calls.append("produce")
            return 0

        def check_fn(video):
            self.calls.append("check")
            return {"passed": check_passed, "checks": []}

        def thumbnail_fn(video, hook, out):
            self.calls.append("thumbnail")
            return out

        def publish_fn(cfg, video, title, caption, thumb):
            self.calls.append("publish")
            return 0

        return produce_fn, check_fn, thumbnail_fn, publish_fn

    def test_dilemma_variants_detected_innocent_numbers_pass(self):
        for text in ("اكتب 1 أو 2", "اكتب ١ أو ٢", "اكتب١أو٢",
                     "اكتب 1، أو 2", "اختر 1 أو 2", "1 أو 2؟",
                     "صوّت: ١ ولا ٢", "علق برقم 1 أو رقم 2"):
            self.assertTrue(daily.dilemma_present(text), text)
        for text in ("عمره 1 أو 2 سنة", "الجزء 1 أو 2",
                     "اكتب 12 أو 2", "قصة عن الصبر"):
            self.assertFalse(daily.dilemma_present(text), text)
        self.assertEqual(
            daily._clean_ai_caption("اكتب ١ أو ٢\nسطر صالح"),
            "سطر صالح")

    def test_growth_failure_does_not_pass_dilemma(self):
        # العيب الأصلي: استثناء growth_patterns كان يضبط
        # dilemma_absent=True فيمر الفيديو بلا فحص معضلة.
        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        plan["caption"] += "\nاكتب ١ أو ٢"
        with mock.patch("lib.growth_kit.pronounce_check",
                        side_effect=RuntimeError("growth boom")):
            rc, result = daily.execute_daily(
                self.cfg, plan, *self._fakes(),
                runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertNotIn("publish", self.calls)
        self.assertFalse(
            result["steps"]["growth_patterns"]["dilemma_absent"])
        self.assertFalse(result["steps"]["dilemma_check"]["absent"])

    def test_growth_failure_without_dilemma_still_publishes(self):
        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        with mock.patch("lib.growth_kit.pronounce_check",
                        side_effect=RuntimeError("growth boom")):
            rc, result = daily.execute_daily(
                self.cfg, plan, *self._fakes(),
                runs_dir=self.runs_dir)
        self.assertEqual(rc, 0)
        self.assertIn("publish", self.calls)
        self.assertIn("growth boom",
                      result["steps"]["growth_patterns"]["error"])
        self.assertTrue(
            result["steps"]["growth_patterns"]["dilemma_absent"])

    def test_corrupt_timing_blocks_publish_and_is_recorded(self):
        timing = os.path.join(self.tmp, "timing.json")
        with open(timing, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.cfg["hook_gate"] = {"timing_file": timing}
        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        rc, result = daily.execute_daily(
            self.cfg, plan, *self._fakes(), runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertNotIn("publish", self.calls)
        self.assertIn("timing_error", result["steps"])

    def test_spoken_dilemma_in_timing_blocks_publish(self):
        timing = os.path.join(self.tmp, "timing.json")
        with open(timing, "w", encoding="utf-8") as f:
            json.dump([
                {"start": 0, "end": 1.5,
                 "text": "صدمة في السوق اليوم"},
                {"start": 1.5, "end": 4,
                 "text": "خسر 500 جنيه فجأة"},
                {"start": 4, "end": 6, "text": "اكتب 1 أو 2"},
            ], f, ensure_ascii=False)
        self.cfg["hook_gate"] = {"timing_file": timing}
        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        rc, result = daily.execute_daily(
            self.cfg, plan, *self._fakes(), runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertNotIn("publish", self.calls)
        self.assertFalse(result["steps"]["dilemma_check"]["absent"])

    def test_post_state_failure_recorded_not_silent(self):
        class Store:
            def get_state(self, slug):
                return "audio"

            def require_spendable(self, slug):
                return None

            def set_state(self, slug, state):
                raise OSError("disk full")

        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        rc, result = daily.execute_daily(
            self.cfg, plan, *self._fakes(), runs_dir=self.runs_dir,
            post_store=Store())
        self.assertEqual(rc, 0)
        warnings = result["steps"]["post_state_warnings"]
        self.assertTrue(any("disk full" in w["error"]
                            for w in warnings))

    def test_failure_result_saved_to_runs_dir(self):
        plan = daily.plan_daily(self.cfg, "morning", ready_fn=_ready)
        rc, result = daily.execute_daily(
            self.cfg, plan, *self._fakes(check_passed=False),
            runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        saved = [f for f in os.listdir(self.runs_dir)
                 if f.startswith("daily-")]
        self.assertEqual(len(saved), 1)
        with open(os.path.join(self.runs_dir, saved[0]),
                  encoding="utf-8") as f:
            self.assertEqual(json.load(f)["exit_code"], 1)
        self.assertTrue(result["result_path"].endswith(saved[0]))

    def test_ai_config_inf_and_bool_do_not_crash_or_pass(self):
        conf = daily.ai_config({"daily_ai": {
            "min_score": float("inf"), "cache_ttl": True}})
        self.assertEqual(conf["min_score"], daily.AI_MIN_SCORE)
        self.assertEqual(conf["cache_ttl"], daily.AI_CACHE_TTL)
        conf = daily.ai_config({"daily_ai": {"min_score": True}})
        self.assertEqual(conf["min_score"], daily.AI_MIN_SCORE)

    def test_ai_invalid_score_rejected_not_bypassed(self):
        for score in (math.nan, "90", None, float("inf")):
            def ai_fn(task, prompt, **kw):
                return {"text": "نص صالح تمامًا",
                        "score": {"score": score},
                        "provider": "x"}
            hook, caption, pieces = daily.daily_ai_pieces(
                {}, {"title": "قصة"}, "morning", ai_fn=ai_fn)
            self.assertIsNone(hook, score)
            self.assertIsNone(caption, score)
            self.assertEqual(pieces["hook"]["status"],
                             "rejected_low_score", score)

    def test_story_parts_spelling_variants(self):
        self.assertEqual(daily.story_parts("يحتاج جزئين"), 2)
        self.assertEqual(daily.story_parts("تحتاج 3 اجزاء"), 3)
        self.assertEqual(daily.story_parts("تحتاج ثلاثة أجزاء"), 3)
        self.assertEqual(daily.story_parts(None), 1)

    def test_first_comment_invalid_parts(self):
        text = daily.build_first_comment("قصة", "عبرة", "سؤال؟", None)
        self.assertIn("ابعتها في رسائل الصفحة", text)


class TestAuditFixes20261229(unittest.TestCase):
    """تدقيق 29 ديسمبر 2026: قياس تحسين موصول وحارس مكرر
    قبل publish_fn وبوابة هوك غير مقاسة لا تمر بالمثال."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp, balance=49)
        self.runs_dir = self.cfg["paths"]["runs_dir"]
        self.calls = []

    def _fakes(self):
        def produce_fn(cfg, slug, project, out):
            self.calls.append("produce")
            return 0

        def check_fn(video):
            self.calls.append("check")
            return {"passed": True, "checks": []}

        def thumbnail_fn(video, hook, out):
            self.calls.append("thumbnail")
            return out

        def publish_fn(cfg, video, title, caption, thumb):
            self.calls.append("publish")
            return 0

        return produce_fn, check_fn, thumbnail_fn, publish_fn

    def _execute(self):
        plan = daily.plan_daily(self.cfg, "morning",
                                ready_fn=_ready)
        return plan, daily.execute_daily(
            self.cfg, plan, *self._fakes(),
            runs_dir=self.runs_dir)

    def test_duplicate_today_blocks_before_publish_fn(self):
        plan = daily.plan_daily(self.cfg, "morning",
                                ready_fn=_ready)
        self.cfg["publish_readiness"] = {"todays_posts": [
            {"title": plan["title"], "status": "published"}]}
        rc, result = daily.execute_daily(
            self.cfg, plan, *self._fakes(),
            runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertNotIn("publish", self.calls)
        self.assertEqual(result["steps"]["publish"]["status"],
                         "duplicate_blocked")
        guard = result["publish_readiness"]["duplicate_guard"]
        self.assertTrue(guard["blocked"])
        self.assertEqual(guard["status"], "duplicate_blocked")
        # الحظر سُجّل بنيويًا في سجل الجاهزية.
        log = os.path.join(self.runs_dir,
                           "publish-readiness.jsonl")
        with open(log, encoding="utf-8") as fh:
            row = json.loads(fh.readline())
        self.assertIn("duplicate_blocked", row["blockers"])

    def test_no_todays_posts_is_unavailable_not_zero(self):
        _plan, (rc, result) = self._execute()
        self.assertEqual(rc, 0)
        self.assertIn("publish", self.calls)
        guard = result["publish_readiness"]["duplicate_guard"]
        self.assertEqual(guard["status"], "unavailable")
        self.assertIsNone(guard["checked_count"])
        self.assertFalse(guard["blocked"])
        self.assertIsNone(
            result["publish_readiness"]["todays_posts_source"])

    def test_explicit_empty_todays_posts_is_clear_zero(self):
        self.cfg["publish_readiness"] = {"todays_posts": []}
        _plan, (rc, result) = self._execute()
        self.assertEqual(rc, 0)
        guard = result["publish_readiness"]["duplicate_guard"]
        self.assertEqual(guard["status"], "clear")
        self.assertEqual(guard["checked_count"], 0)

    def test_self_improvement_measures_readiness_log_rows(self):
        os.makedirs(self.runs_dir, exist_ok=True)
        log = os.path.join(self.runs_dir,
                           "publish-readiness.jsonl")
        with open(log, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"slot": "fb morning", "planned": "09:00",
                 "actual": "09:00"}) + "\n")
            fh.write(json.dumps(
                {"slot": "fb evening", "planned": "20:30",
                 "actual": "21:30", "reason": "card late"})
                + "\n")
            fh.write("{broken json\n")
        _plan, (rc, result) = self._execute()
        self.assertEqual(rc, 0)
        step = result["steps"]["self_improvement"]
        self.assertEqual(
            step["publish_timing"]["measured"], 2)
        self.assertEqual(step["focus"]["domain"],
                         "reliability")
        inputs = result["self_improvement_inputs"]
        self.assertEqual(inputs["publish_slots_count"], 2)
        self.assertEqual(inputs["publish_slots_source"], log)

    def test_self_improvement_uses_cfg_metrics_candidates(self):
        self.cfg["self_improvement"] = {
            "metrics": {
                "retention": {"score": 0.3, "sample": 5},
                "reliability": {"score": 0.9, "sample": 5}},
            "candidates": [{
                "domain": "retention", "kind": "mechanical",
                "title": "إصلاح هوك", "target": "lib/x.py",
                "risk": "low", "evidence_count": 3,
                "heldout_cases": 4, "edit_count": 1,
                "baseline_score": 0.5,
                "candidate_score": 0.7,
                "reversible": True, "paid": False,
                "verification_passed": True}],
        }
        _plan, (rc, result) = self._execute()
        self.assertEqual(rc, 0)
        step = result["steps"]["self_improvement"]
        self.assertEqual(step["focus"]["domain"], "retention")
        self.assertEqual(step["adopted_count"], 1)
        self.assertEqual(
            result["self_improvement_inputs"]
            ["metrics_source"],
            "cfg.self_improvement.metrics")

    def test_example_config_requires_timing_and_gate_blocks(self):
        root = os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))
        with open(os.path.join(root, "config.example.yaml"),
                  encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("hook_gate:\n  require_timing: true",
                      text)
        self.cfg["hook_gate"] = {"require_timing": True}
        _plan, (rc, result) = self._execute()
        self.assertEqual(rc, 1)
        self.assertNotIn("publish", self.calls)
        self.assertFalse(
            result["steps"]["hook_gate"]["measured"])


if __name__ == "__main__":
    unittest.main()
