#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط المراجعة والبوابات — جولة أنماط المشاريع v0.1.68.

- ai-shorts §6.6: لقطات مراجعة (هوك إطار 0 + تراكبات + CTA)
  مع ورقة اتصال `index.html` ودليل منطقة آمنة في المعاينة فقط.
- story-video §6.13: حزمة تحضير التقييم من الـMP4 وحده
  (prepare_rate_package) بمفاتيح metrics.json العشرة بالضبط.
- shorts §6.6 + story-video §6.1: بوابات اعتماد غير ملزِمة
  افتراضيًا (تحذير لا إيقاف) + مراجعة مسودة بقرار صريح +
  بوابة بداية الروايات (خط الروايات فقط — الخط اليومي بلا
  بوابة إطلاقًا).

كل التجهيزات مولّدة بـffmpeg في مجلد مؤقت (فيديو testsrc
720×1280 ثانيتان + صوت sine)؛ والنسخ في حزمة التقييم محقون
(transcribe_fn وهمي) فلا شبكة ولا نموذج whisper حقيقي.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import preview
from lib import publish_guard
from lib import second_review

RATE_KEYS = (
    "duration_seconds", "cuts_per_10s", "static_periods",
    "loudness_lufs", "true_peak_dbfs", "wpm", "timed_text",
    "first_frame_path", "contact_sheet_path", "last_6s_path",
)


def _run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=120)
    if proc.returncode != 0:
        raise AssertionError("فشل أمر اختبار: %s\n%s"
                             % (" ".join(cmd), proc.stderr))
    return proc


def _fake_transcribe(wav_path, model="small"):
    """نسخ وهمي: 4 كلمات عربية بطوابع ثابتة (بلا نموذج)."""
    words = [{"w": "كان", "start": 0.1, "end": 0.4},
             {"w": "يا", "start": 0.5, "end": 0.6},
             {"w": "ما", "start": 0.7, "end": 0.9},
             {"w": "كان", "start": 1.0, "end": 1.3}]
    return words, "كان يا ما كان"


class ReviewGatesBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self._video = None

    def tearDown(self):
        self.tmp.cleanup()

    def _make_video(self, duration=2):
        if self._video is None:
            path = os.path.join(self.dir, "video.mp4")
            _run(["ffmpeg", "-y", "-v", "error",
                  "-f", "lavfi", "-i",
                  "testsrc=size=720x1280:rate=30:duration=%d" % duration,
                  "-f", "lavfi", "-i",
                  "sine=frequency=440:duration=%d" % duration,
                  "-af", "volume=0.5",
                  "-c:v", "libx264", "-pix_fmt", "yuv420p",
                  "-c:a", "aac", "-b:a", "128k", "-t", str(duration),
                  path])
            self._video = path
        return self._video

    def _make_still(self, name):
        path = os.path.join(self.dir, name)
        _run(["ffmpeg", "-y", "-v", "error",
              "-f", "lavfi", "-i",
              "color=c=blue:s=720x1280:r=30:d=1",
              "-frames:v", "1", path])
        return path

    def _state_path(self):
        return os.path.join(self.dir, "guard-state.json")


class TestSafeZoneGuide(ReviewGatesBase):
    def test_zones_inside_frame(self):
        """كل مناطق الدليل داخل الإطار 720×1280 (كسور وبكسلات)."""
        zones = preview.safe_zone_guide(720, 1280)
        self.assertEqual(len(zones), 3)
        for zone in zones:
            self.assertGreaterEqual(zone["fx"], 0.0)
            self.assertGreaterEqual(zone["fy"], 0.0)
            self.assertLessEqual(zone["fx"] + zone["fw"], 1.0)
            self.assertLessEqual(zone["fy"] + zone["fh"], 1.0)
            self.assertGreaterEqual(zone["x"], 0)
            self.assertGreaterEqual(zone["y"], 0)
            self.assertLessEqual(zone["x"] + zone["w"], 720)
            self.assertLessEqual(zone["y"] + zone["h"], 1280)

    def test_invalid_dimensions_raise(self):
        with self.assertRaises(ValueError):
            preview.safe_zone_guide(0, 1280)


class TestReviewStills(ReviewGatesBase):
    def test_hook_overlay_cta_in_one_folder_with_index(self):
        """هوك (إطار 0) + تراكب عند ظهوره + CTA في مجلد واحد
        مع ورقة اتصال index.html."""
        video = self._make_video()
        out = os.path.join(self.dir, "stills")
        result = preview.build_review_stills(
            video,
            overlays=[{"name": "reveal", "time": 1.0,
                       "label": "كلمة الكشف"},
                      {"name": "cta", "kind": "cta", "time": 1.8,
                       "label": "الدعوة"}],
            out_dir=out)
        kinds = [s["kind"] for s in result["stills"]]
        self.assertIn("hook", kinds)
        self.assertIn("overlay", kinds)
        self.assertIn("cta", kinds)
        hook = next(s for s in result["stills"]
                    if s["kind"] == "hook")
        self.assertEqual(hook["time"], 0.0)
        for shot in result["stills"]:
            self.assertTrue(os.path.isfile(shot["path"]),
                            shot["path"])
        self.assertTrue(os.path.isfile(result["index"]))
        with open(result["index"], encoding="utf-8") as fh:
            page = fh.read()
        self.assertIn("safe-zone", page)
        self.assertIn("للمعاينة فقط", page)
        self.assertIn("الهوك", page)

    def test_cta_time_param(self):
        """cta_time الصريح يضيف لقطة CTA بلا تراكب cta."""
        video = self._make_video()
        result = preview.build_review_stills(
            video, overlays=[], out_dir=os.path.join(self.dir, "s2"),
            cta_time=1.5)
        self.assertIn("cta", [s["kind"] for s in result["stills"]])

    def test_review_stills_wrapper(self):
        """second_review.review_stills يفوّض إلى preview."""
        video = self._make_video()
        result = second_review.review_stills(
            video, overlays=[{"name": "x", "time": 1.0}],
            out_dir=os.path.join(self.dir, "s3"))
        self.assertTrue(os.path.isfile(result["index"]))
        self.assertEqual(result["stills"][0]["kind"], "hook")


class TestRatePackage(ReviewGatesBase):
    def test_package_files_and_exact_json_keys(self):
        """حزمة التقييم: كل الملفات موجودة وmetrics.json
        بمفاتيحه العشرة بالضبط — لا أكثر ولا أقل."""
        video = self._make_video()
        out = os.path.join(self.dir, "rate")
        result = second_review.prepare_rate_package(
            video, out, transcribe_fn=_fake_transcribe)
        self.assertEqual(tuple(sorted(result.keys())),
                         tuple(sorted(RATE_KEYS)))
        self.assertEqual(tuple(sorted(second_review.RATE_PACKAGE_KEYS)),
                         tuple(sorted(RATE_KEYS)))
        for key in ("first_frame_path", "contact_sheet_path",
                    "last_6s_path"):
            self.assertTrue(os.path.isfile(result[key]), key)
        self.assertTrue(os.path.isfile(
            os.path.join(out, "first-3s.mp4")))
        self.assertTrue(os.path.isfile(
            os.path.join(out, "metrics.md")))
        with open(os.path.join(out, "metrics.json"),
                  encoding="utf-8") as fh:
            saved = json.load(fh)
        self.assertEqual(saved, result)
        self.assertEqual(tuple(sorted(saved.keys())),
                         tuple(sorted(RATE_KEYS)))

    def test_package_metrics_values(self):
        """قيم المقاييس: مدة ~ثانيتين، جهارة مقروءة، نص
        مزمّن من النسخ الوهمي، وسرعة كلام محسوبة."""
        video = self._make_video()
        result = second_review.prepare_rate_package(
            video,
            os.path.join(self.dir, "rate2"),
            transcribe_fn=_fake_transcribe)
        self.assertAlmostEqual(result["duration_seconds"], 2.0,
                               delta=0.2)
        self.assertIsInstance(result["cuts_per_10s"], float)
        self.assertGreaterEqual(result["cuts_per_10s"], 0.0)
        self.assertIsInstance(result["static_periods"], list)
        for period in result["static_periods"]:
            self.assertEqual(set(period.keys()),
                             {"start", "end", "duration"})
        # صوت sine مسموع: loudnorm يقرأ جهارة وقمة حقيقية.
        self.assertIsNotNone(result["loudness_lufs"])
        self.assertIsNotNone(result["true_peak_dbfs"])
        self.assertEqual(len(result["timed_text"]), 1)
        self.assertEqual(result["timed_text"][0]["text"],
                         "كان يا ما كان")
        # 4 كلمات في ثانيتين = 120 كلمة/دقيقة.
        self.assertAlmostEqual(result["wpm"], 120.0, delta=5.0)

    def test_contact_sheet_has_frame_every_two_seconds(self):
        """ورقة الاتصال: لقطة كل ثانيتين (فيديو ثانيتين ←
        لقطة واحدة عند 0) + ملف metrics.md يذكرها."""
        video = self._make_video()
        out = os.path.join(self.dir, "rate3")
        second_review.prepare_rate_package(
            video, out, transcribe_fn=_fake_transcribe)
        self.assertTrue(os.path.isfile(
            os.path.join(out, "contact-00.png")))
        with open(os.path.join(out, "contact-sheet.html"),
                  encoding="utf-8") as fh:
            sheet = fh.read()
        self.assertIn("contact-00.png", sheet)
        with open(os.path.join(out, "metrics.md"),
                  encoding="utf-8") as fh:
            md = fh.read()
        self.assertIn("المدة", md)
        self.assertIn("الجهارة", md)

    def test_missing_video_raises(self):
        with self.assertRaises(Exception):
            second_review.prepare_rate_package(
                os.path.join(self.dir, "nope.mp4"),
                os.path.join(self.dir, "rate4"),
                transcribe_fn=_fake_transcribe)


class TestScriptApproval(ReviewGatesBase):
    def test_approved_then_stale_on_prompt_change_is_warning(self):
        """اعتماد ثم تغيير برومبت ← stale مع تحذير، وblocking
        False دائمًا (لا إيقاف كرون)."""
        sp = self._state_path()
        publish_guard.approve_script(
            "s1", ["برومبت 1", "برومبت 2"], voice="kareem",
            state_path_override=sp)
        ok = publish_guard.script_approval_status(
            "s1", ["برومبت 1", "برومبت 2"], voice="kareem",
            state_path_override=sp)
        self.assertEqual(ok["status"], "approved")
        self.assertIsNone(ok["warning"])
        self.assertFalse(ok["blocking"])
        stale = publish_guard.script_approval_status(
            "s1", ["برومبت 1", "برومبت معدّل"], voice="kareem",
            state_path_override=sp)
        self.assertEqual(stale["status"], "stale")
        self.assertIn("يلزم اعتماد جديد", stale["warning"])
        self.assertFalse(stale["blocking"])
        # تغيير الصوت وحده يُبطل الاعتماد أيضًا.
        stale_voice = publish_guard.script_approval_status(
            "s1", ["برومبت 1", "برومبت 2"], voice="supertonic-M1",
            state_path_override=sp)
        self.assertEqual(stale_voice["status"], "stale")

    def test_unapproved_script_is_warning_not_error(self):
        """سكربت بلا اعتماد: not_approved تحذيرًا لا استثناءً."""
        status = publish_guard.script_approval_status(
            "ghost", ["برومبت"], state_path_override=self._state_path())
        self.assertEqual(status["status"], "not_approved")
        self.assertFalse(status["blocking"])


class TestReviewDraft(ReviewGatesBase):
    def test_all_three_decisions_recorded(self):
        """approve | fix | reject كلها تُسجَّل وتُقرأ."""
        sp = self._state_path()
        for decision, status in (("approve", "approved"),
                                 ("fix", "needs_fix"),
                                 ("reject", "rejected")):
            result = publish_guard.review_draft(
                "draft-%s" % decision, decision, note="ملاحظة",
                state_path_override=sp)
            self.assertEqual(result["status"], status)
            self.assertFalse(result["blocking"])
            saved = publish_guard.draft_review_for(
                "draft-%s" % decision, state_path_override=sp)
            self.assertEqual(saved["decision"], decision)
            self.assertEqual(saved["note"], "ملاحظة")

    def test_reject_not_blocking_by_default(self):
        """الرفض افتراضيًا لا يمنع شيئًا؛ والمنع خلف علامة
        صريحة فقط."""
        sp = self._state_path()
        plain = publish_guard.review_draft(
            "d1", "reject", state_path_override=sp)
        self.assertFalse(plain["blocking"])
        self.assertIn("لا يوقف أي كرون", plain["warning"])
        enforced = publish_guard.review_draft(
            "d2", "reject", state_path_override=sp,
            enforce_blocking=True)
        self.assertTrue(enforced["blocking"])

    def test_invalid_decision_raises(self):
        with self.assertRaises(ValueError):
            publish_guard.review_draft(
                "d3", "maybe",
                state_path_override=self._state_path())

    def test_governance_question_pending(self):
        """سؤال «الملزِمة أم المراجعة اللاحقة» موقوف بانتظار
        قرار المستخدم."""
        questions = publish_guard.pending_governance_questions()
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0]["status"],
                         "pending_user_decision")
        self.assertIn("الملزِمة أم المراجعة اللاحقة",
                      questions[0]["question"])


class TestNovelStartGate(ReviewGatesBase):
    def _present(self, sp):
        stills = [self._make_still("kf-%d.png" % i)
                  for i in range(1, 7)]
        return publish_guard.present_novel_gate(
            "kahf-1", ["إيقاع 1", "إيقاع 2"], "سكربت كامل طويل",
            stills, state_path_override=sp)

    def test_gate_scope_daily_never_gated(self):
        """بوابة البداية للروايات فقط — الخط اليومي بلا بوابة."""
        self.assertTrue(publish_guard.start_gate_applies("novel"))
        self.assertFalse(publish_guard.start_gate_applies("daily"))
        self.assertFalse(publish_guard.start_gate_applies("other"))

    def test_present_then_decide_all_stages(self):
        """عرض البوابة ثم قرار كل مرحلة ← جاهزة للبناء."""
        sp = self._state_path()
        gate = self._present(sp)
        self.assertEqual(gate["status"], "awaiting_review")
        self.assertFalse(gate["complete"])
        self.assertEqual(set(gate["stages"].keys()),
                         {"beats", "script", "stills"})
        publish_guard.decide_novel_gate(
            "kahf-1", "beats", "approve", state_path_override=sp)
        publish_guard.decide_novel_gate(
            "kahf-1", "script", "approve", state_path_override=sp)
        gate = publish_guard.decide_novel_gate(
            "kahf-1", "stills", "approve", state_path_override=sp)
        self.assertTrue(gate["complete"])
        self.assertEqual(gate["status"], "ready_to_build")
        self.assertTrue(publish_guard.novel_gate_ready(
            "kahf-1", state_path_override=sp))

    def test_you_pick_means_agent_chooses_and_continues(self):
        """«you pick» تُسجَّل موافقة وكيل وتُكمل البوابة."""
        sp = self._state_path()
        self._present(sp)
        publish_guard.decide_novel_gate(
            "kahf-1", "beats", "you_pick", state_path_override=sp)
        publish_guard.decide_novel_gate(
            "kahf-1", "script", "you_pick", state_path_override=sp)
        gate = publish_guard.decide_novel_gate(
            "kahf-1", "stills", "you_pick", state_path_override=sp)
        self.assertTrue(gate["complete"])
        self.assertEqual(gate["stages"]["beats"]["status"],
                         "approved_by_agent")
        self.assertEqual(gate["stages"]["beats"]["decision"],
                         "you_pick")

    def test_gate_requires_six_stills(self):
        """بوابة البداية ترفض عدد لقطات غير 6."""
        sp = self._state_path()
        with self.assertRaises(ValueError):
            publish_guard.present_novel_gate(
                "kahf-2", ["إيقاع"], "سكربت",
                [self._make_still("one.png")],
                state_path_override=sp)

    def test_gate_page_renders_beats_script_stills(self):
        """صفحة عرض البوابة: إيقاعات + سكربت كامل + 6 لقطات."""
        stills = [self._make_still("page-%d.png" % i)
                  for i in range(1, 7)]
        page = second_review.render_novel_gate_page(
            "kahf-1", ["إيقاع أول", "إيقاع ثان"],
            "سكربت كامل للمراجعة", stills,
            os.path.join(self.dir, "gate"))
        self.assertTrue(os.path.isfile(page))
        with open(page, encoding="utf-8") as fh:
            html_text = fh.read()
        self.assertIn("إيقاع أول", html_text)
        self.assertIn("سكربت كامل للمراجعة", html_text)
        self.assertIn("keyframe-6", html_text)
        self.assertIn("خط الروايات فقط", html_text)

    def test_gate_page_requires_six_stills(self):
        with self.assertRaises(ValueError):
            second_review.render_novel_gate_page(
                "kahf-1", ["إيقاع"], "سكربت",
                [self._make_still("single.png")],
                os.path.join(self.dir, "gate2"))


if __name__ == "__main__":
    unittest.main()
