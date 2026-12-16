#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import foss_kit as fk


class TestFossKit(unittest.TestCase):
    def setUp(self):
        self.cat = [
            fk.entry("SmartTube", "android", "video", "GPL-3.0", 20000,
                     "1.0", "https://github.com/example/smarttube"),
            fk.entry("Editor", "linux", "text", "MIT", 500,
                     "2.0", "https://github.com/example/editor"),
        ]

    def test_entry_rejects_unknown_os(self):
        with self.assertRaises(ValueError):
            fk.entry("X", "amiga", "video")

    def test_filter_os(self):
        self.assertEqual(len(fk.filter_catalog(self.cat, os_name="android")), 1)

    def test_filter_keyword(self):
        self.assertEqual(len(fk.filter_catalog(self.cat, keyword="smart")), 1)

    def test_score_bounds(self):
        s = fk.score(self.cat[0], days_since_release=10)
        self.assertTrue(0 <= s <= 100)

    def test_gate_clean(self):
        self.assertEqual(fk.gate(self.cat[0], static_checked=True), [])

    def test_gate_cookies_rejected(self):
        self.assertTrue(any("كوكيز" in r for r in
                            fk.gate(self.cat[0], needs_cookies=True,
                                    static_checked=True)))

    def test_gate_no_license(self):
        e = fk.entry("Y", "linux", "utility")
        self.assertTrue(fk.gate(e, static_checked=True))

    def test_listing_badges_eligible(self):
        e = fk.entry("a/b", "android", "video", "MIT", 400)
        self.assertEqual(fk.listing_badges(e), [])

    def test_listing_badges_missing(self):
        e = fk.entry("a/b", "linux", "dev", "", 10)
        b = fk.listing_badges(e, has_release=False, has_icon=False)
        self.assertEqual(len(b), 4)

    def test_pick_asset_skips_junk(self):
        assets = ["app-debug.apk", "checksums.txt", "app-1.0.apk",
                  "source.tar.gz"]
        self.assertEqual(fk.pick_asset(assets, "android"), "app-1.0.apk")
        self.assertIsNone(fk.pick_asset(assets, "windows"))

    def test_install_command_safe(self):
        self.assertEqual(fk.install_command("pip", "yt-dlp"),
                         "pip install yt-dlp")
        with self.assertRaises(ValueError):
            fk.install_command("pip", "x; rm -rf /")
        with self.assertRaises(ValueError):
            fk.install_command("curl", "x")

    def test_moderation_order_labels_and_blocks(self):
        cat = [fk.entry("dev/a", "linux", "dev", "MIT", 900),
               fk.entry("bad/b", "linux", "dev", "MIT", 900),
               fk.entry("dev/c", "linux", "dev", "MIT", 900)]
        out = fk.moderation_order(cat, sponsored=("dev/c",),
                                  blocked_devs=("bad",))
        self.assertEqual([e["name"] for e in out], ["dev/c", "dev/a"])
        self.assertEqual(out[0]["label"], "مموَّل")

    def test_seo_metadata(self):
        m = fk.seo_metadata(self.cat[0], "https://example.com")
        self.assertEqual(m["json_ld"]["@type"], "SoftwareApplication")
        self.assertIn("/app/", m["canonical"])

    def test_snapshot_plan_no_token_runtime(self):
        self.assertIn("صفر", fk.snapshot_plan()["runtime"])

    def test_line_shortlist(self):
        self.assertTrue(fk.line_shortlist())
        self.assertEqual(len(fk.line_shortlist("تفريغ")), 1)

    def test_refresh_plan(self):
        self.assertEqual(fk.refresh_plan(self.cat)["total"], 2)


if __name__ == "__main__":
    unittest.main()
