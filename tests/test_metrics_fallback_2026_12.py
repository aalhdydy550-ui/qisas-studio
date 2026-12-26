#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بدائل قياس مشروعة بحدود صريحة (26 ديسمبر 2026).

vidIQ صفر حتى 28 ديسمبر 09:04 وكابتشا تيك توك أحيانًا:
يوتيوب Data API الرسمي ضمن سقف حصة، وتيك توك من الملف
العام بلا دخول، وفيسبوك عبر facebook-cli — والناقص
«غير متاح» لا صفر ولا مخترع، ولا VPH بلا مصدر.
كل المنافذ محقونة: بلا شبكة وبلا مفتاح حقيقي.
"""
import json
import os
import sys
import unittest

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import analyze
from lib import metrics_fallback as fallback


class FakeYtClient:
    def __init__(self, fail=False):
        self.quota_units = 0
        self.calls = 0
        self.fail = fail

    def channel(self, ref, latest=10):
        self.calls += 1
        if self.fail:
            raise RuntimeError("quotaExceeded")
        self.quota_units = 3
        return {
            "channel_id": "UC-test", "title": "قصص وعبر",
            "handle": "@zoozka-o3f", "subscribers": 72,
            "total_views": 5000, "video_count": 40,
            "latest_videos": [{
                "video_id": "abc", "title": "حاتم",
                "views": 120, "likes": 9, "comments": 2,
                "published_at": "2026-12-25T13:18:00Z",
                "url": "https://www.youtube.com/watch?v=abc",
                "views_per_day": 999.0}],
            "quota_units": 3}


class TestYoutubeFallback(unittest.TestCase):
    def test_official_metrics_within_quota_no_vph(self):
        client = FakeYtClient()
        result = fallback.youtube_metrics(
            "@zoozka-o3f", client=client, quota_budget=100)
        self.assertTrue(result["available"])
        self.assertEqual(result["subscribers"], 72)
        self.assertEqual(result["quota_units"], 3)
        video = result["latest_videos"][0]
        self.assertEqual(video["views"], 120)
        # لا VPH مستنتج ولا متوسط متنكر.
        self.assertIsNone(video["vph"])
        self.assertNotIn("views_per_day", video)
        self.assertIn("غير متاح", result["unavailable"]["vph"])
        self.assertIn("~3 أيام",
                      result["unavailable"]["retention"])

    def test_quota_budget_refuses_before_any_call(self):
        client = FakeYtClient()
        result = fallback.youtube_metrics(
            "@zoozka-o3f", client=client, quota_budget=2)
        self.assertFalse(result["available"])
        self.assertEqual(client.calls, 0)
        self.assertIn("غير متاح", result["reason"])

    def test_api_failure_is_unavailable_not_zero(self):
        result = fallback.youtube_metrics(
            "@zoozka-o3f", client=FakeYtClient(fail=True))
        self.assertFalse(result["available"])
        self.assertNotIn("subscribers", result)
        self.assertIn("غير متاح", result["reason"])


class TestTiktokFallback(unittest.TestCase):
    def test_public_profile_stats(self):
        # شكل صباح 26 ديسمبر 2026: 24 متابعًا/116 إعجابًا/
        # حفظ واحد — من إحصاءات الملف المضمّنة.
        html = ('{"stats":{"followerCount":24,'
                '"followingCount":3,"heartCount":116,'
                '"videoCount":31,"collectCount":1}}')
        result = fallback.tiktok_public_metrics(
            "@qisaswaebareg",
            fetcher=lambda url: (200, html))
        self.assertTrue(result["available"])
        self.assertEqual(result["followers"], 24)
        self.assertEqual(result["likes"], 116)
        self.assertEqual(result["saves"], 1)

    def test_saves_absent_is_unavailable_not_zero(self):
        html = ('{"stats":{"followerCount":24,'
                '"heartCount":116,"videoCount":31}}')
        result = fallback.tiktok_public_metrics(
            "qisaswaebareg", fetcher=lambda url: (200, html))
        self.assertTrue(result["available"])
        self.assertIsNone(result["saves"])
        self.assertIn("غير متاح",
                      result["unavailable"]["saves"])

    def test_captcha_is_unavailable_no_bypass(self):
        calls = []

        def fetcher(url):
            calls.append(url)
            return 403, "captcha verify to continue"

        result = fallback.tiktok_public_metrics(
            "qisaswaebareg", fetcher=fetcher)
        self.assertFalse(result["available"])
        self.assertEqual(len(calls), 1)  # لا إعادة طرق
        self.assertIn("كابتشا", result["reason"])

    def test_saves_sole_source_account_reader_wins(self):
        # مصدر الحفظ الوحيد read_tiktok_saves: قارئ الحساب
        # المحقون يغلب collectCount العام المختلف، والطلب
        # العام واحد مشترك لا طلب ثانٍ للحفظ.
        calls = []
        html = ('{"stats":{"followerCount":24,'
                '"heartCount":116,"videoCount":31,'
                '"collectCount":1}}')

        def fetcher(url):
            calls.append(url)
            return 200, html

        result = fallback.tiktok_public_metrics(
            "qisaswaebareg", fetcher=fetcher,
            account_reader=lambda handle: {"saves": 7})
        self.assertTrue(result["available"])
        self.assertEqual(result["saves"], 7)
        self.assertEqual(result["saves_source"],
                         "tiktok_account")
        self.assertEqual(len(calls), 1)

    def test_captcha_with_account_saves_partial_section(self):
        # كابتشا الملف العام لا تخفي حفظًا مقاسًا من الحساب:
        # قسم جزئي بالحفظ وحده والباقي غير متاح بلا صفر.
        result = fallback.tiktok_public_metrics(
            "qisaswaebareg",
            fetcher=lambda url: (403, "captcha"),
            account_reader=lambda handle: {"saves": 3})
        self.assertTrue(result["available"])
        self.assertEqual(result["saves"], 3)
        self.assertIsNone(result["followers"])
        self.assertIn("غير متاح",
                      result["unavailable"]["followers"])
        self.assertIn("كابتشا",
                      result["unavailable"]["followers"])

    def test_captcha_saves_unavailable_not_zero(self):
        result = fallback.tiktok_public_metrics(
            "qisaswaebareg",
            fetcher=lambda url: (403, "captcha"))
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])
        self.assertIn("غير متاح",
                      result["unavailable"]["saves"])
        self.assertIn("كابتشا", result["unavailable"]["saves"])

    def test_no_embedded_stats_is_unavailable(self):
        result = fallback.tiktok_public_metrics(
            "qisaswaebareg",
            fetcher=lambda url: (200, "<html>login</html>"))
        self.assertFalse(result["available"])
        self.assertIn("غير متاح", result["reason"])


def _fb_runner(payload, code=0):
    def runner(argv):
        assert "account-insights" in argv
        return code, json.dumps(payload), ""
    return runner


class TestFacebookFallback(unittest.TestCase):
    def test_insights_parsed_strict_ints(self):
        payload = {"results": [{"metrics": [
            {"field": "follower_count",
             "rendered_text": "310"},
            {"field": "views", "rendered_text": "3,260"},
            {"field": "unique_viewers",
             "rendered_text": "1.2K"},
            {"field": "engagement_including_clicks",
             "value": 88},
        ]}]}
        result = fallback.facebook_page_metrics(
            "1048148471706586", runner=_fb_runner(payload))
        self.assertTrue(result["available"])
        self.assertEqual(result["metrics"]["follower_count"], 310)
        self.assertEqual(result["metrics"]["views"], 3260)
        # المختصر لا يُحوَّل تخمينًا.
        self.assertIsNone(result["metrics"]["unique_viewers"])
        self.assertIn("غير متاح",
                      result["unavailable"]["unique_viewers"])
        self.assertIsNone(result["metrics"]["new_followers"])

    def test_cli_failure_is_unavailable(self):
        result = fallback.facebook_page_metrics(
            "1048148471706586",
            runner=_fb_runner({}, code=1))
        self.assertFalse(result["available"])
        self.assertIn("غير متاح", result["reason"])


class TestFallbackReport(unittest.TestCase):
    def test_report_and_format_name_unavailable(self):
        report = analyze.fallback_metrics(
            youtube_ref="@zoozka-o3f",
            tiktok_handle="qisaswaebareg",
            facebook_page_id="1048148471706586",
            youtube_client=FakeYtClient(),
            tiktok_fetcher=lambda url: (403, "captcha"),
            facebook_runner=_fb_runner({"results": [
                {"metrics": [{"field": "views",
                              "rendered_text": "100"}]}]}))
        self.assertTrue(report["youtube"]["available"])
        self.assertFalse(report["tiktok"]["available"])
        self.assertTrue(report["facebook"]["available"])
        text = fallback.format_fallback_report(report)
        self.assertIn("غير متاح", text)
        self.assertIn("كابتشا", text)

    def test_unconfigured_sections_named_not_dropped(self):
        report = fallback.fallback_report()
        for section in ("youtube", "tiktok", "facebook"):
            self.assertFalse(report[section]["available"])
            self.assertIn("غير مضبوط", report[section]["reason"])


if __name__ == "__main__":
    unittest.main()
