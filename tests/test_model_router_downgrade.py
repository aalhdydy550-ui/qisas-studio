#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات دمج `call_with_downgrade` في مسار التوليد الفعلي.

الدمج (2026-12-14): `lib/model_router.py::generate()` —
مسار كتابة القصص/الروايات — يعيد المحاولة مرة عند المزود
والنموذج نفسيهما بلا `temperature` عند رفضها صراحةً،
ويتعلم القدرة في ذاكرة (مزود، نموذج). تثبت هذه الاختبارات
مسار التدهور وحدود الأمان: لا إعادة عند 429/مصادقة، ولا
تخفيض لخطأ عام، و`max_tokens`/`system` لا يُحذفان أبدًا،
ومفتاح التعطيل `QISAS_NO_PARAM_DOWNGRADE=1` يعيد السلوك
القديم، وطبقة المحركات تحذف المعلمة فعليًا عند None.
بلا شبكة: محركات وهمية محقونة وmock للـHTTP/subprocess.
"""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import llm_state as state_lib
from lib import model_driver as md
from lib import model_router as mr
from lib import omniroute_client as oc

NOW = 1750000000.0

_PARAM_REJECTION = (
    "Unsupported value: 'temperature' does not support 0.7 "
    "with this model. Only the default value is supported.")


class _RecordingDriver(md.Driver):
    """محرك وهمي يسجّل المعلمات ويتصرف حسب دالة محقونة."""

    def __init__(self, name, reply="رد وهمي", behavior=None):
        self.name = name
        self.reply = reply
        self.behavior = behavior
        self.calls = []

    def send(self, prompt, model=None, system=None,
             max_tokens=200, temperature=0.7, timeout=120):
        self.calls.append({
            "prompt": prompt, "model": model, "system": system,
            "max_tokens": max_tokens, "temperature": temperature,
        })
        if self.behavior is not None:
            return self.behavior(self, temperature)
        return self.reply

    def models(self):
        return ["fake-model"]

    def health(self):
        return {"available": True, "model": "fake-model"}


def _reject_temperature(driver, temperature):
    if temperature is not None:
        raise md.ProviderError("unknown", _PARAM_REJECTION)
    return driver.reply


def _drivers(gemini=None, nemotron=None, lite=None):
    return {
        "gemini": gemini or _RecordingDriver("gemini", "رد Gemini"),
        "openrouter-free": nemotron or _RecordingDriver(
            "openrouter-free", "رد Nemotron"),
        "gemini-flash-lite": lite or _RecordingDriver(
            "gemini-flash-lite", "رد Lite"),
    }


class _DowngradeBase(unittest.TestCase):
    def setUp(self):
        mr.clear_call_log()
        mr.clear_capability_cache()
        self.state = state_lib.default_state()
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("QISAS_NO_PARAM_DOWNGRADE", None)
        self.addCleanup(mr.clear_capability_cache)
        self.addCleanup(mr.clear_call_log)


class TestDowngradePath(_DowngradeBase):
    def test_rejected_temperature_retried_once_same_provider(self):
        gemini = _RecordingDriver(
            "gemini", "رد بعد التخفيض",
            behavior=_reject_temperature)
        drivers = _drivers(gemini=gemini)
        text = mr.generate(
            "اكتب فصلًا", "فصل-رواية", system="أنت راوٍ",
            max_tokens=321, temperature=0.7,
            state=self.state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد بعد التخفيض")
        # محاولتان عند المزود نفسه: بـtemperature ثم بلا ها.
        self.assertEqual(
            [c["temperature"] for c in gemini.calls], [0.7, None])
        # max_tokens وsystem حارسا تكلفة/دلالة — لا يُحذفان.
        for call in gemini.calls:
            self.assertEqual(call["max_tokens"], 321)
            self.assertEqual(call["system"], "أنت راوٍ")
        # لا مزود آخر ولا خطوة إضافية خارج المزود نفسه.
        self.assertEqual(drivers["openrouter-free"].calls, [])
        self.assertEqual(drivers["gemini-flash-lite"].calls, [])
        # التخفيض موثّق في سجل المكالمات.
        log = mr.call_log()
        self.assertEqual(len(log), 1)
        self.assertIn("تخفيض معلمات", log[0]["reason"])
        self.assertIn("temperature", log[0]["reason"])

    def test_learned_capability_dropped_upfront_next_call(self):
        gemini = _RecordingDriver(
            "gemini", "رد", behavior=_reject_temperature)
        drivers = _drivers(gemini=gemini)
        for _ in range(2):
            text = mr.generate(
                "اكتب فصلًا", "فصل-رواية", state=self.state,
                drivers=drivers, now=NOW)
            self.assertEqual(text, "رد")
        # الأولى: رفض + تخفيض؛ الثانية: حذف مسبق بلا رفض.
        self.assertEqual(
            [c["temperature"] for c in gemini.calls],
            [0.7, None, None])

    def test_no_learning_when_downgraded_retry_also_fails(self):
        def behavior(driver, temperature):
            if temperature is not None:
                raise md.ProviderError("unknown", _PARAM_REJECTION)
            raise md.ProviderError("upstream_outage", "503")

        gemini = _RecordingDriver(
            "gemini", "رد Gemini", behavior=behavior)
        drivers = _drivers(gemini=gemini)
        text = mr.generate(
            "اكتب فصلًا", "فصل-رواية", state=self.state,
            drivers=drivers, now=NOW)
        # التجاوز القائم للمزود التالي يعمل كما كان.
        self.assertEqual(text, "رد Nemotron")
        self.assertEqual(
            [c["temperature"] for c in gemini.calls], [0.7, None])
        # لا تعلّم بلا نجاح مخفَّض فعلي.
        model_id = mr.provider_budgets()["gemini"]["model"]
        self.assertEqual(
            mr._CAPABILITY_CACHE.rejected("gemini", model_id),
            set())

    def test_caller_temperature_none_sends_once(self):
        gemini = _RecordingDriver(
            "gemini", "رد", behavior=_reject_temperature)
        drivers = _drivers(gemini=gemini)
        text = mr.generate(
            "اكتب فصلًا", "فصل-رواية", temperature=None,
            state=self.state, drivers=drivers, now=NOW)
        self.assertEqual(text, "رد")
        self.assertEqual(len(gemini.calls), 1)
        self.assertIsNone(gemini.calls[0]["temperature"])


class TestDowngradeSafety(_DowngradeBase):
    def test_quota_error_never_retried_even_mentioning_param(self):
        def behavior(driver, temperature):
            raise md.ProviderError(
                "quota_or_region_restriction",
                "429 rate limit; temperature unsupported")

        gemini = _RecordingDriver(
            "gemini", "رد", behavior=behavior)
        drivers = _drivers(gemini=gemini)
        with self.assertRaises(mr.QuotaError):
            mr.generate(
                "اكتب فصلًا", "فصل-رواية", state=self.state,
                drivers=drivers, now=NOW)
        self.assertEqual(len(gemini.calls), 1)
        self.assertEqual(drivers["openrouter-free"].calls, [])

    def test_auth_error_never_retried(self):
        def behavior(driver, temperature):
            raise md.ProviderError(
                "invalid_credentials",
                "401 invalid api key; temperature unsupported")

        gemini = _RecordingDriver(
            "gemini", "رد", behavior=behavior)
        drivers = _drivers(gemini=gemini)
        with self.assertRaises(mr.ModelRouterError):
            mr.generate(
                "اكتب فصلًا", "فصل-رواية", state=self.state,
                drivers=drivers, now=NOW)
        self.assertEqual(len(gemini.calls), 1)
        self.assertEqual(drivers["openrouter-free"].calls, [])

    def test_generic_value_error_is_not_param_rejection(self):
        def behavior(driver, temperature):
            raise ValueError("temperature خارج النطاق المسموح")

        gemini = _RecordingDriver(
            "gemini", "رد Gemini", behavior=behavior)
        drivers = _drivers(gemini=gemini)
        text = mr.generate(
            "اكتب فصلًا", "فصل-رواية", state=self.state,
            drivers=drivers, now=NOW)
        # بلا إعادة تخفيض عند المزود نفسه؛ التجاوز القائم فقط.
        self.assertEqual(len(gemini.calls), 1)
        self.assertEqual(text, "رد Nemotron")

    def test_server_error_failover_unchanged(self):
        def behavior(driver, temperature):
            raise md.ProviderError("upstream_outage", "503")

        gemini = _RecordingDriver(
            "gemini", "رد Gemini", behavior=behavior)
        drivers = _drivers(gemini=gemini)
        text = mr.generate(
            "اكتب فصلًا", "فصل-رواية", state=self.state,
            drivers=drivers, now=NOW)
        self.assertEqual(len(gemini.calls), 1)
        self.assertEqual(text, "رد Nemotron")

    def test_kill_switch_restores_single_send(self):
        os.environ["QISAS_NO_PARAM_DOWNGRADE"] = "1"
        gemini = _RecordingDriver(
            "gemini", "رد", behavior=_reject_temperature)
        drivers = _drivers(gemini=gemini)
        with self.assertRaises(mr.ModelRouterError):
            mr.generate(
                "اكتب فصلًا", "فصل-رواية", provider="gemini",
                state=self.state, drivers=drivers, now=NOW)
        self.assertEqual(len(gemini.calls), 1)
        self.assertEqual(gemini.calls[0]["temperature"], 0.7)


class _FakeHTTPResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestDriverLayerOmitsTemperature(unittest.TestCase):
    """temperature=None يحذف المعلمة فعليًا لا يعيد افتراضيًا."""

    def test_chat_cli_omits_flag_when_none(self):
        proc = mock.Mock(returncode=0, stdout="رد", stderr="")
        with mock.patch.object(
                oc.subprocess, "run", return_value=proc) as run:
            oc.chat_cli("m", "نص", temperature=None)
            cmd = run.call_args[0][0]
            self.assertNotIn("--temperature", cmd)
            oc.chat_cli("m", "نص", temperature=0.7)
            cmd = run.call_args[0][0]
            self.assertIn("--temperature", cmd)
            self.assertIn("0.7", cmd)

    def test_chat_http_omits_key_when_none(self):
        payload = {"choices": [{"message": {"content": "رد"}}]}
        with mock.patch.dict(os.environ,
                             {"OMNIROUTE_API_KEY": "test-key"}):
            with mock.patch.object(
                    oc.urllib.request, "urlopen",
                    return_value=_FakeHTTPResponse(payload)) as op:
                oc.chat_http("http://localhost:9", "m", "نص",
                             temperature=None)
                body = json.loads(op.call_args[0][0].data)
                self.assertNotIn("temperature", body)
                self.assertIn("max_tokens", body)

    def test_chat_ollama_omits_option_when_none(self):
        payload = {"message": {"content": "رد"}}
        with mock.patch.object(
                oc.urllib.request, "urlopen",
                return_value=_FakeHTTPResponse(payload)) as op:
            oc.chat_ollama("نص", temperature=None)
            body = json.loads(op.call_args[0][0].data)
            self.assertNotIn("temperature", body["options"])
            self.assertIn("num_predict", body["options"])


if __name__ == "__main__":
    unittest.main()
