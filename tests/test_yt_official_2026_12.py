#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عميل Data API الرسمي — اختبارات بلا شبكة (fetcher محقون)."""
import os
import unittest
import urllib.parse

from lib import yt_official as yo


def _video_item(vid, title, views, channel="قناة قصص"):
    return {"id": vid,
            "snippet": {"title": title, "channelTitle": channel,
                        "channelId": "UCx",
                        "publishedAt": "2026-12-01T00:00:00Z"},
            "statistics": {"viewCount": str(views), "likeCount": "7",
                           "commentCount": "3"},
            "contentDetails": {"duration": "PT1M30S"}}


class FakeApi:
    def __init__(self):
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        parsed = urllib.parse.urlparse(url)
        q = urllib.parse.parse_qs(parsed.query)
        assert q.get("key") == ["TESTKEY"]
        if parsed.path.endswith("/search"):
            return {"items": [{"id": {"videoId": "v1"}},
                              {"id": {"videoId": "v2"}}]}
        if parsed.path.endswith("/videos"):
            ids = q["id"][0].split(",")
            return {"items": [_video_item(i, "فيديو " + i,
                                          1000 if i == "v1" else 500)
                              for i in ids]}
        if parsed.path.endswith("/channels"):
            return {"items": [{
                "id": "UCx",
                "snippet": {"title": "قناة قصص",
                            "customUrl": "@qisas",
                            "publishedAt": "2020-01-01T00:00:00Z"},
                "statistics": {"subscriberCount": "1234",
                               "viewCount": "99999",
                               "videoCount": "42"},
                "contentDetails": {"relatedPlaylists":
                                   {"uploads": "UUx"}}}]}
        if parsed.path.endswith("/playlistItems"):
            return {"items": [{"contentDetails": {"videoId": "v1"}},
                              {"contentDetails": {"videoId": "v2"}}]}
        if parsed.path.endswith("/commentThreads"):
            return {"items": [{"snippet": {"topLevelComment": {
                "snippet": {"textDisplay": "ليه البطل ساب البيت؟",
                            "likeCount": 9,
                            "authorDisplayName": "مشاهد",
                            "publishedAt": "2026-12-02T00:00:00Z"}}}}]}
        raise AssertionError(url)


class TestYtOfficial(unittest.TestCase):
    def client(self):
        self.fake = FakeApi()
        return yo.YtOfficial(key="TESTKEY", fetcher=self.fake)

    def test_search_outliers_shape_and_quota(self):
        result = self.client().search_videos("قصص وعبر", max_results=10)
        self.assertEqual([v["video_id"] for v in result["videos"]],
                         ["v1", "v2"])
        self.assertEqual(result["videos"][0]["duration"], 90)
        self.assertIsNotNone(result["videos"][0]["views_per_day"])
        self.assertEqual(result["quota_units"], 101)  # search+vids

    def test_channel_latest(self):
        result = self.client().channel("@qisas", latest=2)
        self.assertEqual(result["subscribers"], 1234)
        self.assertEqual(len(result["latest_videos"]), 2)
        self.assertEqual(result["quota_units"], 3)

    def test_video_from_url(self):
        result = self.client().video(
            "https://www.youtube.com/watch?v=v1abc12345")
        self.assertEqual(result["video_id"], "v1abc12345")

    def test_comments_feed_question_mining(self):
        from lib import yt_research as yr
        result = self.client().top_comments("v1")
        mined = yr.mine_questions(result["comments"])
        self.assertTrue(mined["top"])

    def test_missing_key_arabic_no_network(self):
        with self.assertRaises(yo.YtOfficialError) as ctx:
            yo.YtOfficial(environ={})
        self.assertIn("YOUTUBE_API_KEY", str(ctx.exception))

    def test_api_error_never_leaks_key(self):
        def boom(url):
            return {"error": {"code": 403, "errors": [
                {"reason": "quotaExceeded"}]}}
        client = yo.YtOfficial(key="SECRETKEY", fetcher=boom)
        with self.assertRaises(yo.YtOfficialError) as ctx:
            client.video("v1")
        self.assertNotIn("SECRETKEY", str(ctx.exception))
        self.assertIn("حصة", str(ctx.exception))

    def test_key_from_locked_file(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "youtube-api-key")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("FILEKEY\n")
            os.chmod(path, 0o600)
            self.assertEqual(
                yo.api_key(environ={}, key_file=path), "FILEKEY")

    def test_key_file_open_permissions_refused(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "youtube-api-key")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("FILEKEY\n")
            os.chmod(path, 0o644)
            with self.assertRaises(yo.YtOfficialError) as ctx:
                yo.api_key(environ={}, key_file=path)
            self.assertIn("chmod 600", str(ctx.exception))
            self.assertNotIn("FILEKEY", str(ctx.exception))

    def test_env_key_beats_file(self):
        self.assertEqual(
            yo.api_key(environ={"YOUTUBE_API_KEY": "ENVKEY"},
                       key_file="/nonexistent/key"),
            "ENVKEY")

    def test_parse_duration(self):
        self.assertEqual(yo.parse_duration("PT2H3M4S"), 7384)
        self.assertIsNone(yo.parse_duration("junk"))


if __name__ == "__main__":
    unittest.main()
