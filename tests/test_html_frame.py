# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات html-frame — أنماط HyperFrames من الصفر."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import html_frame as hf  # noqa: E402


class TestInitValidate(unittest.TestCase):
    def test_init_is_valid_rtl(self):
        spec = hf.init_spec("رجل خبأ السر", 55, "اكتب 1 أو 2")
        v = hf.validate(spec)
        self.assertTrue(v["ok"], v)
        self.assertEqual(spec["dir"], "rtl")

    def test_top_text_rejected(self):
        spec = hf.init_spec("عنوان", 55)
        spec["elements"][0]["zone"] = "top"
        self.assertFalse(hf.validate(spec)["ok"])

    def test_non_seekable_rejected(self):
        spec = hf.init_spec("عنوان", 55)
        spec["elements"][0]["animation"] = {
            "type": "random", "seekable": False}
        self.assertFalse(hf.validate(spec)["ok"])

    def test_arabic_without_rtl_rejected(self):
        spec = hf.init_spec("عنوان عربي", 55)
        spec["dir"] = "ltr"
        self.assertFalse(hf.validate(spec)["ok"])

    def test_out_of_duration_rejected(self):
        spec = hf.add_component(hf.init_spec("ع", 55),
                                "quote-card", "حكمة", start=54)
        self.assertFalse(hf.validate(spec)["ok"])


class TestSeekPreview(unittest.TestCase):
    def test_no_endcard_at_end(self):
        # بطاقة المعضلة محذوفة نهائيًا 2026-12-17 ولو مُرّرت.
        spec = hf.init_spec("عنوان", 55, "اكتب 1 أو 2")
        ids = [a["id"] for a in hf.state_at(spec, 54)["active"]]
        self.assertNotIn("end", ids)
        self.assertNotIn("hook", ids)
        self.assertNotIn("dilemma-endcard", hf.COMPONENTS)

    def test_progress_computed(self):
        spec = hf.init_spec("عنوان", 55)
        hook = [a for a in hf.state_at(spec, 1.5)["active"]
                if a["id"] == "hook"][0]
        self.assertEqual(hook["progress"], 0.5)

    def test_preview_frames(self):
        p = hf.preview(hf.init_spec("ع", 55, "1 أو 2"))
        self.assertEqual(len(p["frames"]), 3)


class TestComponentsPlanFidelity(unittest.TestCase):
    def test_components_no_top_zone(self):
        for c in hf.components()["components"]:
            self.assertNotEqual(c["zone"], "top")

    def test_add_unknown_raises(self):
        with self.assertRaises(ValueError):
            hf.add_component(hf.init_spec("ع", 55), "nope")

    def test_render_plan_deterministic(self):
        spec = hf.init_spec("عنوان", 55, "اكتب 1 أو 2")
        a, b = hf.render_plan(spec), hf.render_plan(copy.deepcopy(spec))
        self.assertEqual(a["spec_sha256"], b["spec_sha256"])
        self.assertEqual(a["frames"], 55 * 30)
        self.assertTrue(a["dry_run"])

    def test_fidelity_full_and_partial(self):
        spec = hf.init_spec("عنوان", 55, "اكتب 1 أو 2")
        self.assertEqual(hf.fidelity(spec, spec)["score"], 100)
        ref = hf.add_component(spec, "bar-chart", "", start=10)
        self.assertLess(hf.fidelity(spec, ref)["score"], 100)

    def test_card_rejects_paid_studio(self):
        self.assertTrue(any("Studio" in r
                            for r in hf.CARD["rejected"]))


if __name__ == "__main__":
    unittest.main()
