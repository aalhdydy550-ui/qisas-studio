#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات 2026-12-13 (الجزء ب): بوابة الدفع، جودة الصوت،
أرشفة الفيديوهات."""
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import audio_qc
from lib import pre_push_gate as gate
from lib import video_archive as va

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _write(path, text="x\n", mtime=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


class TestPrePushGate(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="gate-test-")
        self.addCleanup(shutil.rmtree, self.td, True)

    def test_changed_since_skips_noise(self):
        old = time.time() - 10000
        _write(os.path.join(self.td, "lib", "a.py"), mtime=old)
        _write(os.path.join(self.td, "lib", "b.py"))
        _write(os.path.join(self.td, "config.yaml"))
        _write(os.path.join(self.td, "runs", "r.json"))
        _write(os.path.join(self.td, "x.log"))
        changed = gate.changed_since(self.td, old + 100)
        self.assertEqual(changed, [os.path.join("lib", "b.py")])

    def test_map_lib_to_importing_and_named_tests(self):
        _write(os.path.join(self.td, "tests", "test_widget.py"),
               "from lib import widget\n")
        _write(os.path.join(self.td, "tests", "test_other.py"),
               "import os\n")
        modules, uncovered = gate.map_tests(
            self.td, [os.path.join("lib", "widget.py")])
        self.assertIn("tests.test_widget", modules)
        self.assertNotIn("tests.test_other", modules)
        for always in gate.ALWAYS_TESTS:
            self.assertIn(always, modules)
        self.assertEqual(uncovered, [])

    def test_map_uncovered_lib_reported(self):
        os.makedirs(os.path.join(self.td, "tests"))
        modules, uncovered = gate.map_tests(
            self.td, [os.path.join("lib", "orphan.py")])
        self.assertEqual(uncovered,
                         [os.path.join("lib", "orphan.py")])
        self.assertIn("tests.test_license_headers", modules)
        self.assertIn("tests.test_help_ar", modules)

    def test_map_test_file_and_studio(self):
        modules, _ = gate.map_tests(
            ROOT, [os.path.join("tests", "test_daily.py"),
                   "studio.py"])
        self.assertIn("tests.test_daily", modules)
        self.assertIn("tests.test_command_schema", modules)

    def test_run_gate_fails_closed(self):
        seen = {}

        def runner(cmd, cwd, env):
            seen["cmd"] = cmd
            return 1

        result = gate.run_gate(self.td, ["studio.py"],
                               runner=runner)
        self.assertFalse(result["ok"])
        self.assertIn("unittest", seen["cmd"])

    def test_marker_roundtrip_and_missing(self):
        marker = os.path.join(self.td, "sub", "marker")
        self.assertIsNone(gate.read_marker(marker))
        gate.write_marker(marker, when=1700000000)
        self.assertAlmostEqual(gate.read_marker(marker),
                               1700000000, delta=2)

    def test_parse_since(self):
        ts = gate.parse_since("2026-12-13 17:34")
        self.assertEqual(
            time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)),
            "2026-12-13 17:34")
        with self.assertRaises(gate.PrePushGateError):
            gate.parse_since("امبارح")


class TestAudioQc(unittest.TestCase):
    def test_healthy_mix_ok(self):
        r = audio_qc.eval_audio_qc(-18.0, -3.0, -20.0, -3.0, [])
        self.assertTrue(r["ok"])
        self.assertEqual(r["level"], "ok")

    def test_clipping_rejected(self):
        r = audio_qc.eval_audio_qc(-10.0, 1.2, -12.0, 0.0, [])
        self.assertFalse(r["ok"])
        self.assertEqual(r["level"], "reject")

    def test_near_silent_rejected(self):
        r = audio_qc.eval_audio_qc(-55.0, -30.0, -50.0, -30.0, [])
        self.assertFalse(r["ok"])

    def test_long_silence_rejected_warn_band(self):
        r = audio_qc.eval_audio_qc(-18.0, -3.0, -20.0, -3.0,
                                   [7.0])
        self.assertFalse(r["ok"])
        r = audio_qc.eval_audio_qc(-18.0, -0.5, -20.0, -0.5,
                                   [3.0])
        self.assertTrue(r["ok"])
        self.assertEqual(r["level"], "warn")

    def test_unmeasured_does_not_break(self):
        r = audio_qc.eval_audio_qc(None, None, None, None, None)
        self.assertIsNone(r["ok"])
        self.assertEqual(r["level"], "unmeasured")

    def test_missing_file_arabic_error(self):
        with self.assertRaises(ValueError):
            audio_qc.measure_audio_qc("/nonexistent/x.mp4")

    @unittest.skipUnless(shutil.which("ffmpeg"), "بلا ffmpeg")
    def test_measure_real_tone(self):
        import subprocess
        td = tempfile.mkdtemp(prefix="audioqc-")
        self.addCleanup(shutil.rmtree, td, True)
        path = os.path.join(td, "tone.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "sine=frequency=440:duration=2",
             "-af", "volume=-18dB", path],
            check=True, timeout=120)
        r = audio_qc.measure_audio_qc(path, duration=2.0)
        self.assertIsNotNone(r["loudness_lufs"])
        self.assertIsNotNone(r["true_peak_dbtp"])
        self.assertNotEqual(r["level"], "reject")


class TestVideoArchive(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="archive-test-")
        self.addCleanup(shutil.rmtree, self.td, True)
        self.root = os.path.join(self.td, "videos")
        self.archive = os.path.join(self.td, "archive")
        old = time.time() - 30 * 86400
        big = os.path.join(self.root, "old-story", "final.mp4")
        os.makedirs(os.path.dirname(big))
        with open(big, "wb") as f:
            f.write(b"\0" * (6 * 1024 * 1024))
        os.utime(big, (old, old))
        recent = os.path.join(self.root, "new.mp4")
        with open(recent, "wb") as f:
            f.write(b"\0" * (6 * 1024 * 1024))
        small_old = os.path.join(self.root, "small.mp4")
        with open(small_old, "wb") as f:
            f.write(b"\0" * 1024)
        os.utime(small_old, (old, old))

    def test_inventory_dry(self):
        report = va.inventory(self.root, older_than_days=14,
                              min_size_mb=5)
        self.assertEqual(report["total_videos"], 3)
        self.assertEqual(report["candidate_count"], 1)
        self.assertEqual(report["candidates"][0]["rel"],
                         os.path.join("old-story", "final.mp4"))
        self.assertGreaterEqual(
            report["candidates"][0]["age_days"], 29)

    def test_archive_and_restore_roundtrip(self):
        report = va.inventory(self.root, older_than_days=14,
                              min_size_mb=5)
        result = va.archive_candidates(report, self.archive)
        self.assertEqual(len(result["moved"]), 1)
        self.assertEqual(result["refused"], [])
        self.assertFalse(os.path.exists(
            os.path.join(self.root, "old-story", "final.mp4")))
        self.assertTrue(os.path.isfile(result["manifest"]))
        back = va.restore_from_manifest(
            result["manifest"], archive_root=self.archive,
            root=self.root)
        self.assertEqual(len(back["restored"]), 1)
        self.assertTrue(os.path.isfile(
            os.path.join(self.root, "old-story", "final.mp4")))

    def test_archive_refuses_existing_destination(self):
        report = va.inventory(self.root, older_than_days=14,
                              min_size_mb=5)
        va.archive_candidates(report, self.archive)
        # أعد إنشاء المصدر وحاول ثانية: الوجهة مشغولة.
        src = os.path.join(self.root, "old-story", "final.mp4")
        with open(src, "wb") as f:
            f.write(b"\0" * (6 * 1024 * 1024))
        old = time.time() - 30 * 86400
        os.utime(src, (old, old))
        report = va.inventory(self.root, older_than_days=14,
                              min_size_mb=5)
        result = va.archive_candidates(report, self.archive)
        self.assertEqual(len(result["moved"]), 0)
        self.assertEqual(len(result["refused"]), 1)
        self.assertTrue(os.path.isfile(src))

    def test_crafted_manifest_outside_roots_refused(self):
        # تدقيق 2026-12-20: بيان مُصاغ كان ينقل أي ملف لأي مكان.
        import json
        secret = os.path.join(self.td, "secret.txt")
        _write(secret, "سر\n")
        manifest = os.path.join(self.td, "manifest.json")
        with open(manifest, "w", encoding="utf-8") as f:
            json.dump({"moved": [{
                "rel": "x.mp4",
                "from": os.path.join(self.td, "stolen.txt"),
                "to": secret}]}, f)
        back = va.restore_from_manifest(
            manifest, archive_root=self.archive, root=self.root)
        self.assertEqual(back["restored"], [])
        self.assertEqual(len(back["refused"]), 1)
        self.assertTrue(os.path.isfile(secret))

    def test_missing_root_arabic(self):
        with self.assertRaises(va.VideoArchiveError):
            va.inventory(os.path.join(self.td, "nope"))


if __name__ == "__main__":
    unittest.main()
