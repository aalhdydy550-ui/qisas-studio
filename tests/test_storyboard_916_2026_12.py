#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار جولة أنماط المشاريع (v0.1.68) — ستوريبورد
وعمودي 9:16 وإطار بداية وبطاقة شخصية.

تغطي الأنماط الثمانية المنفَّذة في هذه الجولة (بلا نسخ كود
من أي مستودع ممسوح):
1 مولّد ستوريبورد، 2 قالب عمودي 9:16 + فصل اللغات،
3 9:16 افتراضي + خريطة مقاسات مركزية، 4 إطار بداية أولًا،
5 بطاقة شخصية، 6 مواصفة إطار أول/أخير، 7 الإضاءة تصنع
المزاج، 8 علامة البطل + ثبات الشخصيات.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import avatar_aspect as aspect_lib
from lib import avatar_profiles as profiles_lib
from lib import avatar_prompt as prompt_lib
from lib import capabilities as caps_lib
from lib import first_scene as first_lib
from lib import i18n as i18n_lib
from lib import prompt_expand as expand_lib
from lib.scene_plan import (
    build_storyboard,
    first_frame_specs,
    shot_transition,
)

BRIEF = ("في قرية عين الزيتون عاش حاتم نحاتًا شابًا. "
         "اختفى أخوه سفيان منذ عشر سنوات. "
         "سمع حاتم نداءً من كهف الأسرار. "
         "دخل الكهف ليلًا وحده. "
         "وجد نقشًا جديدًا بخط يد أخيه. "
         "قرأ حاتم الكلمات بصوت مرتجف. "
         "وعرف أن أخاه حيّ يرزق.")


def _has_arabic(text):
    return any("\u0600" <= ch <= "\u06ff" for ch in text)


class TestStoryboard(unittest.TestCase):
    def test_fifty_seconds_is_seven_shots(self):
        board = build_storyboard(BRIEF, target_seconds=50)
        self.assertEqual(len(board), 7)
        for shot in board:
            self.assertEqual(
                set(shot),
                {"shot", "frame_prompt", "motion_prompt",
                 "narrator_text", "duration_seconds", "first_frame",
                 "pulse_phase", "change_points",
                 "continuity_in", "continuity_out"})
            self.assertLessEqual(shot["duration_seconds"], 8)
            self.assertGreater(shot["duration_seconds"], 0)
            self.assertTrue(_has_arabic(shot["narrator_text"]))
            self.assertIn("9:16", shot["frame_prompt"])
            self.assertIn("storybook anime",
                          shot["frame_prompt"])
            self.assertIn("no text in the image",
                          shot["frame_prompt"])
            self.assertIn("warm practical key light",
                          shot["frame_prompt"])
            self.assertIn("9:16", shot["motion_prompt"])
        total = round(sum(s["duration_seconds"] for s in board), 1)
        self.assertEqual(total, 50.0)
        self.assertEqual([s["shot"] for s in board],
                         [1, 2, 3, 4, 5, 6, 7])

    def test_forty_seconds_is_five_shots(self):
        board = build_storyboard(BRIEF, target_seconds=40)
        self.assertEqual(len(board), 5)
        self.assertEqual(round(sum(s["duration_seconds"]
                                   for s in board), 1), 40.0)

    def test_sixty_seconds_needs_eight_shots(self):
        # 7 لقطات × 8 ثوانٍ = 56 كحد أقصى، فهدف 60 ثانية
        # يحتاج 8 لقطات (7.5 ثانية لكل لقطة) — حد موثق.
        board = build_storyboard(BRIEF, target_seconds=60)
        self.assertEqual(len(board), 8)
        for shot in board:
            self.assertLessEqual(shot["duration_seconds"], 8)

    def test_default_target_is_fifty(self):
        import inspect
        sig = inspect.signature(build_storyboard)
        self.assertEqual(sig.parameters["target_seconds"].default, 50)
        self.assertEqual(len(build_storyboard(BRIEF)), 7)

    def test_dict_brief_and_deterministic(self):
        brief = {"title": "كهف الأسرار", "brief": BRIEF}
        first = build_storyboard(brief, target_seconds=50)
        second = build_storyboard(brief, target_seconds=50)
        self.assertEqual(first, second)
        self.assertEqual(first[0]["narrator_text"],
                         "في قرية عين الزيتون عاش حاتم نحاتًا شابًا")

    def test_glossary_names_are_fixed_english_in_frame_prompt(self):
        board = build_storyboard(BRIEF, target_seconds=40)
        joined = " ".join(s["frame_prompt"] for s in board)
        self.assertIn("Hatem", joined)
        self.assertIn("Sufyan", joined)
        self.assertIn("Ain al-Zaytoun", joined)

    def test_invalid_brief_or_target_rejected(self):
        for bad in ("", "   ", None, 42, {}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                build_storyboard(bad)
        for bad_target in (0, -5, 121, "50", True):
            with self.assertRaises(ValueError, msg=repr(bad_target)):
                build_storyboard(BRIEF, target_seconds=bad_target)

    def test_first_frame_specs_and_transition(self):
        board = build_storyboard(BRIEF, target_seconds=40)
        specs = first_frame_specs(board)
        self.assertEqual(len(specs), 5)
        for spec in specs:
            self.assertEqual(spec["size"],
                             {"width": 1024, "height": 1792})
            self.assertEqual(spec["aspect_ratio"], "9:16")
            self.assertIsNone(spec["frame_path"])
        trans = shot_transition(board, 0)
        self.assertEqual(trans["duration_seconds"], 8)
        self.assertEqual(trans["first_frame_prompt"],
                         board[0]["frame_prompt"])
        self.assertEqual(trans["last_frame_prompt"],
                         board[1]["frame_prompt"])
        with self.assertRaises(ValueError):
            shot_transition(board, 4)
        with self.assertRaises(ValueError):
            shot_transition([board[0]], 0)


class TestCentralSizeMap(unittest.TestCase):
    def test_generation_sizes_map(self):
        self.assertEqual(caps_lib.DEFAULT_ASPECT_RATIO, "9:16")
        self.assertEqual(caps_lib.generation_size("9:16"),
                         {"width": 1024, "height": 1792})
        self.assertEqual(caps_lib.generation_size("16:9"),
                         {"width": 1792, "height": 1024})
        self.assertEqual(caps_lib.generation_size("1:1"),
                         {"width": 1024, "height": 1024})
        self.assertEqual(caps_lib.generation_size("4:3"),
                         {"width": 1365, "height": 1024})
        self.assertEqual(caps_lib.generation_size("3:4"),
                         {"width": 1024, "height": 1365})
        self.assertEqual(caps_lib.generation_size(),
                         {"width": 1024, "height": 1792})
        self.assertEqual(caps_lib.default_generation_size(),
                         {"width": 1024, "height": 1792})

    def test_render_size_stays_720x1280(self):
        self.assertEqual(caps_lib.render_size(),
                         {"width": 720, "height": 1280})
        self.assertEqual(caps_lib.first_frame_size(),
                         {"width": 1024, "height": 1792})

    def test_unknown_ratio_rejected(self):
        with self.assertRaises(ValueError):
            caps_lib.generation_size("21:9")
        with self.assertRaises(ValueError):
            caps_lib.generation_size(916)

    def test_capabilities_list_still_eleven(self):
        self.assertEqual(len(caps_lib.list_capabilities()), 11)
        with open(os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "lib", "capabilities.json"), encoding="utf-8") as fh:
            import json
            data = json.load(fh)
        self.assertEqual(len(data["capabilities"]), 11)
        self.assertEqual(data["default_aspect_ratio"], "9:16")
        self.assertEqual(data["generation_sizes"]["9:16"],
                         {"width": 1024, "height": 1792})
        self.assertEqual(data["render_size"],
                         {"width": 720, "height": 1280})


class TestAvatarAspectDefaults(unittest.TestCase):
    def test_default_ratio_and_generation_size(self):
        self.assertEqual(aspect_lib.default_aspect_ratio(), "9:16")
        self.assertEqual(aspect_lib.generation_size(),
                         {"width": 1024, "height": 1792})
        self.assertEqual(aspect_lib.generation_size("16:9"),
                         {"width": 1792, "height": 1024})
        self.assertEqual(aspect_lib.first_frame_size(),
                         {"width": 1024, "height": 1792})

    def test_avatar_output_still_vertical_only(self):
        self.assertEqual(aspect_lib.validate_aspect(720, 1280),
                         {"width": 720, "height": 1280})
        with self.assertRaises(aspect_lib.AvatarAspectError):
            aspect_lib.validate_aspect(1280, 720)


class TestVerticalPromptTemplate(unittest.TestCase):
    def test_frame_prompt_has_studio_constants(self):
        prompt = prompt_lib.build_frame_prompt("A young man enters a cave")
        self.assertIn("Vertical 9:16 1024x1792", prompt)
        self.assertIn("storybook anime style", prompt)
        self.assertIn("consistent characters", prompt)
        self.assertIn("no text in the image", prompt)
        self.assertIn("warm practical key light", prompt)
        self.assertIn("cool fill light", prompt)
        self.assertIn("door gap", prompt)

    def test_frame_prompt_explicit_landscape(self):
        prompt = prompt_lib.build_frame_prompt("A cave", aspect_ratio="16:9")
        self.assertIn("Vertical 9:16 1792x1024", prompt)
        with self.assertRaises(ValueError):
            prompt_lib.build_frame_prompt("A cave", aspect_ratio="21:9")
        with self.assertRaises(prompt_lib.AvatarPromptError):
            prompt_lib.build_frame_prompt("   ")

    def test_motion_prompt_duration_bound(self):
        prompt = prompt_lib.build_motion_prompt("The hero walks", 8)
        self.assertIn("8-second", prompt)
        self.assertIn("9:16", prompt)
        with self.assertRaises(prompt_lib.AvatarPromptError):
            prompt_lib.build_motion_prompt("The hero walks", 9)
        with self.assertRaises(prompt_lib.AvatarPromptError):
            prompt_lib.build_motion_prompt("", 8)

    def test_hero_mark_in_prompts(self):
        perf = prompt_lib.build_performance_prompt(hero_mark="red scarf")
        self.assertIn("Hero mark: red scarf.", perf)
        frame = prompt_lib.build_frame_prompt("A cave",
                                              hero_mark="red scarf")
        self.assertIn("Hero mark: red scarf.", frame)
        motion = prompt_lib.build_motion_prompt("Walks", 8,
                                                hero_mark="red scarf")
        self.assertIn("Hero mark: red scarf.", motion)
        scene = prompt_lib.prompt_from_scene({"hero_mark": "old hat"})
        self.assertIn("Hero mark: old hat.", scene)
        # بلا علامة: لا خانة علامة إطلاقًا (السلوك القديم).
        self.assertNotIn("Hero mark",
                         prompt_lib.build_performance_prompt())
        with self.assertRaises(prompt_lib.AvatarPromptError):
            prompt_lib.build_performance_prompt(hero_mark="  ")

    def test_expand_system_prompt_carries_vertical_template(self):
        system = expand_lib.EXPAND_SYSTEM_PROMPT
        self.assertIn("9:16", system)
        self.assertIn("storybook anime", system)
        self.assertIn("no text baked into the image", system)
        self.assertIn("warm lighting", system)
        self.assertTrue(all(ord(c) < 128 for c in system))


class TestCharacterCards(unittest.TestCase):
    def setUp(self):
        profiles_lib.CHARACTER_CARDS.clear()

    def tearDown(self):
        profiles_lib.CHARACTER_CARDS.clear()

    def test_build_register_get_and_text(self):
        card = profiles_lib.build_character_card(
            "حاتم", "young man with sharp features",
            "dark robe", "earthy browns", hero_mark="red scarf")
        self.assertEqual(card["hero_mark"], "red scarf")
        profiles_lib.register_character_card(card)
        self.assertEqual(profiles_lib.list_character_cards(), ["حاتم"])
        self.assertEqual(profiles_lib.get_character_card("حاتم"), card)
        text = profiles_lib.character_card_text(card)
        self.assertIn("young man with sharp features", text)
        self.assertIn("dark robe", text)
        self.assertIn("earthy browns", text)
        self.assertIn("hero mark: red scarf", text)
        # نص البطاقة يُرفق ببرومبت التوليد.
        framed = prompt_lib.attach_character_card(
            "Vertical 9:16 still.", card)
        self.assertIn("Character reference:", framed)
        self.assertIn("young man with sharp features", framed)

    def test_card_text_from_registered_name(self):
        profiles_lib.register_character_card(
            profiles_lib.build_character_card(
                "جاد", "young water carrier",
                "white robe", "sand and blue"))
        self.assertIn("young water carrier",
                      profiles_lib.character_card_text("جاد"))

    def test_empty_card_field_rejected(self):
        with self.assertRaises(profiles_lib.CharacterCardError):
            profiles_lib.build_character_card("حاتم", "", "robe", "brown")
        with self.assertRaises(profiles_lib.CharacterCardError):
            profiles_lib.get_character_card("غير مسجَّل")

    def test_hardware_profiles_untouched(self):
        self.assertEqual(profiles_lib.list_profiles(),
                         ["a100-bf16", "rtx4090-int8", "t4x2-int8"])


class TestFirstFrameFirst(unittest.TestCase):
    def test_first_frame_spec_defaults(self):
        spec = first_lib.build_first_frame_spec("A cave still")
        self.assertEqual(spec["aspect_ratio"], "9:16")
        self.assertEqual(spec["size"], {"width": 1024, "height": 1792})
        self.assertEqual(spec["duration_seconds"], 8)
        self.assertIsNone(spec["frame_path"])
        with self.assertRaises(first_lib.FirstFrameError):
            first_lib.build_first_frame_spec("  ")

    def test_first_last_frame_spec(self):
        spec = first_lib.build_first_last_frame_spec(
            "A cave entrance", "A cave interior")
        self.assertEqual(spec["duration_seconds"], 8)
        self.assertEqual(spec["size"], {"width": 1024, "height": 1792})
        self.assertIn("8 seconds", spec["transition"])
        with self.assertRaises(first_lib.FirstFrameError):
            first_lib.build_first_last_frame_spec("A", "B",
                                                  duration_seconds=6)
        with self.assertRaises(first_lib.FirstFrameError):
            first_lib.build_first_last_frame_spec("", "B")

    def test_reuse_existing_frame_instead_of_regenerating(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "shot-1.jpg")
            with open(path, "wb") as fh:
                fh.write(b"fake-image")
            self.assertEqual(first_lib.load_first_frame(path), path)
            self.assertEqual(first_lib.reuse_first_frame(path), path)
            record = first_lib.first_frame_record("A cave still", path)
            self.assertTrue(record["exists"])
            missing = os.path.join(td, "shot-2.jpg")
            self.assertIsNone(first_lib.load_first_frame(missing))
            self.assertIsNone(first_lib.reuse_first_frame(missing))
            self.assertFalse(
                first_lib.first_frame_record("A cave", missing)["exists"])


class TestPromptGlossary(unittest.TestCase):
    def test_language_rule(self):
        rule = i18n_lib.prompt_language_rule()
        self.assertEqual(rule["prompt_lang"], "en")
        self.assertEqual(rule["narrator_lang"], "ar")
        self.assertEqual(rule["caption_lang"], "ar")

    def test_glossary_fixed_terms(self):
        self.assertEqual(i18n_lib.glossary_lookup("حاتم"), "Hatem")
        self.assertEqual(i18n_lib.glossary_lookup("سفيان"), "Sufyan")
        self.assertEqual(i18n_lib.glossary_lookup("عين الزيتون"),
                         "Ain al-Zaytoun")
        self.assertEqual(i18n_lib.glossary_lookup("جاد"), "Jad")
        self.assertEqual(i18n_lib.glossary_lookup("طارق"), "Tariq")
        self.assertIsNone(i18n_lib.glossary_lookup("اسم غير مسجَّل"))
        self.assertIsNone(i18n_lib.glossary_lookup(42))

    def test_apply_glossary_longest_first(self):
        text = "دخل الشيخ رشيد واحة السدرة مع جاد"
        applied = i18n_lib.apply_glossary(text)
        self.assertIn("Sheikh Rashid", applied)
        self.assertIn("Al-Sidra", applied)
        self.assertIn("Jad", applied)
        self.assertNotIn("الشيخ رشيد", applied)
        self.assertEqual(i18n_lib.apply_glossary(""), "")


class TestStorySystemDoc(unittest.TestCase):
    def test_vertical_lighting_and_hero_mark_documented(self):
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "lib", "prompts", "story_system.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for fragment in ("9:16", "1024×1792", "720×1280",
                         "البرومبتات إنجليزية",
                         "مصدر ضوء دافئ", "ملء بارد",
                         "علامة البطل", "بطاقة شخصية",
                         "إطار بداية أولًا"):
            self.assertIn(fragment, text, fragment)
        # القواعد الدائمة الست ما زالت موجودة.
        for rule in ("الراوي رجل", "لا يبدأ برقم", "50–60 ثانية",
                     "بكرة 8:30 مساءً", "عندك قصة حصلتلك؟", "#قصص_وعبر"):
            self.assertIn(rule, text, rule)


if __name__ == "__main__":
    unittest.main()
