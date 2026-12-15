#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات visual-plan — أنماط explainer/parallax/فيديو بالكود."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import html_frame as hf  # noqa: E402
from lib import visual_plan as vp  # noqa: E402


class TestExplainer(unittest.TestCase):
    def test_shots_bound_to_narration_and_total_duration(self):
        plan = vp.explainer_plan(
            ["لماذا خبأ الرجل المال؟", "سافر إلى مدينة بعيدة",
             "وبعد سنة عاد"], duration=55)
        self.assertEqual(len(plan["shots"]), 3)
        self.assertEqual(plan["shots"][0]["start"], 0.0)
        self.assertEqual(plan["shots"][-1]["end"], 55.0)
        self.assertEqual(plan["shots"][1]["metaphor"], "map")
        self.assertEqual(plan["shots"][2]["metaphor"], "timeline")
        self.assertTrue(all(s["text_zone"] == "bottom"
                            for s in plan["shots"]))

    def test_seed_deterministic_and_recorded(self):
        lines = ["كيف نجا؟", "ركض في الطريق"]
        a = vp.explainer_plan(lines)
        b = vp.explainer_plan(lines)
        self.assertEqual(a["seed"], b["seed"])
        self.assertEqual([s["seed"] for s in a["shots"]],
                         [s["seed"] for s in b["shots"]])
        c = vp.explainer_plan(lines, seed=42)
        self.assertEqual(c["seed"], 42)
        self.assertNotEqual(c["shots"][0]["seed"],
                            c["shots"][1]["seed"])

    def test_weak_hook_warns(self):
        plan = vp.explainer_plan(
            ["كان يا ما كان رجل يعيش في بيت قديم وحيدًا",
             "ثم حدث شيء"])
        self.assertTrue(any("خطّاف" in w
                            for w in plan["warnings"]))

    def test_empty_and_bad_duration_rejected(self):
        with self.assertRaises(ValueError):
            vp.explainer_plan([])
        with self.assertRaises(ValueError):
            vp.explainer_plan(["سطر"], duration=2)


class TestReadcheck(unittest.TestCase):
    def _ok_elements(self):
        return [
            {"id": "cap", "kind": "text", "text": "عبارة قصيرة",
             "x": 0.1, "y": 0.8, "w": 0.8, "h": 0.1,
             "font_px": 36},
            {"id": "logo", "kind": "image", "x": 0.85, "y": 0.9,
             "w": 0.1, "h": 0.05}]

    def test_clean_layout_passes(self):
        result = vp.readcheck(self._ok_elements())
        self.assertTrue(result["ok"], result)

    def test_top_text_and_small_font_rejected(self):
        els = self._ok_elements()
        els[0]["y"] = 0.05
        els[0]["font_px"] = 18
        result = vp.readcheck(els)
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["errors"]), 2)

    def test_overlap_and_out_of_frame_rejected(self):
        els = self._ok_elements()
        els.append(dict(els[0], id="cap2"))
        els.append({"id": "out", "kind": "image", "x": 0.95,
                    "y": 0.5, "w": 0.2, "h": 0.1})
        result = vp.readcheck(els)
        self.assertFalse(result["ok"])
        self.assertTrue(any("يتداخل" in e
                            for e in result["errors"]))

    def test_safe_margin_and_density_warn_only(self):
        els = [{"id": "cap", "kind": "text",
                "text": "عبارة طويلة جدًا " * 8,
                "x": 0.01, "y": 0.75, "w": 0.5, "h": 0.15,
                "font_px": 36}]
        result = vp.readcheck(els)
        self.assertTrue(result["ok"], result)
        self.assertGreaterEqual(len(result["warnings"]), 2)


class TestParallax(unittest.TestCase):
    def _layers(self):
        return [{"name": "خلفية", "depth": 0.1},
                {"name": "بطل", "depth": 0.6, "risks": ["face"]},
                {"name": "مقدمة", "depth": 1.0,
                 "risks": ["crossing", "bogus"]}]

    def test_camera_levels_and_margin_computed(self):
        plan = vp.parallax_plan(self._layers(), shift_pct=4,
                                zoom_pct=6)
        shifts = [layer["shift_pct"] for layer in plan["layers"]]
        self.assertEqual(shifts, [0.4, 2.4, 4.0])
        self.assertEqual(plan["required_margin_pct"], 7.0)
        self.assertGreater(plan["overscan_scale"], 1.0)
        self.assertTrue(plan["ok"])
        self.assertTrue(any("غير معروف" in w
                            for w in plan["warnings"]))

    def test_insufficient_margin_rejected(self):
        plan = vp.parallax_plan(self._layers(), margin_pct=3)
        self.assertFalse(plan["ok"])

    def test_bad_depth_and_camera_rejected(self):
        with self.assertRaises(ValueError):
            vp.parallax_plan([{"name": "أ", "depth": 2},
                              {"name": "ب", "depth": 0.5}])
        with self.assertRaises(ValueError):
            vp.parallax_plan(self._layers(), camera="spin")


class TestRecompose(unittest.TestCase):
    def _ppm(self, path, pixels, w=4, h=4):
        with open(path, "wb") as fh:
            fh.write(b"P5\n%d %d\n255\n" % (w, h))
            fh.write(bytes(pixels))

    def test_identical_passes_shifted_rejects(self):
        with tempfile.TemporaryDirectory() as td:
            orig = os.path.join(td, "a.ppm")
            same = os.path.join(td, "b.ppm")
            diff = os.path.join(td, "c.ppm")
            base = [i * 16 % 256 for i in range(16)]
            self._ppm(orig, base)
            self._ppm(same, base)
            self._ppm(diff, [255 - x for x in base])
            ok = vp.recompose_check(orig, same)
            self.assertTrue(ok["ok"])
            self.assertEqual(ok["ssim"], 1.0)
            self.assertEqual(ok["mae"], 0.0)
            bad = vp.recompose_check(orig, diff)
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["level"], "reject")

    def test_dimension_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "a.ppm")
            b = os.path.join(td, "b.ppm")
            self._ppm(a, [0] * 16)
            self._ppm(b, [0] * 8, w=2, h=4)
            with self.assertRaises(ValueError):
                vp.recompose_check(a, b)

    def test_compare_pixels_pure(self):
        metrics = vp.compare_pixels([0, 255], [0, 255])
        self.assertEqual(metrics["ssim"], 1.0)
        self.assertIsNone(metrics["psnr"])


class TestRefProbe(unittest.TestCase):
    def test_owned_gate_required(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ref.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"duration": 55}, fh)
            with self.assertRaises(ValueError):
                vp.ref_probe(path, owned=False)

    def test_json_probe_feeds_html_frame_fidelity(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ref.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"duration": 12, "width": 720,
                           "height": 1280, "fps": 30,
                           "has_audio": True,
                           "cuts": [3, 7]}, fh)
            probe = vp.ref_probe(path, owned=True)
            self.assertTrue(probe["measured"])
            self.assertEqual(
                [(e["start"], e["duration"])
                 for e in probe["elements"]],
                [(0.0, 3.0), (3.0, 4.0), (7.0, 5.0)])
            spec = {"elements": [
                {"component": "scene", "start": 0},
                {"component": "scene", "start": 3},
                {"component": "scene", "start": 7}]}
            self.assertEqual(
                hf.fidelity(spec, probe)["score"], 100)


class TestSkillGate(unittest.TestCase):
    def _skill(self, td, body, license_text=None):
        path = os.path.join(td, "SKILL.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        if license_text:
            with open(os.path.join(td, "LICENSE"), "w",
                      encoding="utf-8") as fh:
                fh.write(license_text)
        return td

    def test_clean_licensed_skill_safe(self):
        with tempfile.TemporaryDirectory() as td:
            self._skill(td, "# مهارة\nخطوات محلية فقط.\n",
                        "MIT License")
            result = vp.skill_gate(td)
            self.assertEqual(result["verdict"], "SAFE", result)
            self.assertIn("MIT", result["licenses"])

    def test_cookies_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            self._skill(td, "use browser cookie jar\n", "MIT")
            self.assertEqual(vp.skill_gate(td)["verdict"],
                             "REJECT")

    def test_secret_plus_network_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            self._skill(
                td, "os.environ['X']\nrequests.post(url)\n",
                "Apache-2.0")
            self.assertEqual(vp.skill_gate(td)["verdict"],
                             "REJECT")

    def test_no_license_is_caution(self):
        with tempfile.TemporaryDirectory() as td:
            self._skill(td, "# مهارة بلا ترخيص\n")
            self.assertEqual(vp.skill_gate(td)["verdict"],
                             "CAUTION")


class TestCard(unittest.TestCase):
    def test_card_rejects_paid_and_cookies(self):
        joined = " ".join(vp.CARD["rejected"])
        self.assertIn("مدفوع", joined)
        self.assertIn("كوكيز", joined)
        self.assertIn("audio_qc", joined)


if __name__ == "__main__":
    unittest.main()
