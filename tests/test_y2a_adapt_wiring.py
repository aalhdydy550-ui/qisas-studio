#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات جولة التكييف الشامل لأنماط Y2A-Auto (2026-12-12).

توصيل الوحدات الأربع في خط العمل + تكييف المرفوض: بوابة
كابشن في check/publish، إشعار دائم عبر صندوق الصادر، مسارات
رفع احتياطية API←حزمة، دمج وسوم عند النشر، مراقبة ترند،
مركز إعدادات محجوب الأسرار، ترميز احتياطي، معالجة/ترجمة
كابشن، وأمر quote-video. بلا شبكة وبلا ffmpeg حقيقي.
"""
import contextlib
import io
import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import caption_adapt
from lib import caption_timeline_qc as qc
from lib import notify
from lib import publish_meta
from lib import settings_center
from lib import tiktok_publish
from lib import transcode_fallback
from lib import trend_watch


def _ass(cues):
    lines = ["[Events]"]
    for start, end, text in cues:
        def stamp(s):
            return "0:%02d:%02d.%02d" % (
                int(s) // 60, int(s) % 60,
                int(round((s - int(s)) * 100)))
        lines.append("Dialogue: 0,%s,%s,Default,,0,0,0,,%s"
                     % (stamp(start), stamp(end), text))
    return "\n".join(lines) + "\n"


class TestCaptionQcWiring(unittest.TestCase):
    def test_parse_ass_and_srt(self):
        cues = qc.parse_ass_cues(_ass([(1, 3.5, "مرحبا")]))
        self.assertEqual(cues[0]["start"], 1.0)
        self.assertEqual(cues[0]["text"], "مرحبا")
        srt = qc.parse_srt_cues(
            "1\n00:00:01,000 --> 00:00:03,500\nمرحبا\n")
        self.assertEqual(srt[0]["end"], 3.5)

    def test_gate_blocks_bad_and_passes_disabled(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            open(video, "wb").write(b"x")
            with open(os.path.join(td, "v.ass"), "w",
                      encoding="utf-8") as fh:
                fh.write(_ass([(0, 1, "بداية فقط")]))
            gate = qc.gate_check(video, duration_s=55)
            self.assertFalse(gate["ok"])
            self.assertIn("حجب", gate["detail"])
            disabled = qc.gate_check(video, enabled=False,
                                     duration_s=55)
            self.assertTrue(disabled["ok"])
            self.assertIsNone(qc.gate_check(
                os.path.join(td, "other.mp4"), duration_s=55))

    def test_cmd_caption_qc_fix_and_translate(self):
        with tempfile.TemporaryDirectory() as td:
            caps = os.path.join(td, "c.ass")
            with open(caps, "w", encoding="utf-8") as fh:
                fh.write(_ass([(0, 2, "كان يا ما كان ، في قديم الزمان"),
                               (2, 4, "عاش رجل فقير")]))
            fix_out = os.path.join(td, "fixed.srt")
            args = types.SimpleNamespace(
                file=caps, video=None, duration=4.5, disable=False,
                quarantine=False, fix_out=fix_out,
                translate_out=None, translate_lang="English")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = studio.cmd_caption_qc({}, args, None)
            self.assertEqual(rc, 0)
            self.assertIn("كان يا ما كان،",
                          open(fix_out, encoding="utf-8").read())


class TestNotifyDurable(unittest.TestCase):
    def test_failed_delivery_retries_not_lost(self):
        with tempfile.TemporaryDirectory() as td:
            first = notify.notify_durable(
                "k1", "تنبيه", runs_dir=td,
                deliver=lambda k, m, c: False, now=1000)
            self.assertTrue(first["accepted"])
            self.assertFalse(first["delivered"])
            dupe = notify.notify_durable(
                "k1", "تنبيه", runs_dir=td, now=1000)
            self.assertFalse(dupe["accepted"])
            counts = notify.retry_outbox(
                runs_dir=td, deliver=lambda k, m, c: True,
                now=2000)
            self.assertEqual(counts["delivered"], 1)


class TestPublishRouteFallback(unittest.TestCase):
    def test_youtube_api_failure_falls_back_to_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            open(video, "wb").write(b"x")
            token = os.path.join(td, "token.json")
            open(token, "w").write("{}")
            cfg = {"paths": {"videos_dir": td, "runs_dir": td},
                   "publish": {"youtube_token": token}}
            orig_upload = studio.publish.upload_youtube
            orig_bundle = studio.publish.write_youtube_bundle
            orig_manifest = studio.manifest_lib.verify_manifest
            try:
                def _fail(*a, **k):
                    raise studio.publish.PublishError("رفض API")
                studio.publish.upload_youtube = _fail
                studio.publish.write_youtube_bundle = (
                    lambda *a, **k: os.path.join(td, "bundle"))
                studio.manifest_lib.verify_manifest = (
                    lambda v: ("legacy", ["قديم"]))
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = studio.cmd_publish(
                        cfg, video, "عنوان", "نص القصة",
                        platforms=("youtube",), skip_check=True)
            finally:
                studio.publish.upload_youtube = orig_upload
                studio.publish.write_youtube_bundle = orig_bundle
                studio.manifest_lib.verify_manifest = orig_manifest
            self.assertEqual(rc, 1)  # حزمة يدوية لا نشر كامل
            self.assertIn("مسار يوتيوب «api» فشل", buf.getvalue())


class TestTagMergeWiring(unittest.TestCase):
    def test_publish_meta_fixed_first_capped(self):
        meta = {"title": "t", "description": "d",
                "tags": ["قصص وعبر", "جديد"] + ["وسم%d" % i
                                                  for i in range(20)]}
        tags = publish_meta.format_for_publish(meta)["tags"].split(",")
        self.assertEqual(tags[:4], publish_meta.FIXED_TAGS)
        self.assertLessEqual(len(tags), 15)

    def test_tiktok_caption_extra_hashtags_capped(self):
        text = tiktok_publish.build_tiktok_caption(
            "عنوان", "نص", extra_hashtags=["#قصص", "#جديد"])
        self.assertIn("#جديد", text)
        self.assertEqual(text.count("#قصص "), 1)


class TestTrendWatch(unittest.TestCase):
    def test_keyword_filter_queue_dedup_watch_priority(self):
        videos = [
            {"title": "قصة حقيقية عن الصبر", "channel": "منافس",
             "views": 1000, "age_hours": 10},
            {"title": "قصة موجودة عندنا", "channel": "آخر",
             "views": 99999, "age_hours": 1},
            {"title": "طبخ سريع", "channel": "منافس",
             "views": 5000, "age_hours": 1},
        ]
        result = trend_watch.watch_trends(
            videos, queue_text="1. قصة موجودة عندنا\n",
            keywords="«قصة حقيقية»", watch_channels=["منافس"])
        self.assertEqual([c["title"] for c in result["candidates"]],
                         ["قصة حقيقية عن الصبر"])
        reasons = {e["reason"] for e in result["excluded"]}
        self.assertIn("موجود في الطابور", reasons)


class TestSettingsCenter(unittest.TestCase):
    def test_secrets_masked_groups_present(self):
        cfg = {"publish": {"page_id": "123", "api_token": "sekret"},
               "video": {"width": 720},
               "unknown_section": {"x": 1}}
        text = settings_center.format_settings(cfg)
        self.assertNotIn("sekret", text)
        self.assertIn("محجوب", text)
        self.assertIn("[النشر والحسابات]", text)
        self.assertIn("[أخرى]", text)


class TestTranscodeFallback(unittest.TestCase):
    def test_x264_failure_falls_to_mpeg4(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "in.mp4")
            out = os.path.join(td, "out.mp4")
            open(video, "wb").write(b"x")

            def runner(argv):
                if argv[0] == "ffprobe":
                    return types.SimpleNamespace(
                        returncode=0, stdout="video\n", stderr="")
                if "libx264" in argv:
                    return types.SimpleNamespace(
                        returncode=1, stdout="",
                        stderr="Unknown encoder libx264")
                open(out, "wb").write(b"y" * 10)
                return types.SimpleNamespace(
                    returncode=0, stdout="", stderr="")

            result = transcode_fallback.transcode(
                video, out, runner=runner)
            # libx265 ينجح في هذا المحاكي قبل mpeg4.
            self.assertIn(result["route"], ("libx265", "mpeg4"))
            self.assertFalse(result["route_log"][0]["ok"])

    def test_unknown_route_rejected(self):
        with self.assertRaises(ValueError):
            transcode_fallback.route_order("vp9-ultra")


class TestCaptionAdapt(unittest.TestCase):
    def test_postprocess_preserves_timing_and_words(self):
        cues = [{"start": 0, "end": 2, "text": "كان يا ما كان ،"},
                {"start": 2, "end": 2, "text": "في"},
                {"start": 2, "end": 4, "text": "قديم الزمان"}]
        processed, changes = caption_adapt.postprocess_cues(cues)
        self.assertEqual(changes["merged_zero"], 1)
        self.assertEqual(processed[1]["text"], "في قديم الزمان")
        self.assertEqual(processed[1]["start"], 2)

    def test_translate_count_mismatch_rejected(self):
        cues = [{"start": 0, "end": 1, "text": "أ"},
                {"start": 1, "end": 2, "text": "ب"}]
        with self.assertRaises(ValueError):
            caption_adapt.translate_cues(
                cues, lambda prompt: "only one line")
        ok = caption_adapt.translate_cues(
            cues, lambda prompt: "one\ntwo")
        self.assertEqual(ok[1]["start"], 1)


if __name__ == "__main__":
    unittest.main()
