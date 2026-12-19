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


class TestHyperframesRepoPatterns(unittest.TestCase):
    def test_catalog_and_tokens(self):
        self.assertGreaterEqual(hf.catalog()["count"], 15)
        self.assertTrue(hf.catalog("kinetic")["items"])
        t = hf.frame_tokens()
        self.assertFalse(t["safe"]["top_text"])
        self.assertTrue(t["motion"]["still_images"])

    def test_style_kinetic_timeline(self):
        self.assertEqual(len(hf.style_sample("قصة")["styles"]), 5)
        k = hf.kinetic_captions(
            [{"text": "رجل فقير", "start": 0.0, "end": 2.0}])
        self.assertEqual(k["words"][0]["zone"], "bottom")
        spec = hf.init_spec("عنوان")
        r = hf.timeline_edit(spec, "move", "hook", 1.0)
        self.assertTrue(r["validate"]["ok"])
        with self.assertRaises(ValueError):
            hf.timeline_edit(spec, "move", "nope", 1.0)

    def test_plans_and_gates(self):
        spec = hf.init_spec("عنوان")
        self.assertEqual(
            hf.audio_mix_plan(spec)["tracks"][1]["gain_db"], -26)
        self.assertTrue(hf.lint(spec)["ok"])
        self.assertTrue(hf.inspect_frames(spec)["frames"])
        self.assertEqual(
            len(hf.slideshow_plan("ع", ["أ", "ب"])["slides"]), 2)
        self.assertTrue(hf.port_plan("remotion")["steps_ar"])
        with self.assertRaises(ValueError):
            hf.reverse_plan(False)
        self.assertTrue(hf.reverse_plan(True)["steps_ar"])
        self.assertEqual(hf.share_plan("ع", 2)["version"], 2)
        with self.assertRaises(ValueError):
            hf.media_plan(["avatar-paid"])


class TestExternalRuntimePatterns(unittest.TestCase):
    def test_doctor_and_scaffold(self):
        import tempfile
        d = hf.doctor()
        self.assertIn("ffmpeg", d["checks"])
        self.assertEqual(d["presets"], ["draft", "final", "preview"])
        with tempfile.TemporaryDirectory() as td:
            r = hf.scaffold("قصة", td + "/proj", 20)
            self.assertTrue(os.path.exists(r["spec"]))
            self.assertTrue(os.path.isdir(td + "/proj/assets"))

    def test_batch_jobs_incremental(self):
        b = hf.batch_plan(["أ", "أ", "ب"], "draft")
        self.assertEqual(b["count"], 2)
        with self.assertRaises(ValueError):
            hf.batch_plan(["أ"], "nope")
        spec = hf.init_spec("عنوان", 55)
        j = hf.jobs_plan(spec, 10, 2)
        self.assertEqual(j["count"], 6)
        self.assertEqual(j["segments"][-1]["end"], 55.0)
        new = hf.timeline_edit(spec, "move", "hook", 20.0)["spec"]
        inc = hf.incremental(spec, new, 10)
        self.assertTrue(inc["changed"])
        self.assertLess(inc["count"], 6)
        self.assertEqual(hf.incremental(spec, spec, 10)["count"], 0)

    def test_render_cache_probe_contact(self):
        import shutil
        import tempfile
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg غير متاح")
        spec = hf.init_spec("رجل خبأ السر", 5)
        with tempfile.TemporaryDirectory() as td:
            out = td + "/v.mp4"
            r = hf.render(spec, out, "preview")
            self.assertFalse(r["cached"])
            self.assertEqual(r["probe"]["codec"], "h264")
            self.assertTrue(hf.render(spec, out, "preview")["cached"])
            self.assertFalse(
                hf.render(spec, out, "preview", force=True)["cached"])
            sheet = hf.contact_sheet(out, td + "/sheet.jpg", 3)
            self.assertGreater(sheet["bytes"], 0)
        with self.assertRaises(ValueError):
            hf.render(spec, "", "preview")
        bad = hf.init_spec("ع", 5)
        bad["elements"][0]["zone"] = "top"
        with self.assertRaises(ValueError):
            hf.render(bad, "/tmp/x.mp4", "preview")


class TestCodePatterns(unittest.TestCase):
    def _spec(self):
        spec = hf.init_spec("قصة {{name}}", 10)
        spec["variables"] = {
            "name": {"type": "string", "default": "يوسف"},
            "count": {"type": "number", "required": True}}
        spec["elements"][0]["text"] = "{{name}} و{{count}}"
        return spec

    def test_variables_compile_seek(self):
        spec = self._spec()
        self.assertTrue(hf.variables(spec)["ok"])
        with self.assertRaises(ValueError):
            hf.compile_spec(spec)  # count إلزامي
        c = hf.compile_spec(spec, {"count": "3"})
        self.assertTrue(c["ok"], c)
        self.assertEqual(c["total_frames"], 300)
        self.assertEqual(c["resolved"]["count"], 3.0)
        s = hf.seek(spec, 1.5)
        self.assertEqual(s["frame"], 45)
        self.assertIn("eased", s["active"][0])
        bad = hf.init_spec("{{x}}", 10)
        self.assertFalse(hf.variables(bad)["ok"])

    def test_bundle_config_job_lint(self):
        import tempfile
        spec = hf.init_spec("عنوان", 10)
        with tempfile.TemporaryDirectory() as td:
            b = hf.bundle(spec, td + "/b.json")
            self.assertEqual(b["assets"], 0)
            self.assertGreater(b["bytes"], 0)
        cfg = hf.resolve_config(spec, {"preset": "draft"})
        self.assertEqual(cfg["provenance"]["preset"], "explicit")
        job = hf.job_plan(spec, "webm", "standard")
        self.assertEqual(len(job["stages"]), 9)
        with self.assertRaises(ValueError):
            hf.job_plan(spec, "avi")
        lf = hf.lint_findings(spec, verbose=True)
        self.assertEqual(lf["errorCount"], 0)
        self.assertGreaterEqual(lf["infoCount"], 1)
        env = hf.diagnostic_envelope(
            {"preset": "draft", "out": "/secret/path.mp4",
             "frames": 10})
        self.assertNotIn("out", env)
        self.assertEqual(env["frames"], 10)

    def test_session_distributed_golden_player(self):
        import shutil
        import tempfile
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg غير متاح")
        spec = hf.init_spec("رجل خبأ السر", 5)
        with tempfile.TemporaryDirectory() as td:
            s1 = hf.capture_session(spec, td + "/sess", "preview")
            self.assertGreater(s1["captured"], 0)
            s2 = hf.capture_session(spec, td + "/sess", "preview")
            self.assertEqual(s2["captured"], 0)
            self.assertEqual(s2["skipped_cached"], s1["frames"])
            plan = hf.distributed_plan(spec, td + "/dist", 2.5)
            self.assertEqual(plan["chunk_count"], 2)
            for i in range(2):
                hf.render_chunk(td + "/dist", i, "preview")
            a = hf.assemble(td + "/dist", td + "/all.mp4")
            self.assertEqual(a["chunk_count"], 2)
            self.assertGreater(a["probe"]["duration"], 4)
            g = hf.golden(spec, td + "/gold.json", write=True)
            self.assertTrue(g["written"])
            self.assertTrue(hf.golden(spec, td + "/gold.json")["ok"])
            p = hf.player_html(spec, td + "/player.html")
            self.assertGreater(p["bytes"], 500)
            comps = hf.list_compositions(td + "/dist")
            self.assertEqual(comps["count"], 0)
            r = hf.registry_add(spec, "counter", "٥", 1.0, "2")
            self.assertEqual(
                r["locked"]["counter"]["version"], "2")
            with self.assertRaises(ValueError):
                hf.registry_add(r["spec"], "counter", "٥", 2.0, "3")
            cal = hf.calibrate(spec, 3)
            self.assertIn(cal["recommended_workers"], (1, 2, 4))
            bm = hf.benchmark(spec, 3)
            self.assertGreater(bm["fps_measured"], 0)
            self.assertTrue(hf.info()["doctor"]["checks"])

    def test_audio_measure_normalize_transition(self):
        import shutil
        import subprocess
        import tempfile
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg غير متاح")
        with tempfile.TemporaryDirectory() as td:
            for name, vol in (("ref.wav", "-12dB"),
                              ("tgt.wav", "-30dB")):
                subprocess.run(
                    ["ffmpeg", "-y", "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=2", "-af",
                     "volume=%s" % vol, td + "/" + name],
                    capture_output=True, timeout=120)
            m = hf.audio_measure(td + "/ref.wav")
            self.assertLess(m["integrated_lufs"], 0)
            n = hf.normalize_audio(td + "/ref.wav",
                                   td + "/tgt.wav")
            self.assertTrue(n["dry_run"])
            self.assertGreater(n["applied_gain_db"], 0)
            self.assertLessEqual(n["applied_gain_db"], 12.0)
            n2 = hf.normalize_audio(td + "/ref.wav",
                                    td + "/tgt.wav",
                                    td + "/out.wav", write=True)
            self.assertIn("measured_after", n2)
            spec = hf.init_spec("قصة", 5)
            hf.render(spec, td + "/a.mp4", "preview")
            hf.render(spec, td + "/b.mp4", "preview")
            tr = hf.transition_render(td + "/a.mp4", td + "/b.mp4",
                                      td + "/tr.mp4", "crossfade",
                                      0.5)
            self.assertGreater(tr["probe"]["duration"], 8)
            enc = hf.encode_chunks([td + "/a.mp4", td + "/b.mp4"],
                                   td + "/enc.mp4")
            self.assertEqual(enc["chunks"], 2)



class TestApprovedCaptionBottom(unittest.TestCase):
    """انحدار 2026-12-19: حد الكابشن 85.16% المعتمد لا 92%."""

    def test_tokens_and_render_plan_use_approved_limit(self):
        self.assertEqual(
            hf.frame_tokens()["safe"]["caption_bottom_max_pct"],
            85.16)
        self.assertAlmostEqual(
            hf.CAPTION_BOTTOM_MAX_FRACTION, 1.0 - 190.0 / 1280.0)
        steps = " ".join(
            hf.render_plan(hf.init_spec("عنوان", 55))["steps_ar"])
        self.assertIn("85.16%", steps)
        self.assertNotIn("92%", steps)

    def test_frame_image_bottom_text_ends_at_approved_limit(self):
        spec = hf.init_spec("عنوان", 10)
        for e in spec["elements"]:
            if e["id"] == "cap1":
                e["text"] = "caption text here"
                e["start"] = 0.0
                e["duration"] = 5.0
        img = hf._frame_image(spec, 1.0, 720, 1280)
        # أبيض الكابشن في النصف السفلي: حافته عند 85.16%
        # (نحو 1090) لا عند 92% القديمة (نحو 1177).
        px = img.load()
        white_ys = [y for y in range(800, 1280)
                    for x in range(0, 720, 4)
                    if px[x, y][0] > 240 and px[x, y][1] > 240
                    and px[x, y][2] > 240]
        self.assertTrue(white_ys)
        self.assertLessEqual(max(white_ys),
                             int(1280 * 0.8516) + 5)
        self.assertGreater(max(white_ys), 1000)

