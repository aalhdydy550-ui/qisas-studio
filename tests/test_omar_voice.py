#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات صوت الراوي عمر محسن (اعتماد 2026-12-17)."""
import os
import tempfile
import unittest
from unittest import mock

from lib import long_narration, omar_voice


class TestOmarVoice(unittest.TestCase):
    def test_pack_missing_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)

    def test_pack_without_consent_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("ref-16k.wav", "prompt.txt"):
                open(os.path.join(tmp, name), "w").close()
            with open(os.path.join(tmp, "consent.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write("own\n")
            with self.assertRaises(omar_voice.OmarVoiceError):
                omar_voice.check_pack(tmp)

    def test_empty_text_refused(self):
        with self.assertRaises(omar_voice.OmarVoiceError):
            omar_voice.synthesize("  ")

    def test_long_narration_accepts_omar_voice(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.wav")
            with mock.patch.object(
                    omar_voice, "synthesize",
                    side_effect=lambda text, out_path=None:
                    open(out_path, "wb").close() or out_path), \
                    mock.patch.object(
                        long_narration, "_resample_to_22050_mono",
                        side_effect=lambda p: p), \
                    mock.patch.object(
                        long_narration, "probe_duration",
                        return_value=1.0):
                result = long_narration.synthesize_long(
                    "جملة واحدة.", out, voice="omar")
            self.assertEqual(result["chunks"][0]["text"],
                             "جملة واحدة.")


if __name__ == "__main__":
    unittest.main()
