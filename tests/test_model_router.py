#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات موجّه النماذج (lib/model_router) — جولة Ibrahim (T2).

بلا شبكة حقيقية إطلاقًا: كل المزودين محركات وهمية محقونة
عبر معامل `drivers`، والحالة `llm_state` في الذاكرة فقط.
تغطي: مباشر-أولًا؛ تجاوز عند 5xx موثّق؛ توقف عند 429
بلا مزود ثانٍ (محاكاة)؛ رفض عند نفاد الميزانية مع ذكر
المتبقي؛ مخطط ميزانية قبل التنفيذ؛ محاسبة كل محاولة؛
اختيار يستخدم `health()`؛ حتمية الاختيار؛ ترتيب تكيفي
بمعدل النجاح الحديث (نمط 4.2)؛ «صفر = غير مضبوط»
(نمط 4.12)؛ حارس إيقاف `should_stop()` (ميزانية/
سلسلة فشل/تكرار/مكسب-تكلفة).
جولة FCC: قائمة رجوع مرتبة `FALLBACK_CHAIN` (جهد + مرجع
مفتاح)؛ تصنيف أعطال قانوني `classify_failure()`؛ سياسة
قبول `admit()` + سجل سعة `admission_ledger()`؛ رموز تقديرية
في `usage_summary()`؛ استئناف `continue_text()`؛ طبقات
كتابة `WRITING_TIERS` + ‏`generate_for_tier()`.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import llm_state as state_lib
from lib import model_driver as md
from lib import model_router as mr
from lib import omniroute_client as oc

NOW = 1750000000.0


class _FakeDriver(md.Driver):
    """محرك وهمي يسجّل الاستدعاءات وفحوص الصحة."""

    def __init__(self, name, reply="رد وهمي", fail=None,
                 healthy=True):
        self.name = name
        self.reply = reply
        self.fail = fail
        self.healthy = healthy
        self.calls = []
        self.health_calls = 0

    def send(self, prompt, model=None, system=None,
             max_tokens=200, temperature=0.7, timeout=120):
        self.calls.append({"prompt": prompt, "model": model})
        if self.fail is not None:
            if isinstance(self.fail, list):
                error = self.fail.pop(0)
                if error is not None:
                    raise error
            else:
                raise self.fail
        return self.reply

    def models(self):
        return ["fake-model"]

    def health(self):
        self.health_calls += 1
        if self.healthy:
            return {"available": True, "model": "fake-model"}
        return {"available": False, "reason": "missing_cli",
                "detail": "محرك وهمي غير متاح"}


def _drivers(gemini=None, nemotron=None, lite=None):
    return {
        "gemini": gemini if gemini is not None
                  else _FakeDriver("gemini", "رد Gemini"),
        "openrouter-free": nemotron if nemotron is not None
                           else _FakeDriver("openrouter-free",
                                            "رد Nemotron"),
        "gemini-flash-lite": lite if lite is not None
                             else _FakeDriver("gemini-flash-lite",
                                              "رد Lite"),
    }


def _exhaust(state, model_id, count, now=NOW):
    """استنفد ميزانية نموذج بتسجيل محاولات ناجحة في الحالة."""
    for _ in range(count):
        state_lib.record_attempt(state, model_id, True, now=now,
                                 model=model_id)


def _seed_log(entries):
    """سجّل محاولات فعلية في سجل المكالمات: [(مزود، ناجح؟)]."""
    budgets = mr.provider_budgets()
    for provider, ok in entries:
        mr._log_attempt(
            "فصل-رواية", provider, budgets[provider]["model"], ok,
            error_code=None if ok else "upstream_outage", tokens=0)


def _patch_zero_budgets(testcase, *zero_keys):
    """رقّع جدول الميزانيات بميزانية 0 لمزود — يُستعاد تلقائيًا."""
    budgets = {key: dict(entry)
               for key, entry in mr.provider_budgets().items()}
    for key in zero_keys:
        budgets[key]["daily_calls"] = 0
    patcher = mock.patch.object(
        mr, "provider_budgets",
        lambda: {key: dict(entry)
                 for key, entry in budgets.items()})
    patcher.start()
    testcase.addCleanup(patcher.stop)


class TestDirectFirst(unittest.TestCase):
    def setUp(self):
        mr.clear_call_log()

    def test_direct_first_uses_gemini_only(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Gemini")
        self.assertEqual(len(drivers["gemini"].calls), 1)
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])
        self.assertEqual(drivers["gemini"].calls[0]["model"],
                         oc.GEMINI_DEFAULT_MODEL)

    def test_explicit_provider_is_used_directly(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           provider="nemotron", state=state,
                           drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(len(drivers["openrouter-free"].calls), 1)
        self.assertEqual(
            drivers["openrouter-free"].calls[0]["model"],
            mr.NEMOTRON_MODEL)

    def test_unknown_provider_rejected(self):
        with self.assertRaises(ValueError):
            mr.generate("نص", "مهمة", provider="غير-موجود",
                        state=state_lib.default_state(),
                        drivers=_drivers(), now=NOW)

    def test_empty_prompt_or_task_rejected(self):
        state = state_lib.default_state()
        with self.assertRaises(ValueError):
            mr.generate("", "مهمة", state=state,
                        drivers=_drivers(), now=NOW)
        with self.assertRaises(ValueError):
            mr.generate("نص", "", state=state,
                        drivers=_drivers(), now=NOW)


class TestFailover(unittest.TestCase):
    def setUp(self):
        mr.clear_call_log()

    def test_failover_on_5xx_documented(self):
        failing = _FakeDriver(
            "gemini", fail=md.ProviderError("upstream_outage",
                                            "503 من المزوّد"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")
        self.assertEqual(len(failing.calls), 1)
        self.assertEqual(len(drivers["openrouter-free"].calls), 1)
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0]["provider"], "gemini")
        self.assertFalse(attempts[0]["ok"])
        self.assertEqual(attempts[0]["error_code"],
                         "upstream_outage")
        self.assertEqual(attempts[1]["provider"], "nemotron")
        self.assertTrue(attempts[1]["ok"])
        self.assertIn("تجاوز", attempts[1]["reason"] or "")

    def test_failover_on_503_text(self):
        failing = _FakeDriver(
            "gemini", fail=Exception("503 Service Unavailable"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")

    def test_failover_reaches_lite_last(self):
        failing_gemini = _FakeDriver(
            "gemini", fail=md.ProviderError("upstream_outage"))
        failing_nemotron = _FakeDriver(
            "openrouter-free",
            fail=md.ProviderError("upstream_outage"))
        drivers = _drivers(gemini=failing_gemini,
                           nemotron=failing_nemotron)
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Lite")
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(
            [a["provider"] for a in attempts],
            ["gemini", "nemotron", "gemini-lite"])

    def test_stop_codes_do_not_failover(self):
        failing = _FakeDriver(
            "gemini",
            fail=md.ProviderError("invalid_credentials"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.ModelRouterError):
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])

    def test_all_fail_raises_arabic(self):
        drivers = _drivers(
            gemini=_FakeDriver(
                "gemini", fail=md.ProviderError("upstream_outage")),
            nemotron=_FakeDriver(
                "openrouter-free",
                fail=md.ProviderError("upstream_outage")),
            lite=_FakeDriver(
                "gemini-flash-lite",
                fail=md.ProviderError("upstream_outage")))
        state = state_lib.default_state()
        with self.assertRaises(mr.ModelRouterError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        self.assertIn("فشل", str(ctx.exception))


class TestQuota429(unittest.TestCase):
    def setUp(self):
        mr.clear_call_log()

    def test_429_stops_without_second_provider(self):
        failing = _FakeDriver(
            "gemini",
            fail=md.ProviderError("quota_or_region_restriction",
                                  "429 نفدت الحصة"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        message = str(ctx.exception)
        self.assertIn("429", message)
        self.assertIn("10:00", message)
        self.assertIn("لم يُجرَّب مزود آخر", message)
        # لا مزود ثانٍ إطلاقًا للمهمة نفسها.
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])
        # المحاولة الوحيدة مسجلة، والمزود في تهدئة.
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0]["error_code"],
                         "quota_or_region_restriction")
        cooling, _ = state_lib.cooling_down(
            state, oc.GEMINI_DEFAULT_MODEL, now=NOW)
        self.assertTrue(cooling)

    def test_429_text_classified_as_quota(self):
        failing = _FakeDriver(
            "gemini", fail=Exception("429 Too Many Requests"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError):
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        self.assertEqual(drivers["openrouter-free"].calls, [])

    def test_call_after_429_refuses_on_cooldown(self):
        failing = _FakeDriver(
            "gemini",
            fail=md.ProviderError("quota_or_region_restriction"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError):
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        # محاولة ثانية والحالة نفسها: تهدئة — بلا أي استدعاء.
        with self.assertRaises(mr.BudgetExhaustedError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW + 60)
        self.assertIn("تهدئة", str(ctx.exception))
        self.assertEqual(len(failing.calls), 1)
        self.assertEqual(drivers["openrouter-free"].calls, [])


class TestBudget(unittest.TestCase):
    def setUp(self):
        mr.clear_call_log()

    def test_budget_exhausted_refuses_with_remaining(self):
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_DEFAULT_MODEL, 20)
        drivers = _drivers()
        with self.assertRaises(mr.BudgetExhaustedError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        message = str(ctx.exception)
        self.assertIn("0", message)
        self.assertIn("20", message)
        self.assertIn("10:00", message)
        # بلا تجاوز استباقي للبديل عند نفاد ميزانية المباشر.
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])
        self.assertEqual(drivers["gemini"].calls, [])

    def test_plan_budget_before_execution(self):
        state = state_lib.default_state()
        plan = mr.plan_budget("فصل-رواية", 3, state=state, now=NOW)
        self.assertEqual(plan["task"], "فصل-رواية")
        self.assertEqual(plan["estimated_calls"], 3)
        self.assertEqual(plan["direct_provider"], "gemini")
        self.assertTrue(plan["direct_can_run"])
        gemini = plan["providers"]["gemini"]
        self.assertEqual(gemini["daily_limit"], 20)
        self.assertEqual(gemini["used_today"], 0)
        self.assertEqual(gemini["remaining"], 20)
        self.assertTrue(gemini["can_run"])
        self.assertEqual(plan["providers"]["nemotron"]["daily_limit"],
                         50)
        self.assertEqual(
            plan["providers"]["gemini-lite"]["daily_limit"], 500)
        # المخطط بلا تنفيذ: لا محاولات ولا استدعاء محركات.
        self.assertEqual(mr.call_log(), [])
        self.assertEqual(state["daily"]["calls"], {})

    def test_plan_budget_flags_shortfall(self):
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_DEFAULT_MODEL, 19)
        plan = mr.plan_budget("فصل-رواية", 3, state=state, now=NOW)
        gemini = plan["providers"]["gemini"]
        self.assertEqual(gemini["remaining"], 1)
        self.assertFalse(gemini["can_run"])
        self.assertFalse(plan["direct_can_run"])

    def test_usage_summary(self):
        state = state_lib.default_state()
        drivers = _drivers()
        mr.generate("اكتب فصلًا", "فصل-رواية",
                    state=state, drivers=drivers, now=NOW)
        summary = mr.usage_summary(state=state, now=NOW)
        self.assertEqual(summary["gemini"]["calls_today"], 1)
        self.assertEqual(summary["gemini"]["successes_today"], 1)
        self.assertEqual(summary["gemini"]["remaining"], 19)
        self.assertEqual(summary["gemini"]["daily_limit"], 20)
        self.assertFalse(summary["gemini"]["cooling_down"])

    def test_single_declared_budget_table(self):
        budgets = mr.provider_budgets()
        self.assertEqual(set(budgets),
                         {"gemini", "nemotron", "gemini-lite"})
        self.assertEqual(budgets["gemini"]["daily_calls"], 20)
        self.assertEqual(budgets["nemotron"]["daily_calls"], 50)
        self.assertEqual(budgets["gemini-lite"]["daily_calls"], 500)
        self.assertEqual(budgets["gemini"]["model"],
                         oc.GEMINI_DEFAULT_MODEL)
        self.assertEqual(budgets["gemini-lite"]["model"],
                         oc.GEMINI_LITE_DEFAULT_MODEL)
        self.assertEqual(budgets["nemotron"]["model"], mr.NEMOTRON_MODEL)
        self.assertIn("10:00", budgets["gemini"]["reset_at"])
        self.assertIn("02:00", budgets["nemotron"]["reset_at"])

    def test_free_fallback_is_live_nemotron_not_dead_ernie(self):
        # ernie مات مجانيًا (مدفوع فقط) — البديل المجاني
        # nemotron-3-ultra:free متحقق حيًا 2026-12-14.
        self.assertEqual(
            mr.NEMOTRON_MODEL,
            "nvidia/nemotron-3-ultra-550b-a55b:free")
        self.assertTrue(mr.NEMOTRON_MODEL.endswith(":free"))
        providers = [e["provider"] for e in mr.FALLBACK_CHAIN]
        self.assertIn("nemotron", providers)
        self.assertNotIn("ernie", providers)


class TestAccountingAndHealth(unittest.TestCase):
    def setUp(self):
        mr.clear_call_log()

    def test_every_attempt_accounted(self):
        failing = _FakeDriver(
            "gemini", fail=md.ProviderError("upstream_outage"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        mr.generate("اكتب فصلًا", "فصل-رواية",
                    state=state, drivers=drivers, now=NOW)
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(len(attempts), 2)
        for entry in attempts:
            self.assertEqual(entry["task"], "فصل-رواية")
            self.assertIn(entry["provider"], ("gemini", "nemotron"))
            self.assertIsInstance(entry["model"], str)
            self.assertIn("tokens", entry)
        # وعدادات llm_state تطابق السجل.
        self.assertEqual(
            state["daily"]["calls"][oc.GEMINI_DEFAULT_MODEL], 1)
        self.assertEqual(
            state["daily"]["calls"][mr.NEMOTRON_MODEL], 1)
        self.assertEqual(
            state["daily"]["failures"][oc.GEMINI_DEFAULT_MODEL], 1)
        self.assertEqual(
            state["daily"]["successes"][mr.NEMOTRON_MODEL], 1)

    def test_selection_uses_health(self):
        unhealthy = _FakeDriver("gemini", healthy=False)
        drivers = _drivers(gemini=unhealthy)
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")
        self.assertGreater(unhealthy.health_calls, 0)
        self.assertEqual(unhealthy.calls, [])
        skips = [e for e in mr.call_log() if e["kind"] == "skip"]
        self.assertEqual(len(skips), 1)
        self.assertEqual(skips[0]["provider"], "gemini")
        self.assertIn("الصحة", skips[0]["reason"] or "")

    def test_deterministic_choice_same_inputs_and_state(self):
        first = mr.choose("فصل-رواية",
                          state=state_lib.default_state(),
                          drivers=_drivers(), now=NOW)
        second = mr.choose("فصل-رواية",
                           state=state_lib.default_state(),
                           drivers=_drivers(), now=NOW)
        self.assertEqual(first["provider"], "gemini")
        self.assertEqual(first, second)
        # ونفس التوليد على حالتين متطابقتين يختار نفسه.
        text_a = mr.generate(
            "اكتب فصلًا", "فصل-رواية",
            state=state_lib.default_state(), drivers=_drivers(),
            now=NOW)
        text_b = mr.generate(
            "اكتب فصلًا", "فصل-رواية",
            state=state_lib.default_state(), drivers=_drivers(),
            now=NOW)
        self.assertEqual(text_a, text_b)

    def test_novel_call_sites_empty(self):
        # تدقيق T0: خط الروايات خارج الشجرة — لا موضع يوجَّه.
        self.assertEqual(mr.ROUTED_NOVEL_CALL_SITES, ())
        self.assertIn("lib/prompt_expand.py:181",
                      mr.UNROUTED_CALL_SITES)
        self.assertIn("lib/inbox_triage.py:45",
                      mr.UNROUTED_CALL_SITES)

    def test_arabic_error_messages(self):
        drivers = _drivers(
            gemini=_FakeDriver(
                "gemini",
                fail=md.ProviderError("quota_or_region_restriction")))
        state = state_lib.default_state()
        try:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        except mr.QuotaError as exc:
            message = str(exc)
            self.assertTrue(any("\u0600" <= ch <= "\u06ff"
                                for ch in message),
                            "رسالة الخطأ يجب أن تكون عربية")
        else:
            self.fail("كان يجب أن يرفع QuotaError")


class TestAdaptiveRouting(unittest.TestCase):
    """التنسيق التكيفي (نمط 4.2): إحصاءات النتائج تعيد ترتيب الاختيار."""

    def setUp(self):
        mr.clear_call_log()

    def test_no_history_keeps_declared_order(self):
        stats = mr.outcome_stats()
        for key in mr.ROUTE_ORDER:
            self.assertIsNone(stats[key]["success_rate"])
            self.assertEqual(stats[key]["attempts"], 0)
        self.assertEqual(mr._adaptive_order(), mr.ROUTE_ORDER)
        choice = mr.choose("فصل-رواية",
                           state=state_lib.default_state(),
                           drivers=_drivers(), now=NOW)
        self.assertEqual(choice["provider"], "gemini")

    def test_higher_recent_success_ranked_first(self):
        _seed_log([("gemini", False), ("nemotron", True)])
        stats = mr.outcome_stats()
        self.assertEqual(stats["gemini"]["success_rate"], 0.0)
        self.assertEqual(stats["nemotron"]["success_rate"], 1.0)
        self.assertIsNone(stats["gemini-lite"]["success_rate"])
        self.assertEqual(mr._adaptive_order(),
                         ("nemotron", "gemini-lite", "gemini"))
        choice = mr.choose("فصل-رواية",
                           state=state_lib.default_state(),
                           drivers=_drivers(), now=NOW)
        self.assertEqual(choice["provider"], "nemotron")
        # والتوليد نفسه يبدأ بالأعلى نجاحًا — ترتيب فقط.
        drivers = _drivers()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state_lib.default_state(),
                           drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(len(drivers["openrouter-free"].calls), 1)

    def test_recent_window_ignores_old_attempts(self):
        _seed_log([("gemini", True)] * 2 + [("gemini", False)] * 10)
        stats = mr.outcome_stats()
        self.assertEqual(stats["gemini"]["attempts"], 10)
        self.assertEqual(stats["gemini"]["successes"], 0)
        self.assertEqual(stats["gemini"]["success_rate"], 0.0)
        # نافذة أصغر ترى آخر 3 فقط.
        stats3 = mr.outcome_stats(window=3)
        self.assertEqual(stats3["gemini"]["attempts"], 3)

    def test_skips_do_not_count_as_attempts(self):
        _seed_log([("gemini", True)])
        mr._log_attempt("فصل-رواية", "gemini",
                        mr.provider_budgets()["gemini"]["model"],
                        False, kind="skip", reason="تخطي")
        stats = mr.outcome_stats()
        self.assertEqual(stats["gemini"]["attempts"], 1)
        self.assertEqual(stats["gemini"]["success_rate"], 1.0)

    def test_outcome_stats_unknown_provider_rejected(self):
        with self.assertRaises(ValueError):
            mr.outcome_stats(provider="غير-موجود")

    def test_failover_after_5xx_follows_adaptive_order(self):
        _seed_log([("gemini", False), ("nemotron", True)])
        failing = _FakeDriver(
            "gemini", fail=md.ProviderError("upstream_outage"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")
        self.assertEqual(failing.calls, [])

    def test_429_on_preferred_provider_stops_without_second(self):
        # الترتيب التكيفي يقدّم Nemotron، لكن 429 منه توقف المهمة
        # بلا مزود ثانٍ — القاعدة الملزمة بلا تغيير.
        _seed_log([("gemini", False), ("nemotron", True)])
        failing = _FakeDriver(
            "openrouter-free",
            fail=md.ProviderError("quota_or_region_restriction",
                                  "429 نفدت الحصة"))
        drivers = _drivers(nemotron=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        self.assertIn("لم يُجرَّب مزود آخر", str(ctx.exception))
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])

    def test_direct_budget_exhaustion_stops_even_when_demoted(self):
        # Gemini مُخفَّض تكيفًا لكن ميزانيته نافدة → توقف بلا تجاوز.
        _seed_log([("gemini", False)] * 3)
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_DEFAULT_MODEL, 20)
        drivers = _drivers()
        with self.assertRaises(mr.BudgetExhaustedError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        self.assertIn("10:00", str(ctx.exception))
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])


class TestZeroBudget(unittest.TestCase):
    """«صفر = غير مضبوط لا صفر مسموح» (نمط 4.12).

    التدقيق: كان `_remaining` يرجع (0 - المستخدَم) فيحظر
    المزود صامتًا عند ميزانية 0؛ الآن يرجع المتبقي None
    (بلا حدّ) و`can_run` صحيح.
    """

    def setUp(self):
        mr.clear_call_log()

    def test_zero_budget_does_not_block_generation(self):
        _patch_zero_budgets(self, "gemini")
        drivers = _drivers()
        text = mr.generate("اكتب فصلًا", "فصل-رواية",
                           state=state_lib.default_state(),
                           drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Gemini")
        self.assertEqual(len(drivers["gemini"].calls), 1)

    def test_zero_budget_plan_and_summary(self):
        _patch_zero_budgets(self, "gemini")
        state = state_lib.default_state()
        plan = mr.plan_budget("فصل-رواية", 3, state=state, now=NOW)
        gemini = plan["providers"]["gemini"]
        self.assertIsNone(gemini["remaining"])
        self.assertIsNone(gemini["daily_limit"])
        self.assertTrue(gemini["can_run"])
        self.assertTrue(plan["direct_can_run"])
        summary = mr.usage_summary(state=state, now=NOW)
        self.assertIsNone(summary["gemini"]["remaining"])
        self.assertIsNone(summary["gemini"]["daily_limit"])

    def test_zero_budget_on_fallback_does_not_block_direct(self):
        _patch_zero_budgets(self, "nemotron")
        plan = mr.plan_budget("فصل-رواية", 3,
                              state=state_lib.default_state(), now=NOW)
        self.assertIsNone(plan["providers"]["nemotron"]["remaining"])
        self.assertTrue(plan["providers"]["nemotron"]["can_run"])
        self.assertEqual(plan["providers"]["gemini"]["remaining"], 20)

    def test_zero_budget_does_not_trip_stop_guard(self):
        _patch_zero_budgets(self, "gemini")
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW)
        self.assertFalse(stop)
        self.assertIsNone(reason)
        self.assertIsNone(cause)


class TestShouldStop(unittest.TestCase):
    """حارس الإيقاف (نمط 4.12): عقد حقيقي لا stub فارغ."""

    def setUp(self):
        mr.clear_call_log()

    def test_budget_exhausted_stops(self):
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_DEFAULT_MODEL, 20)
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state, now=NOW)
        self.assertTrue(stop)
        self.assertEqual(cause, "budget")
        self.assertIn("نفدت", reason)
        self.assertIn("10:00", reason)

    def test_cooldown_stops(self):
        failing = _FakeDriver(
            "gemini",
            fail=md.ProviderError("quota_or_region_restriction"))
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError):
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=_drivers(gemini=failing),
                        now=NOW)
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state, now=NOW)
        self.assertTrue(stop)
        self.assertEqual(cause, "budget")
        self.assertIn("تهدئة", reason)

    def test_failure_streak_stops(self):
        _seed_log([("gemini", False)] * 3)
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW)
        self.assertTrue(stop)
        self.assertEqual(cause, "streak")
        self.assertIn("سلسلة", reason)

    def test_two_failures_do_not_stop(self):
        _seed_log([("gemini", False)] * 2)
        stop, _reason, cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW)
        self.assertFalse(stop)
        self.assertIsNone(cause)

    def test_streak_is_scoped_to_task(self):
        _seed_log([("gemini", False)] * 3)
        stop, _reason, _cause = mr.should_stop(
            task="مهمة-أخرى", state=state_lib.default_state(), now=NOW)
        self.assertFalse(stop)

    def test_repeated_action_stops(self):
        _seed_log([("gemini", True)] * 3)
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW,
            action="فصل-رواية:gemini")
        self.assertTrue(stop)
        self.assertEqual(cause, "repeated")
        self.assertIn("تكرار", reason)

    def test_repeated_action_needs_same_action(self):
        _seed_log([("gemini", True)] * 2 + [("nemotron", True)])
        stop, _reason, _cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW,
            action="فصل-رواية:gemini")
        self.assertFalse(stop)

    def test_gain_below_cost_stops(self):
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW,
            expected_gain=5, cost=10)
        self.assertTrue(stop)
        self.assertEqual(cause, "gain")
        self.assertIn("المكسب", reason)

    def test_gain_clearing_cost_passes(self):
        stop, _reason, cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW,
            expected_gain=15, cost=10)
        self.assertFalse(stop)
        self.assertIsNone(cause)

    def test_bar_raised_near_budget_end(self):
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_DEFAULT_MODEL, 18)  # المتبقي 2
        # 15 يغطي التكلفة 10 عادةً، لكن قرب النهاية الحد ضعفها (20).
        stop, reason, cause = mr.should_stop(
            task="فصل-رواية", state=state, now=NOW,
            expected_gain=15, cost=10)
        self.assertTrue(stop)
        self.assertEqual(cause, "gain")
        self.assertIn("قرب نهاية الميزانية", reason)
        # ومكسب 25 يمر حتى قرب النهاية.
        stop, _reason, _cause = mr.should_stop(
            task="فصل-رواية", state=state, now=NOW,
            expected_gain=25, cost=10)
        self.assertFalse(stop)

    def test_gain_without_gain_or_cost_is_not_judged(self):
        stop, _reason, _cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW)
        self.assertFalse(stop)
        stop, _reason, _cause = mr.should_stop(
            task="فصل-رواية", state=state_lib.default_state(), now=NOW,
            expected_gain=1, cost=0)
        self.assertFalse(stop)

    def test_plan_budget_reports_should_stop(self):
        state = state_lib.default_state()
        plan = mr.plan_budget("فصل-رواية", 1, state=state, now=NOW)
        self.assertFalse(plan["should_stop"])
        self.assertIsNone(plan["stop_reason"])
        self.assertIsNone(plan["stop_cause"])
        _exhaust(state, oc.GEMINI_DEFAULT_MODEL, 20)
        plan = mr.plan_budget("فصل-رواية", 1, state=state, now=NOW)
        self.assertTrue(plan["should_stop"])
        self.assertEqual(plan["stop_cause"], "budget")
        self.assertIn("10:00", plan["stop_reason"])

    def test_generate_stops_on_failure_streak(self):
        _seed_log([("gemini", False)] * 3)
        drivers = _drivers()
        with self.assertRaises(mr.ModelRouterError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state_lib.default_state(),
                        drivers=drivers, now=NOW)
        self.assertIn("سلسلة", str(ctx.exception))
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(drivers["openrouter-free"].calls, [])

    def test_generate_refuses_gain_below_cost(self):
        drivers = _drivers()
        with self.assertRaises(mr.ModelRouterError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state_lib.default_state(),
                        drivers=drivers, now=NOW,
                        expected_gain=5, cost=10)
        self.assertIn("المكسب", str(ctx.exception))
        self.assertEqual(drivers["gemini"].calls, [])


class TestFallbackChain(unittest.TestCase):
    """قائمة الرجوع المرتبة (جولة FCC — النمط 1 + تدقيق 10)."""

    def setUp(self):
        mr.clear_call_log()

    def test_chain_entries_have_provider_effort_key_ref(self):
        self.assertEqual(
            [e["provider"] for e in mr.FALLBACK_CHAIN],
            ["gemini", "nemotron", "gemini-lite"])
        self.assertEqual(
            {e["provider"]: e["effort"] for e in mr.FALLBACK_CHAIN},
            {"gemini": "standard", "nemotron": "standard",
             "gemini-lite": "low"})
        for entry in mr.FALLBACK_CHAIN:
            self.assertEqual(entry["key_ref"],
                             "%s:1" % entry["provider"])
            self.assertIn(entry["effort"],
                          ("low", "standard", "high"))

    def test_route_order_derived_from_chain(self):
        self.assertEqual(
            mr.ROUTE_ORDER,
            tuple(e["provider"] for e in mr.FALLBACK_CHAIN))

    def test_call_log_carries_effort_and_key_ref(self):
        drivers = _drivers()
        state = state_lib.default_state()
        mr.generate("اكتب فصلًا", "فصل-رواية",
                    state=state, drivers=drivers, now=NOW)
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0]["effort"], "standard")
        self.assertEqual(attempts[0]["key_ref"], "gemini:1")
        self.assertFalse(attempts[0]["continuation"])

    def test_skip_log_carries_effort_and_key_ref(self):
        unhealthy = _FakeDriver("gemini", healthy=False)
        drivers = _drivers(gemini=unhealthy)
        state = state_lib.default_state()
        mr.generate("اكتب فصلًا", "فصل-رواية",
                    state=state, drivers=drivers, now=NOW)
        skips = [e for e in mr.call_log() if e["kind"] == "skip"]
        self.assertEqual(len(skips), 1)
        self.assertEqual(skips[0]["effort"], "standard")
        self.assertEqual(skips[0]["key_ref"], "gemini:1")
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(attempts[0]["effort"], "standard")
        self.assertEqual(attempts[0]["key_ref"], "nemotron:1")

    def test_plan_budget_shows_effort_and_key_ref(self):
        plan = mr.plan_budget("فصل-رواية", 1,
                              state=state_lib.default_state(), now=NOW)
        self.assertEqual(plan["providers"]["gemini"]["effort"],
                         "standard")
        self.assertEqual(plan["providers"]["gemini"]["key_ref"],
                         "gemini:1")
        self.assertEqual(
            plan["providers"]["gemini-lite"]["effort"], "low")
        self.assertEqual(
            plan["providers"]["gemini-lite"]["key_ref"],
            "gemini-lite:1")


class TestClassifyFailure(unittest.TestCase):
    """التصنيف القانوني للأعطال (جولة FCC — النمط 2)."""

    def test_quota_code_stops(self):
        result = mr.classify_failure("quota_or_region_restriction")
        self.assertEqual(result["kind"], "quota")
        self.assertEqual(result["action"], "stop")
        self.assertIn("429", result["message"])
        self.assertIn("لم يُجرَّب مزود آخر", result["message"])
        result = mr.classify_failure("turn_usage_limit_refused")
        self.assertEqual((result["kind"], result["action"]),
                         ("quota", "stop"))

    def test_auth_code_stops(self):
        for code in ("invalid_credentials", "inactive_subscription",
                     "insufficient_funds"):
            result = mr.classify_failure(code)
            self.assertEqual(result["kind"], "auth")
            self.assertEqual(result["action"], "stop")
            self.assertIn("توقف التوليد", result["message"])
            self.assertIn("ولا يُجرَّب مزود آخر", result["message"])

    def test_server_and_not_found_failover(self):
        for code, kind in (("upstream_outage", "server"),
                           ("turn_not_started", "server"),
                           ("missing_cli", "not_found"),
                           ("model_catalog_outage", "not_found"),
                           ("unknown", "unknown")):
            result = mr.classify_failure(code)
            self.assertEqual(result["kind"], kind)
            self.assertEqual(result["action"], "failover")
            self.assertIn("التالي", result["message"])

    def test_unknown_code_maps_to_unknown_failover(self):
        result = mr.classify_failure("رمز-غير-موجود")
        self.assertEqual(result["kind"], "unknown")
        self.assertEqual(result["action"], "failover")

    def test_exception_input_is_classified(self):
        result = mr.classify_failure(
            md.ProviderError("quota_or_region_restriction"))
        self.assertEqual((result["kind"], result["action"]),
                         ("quota", "stop"))
        result = mr.classify_failure(Exception("503 Service "
                                               "Unavailable"))
        self.assertEqual((result["kind"], result["action"]),
                         ("server", "failover"))
        result = mr.classify_failure(Exception("429 Too Many "
                                               "Requests"))
        self.assertEqual((result["kind"], result["action"]),
                         ("quota", "stop"))

    def test_generate_auth_failure_keeps_stop_message(self):
        failing = _FakeDriver(
            "gemini", fail=md.ProviderError("invalid_credentials"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.ModelRouterError) as ctx:
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        state=state, drivers=drivers, now=NOW)
        self.assertIn("توقف التوليد", str(ctx.exception))
        self.assertEqual(drivers["openrouter-free"].calls, [])


class TestAdmitAndLedger(unittest.TestCase):
    """سياسة القبول + سجل السعة (جولة FCC — النمط 3)."""

    def setUp(self):
        mr.clear_call_log()

    def test_admit_allows_matching_tier_and_provider(self):
        state = state_lib.default_state()
        allowed, reason = mr.admit("draft", "gemini-lite",
                                   state=state, now=NOW)
        self.assertTrue(allowed)
        self.assertIsNone(reason)
        allowed, reason = mr.admit("review", "gemini",
                                   state=state, now=NOW)
        self.assertTrue(allowed)
        allowed, reason = mr.admit("extend", "gemini-lite",
                                   state=state, now=NOW)
        self.assertTrue(allowed)

    def test_admit_rejects_wrong_provider_for_tier(self):
        state = state_lib.default_state()
        allowed, reason = mr.admit("draft", "gemini",
                                   state=state, now=NOW)
        self.assertFalse(allowed)
        self.assertIn("gemini-lite", reason)
        allowed, reason = mr.admit("review", "nemotron",
                                   state=state, now=NOW)
        self.assertFalse(allowed)
        self.assertIn("gemini", reason)

    def test_admit_rejects_unknown_tier(self):
        allowed, reason = mr.admit("غير-موجودة", "gemini",
                                   state=state_lib.default_state(),
                                   now=NOW)
        self.assertFalse(allowed)
        self.assertIn("غير معروفة", reason)

    def test_admit_rejects_exhausted_budget(self):
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_LITE_DEFAULT_MODEL, 500)
        allowed, reason = mr.admit("draft", "gemini-lite",
                                   state=state, now=NOW)
        self.assertFalse(allowed)
        self.assertIn("نفدت", reason)

    def test_admit_rejects_cooling_down_provider(self):
        failing = _FakeDriver(
            "gemini-flash-lite",
            fail=md.ProviderError("quota_or_region_restriction"))
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError):
            mr.generate("اكتب فصلًا", "فصل-رواية",
                        provider="gemini-lite", state=state,
                        drivers=_drivers(lite=failing), now=NOW)
        allowed, reason = mr.admit("draft", "gemini-lite",
                                   state=state, now=NOW)
        self.assertFalse(allowed)
        self.assertIn("تهدئة", reason)

    def test_admission_ledger_counts_attempts_and_skips(self):
        _seed_log([("gemini", True), ("nemotron", False)])
        mr._log_attempt("فصل-رواية", "gemini",
                        mr.provider_budgets()["gemini"]["model"],
                        False, kind="skip", reason="تخطي صحة")
        ledger = mr.admission_ledger()
        self.assertEqual(ledger["accepted"], 2)
        self.assertEqual(ledger["rejected"], 1)
        self.assertEqual(ledger["rejected_reasons"], ["تخطي صحة"])
        self.assertEqual(ledger["by_provider"]["gemini"],
                         {"accepted": 1, "rejected": 1})
        self.assertEqual(ledger["by_provider"]["nemotron"],
                         {"accepted": 1, "rejected": 0})

    def test_admission_ledger_empty_log(self):
        ledger = mr.admission_ledger()
        self.assertEqual(ledger["accepted"], 0)
        self.assertEqual(ledger["rejected"], 0)
        self.assertEqual(ledger["rejected_reasons"], [])


class TestUsageTokensEstimated(unittest.TestCase):
    """الرموز التقديرية في ملخص الاستخدام (جولة FCC — النمط 4)."""

    def setUp(self):
        mr.clear_call_log()

    def test_usage_summary_tokens_estimated_today(self):
        state = state_lib.default_state()
        drivers = _drivers()
        mr.generate("اكتب فصلًا", "فصل-رواية",
                    state=state, drivers=drivers, now=NOW)
        summary = mr.usage_summary(state=state, now=NOW)
        # تقدير الرموز (طول البرومبت + الرد) ÷ 4.
        expected = (len("اكتب فصلًا") + len("رد Gemini")) // 4
        self.assertEqual(summary["gemini"]["tokens_estimated_today"],
                         expected)
        self.assertTrue(summary["gemini"]["tokens_estimated"])
        self.assertEqual(summary["nemotron"]["tokens_estimated_today"],
                         0)
        self.assertTrue(summary["nemotron"]["tokens_estimated"])

    def test_usage_summary_tokens_zero_before_any_call(self):
        summary = mr.usage_summary(
            state=state_lib.default_state(), now=NOW)
        for key in mr.ROUTE_ORDER:
            self.assertEqual(
                summary[key]["tokens_estimated_today"], 0)


class TestContinueText(unittest.TestCase):
    """استئناف البث المقطوع (جولة FCC — النمط 5)."""

    def setUp(self):
        mr.clear_call_log()

    def test_empty_partial_rejected(self):
        with self.assertRaises(ValueError):
            mr.continue_text("اكتب فصلًا", "   ", "فصل-رواية",
                             state=state_lib.default_state(),
                             drivers=_drivers(), now=NOW)
        with self.assertRaises(ValueError):
            mr.continue_text("اكتب فصلًا", "", "فصل-رواية",
                             state=state_lib.default_state(),
                             drivers=_drivers(), now=NOW)

    def test_continue_builds_resume_prompt_and_logs_it(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.continue_text("اكتب فصلًا", "كان يا ما كان",
                                "فصل-رواية", state=state,
                                drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Gemini")
        sent = drivers["gemini"].calls[0]["prompt"]
        self.assertIn("اكتب فصلًا", sent)
        self.assertIn("كان يا ما كان", sent)
        self.assertIn("دون تكرار", sent)
        attempts = [e for e in mr.call_log()
                    if e["kind"] == "attempt"]
        self.assertEqual(len(attempts), 1)
        self.assertTrue(attempts[0]["continuation"])
        self.assertEqual(attempts[0]["reason"],
                         "استئناف بعد انقطاع")

    def test_continue_with_forced_provider(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.continue_text("اكتب فصلًا", "نص متوقف",
                                "فصل-رواية", provider="nemotron",
                                state=state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Nemotron")
        self.assertEqual(drivers["gemini"].calls, [])

    def test_continue_unknown_provider_rejected(self):
        with self.assertRaises(ValueError):
            mr.continue_text("اكتب فصلًا", "نص متوقف",
                             "فصل-رواية", provider="غير-موجود",
                             state=state_lib.default_state(),
                             drivers=_drivers(), now=NOW)


class TestWritingTiers(unittest.TestCase):
    """تجاوزات نموذج لكل طبقة (جولة FCC — النمط 7)."""

    def setUp(self):
        mr.clear_call_log()

    def test_writing_tiers_table(self):
        self.assertEqual(mr.WRITING_TIERS,
                         {"draft": "gemini-lite",
                          "extend": "gemini-lite",
                          "review": "gemini"})

    def test_generate_for_tier_draft_uses_lite(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.generate_for_tier("اكتب مسودة", "draft",
                                    "فصل-رواية", state=state,
                                    drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Lite")
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(len(drivers["gemini-flash-lite"].calls), 1)

    def test_generate_for_tier_review_uses_gemini(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.generate_for_tier("راجع الفصل", "review",
                                    "فصل-رواية", state=state,
                                    drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Gemini")
        self.assertEqual(drivers["openrouter-free"].calls, [])

    def test_generate_for_tier_extend_uses_lite(self):
        drivers = _drivers()
        state = state_lib.default_state()
        text = mr.generate_for_tier("مدّد الفصل", "extend",
                                    "فصل-رواية", state=state,
                                    drivers=drivers, now=NOW)
        self.assertEqual(text, "رد Lite")

    def test_generate_for_tier_unknown_tier_rejected(self):
        with self.assertRaises(ValueError):
            mr.generate_for_tier("نص", "غير-موجودة", "فصل-رواية",
                                 state=state_lib.default_state(),
                                 drivers=_drivers(), now=NOW)

    def test_generate_for_tier_refuses_exhausted_tier_budget(self):
        state = state_lib.default_state()
        _exhaust(state, oc.GEMINI_LITE_DEFAULT_MODEL, 500)
        drivers = _drivers()
        with self.assertRaises(mr.BudgetExhaustedError) as ctx:
            mr.generate_for_tier("اكتب مسودة", "draft",
                                 "فصل-رواية", state=state,
                                 drivers=drivers, now=NOW)
        self.assertIn("نفدت", str(ctx.exception))
        # الرفض قبل أي محاولة — بلا استدعاء محرك.
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])
        self.assertEqual(mr.call_log(), [])

    def test_generate_for_tier_429_stops_without_second_provider(self):
        failing = _FakeDriver(
            "gemini",
            fail=md.ProviderError("quota_or_region_restriction"))
        drivers = _drivers(gemini=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError):
            mr.generate_for_tier("راجع الفصل", "review",
                                 "فصل-رواية", state=state,
                                 drivers=drivers, now=NOW)
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])


if __name__ == "__main__":
    unittest.main()
