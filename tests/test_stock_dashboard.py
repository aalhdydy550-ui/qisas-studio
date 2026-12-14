#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات لوحة مخزون المحتوى — جولة Ibrahim ‏v0.1.67 (T3).

بيانات وهمية فقط في مجلدات مؤقتة — بلا قراءة أي ملف
خارج شجرة المستودع وبلا شبكة. تغطي: عدّ الفصول الجاهزة،
حساب تاريخ النفاد، التنبيه دون 7 أيام، دفتر التغطية
(أصل بلا حالة = خطأ)، إبراز التغييرات فقط مقابل لقطة
سابقة، وHTML مولَّد سليم البنية.
"""
import json
import os
import sys
import tempfile
import unittest
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import llm_state
from lib.stock_dashboard import (
    StockDashboardError,
    build_dashboard,
    compute_exhaustion,
    count_ready_chapters,
    diff_snapshots,
    is_low_stock,
    load_previous_snapshot,
    parse_published_tracker,
    render_html,
    scan_blogger,
    scan_model_usage,
    scan_novel,
    scan_provider_health,
    scan_reels,
    scan_story_queue_text,
    validate_coverage,
    write_dashboard,
)

TODAY = "2026-11-29"


class _TagCounter(HTMLParser):
    """عدّاد وسوم بسيط: يرفع عند وسم غير مغلق أو متداخل خطأ."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in ("meta", "br", "hr", "img", "link", "input"):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack:
            self.errors.append("وسم إغلاق بلا فتح: %s" % tag)
        elif self.stack[-1] != tag:
            self.errors.append(
                "تداخل وسوم: أُغلق %s بينما المفتوح %s"
                % (tag, self.stack[-1]))
        else:
            self.stack.pop()


def _check_html_well_formed(text):
    parser = _TagCounter()
    parser.feed(text)
    parser.close()
    return parser.errors + (["وسوم بلا إغلاق: %s" % parser.stack]
                            if parser.stack else [])


def _make_novel(root, chapters, published_rows, title="رواية الاختبار"):
    """مجلد رواية وهمي: فصول + متتبع نشر."""
    novel_dir = os.path.join(root, "novel-test")
    chapters_dir = os.path.join(novel_dir, "chapters")
    os.makedirs(chapters_dir)
    for number in chapters:
        with open(os.path.join(chapters_dir, "chapter-%02d.md" % number),
                  "w", encoding="utf-8") as fh:
            fh.write("# الفصل %d\n\nنص الفصل.\n" % number)
    with open(os.path.join(novel_dir, "published-tracker.md"),
              "w", encoding="utf-8") as fh:
        fh.write("# تتبّع نشر «%s»\n\n" % title)
        fh.write("| الفصل | الرابط | الحالة |\n|---|---|---|\n")
        for number, url, status in published_rows:
            fh.write("| الفصل %d | %s | %s |\n"
                     % (number, url, status))
    return novel_dir


class TestCountChapters(unittest.TestCase):
    def test_counts_chapter_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = _make_novel(tmp, [1, 2, 3, 5], [])
            # ملفات ليست فصولًا: لا تُعدّ.
            with open(os.path.join(novel_dir, "chapters",
                                   "notes.md"),
                      "w", encoding="utf-8") as fh:
                fh.write("ملاحظات\n")
            with open(os.path.join(novel_dir, "chapters",
                                   "chapter-draft.md"),
                      "w", encoding="utf-8") as fh:
                fh.write("مسودة\n")
            self.assertEqual(count_ready_chapters(novel_dir),
                             [1, 2, 3, 5])

    def test_counts_chapters_in_root_without_subdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = os.path.join(tmp, "novel-x")
            os.makedirs(novel_dir)
            with open(os.path.join(novel_dir, "chapter-01.md"),
                      "w", encoding="utf-8") as fh:
                fh.write("فصل\n")
            self.assertEqual(count_ready_chapters(novel_dir), [1])

    def test_missing_dir_raises_arabic_error(self):
        with self.assertRaises(StockDashboardError) as ctx:
            count_ready_chapters("/no/such/novel-dir-xyz")
        self.assertIn("تعذّر", str(ctx.exception))


class TestPublishedTracker(unittest.TestCase):
    def test_published_and_pending_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = _make_novel(tmp, [1, 2, 3], [
                (1, "https://example.com/p1", "منشور"),
                (2, "—", "بانتظار النشر"),
            ])
            tracker = os.path.join(novel_dir, "published-tracker.md")
            result = parse_published_tracker(tracker)
            self.assertEqual(result[1]["url"],
                             "https://example.com/p1")
            self.assertNotIn(2, result)
            self.assertNotIn(3, result)

    def test_missing_tracker_is_empty(self):
        self.assertEqual(parse_published_tracker("/no/such.md"), {})


class TestExhaustion(unittest.TestCase):
    def test_nine_remaining_end_on_eighth_day(self):
        # 9 فصول متبقية من 29 نوفمبر: آخرها 7 ديسمبر.
        exhaustion, coverage = compute_exhaustion(9, 1, TODAY)
        self.assertEqual(coverage, 9)
        self.assertEqual(exhaustion, "2026-12-07")

    def test_zero_remaining_is_exhausted_today(self):
        exhaustion, coverage = compute_exhaustion(0, 1, TODAY)
        self.assertEqual(coverage, 0)
        self.assertEqual(exhaustion, TODAY)

    def test_no_rate_means_no_exhaustion(self):
        self.assertEqual(compute_exhaustion(5, None, TODAY),
                         (None, None))

    def test_two_per_day_rounds_up(self):
        _exhaustion, coverage = compute_exhaustion(5, 2, TODAY)
        self.assertEqual(coverage, 3)


class TestLowStockAlert(unittest.TestCase):
    def test_below_seven_alerts(self):
        self.assertTrue(is_low_stock(6))
        self.assertTrue(is_low_stock(0))

    def test_seven_exactly_does_not_alert(self):
        self.assertFalse(is_low_stock(7))
        self.assertFalse(is_low_stock(30))

    def test_no_coverage_means_no_alert(self):
        self.assertFalse(is_low_stock(None))


class TestScanNovel(unittest.TestCase):
    def test_ready_published_remaining_and_alert(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = _make_novel(tmp, [1, 2, 3, 4, 5, 6, 7, 8], [
                (1, "https://example.com/p1", "منشور"),
                (2, "https://example.com/p2", "منشور"),
                (3, "https://example.com/p3", "منشور"),
            ])
            entry, assets = scan_novel(novel_dir, TODAY)
            self.assertEqual(entry["name"], "رواية الاختبار")
            self.assertEqual(entry["ready"], 8)
            self.assertEqual(entry["published"], 3)
            self.assertEqual(entry["remaining"], 5)
            self.assertEqual(entry["coverage_days"], 5)
            self.assertEqual(entry["exhaustion_date"], "2026-12-03")
            self.assertTrue(entry["alert"])
            self.assertIn("5 أيام", entry["alert_message"])
            self.assertEqual(len(assets), 8)
            published = [a for a in assets
                         if a["status"] == "published"]
            self.assertEqual(len(published), 3)
            self.assertEqual(published[0]["published_where"],
                             "https://example.com/p1")
            ready = [a for a in assets if a["status"] == "ready"]
            self.assertEqual(len(ready), 5)
            self.assertTrue(all(a["published_where"] is None
                                for a in ready))

    def test_healthy_novel_has_no_alert(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = _make_novel(tmp, list(range(1, 13)), [
                (1, "https://example.com/p1", "منشور"),
            ])
            entry, _assets = scan_novel(novel_dir, TODAY)
            self.assertEqual(entry["remaining"], 11)
            self.assertEqual(entry["exhaustion_date"], "2026-12-09")
            self.assertFalse(entry["alert"])
            self.assertIsNone(entry["alert_message"])


class TestScanReels(unittest.TestCase):
    def test_counts_final_mp4_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            sub = os.path.join(tmp, "riddle1")
            os.makedirs(sub)
            for name in ("riddle1-final.mp4", "riddle1-raw.mp4",
                         "riddle1.mp4", "notes.txt"):
                with open(os.path.join(sub, name), "w") as fh:
                    fh.write("x")
            with open(os.path.join(tmp, "top-final.mp4"), "w") as fh:
                fh.write("x")
            entry, assets = scan_reels(tmp)
            self.assertEqual(entry["ready"], 2)
            self.assertEqual(entry["published"], 0)
            self.assertIsNone(entry["exhaustion_date"])
            self.assertIsNone(entry["coverage_days"])
            self.assertFalse(entry["alert"])
            self.assertEqual(
                sorted(a["id"] for a in assets),
                ["riddle1/riddle1-final.mp4", "top-final.mp4"])

    def test_missing_dir_is_zero_stock(self):
        entry, assets = scan_reels("/no/such/videos-xyz")
        self.assertEqual(entry["ready"], 0)
        self.assertEqual(assets, [])


class TestScanBlogger(unittest.TestCase):
    def test_base_posts_only_v2_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("post-01.md", "post-02.md",
                         "post-02-v2.md", "post-03.md",
                         "page-about.md", "MANIFEST.md"):
                with open(os.path.join(tmp, name), "w",
                          encoding="utf-8") as fh:
                    fh.write("نص\n")
            entry, assets = scan_blogger(tmp, TODAY)
            self.assertEqual(entry["ready"], 3)
            self.assertEqual(entry["remaining"], 3)
            self.assertEqual(entry["coverage_days"], 3)
            self.assertEqual(entry["exhaustion_date"], "2026-12-01")
            self.assertTrue(entry["alert"])
            self.assertEqual(
                sorted(a["id"] for a in assets),
                ["post-01", "post-02", "post-03"])

    def test_published_json_marks_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("post-01.md", "post-02.md"):
                with open(os.path.join(tmp, name), "w",
                          encoding="utf-8") as fh:
                    fh.write("نص\n")
            with open(os.path.join(tmp, "published.json"), "w",
                      encoding="utf-8") as fh:
                json.dump([1], fh)
            entry, assets = scan_blogger(tmp, TODAY)
            self.assertEqual(entry["published"], 1)
            self.assertEqual(entry["remaining"], 1)
            by_id = {a["id"]: a for a in assets}
            self.assertEqual(by_id["post-01"]["status"], "published")
            self.assertIsNotNone(
                by_id["post-01"]["published_where"])
            self.assertEqual(by_id["post-02"]["status"], "ready")


class TestScanStoryQueue(unittest.TestCase):
    def test_waiting_entries_via_queue_lib(self):
        text = ("# طابور قصص\n\n## في الانتظار\n\n"
                "1. **قصة أولى** — منشور واحد\n"
                "2. **قصة ثانية** — منشور واحد\n")
        entry, assets, issues = scan_story_queue_text(text)
        self.assertEqual(entry["ready"], 2)
        self.assertEqual(entry["remaining"], 2)
        self.assertIsNone(entry["coverage_days"])
        self.assertFalse(entry["alert"])
        self.assertEqual(len(assets), 2)
        self.assertEqual(issues, [])

    def test_fully_published_story_counts_published(self):
        text = ("# طابور قصص\n\n## في الانتظار\n\n"
                "1. **قصة أولى** — منشور واحد\n")
        statuses = {1: {"facebook": "published",
                        "youtube": "published",
                        "tiktok": "published",
                        "instagram": "published"}}
        entry, assets, _issues = scan_story_queue_text(text, statuses)
        self.assertEqual(entry["published"], 1)
        self.assertEqual(entry["remaining"], 0)
        self.assertEqual(assets[0]["status"], "published")


class TestCoverageLedger(unittest.TestCase):
    def test_asset_without_status_is_error(self):
        with self.assertRaises(StockDashboardError) as ctx:
            validate_coverage([{"id": "chapter-01",
                                "stock": "رواية",
                                "kind": "novel",
                                "published_where": None,
                                "title": "الفصل 1"}])
        self.assertIn("بلا حالة", str(ctx.exception))

    def test_asset_with_bad_status_is_error(self):
        with self.assertRaises(StockDashboardError):
            validate_coverage([{"id": "x", "stock": "s",
                                "kind": "novel", "status": "soon",
                                "published_where": None,
                                "title": None}])

    def test_published_without_where_is_error(self):
        with self.assertRaises(StockDashboardError) as ctx:
            validate_coverage([{"id": "chapter-01",
                                "stock": "رواية",
                                "kind": "novel",
                                "status": "published",
                                "published_where": None,
                                "title": "الفصل 1"}])
        self.assertIn("بلا مكان نشر", str(ctx.exception))

    def test_valid_ledger_passes(self):
        count = validate_coverage([
            {"id": "chapter-01", "stock": "رواية", "kind": "novel",
             "status": "published",
             "published_where": "https://example.com/p1",
             "title": "الفصل 1"},
            {"id": "chapter-02", "stock": "رواية", "kind": "novel",
             "status": "ready", "published_where": None,
             "title": "الفصل 2"},
        ])
        self.assertEqual(count, 2)


class TestDiffSnapshots(unittest.TestCase):
    def _dashboard(self, stocks):
        return {"stocks": stocks}

    def test_only_changed_fields_appear(self):
        previous = self._dashboard([
            {"name": "رواية أ", "ready": 8, "published": 3,
             "remaining": 5, "coverage_days": 5,
             "exhaustion_date": "2026-12-03", "alert": True},
            {"name": "مقالات بلوجر", "ready": 24, "published": 0,
             "remaining": 24, "coverage_days": 24,
             "exhaustion_date": "2026-12-22", "alert": False},
        ])
        current = self._dashboard([
            {"name": "رواية أ", "ready": 8, "published": 4,
             "remaining": 4, "coverage_days": 4,
             "exhaustion_date": "2026-12-02", "alert": True},
            {"name": "مقالات بلوجر", "ready": 24, "published": 0,
             "remaining": 24, "coverage_days": 24,
             "exhaustion_date": "2026-12-22", "alert": False},
        ])
        changes = diff_snapshots(current, previous)
        fields = {(c["stock"], c["field"]) for c in changes}
        self.assertEqual(fields, {
            ("رواية أ", "published"),
            ("رواية أ", "remaining"),
            ("رواية أ", "coverage_days"),
            ("رواية أ", "exhaustion_date"),
        })
        changed = [c for c in changes if c["field"] == "published"]
        self.assertEqual(changed[0]["previous"], 3)
        self.assertEqual(changed[0]["current"], 4)

    def test_no_previous_marks_all_added(self):
        current = self._dashboard([
            {"name": "رواية أ", "ready": 1, "published": 0,
             "remaining": 1, "coverage_days": 1,
             "exhaustion_date": TODAY, "alert": True},
        ])
        changes = diff_snapshots(current, None)
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["field"], "added")

    def test_identical_snapshots_have_no_changes(self):
        snapshot = self._dashboard([
            {"name": "رواية أ", "ready": 8, "published": 3,
             "remaining": 5, "coverage_days": 5,
             "exhaustion_date": "2026-12-03", "alert": True},
        ])
        self.assertEqual(diff_snapshots(snapshot, snapshot), [])

    def test_removed_stock_reported(self):
        previous = self._dashboard([
            {"name": "رواية أ", "ready": 1, "published": 0,
             "remaining": 1, "coverage_days": 1,
             "exhaustion_date": TODAY, "alert": True},
        ])
        changes = diff_snapshots(self._dashboard([]), previous)
        self.assertEqual(
            [(c["stock"], c["field"]) for c in changes],
            [("رواية أ", "removed")])


class TestBuildDashboard(unittest.TestCase):
    def test_full_dashboard_schema_and_alerts(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = _make_novel(tmp, [1, 2, 3, 4, 5], [
                (1, "https://example.com/p1", "منشور"),
            ])
            videos_dir = os.path.join(tmp, "videos")
            os.makedirs(videos_dir)
            with open(os.path.join(videos_dir, "r1-final.mp4"),
                      "w") as fh:
                fh.write("x")
            blog_dir = os.path.join(tmp, "blogger")
            os.makedirs(blog_dir)
            with open(os.path.join(blog_dir, "post-01.md"), "w",
                      encoding="utf-8") as fh:
                fh.write("مقال\n")
            dashboard = build_dashboard(
                {"novels": [novel_dir], "videos_dir": videos_dir,
                 "blogger_dir": blog_dir,
                 "queue_text": "# طابور قصص\n\n## في الانتظار\n\n"
                               "1. **قصة** — منشور واحد\n"},
                today=TODAY)
            self.assertEqual(dashboard["schema_version"], 2)
            self.assertEqual(dashboard["date"], TODAY)
            stock_fields = {"name", "kind", "ready", "published",
                            "remaining", "exhaustion_date",
                            "coverage_days", "alert", "alert_message",
                            "rate_per_day"}
            for stock in dashboard["stocks"]:
                self.assertTrue(stock_fields <= set(stock))
            by_kind = {s["kind"]: s for s in dashboard["stocks"]}
            self.assertEqual(by_kind["novel"]["remaining"], 4)
            self.assertEqual(by_kind["articles"]["remaining"], 1)
            self.assertEqual(by_kind["reels"]["ready"], 1)
            self.assertEqual(by_kind["stories"]["ready"], 1)
            # التنبيهات: الرواية (4 أيام) والمقالات (يوم واحد).
            alert_names = {a["stock"] for a in dashboard["alerts"]}
            self.assertEqual(alert_names,
                             {"رواية الاختبار", "مقالات بلوجر"})
            # دفتر التغطية: 5 فصول + ريل + مقال + قصة = 8 أصول.
            self.assertEqual(len(dashboard["coverage"]), 8)
            for asset in dashboard["coverage"]:
                self.assertIn(asset["status"],
                              ("ready", "published"))
            # بلا سابقة: كل مخزون «جديد».
            self.assertEqual(len(dashboard["changes"]), 4)
            self.assertTrue(all(c["field"] == "added"
                                for c in dashboard["changes"]))

    def test_empty_sources_build_clean_dashboard(self):
        dashboard = build_dashboard({}, today=TODAY)
        self.assertEqual(dashboard["stocks"], [])
        self.assertEqual(dashboard["alerts"], [])
        self.assertEqual(dashboard["coverage"], [])
        self.assertEqual(dashboard["changes"], [])

    def test_novels_root_skips_dirs_without_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            _make_novel(tmp, [1, 2], [])
            # مجلد novel-* بلا فصول (مسح مثلًا): لا يدخل اللوحة.
            empty_dir = os.path.join(tmp, "novel-survey")
            os.makedirs(empty_dir)
            with open(os.path.join(empty_dir, "REPORT.md"), "w",
                      encoding="utf-8") as fh:
                fh.write("مسح\n")
            dashboard = build_dashboard({"novels_root": tmp},
                                        today=TODAY)
            names = [s["name"] for s in dashboard["stocks"]]
            self.assertEqual(names, ["رواية الاختبار"])
            # الرواية الوهمية فصلان فقط فتنبيهها صحيح؛ والمهم
            # أن مجلد المسح بلا فصول لم يدخل اللوحة أصلًا.
            self.assertEqual(
                [a["stock"] for a in dashboard["alerts"]],
                ["رواية الاختبار"])


class TestHtmlAndWrite(unittest.TestCase):
    def _dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            novel_dir = _make_novel(tmp, [1, 2, 3, 4, 5], [
                (1, "https://example.com/p1", "منشور"),
            ])
            return build_dashboard({"novels": [novel_dir]},
                                   today=TODAY)

    def test_html_well_formed_and_contains_stock(self):
        dashboard = self._dashboard()
        text = render_html(dashboard)
        self.assertEqual(_check_html_well_formed(text), [])
        self.assertIn("<!DOCTYPE html>", text)
        self.assertIn('dir="rtl"', text)
        self.assertIn("رواية الاختبار", text)
        self.assertIn("2026-12-02", text)  # تاريخ النفاد (4 متبقية)
        self.assertIn("تنبيه", text)
        self.assertIn("الفصل 1", text)

    def test_html_escapes_injected_text(self):
        dashboard = self._dashboard()
        dashboard["stocks"][0]["name"] = "<script>alert(1)</script>"
        text = render_html(dashboard)
        self.assertNotIn("<script>alert(1)</script>", text)
        self.assertIn("&lt;script&gt;", text)

    def test_write_and_load_previous_snapshot(self):
        dashboard = self._dashboard()
        with tempfile.TemporaryDirectory() as runs:
            json_path, html_path = write_dashboard(dashboard, runs)
            self.assertTrue(os.path.isfile(json_path))
            self.assertTrue(os.path.isfile(html_path))
            self.assertTrue(json_path.endswith(".json"))
            with open(json_path, encoding="utf-8") as fh:
                saved = json.load(fh)
            self.assertEqual(saved["schema_version"], 2)
            self.assertEqual(saved["stocks"][0]["name"],
                             "رواية الاختبار")
            previous = load_previous_snapshot(
                runs, exclude=json_path)
            self.assertIsNone(previous)  # بلا لقطة أقدم
            previous = load_previous_snapshot(runs)
            self.assertEqual(previous["date"], TODAY)
            # اللقطة التالية تبرز التغييرات فقط مقابلها.
            second = build_dashboard(
                {"novels": []}, today=TODAY, previous=previous)
            self.assertEqual(
                [(c["stock"], c["field"]) for c in second["changes"]],
                [("رواية الاختبار", "removed")])

    def test_load_previous_ignores_corrupt_files(self):
        with tempfile.TemporaryDirectory() as runs:
            bad = os.path.join(runs, "stock-dashboard-20260101.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("{not json")
            self.assertIsNone(load_previous_snapshot(runs))


NOW = 1795000000  # طابع ثابت للاختبارات (حتمية النوافذ)
_USAGE_FIELDS = {"provider", "model", "calls_today",
                 "successes_today", "failures_today",
                 "tokens_estimated_today", "remaining",
                 "daily_limit", "reset_at", "cooling_down"}
_HEALTH_FIELDS = {"provider", "model", "driver", "available",
                  "reason", "detail", "latency_ms"}


def _usage_row(provider, model, calls=0, successes=0, failures=0,
               tokens=None, remaining=None, daily_limit=None,
               reset_at="~10:00 بتوقيت القاهرة",
               cooling_down=False):
    """سطر ملخص استخدام محقون (tokens ‏None = بلا رموز)."""
    row = {"provider": provider, "model": model,
           "calls_today": calls, "successes_today": successes,
           "failures_today": failures, "remaining": remaining,
           "daily_limit": daily_limit, "reset_at": reset_at,
           "cooling_down": cooling_down}
    if tokens is not None:
        row["tokens_estimated_today"] = tokens
    return row


class TestScanModelUsage(unittest.TestCase):
    def test_injected_usage_passes_tokens_through(self):
        usage = {
            "gemini": _usage_row("gemini",
                                 "gemini-3-flash-preview",
                                 calls=3, successes=2, failures=1,
                                 tokens=1200, remaining=17,
                                 daily_limit=20),
            "nemotron": _usage_row(
                "nemotron", "nvidia/nemotron-3-ultra-550b-a55b:free",
                calls=1, tokens=400, remaining=49, daily_limit=50,
                reset_at="~02:00 بتوقيت القاهرة"),
        }
        rows = scan_model_usage(usage=usage, now=NOW)
        self.assertEqual([r["provider"] for r in rows],
                         ["gemini", "nemotron"])
        for row in rows:
            self.assertTrue(_USAGE_FIELDS <= set(row))
        gemini = rows[0]
        self.assertEqual(gemini["calls_today"], 3)
        self.assertEqual(gemini["successes_today"], 2)
        self.assertEqual(gemini["failures_today"], 1)
        self.assertEqual(gemini["tokens_estimated_today"], 1200)
        self.assertEqual(gemini["remaining"], 17)
        self.assertEqual(gemini["daily_limit"], 20)
        self.assertFalse(gemini["cooling_down"])

    def test_tokens_come_from_provider_status_when_missing(self):
        state = llm_state.default_state()
        llm_state.record_attempt(
            state, "gemini-3-flash-preview", True, now=NOW,
            model="gemini-3-flash-preview", tokens=400)
        usage = {"gemini": _usage_row(
            "gemini", "gemini-3-flash-preview", calls=1)}
        rows = scan_model_usage(state, usage=usage, now=NOW)
        self.assertEqual(rows[0]["tokens_estimated_today"], 400)
        # الرموز موسومة تقديرية باسم الحقل نفسه.
        self.assertIn("estimated", "tokens_estimated_today")

    def test_missing_optional_fields_fall_back_to_budgets(self):
        # بلا نموذج وبلا متبقٍ وبلا حدّ: من جدول الميزانيات.
        usage = {"gemini-lite": {"calls_today": 5}}
        rows = scan_model_usage(usage=usage, now=NOW)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["model"], "gemini-3.1-flash-lite")
        self.assertEqual(row["daily_limit"], 500)
        self.assertEqual(row["remaining"], 495)
        self.assertEqual(row["successes_today"], 0)
        self.assertEqual(row["failures_today"], 0)
        self.assertFalse(row["cooling_down"])

    def test_order_follows_budgets_not_insertion(self):
        usage = {
            "gemini-lite": _usage_row("gemini-lite",
                                      "gemini-3.1-flash-lite"),
            "gemini": _usage_row("gemini",
                                 "gemini-3-flash-preview"),
        }
        rows = scan_model_usage(usage=usage, now=NOW)
        self.assertEqual([r["provider"] for r in rows],
                         ["gemini", "gemini-lite"])

    def test_default_path_reads_live_summary(self):
        # المسار الافتراضي: usage_summary + provider_status
        # على الحالة المحفوظة (قراءة فقط) — بنية فقط.
        rows = scan_model_usage(now=NOW)
        self.assertEqual([r["provider"] for r in rows],
                         ["gemini", "nemotron", "gemini-lite"])
        for row in rows:
            self.assertTrue(_USAGE_FIELDS <= set(row))
            self.assertIsInstance(row["calls_today"], int)

    def test_non_dict_usage_raises(self):
        with self.assertRaises(StockDashboardError):
            scan_model_usage(usage=["not", "a", "dict"])


class TestScanProviderHealth(unittest.TestCase):
    def _report(self):
        return {
            "gemini": {"available": True,
                       "detail": "مساعد Gemini موجود"},
            "openrouter-free": {"available": False,
                                "reason": "missing_cli",
                                "detail": "أمر omniroute غير موجود"},
            "gemini-flash-lite": {"available": True,
                                  "detail": "مساعد Gemini موجود"},
        }

    def test_injected_report_and_latencies(self):
        cards = scan_provider_health(
            health_report=self._report(),
            latencies={"gemini": 12.34, "openrouter-free": 5.0,
                       "gemini-flash-lite": 0.5})
        self.assertEqual([c["provider"] for c in cards],
                         ["gemini", "nemotron", "gemini-lite"])
        for card in cards:
            self.assertTrue(_HEALTH_FIELDS <= set(card))
        self.assertEqual(cards[0]["driver"], "gemini")
        self.assertEqual(cards[0]["model"],
                         "gemini-3-flash-preview")
        self.assertTrue(cards[0]["available"])
        self.assertIsNone(cards[0]["reason"])
        self.assertEqual(cards[0]["latency_ms"], 12.34)
        self.assertFalse(cards[1]["available"])
        self.assertEqual(cards[1]["reason"], "missing_cli")
        self.assertEqual(cards[1]["detail"],
                         "أمر omniroute غير موجود")
        self.assertEqual(cards[1]["latency_ms"], 5.0)

    def test_injected_without_latencies_is_none(self):
        cards = scan_provider_health(health_report=self._report())
        self.assertTrue(all(c["latency_ms"] is None
                            for c in cards))

    def test_latencies_keyed_by_provider_also_work(self):
        cards = scan_provider_health(
            health_report=self._report(),
            latencies={"nemotron": 7.25})
        self.assertEqual(cards[1]["latency_ms"], 7.25)
        self.assertIsNone(cards[0]["latency_ms"])

    def test_missing_driver_becomes_unavailable_card(self):
        cards = scan_provider_health(
            health_report={"gemini": {"available": True}})
        self.assertEqual(len(cards), 3)
        nemotron = cards[1]
        self.assertFalse(nemotron["available"])
        self.assertIsNone(nemotron["reason"])
        self.assertIsNone(nemotron["detail"])
        self.assertIsNone(nemotron["latency_ms"])

    def test_report_keyed_by_provider_falls_back(self):
        cards = scan_provider_health(
            health_report={"nemotron": {"available": False,
                                     "reason": "missing_cli",
                                     "detail": "بلا محرك"}})
        self.assertFalse(cards[1]["available"])
        self.assertEqual(cards[1]["reason"], "missing_cli")

    def test_default_path_measures_light_health(self):
        # المسار الافتراضي: driver_health_all + زمن health()
        # الخفيف لكل محرك — بنية وأزمنة فقط (بلا شبكة ثقيلة).
        cards = scan_provider_health()
        self.assertEqual([c["provider"] for c in cards],
                         ["gemini", "nemotron", "gemini-lite"])
        for card in cards:
            self.assertTrue(_HEALTH_FIELDS <= set(card))
            self.assertIsInstance(card["available"], bool)
            self.assertIsInstance(card["latency_ms"], float)
            self.assertGreaterEqual(card["latency_ms"], 0.0)
        drivers = {c["provider"]: c["driver"] for c in cards}
        self.assertEqual(drivers, {"gemini": "gemini",
                                   "nemotron": "openrouter-free",
                                   "gemini-lite":
                                       "gemini-flash-lite"})


class TestDashboardProviders(unittest.TestCase):
    def _providers(self):
        usage = scan_model_usage(
            usage={"gemini": _usage_row(
                "gemini", "gemini-3-flash-preview", calls=3,
                tokens=1200, remaining=17, daily_limit=20)},
            now=NOW)
        health = scan_provider_health(
            health_report={"gemini": {"available": True,
                                      "detail": "مساعد موجود"}},
            latencies={"gemini": 12.3})
        return {"usage": usage, "health": health}

    def test_dict_providers_adds_key_and_schema_v2(self):
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=self._providers())
        self.assertEqual(dashboard["schema_version"], 2)
        self.assertEqual(set(dashboard["providers"]),
                         {"usage", "health"})
        self.assertEqual(
            dashboard["providers"]["usage"][0]["provider"],
            "gemini")
        self.assertEqual(
            dashboard["providers"]["health"][0]["provider"],
            "gemini")
        self.assertTrue(any("تقديرية" in n
                            for n in dashboard["notes"]))

    def test_bare_health_list_normalizes(self):
        health = scan_provider_health(
            health_report={"gemini": {"available": True}},
            latencies={"gemini": 1.5})
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=health)
        self.assertEqual(dashboard["providers"]["health"], health)
        self.assertEqual(dashboard["providers"]["usage"], [])

    def test_bare_usage_list_normalizes(self):
        usage = scan_model_usage(
            usage={"nemotron": _usage_row(
                "nemotron", "nvidia/nemotron-3-ultra-550b-a55b:free",
                calls=2, tokens=800)},
            now=NOW)
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=usage)
        self.assertEqual(dashboard["providers"]["usage"], usage)
        self.assertEqual(dashboard["providers"]["health"], [])

    def test_no_providers_means_no_key(self):
        dashboard = build_dashboard({}, today=TODAY)
        self.assertNotIn("providers", dashboard)
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=None)
        self.assertNotIn("providers", dashboard)

    def test_invalid_providers_type_raises(self):
        with self.assertRaises(StockDashboardError):
            build_dashboard({}, today=TODAY, providers="gemini")

    def test_html_providers_table_merges_usage_and_health(self):
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=self._providers())
        text = render_html(dashboard)
        self.assertEqual(_check_html_well_formed(text), [])
        self.assertIn("المزودون", text)
        self.assertIn("gemini-3-flash-preview", text)
        self.assertIn("12.3", text)  # زمن الاستجابة المقاس
        self.assertIn("1200", text)  # الرموز التقديرية
        self.assertIn("17", text)  # المتبقي
        self.assertIn("نعم", text)  # متاح؟

    def test_html_without_providers_shows_line(self):
        dashboard = build_dashboard({}, today=TODAY)
        text = render_html(dashboard)
        self.assertIn("بلا بيانات مزودين", text)
        self.assertNotIn("gemini-3-flash-preview", text)

    def test_html_health_only_shows_dashes_for_usage(self):
        health = scan_provider_health(
            health_report={"gemini": {"available": False,
                                      "reason": "missing_cli",
                                      "detail": "بلا محرك"}})
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=health)
        text = render_html(dashboard)
        self.assertIn("لا", text)  # متاح؟ = لا
        self.assertIn("—", text)  # مكالمات/رموز/متبقٍ بلا استخدام

    def test_html_escapes_provider_text(self):
        providers = {
            "usage": [{"provider": "<b>x</b>",
                       "model": "<script>alert(1)</script>",
                       "calls_today": 1, "successes_today": 1,
                       "failures_today": 0,
                       "tokens_estimated_today": 10,
                       "remaining": 19, "daily_limit": 20,
                       "reset_at": "~10:00",
                       "cooling_down": False}],
            "health": []}
        text = render_html(build_dashboard(
            {}, today=TODAY, providers=providers))
        self.assertNotIn("<script>alert(1)</script>", text)
        self.assertNotIn("<b>x</b>", text)
        self.assertIn("&lt;script&gt;", text)

    def test_write_load_round_trip_keeps_providers_v2(self):
        dashboard = build_dashboard({}, today=TODAY,
                                    providers=self._providers())
        with tempfile.TemporaryDirectory() as runs:
            json_path, _html = write_dashboard(dashboard, runs)
            with open(json_path, encoding="utf-8") as fh:
                saved = json.load(fh)
            self.assertEqual(saved["schema_version"], 2)
            self.assertEqual(saved["providers"],
                             dashboard["providers"])
            self.assertEqual(load_previous_snapshot(runs)["date"],
                             TODAY)

    def test_load_previous_skips_v1_snapshot(self):
        # فجوة diff ليوم واحد بعد الانتقال إلى v2: لقطة v1
        # تُتخطى بأمان (لا تُقارَن ولا تُسقط التشغيل).
        with tempfile.TemporaryDirectory() as runs:
            v1 = os.path.join(
                runs, "stock-dashboard-20261129-210000.json")
            with open(v1, "w", encoding="utf-8") as fh:
                json.dump({"schema_version": 1, "date": "2026-11-29",
                           "stocks": []}, fh)
            self.assertIsNone(load_previous_snapshot(runs))


if __name__ == "__main__":
    unittest.main()
