#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تحسينات مساعد الاستوديو — بلا شبكة إطلاقًا.

تغطي عقد التحسينات فوق ``lib/studio_ai``: سياق الاستوديو
(افتراضي/حفظ/قراءة/حقن في system)، كاش الردود (ولا كاش في
مسار الخصوصية)، إعادة الجودة عند درجة ضعيفة (ولا إعادة عند
رفض)، مقارنة المزودين، الدفعي مع التوقف عند الحصة، حالة
الحصة اليومية، سجل القرارات بـ``why_ar``، خطأ القالب غير
الموجود بالعربية، وسياق التحليلات عند غياب البيانات.

الإرسال محقون دائمًا (``generate_fn`` وهمي / محرك محلي وهمي)
والمسارات مؤقتة عبر ``log_path`` وبيئتي
``QISAS_STUDIO_AI_CONTEXT`` و``QISAS_STUDIO_AI_CACHE``.
"""
import inspect
import os
import re
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import model_router
from lib import studio_ai

# هوك قوي: عربي، ضمن الطول، بسؤال — درجة عالية في score_output.
STRONG_HOOK = ("هل تصدق أن رجلًا فقيرًا صار أغنى أهل قريته "
               "في ليلة واحدة؟")
# رد ضعيف: قصير غير عربي بلا سؤال — درجة منخفضة.
WEAK_HOOK = "ok"
REFUSAL = "أعتذر، لا أستطيع المساعدة في هذا الطلب."
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


class FakeLocal:
    """محرك محلي وهمي لمسار الخصوصية: يعدّ الاستدعاءات."""

    def __init__(self, text=STRONG_HOOK):
        self.text = text
        self.calls = []

    def health(self):
        return {"available": True, "reason": "ok"}

    def send(self, prompt, model=None, system=None,
             max_tokens=200, temperature=0.7, timeout=120):
        self.calls.append((prompt, system))
        return self.text


def _score_value(entry):
    """استخرج درجة عددية من قيد نتيجة مهما كان شكلها."""
    if not isinstance(entry, dict):
        return None
    score = entry.get("score")
    if isinstance(score, dict):
        score = score.get("score")
    return score if isinstance(score, (int, float)) else None


def _flatten_values(obj):
    """كل القيم العددية في بنية متداخلة (dict/list)."""
    values = []
    if isinstance(obj, dict):
        for value in obj.values():
            values.extend(_flatten_values(value))
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            values.extend(_flatten_values(value))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        values.append(obj)
    return values


class StudioAIImprovementsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = os.path.join(self.tmp.name, "usage.jsonl")
        self.context_file = os.path.join(self.tmp.name, "context.json")
        self.cache_file = os.path.join(self.tmp.name, "cache.json")
        env = mock.patch.dict(os.environ, {
            "QISAS_STUDIO_AI_CONTEXT": self.context_file,
            "QISAS_STUDIO_AI_CACHE": self.cache_file,
        })
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.tmp.cleanup)

    def _capture_gen(self, text=STRONG_HOOK):
        """generate_fn وهمي يلتقط system ويعدّ الإرسالات."""
        calls = []

        def gen(prompt, task, provider, system, max_tokens, temp):
            calls.append({"prompt": prompt, "task": task,
                          "provider": provider, "system": system})
            return text

        return gen, calls

    # ── عقد ask: المعاملات الجديدة وافتراضياتها ──
    def test_ask_signature_contract(self):
        params = inspect.signature(studio_ai.ask).parameters
        self.assertEqual(params["use_context"].default, True)
        self.assertIsNone(params["context"].default)
        self.assertEqual(params["use_cache"].default, False)
        self.assertEqual(params["cache_ttl"].default, 86400)
        self.assertIsNone(params["min_score"].default)
        self.assertEqual(params["max_quality_retries"].default, 1)
        self.assertIsNone(params["template"].default)
        self.assertIsNone(params["template_vars"].default)

    # ── السياق: افتراضي وحفظ/قراءة وحقن ──
    def test_context_path_honours_env(self):
        self.assertEqual(studio_ai.context_path(), self.context_file)

    def test_default_context_when_file_absent(self):
        self.assertFalse(os.path.exists(self.context_file))
        context = studio_ai.load_context()
        self.assertTrue(context)  # افتراضي غير فارغ، بلا كسر

    def test_context_save_and_load_roundtrip(self):
        marker = "علامة-سياق-فريدة-٧٧٧"
        context = studio_ai.load_context()
        if isinstance(context, dict):
            context = dict(context)
            # علامة في حقول معقولة أيًا كان مخطط السياق.
            context["channel"] = marker
            context["audience"] = marker
            context["tone"] = marker
            context["rules"] = [marker]
            context["note_ar"] = marker
        else:
            context = marker
        studio_ai.save_context(context)
        loaded = studio_ai.load_context()
        self.assertIn(marker, str(loaded))

    def test_context_injected_into_system(self):
        gen, calls = self._capture_gen()
        result = studio_ai.ask("hook", "اكتب هوكًا عن الصدقة",
                               generate_fn=gen, log_path=self.log)
        self.assertEqual(result["text"], STRONG_HOOK)
        self.assertEqual(len(calls), 1)
        base_system = studio_ai.task_profile("hook")["system"]
        sent_system = calls[0]["system"] or ""
        # system المرسل يحوي موجه المهمة مضافًا إليه السياق.
        self.assertIn(base_system, sent_system)
        self.assertGreater(len(sent_system), len(base_system))

    def test_saved_context_marker_reaches_system(self):
        marker = "قاعدة-حقن-فريدة-٩٩٩"
        context = studio_ai.load_context()
        if isinstance(context, dict):
            context = dict(context, channel=marker, audience=marker,
                           tone=marker, rules=[marker],
                           note_ar=marker)
        else:
            context = marker
        studio_ai.save_context(context)
        gen, calls = self._capture_gen()
        studio_ai.ask("hook", "هوك", generate_fn=gen,
                      log_path=self.log)
        self.assertIn(marker, calls[0]["system"] or "")

    def test_use_context_false_sends_base_system_only(self):
        gen, calls = self._capture_gen()
        studio_ai.ask("hook", "هوك", use_context=False,
                      generate_fn=gen, log_path=self.log)
        self.assertEqual(calls[0]["system"],
                         studio_ai.task_profile("hook")["system"])

    # ── الكاش ──
    def test_cache_second_identical_ask_not_resent(self):
        gen, calls = self._capture_gen()
        first = studio_ai.ask("hook", "هوك عن الأمانة",
                              use_cache=True, generate_fn=gen,
                              log_path=self.log)
        second = studio_ai.ask("hook", "هوك عن الأمانة",
                               use_cache=True, generate_fn=gen,
                               log_path=self.log)
        self.assertEqual(len(calls), 1)  # لا إرسال ثانٍ
        self.assertFalse(first["cached"])
        self.assertTrue(second["cached"])
        self.assertEqual(second["text"], first["text"])

    def test_cache_different_prompt_is_sent(self):
        gen, calls = self._capture_gen()
        studio_ai.ask("hook", "هوك أول", use_cache=True,
                      generate_fn=gen, log_path=self.log)
        other = studio_ai.ask("hook", "هوك ثانٍ مختلف",
                              use_cache=True, generate_fn=gen,
                              log_path=self.log)
        self.assertEqual(len(calls), 2)
        self.assertFalse(other["cached"])

    def test_no_cache_when_private(self):
        local = FakeLocal()
        first = studio_ai.ask("hook", "طلب سرّي", private=True,
                              use_cache=True, local_driver=local,
                              log_path=self.log)
        second = studio_ai.ask("hook", "طلب سرّي", private=True,
                               use_cache=True, local_driver=local,
                               log_path=self.log)
        self.assertEqual(len(local.calls), 2)  # أُرسل مرتين
        self.assertFalse(first["cached"])
        self.assertFalse(second["cached"])

    # ── إعادة الجودة ──
    def test_quality_retry_picks_stronger_reply(self):
        replies = [WEAK_HOOK, STRONG_HOOK]
        calls = []

        def gen(prompt, task, provider, system, max_tokens, temp):
            calls.append(provider)
            return replies.pop(0)

        result = studio_ai.ask("hook", "هوك قوي", min_score=65,
                               max_quality_retries=1,
                               generate_fn=gen, log_path=self.log)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result["text"], STRONG_HOOK)
        self.assertEqual(result["quality_retries"], 1)
        self.assertGreaterEqual(_score_value(result), 65)

    def test_no_quality_retry_when_first_reply_strong(self):
        gen, calls = self._capture_gen()
        result = studio_ai.ask("hook", "هوك", min_score=65,
                               generate_fn=gen, log_path=self.log)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["quality_retries"], 0)

    def test_no_quality_retry_on_refusal(self):
        gen, calls = self._capture_gen(text=REFUSAL)
        with self.assertRaises(studio_ai.StudioAIError):
            studio_ai.ask("hook", "طلب مرفوض", min_score=65,
                          max_quality_retries=1, generate_fn=gen,
                          log_path=self.log)
        self.assertEqual(len(calls), 1)  # رفض: لا إعادة ولا بديل

    # ── مقارنة المزودين ──
    def test_compare_winner_is_highest_score(self):
        def gen(prompt, task, provider, system, max_tokens, temp):
            return WEAK_HOOK if provider == "gemini-lite" \
                else STRONG_HOOK

        result = studio_ai.compare(
            "hook", "هوك عن الصبر",
            ["gemini-lite", "nemotron"],
            generate_fn=gen, log_path=self.log)
        self.assertEqual(len(result["results"]), 2)
        self.assertEqual(result["winner"], "nemotron")
        scores = [s for s in (_score_value(r)
                              for r in result["results"])
                  if s is not None]
        self.assertTrue(scores)
        self.assertEqual(result["winner_score"], max(scores))
        self.assertGreaterEqual(result["winner_score"], 65)

    def test_compare_provider_failure_does_not_stop(self):
        def gen(prompt, task, provider, system, max_tokens, temp):
            if provider == "gemini-lite":
                raise model_router.ModelRouterError("عطل مزود موثّق")
            return STRONG_HOOK

        result = studio_ai.compare(
            "hook", "هوك", ["gemini-lite", "nemotron"],
            generate_fn=gen, log_path=self.log)
        self.assertEqual(len(result["results"]), 2)
        self.assertEqual(result["winner"], "nemotron")
        failed = [r for r in result["results"]
                  if isinstance(r, dict)
                  and (r.get("ok") is False or r.get("error"))]
        self.assertTrue(failed)  # الفشل مسجّل لا مخفي

    # ── الدفعي ──
    def test_batch_counters(self):
        def gen(prompt, task, provider, system, max_tokens, temp):
            if "يفشل" in prompt:
                raise model_router.ModelRouterError("عطل مزود موثّق")
            return STRONG_HOOK

        result = studio_ai.batch(
            "hook", ["هوك أول", "طلب يفشل دائمًا", "هوك ثالث"],
            generate_fn=gen, log_path=self.log)
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["ok"], 2)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(len(result["results"]), 3)

    def test_batch_stops_on_quota(self):
        seen = []

        def gen(prompt, task, provider, system, max_tokens, temp):
            seen.append(prompt)
            if "حصة" in prompt:
                raise model_router.QuotaError("نفدت الحصة (429)")
            return STRONG_HOOK

        result = studio_ai.batch(
            "hook", ["هوك أول", "طلب الحصة", "هوك لا يصل أبدًا"],
            generate_fn=gen, log_path=self.log)
        self.assertEqual(result["ok"], 1)
        self.assertGreaterEqual(result["failed"], 1)
        # توقف عند الحصة: البرومبت الثالث لم يُرسل إطلاقًا،
        # وأي قيد له في النتائج غير ناجح (متخطّى لا منفَّذ).
        self.assertNotIn("هوك لا يصل أبدًا", seen)
        for entry in result["results"][2:]:
            if isinstance(entry, dict):
                self.assertIsNot(entry.get("ok"), True)

    # ── حالة الحصة والقرارات ──
    def test_quota_status_counts_today_only(self):
        gen, _calls = self._capture_gen()
        now = time.time()
        studio_ai.ask("hook", "هوك اليوم الأول", generate_fn=gen,
                      log_path=self.log, now=now)
        studio_ai.ask("hook", "هوك اليوم الثاني", generate_fn=gen,
                      log_path=self.log, now=now)
        studio_ai.ask("hook", "هوك أمس", generate_fn=gen,
                      log_path=self.log, now=now - 86400)
        status = studio_ai.quota_status(self.log, now)
        self.assertTrue(status)
        # عدّ اليوم (2) ظاهر في الحالة، لا مجموع الكل (3) وحده.
        self.assertIn(2, _flatten_values(status))
        for key in ("total_today", "today", "used_today", "count_today"):
            if isinstance(status, dict) and key in status:
                self.assertEqual(status[key], 2)

    def test_decisions_include_why_ar(self):
        gen, _calls = self._capture_gen()
        studio_ai.ask("hook", "هوك للقرارات", generate_fn=gen,
                      log_path=self.log)
        result = studio_ai.decisions(self.log, limit=5)
        entries = result.get("decisions") \
            if isinstance(result, dict) else result
        self.assertTrue(entries)
        self.assertLessEqual(len(entries), 5)
        why = [e.get("why_ar") for e in entries
               if isinstance(e, dict) and e.get("why_ar")]
        self.assertTrue(why)
        self.assertTrue(any(ARABIC_RE.search(str(w)) for w in why))

    # ── القوالب وسياق التحليلات ──
    def test_unknown_template_arabic_error(self):
        gen, calls = self._capture_gen()
        with self.assertRaises(studio_ai.StudioAIError) as ctx:
            studio_ai.ask("hook", "هوك",
                          template="قالب-غير-موجود-xyz",
                          template_vars={"topic": "الصدقة"},
                          generate_fn=gen, log_path=self.log)
        self.assertTrue(ARABIC_RE.search(str(ctx.exception)))
        self.assertEqual(calls, [])  # خطأ قبل أي إرسال

    def test_analytics_context_survives_missing_data(self):
        with mock.patch.dict(os.environ, {"HOME": self.tmp.name}):
            result = studio_ai.analytics_context()
        self.assertIsInstance(result, (str, dict, list))


if __name__ == "__main__":
    unittest.main()
