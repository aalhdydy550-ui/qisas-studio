#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات المراجعة الثانية (lib/second_review) — جولة Ibrahim (T8).

بلا شبكة حقيقية إطلاقًا: توليد وهمي محقون عبر `generate_fn`
أو محركات وهمية عبر `drivers` في `model_router.generate`.
تغطي: جولة واحدة بحكم من الثلاثة؛ الدليل مربوط عند الرفض؛
المراجع هو المزود الآخر فعلًا (تجسس)؛ استهلاك ميزانية
المزودين معًا؛ التوقف عند 429 بلا مزود ثانٍ.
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
from lib import second_review as sr

NOW = 1750000000.0
CHAPTER = "في ليلة بلا قمر، سرق أحدهم الفانوس من بيت جابر."


class _FakeDriver(md.Driver):
    """محرك وهمي يسجّل الاستدعاءات."""

    def __init__(self, name, reply="الحكم: اقبل", fail=None):
        self.name = name
        self.reply = reply
        self.fail = fail
        self.calls = []

    def send(self, prompt, model=None, system=None,
             max_tokens=200, temperature=0.7, timeout=120):
        self.calls.append({"prompt": prompt, "model": model})
        if self.fail is not None:
            raise self.fail
        return self.reply

    def models(self):
        return ["fake-model"]

    def health(self):
        return {"available": True, "model": "fake-model"}


def _drivers(nemotron=None, gemini=None, lite=None):
    return {
        "gemini": gemini if gemini is not None
                  else _FakeDriver("gemini", "رد Gemini"),
        "openrouter-free": nemotron if nemotron is not None
                           else _FakeDriver("openrouter-free",
                                            "الحكم: اقبل"),
        "gemini-flash-lite": lite if lite is not None
                             else _FakeDriver("gemini-flash-lite",
                                              "رد Lite"),
    }


class _SpyGenerate:
    """توليد وهمي يسجّل المزود المطلوب ويرد بحكم معلّب."""

    def __init__(self, reply="الحكم: اقبل"):
        self.reply = reply
        self.calls = []

    def __call__(self, prompt, task, provider=None, state=None,
                 drivers=None, now=None, **kwargs):
        self.calls.append({"prompt": prompt, "task": task,
                           "provider": provider})
        return self.reply


def _exhaust(state, model_id, count, now=NOW):
    for _ in range(count):
        state_lib.record_attempt(state, model_id, True, now=now,
                                 model=model_id)


class TestVerdicts(unittest.TestCase):
    def test_accept_verdict(self):
        spy = _SpyGenerate("الحكم: اقبل")
        result = sr.review_once(CHAPTER, "gemini",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["verdict"], "اقبل")
        self.assertEqual(result["rounds"], 1)

    def test_reject_binds_evidence(self):
        reply = ("الحكم: ارفض بدليل\nالدليل: الجملة الثانية "
                 "تناقض الأولى — الفانوس مسروق ثم مضاء.")
        spy = _SpyGenerate(reply)
        result = sr.review_once(CHAPTER, "gemini",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["verdict"], "ارفض بدليل")
        self.assertIn("الفانوس مسروق", result["evidence"])
        self.assertTrue(result["evidence"].strip())

    def test_reject_without_evidence_defers(self):
        spy = _SpyGenerate("الحكم: ارفض بدليل")
        result = sr.review_once(CHAPTER, "gemini",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["verdict"], "أجّل")
        self.assertIn("بلا دليل", result["evidence"])

    def test_defer_verdict(self):
        spy = _SpyGenerate("الحكم: أجّل\nالدليل: النص قصير "
                           "جدًا للحكم عليه.")
        result = sr.review_once(CHAPTER, "nemotron",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["verdict"], "أجّل")

    def test_unclear_reply_defers(self):
        spy = _SpyGenerate("نص جميل ومكتوب بعناية.")
        result = sr.review_once(CHAPTER, "gemini",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["verdict"], "أجّل")


class TestOtherProvider(unittest.TestCase):
    def test_gemini_written_reviewed_by_nemotron(self):
        spy = _SpyGenerate()
        result = sr.review_once(CHAPTER, "gemini",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["writer"], "gemini")
        self.assertEqual(result["reviewer"], "nemotron")
        self.assertEqual(len(spy.calls), 1)
        self.assertEqual(spy.calls[0]["provider"], "nemotron")

    def test_nemotron_written_reviewed_by_gemini(self):
        spy = _SpyGenerate()
        result = sr.review_once(CHAPTER, "nemotron",
                                generate_fn=spy,
                                state=state_lib.default_state(),
                                now=NOW)
        self.assertEqual(result["reviewer"], "gemini")
        self.assertEqual(spy.calls[0]["provider"], "gemini")

    def test_single_round_only(self):
        spy = _SpyGenerate()
        sr.review_once(CHAPTER, "gemini", generate_fn=spy,
                       state=state_lib.default_state(), now=NOW)
        self.assertEqual(len(spy.calls), 1)

    def test_same_provider_rejected(self):
        with self.assertRaises(sr.SecondReviewError):
            sr.review_once(CHAPTER, "gemini", reviewer="gemini",
                           generate_fn=_SpyGenerate(),
                           state=state_lib.default_state(), now=NOW)

    def test_unknown_writer_rejected(self):
        with self.assertRaises(ValueError):
            sr.review_once(CHAPTER, "غير-موجود",
                           generate_fn=_SpyGenerate(),
                           state=state_lib.default_state(), now=NOW)

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            sr.review_once("   ", "gemini",
                           generate_fn=_SpyGenerate(),
                           state=state_lib.default_state(), now=NOW)


class TestBudgets(unittest.TestCase):
    def test_consumes_both_providers_budgets(self):
        state = state_lib.default_state()
        # الكتابة استهلكت ميزانية الكاتب أصلًا (محاولة واحدة).
        state_lib.record_attempt(
            state, oc.GEMINI_DEFAULT_MODEL, True, now=NOW,
            model=oc.GEMINI_DEFAULT_MODEL)
        drivers = _drivers()
        result = sr.review_once(CHAPTER, "gemini", state=state,
                                drivers=drivers, now=NOW)
        self.assertEqual(result["verdict"], "اقبل")
        # المراجعة استهلكت ميزانية المراجع عبر generate().
        self.assertEqual(len(drivers["openrouter-free"].calls), 1)
        # الكاتب لم يُستدعَ في المراجعة — استهلاكه من الكتابة.
        self.assertEqual(drivers["gemini"].calls, [])
        usage = result["usage"]
        self.assertEqual(usage["gemini"]["calls_today"], 1)
        self.assertEqual(usage["nemotron"]["calls_today"], 1)
        self.assertEqual(usage["nemotron"]["remaining"], 49)

    def test_exhausted_reviewer_budget_refuses(self):
        state = state_lib.default_state()
        _exhaust(state, mr.NEMOTRON_MODEL, 50)
        spy = _SpyGenerate()
        with self.assertRaises(mr.BudgetExhaustedError):
            sr.review_once(CHAPTER, "gemini", generate_fn=spy,
                           state=state, now=NOW)
        self.assertEqual(spy.calls, [])

    def test_unlimited_reviewer_budget_does_not_refuse(self):
        # ميزانية غير مضبوطة (remaining=None — «صفر = غير مضبوط»
        # من جولة AlphaCLI) لا تُرفض ولا تكسر المقارنة.
        state = state_lib.default_state()
        spy = _SpyGenerate()
        unlimited = {
            "providers": {
                "nemotron": {"remaining": None, "daily_limit": None,
                          "calls_today": 0, "reset_at": "غدًا",
                          "can_run": True},
            },
            "should_stop": False, "stop_reason": "",
            "stop_cause": "",
        }
        with mock.patch.object(mr, "plan_budget",
                               return_value=unlimited):
            result = sr.review_once(CHAPTER, "gemini", generate_fn=spy,
                                    state=state, now=NOW)
        self.assertEqual(result["verdict"], "اقبل")
        self.assertEqual(len(spy.calls), 1)

    def test_quota_stops_without_second_provider(self):
        failing = _FakeDriver(
            "openrouter-free",
            fail=md.ProviderError("quota_or_region_restriction",
                                  "429 من المزوّد"))
        drivers = _drivers(nemotron=failing)
        state = state_lib.default_state()
        with self.assertRaises(mr.QuotaError):
            sr.review_once(CHAPTER, "gemini", state=state,
                           drivers=drivers, now=NOW)
        # بلا مزود ثانٍ للمهمة نفسها بعد 429.
        self.assertEqual(drivers["gemini"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])


class TestParseVerdict(unittest.TestCase):
    def test_parse_accept(self):
        self.assertEqual(sr.parse_verdict("الحكم: اقبل")[0],
                         "اقبل")

    def test_parse_reject_with_evidence(self):
        verdict, evidence = sr.parse_verdict(
            "الحكم: ارفض بدليل\nالدليل: تناقض في السطر 3.")
        self.assertEqual(verdict, "ارفض بدليل")
        self.assertIn("تناقض", evidence)


if __name__ == "__main__":
    unittest.main()
