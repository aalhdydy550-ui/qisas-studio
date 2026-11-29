#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات رادار الترندات والأفكار اليومي — جولة Ibrahim (v0.1.67) — T5.

كل البيانات هنا وهمية؛ والجالب محقون دائمًا — **بلا شبكة
حقيقية في أي اختبار**. الجالب الافتراضي (عميل MCP القائم)
يُختبر عبر ``runner`` محقون فقط.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import trend_radar, trend_scout
from lib.trend_radar import (
    CLIENT_PATH,
    DAILY_QUOTA_UNITS,
    SEARCH_QUOTA_UNITS,
    STATUS_PARKED,
    STATUS_REFUTED,
    TOP_CANDIDATES,
    WINDOW_HOURS,
    TrendRadarError,
    assess_coverage,
    build_search_query,
    coverage_gap,
    default_fetcher,
    deduplicate_videos,
    duplicate_risk,
    filter_new,
    filter_schedulable,
    filter_story_ideas,
    format_report,
    has_success_oracle,
    is_parked,
    is_refuted,
    is_story_video,
    load_seen,
    normalize_search_item,
    park,
    priority_score,
    quota_info,
    rank_ideas,
    refute,
    run_radar,
    save_seen,
    to_json,
    unpark,
    window_start,
)


def _video(number, title=None, channel=None, views=None, published=None):
    """فيديو وهمي بصيغة المقيّم (معرّف + رابط + تاريخ)."""
    return {
        "platform": "youtube",
        "channel": channel or f"قناة {number}",
        "title": title or f"قصة الرجل الذي فعل كذا {number}",
        "views": views if views is not None else 1000 * number,
        "likes": 100 * number,
        "comments": 10 * number,
        "url": f"https://www.youtube.com/watch?v=vid{number:02d}",
        "video_id": f"vid{number:02d}",
        "published_at": published or "2026-11-29T10:00:00Z",
        "duration": 55,
    }


def _fake_fetcher(videos, calls=None):
    """جالب وهمي يسجّل استدعاءاته ويرجع نسخة من القائمة."""
    def fetch(query, published_after, max_results=50):
        if calls is not None:
            calls.append({
                "query": query,
                "published_after": published_after,
                "max_results": max_results,
            })
        return [dict(video) for video in videos]
    return fetch


class QuotaTest(unittest.TestCase):
    """تكلفة البحث بالوحدات — بحث واحد = 100 وحدة (موثّقة)."""

    def test_search_cost_is_100_units_of_10000_daily(self):
        info = quota_info()
        self.assertEqual(info["search_units"], SEARCH_QUOTA_UNITS)
        self.assertEqual(info["search_units"], 100)
        self.assertEqual(info["daily_quota_units"], DAILY_QUOTA_UNITS)
        self.assertEqual(info["daily_quota_units"], 10000)
        self.assertEqual(info["searches_per_run"], 1)
        self.assertEqual(info["units_per_run"], 100)
        self.assertEqual(info["run_share_percent"], 1.0)

    def test_run_uses_exactly_one_search(self):
        calls = []
        videos = [_video(number) for number in range(1, 4)]
        run_radar(fetcher=_fake_fetcher(videos, calls), seen_path=False)
        self.assertEqual(len(calls), 1)

    def test_search_query_is_one_call_with_fixed_arabic_keywords(self):
        calls = []
        run_radar(fetcher=_fake_fetcher([_video(1)], calls),
                  seen_path=False)
        self.assertEqual(calls[0]["query"], build_search_query())
        self.assertEqual(calls[0]["query"],
                         " | ".join(trend_radar.SEARCH_KEYWORDS))

    def test_window_is_48_hours(self):
        self.assertEqual(WINDOW_HOURS, 48)
        now = datetime(2026, 11, 29, 13, 0, tzinfo=timezone.utc)
        start = window_start(now)
        self.assertEqual((now - start).total_seconds(), 48 * 3600)

    def test_fetcher_receives_published_after_48h_back(self):
        calls = []
        now = datetime(2026, 11, 29, 13, 0, tzinfo=timezone.utc)
        run_radar(fetcher=_fake_fetcher([_video(1)], calls), now=now,
                  seen_path=False)
        self.assertEqual(calls[0]["published_after"], "2026-11-27T13:00:00Z")


class ScoutSpyTest(unittest.TestCase):
    """التقييم يستدعي ``scout_trends`` فعلًا (تجسس)."""

    def test_run_radar_calls_scout_trends_with_fetched_videos(self):
        seen = []
        real_scout = trend_scout.scout_trends

        def spy(videos, top_n=5, min_videos=4):
            seen.append({"count": len(videos), "top_n": top_n})
            return real_scout(videos, top_n=top_n, min_videos=min_videos)

        videos = [_video(number) for number in range(1, 6)]
        original = trend_radar.trend_scout.scout_trends
        trend_radar.trend_scout.scout_trends = spy
        try:
            result = run_radar(fetcher=_fake_fetcher(videos),
                               seen_path=False)
        finally:
            trend_radar.trend_scout.scout_trends = original
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0]["count"], 5)
        self.assertEqual(seen[0]["top_n"], TOP_CANDIDATES)
        self.assertEqual(len(result["candidates"]), 5)
        self.assertIn("scout", result)

    def test_scout_result_is_embedded_in_radar_result(self):
        videos = [_video(number) for number in range(1, 4)]
        result = run_radar(fetcher=_fake_fetcher(videos), seen_path=False)
        self.assertEqual(result["scout"]["total"], 3)
        self.assertEqual(len(result["scout"]["candidates"]), 3)


class DedupTest(unittest.TestCase):
    """إزالة التكرار — داخل البحث وضد قائمة المشاهدات."""

    def test_duplicate_video_id_kept_once_with_highest_views(self):
        low = _video(1, views=100)
        high = _video(1, views=9000)
        other = _video(2)
        unique, removed = deduplicate_videos([low, high, other])
        self.assertEqual(removed, 1)
        self.assertEqual(len(unique), 2)
        kept = [video for video in unique
                if video["video_id"] == "vid01"][0]
        self.assertEqual(kept["views"], 9000)

    def test_duplicate_url_without_id_deduplicated(self):
        first = _video(1)
        second = _video(2)
        del first["video_id"]
        del second["video_id"]
        second["url"] = first["url"]
        unique, removed = deduplicate_videos([first, second])
        self.assertEqual(removed, 1)
        self.assertEqual(len(unique), 1)

    def test_run_radar_counts_duplicates(self):
        videos = [_video(1), _video(1), _video(2)]
        result = run_radar(fetcher=_fake_fetcher(videos), seen_path=False)
        self.assertEqual(result["fetched"], 3)
        self.assertEqual(result["duplicates_removed"], 1)
        self.assertEqual(result["new_count"], 2)
        self.assertEqual(len(result["candidates"]), 2)

    def test_second_run_on_same_seen_list_finds_zero_new(self):
        videos = [_video(1), _video(2)]
        with tempfile.TemporaryDirectory() as tmp:
            seen_path = os.path.join(tmp, "seen.json")
            first = run_radar(fetcher=_fake_fetcher(videos),
                              seen_path=seen_path)
            self.assertEqual(first["new_count"], 2)
            with self.assertRaises(ValueError) as caught:
                run_radar(fetcher=_fake_fetcher(videos),
                          seen_path=seen_path)
            self.assertIn("لا مرشحين", str(caught.exception))
            self.assertIn("جديدة", str(caught.exception))

    def test_seen_file_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            seen_path = os.path.join(tmp, "seen.json")
            self.assertEqual(load_seen(seen_path), set())
            save_seen({"id:vid01", "id:vid02"}, seen_path)
            self.assertEqual(load_seen(seen_path),
                             {"id:vid01", "id:vid02"})

    def test_filter_new_splits_known_from_fresh(self):
        videos = [_video(1), _video(2), _video(3)]
        fresh, known = filter_new(videos, {"id:vid02"})
        self.assertEqual(known, 1)
        self.assertEqual([video["video_id"] for video in fresh],
                         ["vid01", "vid03"])


class CandidatesTest(unittest.TestCase):
    """قائمة 10 مرشحين بالمشاهدات والتاريخ."""

    def test_top_ten_candidates_with_views_and_date(self):
        videos = [_video(number) for number in range(1, 13)]
        result = run_radar(fetcher=_fake_fetcher(videos), seen_path=False)
        self.assertEqual(len(result["candidates"]), 10)
        self.assertEqual(result["total"], 10)
        for entry in result["candidates"]:
            self.assertIsNotNone(entry["views"])
            self.assertIsInstance(entry["views"], (int, float))
            self.assertEqual(entry["published_at"], "2026-11-29T10:00:00Z")
            self.assertIn("video_id", entry)
            self.assertIn("score", entry)
            self.assertIn("reason", entry)

    def test_fewer_than_ten_returns_all(self):
        videos = [_video(number) for number in range(1, 4)]
        result = run_radar(fetcher=_fake_fetcher(videos), seen_path=False)
        self.assertEqual(len(result["candidates"]), 3)

    def test_empty_fetch_raises_arabic_error(self):
        with self.assertRaises(ValueError) as caught:
            run_radar(fetcher=_fake_fetcher([]), seen_path=False)
        message = str(caught.exception)
        self.assertIn("لا مرشحين", message)
        self.assertTrue(any("\u0600" <= char <= "\u06ff" for char in message))

    def test_non_list_fetcher_result_raises_arabic_error(self):
        with self.assertRaises(TrendRadarError) as caught:
            run_radar(fetcher=lambda q, p, m=50: {"oops": True},
                      seen_path=False)
        self.assertIn("قائمة فيديوهات", str(caught.exception))


class IdeasTest(unittest.TestCase):
    """وضع الأفكار يصفّي للقصص فقط — جالب واحد لا جالبان."""

    def test_ideas_filter_keeps_story_titles_only(self):
        story = _video(1, title="قصة الرجل الذي أيقظ أولاده للصلاة")
        other = _video(2, title="أفضل 10 هواتف في 2026 — مراجعة كاملة")
        recipe = _video(3, title="طريقة عمل الكشري في البيت")
        calls = []
        result = run_radar(
            fetcher=_fake_fetcher([story, other, recipe], calls),
            seen_path=False)
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(result["candidates"]), 3)
        self.assertEqual(len(result["ideas"]), 1)
        self.assertEqual(result["ideas"][0]["title"], story["title"])

    def test_ideas_exclude_horror_even_with_story_word(self):
        horror = _video(
            1, title="قصة رعب في المقبرة — ملهاش تفسير")
        self.assertFalse(is_story_video(horror["title"]))
        result = run_radar(fetcher=_fake_fetcher([horror]),
                           seen_path=False)
        self.assertEqual(result["ideas"], [])

    def test_is_story_video_keywords(self):
        self.assertTrue(is_story_video("حكاية جدتي عن الصبر"))
        self.assertTrue(is_story_video("عبرة من قصة تاجر أمين"))
        self.assertTrue(is_story_video("رواية قصيرة عن الوفاء"))
        self.assertFalse(is_story_video("أفضل 10 هواتف في 2026"))
        self.assertFalse(is_story_video(""))
        self.assertFalse(is_story_video(None))

    def test_filter_story_ideas_drops_excluded_status(self):
        candidates = [
            {"title": "قصة عبرة جميلة", "status": "مرشح"},
            {"title": "قصة رعب في المقبرة", "status": "مستبعد"},
        ]
        self.assertEqual(
            [entry["title"] for entry in filter_story_ideas(candidates)],
            ["قصة عبرة جميلة"])


class NormalizeTest(unittest.TestCase):
    """تطبيع عناصر نتائج بحث MCP بأشكالها المختلفة."""

    def test_flat_item(self):
        item = {"videoId": "abc", "title": "قصة عبرة",
                "channelTitle": "قناة القصص", "viewCount": 1234,
                "publishedAt": "2026-11-29T09:00:00Z"}
        video = normalize_search_item(item)
        self.assertEqual(video["video_id"], "abc")
        self.assertEqual(video["url"],
                         "https://www.youtube.com/watch?v=abc")
        self.assertEqual(video["views"], 1234)
        self.assertEqual(video["published_at"], "2026-11-29T09:00:00Z")
        self.assertEqual(video["platform"], "youtube")

    def test_snippet_and_statistics_nested_item(self):
        item = {"id": {"videoId": "xyz"},
                "snippet": {"title": "حكاية الصبر",
                            "channelTitle": "حكايات",
                            "publishedAt": "2026-11-28T20:00:00Z"},
                "statistics": {"viewCount": "5000", "likeCount": "300"}}
        video = normalize_search_item(item)
        self.assertEqual(video["video_id"], "xyz")
        self.assertEqual(video["views"], 5000)
        self.assertEqual(video["likes"], 300)

    def test_missing_title_raises_arabic_error(self):
        with self.assertRaises(ValueError) as caught:
            normalize_search_item({"videoId": "abc",
                                   "channelTitle": "قناة"})
        self.assertIn("عنوان", str(caught.exception))

    def test_missing_channel_raises_arabic_error(self):
        with self.assertRaises(ValueError) as caught:
            normalize_search_item({"videoId": "abc", "title": "قصة"})
        self.assertIn("قناة", str(caught.exception))


class DefaultFetcherTest(unittest.TestCase):
    """الجالب الافتراضي — عميل MCP القائم عبر ``runner`` محقون."""

    def _envelope(self, payload):
        return json.dumps({
            "isError": False,
            "content": [{"type": "text", "text": json.dumps(
                payload, ensure_ascii=False)}],
        }, ensure_ascii=False)

    def _runner(self, stdout, returncode=0):
        class Proc:
            def __init__(self):
                self.returncode = returncode
                self.stdout = stdout
                self.stderr = ""

        def run(cmd, **kwargs):
            self.captured_cmd = cmd
            # ملف الوسائط المؤقت يُحذف بعد الاستدعاء — اقرأه هنا.
            with open(cmd[5], encoding="utf-8") as handle:
                self.captured_args = json.load(handle)
            return Proc()
        return run

    def test_default_fetcher_calls_youtube_search_once(self):
        payload = [{"videoId": "abc", "title": "قصة عبرة",
                    "channelTitle": "قناة القصص", "viewCount": 100,
                    "publishedAt": "2026-11-29T09:00:00Z"}]
        videos = default_fetcher(
            "قصة وعبرة", "2026-11-27T13:00:00Z", 50,
            runner=self._runner(self._envelope(payload)))
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0]["video_id"], "abc")
        cmd = self.captured_cmd
        self.assertEqual(cmd[0], CLIENT_PATH)
        self.assertEqual(cmd[1:4], ["call-tool", "--name",
                                    "youtube_search"])
        self.assertTrue(cmd[4].endswith("--arguments-file"))
        args = self.captured_args
        self.assertEqual(args["query"], "قصة وعبرة")
        self.assertEqual(args["search_type"], "video")
        self.assertEqual(args["order"], "viewCount")
        self.assertEqual(args["published_after"], "2026-11-27T13:00:00Z")
        self.assertEqual(args["max_results"], 50)

    def test_default_fetcher_rejects_bad_max_results(self):
        with self.assertRaises(ValueError) as caught:
            default_fetcher("قصة", "2026-11-27T13:00:00Z", 0,
                            runner=self._runner("{}"))
        self.assertIn("بين 1 و50", str(caught.exception))

    def test_default_fetcher_raises_arabic_on_client_failure(self):
        with self.assertRaises(TrendRadarError) as caught:
            default_fetcher("قصة", "2026-11-27T13:00:00Z", 10,
                            runner=self._runner("", returncode=2))
        self.assertIn("فشل استدعاء بحث يوتيوب", str(caught.exception))

    def test_default_fetcher_raises_arabic_on_tool_error(self):
        envelope = json.dumps({
            "isError": True,
            "content": [{"type": "text", "text": "quota exceeded"}],
        })
        with self.assertRaises(TrendRadarError) as caught:
            default_fetcher("قصة", "2026-11-27T13:00:00Z", 10,
                            runner=self._runner(envelope))
        self.assertIn("بحث يوتيوب أعاد خطأً", str(caught.exception))

    def test_default_fetcher_skips_unparseable_items(self):
        payload = [{"videoId": "abc", "title": "قصة عبرة",
                    "channelTitle": "قناة"},
                   {"videoId": "bad", "channelTitle": "قناة بلا عنوان"}]
        videos = default_fetcher(
            "قصة", "2026-11-27T13:00:00Z", 50,
            runner=self._runner(self._envelope(payload)))
        self.assertEqual(len(videos), 1)


class ReportTest(unittest.TestCase):
    """التقرير العربي وJSON — مرشحون بالمشاهدات والتاريخ + التكلفة."""

    def _result(self):
        videos = [_video(number) for number in range(1, 4)]
        return run_radar(fetcher=_fake_fetcher(videos), seen_path=False)

    def test_format_report_lists_views_date_and_quota(self):
        report = format_report(self._result())
        self.assertIn("100 وحدة", report)
        self.assertIn("10,000", report)
        self.assertIn("المشاهدات:", report)
        self.assertIn("التاريخ: 2026-11-29T10:00:00Z", report)
        self.assertIn("أفكار قصص", report)
        self.assertIn("بلا كتابة قصة آلية وبلا نشر", report)
        self.assertIn(trend_scout.DISCLAIMER, report)

    def test_to_json_round_trips(self):
        result = self._result()
        parsed = json.loads(to_json(result))
        self.assertEqual(len(parsed["candidates"]), 3)
        self.assertEqual(parsed["quota"]["units_per_run"], 100)
        self.assertEqual(parsed["window_hours"], 48)

    def test_format_report_rejects_incomplete_result(self):
        with self.assertRaises(ValueError) as caught:
            format_report({"candidates": []})
        self.assertIn("ناقصة", str(caught.exception))


def _idea(**overrides):
    """فكرة وهمية كاملة الحقول بأوراكل (زاوية + جمهور)."""
    idea = {
        "title": "قصة التاجر الأمين الذي رد الأمانة",
        "channel": "قناة القصص",
        "pattern": "أخرى",
        "score": 50.0,
        "views": 10000,
        "likes": 100,
        "comments": 10,
        "duration": 50,
        "published_at": "2026-11-29T10:00:00Z",
        "video_id": "vid01",
        "url": "https://www.youtube.com/watch?v=vid01",
        "save_rate": 0.10,
        "share_rate": 0.10,
        "multiplier": 1.0,
        "reason": "حفظ 10.0%؛ مشاركة 10.0%؛ مضاعف القناة ×1.00",
        "moral_angle": "الأمانة ترد لصاحبها",
        "audience": "جمهور قصص العبر",
        "status": "مرشح",
    }
    idea.update(overrides)
    return idea


class PriorityTest(unittest.TestCase):
    """صيغة الأولوية 4.7 — حتمية، وأعلى أثر/أقل تكلفة يفوز."""

    def test_priority_is_deterministic(self):
        idea = _idea()
        self.assertEqual(priority_score(idea), priority_score(idea))
        self.assertEqual(priority_score(dict(idea)),
                         priority_score(idea))

    def test_higher_impact_beats_lower_impact(self):
        self.assertGreater(priority_score(_idea(score=90.0)),
                           priority_score(_idea(score=20.0)))

    def test_lower_cost_beats_higher_cost(self):
        self.assertGreater(priority_score(_idea(cost=1.0)),
                           priority_score(_idea(cost=9.0)))

    def test_critical_category_gets_1_5_multiplier(self):
        religious = _idea(pattern=trend_scout.PATTERN_RELIGIOUS)
        plain = _idea(pattern=trend_scout.PATTERN_OTHER)
        self.assertAlmostEqual(
            priority_score(religious),
            priority_score(plain) * 1.5, places=4)

    def test_known_holding_category_gets_0_3_multiplier(self):
        horror = _idea(pattern=trend_scout.PATTERN_HORROR)
        plain = _idea(pattern=trend_scout.PATTERN_OTHER)
        self.assertAlmostEqual(
            priority_score(horror),
            priority_score(plain) * 0.3, places=4)

    def test_priority_is_nan_safe_and_bounded(self):
        weird = _idea(score=float("nan"), multiplier=float("inf"),
                      save_rate=float("nan"))
        value = priority_score(weird)
        self.assertTrue(0.0 <= value <= 1.5)
        self.assertEqual(value, value)  # ليس NaN
        self.assertEqual(priority_score(_idea(score=0.0, views=None)),
                         0.0)

    def test_priority_rejects_non_dict(self):
        with self.assertRaises(ValueError):
            priority_score("ليست فكرة")


class OracleTest(unittest.TestCase):
    """أوراكل النجاح 4.7 — بلا معيار قابل للفحص تُرفض."""

    def test_no_title_has_no_oracle(self):
        self.assertFalse(has_success_oracle({}))
        self.assertFalse(has_success_oracle({"title": "  "}))

    def test_title_alone_has_no_oracle(self):
        self.assertFalse(has_success_oracle({"title": "قصة عبرة"}))

    def test_title_angle_audience_is_oracle(self):
        self.assertTrue(has_success_oracle(_idea()))
        self.assertTrue(has_success_oracle({
            "title": "قصة عبرة", "angle": "الصبر",
            "audience": "جمهور القصص"}))

    def test_explicit_oracle_field_counts(self):
        self.assertTrue(has_success_oracle({
            "title": "قصة عبرة",
            "success_oracle": "1000 مشاهدة في 48 ساعة"}))

    def test_measured_score_and_reason_is_oracle(self):
        self.assertTrue(has_success_oracle({
            "title": "قصة عبرة", "channel": "قناة",
            "score": 10.0, "reason": "حفظ 5%؛ مشاركة 2%"}))

    def test_filter_schedulable_splits_rejected(self):
        good = _idea()
        bad = {"title": "قصة بلا زاوية ولا جمهور"}
        schedulable, rejected = filter_schedulable([good, bad])
        self.assertEqual(schedulable, [good])
        self.assertEqual(rejected, [bad])


class ParkTest(unittest.TestCase):
    """إيقاف الفرضيات 4.7 — حالة صريحة + شرط إعادة فتح."""

    def test_park_sets_status_reason_and_reopen_condition(self):
        parked = park(_idea(), "بانتظار رد القناة",
                      "يُعاد فتحها عند وصول رد القناة")
        self.assertEqual(parked["status"], STATUS_PARKED)
        self.assertEqual(parked["park_reason"], "بانتظار رد القناة")
        self.assertEqual(parked["reopen_condition"],
                         "يُعاد فتحها عند وصول رد القناة")
        self.assertTrue(is_parked(parked))

    def test_park_needs_reason_and_reopen_condition(self):
        with self.assertRaises(ValueError):
            park(_idea(), "", "شرط")
        with self.assertRaises(ValueError):
            park(_idea(), "سبب", "   ")

    def test_park_does_not_mutate_original(self):
        idea = _idea()
        park(idea, "سبب", "شرط")
        self.assertEqual(idea["status"], "مرشح")
        self.assertNotIn("park_reason", idea)

    def test_parked_excluded_from_ranking_and_unpark_restores(self):
        parked = park(_idea(), "مؤجلة", "بعد اكتمال القوس الأول")
        self.assertEqual(rank_ideas([parked]), [])
        restored = unpark(parked)
        self.assertFalse(is_parked(restored))
        self.assertEqual(restored["status"], "مرشح")
        self.assertNotIn("park_reason", restored)
        self.assertEqual(len(rank_ideas([restored])), 1)

    def test_unpark_of_non_parked_is_noop_copy(self):
        idea = _idea()
        self.assertEqual(unpark(idea)["status"], "مرشح")

    def test_refute_is_the_only_kill_and_needs_evidence(self):
        killed = refute(_idea(), "العنوان منشور سابقًا بنفس القصة")
        self.assertEqual(killed["status"], STATUS_REFUTED)
        self.assertTrue(is_refuted(killed))
        self.assertEqual(rank_ideas([killed]), [])
        with self.assertRaises(ValueError):
            refute(_idea(), "")


class DuplicateRiskTest(unittest.TestCase):
    """خطر التكرار 4.8 — يُقاس قبل الجهد ويرجع مضاعفًا."""

    def test_no_known_means_multiplier_one(self):
        self.assertEqual(duplicate_risk(_idea(), []), 1.0)
        self.assertEqual(duplicate_risk(_idea(), None), 1.0)

    def test_exact_duplicate_title_is_zero_multiplier(self):
        idea = _idea()
        twin = dict(idea, video_id="vid02",
                    url="https://www.youtube.com/watch?v=vid02")
        self.assertEqual(duplicate_risk(idea, [twin]), 0.0)

    def test_unrelated_title_is_full_multiplier(self):
        idea = _idea()
        other = _idea(title="قصة الصياد الذي صاد سمكة ذهبية",
                      video_id="vid99")
        self.assertEqual(duplicate_risk(idea, [other]), 1.0)

    def test_partial_overlap_is_between_zero_and_one(self):
        idea = _idea()
        other = _idea(title="قصة التاجر الأمين الذي رد الدين",
                      video_id="vid99")
        value = duplicate_risk(idea, [other])
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1.0)

    def test_duplicate_lowers_effective_priority_in_ranking(self):
        idea = _idea()
        twin = _idea(video_id="vid02",
                     url="https://www.youtube.com/watch?v=vid02")
        ranked = rank_ideas([idea], known=[twin])
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0]["duplicate_multiplier"], 0.0)
        self.assertEqual(ranked[0]["effective_priority"], 0.0)
        self.assertLess(ranked[0]["effective_priority"],
                        ranked[0]["priority"])

    def test_duplicate_risk_rejects_non_dict(self):
        with self.assertRaises(ValueError):
            duplicate_risk("ليست فكرة", [])


class CoverageTest(unittest.TestCase):
    """فجوة التغطية 4.8 — طريقة واحدة = فجوة لا فحص مكتمل."""

    def test_single_method_is_coverage_gap(self):
        status = assess_coverage(_idea())
        self.assertTrue(status["coverage_gap"])
        self.assertEqual(status["methods"], ["scout"])
        self.assertTrue(coverage_gap(_idea()))
        self.assertIn("فجوة", status["coverage_gap_reason"])

    def test_two_methods_is_complete_coverage(self):
        idea = _idea(coverage_methods=["scout", "visual"])
        status = assess_coverage(idea)
        self.assertFalse(status["coverage_gap"])
        self.assertFalse(coverage_gap(idea))
        self.assertIsNone(status["coverage_gap_reason"])

    def test_no_method_is_gap(self):
        self.assertTrue(coverage_gap({"title": "قصة بلا فحص"}))


class RadarIntegrationTest(unittest.TestCase):
    """تكامل الرادار: الأولوية والتكرار والفجوة في run_radar."""

    def test_candidates_carry_priority_duplicate_and_gap(self):
        videos = [_video(number) for number in range(1, 4)]
        result = run_radar(fetcher=_fake_fetcher(videos),
                           seen_path=False)
        for entry in result["candidates"]:
            self.assertIn("priority", entry)
            self.assertIn("duplicate_multiplier", entry)
            self.assertIn("coverage_gap", entry)
            self.assertTrue(0.0 <= entry["priority"] <= 1.5)
            self.assertTrue(
                0.0 <= entry["duplicate_multiplier"] <= 1.0)
            # المقيّم الآلي وحده = فجوة تغطية لا فحص مكتمل.
            self.assertTrue(entry["coverage_gap"])
            self.assertEqual(entry["coverage_methods"], ["scout"])
            self.assertTrue(entry["has_oracle"])

    def test_ideas_ranked_by_effective_priority(self):
        videos = [_video(number) for number in range(1, 4)]
        result = run_radar(fetcher=_fake_fetcher(videos),
                           seen_path=False)
        self.assertEqual(result["rejected_without_oracle"], 0)
        for entry in result["ideas"]:
            self.assertIn("effective_priority", entry)
            self.assertAlmostEqual(
                entry["effective_priority"],
                round(entry["priority"]
                      * entry["duplicate_multiplier"], 4))

    def test_format_report_shows_priority(self):
        videos = [_video(number) for number in range(1, 4)]
        report = format_report(run_radar(
            fetcher=_fake_fetcher(videos), seen_path=False))
        self.assertIn("الأولوية:", report)
        self.assertIn("فجوة تغطية:", report)


if __name__ == "__main__":
    unittest.main()
