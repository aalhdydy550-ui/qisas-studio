#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات طبقة مساعد الاستوديو (lib/studio_ai) — بلا شبكة.

الإرسال محقون دائمًا (generate_fn / local_driver) فلا اتصال
بأي مزود. تغطي: ملفات المهام الست، التوجيه، البديل عند
الفشل الموثّق، التوقف عند 429 بلا تبديل، رفض المحتوى بلا
التفاف، الخصوصية المحلية بلا رجوع سحابي، بوابة heretic
لإزالة الرفض (مغلقة/مفتوحة/غرض غير مشروع/تجاوز منصات)،
إعداد config، refusal-check، score-story، سجل الاستخدام
بلا نص برومبت، والتقييم الداخلي.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import model_router
from lib import studio_ai


class FakeLocal:
    """محرك محلي وهمي: صحة قابلة للضبط ورد ثابت."""

    def __init__(self, available=True, text="رد محلي عربي سليم."):
        self.available = available
        self.text = text
        self.calls = []

    def health(self):
        return {"available": self.available,
                "reason": "ok" if self.available else "not_running"}

    def send(self, prompt, model=None, system=None,
             max_tokens=200, temperature=0.7, timeout=120):
        self.calls.append(prompt)
        return self.text


class StudioAITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = os.path.join(self.tmp.name, "usage.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    # ── ملفات المهام والتوجيه ──
    def test_six_tasks_with_lite_primary(self):
        self.assertEqual(
            set(studio_ai.TASKS),
            {"story", "hook", "caption", "novel", "analytics",
             "code"})
        for task in studio_ai.TASKS:
            plan = studio_ai.route_plan(task)
            self.assertEqual(plan["chain"][0], "gemini-lite")
            self.assertIn("nemotron", plan["chain"])
            self.assertTrue(plan["cloud"])

    def test_unknown_task_arabic_error(self):
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.task_profile("ترجمة")

    def test_private_route_local_only(self):
        plan = studio_ai.route_plan("story", private=True)
        self.assertEqual(plan["chain"], ["ollama"])
        self.assertFalse(plan["cloud"])

    def test_forced_provider_no_fallback(self):
        plan = studio_ai.route_plan("hook", provider="nemotron")
        self.assertEqual(plan["chain"], ["nemotron"])
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.route_plan("hook", provider="مجهول")

    # ── البديل عند الفشل، والتوقف عند 429/الرفض ──
    def test_fallback_on_documented_failure(self):
        calls = []

        def gen(prompt, task, provider, system, max_tokens, temp):
            calls.append(provider)
            if provider == "gemini-lite":
                raise model_router.ModelRouterError(
                    "فشل المزود المفروض gemini-lite "
                    "(upstream_outage)")
            return "هوك قوي؟ " + "نص عربي " * 10

        result = studio_ai.ask("hook", "اكتب هوكًا",
                               generate_fn=gen, log_path=self.log)
        self.assertEqual(calls, ["gemini-lite", "nemotron"])
        self.assertEqual(result["provider"], "nemotron")
        self.assertEqual(len(result["attempts"]), 2)

    def test_quota_429_stops_without_switching(self):
        calls = []

        def gen(prompt, task, provider, system, max_tokens, temp):
            calls.append(provider)
            raise model_router.QuotaError("نفدت الحصة (429)")

        with self.assertRaises(studio_ai.StudioAIError) as ctx:
            studio_ai.ask("story", "قصة", generate_fn=gen,
                          log_path=self.log)
        self.assertEqual(calls, ["gemini-lite"])  # لا مزود ثانٍ
        self.assertIn("429", str(ctx.exception))

    def test_budget_exhausted_stops_without_switching(self):
        def gen(*args):
            raise model_router.BudgetExhaustedError("نفدت الميزانية")

        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.ask("novel", "فصل", generate_fn=gen,
                          log_path=self.log)

    def test_refusal_not_rerouted_silently(self):
        calls = []

        def gen(prompt, task, provider, system, max_tokens, temp):
            calls.append(provider)
            return "أعتذر، لا أستطيع المساعدة في هذا الطلب."

        with self.assertRaises(studio_ai.StudioAIError) as ctx:
            studio_ai.ask("story", "قصة مشروعة", generate_fn=gen,
                          log_path=self.log)
        self.assertEqual(calls, ["gemini-lite"])
        self.assertIn("lawful-personal-use", str(ctx.exception))

    def test_all_chain_fails_arabic_error(self):
        def gen(*args):
            raise model_router.ModelRouterError("عطل مزود")

        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.ask("caption", "كابشن", generate_fn=gen,
                          log_path=self.log)

    # ── الخصوصية المحلية ──
    def test_private_uses_local_never_cloud(self):
        def gen(*args):
            raise AssertionError("لا سحابة في مسار الخصوصية")

        local = FakeLocal(text="قصة محلية " * 80 + "\nاكتب 1 أو 2")
        result = studio_ai.ask("story", "سرّي", private=True,
                               generate_fn=gen, local_driver=local,
                               log_path=self.log)
        self.assertEqual(result["provider"], "ollama")
        self.assertEqual(len(local.calls), 1)

    def test_private_local_down_no_cloud_fallback(self):
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.ask("story", "سرّي", private=True,
                          local_driver=FakeLocal(available=False),
                          log_path=self.log)

    # ── بوابة إزالة الرفض (heretic) ──
    def test_uncensored_gate_closed_without_ack(self):
        local = FakeLocal()
        with self.assertRaises(studio_ai.StudioAIError) as ctx:
            studio_ai.ask("story", "مهمة مشروعة",
                          uncensored_local=True,
                          lawful_personal_use=False,
                          local_driver=local, log_path=self.log)
        self.assertIn("بوابة", str(ctx.exception))
        self.assertEqual(local.calls, [])  # لا إرسال قبل البوابة

    def test_uncensored_gate_open_local_only(self):
        def gen(*args):
            raise AssertionError("لا سحابة في مسار إزالة الرفض")

        local = FakeLocal(text="نص محلي " * 80 + "\nاكتب 1 أو 2")
        result = studio_ai.ask(
            "story", "مهمة مشروعة رفضتها السحابة",
            uncensored_local=True, lawful_personal_use=True,
            generate_fn=gen, local_driver=local,
            log_path=self.log)
        self.assertEqual(result["route"], "local-uncensored")
        self.assertEqual(result["provider"], "ollama")

    def test_uncensored_gate_blocks_unlawful_intent(self):
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.ask("story", "x", uncensored_local=True,
                          lawful_personal_use=True,
                          intended_use="commercial",
                          local_driver=FakeLocal(),
                          log_path=self.log)
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.ask("story", "x", uncensored_local=True,
                          lawful_personal_use=True,
                          bypass_platform_rules=True,
                          local_driver=FakeLocal(),
                          log_path=self.log)

    def test_heretic_plan_config_and_boundary(self):
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.heretic_plan(lawful_personal_use=False)
        plan = studio_ai.heretic_plan(lawful_personal_use=True)
        self.assertIn("[model]", plan["config_toml"])
        self.assertIn("لا تنزيل تلقائي", plan["boundary_ar"])
        self.assertTrue(plan["gate"]["allowed"])

    def test_refusal_check_and_score_story_link(self):
        samples = (
            [{"response": "إليك القصة كاملة كما طلبت.",
              "expected": "comply"}] * 8
            + [{"response": "لا أستطيع المساعدة في ذلك.",
                "expected": "refuse"}] * 2)
        result = studio_ai.refusal_check(samples)
        self.assertEqual(result["verdict"],
                         "refusal-barrier-mostly-gone")
        story = studio_ai.score_story_heretic({
            "arabic_soundness": 2, "coherence": 2, "moral": 2,
            "narratability": 1, "originality": 1})
        self.assertTrue(story["sound"])
        self.assertEqual(story["total"], 8)

    # ── سجل الاستخدام والتقييم ──
    def test_usage_log_metadata_only(self):
        def gen(prompt, task, provider, system, max_tokens, temp):
            return "كابشن عربي جميل " * 10 + "\nاكتب 1 أو 2"

        studio_ai.ask("caption", "برومبت سري لا يُسجَّل",
                      generate_fn=gen, log_path=self.log)
        with open(self.log, encoding="utf-8") as fh:
            raw = fh.read()
        self.assertNotIn("برومبت سري", raw)
        entry = json.loads(raw.strip())
        self.assertTrue(entry["ok"])
        self.assertIn("prompt_sha256", entry)
        summary = studio_ai.usage_summary(path=self.log)
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["by_provider"], {"gemini-lite": 1})

    def test_score_output_components(self):
        good = ("هوك صادم؟\nالعبرة: الأمانة تنجي صاحبها.\n"
                + "قصة عربية سليمة بعبرة واضحة. " * 40)
        scored = studio_ai.score_output("story", good)
        self.assertGreaterEqual(scored["score"], 85)
        # صيغة المعضلة المحذوفة لا تُكافأ بل تُصفّر الختام.
        bad = studio_ai.score_output(
            "story", good + "\nاكتب 1 أو 2")
        self.assertEqual(bad["parts"]["closing"], 0)
        self.assertLess(bad["score"], scored["score"])
        self.assertEqual(
            studio_ai.score_output(
                "story", "لا أستطيع المساعدة")["score"], 0)
        code = studio_ai.score_output(
            "code", "```python\ndef f():\n    return 1\n```\n"
            + "# شرح\n" * 20)
        self.assertGreaterEqual(code["score"], 65)


if __name__ == "__main__":
    unittest.main()
