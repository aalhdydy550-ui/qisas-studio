#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بارالاكس داخل الصورة (2026-12-17)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import image_parallax as ip  # noqa: E402


def _img():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (360, 640), (30, 60, 120))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 420, 360, 640], fill=(90, 60, 30))
    d.ellipse([130, 300, 230, 460], fill=(220, 180, 140))
    return img


class TestImageParallax(unittest.TestCase):
    def test_depth_bottom_nearer(self):
        depth = ip.estimate_depth(_img())
        self.assertGreater(float(depth[-10].mean()),
                           float(depth[10].mean()))

    def test_layers_and_frame_moves_inside(self):
        layers = ip.split_layers(_img(), (360, 640))
        self.assertEqual(len(layers), 3)
        a = ip._frame(layers, (360, 640), 0.0)
        b = ip._frame(layers, (360, 640), 0.5)
        self.assertNotEqual(a.tobytes(), b.tobytes())

    def test_render_clip(self):
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "s.jpg")
            out = os.path.join(td, "o.mp4")
            _img().save(src)
            r = ip.render_parallax_clip(src, 1.0, out,
                                        size=(360, 640), fps=12)
            self.assertTrue(os.path.getsize(out) > 1000)
            self.assertEqual(r["frames"], 12)


if __name__ == "__main__":
    unittest.main()
