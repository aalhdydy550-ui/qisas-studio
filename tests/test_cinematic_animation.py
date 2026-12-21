# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import tempfile
import unittest
from unittest import mock

from lib import cinematic_animation as c


def _segments(count=14, each=4.0):
    return [{
        "start": i * each,
        "end": (i + 1) * each,
        "text": "عبارة %d" % (i + 1),
    } for i in range(count)]


class TestCinematicAnimation(unittest.TestCase):
    def test_shot_list_from_measured_segments(self):
        plan = c.build_shot_list(
            segments=_segments(), title="قصة اختبار")
        self.assertEqual(plan["source"], "measured_segments")
        self.assertEqual(plan["total_seconds"], 56.0)
        self.assertGreaterEqual(plan["shot_count"], 7)
        self.assertEqual(plan["shots"][0]["beat"], "hook")
        self.assertEqual(plan["shots"][-1]["beat"], "moral")
        self.assertEqual(plan["crash_zoom_count"], 1)
        for shot in plan["shots"]:
            self.assertIn("cinematic film shot",
                          shot["prompt_en"])
            self.assertEqual(
                shot["caption_rule"],
                "bottom_only_85_16_percent")

    def test_shot_list_from_scene_plan(self):
        scene_plan = {"scenes": [
            {"prompt": "مشهد %d" % i} for i in range(1, 6)]}
        plan = c.build_shot_list(
            scene_plan=scene_plan, title="قصة")
        self.assertEqual(plan["shot_count"], 5)
        self.assertEqual(plan["total_seconds"], 56.0)
        self.assertEqual(
            [shot["beat"] for shot in plan["shots"]],
            ["hook", "second_beat", "escalation",
             "reveal", "moral"])

    def test_invalid_segments_rejected(self):
        with self.assertRaises(ValueError):
            c.build_shot_list(segments=[
                {"start": 0, "end": 0, "text": "x"}])
        with self.assertRaises(ValueError):
            c.build_shot_list(segments=[
                {"start": 0, "end": 5, "text": "x"},
                {"start": 4, "end": 8, "text": "y"}])
        with self.assertRaises(ValueError):
            c.build_shot_list(segments=[
                {"start": 0, "end": float("nan"),
                 "text": "x"}])

    def test_allocation_reserves_flow_for_evening(self):
        evening = c.allocation("evening")
        morning = c.allocation("morning")
        top = c.allocation("top_shorts")
        self.assertEqual(evening["generated_clip_budget"], 5)
        self.assertEqual(morning["generated_clip_budget"], 0)
        self.assertTrue(morning["reserve_for_evening"])
        self.assertEqual(top["generated_clip_budget"], 0)
        with self.assertRaises(ValueError):
            c.allocation("night")
        with self.assertRaises(ValueError):
            c.allocation("evening", clips_available=6)

    def test_assembly_manifest_coverage_and_fallback(self):
        shot_list = c.build_shot_list(segments=_segments())
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for i in range(5):
                path = os.path.join(tmp, "clip%d.mp4" % i)
                with open(path, "wb") as handle:
                    handle.write(b"x")
                paths.append(path)
            with mock.patch.object(
                    c._free_motion, "check_clip",
                    return_value={"ok": True,
                                  "duration": 8.0,
                                  "width": 720,
                                  "height": 1280}):
                manifest = c.assembly_manifest(
                    shot_list, clip_paths=paths)
        self.assertEqual(len(manifest["generated_shots"]), 5)
        self.assertGreaterEqual(
            manifest["animated_coverage"], 0.60)
        self.assertTrue(manifest["film_like_ready"])
        self.assertFalse(manifest["blocks_publishing"])
        self.assertTrue(manifest["missing_shots"])

    def test_assembly_missing_clips_never_blocks(self):
        shot_list = c.build_shot_list(segments=_segments())
        manifest = c.assembly_manifest(shot_list)
        self.assertEqual(manifest["animated_coverage"], 0)
        self.assertFalse(manifest["film_like_ready"])
        self.assertFalse(manifest["blocks_publishing"])
        self.assertIn("النشر لا يتوقف",
                      manifest["detail_ar"])

    def test_continuity_voice_rules(self):
        omar = c.continuity_bible(
            {"narration": {"voice": "omar"}}, "قصة")
        self.assertIn("omar_original", omar["voice"])
        self.assertIn("no_clone", omar["voice"])
        piper = c.continuity_bible(
            {"narration": {"voice": "piper"}}, "قصة")
        self.assertIn("piper", piper["voice"])
        self.assertEqual(
            omar["reference_rule"],
            "frozen_asset_only_never_generated_output")

    def test_daily_plan_and_disabled(self):
        plan = c.plan_cinematic_animation(
            cfg={"narration": {"voice": "omar"}},
            title="قصة", slot="evening",
            segments=_segments())
        self.assertEqual(plan["mode"], "cinematic_animation")
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertEqual(
            plan["allocation"]["generated_clip_budget"], 5)
        self.assertIn("local_zoom_pan_parallax_as_character_motion",
                      plan["rejected"])
        text = c.manifest_json(plan)
        self.assertIn("cinematic_animation_plan", text)
        disabled = c.plan_cinematic_animation(
            cfg={"motion": {"cinematic_enabled": False}})
        self.assertEqual(disabled["mode"], "still")
        self.assertTrue(disabled["fallback"])

    def test_qc_gate_measured_and_unmeasured(self):
        self.assertFalse(c.qc_gate()["measured"])
        manifest = {"animated_coverage": 0.75,
                    "hook_animated": True,
                    "reveal_animated": True}
        ok = c.qc_gate(
            {"duration": 56, "width": 720, "height": 1280,
             "sample_rate": 48000, "channels": 2},
            manifest)
        self.assertTrue(ok["ok"])
        bad = c.qc_gate(
            {"duration": 56, "width": 720, "height": 1280,
             "sample_rate": 96000, "channels": 1},
            manifest)
        self.assertFalse(bad["ok"])


if __name__ == "__main__":
    unittest.main()
