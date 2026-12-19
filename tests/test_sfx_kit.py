# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import shutil
import sys
import tempfile
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import sfx_kit as sfx  # noqa: E402

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


class TestCatalogSchema(unittest.TestCase):
    def test_builtin_catalog_valid_and_complete(self):
        self.assertGreaterEqual(len(sfx.BUILTIN_CATALOG), 12)
        cats = {e.category for e in sfx.BUILTIN_CATALOG}
        for needed in ("whoosh", "click", "impact", "alert", "logo",
                       "ui"):
            self.assertIn(needed, cats)
        ids = [e.id for e in sfx.BUILTIN_CATALOG]
        self.assertEqual(len(ids), len(set(ids)))
        for e in sfx.BUILTIN_CATALOG:
            self.assertEqual(sfx.validate_entry(e), [], e.id)
            self.assertTrue(e.use_when and e.avoid_when, e.id)
            self.assertEqual(e.source, "generated_local", e.id)
            self.assertEqual((e.sample_rate, e.bit_depth), (48000, 24))

    def test_sync_frame_math(self):
        e = sfx.CATALOG_BY_ID["whoosh_soft"]  # sync 0.30s
        self.assertEqual(e.sync_frame(30), 9)
        self.assertEqual(e.sync_frame(24), 7)

    def test_validate_catches_bad_entries(self):
        good = sfx.CATALOG_BY_ID["click_tap"]
        self.assertTrue(sfx.validate_entry(
            replace(good, category="nope")))
        self.assertTrue(sfx.validate_entry(
            replace(good, sync_offset_s=99.0)))
        self.assertTrue(sfx.validate_entry(
            replace(good, use_when=())))
        self.assertTrue(sfx.validate_entry(
            replace(good, suggested_db=5.0)))
        self.assertTrue(sfx.validate_entry(
            replace(good, sample_rate=44100)))

    def test_catalog_json_roundtrip(self):
        data = sfx.catalog_to_dict()
        self.assertEqual(data["schema_version"], sfx.SCHEMA_VERSION)
        back = sfx.catalog_from_dict(data)
        self.assertEqual([e.id for e in back],
                         [e.id for e in sfx.BUILTIN_CATALOG])
        self.assertEqual(back[0].use_when,
                         sfx.BUILTIN_CATALOG[0].use_when)
        with self.assertRaises(ValueError):
            sfx.catalog_from_dict({"schema_version": 999, "effects": []})


class TestLicenseGate(unittest.TestCase):
    def test_own_cc0_passes_monetized(self):
        for e in sfx.BUILTIN_CATALOG:
            ok, _ = sfx.check_license(e, monetized=True)
            self.assertTrue(ok, e.id)

    def test_fail_closed_unknown_and_undocumented(self):
        good = sfx.CATALOG_BY_ID["impact_soft"]
        for bad in (replace(good, license_id="unknown"),
                    replace(good, license_id="some-library-license"),
                    replace(good, license_evidence=""),
                    replace(good, license_evidence="   ")):
            self.assertFalse(sfx.check_license(bad, monetized=True)[0])
            self.assertFalse(sfx.check_license(bad, monetized=False)[0])

    def test_noncommercial_blocked_only_in_monetized_line(self):
        e = replace(sfx.CATALOG_BY_ID["impact_soft"],
                    license_id="CC-BY-NC-4.0",
                    license_evidence="صفحة الرخصة موثقة")
        self.assertFalse(sfx.check_license(e, monetized=True)[0])
        self.assertTrue(sfx.check_license(e, monetized=False)[0])

    def test_cc_by_passes_with_attribution_flag(self):
        e = replace(sfx.CATALOG_BY_ID["impact_soft"],
                    license_id="CC-BY-4.0",
                    license_evidence="صفحة الرخصة موثقة")
        self.assertTrue(sfx.check_license(e, monetized=True)[0])
        cue = sfx.plan_cue(e, 2.0)
        self.assertTrue(cue["attribution_required"])


class TestSelection(unittest.TestCase):
    def test_event_preferences(self):
        entry, _ = sfx.select_for_event("scene_transition")
        self.assertEqual(entry.id, "whoosh_soft")
        entry, _ = sfx.select_for_event("logo_intro")
        self.assertEqual(entry.id, "logo_rise")
        entry, _ = sfx.select_for_event("moral_moment")
        self.assertEqual(entry.id, "shimmer_reveal")

    def test_avoid_context_falls_through_or_none(self):
        # كشف أثناء كلام كثيف: كل المرشحين ممنوعون => لا مؤثر
        entry, why = sfx.select_for_event(
            "reveal", context_tags=("speech_dense",))
        self.assertIsNone(entry)
        self.assertIn("speech_dense", why)
        # خطر مع سياق كوميدي: المفضلان ممنوعان ولا بديل بوسم الحدث
        entry, _ = sfx.select_for_event(
            "danger_moment", context_tags=("comedy",))
        self.assertIsNone(entry)
        # كشف بسياق أطفال: الضربتان ممنوعتان، البريق بديل بوسم الحدث
        entry, _ = sfx.select_for_event(
            "reveal", context_tags=("children",))
        self.assertEqual(entry.id, "shimmer_reveal")

    def test_unlicensed_catalog_entry_never_selected(self):
        bad = replace(sfx.CATALOG_BY_ID["whoosh_soft"],
                      license_id="unknown", license_evidence="")
        catalog = (bad,) + tuple(
            e for e in sfx.BUILTIN_CATALOG if e.id != "whoosh_soft")
        entry, _ = sfx.select_for_event("scene_transition",
                                        catalog=catalog)
        self.assertNotEqual(entry.id, "whoosh_soft")

    def test_unknown_event_no_match(self):
        entry, _ = sfx.select_for_event("explosion_of_unicorns")
        self.assertIsNone(entry)


class TestCuePlanning(unittest.TestCase):
    def test_frame_exact_sync(self):
        cue = sfx.plan_cue(sfx.CATALOG_BY_ID["whoosh_soft"], 5.0,
                           fps=30)
        self.assertEqual(cue["start_frame"], 141)
        self.assertEqual(cue["sync_at_s"], 5.0)
        self.assertFalse(cue["clipped"])

    def test_clipped_at_zero(self):
        cue = sfx.plan_cue(sfx.CATALOG_BY_ID["logo_rise"], 0.2, fps=30)
        self.assertEqual(cue["start_frame"], 0)
        self.assertTrue(cue["clipped"])

    def test_level_under_narrator(self):
        # مقياس loudness موحد: ملف hard RMS ‎-16 وفعّال ‎-25 تحت
        # الراوي أثناء الكلام => كسب ‎-9؛ الوقفة أعلى بـ6dB
        deep = sfx.CATALOG_BY_ID["impact_deep"]
        speech = sfx.plan_cue(deep, 3.0, narrator_db=-16.0,
                              during_speech=True)
        self.assertEqual(speech["gain_db"], -9.0)
        self.assertEqual(speech["effective_rms_db"], -25.0)
        pause = sfx.plan_cue(deep, 3.0, narrator_db=-16.0,
                             during_speech=False)
        self.assertEqual(pause["gain_db"], -3.0)
        self.assertEqual(pause["effective_rms_db"], -19.0)
        quiet = sfx.plan_cue(sfx.CATALOG_BY_ID["click_tap"], 3.0,
                             during_speech=True)
        self.assertEqual(quiet["effective_rms_db"], -33.0)
        self.assertLess(quiet["effective_rms_db"],
                        speech["effective_rms_db"])


class TestMixPlan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for e in sfx.BUILTIN_CATALOG:
            open(os.path.join(self.tmp, e.file_name), "wb").close()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_plan_builds_filtergraph(self):
        plan = sfx.plan_sfx_mix(
            [{"event": "hook_hit", "time_s": 0.5,
              "during_speech": False},
             {"event": "scene_transition", "time_s": 3.0}],
            self.tmp, total_duration_s=55.0)
        self.assertEqual(plan["status"], "ok")
        self.assertFalse(plan["blocks_publishing"])
        self.assertEqual(len(plan["cues"]), 2)
        self.assertEqual(len(plan["input_files"]), 2)
        self.assertIn("adelay=467|467", plan["filtergraph"])
        self.assertIn("volume=-11.0dB", plan["filtergraph"])
        self.assertIn("amix=inputs=3:normalize=0", plan["filtergraph"])

    def test_missing_file_skips_not_blocks(self):
        os.remove(os.path.join(self.tmp, "whoosh_soft.wav"))
        os.remove(os.path.join(self.tmp, "ui_swipe.wav"))
        plan = sfx.plan_sfx_mix(
            [{"event": "scene_transition", "time_s": 3.0}], self.tmp)
        self.assertEqual(plan["status"], "skipped")
        self.assertFalse(plan["blocks_publishing"])
        self.assertEqual(plan["filtergraph"], "[0:a]anull[aout]")
        self.assertIn("غائب", plan["skipped"][0]["reason_ar"])

    def test_bad_events_all_skipped(self):
        plan = sfx.plan_sfx_mix(
            [{"event": "reveal", "time_s": 99.0},
             {"event": "nope", "time_s": 1.0},
             {"event": "reveal", "time_s": 2.0,
              "entry_id": "not_a_real_id"},
             {"event": "reveal", "time_s": 2.0,
              "entry_id": "impact_deep",
              "context_tags": ("comedy",)}],
            self.tmp, total_duration_s=55.0)
        self.assertEqual(plan["cues"], [])
        self.assertEqual(len(plan["skipped"]), 4)
        self.assertFalse(plan["blocks_publishing"])

    def test_explicit_unlicensed_entry_skipped(self):
        bad = replace(sfx.CATALOG_BY_ID["impact_deep"],
                      license_id="CC-BY-NC-4.0",
                      license_evidence="موثقة لكن غير تجارية")
        catalog = (bad,) + tuple(
            e for e in sfx.BUILTIN_CATALOG if e.id != "impact_deep")
        plan = sfx.plan_sfx_mix(
            [{"event": "reveal", "time_s": 2.0,
              "entry_id": "impact_deep"}],
            self.tmp, catalog=catalog, monetized=True)
        self.assertEqual(plan["cues"], [])
        self.assertIn("غير تجارية", plan["skipped"][0]["reason_ar"])

    def test_plan_for_daily_cfg(self):
        events = [{"event": "logo_outro", "time_s": 54.0,
                   "during_speech": False}]
        plan = sfx.plan_for_daily(
            {"sfx": {"samples_dir": self.tmp}}, events,
            total_duration_s=55.0)
        self.assertEqual(plan["status"], "ok")
        self.assertEqual(plan["cues"][0]["entry_id"], "logo_simple")
        off = sfx.plan_for_daily({"sfx": {"enabled": False}}, events)
        self.assertEqual(off["status"], "disabled")
        self.assertFalse(off["blocks_publishing"])
        empty = sfx.plan_for_daily({}, [], samples_dir=self.tmp)
        self.assertEqual(empty["status"], "skipped")


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe غير متاحين")
class TestGeneration(unittest.TestCase):
    def test_generate_two_recipes_and_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            for eid in ("whoosh_soft", "impact_deep", "logo_rise"):
                entry = sfx.CATALOG_BY_ID[eid]
                path = sfx.generate_effect(entry, tmp)
                check = sfx.verify_sample(entry, path)
                self.assertTrue(check["ok"], (eid, check))
                self.assertEqual(check["probe"]["codec"], "pcm_s24le")
                self.assertEqual(check["probe"]["sample_rate"], 48000)
                self.assertEqual(check["probe"]["bit_depth"], 24)

    def test_ffmpeg_command_is_argv_no_shell(self):
        entry = sfx.CATALOG_BY_ID["click_tap"]
        cmd = sfx.build_ffmpeg_command(entry, "/tmp/x.wav")
        self.assertIsInstance(cmd, list)
        self.assertIn("pcm_s24le", cmd)
        self.assertIn("48000", cmd)
        self.assertNotIn("http", " ".join(cmd))  # لا تنزيل مكتبات

    def test_generate_catalog_writes_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            entries = sfx.BUILTIN_CATALOG[:3]
            manifest = sfx.generate_catalog(tmp, entries=entries)
            self.assertEqual(manifest["failed"], [])
            self.assertEqual(len(manifest["generated"]), 3)
            self.assertTrue(os.path.isfile(manifest["catalog_path"]))


class TestExternalCatalogFields(unittest.TestCase):
    """حقول نمط كتالوجات CC0 الموثقة (تحقق خارجي 2026-12-19)."""

    def test_use_for_fits_sync_under_voiceover(self):
        e = sfx.CATALOG_BY_ID["whoosh_soft"]
        d = e.to_dict()
        self.assertEqual(d["use_for"], list(e.use_when))
        self.assertEqual(d["fits_seconds"], [0.6, 0.9])
        self.assertEqual(d["sync"]["at"], 0.30)
        self.assertEqual(d["sync"]["frame_30"], 9)
        self.assertEqual(d["under_voiceover_db"], e.suggested_db)
        back = sfx.SfxEntry.from_dict(d)  # المشتقة لا تكسر القراءة
        self.assertEqual(back.id, e.id)
        self.assertEqual(back.intensity, e.intensity)

    def test_intensity_scale_consistent(self):
        for e in sfx.BUILTIN_CATALOG:
            self.assertEqual(sfx.intensity_for_db(e.suggested_db),
                             e.intensity, e.id)
        bad = replace(sfx.CATALOG_BY_ID["click_tap"], intensity="hard")
        self.assertTrue(sfx.validate_entry(bad))
        # الشدة تفرّق فعليًا في RMS المستهدف للملف
        self.assertLess(sfx.INTENSITY_RMS_TARGET_DB["soft"],
                        sfx.INTENSITY_RMS_TARGET_DB["medium"])
        self.assertLess(sfx.INTENSITY_RMS_TARGET_DB["medium"],
                        sfx.INTENSITY_RMS_TARGET_DB["hard"])


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe غير متاحين")
class TestMeasurement(unittest.TestCase):
    def test_measure_generated_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = sfx.CATALOG_BY_ID["impact_deep"]  # hard
            path = sfx.generate_effect(entry, tmp)
            m = sfx.measure_sample(path)
            self.assertIsNotNone(m)
            self.assertIsNotNone(m["loudness_lufs"])
            self.assertLessEqual(m["true_peak_dbtp"], -1.0)
            # RMS مطبّع على هدف hard ‎-16 (بتسامح قيد الذروة)
            self.assertAlmostEqual(m["rms_db"], -16.0, delta=1.5)
            self.assertGreater(m["spectral_centroid_hz"], 0)
            self.assertLess(m["spectral_centroid_hz"], 500)  # ضربة منخفضة
            self.assertEqual(m["stereo"]["channels"], 2)
            self.assertEqual(m["stereo"]["balance_db"], 0.0)

    def test_short_click_loudness_gated_not_infinite(self):
        import json as _json
        with tempfile.TemporaryDirectory() as tmp:
            entry = sfx.CATALOG_BY_ID["click_tap"]
            path = sfx.generate_effect(entry, tmp)
            m = sfx.measure_sample(path)
            _json.dumps(m)  # لا Infinity يكسر JSON الكتالوج
            if m["loudness_lufs"] is None:
                self.assertIn("RMS", m["loudness_note_ar"])


if __name__ == "__main__":
    unittest.main()
