#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import dialect_video_platform_patterns as m


class TestClaimGate(unittest.TestCase):
    def test_unnamed_platform_unverified(self):
        r = m.platform_claim_gate(None, None, None, None, None, None)
        self.assertFalse(r["ok"])
        self.assertIn("name", r["missing"])
        self.assertIn("commercial_rights", r["missing"])

    def test_fully_documented(self):
        r = m.platform_claim_gate(
            "منصة", "https://example.invalid", "3/day", False,
            True, True)
        self.assertTrue(r["ok"])


class TestScenes(unittest.TestCase):
    def test_phrase_per_scene(self):
        r = m.idea_to_scenes_plan(["أ", "ب"], True,
                                  ["generated", "licensed"])
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["scenes"]), 2)

    def test_hook_gate_blocks(self):
        self.assertFalse(m.idea_to_scenes_plan(
            ["أ"], False, ["generated"])["ok"])

    def test_missing_source_blocks(self):
        self.assertFalse(m.idea_to_scenes_plan(
            ["أ", "ب"], True, ["generated"])["ok"])


class TestTemplate(unittest.TestCase):
    def test_cards_vertical_scaled(self):
        r = m.template_route("cards", 720, 1280, "below_picture")
        self.assertTrue(r["ok"])
        self.assertEqual(r["safe_bottom_px"], 187)

    def test_top_caption_rejected(self):
        self.assertFalse(m.template_route(
            "bold", 1080, 1920, "top")["ok"])

    def test_landscape_rejected(self):
        self.assertFalse(m.template_route(
            "story", 1920, 1080, "below_picture")["ok"])


class TestVoice(unittest.TestCase):
    def test_dialect_tts_rejected(self):
        self.assertFalse(m.dialect_voice_gate(
            "sudanese_tts", -26, False)["ok"])

    def test_omar_music_under(self):
        self.assertTrue(m.dialect_voice_gate(
            "omar_original", -26, False)["ok"])

    def test_music_off_allowed(self):
        self.assertTrue(m.dialect_voice_gate(
            "omar_original", None, True)["ok"])


class TestLibrary(unittest.TestCase):
    def test_states_and_download(self):
        r = m.render_library_plan(
            [{"id": "a", "state": "ready"},
             {"id": "b", "state": "failed"}])
        self.assertTrue(r["ok"])
        self.assertTrue(r["entries"][0]["downloadable"])
        self.assertEqual(r["entries"][1]["next_state"], "queued")

    def test_bad_state(self):
        self.assertFalse(m.render_library_plan(
            [{"id": "a", "state": "lost"}])["ok"])


class TestBrowserOnly(unittest.TestCase):
    def test_ok(self):
        self.assertTrue(m.browser_only_gate(
            False, "user_own_step", True)["ok"])

    def test_registering_for_him_rejected(self):
        self.assertFalse(m.browser_only_gate(
            False, "assistant", True)["ok"])


class TestPlan(unittest.TestCase):
    def test_plan_shape(self):
        r = m.plan_dialect_video_platform_patterns()
        self.assertTrue(r["ok"])
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertEqual(len(r["gates"]), 6)
        self.assertFalse(r["gates"][0]["ok"])


if __name__ == "__main__":
    unittest.main()
