#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أمر الطابور `queue add` (lib.queue).

تعمل بـ `python3 -m unittest discover -s tests -v`.
كل الاختبارات على ملف طابور مؤقت — لا تُمس ملف الطابور الحقيقي
أبدًا.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import queue as queue_lib


SAMPLE_QUEUE = """# طابور قصص — تجريبي للاختبار فقط

## في الانتظار

1. **قصة قديمة** — بلا ملاحظات
2. **قصة أخرى** — جزآن

## المنشور

1. **النجار الأمين** — نُشر 2026-11-20 09:00
"""


class TestQueueParse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.qpath = os.path.join(self.tmp.name, "queue.md")
        with open(self.qpath, "w", encoding="utf-8") as f:
            f.write(SAMPLE_QUEUE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_waiting_entries(self):
        with open(self.qpath, encoding="utf-8") as f:
            entries = queue_lib.parse_waiting_entries(f.read())
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["number"], 1)
        self.assertEqual(entries[0]["title"], "قصة قديمة")
        self.assertEqual(entries[1]["number"], 2)
        self.assertEqual(entries[1]["title"], "قصة أخرى")

    def test_parse_dated_entries(self):
        from lib import autoweek
        dated = autoweek.parse_dated_stories(self.qpath)
        self.assertEqual(len(dated), 1)
        self.assertEqual(dated[0]["title"], "النجار الأمين")
        self.assertEqual(dated[0]["date"].strftime("%Y-%m-%d %H:%M"),
                         "2026-11-20 09:00")


class TestQueueAdd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.qpath = os.path.join(self.tmp.name, "queue.md")
        with open(self.qpath, "w", encoding="utf-8") as f:
            f.write(SAMPLE_QUEUE)
        self.stories_dir = os.path.join(self.tmp.name, "queue")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_appends_and_numbers(self):
        result = queue_lib.add_story(
            self.qpath, "قصة جديدة", "كان يا ما كان…",
            stories_dir=self.stories_dir)
        self.assertEqual(result["number"], 3)
        self.assertEqual(result["title"], "قصة جديدة")
        with open(self.qpath, encoding="utf-8") as f:
            lines = f.read()
        self.assertIn("3. **قصة جديدة**", lines)
        # النص الكامل محفوظ في ملف منفصل تحت مجلد الطابور.
        self.assertTrue(result["text_file"].endswith(".txt"))
        with open(result["text_file"], encoding="utf-8") as f:
            self.assertIn("كان يا ما كان", f.read())

    def test_add_with_parts_and_note(self):
        result = queue_lib.add_story(
            self.qpath, "قصة جزآن", "نص طويل…", parts=2,
            note="تُقسم على جزأين", stories_dir=self.stories_dir)
        self.assertEqual(result["number"], 3)
        with open(self.qpath, encoding="utf-8") as f:
            lines = f.read()
        self.assertIn("3. **قصة جزآن** — يحتاج 2 أجزاء — تُقسم على جزأين",
                      lines)

    def test_add_duplicate_refused(self):
        with self.assertRaises(queue_lib.QueueError):
            queue_lib.add_story(self.qpath, "قصة قديمة", "نص آخر",
                                stories_dir=self.stories_dir)
        with self.assertRaises(queue_lib.QueueError):
            queue_lib.add_story(self.qpath, "قصة  قديمة", "نص آخر",
                                stories_dir=self.stories_dir)

    def test_add_empty_text_refused(self):
        with self.assertRaises(queue_lib.QueueError):
            queue_lib.add_story(self.qpath, "قصة بلا نص", "   ",
                                stories_dir=self.stories_dir)

    def test_add_empty_title_refused(self):
        with self.assertRaises(queue_lib.QueueError):
            queue_lib.add_story(self.qpath, "   ", "نص",
                                stories_dir=self.stories_dir)

    def test_add_empty_queue_file(self):
        empty = os.path.join(self.tmp.name, "empty.md")
        result = queue_lib.add_story(empty, "أول قصة", "نص أول",
                                     stories_dir=self.stories_dir)
        self.assertEqual(result["number"], 1)
        with open(empty, encoding="utf-8") as f:
            self.assertIn("1. **أول قصة**", f.read())

    def test_add_twice_numbers_increment(self):
        queue_lib.add_story(self.qpath, "قصة ثالثة", "نص",
                            stories_dir=self.stories_dir)
        result = queue_lib.add_story(self.qpath, "قصة رابعة", "نص",
                                     stories_dir=self.stories_dir)
        self.assertEqual(result["number"], 4)

    def test_concurrent_adds_lose_nothing(self):
        # اختبار انحدار (اختراق 2026-11-22): 10 إضافات متوازية
        # كانت تفقد إضافتين (8/10) بلا قفل. الآن القفل الحصري
        # والكتابة الذرية يحفظان الكل بأرقام فريدة.
        import threading
        errors = []

        def add_one(i):
            try:
                queue_lib.add_story(
                    self.qpath, "قصة متوازية %d" % i, "نص %d" % i,
                    stories_dir=self.stories_dir)
            except Exception as e:  # noqa: BLE001
                errors.append(e)

        threads = [threading.Thread(target=add_one, args=(i,))
                   for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        with open(self.qpath, encoding="utf-8") as f:
            entries = queue_lib.parse_waiting_entries(f.read())
        titles = [e["title"] for e in entries]
        for i in range(10):
            self.assertIn("قصة متوازية %d" % i, titles)
        numbers = [e["number"] for e in entries]
        self.assertEqual(len(numbers), len(set(numbers)))


class TestQueuePathDefault(unittest.TestCase):
    """مسار فارغ في الإعداد = افتراضي داخل الاستوديو لا خطأ خام."""

    def test_empty_config_path_defaults_inside_studio(self):
        import studio
        cfg = {"paths": {"queue_file": ""}}
        path = studio._queue_path(cfg)
        self.assertTrue(path.endswith(
            os.path.join("runs", "queue.md")))
        self.assertTrue(os.path.isabs(path))

    def test_add_creates_missing_parent_dirs(self):
        with tempfile.TemporaryDirectory() as td:
            qpath = os.path.join(td, "deep", "runs", "queue.md")
            result = queue_lib.add_story(
                qpath, "قصة أولى", "نص القصة كاملًا هنا.",
                stories_dir=os.path.join(td, "queue"))
            self.assertEqual(result["number"], 1)
            self.assertTrue(os.path.isfile(qpath))


class TestQueueListLimit(unittest.TestCase):
    """queue list --limit (UX 2026-12-14 بند 6): افتراضي 10،
    0 = الكل، علامة «التالي»، حالة كل منصة بالعربية."""

    def _entries(self, n=15):
        return [{"number": i + 1, "title": "قصة %d" % (i + 1),
                 "note": "", "publish":
                 queue_lib.default_publish_statuses()}
                for i in range(n)]

    def test_default_limit_10_with_next_mark_and_hidden(self):
        text = queue_lib.format_queue_list(self._entries())
        self.assertIn("عرض 10 من 15", text)
        self.assertIn("▶ التالي: 1. قصة 1", text)
        self.assertIn("لم يُنشر على أي منصة بعد", text)
        self.assertIn("و5 قصة أخرى مخفية", text)
        self.assertIn("--limit 0", text)
        self.assertNotIn("قصة 11", text)

    def test_limit_zero_shows_all(self):
        page = queue_lib.list_entries(self._entries(), limit=0)
        self.assertEqual(page["shown"], 15)
        self.assertEqual(page["hidden"], 0)
        self.assertTrue(page["entries"][0]["is_next"])
        text = queue_lib.format_queue_list(self._entries(), limit=0)
        self.assertIn("قصة 15", text)
        self.assertNotIn("مخفية", text)

    def test_platform_statuses_arabic(self):
        entries = self._entries(2)
        entries[0]["publish"]["tiktok"] = "published"
        entries[0]["publish"]["facebook"] = "failed"
        text = queue_lib.format_queue_list(entries)
        self.assertIn("فيسبوك: فاشل", text)
        self.assertIn("تيك توك: منشور", text)
        self.assertIn("يوتيوب: معلق", text)

    def test_bad_limit_rejected(self):
        with self.assertRaises(queue_lib.QueueError):
            queue_lib.list_entries(self._entries(), limit=-1)
        with self.assertRaises(queue_lib.QueueError):
            queue_lib.list_entries(self._entries(), limit=True)

    def test_empty_queue(self):
        self.assertIn("فارغ", queue_lib.format_queue_list([]))


if __name__ == "__main__":
    unittest.main()
