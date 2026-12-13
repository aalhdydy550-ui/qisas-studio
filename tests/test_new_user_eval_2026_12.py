#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار لجولة تقييم المستخدم الجديد 2026-12-07.

- ج2: عدّ البكسلات الذهبية يعمل بلا `get_flattened_data` (Pillow
  النظامي 10.2.0) — `getdata()` بديل حرفي في كل الإصدارات.
- ج11: تفصيل الإيقاع يطبع رقمًا فعليًا لا `%.2f` حرفيًا.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import check as check_lib


class TestGoldPixelsOldPillow(unittest.TestCase):
    def _gold_image(self, path, gold=True):
        from PIL import Image
        im = Image.new("RGB", (720, 200), (0, 0, 0))
        if gold:
            box = Image.new("RGB", (150, 150), (224, 175, 92))
            im.paste(box, (720 - 150, 0))
        im.save(path)

    def test_count_gold_pixels_without_flattened_data(self):
        # سمّم get_flattened_data (إن وُجد) ليثبت أن الكود لا
        # يستدعيه إطلاقًا — كما في Pillow النظامي 10.2.0.
        from PIL import Image
        had = hasattr(Image.Image, "get_flattened_data")
        old = getattr(Image.Image, "get_flattened_data", None)

        def _boom(self):
            raise AttributeError(
                "'Image' object has no attribute 'get_flattened_data'")

        Image.Image.get_flattened_data = _boom
        try:
            with tempfile.TemporaryDirectory() as td:
                gold_path = os.path.join(td, "gold.png")
                self._gold_image(gold_path, gold=True)
                self.assertGreater(
                    check_lib.count_gold_pixels(gold_path, 720), 0)
                plain_path = os.path.join(td, "plain.png")
                self._gold_image(plain_path, gold=False)
                self.assertEqual(
                    check_lib.count_gold_pixels(plain_path, 720), 0)
        finally:
            if had:
                Image.Image.get_flattened_data = old
            else:
                delattr(Image.Image, "get_flattened_data")


class TestPacingDetailFormatting(unittest.TestCase):
    def test_detail_has_real_number_not_placeholder(self):
        ok, detail, info = check_lib.eval_pacing([], 50.0)
        self.assertFalse(ok)
        self.assertNotIn("%.2f", detail)
        self.assertNotIn("%", detail)
        self.assertIn("0.00", detail)

    def test_detail_slow_pacing_numbers(self):
        ok, detail, info = check_lib.eval_pacing(
            [10.0, 20.0, 30.0, 40.0], 50.0)
        self.assertFalse(ok)
        self.assertNotIn("%.2f", detail)
        self.assertIn("0.80", detail)
        self.assertIn("10.0", detail)


class TestEveningSlotIs2030(unittest.TestCase):
    """ج10: موعد المساء الافتراضي 20:30 في كل مواقعه — كان
    19:00 في الكود مقابل 20:30 في المثال والأدلة."""

    def test_defaults_evening(self):
        import studio
        self.assertEqual(studio.DEFAULTS["schedule"]["evening"], "20:30")

    def test_init_wizard_default_evening(self):
        from lib import init_wizard
        self.assertEqual(init_wizard.DEFAULT_EVENING, "20:30")

    def test_schedule_watch_slot_times(self):
        from lib import schedule_watch
        self.assertEqual(schedule_watch.SLOT_TIMES["evening"], "20:30")
        self.assertEqual(schedule_watch.SLOT_TIMES["morning"], "09:00")

    def test_no_owner_defaults_leak(self):
        # ج5: بلا قناة يوتيوب وبلا ملف طابور للمالك كافتراضي.
        import studio
        self.assertEqual(
            studio.DEFAULTS["publish"]["youtube_channel_id"], "")
        self.assertEqual(studio.DEFAULTS["paths"]["queue_file"], "")
        self.assertEqual(studio.DEFAULTS["paths"]["runs_dir"],
                         studio.STUDIO_DIR + "/runs")


class TestEmptyQueueIsNotCorrupt(unittest.TestCase):
    """ج5: `queue_file: ""` (بلا طابور بعد) طابور فارغ سليم —
    لا «بنية الطابور معطوبة» في `daily` و`batch` و`queue validate`."""

    def test_missing_file_still_invalid_at_check_level(self):
        # `validate_queue_file` نفسه يثبّت الغياب عطبًا
        # (test_validate_file_missing) — والتخطي عند غياب
        # الملف في بوابتي daily/batch فقط (انظر أدناه).
        from lib import queue_check
        ok, issues = queue_check.validate_queue_file(
            "/tmp/no-such-queue.md")
        self.assertFalse(ok)
        self.assertTrue(issues)

    def test_daily_without_queue_says_no_stories_not_corrupt(self):
        # البوابة تتخطى الملف الغائب فيصل المستخدم إلى رسالة
        # plan_daily الصادقة بدل «بنية الطابور معطوبة».
        import io
        import studio
        cfg = {"paths": {"queue_file": ""},
               "veo": {"balance_units": None}}
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = studio.cmd_daily(cfg, slot="morning")
        self.assertEqual(rc, 1)
        self.assertIn("لا توجد قصص في الانتظار", buf.getvalue())
        self.assertNotIn("معطوبة", buf.getvalue())

    def test_validate_corrupt_existing_file_still_fails(self):
        from lib import queue_check
        text = ("## في الانتظار (بالترتيب)\n"
                "1. **قصة جيم** — ملاحظة\n"
                "1. **قصة هاء** — رقم مكرر\n")
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "q.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            ok, issues = queue_check.validate_queue_file(path)
            self.assertFalse(ok)
            self.assertTrue(any("مكرر" in i for i in issues), issues)

    def test_queue_validate_without_file_reports_no_queue(self):
        import io
        import studio
        cfg = {"paths": {"queue_file": ""}}
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = studio.cmd_queue_validate(cfg)
        self.assertEqual(rc, 0)
        self.assertIn("لا ملف طابور بعد", buf.getvalue())

    def test_daily_without_queue_says_no_stories(self):
        from lib import daily
        cfg = {"paths": {"queue_file": ""}}
        with self.assertRaises(daily.DailyError) as cm:
            daily.plan_daily(cfg, "morning")
        self.assertIn("لا توجد قصص في الانتظار", str(cm.exception))


class TestTaskGroupUnwrap(unittest.TestCase):
    """ج13: خطأ TaskGroup يعرض السبب الحقيقي لا
    «(1 sub-exception)» وحده."""

    def test_flatten_error_text_unwraps_group(self):
        from lib import errors as errors_lib
        group = ExceptionGroup("g", [ValueError("السبب الحقيقي")])
        text = errors_lib.flatten_error_text(group)
        self.assertIn("السبب الحقيقي", text)
        self.assertNotIn("sub-exception", text)

    def test_flatten_nested_groups(self):
        from lib import errors as errors_lib
        inner = ExceptionGroup("in", [RuntimeError("داخلي")])
        outer = ExceptionGroup("out", [inner, ValueError("خارجي")])
        text = errors_lib.flatten_error_text(outer)
        self.assertIn("داخلي", text)
        self.assertIn("خارجي", text)

    def test_print_translated_shows_inner_reason(self):
        import io
        import studio
        group = ExceptionGroup("g", [ValueError("السبب الحقيقي")])
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            studio._print_translated("فشل خط الإنتاج", group, "run")
        self.assertIn("السبب الحقيقي", buf.getvalue())
        self.assertNotIn("sub-exception", buf.getvalue())


class TestPublishDryRunWithoutPageId(unittest.TestCase):
    """ج1 (تابع): أول `publish --dry-run` للمستخدم الجديد بلا
    `page_id` يعرض المعاينة (كابشن + حمولة يوتيوب) وينبّه إلى
    الناقص بدل الفشل — النشر الحقيقي يبقى صارمًا."""

    def _cfg(self, td, page_id=""):
        return {"publish": {"page_id": page_id,
                            "youtube_token": os.path.join(td, "t.json"),
                            "youtube_privacy": "public"},
                "paths": {"videos_dir": td}}

    def _passed_check(self):
        return {"path": "/tmp/v.mp4", "long": False, "duration": 52.0,
                "width": 720, "height": 1280,
                "checks": [{"name": "المدة", "ok": True,
                            "detail": "المدة 52.0 ثانية"}],
                "passed": True}

    def test_dry_run_without_page_id_previews(self):
        import io
        import studio
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            Path(video).write_bytes(b"fake")
            with mock.patch("studio.check_lib.run_checks",
                            return_value=self._passed_check()), \
                 mock.patch("lib.publish.find_facebook_bin",
                            return_value="facebook-cli"):
                buf = io.StringIO()
                with mock.patch("sys.stdout", buf):
                    rc = studio.cmd_publish(
                        self._cfg(td), video, "عنوان", "كابشن",
                        platforms=("facebook", "youtube"), dry_run=True)
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("معاينة فقط", out)
            self.assertIn("youtube.videos.insert", out)

    def test_dry_run_without_facebook_cli_previews(self):
        import io
        import studio
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            Path(video).write_bytes(b"fake")
            with mock.patch("studio.check_lib.run_checks",
                            return_value=self._passed_check()), \
                 mock.patch("lib.publish.find_facebook_bin",
                            return_value=None):
                buf = io.StringIO()
                with mock.patch("sys.stdout", buf):
                    rc = studio.cmd_publish(
                        self._cfg(td, page_id="123"), video, "عنوان",
                        "كابشن", platforms=("facebook", "youtube"),
                        dry_run=True)
            self.assertEqual(rc, 0)
            self.assertIn("معاينة فقط", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
