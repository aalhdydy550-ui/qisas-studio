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
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "youtube-api-key")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("FILEKEY\n")
            os.chmod(path, 0o600)
            self.assertEqual(
                yo.api_key(environ={}, key_file=path), "FILEKEY")

    def test_key_file_open_permissions_refused(self):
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


class TestCleanShareUrl(unittest.TestCase):
    def test_si_tracking_removed_id_and_path_kept(self):
        self.assertEqual(
            yo.clean_share_url(
                "https://youtu.be/abcDEF123_-?si=sharetoken"),
            "https://youtu.be/abcDEF123_-")
        self.assertEqual(
            yo.clean_share_url(
                "https://www.youtube.com/watch?v=abcDEF123_-"
                "&si=x&feature=share&t=42"),
            "https://www.youtube.com/watch?v=abcDEF123_-&t=42")

    def test_known_tracking_params_removed_content_kept(self):
        self.assertEqual(
            yo.clean_share_url(
                "https://www.youtube.com/watch?utm_source=a"
                "&v=abcDEF123_-&list=PLx&index=3&fbclid=f"
                "&gclid=g&mc_cid=c&mc_eid=e&ref=r"),
            "https://www.youtube.com/watch?v=abcDEF123_-"
            "&list=PLx&index=3")

    def test_clean_url_unchanged(self):
        url = ("https://www.youtube.com/watch?v=abcDEF123_-"
               "&list=PLx&t=42#chapter")
        self.assertEqual(yo.clean_share_url(url), url)
        shorts = "https://www.youtube.com/shorts/abcDEF123_-"
        self.assertEqual(yo.clean_share_url(shorts), shorts)

    def test_invalid_share_url_refused(self):
        with self.assertRaises(yo.YtOfficialError) as ctx:
            yo.clean_share_url("abcDEF123_-")
        self.assertIn("invalid_share_url", str(ctx.exception))


def _official(**overrides):
    meta = {"source": "youtube_data_api",
            "video_id": "abcDEF123_-",
            "title": "قصة معرَّفة", "channel": "قناة قصص",
            "duration": 90, "views": 1234,
            "url": "https://www.youtube.com/watch?v=abcDEF123_-"}
    meta.update(overrides)
    return meta


class TestIdentificationGate(unittest.TestCase):
    def test_bare_id_and_link_refused_named(self):
        for ref in ("abcDEF123_-",
                    "https://youtu.be/abcDEF123_-?si=x",
                    None, {}):
            with self.assertRaises(
                    yo.UnidentifiedVideoError) as ctx:
                yo.require_identified_video(ref)
            self.assertEqual(ctx.exception.reason,
                             "unidentified_video")
            self.assertIn("title", ctx.exception.missing)
            self.assertIn("channel", ctx.exception.missing)

    def test_missing_title_or_channel_refused(self):
        for field in ("title", "channel"):
            with self.assertRaises(
                    yo.UnidentifiedVideoError) as ctx:
                yo.require_identified_video(
                    _official(**{field: "  "}))
            self.assertIn(field, ctx.exception.missing)

    def test_unofficial_source_refused(self):
        with self.assertRaises(yo.UnidentifiedVideoError) as ctx:
            yo.require_identified_video(
                _official(source="third_party_scrape"))
        self.assertIn("source", ctx.exception.missing)

    def test_id_url_mismatch_refused(self):
        with self.assertRaises(yo.UnidentifiedVideoError) as ctx:
            yo.require_identified_video(_official(
                url="https://youtu.be/zzzYYY987_-?si=x"))
        self.assertEqual(ctx.exception.reason,
                         "video_id_mismatch")

    def test_identified_official_passes_url_cleaned(self):
        video = yo.require_identified_video(_official(
            url="https://www.youtube.com/watch"
                "?v=abcDEF123_-&si=x"))
        self.assertTrue(video["identified"])
        self.assertEqual(
            video["url"],
            "https://www.youtube.com/watch?v=abcDEF123_-")

    def test_video_api_reply_without_title_refused(self):
        def empty(url):
            return {"items": [_video_item(
                "abcDEF123_-", "", 10, channel="")]}
        client = yo.YtOfficial(key="TESTKEY", fetcher=empty)
        with self.assertRaises(yo.UnidentifiedVideoError):
            client.video("abcDEF123_-")

    def test_video_api_reply_stamped_official(self):
        client = yo.YtOfficial(key="TESTKEY", fetcher=FakeApi())
        result = client.video("abcDEF123_-")
        self.assertEqual(result["source"], "youtube_data_api")


if __name__ == "__main__":
    unittest.main()
