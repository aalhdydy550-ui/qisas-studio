#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حقن خيارات yt-dlp من الرابط (تدقيق خفي 2026-12-20)."""
import unittest

from lib import ref_analyzer


class TestUrlGate(unittest.TestCase):
    def test_option_like_url_rejected(self):
        with self.assertRaises(ref_analyzer.RefError):
            ref_analyzer.fetch_metadata("--exec=touch /tmp/pwned")

    def test_non_youtube_rejected(self):
        with self.assertRaises(ref_analyzer.RefError):
            ref_analyzer.download_audio(
                "https://example.com/watch?v=abcdefghijk", "/tmp")


if __name__ == "__main__":
    unittest.main()
