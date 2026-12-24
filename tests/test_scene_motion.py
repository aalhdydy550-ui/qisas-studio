#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حركة كاميرا المشاهد (2026-12-17)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import mlt_stage, scene_motion  # noqa: E402


class TestSceneMotion(unittest.TestCase):
    def test_plan_varied_and_interrupts(self):
        plan = scene_motion.plan_motion(
            [2.0, 7.0, 4.0, 3.0],
            ["هوك؟", "خلفية طويلة", "تصعيد؟", "عبرة"])
        moves = [s["move"] for s in plan["scenes"]]
        self.assertEqual(moves[0], "punch_in")
        self.assertEqual(moves[-1], "zoom_out")
        self.assertGreater(len(set(moves)), 2)
        long_scene = plan["scenes"][1]
        self.assertGreater(len(long_scene["subshots"]), 1)
        for sub in long_scene["subshots"]:
            self.assertLessEqual(sub["duration"], 5.2)

    def test_filter_strong_eased(self):
        f = scene_motion.ffmpeg_filter("punch_in", 3.0)
        self.assertIn("zoompan", f)
        self.assertIn("0.20*min", f)  # دفع واضح لا 0.08
        self.assertIn("1440:2560", f)
        pan = scene_motion.ffmpeg_filter("pan_left", 4.0)
        self.assertIn("0.85-0.70", pan)
        with self.assertRaises(scene_motion.MotionError):
            scene_motion.ffmpeg_filter("spin", 3.0)

    def test_auto_moments_strong_no_hold(self):
        moments = scene_motion.auto_moments(
            5, ["هوك؟", "أ", "ب؟", "ج", "عبرة"])
        self.assertEqual(len(moments), 5)
        self.assertTrue(all(m["moment"] != "vulnerable"
                            for m in moments))
        self.assertGreaterEqual(moments[0]["zoom_to"], 1.2)

    def test_daily_line_still_no_motion_wiring(self):
        # إلغاء التحرك 2026-12-17: الخط اليومي صور ثابتة —
        # لا auto_moments في التجميع ولا plan_motion في اليومي،
        # وبناء MLT بلا moments بلا أي فلتر حركة.
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "studio.py"),
                  encoding="utf-8") as fh:
            self.assertNotIn("auto_moments", fh.read())
        with open(os.path.join(root, "lib", "daily.py"),
                  encoding="utf-8") as fh:
            daily_src = fh.read()
        # plan_motion وحدها (تحريك محلي) ممنوعة؛ بوابة إخراج
        # الحركة motion_direction_plan ليست تحريكًا محليًا.
        self.assertIsNone(re.search(r"plan_motion(?![\w])", daily_src))
        self.assertIn('"mode": "still"', daily_src)
        manifest = {"project": "t", "sequence": ["a.jpg"],
                    "image_clip_seconds": 5,
                    "narration_duration": 5, "phrases": []}
        xml = mlt_stage.build_mlt(
            manifest, "عنوان", "/tmp/assets",
            {"width": 720, "height": 1280, "fps": 30},
            moments=None)
        self.assertNotIn("filter-kb", xml)

    def test_mlt_dict_moments_render_filters(self):
        manifest = {"project": "t", "sequence": ["a.jpg", "b.jpg"],
                    "image_clip_seconds": 5,
                    "narration_duration": 10, "phrases": []}
        xml = mlt_stage.build_mlt(
            manifest, "عنوان", "/tmp/assets",
            {"width": 720, "height": 1280, "fps": 30},
            moments=scene_motion.auto_moments(2))
        self.assertEqual(xml.count("filter-kb"), 2)
        self.assertIn("transition.rect", xml)


if __name__ == "__main__":
    unittest.main()
