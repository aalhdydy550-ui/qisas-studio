#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مخزن السياق المحلي (مسح context-mode، من الصفر)."""
import os
import tempfile
import unittest

from lib import context_store as cs


class ContextStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "ctx.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_index_and_search_returns_snippet_not_whole(self):
        big = "\n".join(
            "سطر عادي رقم %d بلا أهمية" % i for i in range(400))
        big += "\nالخطأ الحقيقي: فشل تجميع المشهد السابع\n"
        out = cs.index_text(big, "suite.log", db_path=self.db)
        self.assertGreater(out["chunks"], 1)
        found = cs.search("تجميع المشهد", db_path=self.db)
        self.assertEqual(found["count"], 1)
        self.assertIn("السابع",
                      found["results"][0]["snippet"])
        self.assertLess(found["returned_bytes"],
                        found["indexed_raw_bytes"] // 4)
        self.assertGreater(found["reduction_pct"], 75)

    def test_reindex_replaces_instead_of_stacking(self):
        cs.index_text("نسخة أولى فيها كلمة قديمة", "a.txt",
                      db_path=self.db)
        cs.index_text("نسخة ثانية فيها كلمة جديدة", "a.txt",
                      db_path=self.db)
        self.assertEqual(
            cs.search("قديمة", db_path=self.db)["count"], 0)
        self.assertEqual(
            cs.search("جديدة", db_path=self.db)["count"], 1)
        self.assertEqual(cs.stats(db_path=self.db)["sources"], 1)

    def test_session_filter_and_snapshot_resume(self):
        cs.index_text("هدف الجلسة: نشر الفصل الرابع", "notes",
                      session="novel", db_path=self.db)
        cs.index_text("هدف آخر: مونتاج الشورت", "notes",
                      session="video", db_path=self.db)
        found = cs.search("هدف", session="novel", db_path=self.db)
        self.assertEqual(found["count"], 1)
        self.assertIn("الفصل", found["results"][0]["snippet"])
        cs.snapshot("novel", {"chapter": 4, "done": ["غلاف"]},
                    db_path=self.db)
        back = cs.resume("novel", db_path=self.db)
        self.assertEqual(back["state"]["chapter"], 4)
        with self.assertRaises(cs.ContextStoreError):
            cs.resume("missing", db_path=self.db)

    def test_batch_index_then_search(self):
        paths = []
        for name, body in (("one.log", "بداية سليمة\n"),
                           ("two.log", "تحذير: ذاكرة منخفضة\n")):
            path = os.path.join(self.tmp.name, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body * 50)
            paths.append(path)
        out = cs.batch_index(paths, query="ذاكرة",
                             db_path=self.db)
        self.assertEqual(len(out["indexed"]), 2)
        self.assertEqual(out["search"]["count"], 1)
        self.assertTrue(
            out["search"]["results"][0]["source"]
            .endswith("two.log"))

    def test_purge_scopes_and_doctor(self):
        cs.index_text("محتوى أ", "a", session="s1",
                      db_path=self.db)
        cs.index_text("محتوى ب", "b", session="s2",
                      db_path=self.db)
        with self.assertRaises(cs.ContextStoreError):
            cs.purge(db_path=self.db)
        self.assertEqual(
            cs.purge(source="a", db_path=self.db)
            ["deleted_chunks"], 1)
        self.assertTrue(cs.doctor(db_path=self.db)["ok"])
        cs.purge(all_=True, db_path=self.db)
        self.assertEqual(cs.stats(db_path=self.db)["chunks"], 0)

    def test_empty_and_missing_inputs_fail_closed(self):
        with self.assertRaises(cs.ContextStoreError):
            cs.index_text("  ", "x", db_path=self.db)
        with self.assertRaises(cs.ContextStoreError):
            cs.index_file("/nonexistent/nope.log",
                          db_path=self.db)
        with self.assertRaises(cs.ContextStoreError):
            cs.search("", db_path=self.db)


if __name__ == "__main__":
    unittest.main()


class HotColdContextTest(unittest.TestCase):
    def test_hot_small_verbatim_cold_compressed_measured(self):
        items = ["بند قديم %d سطر أول\nتفاصيل طويلة %s"
                 % (i, "x" * 200) for i in range(10)]
        items.append("أحدث بند كامل حرفيًا")
        out = cs.hot_cold_context(items, hot_chars=100,
                                  cold_chars=120)
        self.assertIn("أحدث بند كامل حرفيًا", out["hot"])
        self.assertLessEqual(out["measured"]["hot_chars_used"], 100)
        self.assertLessEqual(out["measured"]["cold_chars_used"], 120)
        self.assertGreater(out["cold_items"], 0)
        self.assertLess(
            out["measured"]["cold_summary_bytes"],
            out["measured"]["cold_raw_bytes"])
        self.assertGreater(
            out["measured"]["cold_compressed_bytes"], 0)
        self.assertLessEqual(
            out["measured"]["total_returned_chars"], 220)

    def test_hot_cold_limits_fail_closed(self):
        with self.assertRaises(cs.ContextStoreError):
            cs.hot_cold_context(["x"], hot_chars=10 ** 9)
        with self.assertRaises(cs.ContextStoreError):
            cs.hot_cold_context(["x"], cold_chars=0)
        out = cs.hot_cold_context(["y" * 500], hot_chars=50,
                                  cold_chars=50)
        self.assertTrue(out["hot_truncated"])
        self.assertEqual(out["measured"]["hot_chars_used"], 50)
