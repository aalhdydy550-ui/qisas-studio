#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات فحوصات الحسابات — بلا شبكة وبلا حسابات حقيقية.

facebook-cli يُستبدل بمحاكاة؛ وتوكن يوتيوب ملف مؤقت بوقت
إنشاء مضبوط (os.utime)؛ ورصيد Veo من إعداد مؤقت.
"""
import datetime
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import accounts

TODAY = datetime.date(2026, 11, 22)
UPLOAD_SCOPE = accounts.YT_UPLOAD_SCOPE


def _fb_proc(results, returncode=0):
    proc = mock.MagicMock()
    proc.returncode = returncode
    proc.stdout = json.dumps({"results": results})
    proc.stderr = ""
    return proc


def _video_entry(caption="قصة تجريبية", views=694):
    return {"object_id": "122",
            "published_time": "2026-11-21T08:02:01Z",
            "metadata": {"caption_excerpt": caption,
                         "metadata_text": "Video · 48s"},
            "metrics": [{"field": "views", "value": views}],
            "activity": []}


def _token_file(td, days_ago=1, scopes=None, refresh=True):
    path = os.path.join(td, "youtube-token.json")
    data = {"token": "ya29.fake", "expiry": "2026-11-22T10:00:00Z",
            "scopes": scopes if scopes is not None else [UPLOAD_SCOPE],
            "token_uri": "https://oauth2.googleapis.com/token"}
    if refresh:
        data["refresh_token"] = "1//fake-refresh"
    Path(path).write_text(json.dumps(data), encoding="utf-8")
    mtime = datetime.datetime(2026, 11, 22) - datetime.timedelta(
        days=days_ago)
    stamp = mtime.timestamp()
    os.utime(path, (stamp, stamp))
    return path


class TestFacebookPage(unittest.TestCase):
    def test_missing_page_id_is_error(self):
        c = accounts.check_facebook_page({})
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")

    def test_non_numeric_page_id_is_error(self):
        c = accounts.check_facebook_page(
            {"publish": {"page_id": "abc"}})
        self.assertFalse(c["ok"])

    def test_no_facebook_bin_is_warning(self):
        cfg = {"publish": {"page_id": "1048148471706586"}}
        with mock.patch("lib.accounts.publish_lib.find_facebook_bin",
                        return_value=None):
            c = accounts.check_facebook_page(cfg)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")

    def test_last_video_passes(self):
        cfg = {"publish": {"page_id": "1048148471706586"}}
        runner = lambda cmd, **kw: _fb_proc([_video_entry()])
        with mock.patch("lib.accounts.publish_lib.find_facebook_bin",
                        return_value="facebook-cli"):
            c = accounts.check_facebook_page(cfg, runner=runner)
        self.assertTrue(c["ok"])
        self.assertIn("694", c["detail"])

    def test_failed_read_is_warning_not_error(self):
        cfg = {"publish": {"page_id": "1048148471706586"}}
        runner = lambda cmd, **kw: _fb_proc([], returncode=1)
        with mock.patch("lib.accounts.publish_lib.find_facebook_bin",
                        return_value="facebook-cli"):
            c = accounts.check_facebook_page(cfg, runner=runner)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")


class TestYoutubeToken(unittest.TestCase):
    def test_missing_token_is_warning(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {"youtube_token": os.path.join(
                td, "nope.json")}}
            c = accounts.check_youtube_token(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")

    def test_legacy_token_used_when_unconfigured(self):
        # ع4: بلا مسار صريح في الإعداد، توكن في الموقع القديم
        # داخل المستودع يُقبل مع تنبيه stderr يسمّي النقل.
        with tempfile.TemporaryDirectory() as td:
            legacy = _token_file(td, 1)
            missing = os.path.join(td, "nope.json")
            with mock.patch.object(accounts, "DEFAULT_TOKEN_PATH",
                                   missing), mock.patch.object(
                    accounts, "LEGACY_TOKEN_PATH", legacy):
                err = io.StringIO()
                with redirect_stderr(err):
                    c = accounts.check_youtube_token({}, today=TODAY)
            self.assertTrue(c["ok"])
            self.assertIn("موقعه القديم", err.getvalue())

    def test_explicit_missing_token_not_replaced_by_legacy(self):
        # ع4: مسار صريح مفقود يُبلَّغ مفقودًا — لا يُستبدل بصمت
        # بتوكن قديم في موقع آخر (وإلا أخفى الفحص الغياب).
        with tempfile.TemporaryDirectory() as td:
            legacy = _token_file(td, 1)
            missing = os.path.join(td, "nope.json")
            cfg = {"publish": {"youtube_token": os.path.join(
                td, "other-missing.json")}}
            with mock.patch.object(accounts, "DEFAULT_TOKEN_PATH",
                                   missing), mock.patch.object(
                    accounts, "LEGACY_TOKEN_PATH", legacy):
                c = accounts.check_youtube_token(cfg, today=TODAY)
            self.assertFalse(c["ok"])
            self.assertEqual(c["level"], "warn")

    def test_fresh_token_passes_with_days_left(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {"youtube_token": _token_file(td, 1)}}
            c = accounts.check_youtube_token(cfg, today=TODAY)
        self.assertTrue(c["ok"])
        self.assertIn("6 أيام", c["detail"])

    def test_token_with_two_days_left_is_error(self):
        # الجولة 6: يومان أو أقل = خطأ لا تنبيهًا — أعد الموافقة
        # فورًا (كان «warn» في الجولة 5؛ غيّره القرار الجديد).
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {"youtube_token": _token_file(td, 5)}}
            c = accounts.check_youtube_token(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")
        self.assertIn("2 يومين", c["detail"])

    def test_expired_token_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {"youtube_token": _token_file(td, 8)}}
            c = accounts.check_youtube_token(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")

    def test_token_without_refresh_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {"youtube_token": _token_file(
                td, 1, refresh=False)}}
            c = accounts.check_youtube_token(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")

    def test_token_without_upload_scope_warns(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {"youtube_token": _token_file(
                td, 1, scopes=["https://www.googleapis.com/auth/"
                               "youtube.readonly"])}}
            c = accounts.check_youtube_token(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")

    def test_corrupt_token_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "youtube-token.json")
            Path(path).write_text("{not json", encoding="utf-8")
            c = accounts.check_youtube_token(
                {"publish": {"youtube_token": path}}, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")


class TestVeoBalance(unittest.TestCase):
    def test_missing_veo_section_warns(self):
        c = accounts.check_veo_balance({}, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")

    def test_healthy_balance_passes(self):
        # رصيد سليم ومحدَّث قبل ساعة (عمر معروف وحديث — الجولة 8:
        # رصيد بلا updated_at يُحذَّر منه الآن، فالاختبار يمرّر
        # ختمًا حديثًا صراحةً).
        fresh = (datetime.datetime.now(datetime.timezone.utc)
                 - datetime.timedelta(hours=1)).isoformat()
        cfg = {"veo": {"balance_units": 680,
                       "renews": "2026-12-13",
                       "daily_cost_min": 100,
                       "daily_cost_max": 140,
                       "updated_at": fresh}}
        c = accounts.check_veo_balance(cfg, today=TODAY)
        self.assertTrue(c["ok"])
        self.assertIn("680", c["detail"])

    def test_balance_below_one_video_warns(self):
        cfg = {"veo": {"balance_units": 50,
                       "renews": "2026-12-13"}}
        c = accounts.check_veo_balance(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")

    def test_invalid_balance_is_error(self):
        cfg = {"veo": {"balance_units": -5,
                       "renews": "2026-12-13"}}
        c = accounts.check_veo_balance(cfg, today=TODAY)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")


class TestSocialTokens(unittest.TestCase):
    """فحصا توكن TikTok/Instagram (الجولة 9): ملف فقط — بلا
    شبكة وبلا رفع أو نشر. كل الكتابة في مجلد مؤقت."""

    def test_missing_token_is_unlinked_warning(self):
        with tempfile.TemporaryDirectory() as td:
            c = accounts.check_tiktok_token(studio_dir=td)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")
        self.assertIn("غير مربوط", c["detail"])
        with tempfile.TemporaryDirectory() as td:
            c = accounts.check_instagram_token(studio_dir=td)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "warn")

    def test_saved_token_is_linked(self):
        from lib import social_publish as social_lib
        with tempfile.TemporaryDirectory() as td:
            social_lib.save_token("tiktok", "x" * 20, studio_dir=td)
            c = accounts.check_tiktok_token(studio_dir=td)
        self.assertTrue(c["ok"])
        self.assertIn("مربوط", c["detail"])
        with tempfile.TemporaryDirectory() as td:
            social_lib.save_token("instagram", "y" * 20, studio_dir=td)
            c = accounts.check_instagram_token(studio_dir=td)
        self.assertTrue(c["ok"])

    def test_corrupt_token_file_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            Path(os.path.join(td, "tiktok-token.json")).write_text(
                "{not json", encoding="utf-8")
            c = accounts.check_tiktok_token(studio_dir=td)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")

    def test_short_token_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            Path(os.path.join(td, "instagram-token.json")).write_text(
                json.dumps({"token": "short"}), encoding="utf-8")
            c = accounts.check_instagram_token(studio_dir=td)
        self.assertFalse(c["ok"])
        self.assertEqual(c["level"], "error")


class TestRunAccountChecks(unittest.TestCase):
    def test_returns_five_checks(self):
        fresh = (datetime.datetime.now(datetime.timezone.utc)
                 - datetime.timedelta(hours=1)).isoformat()
        with tempfile.TemporaryDirectory() as td:
            cfg = {"publish": {
                       "page_id": "1048148471706586",
                       "youtube_token": _token_file(td, 1)},
                   "veo": {"balance_units": 680,
                           "renews": "2026-12-13",
                           "updated_at": fresh}}
            runner = lambda cmd, **kw: _fb_proc([_video_entry()])
            with mock.patch(
                    "lib.accounts.publish_lib.find_facebook_bin",
                    return_value="facebook-cli"):
                checks = accounts.run_account_checks(
                    cfg, runner=runner, today=TODAY)
        self.assertEqual(len(checks), 5)
        names = [c["name"] for c in checks]
        self.assertIn("توكن TikTok", names)
        self.assertIn("توكن Instagram", names)
        self.assertTrue(all(c["ok"] for c in checks[:3]))


if __name__ == "__main__":
    unittest.main()
