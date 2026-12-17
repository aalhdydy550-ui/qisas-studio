#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تغذية ذاكرة الأداء وحارس مراجع الأرشفة."""
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import perf_feed as pf
from lib import perf_memory as pm
from lib import video_archive as va

NOW = datetime(2026, 12, 13, 19, 30, tzinfo=timezone.utc)


class _FakeYt:
    def __init__(self, videos):
        self.videos = videos
        self.calls = 0

    def channel(self, handle, latest=10):
        self.calls += 1
        return {"title": "قصص وعبر", "handle": handle,
                "latest_videos": self.videos[:latest],
                "quota_units": 3}


def _yt_video(vid="abc123", views=500):
    return {"video_id": vid, "title": "هوك صادم قصير | قصة حقيقية",
            "views": views, "duration": 55,
            "published_at": "2026-12-12T20:30:00Z",
            "url": "https://www.youtube.com/watch?v=%s" % vid}


def _fb_runner(payload):
    def run(argv):
        assert argv[1:4] == ["pages", "posts", "list"]
        return 0, json.dumps(payload), ""
    return run


FB_PAYLOAD = {"results": [{
    "object_id": "122134359369269645",
    "published_time": "2026-12-13T14:32:58Z",
    "metadata": {"caption_excerpt": "اكتب 1 أو 2: هوك فيسبوك\nباقي"},
    "metrics": [{"field": "views", "rendered_text": "1,234",
                 "value": None}],
}]}


class TestPerfFeed(unittest.TestCase):
    def test_youtube_feed_records_and_dedupes_same_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "perf.jsonl")
            ledger = os.path.join(tmp, "ledger.jsonl")
            client = _FakeYt([_yt_video(), _yt_video("def456", 90)])
            first = pf.feed_youtube(channel="@test", client=client, path=path,
                                    ledger_path=ledger, now=NOW)
            self.assertTrue(first["available"])
            self.assertEqual(first["added"], 2)
            second = pf.feed_youtube(channel="@test", client=client, path=path,
                                     ledger_path=ledger, now=NOW)
            self.assertEqual(second["added"], 0)
            self.assertEqual(second["skipped_duplicate"], 2)
            records = pm.load_records(path)["records"]
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0]["hook"], "هوك صادم قصير")
            self.assertEqual(records[0]["video_id"], "abc123")
            self.assertEqual(records[0]["source"],
                             "youtube-data-api-v3:channel-latest")

    def test_youtube_feed_quota_cap_skips_without_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = os.path.join(tmp, "ledger.jsonl")
            from lib import metrics_board as mb
            mb.ledger_record(1000, "seed", ledger, NOW)
            client = _FakeYt([_yt_video()])
            report = pf.feed_youtube(channel="@test", client=client,
                                     path=os.path.join(tmp, "p.jsonl"),
                                     ledger_path=ledger, now=NOW)
            self.assertFalse(report["available"])
            self.assertIn("سقف الاستوديو", report["reason"])
            self.assertEqual(client.calls, 0)

    def test_facebook_feed_duration_none_not_invented(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "perf.jsonl")
            report = pf.feed_facebook(page_id="123", runner=_fb_runner(FB_PAYLOAD),
                                      path=path, now=NOW)
            self.assertTrue(report["available"])
            self.assertEqual(report["added"], 1)
            rec = pm.load_records(path)["records"][0]
            self.assertEqual(rec["platform"], "facebook")
            self.assertEqual(rec["views"], 1234)
            self.assertIsNone(rec["duration_s"])
            # شرائح المدة تتخطى None بلا كسر الاقتراح
            self.assertEqual(pm.suggest([rec])["suggestions"], [])

    def test_facebook_failure_named_not_raised(self):
        report = pf.feed_facebook(
            page_id="123",
            runner=lambda argv: (1, "", "boom"), now=NOW)
        self.assertFalse(report["available"])
        self.assertIn("غير متاح", report["reason"])

    def test_feed_all_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "perf.jsonl")
            report = pf.feed_all(
                channel="@test", fb_page_id="123",
                yt_client=_FakeYt([_yt_video()]),
                fb_runner=_fb_runner(FB_PAYLOAD), path=path,
                ledger_path=os.path.join(tmp, "ledger.jsonl"),
                now=NOW)
            self.assertEqual(report["added"], 2)
            self.assertEqual(report["total_records"], 2)
            self.assertIn("ذاكرة الأداء: 2", pf.format_feed(report))


class TestArchiveReferenceGuard(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.td.name, "videos")
        self.archive = os.path.join(self.td.name, "archive")
        os.makedirs(self.root)
        old = time.time() - 30 * 86400
        for name in ("manqasha-part2-full.mp4", "free-old.mp4"):
            path = os.path.join(self.root, name)
            with open(path, "wb") as fh:
                fh.write(b"x" * (6 * 1024 * 1024))
            os.utime(path, (old, old))
        self.queue = os.path.join(self.td.name, "queue.md")
        with open(self.queue, "w", encoding="utf-8") as fh:
            fh.write("- ج2 (`~/workspace/videos/"
                     "manqasha-part2-full.mp4`، 60ث)\n")

    def tearDown(self):
        self.td.cleanup()

    def test_referenced_file_protected_in_inventory(self):
        report = va.inventory(self.root,
                              reference_paths=[self.queue])
        rels = [c["rel"] for c in report["candidates"]]
        self.assertEqual(rels, ["free-old.mp4"])
        self.assertEqual(report["protected_count"], 1)
        self.assertEqual(report["protected"][0]["rel"],
                         "manqasha-part2-full.mp4")
        self.assertIn("queue.md",
                      report["protected"][0]["reference"])

    def test_referenced_file_refused_at_execute(self):
        # جرد قديم بلا فحص مراجع ثم تنفيذ بالفحص: رفض صريح
        report = va.inventory(self.root, check_references=False)
        self.assertEqual(report["candidate_count"], 2)
        result = va.archive_candidates(
            report, self.archive, reference_paths=[self.queue])
        self.assertEqual([m["rel"] for m in result["moved"]],
                         ["free-old.mp4"])
        self.assertEqual(len(result["refused"]), 1)
        self.assertIn("مرجع حي", result["refused"][0]["reason"])
        self.assertTrue(os.path.isfile(
            os.path.join(self.root, "manqasha-part2-full.mp4")))

    def test_referenced_videos_scans_tracker_dir(self):
        trackers = os.path.join(self.td.name, "studio-work")
        os.makedirs(trackers)
        with open(os.path.join(trackers, "published-tracker.md"),
                  "w", encoding="utf-8") as fh:
            fh.write("فيديو: free-old.mp4 منشور\n")
        found = va.referenced_videos([trackers])
        self.assertIn("free-old.mp4", found)

    def test_negative_or_nan_threshold_rejected(self):
        # حدّ سالب كان يجعل كل فيديو مرشحًا عند --execute
        for kwargs in ({"older_than_days": -1},
                       {"older_than_days": float("nan")},
                       {"min_size_mb": -5}):
            with self.assertRaises(va.VideoArchiveError):
                va.inventory(self.root, **kwargs)


if __name__ == "__main__":
    unittest.main()
