#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات إعادة التدوير + فحص التشابه + بيان الأرشفة الفريد
(تحسينات الاستوديو «كلها» الجزء ب، 2026-12-13)."""
import json
import os
import tempfile
import time
import unittest

from lib import recycle, similarity_guard, video_archive

STORY = ("كان النجار الأمين يعمل في ورشته الصغيرة كل يوم "
         "ويعيد الأمانة إلى صاحبها مهما طال الزمن ومهما "
         "اشتدت حاجته إلى المال في أيام الشدة والضيق")


class TestSimilarityGuard(unittest.TestCase):
    def test_normalize_unifies_arabic(self):
        self.assertEqual(
            similarity_guard.normalize("الأمانةُ إلىٰ صاحبِها"),
            similarity_guard.normalize("الامانه الي صاحبها"))

    def test_identical_text_high(self):
        corpus = [{"id": "1", "title": "النجار", "text": STORY}]
        report = similarity_guard.check_text(STORY, corpus)
        self.assertEqual(report["level"], "high")
        self.assertFalse(report["ok"])
        self.assertIn("منشوراتنا فقط", report["scope"])

    def test_unrelated_text_low(self):
        corpus = [{"id": "1", "title": "النجار", "text": STORY}]
        report = similarity_guard.check_text(
            "وصفة طبخ الأرز بالخضار مع التوابل الحارة "
            "تقدم ساخنة مع السلطة الخضراء والليمون", corpus)
        self.assertEqual(report["level"], "low")
        self.assertTrue(report["ok"])

    def test_exclude_own_title(self):
        corpus = [{"id": "1", "title": "النجار الأمين",
                   "text": STORY}]
        report = similarity_guard.check_text(
            STORY, corpus, exclude_title="النجار الأمين")
        self.assertEqual(report["level"], "low")

    def test_load_queue_corpus_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            queue = os.path.join(td, "queue.md")
            with open(queue, "w", encoding="utf-8") as f:
                f.write("## في الانتظار\n1. **النجار** — %s\n"
                        "## المنشور\n2. **العجلة** — قصة أخرى\n"
                        % STORY)
            corpus = similarity_guard.load_corpus(queue)
            self.assertEqual(len(corpus), 2)
            report = similarity_guard.check_against_file(
                STORY, corpus_path=queue)
            self.assertEqual(report["level"], "high")
            missing = similarity_guard.check_against_file(
                STORY, corpus_path=os.path.join(td, "nope.md"))
            self.assertIsNone(missing["ok"])
            self.assertEqual(missing["level"], "unmeasured")


class TestRecycle(unittest.TestCase):
    VIDEOS = [
        {"title": "طالب الخليفة", "views": 1070, "likes": 40,
         "url": "https://www.youtube.com/watch?v=x",
         "moral": "الأمانة ترد مضاعفة", "story": STORY},
        {"title": "جوّزوها غصب عنها", "views": 748},
        {"title": "فيديو صغير", "views": 3},
    ]

    def test_top_by_real_views(self):
        top = recycle.top_videos(self.VIDEOS, top=2)
        self.assertEqual([v["views"] for v in top], [1070, 748])

    def test_missing_views_refused(self):
        with self.assertRaises(recycle.RecycleError):
            recycle.top_videos([{"title": "بلا أرقام"}])

    def test_draft_sections_no_verbatim_story(self):
        result = recycle.build_drafts(self.VIDEOS, top=1)
        draft = result["drafts"][0]
        for marker in ("بطاقة/فيديو اقتباس", "مقال مدونة",
                       "سؤال نقاش مفتوح", "لا نشر تلقائي", "1,070"):
            self.assertIn(marker, draft["draft"])
        self.assertNotIn(STORY, draft["draft"])
        self.assertLess(draft["similarity_to_source"], 0.8)
        self.assertFalse(draft["needs_moral"])

    def test_missing_moral_marked_not_invented(self):
        draft = recycle.draft_for(self.VIDEOS[1])
        self.assertTrue(draft["needs_moral"])
        self.assertIn("يحتاج كتابة عبرة", draft["draft"])

    def test_write_drafts_unique_names(self):
        with tempfile.TemporaryDirectory() as td:
            first = recycle.build_drafts(
                self.VIDEOS, top=1, out_dir=td)
            second = recycle.build_drafts(
                self.VIDEOS, top=1, out_dir=td)
            self.assertNotEqual(first["written"],
                                second["written"])
            for path in first["written"] + second["written"]:
                self.assertTrue(os.path.isfile(path))

    def test_load_metrics_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "metrics.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"videos": self.VIDEOS}, f)
            self.assertEqual(
                len(recycle.load_metrics_file(path)), 3)
            with self.assertRaises(recycle.RecycleError):
                recycle.load_metrics_file(
                    os.path.join(td, "nope.json"))


class TestArchiveManifestUnique(unittest.TestCase):
    def _archive_one(self, root, archive, name, now):
        src = os.path.join(root, name)
        with open(src, "wb") as f:
            f.write(b"x" * 1024)
        old = now - 30 * 86400
        os.utime(src, (old, old))
        report = video_archive.inventory(
            root=root, older_than_days=14, min_size_mb=0,
            now=now)
        return video_archive.archive_candidates(
            report, archive_root=archive, now=now)

    def test_same_second_manifests_never_overwrite(self):
        now = time.time()
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, "videos")
            archive = os.path.join(td, "archive")
            os.makedirs(root)
            first = self._archive_one(root, archive, "a.mp4", now)
            second = self._archive_one(root, archive, "b.mp4", now)
            self.assertNotEqual(first["manifest"],
                                second["manifest"])
            for result in (first, second):
                with open(result["manifest"],
                          encoding="utf-8") as f:
                    data = json.load(f)
                self.assertEqual(len(data["moved"]), 1)


class TestCheckWiring(unittest.TestCase):
    def test_run_checks_similarity_field_unmeasured(self):
        # بلا نص مرشح: الحقل موجود و«غير مفحوص» صراحة —
        # نفحص عبر محاكاة خفيفة لبداية run_checks غير ممكنة
        # بلا فيديو، فنختبر مسار الحارس نفسه كما يوصله check.
        report = similarity_guard.check_against_file(
            STORY, corpus_path="/nonexistent/corpus.md")
        self.assertEqual(report["level"], "unmeasured")


if __name__ == "__main__":
    unittest.main()
