#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط الريندر — جولة أنماط المشاريع 2026-12-01
(qisas-studio v0.1.68):

1. حارس الجدول الزمني البالي (ai-shorts §6.3) +
   كاش المشاهد بالـhash والصوت المتزامن (§6.5) —
   lib/render_cache.py.
2. سجل مزودي صور (ai-shorts §6.10) — lib/assets.py.
3. خريطة الحركة حسب الموقف + عكس اتجاه الـpan للعربية
   (shorts §6.5) — lib/mlt_stage.py.
4. تراكبات مربوطة بالكلمات في الريندر (ai-shorts §6.7) —
   lib/mlt_stage.py.
5. تحقق غلاف الهوك في الإطار صفر (shorts §6.20) —
   lib/hook_title.py (تحقق فقط — بلا تغيير كود).

تعمل بـ `python3 -m unittest tests.test_render_patterns_2026_12 -v`
من جذر الاستوديو. كل الكتابة في مجلدات مؤقتة؛ بلا شبكة
وبلا ريندر حقيقي (XML فقط) وبلا melt.
"""
import contextlib
import io
import os
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from unittest import mock

from lib import assets as assets_lib
from lib import hook_title as hook_title_lib
from lib import mlt_stage
from lib import render_cache

VIDEO = {"width": 720, "height": 1280, "fps": 30}


def _manifest(phrases):
    return {
        "project": "test-patterns",
        "sequence": ["scene1.jpg", "scene2.jpg"],
        "image_clip_seconds": 5,
        "narration_duration": 12.0,
        "phrases": phrases,
    }


def _words_phrase():
    return {"text": "قال الرجل كلمة", "start": 0.0, "end": 3.0,
            "words": [{"w": "قال", "start": 0.0, "end": 0.5},
                      {"w": "الرجل", "start": 0.5, "end": 1.2},
                      {"w": "كلمة", "start": 1.2, "end": 2.0}]}


def _prop(filt, name):
    return filt.find("property[@name='%s']" % name).text


def _geometry_x(filt):
    return int(_prop(filt, "geometry").split()[0])


def _write_wav(path, seconds=0.5):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * seconds))


# ------------------------------------------------------------------
# 1 — بصمة المشهد + حارس الجدول الزمني البالي
# ------------------------------------------------------------------

class TestSceneFingerprint(unittest.TestCase):
    def test_stable_for_same_scene(self):
        scene = {"text": "قال الرجل كلمة",
                 "voice_settings": {"voice": "piper", "atempo": 1.0}}
        self.assertEqual(render_cache.scene_fingerprint(scene),
                         render_cache.scene_fingerprint(scene))

    def test_changes_when_text_changes(self):
        base = {"text": "قال الرجل كلمة"}
        changed = {"text": "قال الرجل كلمتين"}
        self.assertNotEqual(render_cache.scene_fingerprint(base),
                            render_cache.scene_fingerprint(changed))

    def test_changes_when_voice_settings_change(self):
        base = {"text": "قال الرجل كلمة", "voice": "piper",
                "atempo": 1.0}
        changed = dict(base, atempo=1.2)
        self.assertNotEqual(render_cache.scene_fingerprint(base),
                            render_cache.scene_fingerprint(changed))
        changed_voice = dict(base, voice="other")
        self.assertNotEqual(render_cache.scene_fingerprint(base),
                            render_cache.scene_fingerprint(changed_voice))

    def test_ignores_image_keys(self):
        # مفتاح الصورة لا يمسّ الصوت فلا يبطل البصمة.
        base = {"text": "قال الرجل كلمة"}
        with_image = dict(base, image="scene1.png")
        self.assertEqual(render_cache.scene_fingerprint(base),
                         render_cache.scene_fingerprint(with_image))

    def test_key_order_does_not_matter(self):
        a = {"text": "قال", "voice_settings": {"voice": "piper",
                                               "atempo": 1.0}}
        b = {"voice_settings": {"atempo": 1.0, "voice": "piper"},
             "text": "قال"}
        self.assertEqual(render_cache.scene_fingerprint(a),
                         render_cache.scene_fingerprint(b))

    def test_empty_text_raises(self):
        with self.assertRaises(render_cache.RenderCacheError):
            render_cache.scene_fingerprint({"text": "   "})
        with self.assertRaises(render_cache.RenderCacheError):
            render_cache.scene_fingerprint("not-a-dict")


class TestStaleTimelineGuard(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.runs = self.td.name
        self.scenes = [{"text": "قال الرجل كلمة", "voice": "piper"},
                       {"text": "ثم سكت طويلا", "voice": "piper"}]

    def tearDown(self):
        self.td.cleanup()

    def test_fresh_after_save(self):
        render_cache.save_scene_hashes(self.runs, self.scenes)
        self.assertEqual(render_cache.stale_scenes(self.scenes,
                                                   self.runs), [])
        self.assertTrue(render_cache.check_timeline_fresh(
            self.scenes, self.runs, command="render"))

    def test_text_change_names_the_scene(self):
        render_cache.save_scene_hashes(self.runs, self.scenes)
        changed = [dict(self.scenes[0]),
                   {"text": "ثم سكت قليلا", "voice": "piper"}]
        self.assertEqual(render_cache.stale_scenes(changed,
                                                   self.runs), [2])
        with self.assertRaises(render_cache.StaleTimelineError) as cm:
            render_cache.check_timeline_fresh(changed, self.runs,
                                              command="render")
        msg = str(cm.exception)
        self.assertIn("2", msg)
        self.assertIn("أعد الصوت", msg)
        self.assertIn("render", msg)

    def test_voice_setting_change_is_stale(self):
        render_cache.save_scene_hashes(self.runs, self.scenes)
        changed = [dict(self.scenes[0], atempo=1.2),
                   dict(self.scenes[1])]
        self.assertEqual(render_cache.stale_scenes(changed,
                                                   self.runs), [1])

    def test_no_record_means_all_stale(self):
        self.assertEqual(render_cache.stale_scenes(self.scenes,
                                                   self.runs),
                         [1, 2])
        with self.assertRaises(render_cache.StaleTimelineError) as cm:
            render_cache.check_timeline_fresh(self.scenes, self.runs,
                                              command="preview")
        self.assertIn("شغّل الصوت", str(cm.exception))


# ------------------------------------------------------------------
# 1ب — كاش المشاهد + توليد صوت متوازٍ
# ------------------------------------------------------------------

class TestSceneCacheParallel(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.runs = self.td.name
        self.scenes = [{"text": "قال الرجل كلمة", "voice": "piper"},
                       {"text": "ثم سكت طويلا", "voice": "piper"}]

    def tearDown(self):
        self.td.cleanup()

    def _synth(self, scene, out_path):
        _write_wav(out_path)
        return out_path

    def test_store_lookup_roundtrip(self):
        fp = render_cache.scene_fingerprint(self.scenes[0])
        wav = os.path.join(self.runs, "a.wav")
        _write_wav(wav)
        entry = render_cache.store_scene(self.runs, fp, wav)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["duration_seconds"], 0.5)
        found = render_cache.lookup_scene(self.runs, fp)
        self.assertEqual(found["audio"], os.path.abspath(wav))

    def test_lookup_missing_audio_evicts_entry(self):
        fp = render_cache.scene_fingerprint(self.scenes[0])
        wav = os.path.join(self.runs, "a.wav")
        _write_wav(wav)
        render_cache.store_scene(self.runs, fp, wav)
        os.remove(wav)
        self.assertIsNone(render_cache.lookup_scene(self.runs, fp))
        # الإدخال حُذف من الفهرس فلا يعود بعدها.
        self.assertIsNone(render_cache.lookup_scene(self.runs, fp))

    def test_parallel_reuses_unchanged_scene(self):
        # المشهد الأول مخزّن مسبقًا؛ والثاني يُولَّد.
        fp0 = render_cache.scene_fingerprint(self.scenes[0])
        wav0 = os.path.join(self.runs, "cached.wav")
        _write_wav(wav0)
        render_cache.store_scene(self.runs, fp0, wav0)
        calls = []

        def synth(scene, out_path):
            calls.append(scene["text"])
            return self._synth(scene, out_path)

        results = render_cache.synthesize_scenes_parallel(
            self.scenes, synth, self.runs, max_workers=2)
        self.assertEqual(len(results), 2)
        self.assertTrue(results[0]["reused"])
        self.assertEqual(results[0]["audio"], os.path.abspath(wav0))
        self.assertFalse(results[1]["reused"])
        self.assertTrue(os.path.isfile(results[1]["audio"]))
        self.assertEqual(calls, ["ثم سكت طويلا"])
        # بعد التوليد سُجّلت البصمات — الجدول طازج.
        self.assertTrue(render_cache.check_timeline_fresh(
            self.scenes, self.runs))

    def test_parallel_failure_names_scene(self):
        def synth(scene, out_path):
            if "سكت" in scene["text"]:
                raise RuntimeError("انقطع التوليد")
            return self._synth(scene, out_path)

        with self.assertRaises(render_cache.RenderCacheError) as cm:
            render_cache.synthesize_scenes_parallel(
                self.scenes, synth, self.runs, max_workers=2)
        self.assertIn("المشهد 2", str(cm.exception))

    def test_empty_scenes_returns_empty(self):
        self.assertEqual(
            render_cache.synthesize_scenes_parallel(
                [], self._synth, self.runs), [])


# ------------------------------------------------------------------
# 2 — سجل مزودي صور
# ------------------------------------------------------------------

class TestImageProviders(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.png = os.path.join(self.td.name, "scene1.png")
        with open(self.png, "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\nfake")

    def tearDown(self):
        self.td.cleanup()
        assets_lib.IMAGE_PROVIDERS.pop("test-provider-20261201",
                                       None)

    def test_ready_file_never_calls_generator(self):
        # ملف PNG موجود + مصدر مولّد مضبوط صراحةً → الجاهز
        # يفوز ولا توليد إطلاقًا.
        res = assets_lib.resolve_scene_image(
            {"image": self.png}, source="generated")
        self.assertEqual(res["provider"], "ready")
        self.assertEqual(res["path"], os.path.abspath(self.png))
        self.assertFalse(res["generate"])

    def test_source_switch_is_config_not_code(self):
        scene = {"text": "بلا صورة"}
        gen = assets_lib.resolve_scene_image(scene,
                                             source="generated")
        self.assertTrue(gen["generate"])
        self.assertEqual(gen["provider"], "generated")
        ph = assets_lib.resolve_scene_image(scene,
                                            source="placeholder")
        self.assertFalse(ph["generate"])
        self.assertTrue(ph["placeholder"])
        with mock.patch.dict(os.environ,
                             {"QISAS_IMAGE_SOURCE": "placeholder"}):
            env_res = assets_lib.resolve_scene_image(scene)
        self.assertEqual(env_res["provider"], "placeholder")

    def test_default_source_is_generated(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("QISAS_IMAGE_SOURCE", None)
            res = assets_lib.resolve_scene_image({"text": "بلا صورة"})
        self.assertEqual(res["provider"], "generated")

    def test_unknown_provider_raises_naming_registered(self):
        with self.assertRaises(assets_lib.AssetsError) as cm:
            assets_lib.resolve_scene_image({"text": "x"},
                                           source="nope")
        self.assertIn("generated", str(cm.exception))

    def test_ready_source_without_file_raises(self):
        with self.assertRaises(assets_lib.AssetsError):
            assets_lib.resolve_scene_image({"text": "بلا صورة"},
                                           source="ready")

    def test_register_new_provider(self):
        info = assets_lib.register_image_provider(
            "test-provider-20261201", "generated",
            "مزود اختبار")
        self.assertEqual(info["kind"], "generated")
        res = assets_lib.resolve_scene_image(
            {"text": "x"}, source="test-provider-20261201")
        self.assertTrue(res["generate"])
        with self.assertRaises(assets_lib.AssetsError):
            assets_lib.register_image_provider(
                "test-provider-20261201", "generated")
        with self.assertRaises(assets_lib.AssetsError):
            assets_lib.register_image_provider("other", "bogus")

    def test_list_providers_filters_by_kind(self):
        self.assertIn("ready",
                      assets_lib.list_image_providers(kind="ready"))
        self.assertNotIn("generated",
                         assets_lib.list_image_providers(kind="ready"))
        self.assertEqual(
            assets_lib.list_image_providers(),
            sorted(assets_lib.IMAGE_PROVIDERS))


# ------------------------------------------------------------------
# 3 — خريطة الحركة حسب الموقف + عكس الـpan للعربية
# ------------------------------------------------------------------

class TestKenBurnsParams(unittest.TestCase):
    def test_hook_zooms_in_from_full_frame(self):
        p = mlt_stage.ken_burns_params("hook", 5.0)
        self.assertEqual(p["motion"], "zoom_in")
        self.assertEqual(p["zoom_from"], 1.0)
        self.assertEqual(p["zoom_to"], 1.12)
        self.assertEqual(p["geometry_start"], "0/0:720x1280")
        self.assertNotEqual(p["geometry_start"], p["geometry_end"])

    def test_tension_looms_harder_than_setup(self):
        tension = mlt_stage.ken_burns_params("tension", 5.0)
        setup = mlt_stage.ken_burns_params("setup", 5.0)
        self.assertGreater(tension["zoom_to"], setup["zoom_to"])

    def test_vulnerable_holds_still(self):
        p = mlt_stage.ken_burns_params("vulnerable", 5.0)
        self.assertEqual(p["motion"], "hold")
        self.assertEqual(p["zoom_from"], 1.0)
        self.assertEqual(p["zoom_to"], 1.0)
        self.assertEqual(p["geometry_start"], p["geometry_end"])

    def test_twist_punches_then_holds(self):
        # اقتراب ثم تثبيت: النقطتان الأخيرتان بنفس التكبير.
        p = mlt_stage.ken_burns_params("twist", 5.0)
        self.assertEqual(p["motion"], "punch_hold")
        self.assertEqual(len(p["keyframes"]), 3)
        self.assertEqual(p["keyframes"][1][1],
                         p["keyframes"][2][1])
        self.assertNotEqual(p["keyframes"][0][1],
                            p["keyframes"][1][1])
        # الـpunch عند 40% من المدة (149 إطارًا ← 60).
        self.assertEqual(p["keyframes"][1][0], 60)

    def test_payoff_pulls_back(self):
        p = mlt_stage.ken_burns_params("payoff", 5.0)
        self.assertEqual(p["motion"], "zoom_out")
        self.assertGreater(p["zoom_from"], p["zoom_to"])
        self.assertEqual(p["geometry_end"], "0/0:720x1280")

    def test_pan_reversed_for_rtl_by_default(self):
        # الافتراضي الجديد RTL: forward ‏(تقدّم) x تتناقص
        # (يمين ← يسار)، وback ‏(رجوع/ذكرى) x تتزايد.
        fwd = mlt_stage.ken_burns_params("pan", 5.0)
        self.assertTrue(fwd["rtl"])
        self.assertGreater(_geometry_x_from_params(fwd, "start"),
                           _geometry_x_from_params(fwd, "end"))
        back = mlt_stage.ken_burns_params("pan", 5.0,
                                          direction="back")
        self.assertLess(_geometry_x_from_params(back, "start"),
                        _geometry_x_from_params(back, "end"))
        # LTR: العكس تمامًا.
        ltr = mlt_stage.ken_burns_params("pan", 5.0, rtl=False)
        self.assertLess(_geometry_x_from_params(ltr, "start"),
                        _geometry_x_from_params(ltr, "end"))
        ltr_back = mlt_stage.ken_burns_params(
            "pan", 5.0, rtl=False, direction="back")
        self.assertGreater(
            _geometry_x_from_params(ltr_back, "start"),
            _geometry_x_from_params(ltr_back, "end"))

    def test_unknown_moment_raises(self):
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.ken_burns_params("no-such-moment", 5.0)
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.ken_burns_params("pan", 5.0,
                                       direction="sideways")
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.ken_burns_params("hook", 0)

    def test_bare_motion_kind_has_real_default_zoom(self):
        # نوع حركة مباشر بلا لحظة (مثل "zoom_in" وحده) يجب
        # أن يحرّك فعلًا — لا أن يتحول لثبات صامت (zoom 1.0).
        p = mlt_stage.ken_burns_params("zoom_in", 5.0)
        self.assertEqual(p["zoom_to"], 1.12)
        self.assertNotEqual(p["geometry_start"],
                            p["geometry_end"])
        drift = mlt_stage.ken_burns_params("drift_up", 5.0)
        self.assertNotEqual(drift["geometry_start"],
                            drift["geometry_end"])
        punch = mlt_stage.ken_burns_params("punch_hold", 5.0)
        self.assertEqual(punch["zoom_to"], 1.15)

    def test_drift_up_moves_up_on_forward(self):
        p = mlt_stage.ken_burns_params("cta", 5.0)
        self.assertEqual(p["motion"], "drift_up")
        y0 = int(p["geometry_start"].split("/")[1].split(":")[0])
        y1 = int(p["geometry_end"].split("/")[1].split(":")[0])
        self.assertGreater(y0, y1)


def _geometry_x_from_params(params, which):
    # مستطيل MLT بصيغة «X/Y:WxH».
    rect = params["geometry_start"] if which == "start" \
        else params["geometry_end"]
    return int(rect.split("/")[0])


class TestBuildMltMotion(unittest.TestCase):
    def _affine_filters(self, xml_text):
        root = ET.fromstring(xml_text)
        out = []
        for prod in root.findall("producer"):
            for filt in prod.findall("filter"):
                if (filt.get("id") or "").startswith("filter-kb"):
                    out.append(filt)
        return out

    def test_moments_attach_affine_per_scene(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
            moments=["tension", "vulnerable"])
        affines = self._affine_filters(xml_text)
        self.assertEqual(len(affines), 2)
        self.assertEqual(_prop(affines[0], "mlt_service"), "affine")
        # الهندسة عبر transition.rect بصيغة «X/Y:WxH»
        # (خاصية geometry بلا أثر على مرشح affine).
        self.assertEqual(_prop(affines[0], "transition.fill"), "1")
        self.assertEqual(_prop(affines[0], "transition.distort"),
                         "0")
        # tension: اقتراب (هندسة البداية إطار كامل، والنهاية
        # أكبر)؛ وvulnerable: ثبات (بداية = نهاية).
        geo0 = _prop(affines[0], "transition.rect")
        self.assertIn("0=0/0:720x1280", geo0)
        geo1 = _prop(affines[1], "transition.rect")
        start1, end1 = geo1.split(";")
        self.assertEqual(start1.split("=", 1)[1],
                         end1.split("=", 1)[1])

    def test_no_moments_means_no_motion_filters(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO))
        self.assertEqual(self._affine_filters(xml_text), [])

    def test_moments_by_name_dict(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
            moments={"scene2.jpg": "payoff"})
        affines = self._affine_filters(xml_text)
        self.assertEqual(len(affines), 1)
        self.assertEqual(affines[0].get("id"), "filter-kb1")

    def test_moments_length_mismatch_raises(self):
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.build_mlt(
                _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
                moments=["hook"])

    def test_cold_open_segment_uses_its_image_moment(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
            cold_open={"image": "scene2.jpg", "seconds": 2.0},
            moments=["setup", "tension"])
        affines = self._affine_filters(xml_text)
        # 3 منتجات: افتتاح بارد (لحظة scene2 = tension) +
        # scene1 ‏(setup) + scene2 ‏(tension).
        self.assertEqual(len(affines), 3)
        self.assertEqual(affines[0].get("id"), "filter-kb0")


# ------------------------------------------------------------------
# 4 — تراكبات مربوطة بالكلمات
# ------------------------------------------------------------------

class TestResolveOverlayTimings(unittest.TestCase):
    WORDS_MS = [{"word": "قال", "startMs": 0, "endMs": 500},
                {"word": "الرجل", "startMs": 500, "endMs": 1200},
                {"word": "كلمة", "startMs": 1200, "endMs": 2000}]
    WORDS_S = [{"w": "قال", "start": 0.0, "end": 0.5},
               {"w": "الرجل", "start": 0.5, "end": 1.2},
               {"w": "كلمة", "start": 1.2, "end": 2.0}]

    def test_at_word_resolves_from_measured_ms(self):
        resolved, warnings = mlt_stage.resolve_overlay_timings(
            [{"kind": "glow", "text": "الرجل", "at_word": "الرجل"}],
            self.WORDS_MS)
        self.assertEqual(warnings, [])
        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0]["start"], 0.5)
        self.assertEqual(resolved[0]["end"], 2.0)  # glow: 1.5ث
        self.assertEqual(resolved[0]["source"], "word:الرجل")

    def test_whisper_shape_words_resolve(self):
        resolved, _ = mlt_stage.resolve_overlay_timings(
            [{"kind": "list", "text": "كلمة", "at_word": "كلمة"}],
            self.WORDS_S)
        self.assertEqual(resolved[0]["start"], 1.2)

    def test_scene_start_offsets_word_times(self):
        resolved, _ = mlt_stage.resolve_overlay_timings(
            [{"kind": "glow", "text": "قال", "at_word": "قال"}],
            self.WORDS_MS, scene_start=10.0)
        self.assertEqual(resolved[0]["start"], 10.0)

    def test_explicit_start_wins_over_word(self):
        resolved, _ = mlt_stage.resolve_overlay_timings(
            [{"kind": "glow", "text": "x", "at_word": "قال",
              "start": 7.5, "duration": 1.0}],
            self.WORDS_MS)
        self.assertEqual(resolved[0]["start"], 7.5)
        self.assertEqual(resolved[0]["end"], 8.5)
        self.assertEqual(resolved[0]["source"], "explicit")

    def test_word_index_resolves(self):
        resolved, _ = mlt_stage.resolve_overlay_timings(
            [{"kind": "counter", "text": "3", "word_index": 2}],
            self.WORDS_MS)
        self.assertEqual(resolved[0]["start"], 1.2)

    def test_cta_y_is_above_platform_buttons(self):
        resolved, _ = mlt_stage.resolve_overlay_timings(
            [{"kind": "cta", "text": "تابع", "start": 9.0}],
            self.WORDS_MS, height=1280)
        self.assertEqual(resolved[0]["y"], 853)  # ثلثا 1280
        resolved2, _ = mlt_stage.resolve_overlay_timings(
            [{"kind": "glow", "text": "x", "start": 1.0}],
            self.WORDS_MS, height=1280)
        self.assertEqual(resolved2[0]["y"], 1280 - 528)  # اعتماد 2026-12-18

    def test_unspoken_word_warns_and_skips(self):
        resolved, warnings = mlt_stage.resolve_overlay_timings(
            [{"kind": "glow", "text": "غائب",
              "at_word": "كلمة-لم-تُنطق"}],
            self.WORDS_MS)
        self.assertEqual(resolved, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("لم تُنطق", warnings[0])

    def test_bad_word_index_warns_and_skips(self):
        resolved, warnings = mlt_stage.resolve_overlay_timings(
            [{"kind": "glow", "text": "x", "word_index": 99}],
            self.WORDS_MS)
        self.assertEqual(resolved, [])
        self.assertIn("خارج النطاق", warnings[0])

    def test_unknown_kind_raises(self):
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.resolve_overlay_timings(
                [{"kind": "sparkle", "text": "x", "start": 1.0}],
                self.WORDS_MS)

    def test_story_schema_shape_resolves(self):
        # إصلاح دمج (1 ديسمبر): شكل تراكب مخطط القصة من
        # lib/caption_templates.py (camelCase/ms + kind reveal)
        # يُطبَّع إلى شكل المحلل (snake_case/ثوانٍ + glow).
        resolved, warnings = mlt_stage.resolve_overlay_timings(
            [{"kind": "reveal", "text": "الرجل", "atWord": "الرجل",
              "startMs": 500, "endMs": 1200}],
            self.WORDS_MS)
        self.assertEqual(warnings, [])
        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0]["kind"], "glow")
        self.assertEqual(resolved[0]["start"], 0.5)
        self.assertEqual(resolved[0]["end"], 1.2)

    def test_story_schema_hook_ms_resolves(self):
        resolved, warnings = mlt_stage.resolve_overlay_timings(
            [{"kind": "hook", "text": "هوك", "startMs": 0,
              "endMs": 500}],
            self.WORDS_MS)
        self.assertEqual(warnings, [])
        self.assertEqual(resolved[0]["start"], 0.0)
        self.assertEqual(resolved[0]["end"], 0.5)

    def test_build_overlays_roundtrip_resolves(self):
        # تراكبات build_overlays نفسها تُحلّ بلا تحذير —
        # العقد الكامل من مخطط القصة إلى المحلل.
        from lib import caption_templates
        overlays = caption_templates.build_overlays(
            {"cta": {"text": "تابع", "at_word": "كلمة"}},
            self.WORDS_MS)
        resolved, warnings = mlt_stage.resolve_overlay_timings(
            overlays, self.WORDS_MS)
        self.assertEqual(warnings, [])
        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0]["kind"], "cta")
        self.assertEqual(resolved[0]["start"], 1.2)


class TestBuildMltOverlays(unittest.TestCase):
    def _overlay_filters(self, xml_text):
        root = ET.fromstring(xml_text)
        return [f for f in root.findall("tractor/filter")
                if (f.get("id") or "").startswith("filter-overlay")]

    def test_glow_appears_at_word_time_from_manifest(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([_words_phrase()]), "هوك", "/tmp/assets",
            dict(VIDEO),
            overlays=[{"kind": "glow", "text": "الرجل",
                       "at_word": "الرجل"}])
        filters = self._overlay_filters(xml_text)
        self.assertEqual(len(filters), 1)
        self.assertEqual(_prop(filters[0], "argument"), "الرجل")
        self.assertEqual(_prop(filters[0], "in"), "00:00:00.500")
        self.assertEqual(_prop(filters[0], "out"), "00:00:01.967")

    def test_cta_overlay_uses_platform_button_y(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([_words_phrase()]), "هوك", "/tmp/assets",
            dict(VIDEO),
            overlays=[{"kind": "cta", "text": "تابع القناة",
                       "start": 9.0, "duration": 3.0}])
        filters = self._overlay_filters(xml_text)
        self.assertEqual(len(filters), 1)
        x, y, w, h = (int(v) for v in
                      _prop(filters[0], "geometry").split())
        self.assertEqual(y, 853)

    def test_unresolved_overlay_skipped_with_warning(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            xml_text = mlt_stage.build_mlt(
                _manifest([_words_phrase()]), "هوك", "/tmp/assets",
                dict(VIDEO),
                overlays=[{"kind": "glow", "text": "غائب",
                           "at_word": "كلمة-لم-تُنطق"}])
        self.assertEqual(self._overlay_filters(xml_text), [])
        self.assertIn("لم تُنطق", err.getvalue())

    def test_overlay_beyond_total_raises(self):
        with self.assertRaises(mlt_stage.MltError):
            mlt_stage.build_mlt(
                _manifest([_words_phrase()]), "هوك", "/tmp/assets",
                dict(VIDEO),
                overlays=[{"kind": "cta", "text": "تابع",
                           "start": 11.0, "duration": 3.0}])

    def test_explicit_word_timings_used_when_manifest_has_none(self):
        timings = [{"word": "قال", "startMs": 0, "endMs": 500},
                   {"word": "الرجل", "startMs": 500,
                    "endMs": 1200}]
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "هوك", "/tmp/assets", dict(VIDEO),
            overlays=[{"kind": "glow", "text": "الرجل",
                       "at_word": "الرجل"}],
            word_timings=timings)
        filters = self._overlay_filters(xml_text)
        self.assertEqual(len(filters), 1)
        self.assertEqual(_prop(filters[0], "in"), "00:00:00.500")


# ------------------------------------------------------------------
# 5 — تحقق غلاف الهوك في الإطار صفر (بلا تغيير كود)
# ------------------------------------------------------------------

class TestHookTitleFrameZeroVerified(unittest.TestCase):
    def test_hook_title_spec_is_frame_zero_to_3s(self):
        spec = hook_title_lib.hook_title_spec("فجأة مات الملك",
                                              720, 1280)
        self.assertEqual(spec["start"], 0.0)
        self.assertEqual(spec["end"], 3.0)
        self.assertEqual(hook_title_lib.HOOK_TITLE_START, 0.0)
        self.assertEqual(hook_title_lib.HOOK_TITLE_END, 3.0)

    def test_mlt_hook_title_burns_from_frame_zero(self):
        xml_text = mlt_stage.build_mlt(
            _manifest([]), "فجأة مات الملك", "/tmp/assets",
            dict(VIDEO), as_hook_title=True)
        root = ET.fromstring(xml_text)
        hooks = [f for f in root.findall("tractor/filter")
                 if (f.get("id") or "").startswith("filter-hook")]
        self.assertEqual(len(hooks), 1)
        self.assertEqual(_prop(hooks[0], "in"), "00:00:00.000")
        self.assertEqual(_prop(hooks[0], "out"), "00:00:02.967")


if __name__ == "__main__":
    unittest.main()
