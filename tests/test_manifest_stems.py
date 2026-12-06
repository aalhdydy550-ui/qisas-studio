#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تسجيل مسار السرد في بيان المصدر — إصلاح المنسّق لفجوة W4.

بيان الإنتاج (run_dir/manifest.json) يحمل «narration» مسارًا
نسبيًا (assets/audio/narration-full.wav)؛ و`_write_assemble_manifest`
كان يهمله فلا يسجّل البيان الجانبي أي stem — فكان أمر `redub`
يرفض فيديوهات الاستوديو نفسها. هنا: يُسجَّل المسار مطلقًا
في `narration.file` متى وُجد الملف؛ وبلا ملف لا يُسجَّل شيء.
"""
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio as studio_mod
from lib import manifest as manifest_lib
from lib import redub as redub_lib

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
NEED_MEDIA = unittest.skipUnless(
    FFMPEG and FFPROBE, "ffmpeg/ffprobe غائبان — بيئة CI")


def _run(cmd, timeout=120):
    subprocess.run(cmd, check=True, timeout=timeout,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def _write_wav(path, seconds=2.0, freq=440.0, rate=22050):
    frames = b"".join(
        struct.pack("<h", int(12000 * math.sin(
            2 * math.pi * freq * i / rate)))
        for i in range(int(seconds * rate)))
    with open(path, "wb") as fh:
        fh.write(b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
                 b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate,
                                       rate * 2, 2, 16)
                 + b"data" + struct.pack("<I", len(frames)) + frames)


@NEED_MEDIA
class TestAssembleManifestStems(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.run_dir = os.path.join(self.dir, "run")
        os.makedirs(os.path.join(self.run_dir, "assets", "audio"))
        self.narr_path = os.path.join(
            self.run_dir, "assets", "audio", "narration-full.wav")
        _write_wav(self.narr_path, seconds=4.0)
        self.video = os.path.join(self.dir, "scene1.mp4")
        _run([FFMPEG, "-v", "error", "-f", "lavfi",
              "-i", "testsrc=duration=4:size=720x1280:rate=30",
              "-i", self.narr_path, "-c:v", "libx264", "-pix_fmt",
              "yuv420p", "-c:a", "aac", "-shortest", self.video])
        with open(os.path.join(self.run_dir, "manifest.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({
                "hook": "هوك اختبار",
                "full_text": "نص القصة",
                "narration": "assets/audio/narration-full.wav",
                "narration_duration": 4.0,
                "phrases": [{"start": 0.0, "end": 4.0, "text": "نص"}],
            }, fh, ensure_ascii=False)

    def tearDown(self):
        self.tmp.cleanup()

    def test_narration_file_recorded_absolute(self):
        path = studio_mod._write_assemble_manifest(
            {}, self.run_dir, "عنوان", self.video, backend="mlt")
        self.assertIsNotNone(path)
        man = manifest_lib.load_manifest(self.video)
        self.assertEqual(man["narration"]["file"], self.narr_path)
        self.assertTrue(os.path.isabs(man["narration"]["file"]))

    def test_missing_narration_file_records_nothing(self):
        os.remove(self.narr_path)
        path = studio_mod._write_assemble_manifest(
            {}, self.run_dir, "عنوان", self.video, backend="mlt")
        self.assertIsNotNone(path)
        man = manifest_lib.load_manifest(self.video)
        self.assertNotIn("file", man["narration"])

    def test_redub_accepts_assembled_video(self):
        studio_mod._write_assemble_manifest(
            {}, self.run_dir, "عنوان", self.video, backend="mlt")
        new_narr = os.path.join(self.dir, "new-narration.wav")
        _write_wav(new_narr, seconds=4.0, freq=660.0)
        out = redub_lib.redub(self.video, new_narr)
        self.assertTrue(os.path.isfile(out))
        self.assertTrue(out.endswith(".redub.mp4"))


if __name__ == "__main__":
    unittest.main()
