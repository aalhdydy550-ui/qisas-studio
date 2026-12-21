#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات إعادة رفع يوتيوب عند عطل عابر (إصلاح 2026-12-21).

500/502/503/504 تُعاد بتراجع محدود على نفس طلب الاستئناف؛
429 توقف صلب وباقي 4xx بلا إعادة. محاكاة كاملة بلا شبكة.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import youtube_upload as yu


class FakeHttpError(Exception):
    def __init__(self, status):
        self.resp = mock.Mock(status=status)
        self.content = ("err %s" % status).encode("ascii")
        super().__init__("HTTP %s" % status)


class FakeMedia:
    def __init__(self, *args, **kwargs):
        pass


class FakeInsert:
    """outcomes: قائمة حالات HTTP أو رد نهائي dict أو None (تقدم)."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def next_chunk(self):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, int):
            raise FakeHttpError(outcome)
        return None, outcome


class FakeThumbRequest:
    def __init__(self, outcomes):
        self.outcomes = outcomes

    def execute(self):
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, int):
            raise FakeHttpError(outcome)
        return {}


class FakeService:
    def __init__(self, outcomes, thumb_outcomes=()):
        self.insert_req = FakeInsert(outcomes)
        self.thumb_outcomes = list(thumb_outcomes)
        self.thumb_calls = 0

    def videos(self):
        service = self

        class Videos:
            def insert(self, part, body, media_body):
                return service.insert_req

        return Videos()

    def thumbnails(self):
        service = self

        class Thumbs:
            def set(self, videoId, media_body):
                service.thumb_calls += 1
                return FakeThumbRequest(service.thumb_outcomes)

        return Thumbs()


def run_upload(service, sleeps, **kwargs):
    with mock.patch.object(yu, "_require_approval",
                           lambda *a, **k: "allow"), \
            mock.patch.object(
                yu, "_import_google",
                lambda: (None, None, None, None,
                         FakeHttpError, FakeMedia)):
        return yu.upload_video(service, "/tmp/x.mp4", "عنوان",
                               "وصف", [], sleep=sleeps.append,
                               **kwargs)


class TestUploadRetry(unittest.TestCase):
    def test_503_twice_then_success_with_backoff(self):
        service = FakeService([503, 503, {"id": "yt-1"}])
        sleeps = []
        res = run_upload(service, sleeps)
        self.assertEqual(res["video_id"], "yt-1")
        self.assertEqual(service.insert_req.calls, 3)
        self.assertEqual(sleeps, [1.0, 2.0])

    def test_each_retryable_status_retried(self):
        for status in (500, 502, 503, 504):
            service = FakeService([status, {"id": "yt-2"}])
            sleeps = []
            res = run_upload(service, sleeps)
            self.assertEqual(res["video_id"], "yt-2", status)
            self.assertEqual(service.insert_req.calls, 2, status)
            self.assertEqual(sleeps, [1.0], status)

    def test_429_is_hard_stop_no_retry(self):
        service = FakeService([429, {"id": "yt-3"}])
        sleeps = []
        with self.assertRaises(RuntimeError):
            run_upload(service, sleeps)
        self.assertEqual(service.insert_req.calls, 1)
        self.assertEqual(sleeps, [])

    def test_other_4xx_not_retried(self):
        for status in (400, 401, 403, 404, 501):
            service = FakeService([status, {"id": "yt-4"}])
            sleeps = []
            with self.assertRaises(RuntimeError):
                run_upload(service, sleeps)
            self.assertEqual(service.insert_req.calls, 1, status)
            self.assertEqual(sleeps, [], status)

    def test_unknown_status_not_retried(self):
        class BareError(FakeHttpError):
            def __init__(self):
                Exception.__init__(self, "bare")
                self.resp = None
                self.content = b"bare"

        service = FakeService([{"id": "yt-5"}])

        def boom():
            raise BareError()

        service.insert_req.next_chunk = boom
        sleeps = []
        with self.assertRaises(RuntimeError):
            run_upload(service, sleeps)
        self.assertEqual(sleeps, [])

    def test_retries_exhausted_bounded(self):
        service = FakeService([503] * 10)
        sleeps = []
        with self.assertRaises(RuntimeError):
            run_upload(service, sleeps)
        # محاولة أولى + UPLOAD_MAX_RETRIES إعادة، ثم فشل صريح.
        self.assertEqual(service.insert_req.calls,
                         yu.UPLOAD_MAX_RETRIES + 1)
        self.assertEqual(sleeps, [1.0, 2.0, 4.0, 8.0, 16.0])

    def test_progress_resets_failure_counter(self):
        # max_retries=1: عطل، تقدم ناجح، عطل آخر، نجاح — بلا نفاد.
        service = FakeService([503, None, 503, {"id": "yt-6"}])
        sleeps = []
        res = run_upload(service, sleeps, max_retries=1)
        self.assertEqual(res["video_id"], "yt-6")
        self.assertEqual(service.insert_req.calls, 4)
        self.assertEqual(sleeps, [1.0, 1.0])

    def test_thumbnail_503_retried_429_not(self):
        with tempfile.NamedTemporaryFile(suffix=".jpg") as thumb:
            service = FakeService([{"id": "yt-7"}],
                                  thumb_outcomes=[503, {}])
            sleeps = []
            res = run_upload(service, sleeps, thumbnail=thumb.name)
            self.assertEqual(res["video_id"], "yt-7")
            self.assertEqual(service.thumb_calls, 2)
            self.assertEqual(sleeps, [1.0])

            service = FakeService([{"id": "yt-8"}],
                                  thumb_outcomes=[429, {}])
            sleeps = []
            res = run_upload(service, sleeps, thumbnail=thumb.name)
            self.assertEqual(res["video_id"], "yt-8")
            self.assertEqual(service.thumb_calls, 1)
            self.assertEqual(sleeps, [])

    def test_invalid_max_retries_rejected(self):
        service = FakeService([{"id": "yt-9"}])
        for bad in (-1, True, 1.5, "3"):
            with self.assertRaises(ValueError):
                run_upload(service, [], max_retries=bad)


if __name__ == "__main__":
    unittest.main()
