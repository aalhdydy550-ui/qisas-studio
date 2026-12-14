#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات scene-style: كتالوج أساليب مشاهد أصلية واقتراح
ووصفة نسخ وفحص لقطة اختبار (أنماط مسح cpp-3d-styles من
الصفر — بلا محرك ولا أساليب ولا وصفات منقولة)."""
import json
import os
import subprocess
import sys
import unittest

from lib import scene_style as ss

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cli(*argv):
    env = dict(os.environ)
    env.pop("PYTHONNOUSERSITE", None)
    return subprocess.run(
        [sys.executable, "studio.py"] + list(argv),
        cwd=ROOT, capture_output=True, text=True, env=env,
        timeout=120)


class TestCatalog(unittest.TestCase):
    def test_catalog_size_and_unique_ids(self):
        styles = ss.list_styles()
        self.assertGreaterEqual(len(styles), 12)
        self.assertLessEqual(len(styles), 20)
        ids = [s["id"] for s in styles]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_style_complete(self):
        for s in ss.list_styles():
            for field in ("name", "lighting", "palette",
                          "camera", "motion", "mood",
                          "effect", "caution", "prompt_en"):
                self.assertTrue(s[field].strip(),
                                "%s.%s" % (s["id"], field))
            self.assertTrue(s["genres"], s["id"])
            self.assertTrue(s["tags"], s["id"])

    def test_list_filter_by_genre_and_tag(self):
        horror = ss.list_styles("رعب")
        self.assertIn("bayt-qadim",
                      [s["id"] for s in horror])
        self.assertEqual(ss.list_styles("وسم-غير-موجود"), [])

    def test_get_unknown_names_alternatives(self):
        with self.assertRaises(ss.SceneStyleError) as ctx:
            ss.get_style("nope")
        self.assertIn("fajr-hara", str(ctx.exception))


class TestSuggest(unittest.TestCase):
    def test_genre_and_mood_recommendation(self):
        r = ss.suggest(genre="ظلم", mood="قهر")
        self.assertTrue(r["matched"])
        self.assertLessEqual(r["count"], 3)
        self.assertEqual(r["recommended"], "mahkama-bard")
        self.assertIn("أثره على إحساس الفيلم",
                      r["recommendation"])
        scores = [s["score"] for s in r["suggestions"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_text_tags_match(self):
        r = ss.suggest(text="طفل يلعب قرب أمه في الصباح")
        self.assertTrue(r["matched"])
        self.assertIn("tifl-bari",
                      [s["id"] for s in r["suggestions"]])

    def test_no_match_declared_with_fallback(self):
        r = ss.suggest(genre="خيال علمي فضائي")
        self.assertFalse(r["matched"])
        self.assertEqual(r["count"], 3)
        self.assertTrue(all(s["score"] == 0
                            for s in r["suggestions"]))

    def test_empty_input_refused(self):
        with self.assertRaises(ss.SceneStyleError):
            ss.suggest()


class TestRecipe(unittest.TestCase):
    def test_video_recipe_copy_block(self):
        r = ss.recipe("fajr-hara",
                      scene="رجل عجوز يمد يده لابنه")
        self.assertIn("فجر الحارة", r["recipe_ar"])
        self.assertIn("9:16", r["prompt_en"])
        self.assertIn("no text in frame", r["prompt_en"])
        self.assertIn(r["prompt_en"], r["copy_block"])
        self.assertIn("أسفلها", r["recipe_ar"])

    def test_image_recipe_freezes_peak(self):
        r = ss.recipe("bayt-qadim", kind="image")
        self.assertIn("peak moment", r["prompt_en"])
        self.assertIn("مجمّدة", r["recipe_ar"])

    def test_bad_kind_and_style_refused(self):
        with self.assertRaises(ss.SceneStyleError):
            ss.recipe("fajr-hara", kind="audio")
        with self.assertRaises(ss.SceneStyleError):
            ss.recipe("unknown-style")


class TestShotTest(unittest.TestCase):
    def test_checklist_core_items(self):
        r = ss.shot_test(style_id="bayt-qadim",
                         scene="رجل يفتح الباب ويرتجف",
                         seconds=6)
        joined = " ".join(r["checklist"])
        for needle in ("صامتة", "الإطار الأول", "ذروة",
                       "الوجه", "9:16", "محذور أسلوب"):
            self.assertIn(needle, joined)
        self.assertEqual(r["warnings"], [])

    def test_warnings_for_long_and_empty_scene(self):
        r = ss.shot_test(scene="غرفة مظلمة", seconds=12)
        joined = " ".join(r["warnings"])
        self.assertIn("طويلة", joined)
        self.assertIn("بلا شخصية", joined)
        self.assertIn("بلا فعل", joined)

    def test_bad_seconds_refused(self):
        with self.assertRaises(ss.SceneStyleError):
            ss.shot_test(seconds=0)
        with self.assertRaises(ss.SceneStyleError):
            ss.shot_test(seconds="كثير")


class TestCliWiring(unittest.TestCase):
    def test_cli_list_and_suggest_json(self):
        proc = _cli("--json", "scene-style", "suggest",
                    "--genre", "رعب")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["recommended"], "bayt-qadim")

    def test_cli_recipe_and_shot_test(self):
        proc = _cli("scene-style", "recipe", "faraj-shams",
                    "--scene", "رجل يرفع وجهه للشمس")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("PROMPT:", proc.stdout)
        proc = _cli("scene-style", "shot-test",
                    "--scene", "طفل يضحك", "--seconds", "5")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("صامتة أولًا", proc.stdout)

    def test_cli_unknown_style_fails_arabic(self):
        proc = _cli("scene-style", "recipe", "nope")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("أسلوب مجهول", proc.stdout)

    def test_command_in_video_group_and_help(self):
        from lib import command_groups, help_ar
        self.assertIn("scene-style",
                      command_groups.GROUPS["video"])
        self.assertIn("scene-style",
                      [name for name, _d, _e
                       in help_ar.COMMANDS])


if __name__ == "__main__":
    unittest.main()
