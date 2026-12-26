#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مجسّ جلسة يوتيوب قراءة فقط (26 ديسمبر 2026).

«مثبتة» بدليل مكتمل من مصدر موثوق محقون فقط؛ غياب
المصدر/الدليل/الهوية أو تحقق معلّق أو مفاتيح أسرار =
«غير متاح» بالسبب — لا تسجيل دخول ولا كوكيز ولا تجاوز.
بلا شبكة وبلا متصفح: كل المصادر محقونة.
"""
import os
import sys
import unittest

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import youtube_session_probe as probe


def _evidence(**overrides):
    data = {"kind": "browser_check", "authenticated": True,
            "handle": "@zoozka-o3f",
            "evidence": "زر إنشاء وقناتي ظاهران في الاستوديو",
            "checked_at": "2026-12-26 12:00"}
    data.update(overrides)
    return lambda: data


class YoutubeSessionProbeTest(unittest.TestCase):
    def test_no_source_is_unavailable_not_assumed(self):
        result = probe.probe_youtube_session()
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "غير متاح")
        self.assertIn("غير متاح", result["detail"])
        self.assertIsNone(result["evidence"])

    def test_browser_check_evidence_proves_session(self):
        result = probe.probe_youtube_session(_evidence())
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "مثبتة")
        self.assertEqual(result["channel"], "@zoozka-o3f")
        self.assertIn("مثبتة", result["detail"])

    def test_official_api_evidence_proves_session(self):
        result = probe.probe_youtube_session(_evidence(
            kind="official_api", handle=None,
            channel_id="UC-test"))
        self.assertTrue(result["ok"])
        self.assertEqual(result["source_kind"], "official_api")

    def test_bare_true_without_evidence_rejected(self):
        result = probe.probe_youtube_session(lambda: True)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "غير متاح")

    def test_untrusted_source_kind_rejected(self):
        result = probe.probe_youtube_session(
            _evidence(kind="cookie_export"))
        self.assertFalse(result["ok"])
        self.assertIn("غير موثوق", result["reason"])

    def test_secret_keys_rejected_and_not_echoed(self):
        result = probe.probe_youtube_session(
            _evidence(cookies="SECRET-VALUE"))
        self.assertFalse(result["ok"])
        self.assertNotIn("SECRET-VALUE", str(result))

    def test_pending_verification_is_unavailable(self):
        result = probe.probe_youtube_session(
            _evidence(verification_pending=True))
        self.assertFalse(result["ok"])
        self.assertIn("تحقق معلّق", result["reason"])

    def test_unauthenticated_evidence_rejected(self):
        result = probe.probe_youtube_session(
            _evidence(authenticated=False))
        self.assertFalse(result["ok"])

    def test_missing_channel_identity_rejected(self):
        result = probe.probe_youtube_session(
            _evidence(handle=None, channel_id=None))
        self.assertFalse(result["ok"])
        self.assertIn("هوية قناة", result["reason"])

    def test_missing_evidence_text_rejected(self):
        result = probe.probe_youtube_session(
            _evidence(evidence="  "))
        self.assertFalse(result["ok"])

    def test_source_exception_is_unavailable_with_reason(self):
        def boom():
            raise RuntimeError("المتصفح مغلق")

        result = probe.probe_youtube_session(boom)
        self.assertFalse(result["ok"])
        self.assertIn("المتصفح مغلق", result["reason"])

    def test_non_callable_source_rejected(self):
        result = probe.probe_youtube_session({"ok": True})
        self.assertFalse(result["ok"])

    def test_adapter_matches_readiness_contract(self):
        # عقد publish_readiness._check_session: ok + detail.
        session_probe = probe.as_session_probe(_evidence())
        result = session_probe("youtube")
        self.assertIs(result["ok"], True)
        self.assertTrue(result["detail"])
        other = session_probe("tiktok")
        self.assertFalse(other["ok"])
        self.assertEqual(other["status"], "غير متاح")

    def test_adapter_without_source_stays_unavailable(self):
        result = probe.as_session_probe()("youtube")
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "غير متاح")


if __name__ == "__main__":
    unittest.main()
