#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات قرارات صيغة 2026-12-13: بطاقة نهاية بخيارين،
موسيقى مولّدة محليًا، بوابة موافقة مبلغ قبل التوليد المدفوع."""
import os
import shutil
import subprocess
import tempfile
import unittest
import wave

from lib import daily
from lib import format_decisions as fd

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _tiny_video(path, seconds=6):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i",
         "color=c=0x201810:s=720x1280:r=30:d=%d" % seconds,
         "-f", "lavfi", "-i",
         "sine=frequency=220:sample_rate=44100:d=%d" % seconds,
         "-c:v", "libx264", "-preset", "ultrafast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path],
        check=True, capture_output=True)


class TestPaidGate(unittest.TestCase):
    def test_no_approval_blocks(self):
        with self.assertRaises(fd.FormatDecisionError) as ctx:
            fd.require_paid_approval("خدمة-توليد", 5, "USD")
        self.assertIn("بلا تأكيد مبلغ", str(ctx.exception))

    def test_approved_amount_covers(self):
        out = fd.require_paid_approval("خدمة", 5, "USD",
                                       approved_amount=5)
        self.assertTrue(out["approved"])

    def test_approved_amount_short_blocks(self):
        with self.assertRaises(fd.FormatDecisionError):
            fd.require_paid_approval("خدمة", 6, "USD",
                                     approved_amount=5)

    def test_free_passes_without_approval(self):
        out = fd.require_paid_approval("محلي", 0)
        self.assertTrue(out["approved"])

    def test_governance_cap_breach_blocks(self):
        with self.assertRaises(fd.FormatDecisionError) as ctx:
            fd.require_paid_approval(
                "خدمة", 5, "USD", approved_amount=10,
                entries=[{"ts": 1000, "amount": 8,
                          "bot": "خدمة"}],
                caps={"day": 10}, now=1000)
        self.assertIn("تتجاوز حد", str(ctx.exception))

    def test_veo_lite_within_daily_cap_passes(self):
        out = fd.veo_lite_gate(50)
        self.assertTrue(out["approved"])
        out = fd.veo_lite_gate(10, spent_today=40)
        self.assertTrue(out["approved"])

    def test_veo_over_cap_blocks_without_approval(self):
        with self.assertRaises(fd.FormatDecisionError):
            fd.veo_lite_gate(120)
        with self.assertRaises(fd.FormatDecisionError):
            fd.veo_lite_gate(20, spent_today=40)

    def test_veo_over_cap_with_explicit_approval_passes(self):
        out = fd.veo_lite_gate(120, approved_units=120)
        self.assertTrue(out["approved"])


class TestDilemmaParse(unittest.TestCase):
    def test_parse_options(self):
        self.assertEqual(
            fd.parse_dilemma_options(
                "اكتب 1 أو 2: 1 = يسامح، 2 = ينتقم"),
            ("يسامح", "ينتقم"))

    def test_free_question_no_invention(self):
        self.assertIsNone(
            fd.parse_dilemma_options("لو كنت مكانه تعمل إيه؟"))
        self.assertIsNone(fd.parse_dilemma_options(""))


class TestGeneratedMusic(unittest.TestCase):
    def test_wav_generated_locally(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "music.wav")
            result = fd.generate_music_wav(out, duration_seconds=2)
            self.assertTrue(result["generated_locally"])
            with wave.open(out) as wav:
                self.assertEqual(wav.getframerate(), 44100)
                self.assertAlmostEqual(
                    wav.getnframes() / wav.getframerate(), 2.0,
                    delta=0.05)

    def test_deterministic_same_seed(self):
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "a.wav")
            b = os.path.join(td, "b.wav")
            fd.generate_music_wav(a, duration_seconds=1, seed=3)
            fd.generate_music_wav(b, duration_seconds=1, seed=3)
            with open(a, "rb") as fh:
                data_a = fh.read()
            with open(b, "rb") as fh:
                self.assertEqual(data_a, fh.read())


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe غير متاح")
class TestEndCardAndMix(unittest.TestCase):
    def test_end_card_removed_raises(self):
        # حذف نهائي 2026-12-17: لا بطاقة معضلة تُبنى أبدًا.
        with self.assertRaises(fd.FormatDecisionError):
            fd.append_end_card("in.mp4", "يسامح", "ينتقم",
                               "out.mp4", seconds=2)
        with self.assertRaises(fd.FormatDecisionError):
            fd.render_end_card_image("يسامح", "ينتقم", "c.png")

    def test_mix_music_keeps_duration(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "in.mp4")
            out = os.path.join(td, "out.mp4")
            _tiny_video(video, seconds=4)
            result = fd.mix_generated_music(video, out)
            self.assertTrue(result["generated_locally"])
            self.assertAlmostEqual(result["duration_seconds"], 4.0,
                                   delta=0.6)

    def test_apply_format_decisions_full(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "in.mp4")
            out = os.path.join(td, "final.mp4")
            _tiny_video(video, seconds=6)
            result = fd.apply_format_decisions(
                video, out,
                question="اكتب 1 أو 2: 1 = يسامح، 2 = ينتقم")
            self.assertEqual(result["output"], out)
            # البطاقة محذوفة ولو وُجد خيارا معضلة في السؤال؛
            # الموسيقى على المدة كلها والمدة لا تتغير.
            self.assertIsNone(result["end_card"])
            self.assertIsNotNone(result["generated_music"])
            self.assertEqual(result["warnings"], [])
            self.assertAlmostEqual(
                result["generated_music"]["duration_seconds"],
                6.0, delta=0.6)

    def test_apply_without_options_no_card_no_warning(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "in.mp4")
            out = os.path.join(td, "final.mp4")
            _tiny_video(video, seconds=4)
            result = fd.apply_format_decisions(
                video, out, question="سؤال حر؟")
            self.assertIsNone(result["end_card"])
            self.assertEqual(result["warnings"], [])


class TestDailyWiring(unittest.TestCase):
    def _plan(self, td, total_units):
        return {
            "slot": "morning",
            "story": {"number": 999, "title": "اختبار",
                      "note": "", "parts": 1},
            "path": "veo", "path_reason": "اختبار",
            "video": os.path.join(td, "v.mp4"),
            "video_ready": False, "ready": True,
            "slug": "test", "project": None, "reason": "",
            "title": "اختبار", "caption": "كابشن",
            "question": "", "first_comment": "تعليق",
            "scene_plan": {"total_units": total_units,
                           "slug": "test", "scenes": []},
        }

    def test_daily_veo_over_cap_blocked_before_spend(self):
        with tempfile.TemporaryDirectory() as td:
            spent = []
            rc, result = daily.execute_daily(
                {}, self._plan(td, 120),
                produce_fn=lambda *a: 0,
                check_fn=lambda v: {"passed": True},
                thumbnail_fn=lambda *a: "t.jpg",
                publish_fn=lambda *a: 0,
                runs_dir=td, auto_approve=True,
                record_spend_fn=lambda u: spent.append(u),
                idempotency_store=False)
            self.assertEqual(rc, 1)
            self.assertFalse(result["steps"]["paid_gate"]
                             ["approved"])
            self.assertEqual(spent, [])

    def test_daily_veo_within_cap_passes_gate(self):
        with tempfile.TemporaryDirectory() as td:
            spent = []
            rc, result = daily.execute_daily(
                {}, self._plan(td, 50),
                produce_fn=lambda *a: 0,
                check_fn=lambda v: {"passed": True},
                thumbnail_fn=lambda *a: "t.jpg",
                publish_fn=lambda *a: 0,
                runs_dir=td, auto_approve=True,
                record_spend_fn=lambda u: spent.append(u) or 0,
                idempotency_store=False)
            # مسار Veo بلا فيديو جاهز يتوقف عند needs-flow بعد
            # البوابة والموافقة والخصم — البوابة نفسها مرّت.
            self.assertTrue(result["steps"]["paid_gate"]
                            ["approved"])
            self.assertEqual(spent, [50])



class TestPaidGateFinite(unittest.TestCase):
    """تدقيق 2026-12-20: NaN/Inf/سالب كان يمرّ معتمدًا."""

    def test_nan_inf_negative_rejected(self):
        for args in [
                ("svc", 100, float("nan")),
                ("svc", float("inf"), float("inf")),
                ("svc", -5, 100)]:
            with self.assertRaises(fd.FormatDecisionError):
                fd.require_paid_approval(
                    args[0], args[1], approved_amount=args[2])

    def test_veo_negative_and_inf_cap_rejected(self):
        for kwargs in [
                dict(total_units=1000, daily_cap=50,
                     spent_today=-1000),
                dict(total_units=100000,
                     daily_cap=float("inf")),
                dict(total_units=-1000, daily_cap=50,
                     spent_today=1000)]:
            with self.assertRaises(fd.FormatDecisionError):
                fd.veo_lite_gate(**kwargs)

if __name__ == "__main__":
    unittest.main()
