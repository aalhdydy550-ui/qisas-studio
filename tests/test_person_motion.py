#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحريك أشخاص داخل الصورة (2026-12-17)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import person_motion as pm  # noqa: E402


def _img():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (360, 640), (35, 55, 95))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 500, 360, 640], fill=(80, 55, 30))
    d.ellipse([140, 150, 220, 250], fill=(225, 185, 145))  # رأس
    d.rectangle([120, 250, 240, 520], fill=(235, 230, 220))  # جسد
    d.ellipse([155, 400, 205, 445], fill=(225, 185, 145))  # يد
    return img


class TestPersonMotion(unittest.TestCase):
    def test_landmarks_from_boxes(self):
        points = pm.landmarks_from_boxes(
            [{"x0": 0.25, "y0": 0.2, "x1": 0.75, "y1": 0.85},
             {"x0": 0.0, "y0": 0.25, "x1": 0.3, "y1": 0.8}])
        self.assertEqual(len(points), 10)
        kinds = {p["kind"] for p in points}
        self.assertIn("head_nod", kinds)
        self.assertIn("breathe", kinds)
        self.assertIn("hand_press", kinds)
        with self.assertRaises(pm.PersonMotionError):
            pm.landmarks_from_boxes(
                [{"x0": 0.8, "y0": 0.2, "x1": 0.2, "y1": 0.9}])

    def test_head_moves_more_than_background(self):
        import numpy as np
        img = _img()
        points = pm.landmarks_from_boxes(
            [{"x0": 0.28, "y0": 0.18, "x1": 0.72, "y1": 0.85}])
        a = np.asarray(img).astype("int16")
        b = np.asarray(pm.warp_frame(img, points, 1.8)).astype("int16")
        diff = np.abs(a - b).mean(axis=2)
        head = diff[140:270, 120:240].mean()
        corner = diff[0:60, 0:60].mean()
        self.assertGreater(head, corner + 1.0)

    def test_displacement_pulses_and_safety(self):
        head = {"x": 0.5, "y": 0.3, "dx": 0.01, "dy": 0.02,
                "kind": "head_nod", "speed": 0.25}
        self.assertAlmostEqual(pm.displacement(head, 0.0)[1], 0.0)
        self.assertGreater(pm.displacement(head, 2.0)[1], 0.015)
        with self.assertRaises(pm.PersonMotionError):
            pm.displacement(dict(head, dy=0.5), 1.0)

    def test_render_clip(self):
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "s.jpg")
            out = os.path.join(td, "o.mp4")
            _img().save(src)
            points = pm.landmarks_from_boxes(
                [{"x0": 0.28, "y0": 0.18, "x1": 0.72, "y1": 0.85}])
            r = pm.render_person_clip(src, 1.0, out, points,
                                      size=(360, 640), fps=12)
            self.assertTrue(os.path.getsize(out) > 1000)
            self.assertEqual(r["frames"], 12)
            self.assertIn("أشخاص يتحركون", r["detail_ar"])


if __name__ == "__main__":
    unittest.main()
