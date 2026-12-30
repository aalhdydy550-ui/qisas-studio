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


class TestSpeculativeAndFrameQc(unittest.TestCase):
    def test_negative_prompt_and_start_end_frames_every_shot(self):
        plan = c.build_shot_list(segments=_segments(),
                                 title="قصة")
        for shot in plan["shots"]:
            self.assertIn(c.NEGATIVE_PROMPT, shot["prompt_en"])
            self.assertTrue(shot["start_frame"].endswith(
                "_start.png"))
            self.assertTrue(shot["end_frame"].endswith("_end.png"))
            self.assertIn("video", shot["reference_limits"])
            self.assertIn("audio", shot["reference_limits"])

    def test_cheap_guess_verified_deterministically_in_parallel(self):
        plan = c.build_shot_list(segments=_segments(),
                                 title="قصة")
        self.assertEqual(plan["speculative"]["verification"],
                         "deterministic_parallel")
        self.assertGreaterEqual(
            plan["speculative"]["candidates_tried"], 2)
        self.assertEqual(plan["speculative"]["accepted_index"], 0)

    def test_failed_verification_rejects_guess(self):
        bad = c.build_shot_list(segments=_segments(), title="قصة")
        bad["shots"][0]["prompt_en"] = "no negative prompt here"
        verdict = c.verify_shot_list_deterministic(bad)
        self.assertFalse(verdict["ok"])
        outcome = c.speculative_verify([bad])
        self.assertIsNone(outcome["accepted"])
        self.assertEqual(outcome["rejected"], 1)

    def test_speculative_choice_deterministic_by_order(self):
        good = c.build_shot_list(segments=_segments(), title="قصة")
        bad = {"shots": []}
        outcome = c.speculative_verify([bad, good, good])
        self.assertEqual(outcome["accepted_index"], 1)
        self.assertEqual(outcome["candidates_tried"], 3)

    def test_frame_quality_gate_count_and_threshold(self):
        ok = c.frame_quality_gate([0.9, 0.85, 0.95, 0.9, 0.82])
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["frames_examined"], 5)
        self.assertEqual(ok["acceptance_threshold"], 0.80)
        few = c.frame_quality_gate([0.99, 0.99])
        self.assertFalse(few["ok"])
        self.assertEqual(few["frames_examined"], 2)
        weak = c.frame_quality_gate([0.9, 0.1, 0.1, 0.1, 0.1])
        self.assertFalse(weak["ok"])
        self.assertFalse(c.frame_quality_gate(
            [0.9, 0.9, 0.9, 0.9, "bad"])["ok"])
        qc = c.qc_gate(
            {"duration": 56, "width": 720, "height": 1280,
             "sample_rate": 48000, "channels": 2},
            frame_scores=[0.9] * 5)
        self.assertTrue(qc["ok"])
        qc_bad = c.qc_gate(
            {"duration": 56, "width": 720, "height": 1280,
             "sample_rate": 48000, "channels": 2},
            frame_scores=[0.9] * 2)
        self.assertFalse(qc_bad["ok"])


class SentenceFilmGateTests(unittest.TestCase):
    def test_sentence_expands_to_independent_scenes(self):
        scenes = [{"place": "قرية", "characters": "طفلان",
                   "action": "يساعد صديقه"}] * 3
        ok = c.sentence_to_film_gate("طفل يساعد صديقه",
                                     scenes, 20)
        self.assertTrue(ok["ok"])
        self.assertFalse(c.sentence_to_film_gate(
            "جملة", scenes[:1], 20)["ok"])
        self.assertFalse(c.sentence_to_film_gate(
            "جملة", scenes, 60)["ok"])
        bad = [dict(scenes[0], action="")] + scenes[1:]
        self.assertFalse(c.sentence_to_film_gate(
            "جملة", bad, 20)["ok"])

    def test_first_output_needs_full_review(self):
        full = {"hands": True, "faces": True,
                "lip_sync": True, "continuity": True}
        self.assertTrue(c.first_output_gate(2, full)["ok"])
        self.assertFalse(c.first_output_gate(1, {})["ok"])
        self.assertFalse(c.first_output_gate(
            1, dict(full, hands="yes"))["ok"])

    def test_rights_gate_fail_closed(self):
        self.assertTrue(c.film_rights_gate(
            "Flow", True, False, True)["ok"])
        self.assertFalse(c.film_rights_gate(
            "Flow", None, False, True)["ok"])
        self.assertFalse(c.film_rights_gate(
            "Seedance", True, True, True)["ok"])
        self.assertFalse(c.film_rights_gate(
            "Flow", True, False, True,
            voice="generated")["ok"])
