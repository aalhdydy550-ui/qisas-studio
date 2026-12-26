#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مصدر حفظ تيك توك الثابت (26 ديسمبر 2026).

قيمة مقروءة من أرقام الحساب المحقونة أو الملف العام،
وكابتشا = «غير متاح» بلا تجاوز وبلا إعادة طرق، وغياب
الحقل = «غير متاح» لا صفر. صفر مقروء صراحة قيمة
حقيقية. كل المنافذ محقونة: بلا شبكة وبلا دخول.
"""
import os
import sys
import unittest

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import tiktok_saves_source as saves

PROFILE_HTML = (
    '<script>{"stats":{"followerCount":24,"heartCount":116,'
    '"videoCount":40,"collectCount":1}}</script>')
PROFILE_NO_SAVES_HTML = (
    '<script>{"stats":{"followerCount":24,"heartCount":116,'
    '"videoCount":40}}</script>')


class CountingFetcher:
    def __init__(self, status, html):
        self.status = status
        self.html = html
        self.calls = 0

    def __call__(self, url):
        self.calls += 1
        return self.status, self.html


class TiktokSavesSourceTest(unittest.TestCase):
    def test_public_profile_value_read(self):
        fetcher = CountingFetcher(200, PROFILE_HTML)
        result = saves.read_tiktok_saves(
            "@qisaswaebareg", fetcher=fetcher)
        self.assertTrue(result["available"])
        self.assertEqual(result["saves"], 1)
        self.assertEqual(result["source"],
                         "tiktok_public_profile")
        self.assertEqual(fetcher.calls, 1)

    def test_account_reader_preferred_over_public(self):
        fetcher = CountingFetcher(200, PROFILE_HTML)
        result = saves.read_tiktok_saves(
            "qisaswaebareg", fetcher=fetcher,
            account_reader=lambda handle: {"saves": 7})
        self.assertTrue(result["available"])
        self.assertEqual(result["saves"], 7)
        self.assertEqual(result["source"], "tiktok_account")
        self.assertEqual(fetcher.calls, 0)

    def test_explicit_zero_is_a_real_value(self):
        result = saves.read_tiktok_saves(
            "qisaswaebareg",
            account_reader=lambda handle: {"collectCount": 0})
        self.assertTrue(result["available"])
        self.assertEqual(result["saves"], 0)

    def test_captcha_page_unavailable_no_retry(self):
        fetcher = CountingFetcher(
            200, "<html>Verify to continue — captcha</html>")
        result = saves.read_tiktok_saves(
            "qisaswaebareg", fetcher=fetcher)
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])
        self.assertIn("غير متاح", result["reason"])
        self.assertIn("كابتشا", result["reason"])
        self.assertEqual(fetcher.calls, 1)

    def test_blocked_status_unavailable(self):
        for status in (401, 403, 429):
            fetcher = CountingFetcher(status, "")
            result = saves.read_tiktok_saves(
                "qisaswaebareg", fetcher=fetcher)
            self.assertFalse(result["available"], status)
            self.assertIsNone(result["saves"], status)
            self.assertEqual(fetcher.calls, 1, status)

    def test_missing_field_is_unavailable_not_zero(self):
        fetcher = CountingFetcher(200, PROFILE_NO_SAVES_HTML)
        result = saves.read_tiktok_saves(
            "qisaswaebareg", fetcher=fetcher)
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])
        self.assertIn("غير متاح", result["unavailable"]["saves"])

    def test_account_missing_field_unavailable(self):
        result = saves.read_tiktok_saves(
            "qisaswaebareg",
            account_reader=lambda handle: {"followers": 24})
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])

    def test_abbreviated_value_not_guessed(self):
        result = saves.read_tiktok_saves(
            "qisaswaebareg",
            account_reader=lambda handle: {"saves": "1.2K"})
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])

    def test_account_captcha_flag_unavailable(self):
        result = saves.read_tiktok_saves(
            "qisaswaebareg",
            account_reader=lambda handle: {"captcha": True})
        self.assertFalse(result["available"])
        self.assertIn("كابتشا", result["reason"])

    def test_account_reader_none_falls_back_to_public(self):
        fetcher = CountingFetcher(200, PROFILE_HTML)
        result = saves.read_tiktok_saves(
            "qisaswaebareg", fetcher=fetcher,
            account_reader=lambda handle: None)
        self.assertTrue(result["available"])
        self.assertEqual(result["saves"], 1)

    def test_account_reader_exception_unavailable(self):
        def boom(handle):
            raise RuntimeError("انتهت الجلسة")

        result = saves.read_tiktok_saves(
            "qisaswaebareg", account_reader=boom)
        self.assertFalse(result["available"])
        self.assertIn("غير متاح", result["reason"])

    def test_video_collect_not_attributed_to_profile(self):
        # collectCount خارج كتلة stats (فيديو منفرد) لا يُقرأ
        # حفظًا للملف.
        html = ('<script>{"stats":{"followerCount":24},'
                '"item":{"collectCount":99}}</script>')
        fetcher = CountingFetcher(200, html)
        result = saves.read_tiktok_saves(
            "qisaswaebareg", fetcher=fetcher)
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])

    def test_invalid_handle_unavailable(self):
        result = saves.read_tiktok_saves(
            "bad handle!", fetcher=CountingFetcher(200, ""))
        self.assertFalse(result["available"])
        self.assertIsNone(result["saves"])


if __name__ == "__main__":
    unittest.main()
