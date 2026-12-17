#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات توصيل studio-ai بخط daily — بلا شبكة إطلاقًا.

هوك وكابشن اليوم عبر مهمتي hook/caption بسياق القناة وكاش
وحد جودة، وfallback مستقل لكل قطعة عند فشل النموذج/الحصة/
درجة دون الحد — الخطة لا تنكسر أبدًا بسبب النموذج،
والتجريبي في CLI بلا إنفاق إلا بـ--ai صريح.
"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import daily
from lib import studio_ai

QUEUE_TEXT = """# طابور قصص

## في الانتظار

4. **العنزة المباركة** — تحتاج جزأين
"""

STRONG_HOOK = "هل تصدق أن عنزة صغيرة صارت أشهر مخلوق في القاهرة؟"
STRONG_CAPTION = (
    "اكتب 1 أو 2: كنت هتصدق الحكاية دي ولا لأ؟\n"
    "عنزة صغيرة قلبت حياة رجل فقير رأسًا على عقب في ليلة "
    "واحدة، والناس كلها وقفت تتفرج مش مصدقة اللي بيحصل.\n"
    "بس اللي حصل بعد كده هو المفاجأة الحقيقية اللي محدش "
    "كان متوقعها أبدًا.")


def _cfg(tmpdir, daily_ai=None, balance=49):
    queue = os.path.join(tmpdir, "queue.md")
    with open(queue, "w", encoding="utf-8") as f:
        f.write(QUEUE_TEXT)
    cfg = {
        "paths": {"queue_file": queue,
                  "videos_dir": os.path.join(tmpdir, "videos"),
                  "runs_dir": os.path.join(tmpdir, "runs")},
        "publish": {"page_id": "1048148471706586"},
        "veo": {"balance_units": balance},
    }
    if daily_ai is not None:
        cfg["daily_ai"] = daily_ai
    return cfg


def _ready(story):
    return True, "anza", "anza-part1", ""


def _fake_ai(calls, hook=STRONG_HOOK, caption=STRONG_CAPTION,
             hook_score=90, caption_score=90):
    def ai_fn(task, prompt, **kw):
        calls.append({"task": task, "prompt": prompt, "kw": kw})
        text = hook if task == "hook" else caption
        score = hook_score if task == "hook" else caption_score
        return {"task": task, "provider": "gemini-lite",
                "text": text, "cached": False,
                "quality_retries": 0,
                "score": {"score": score}}
    return ai_fn


class TestDailyAIPlan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp, daily_ai={"enabled": True})

    def _plan(self, ai_fn, **kw):
        return daily.plan_daily(
            self.cfg, "evening", moral="الصبر مفتاح الفرج.",
            question="لو كنت مكانه؟", ready_fn=_ready,
            ai_fn=ai_fn, **kw)

    def test_hook_and_caption_from_studio_ai(self):
        calls = []
        plan = self._plan(_fake_ai(calls))
        self.assertEqual([c["task"] for c in calls],
                         ["hook", "caption"])
        self.assertEqual(plan["hook"], STRONG_HOOK)
        self.assertEqual(plan["hook_source"], "studio-ai")
        self.assertEqual(plan["caption_source"], "studio-ai")
        # العنوان أول سطر، وصيغة المعضلة المحذوفة لا تظهر
        # ولو أنتجها النموذج (تُنزع في التنظيف).
        self.assertTrue(plan["caption"].startswith("العنزة المباركة"))
        self.assertNotIn("اكتب 1 أو 2", plan["caption"])
        self.assertIn("عنزة صغيرة قلبت", plan["caption"])
        self.assertIn("#قصص_وعبر", plan["caption"])
        # أول تعليق يحمل العبرة اليدوية لا جسم كابشن AI.
        self.assertIn("الصبر مفتاح الفرج", plan["first_comment"])
        self.assertNotIn("عنزة صغيرة قلبت", plan["first_comment"])
        self.assertEqual(plan["ai"]["hook"]["status"], "ok")
        self.assertEqual(plan["ai"]["caption"]["score"], 90)
        text = daily.format_plan(plan)
        self.assertIn("studio-ai هوك: ok", text)
        self.assertIn(STRONG_HOOK, text)

    def test_context_cache_and_quality_kwargs(self):
        cfg = _cfg(self.tmp, daily_ai={
            "enabled": True, "min_score": 70,
            "context": {"channel": "قصص وعبر"}})
        calls = []
        daily.plan_daily(cfg, "evening", ready_fn=_ready,
                         ai_fn=_fake_ai(calls))
        for call in calls:
            self.assertTrue(call["kw"]["use_context"])
            self.assertTrue(call["kw"]["use_cache"])
            self.assertEqual(call["kw"]["cache_ttl"], 86400)
            self.assertEqual(call["kw"]["min_score"], 70)
            self.assertEqual(call["kw"]["context"],
                             {"channel": "قصص وعبر"})
            self.assertIn("العنزة المباركة", call["prompt"])

    def test_model_failure_falls_back_without_breaking(self):
        def boom(task, prompt, **kw):
            raise RuntimeError("عطل مزود موثّق")
        plan = self._plan(boom)
        self.assertEqual(plan["hook"], "العنزة المباركة")
        self.assertEqual(plan["hook_source"], "title-fallback")
        self.assertEqual(plan["caption_source"],
                         "manual-fallback")
        self.assertIn("الصبر مفتاح الفرج", plan["caption"])
        self.assertEqual(plan["ai"]["hook"]["status"], "fallback")
        self.assertTrue(any("هوك studio-ai" in w
                            for w in plan["warnings"]))

    def test_quota_stops_second_piece(self):
        calls = []

        def quota(task, prompt, **kw):
            calls.append(task)
            raise RuntimeError("429 — نفدت الحصة اليومية")
        plan = self._plan(quota)
        self.assertEqual(calls, ["hook"])  # لا إرسال ثانٍ
        self.assertEqual(plan["ai"]["caption"]["status"],
                         "skipped_quota")
        self.assertEqual(plan["hook_source"], "title-fallback")

    def test_low_score_rejected_per_piece(self):
        calls = []
        plan = self._plan(_fake_ai(calls, hook_score=40))
        self.assertEqual(plan["ai"]["hook"]["status"],
                         "rejected_low_score")
        self.assertEqual(plan["hook"], "العنزة المباركة")
        # الكابشن الجيد يبقى — fallback مستقل لكل قطعة.
        self.assertEqual(plan["caption_source"], "studio-ai")

    def test_oversize_caption_falls_back(self):
        calls = []
        plan = self._plan(_fake_ai(
            calls, caption="اكتب 1 أو 2؟\n" + "قصة طويلة جدًا. " * 120))
        self.assertEqual(plan["caption_source"],
                         "manual-fallback")
        self.assertEqual(plan["hook_source"], "studio-ai")
        self.assertLessEqual(len(plan["caption"]), 1024)

    def test_disabled_by_default_without_section(self):
        # إعداد يدوي بلا daily_ai = مطفأ — لا شبكة في الاختبارات.
        cfg = _cfg(self.tmp)
        plan = daily.plan_daily(cfg, "evening", ready_fn=_ready)
        self.assertFalse(plan["ai"]["enabled"])
        self.assertEqual(plan["hook"], "العنزة المباركة")
        self.assertEqual(plan["caption_source"], "manual")

    def test_use_ai_false_never_calls(self):
        calls = []
        plan = self._plan(_fake_ai(calls), use_ai=False)
        self.assertEqual(calls, [])
        self.assertFalse(plan["ai"]["enabled"])

    def test_cleaning_strips_preamble_and_variant_dilemma(self):
        # انحدار التحقق الحي 2026-12-14: مقدمة «إليك الهوك»
        # وصيغة «اكتب 1 لو… أو 2 لو…» كانتا تصلان للمنشور.
        calls = []
        plan = self._plan(_fake_ai(
            calls,
            hook="إليك الهوك المقترح: " + STRONG_HOOK,
            caption=("اكتب 1 لو كنت هتواجهها، أو 2 لو كنت "
                     "هتسكت؟\nجسم الكابشن التشويقي هنا يكمل "
                     "الحكاية دون حرق نهايتها على المشاهد.")))
        self.assertEqual(plan["hook"], STRONG_HOOK)
        self.assertNotIn("اكتب 1", plan["caption"])
        self.assertIn("جسم الكابشن", plan["caption"])

    def test_ai_config_sanitizes(self):
        conf = daily.ai_config({"daily_ai": {
            "enabled": "yes", "min_score": 999,
            "use_cache": False, "cache_ttl": "x"}})
        self.assertFalse(conf["enabled"])  # True صريح فقط
        self.assertEqual(conf["min_score"], 100)
        self.assertFalse(conf["use_cache"])
        self.assertEqual(conf["cache_ttl"], 86400)


class TestDailyAIRealAskCacheContext(unittest.TestCase):
    """studio_ai.ask الحقيقي بإرسال محقون: سياق + كاش + جودة."""

    def test_second_plan_hits_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = _cfg(tmp, daily_ai={"enabled": True})
            gen_calls = []

            def gen(prompt, task, provider, system, max_tokens,
                    temp):
                gen_calls.append({"task": task, "system": system})
                return (STRONG_HOOK if task == "hook"
                        else STRONG_CAPTION)

            def ai_fn(task, prompt, **kw):
                return studio_ai.ask(
                    task, prompt, generate_fn=gen,
                    log_path=os.path.join(tmp, "usage.jsonl"),
                    cache_file=os.path.join(tmp, "cache.json"),
                    **kw)

            env = {"QISAS_STUDIO_AI_CONTEXT":
                   os.path.join(tmp, "context.json")}
            with mock.patch.dict(os.environ, env):
                plan1 = daily.plan_daily(
                    cfg, "evening", moral="الصبر مفتاح الفرج.",
                    ready_fn=_ready, ai_fn=ai_fn)
                plan2 = daily.plan_daily(
                    cfg, "evening", moral="الصبر مفتاح الفرج.",
                    ready_fn=_ready, ai_fn=ai_fn)
            self.assertEqual(plan1["hook_source"], "studio-ai")
            self.assertEqual(plan1["caption_source"], "studio-ai")
            # إرسالان فقط (هوك+كابشن) — الثانية كلها من الكاش.
            self.assertEqual(len(gen_calls), 2)
            self.assertTrue(plan2["ai"]["hook"]["cached"])
            self.assertTrue(plan2["ai"]["caption"]["cached"])
            # سياق القناة الافتراضي حُقن في system.
            self.assertTrue(all("سياق القناة" in c["system"]
                                for c in gen_calls))


class TestDailyAIExecuteAndCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp, daily_ai={"enabled": True})

    def test_thumbnail_uses_ai_hook(self):
        calls = []
        plan = daily.plan_daily(
            self.cfg, "evening", moral="عبرة.", ready_fn=_ready,
            ai_fn=_fake_ai(calls))
        seen = {}

        def thumbnail_fn(video, hook, out):
            seen["hook"] = hook
            return out

        def publish_fn(cfg, video, title, caption, thumb):
            seen["caption"] = caption
            return 0

        rc, result = daily.execute_daily(
            self.cfg, plan,
            lambda c, s, p, o: 0,
            lambda v: {"passed": True, "checks": []},
            thumbnail_fn, publish_fn,
            runs_dir=os.path.join(self.tmp, "runs"))
        self.assertEqual(rc, 0)
        self.assertEqual(seen["hook"], STRONG_HOOK)
        self.assertIn("عنزة صغيرة قلبت", seen["caption"])
        self.assertEqual(result["hook_source"], "studio-ai")
        self.assertEqual(
            result["steps"]["thumbnail"]["hook"], STRONG_HOOK)

    def _cmd(self, **kw):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), \
                mock.patch.object(
                    studio, "check_story_ready",
                    lambda cfg, s: (True, "anza",
                                    "anza-part1", "")):
            rc = studio.cmd_daily(self.cfg, slot="evening", **kw)
        return rc, buf.getvalue()

    def test_dry_run_spends_no_model_by_default(self):
        calls = []
        rc, out = self._cmd(execute=False,
                            ai_fn=_fake_ai(calls))
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [])
        self.assertIn("--ai", out)

    def test_dry_run_with_ai_previews_live(self):
        calls = []
        rc, out = self._cmd(execute=False, use_ai=True,
                            ai_fn=_fake_ai(calls))
        self.assertEqual(rc, 0)
        self.assertEqual([c["task"] for c in calls],
                         ["hook", "caption"])
        self.assertIn(STRONG_HOOK, out)

    def test_execute_enables_ai_from_config(self):
        calls = []
        with mock.patch.object(studio, "_doctor_gate",
                               return_value=[]), \
                mock.patch.object(
                    studio.daily, "execute_daily",
                    return_value=(0, {})) as execute_daily:
            rc, _out = self._cmd(execute=True,
                                 ai_fn=_fake_ai(calls))
        self.assertEqual(rc, 0)
        self.assertEqual([c["task"] for c in calls],
                         ["hook", "caption"])
        plan = execute_daily.call_args[0][1]
        self.assertEqual(plan["hook"], STRONG_HOOK)

    def test_no_ai_flag_in_help(self):
        proc = subprocess.run(
            [sys.executable, "studio.py", "daily", "--help"],
            cwd=os.path.dirname(os.path.dirname(
                os.path.abspath(__file__))),
            capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--ai", proc.stdout)
        self.assertIn("--no-ai", proc.stdout)
        self.assertIn("--ai-min-score", proc.stdout)

    def test_defaults_enable_daily_ai(self):
        section = studio.DEFAULTS["daily_ai"]
        self.assertTrue(section["enabled"])
        self.assertEqual(section["min_score"], 65)
        self.assertTrue(section["use_cache"])
        self.assertTrue(section["use_context"])


if __name__ == "__main__":
    unittest.main()
