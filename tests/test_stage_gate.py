#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات خط الإنتاج المرحلي مع العينة المعتمدة (lib.stage_gate) — النمط س3.

تعمل بـ `env -u PYTHONNOUSERSITE python3 -m unittest tests.test_stage_gate -v`.
كل البصمات على ملفات مؤقتة صغيرة — لا شبكة ولا أوامر خارجية.
"""

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.stage_gate import PREVIEW_SECONDS, STAGES, StageGate, StageGateError


def _write(tmpdir, name, data):
    path = Path(tmpdir) / name
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return path


def _happy_gate(tmpdir):
    """بوابة أكملت المراحل الأربع الأولى ووصلت إلى حالة render."""
    audio = _write(tmpdir, "audio.wav", b"FAKE-AUDIO-BYTES-20S")
    sample = _write(tmpdir, "preview.mp4", b"FAKE-PREVIEW-20S")
    gate = StageGate()
    gate.run_doctor({"ffmpeg": True, "font": "NotoNaskh", "api_key": True})
    gate.run_validate({"audio": audio, "duration_s": 20, "shots": 6})
    gate.make_preview(sample)
    gate.approve("العينة جيدة — أكمل", {"resolution": "1080x1920", "fps": 30})
    return gate, audio, sample


class TestStageGateHappyPath(unittest.TestCase):
    def test_full_path_five_states_in_order(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            self.assertEqual(gate.state, "render")
            self.assertTrue(gate.approved)
            self.assertEqual(STAGES, ("doctor", "validate", "preview", "approve", "render"))
            gate.render()
            self.assertEqual(gate.state, "render")
            report = gate.report()
            self.assertTrue(report["rendered"])
            self.assertTrue(report["approved"])

    def test_preview_twenty_seconds_partial_inputs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate = StageGate()
            gate.run_doctor({"ffmpeg": True})
            gate.run_validate({"audio": _write(tmpdir, "a.wav", b"x")})
            gate.make_preview(b"partial-sample-bytes")
            report = gate.report()
            self.assertEqual(report["steps"]["preview"]["seconds"], PREVIEW_SECONDS)
            self.assertEqual(report["steps"]["preview"]["seconds"], 20)
            self.assertTrue(report["steps"]["preview"]["partial_inputs"])
            self.assertFalse(report["steps"]["preview"]["complete_film_required"])

    def test_check_approval_valid_after_approve(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            valid, reason = gate.check_approval()
            self.assertTrue(valid)
            self.assertIn("صالحة", reason)


class TestStageGateOrder(unittest.TestCase):
    def test_skip_stage_rejected(self):
        gate = StageGate()
        with self.assertRaises(StageGateError) as ctx:
            gate.run_validate({"audio": b"x"})
        self.assertIn("validate", str(ctx.exception))
        self.assertIn("doctor", str(ctx.exception))
        with self.assertRaises(StageGateError):
            gate.make_preview(b"x")
        with self.assertRaises(StageGateError):
            gate.approve("note")
        with self.assertRaises(StageGateError):
            gate.render()
        self.assertEqual(gate.state, "doctor")

    def test_render_without_approval_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate = StageGate()
            gate.run_doctor({"ffmpeg": True})
            gate.run_validate({"audio": _write(tmpdir, "a.wav", b"x")})
            gate.make_preview(b"sample")
            # في حالة approve: render قبل الاعتماد مرفوض ويسمّي الحالتين.
            with self.assertRaises(StageGateError) as ctx:
                gate.render()
            self.assertIn("approve", str(ctx.exception))
            self.assertIn("render", str(ctx.exception))
            self.assertEqual(gate.state, "approve")


class TestStageGateInvalidation(unittest.TestCase):
    def test_sample_change_invalidates_approval(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            gate.replace_preview(b"CHANGED-SAMPLE-BYTES")
            valid, reason = gate.check_approval()
            self.assertFalse(valid)
            self.assertIn("العينة", reason)
            self.assertEqual(gate.state, "preview")
            self.assertFalse(gate.approved)
            with self.assertRaises(StageGateError):
                gate.render()

    def test_settings_change_invalidates_approval(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            gate.update_settings({"resolution": "720x1280", "fps": 30})
            valid, reason = gate.check_approval()
            self.assertFalse(valid)
            self.assertIn("إعدادات", reason)
            self.assertEqual(gate.state, "preview")
            with self.assertRaises(StageGateError):
                gate.render()

    def test_render_recomputes_and_invalidates(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            gate.replace_preview(b"tampered")
            # render نفسها تكتشف التغيير وتبطل الموافقة دون check_approval مسبق.
            with self.assertRaises(StageGateError) as ctx:
                gate.render()
            self.assertIn("العينة", str(ctx.exception))
            self.assertEqual(gate.state, "preview")

    def test_reapprove_after_invalidation_allows_render(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            gate.replace_preview(b"new-sample-v2")
            self.assertFalse(gate.check_approval()[0])
            # الحالة عادت إلى preview: عينة جديدة ثم اعتماد جديد ثم إنتاج.
            gate.make_preview(b"new-sample-v2")
            gate.approve("اعتماد العينة الجديدة", {"resolution": "1080x1920", "fps": 30})
            gate.render()
            self.assertTrue(gate.report()["rendered"])

    def test_later_scenes_only_do_not_invalidate(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            gate.add_later_scenes([{"shot": 7, "text": "مشهد لاحق"}])
            valid, _ = gate.check_approval()
            self.assertTrue(valid)
            self.assertEqual(gate.state, "render")
            gate.render()
            report = gate.report()
            self.assertTrue(report["approved"])
            self.assertTrue(report["rendered"])
            # بصمة اللقطات اللاحقة منفصلة عن بصمة العينة.
            self.assertNotEqual(
                report["later_scenes_hash"], report["preview_hash"]
            )
            self.assertIn(
                "later_scenes", report["steps"]["render"]["hashes"]
            )

    def test_later_scenes_before_approve_also_allowed(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate = StageGate()
            gate.run_doctor({"ffmpeg": True})
            gate.run_validate({"audio": _write(tmpdir, "a.wav", b"x")})
            gate.make_preview(b"sample")
            gate.add_later_scenes([{"shot": 7}])
            gate.approve("ok", {})
            gate.render()
            self.assertTrue(gate.report()["rendered"])


class TestStageGateDeterminismAndReport(unittest.TestCase):
    def test_fingerprints_deterministic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sample = _write(tmpdir, "p.mp4", b"SAMPLE")
            audio = _write(tmpdir, "a.wav", b"AUDIO")

            def build():
                gate = StageGate()
                gate.run_doctor({"ffmpeg": True, "font": "NotoNaskh"})
                gate.run_validate({"audio": audio, "shots": 6})
                gate.make_preview(sample)
                gate.approve("note", {"fps": 30})
                gate.render()
                return gate.report()

            first, second = build(), build()
            self.assertEqual(first, second)
            self.assertEqual(
                first["steps"]["preview"]["hashes"]["sample"],
                hashlib.sha256(b"SAMPLE").hexdigest(),
            )

    def test_file_content_hash_not_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            first = _write(tmpdir, "a.bin", b"same-content")
            second = _write(tmpdir, "b.bin", b"same-content")
            gate = StageGate()
            gate.run_doctor({"f": first})
            gate.run_validate({"g": second})
            report = gate.report()
            self.assertEqual(
                report["steps"]["doctor"]["hashes"]["f"],
                report["steps"]["validate"]["hashes"]["g"],
            )

    def test_report_covers_every_step_with_hashes(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate, _, _ = _happy_gate(tmpdir)
            gate.render()
            report = gate.report()
            for step in ("doctor", "validate", "preview", "approve", "render"):
                self.assertIn(step, report["steps"])
                self.assertEqual(report["steps"][step]["status"], "ok")
                self.assertIn("hashes", report["steps"][step])
                self.assertTrue(report["steps"][step]["hashes"])
            self.assertEqual(
                report["approval"]["sample_hash"],
                report["steps"]["preview"]["hashes"]["sample"],
            )
            self.assertEqual(report["approval"]["note"], "العينة جيدة — أكمل")
            self.assertTrue(report["approval"]["valid"])

    def test_missing_file_fails_closed(self):
        gate = StageGate()
        gate.run_doctor({"ffmpeg": True})
        with self.assertRaises(FileNotFoundError):
            gate.run_validate({"audio": Path("/nonexistent/nope.wav")})


if __name__ == "__main__":
    unittest.main()
