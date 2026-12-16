#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انتظار صحة OmniRoute بعد الإقلاع (2026-12-16).

نافذة الصمت ~دقيقة بعد ريستارت الـVM: أول طلب كان يفشل فورًا
رغم أن الخادم يُقلع. الانتظار بمهلة واضحة 75ث عند علامة
إقلاع، واستسلام سريع (10ث) عند اتصال مرفوض متواصل، ولا
انتظار ولا إعادة على 429/أخطاء إعداد. بلا شبكة: مسبار وساعة
ونوم محقونة.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import omniroute_client as client_lib
from lib.omniroute_client import OmniRouteError

LOCAL = "http://127.0.0.1:20128"


class _Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def _probe_from(statuses, clock=None, probe_seconds=0.0):
    """مسبار يرجع الحالات بالترتيب (الأخيرة تتكرر)."""
    calls = []

    def probe(base_url, timeout):
        calls.append(timeout)
        if clock is not None:
            clock.now += probe_seconds
        idx = min(len(calls) - 1, len(statuses) - 1)
        return statuses[idx]

    probe.calls = calls
    return probe


class TestWaitForHealth(unittest.TestCase):
    def test_healthy_immediately(self):
        clock = _Clock()
        probe = _probe_from(["ok"])
        self.assertTrue(client_lib.wait_for_omniroute_health(
            LOCAL, probe=probe, sleep=clock.sleep, clock=clock))
        self.assertEqual(clock.now, 0.0)
        self.assertEqual(len(probe.calls), 1)

    def test_booting_then_healthy_within_deadline(self):
        clock = _Clock()
        probe = _probe_from(["booting"] * 30 + ["ok"])
        self.assertTrue(client_lib.wait_for_omniroute_health(
            LOCAL, probe=probe, sleep=clock.sleep, clock=clock))
        self.assertLessEqual(clock.now, 75.0)

    def test_booting_gives_up_at_75s_deadline(self):
        clock = _Clock()
        probe = _probe_from(["booting"], clock=clock,
                            probe_seconds=2.0)
        self.assertFalse(client_lib.wait_for_omniroute_health(
            LOCAL, probe=probe, sleep=clock.sleep, clock=clock))
        # موعد نهائي صريح: لا تجاوز للمهلة إلا بزمن مسبار واحد.
        self.assertLessEqual(clock.now, 77.0)
        self.assertGreaterEqual(clock.now, 75.0)

    def test_refused_gives_up_after_grace_not_full_wait(self):
        clock = _Clock()
        probe = _probe_from(["refused"])
        self.assertFalse(client_lib.wait_for_omniroute_health(
            LOCAL, probe=probe, sleep=clock.sleep, clock=clock))
        self.assertLessEqual(
            clock.now,
            client_lib.OMNIROUTE_HEALTH_REFUSED_GRACE_SECONDS)

    def test_refused_then_booting_extends_to_full_deadline(self):
        # الحارس يُقلع الخادم أثناء الانتظار: رفض أولًا ثم ربط
        # بلا جاهزية — تُمدَّد المهلة للكاملة ولا يُستسلم عند 10ث.
        clock = _Clock()
        probe = _probe_from(["refused"] * 5 + ["booting"] * 40
                            + ["ok"])
        self.assertTrue(client_lib.wait_for_omniroute_health(
            LOCAL, probe=probe, sleep=clock.sleep, clock=clock))
        self.assertGreater(clock.now, 10.0)

    def test_config_response_no_wait(self):
        clock = _Clock()
        probe = _probe_from(["config"])
        self.assertFalse(client_lib.wait_for_omniroute_health(
            LOCAL, probe=probe, sleep=clock.sleep, clock=clock))
        self.assertEqual(clock.now, 0.0)

    def test_non_loopback_never_probes(self):
        probe = _probe_from(["refused"])
        self.assertTrue(client_lib.wait_for_omniroute_health(
            "https://example.com", probe=probe))
        self.assertEqual(probe.calls, [])


class TestCallWithHealthRetry(unittest.TestCase):
    def test_transient_network_waits_and_retries_once(self):
        calls = []

        def fn():
            calls.append(1)
            if len(calls) == 1:
                raise OmniRouteError(
                    "تعذر الوصول: [Errno 111] Connection refused")
            return "رد"

        with mock.patch.object(
                client_lib, "wait_for_omniroute_health",
                return_value=True) as wait:
            self.assertEqual(
                client_lib._call_with_health_retry(fn, LOCAL),
                "رد")
        self.assertEqual(len(calls), 2)
        wait.assert_called_once_with(
            LOCAL,
            timeout=client_lib.OMNIROUTE_HEALTH_WAIT_SECONDS)

    def test_still_unhealthy_reraises_original(self):
        def fn():
            raise OmniRouteError("connection timed out")

        with mock.patch.object(
                client_lib, "wait_for_omniroute_health",
                return_value=False):
            with self.assertRaises(OmniRouteError):
                client_lib._call_with_health_retry(fn, LOCAL)

    def test_quota_and_config_never_wait_or_retry(self):
        for text in ("HTTP 429: rate limit exceeded",
                     "HTTP 401: unauthorized",
                     "HTTP 404: model not found"):
            calls = []

            def fn(text=text):
                calls.append(1)
                raise OmniRouteError(text)

            with mock.patch.object(
                    client_lib, "wait_for_omniroute_health") as wait:
                with self.assertRaises(OmniRouteError):
                    client_lib._call_with_health_retry(fn, LOCAL)
            self.assertEqual(len(calls), 1, text)
            wait.assert_not_called()


class TestPrewait(unittest.TestCase):
    def test_prewait_only_when_booting(self):
        with mock.patch.object(
                client_lib, "_probe_omniroute_health",
                return_value="booting"), \
                mock.patch.object(
                    client_lib, "wait_for_omniroute_health") as wait:
            client_lib._prewait_omniroute_health(LOCAL, 75.0)
        wait.assert_called_once_with(LOCAL, timeout=75.0)

    def test_prewait_skips_refused_and_healthy(self):
        for status in ("refused", "ok", "config"):
            with mock.patch.object(
                    client_lib, "_probe_omniroute_health",
                    return_value=status), \
                    mock.patch.object(
                        client_lib,
                        "wait_for_omniroute_health") as wait:
                client_lib._prewait_omniroute_health(LOCAL, 75.0)
            wait.assert_not_called()


if __name__ == "__main__":
    unittest.main()
