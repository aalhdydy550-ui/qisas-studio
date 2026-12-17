#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات خطة المشاهد وسقف Veo (lib.scene_plan) — الجولة 7.

تعمل بـ `python3 -m unittest discover -s tests -v`.
كل الكتابة في مجلدات مؤقتة — لا يُمس config.yaml الحقيقي
ولا أي رصيد Veo فعلي.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import scene_plan

TEXT_8 = ("كان فيه راجل ظالم. سرق مال أخوه. أنكر الوصية. "
          "هرب من القرية. رجعت الرسالة لصاحبتها. انكشف الحق. "
          "اعتذر للناس. وعاش بعدها راضيًا.")


def _cfg(tmpdir, balance=680, cap=None):
    veo = {"balance_units": balance, "renews": "2026-12-13"}
    if cap is not None:
        veo["cap_units"] = cap
    return {
        "paths": {
            "queue_file": os.path.join(tmpdir, "queue.md"),
            "videos_dir": os.path.join(tmpdir, "videos"),
            "runs_dir": os.path.join(tmpdir, "runs"),
        },
        "veo": veo,
    }


class TestBuildScenePlan(unittest.TestCase):
    def _story(self, note="تحتاج جزأين (النص: queue/4-test.txt)"):
        return {"number": 4, "title": "العنزة المباركة", "note": note}

    def test_from_text_file(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            text_path = os.path.join(td, "4-test.txt")
            with open(text_path, "w", encoding="utf-8") as f:
                f.write(TEXT_8)
            real = scene_plan.story_text_path
            scene_plan.story_text_path = lambda c, s: text_path
            try:
                plan = scene_plan.build_scene_plan(cfg, self._story())
            finally:
                scene_plan.story_text_path = real
            self.assertEqual(len(plan["scenes"]), 5)
            self.assertEqual(plan["total_units"], 50)
            self.assertFalse(plan["draft_prompts"])
            self.assertIn("كان فيه راجل ظالم",
                          plan["scenes"][0]["prompt"])

    def test_story_text_path_anchored(self):
        """انحدار: «queue/...» كان يُحلّ مقابل CWD — فمن أي
        مجلد غير studio لا يُوجد الملف أبدًا وتسقط الخطة بصمت
        إلى موجِّهات مسودة."""
        import os
        from lib import paths as paths_lib
        with tempfile.TemporaryDirectory() as td:
            fake_studio = os.path.join(td, "studio")
            queue_dir = os.path.join(fake_studio, "queue")
            os.makedirs(queue_dir)
            text_path = os.path.join(queue_dir, "4-test.txt")
            with open(text_path, "w", encoding="utf-8") as f:
                f.write(TEXT_8)
            elsewhere = os.path.join(td, "elsewhere")
            os.makedirs(elsewhere)
            old_cwd = os.getcwd()
            old_root = paths_lib.WORKSPACE_ROOT
            # الحصر داخل مساحة العمل باقٍ — رقّع جذرها إلى
            # المجلد المؤقت لهذا الاختبار فقط.
            paths_lib.WORKSPACE_ROOT = td
            os.chdir(elsewhere)
            try:
                found = scene_plan.story_text_path(
                    _cfg(td), self._story(),
                    studio_dir=fake_studio)
            finally:
                os.chdir(old_cwd)
                paths_lib.WORKSPACE_ROOT = old_root
            self.assertEqual(found, text_path)

    def test_story_text_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            story = {"number": 4, "title": "العنزة المباركة",
                     "note": "النص: queue/../../etc/passwd"}
            self.assertIsNone(
                scene_plan.story_text_path(_cfg(td), story,
                                           studio_dir=td))

    def test_draft_when_no_text(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            plan = scene_plan.build_scene_plan(cfg, self._story())
            self.assertTrue(plan["draft_prompts"])
            self.assertEqual(len(plan["scenes"]), 5)
            self.assertIn("العنزة المباركة",
                          plan["scenes"][0]["prompt"])

    def test_fewer_clips(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            plan = scene_plan.build_scene_plan(cfg, self._story(),
                                               clips=3)
            self.assertEqual(len(plan["scenes"]), 3)
            self.assertEqual(plan["total_units"], 30)

    def test_invalid_clips(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            with self.assertRaises(ValueError):
                scene_plan.build_scene_plan(cfg, self._story(), clips=0)
            with self.assertRaises(ValueError):
                scene_plan.build_scene_plan(cfg, self._story(), clips=13)

    def test_cap_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td, cap=40)
            with self.assertRaises(scene_plan.CapError) as cm:
                scene_plan.build_scene_plan(cfg, self._story())
            self.assertIn("يتجاوز سقف", str(cm.exception))

    def test_cap_exact_passes(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td, cap=50)
            plan = scene_plan.build_scene_plan(cfg, self._story())
            self.assertEqual(plan["total_units"], 50)

    def test_balance_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td, balance=40)
            with self.assertRaises(scene_plan.CapError) as cm:
                scene_plan.build_scene_plan(cfg, self._story())
            self.assertIn("الرصيد", str(cm.exception))

    def test_save_and_format(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            plan = scene_plan.build_scene_plan(cfg, self._story())
            path = scene_plan.save_plan(plan, cfg["paths"]["runs_dir"])
            self.assertTrue(os.path.isfile(path))
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["total_units"], 50)
            text = scene_plan.format_plan(plan)
            self.assertIn("العنزة المباركة", text)
            self.assertIn("50 وحدة", text)


class TestRequestApproval(unittest.TestCase):
    PLAN = {"total_units": 120, "scenes": []}

    def test_auto_approve(self):
        self.assertTrue(scene_plan.request_approval(
            self.PLAN, auto_approve=True, is_tty=True,
            input_fn=lambda prompt: "لا"))

    def test_non_tty_proceeds(self):
        self.assertTrue(scene_plan.request_approval(
            self.PLAN, auto_approve=False, is_tty=False,
            input_fn=lambda prompt: "لا"))

    def test_tty_yes(self):
        self.assertTrue(scene_plan.request_approval(
            self.PLAN, auto_approve=False, is_tty=True,
            input_fn=lambda prompt: "نعم"))

    def test_tty_no(self):
        self.assertFalse(scene_plan.request_approval(
            self.PLAN, auto_approve=False, is_tty=True,
            input_fn=lambda prompt: "لا"))


class TestShotMotion(unittest.TestCase):
    """حقول حركة اللقطات + بوابة «الستوريبورد أولًا»
    (جولة «الفيديو ككود» 5 ديسمبر 2026)."""

    def _board(self):
        return scene_plan.build_storyboard(TEXT_8, target_seconds=50)

    def test_valid_motion_fields_accepted(self):
        board = scene_plan.apply_shot_motion(
            self._board(),
            {1: {"motion_in": "zoom_in", "easing": "ease_out",
                 "motion_timing": {"start": 0.0, "end": 5.0},
                 "motion_hold": 1.0, "motion_target": "title"},
             2: {"motion_in": "pan_left", "easing": "linear",
                 "motion_target": "caption"}})
        self.assertEqual(board[0]["motion_in"], "zoom_in")
        self.assertEqual(board[0]["easing"], "ease_out")
        self.assertEqual(board[0]["motion_timing"],
                         {"start": 0.0, "end": 5.0})
        self.assertEqual(board[0]["motion_hold"], 1.0)
        self.assertEqual(board[0]["motion_target"], "title")
        self.assertEqual(board[1]["motion_in"], "pan_left")
        # الغائب يُملأ افتراضيًا من مدة اللقطة.
        self.assertEqual(board[1]["motion_timing"],
                         {"start": 0.0,
                          "end": board[1]["duration_seconds"]})
        self.assertEqual(board[1]["easing"], "linear")
        self.assertEqual(board[1]["motion_hold"], 0.0)
        self.assertEqual(board[1]["motion_target"], "caption")
        # افتراضيات كاملة بلا motions.
        defaults = scene_plan.apply_shot_motion(self._board())
        for shot in defaults:
            self.assertEqual(shot["motion_in"], "none")
            self.assertEqual(shot["motion_timing"],
                             {"start": 0.0,
                              "end": shot["duration_seconds"]})

    def test_apply_by_shot_number_and_no_mutation(self):
        original = self._board()
        snapshot = [dict(shot) for shot in original]
        moved = scene_plan.apply_shot_motion(
            original, {3: {"motion_in": "slide_up"}})
        self.assertEqual(moved[2]["motion_in"], "slide_up")
        self.assertEqual(moved[0]["motion_in"], "none")
        # اللوحة الأصلية بلا مساس — ومفاتيحها كما يثبّتها
        # اختبار انحدار الستوريبورد بالضبط.
        self.assertEqual(original, snapshot)
        self.assertEqual(
            set(original[0]),
            {"shot", "frame_prompt", "motion_prompt",
             "narrator_text", "duration_seconds", "first_frame",
             "pulse_phase", "change_points",
             "continuity_in", "continuity_out"})

    def test_unknown_motion_field_rejected(self):
        with self.assertRaises(ValueError) as cm:
            scene_plan.apply_shot_motion(
                self._board(),
                {1: {"motion_speed": "fast"}})
        message = str(cm.exception)
        self.assertIn("1", message)
        self.assertIn("motion_speed", message)
        # motion_prompt القائم ليس حقل حركة مجهولًا.
        board = self._board()
        self.assertTrue(scene_plan.validate_shot_motion(board[0]))

    def test_invalid_easing_motion_target_rejected(self):
        for bad in ({"easing": "bounce"},
                    {"motion_in": "spin"},
                    {"motion_target": "hero"},
                    {"motion_in": 42},
                    {"motion_timing": {"start": 5.0, "end": 5.0}},
                    {"motion_timing": {"start": -1.0, "end": 2.0}},
                    {"motion_timing": {"start": 0.0, "end": 99.0}},
                    {"motion_timing": {"start": 0.0}},
                    {"motion_hold": -0.5},
                    {"motion_hold": "still"},
                    {"motion_timing": {"start": 0.0, "end": 6.0},
                     "motion_hold": 2.0}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                scene_plan.apply_shot_motion(self._board(), {1: bad})

    def test_motion_spec_length_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            scene_plan.apply_shot_motion(self._board(), [{}])
        with self.assertRaises(ValueError):
            scene_plan.apply_shot_motion(self._board(), {99: {}})

    def test_gate_blocks_motion_plan_when_unlocked(self):
        board = self._board()
        self.assertFalse(scene_plan.timings_locked(board))
        with self.assertRaises(ValueError) as cm:
            scene_plan.build_motion_plan(board)
        message = str(cm.exception)
        self.assertIn("الستوريبورد أولًا", message)
        self.assertIn("1", message)

    def test_gate_passes_when_locked(self):
        locked = scene_plan.lock_timings(self._board())
        self.assertTrue(scene_plan.timings_locked(locked))
        self.assertEqual(locked[0]["start_seconds"], 0.0)
        self.assertEqual(locked[0]["end_seconds"],
                         locked[0]["duration_seconds"])
        self.assertEqual(locked[1]["start_seconds"],
                         locked[0]["end_seconds"])
        plan = scene_plan.build_motion_plan(locked)
        self.assertEqual(len(plan), 7)
        self.assertEqual(plan[0]["motion_in"], "none")
        self.assertEqual(plan[0]["motion_timing"],
                         {"start": 0.0,
                          "end": plan[0]["duration_seconds"]})
        self.assertEqual(plan[0]["start_seconds"], 0.0)
        total = round(sum(p["duration_seconds"] for p in plan), 1)
        self.assertEqual(total, 50.0)

    def test_gate_rejects_gap_and_bad_duration(self):
        locked = scene_plan.lock_timings(self._board())
        gapped = [dict(s) for s in locked]
        gapped[1]["start_seconds"] = gapped[1]["start_seconds"] + 1.0
        self.assertFalse(scene_plan.timings_locked(gapped))
        with self.assertRaises(ValueError):
            scene_plan.build_motion_plan(gapped)
        broken = [dict(s) for s in locked]
        broken[0]["end_seconds"] = broken[0]["end_seconds"] + 0.5
        self.assertFalse(scene_plan.timings_locked(broken))

    def test_locked_plan_carries_explicit_motion(self):
        moved = scene_plan.apply_shot_motion(
            self._board(),
            {2: {"motion_in": "pan_right", "easing": "ease_in_out",
                 "motion_target": "caption"}})
        plan = scene_plan.build_motion_plan(
            scene_plan.lock_timings(moved))
        self.assertEqual(plan[1]["motion_in"], "pan_right")
        self.assertEqual(plan[1]["easing"], "ease_in_out")
        self.assertEqual(plan[1]["motion_target"], "caption")
        self.assertEqual(plan[0]["motion_in"], "none")


class TestPulsePhases(unittest.TestCase):
    """محرك نبض 5 مراحل — عقد س2 (مسح stickman §3 بند 2)."""

    def _board(self, phases):
        return [{"shot": i + 1, "duration_seconds": 4.0,
                 "pulse_phase": phase}
                for i, phase in enumerate(phases)]

    def test_five_shots_exact_distribution(self):
        board = scene_plan.assign_pulse_phases(
            [{"shot": i + 1} for i in range(5)])
        self.assertEqual(
            [s["pulse_phase"] for s in board],
            ["hook", "break", "secret", "truth", "question"])
        self.assertTrue(scene_plan.validate_pulse_phases(board))

    def test_two_shots_hook_and_question(self):
        board = scene_plan.assign_pulse_phases(
            [{"shot": 1}, {"shot": 2}])
        self.assertEqual([s["pulse_phase"] for s in board],
                         ["hook", "question"])
        self.assertTrue(scene_plan.validate_pulse_phases(board))

    def test_generated_seven_shots_first_hook_last_question(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        self.assertEqual(len(board), 7)
        self.assertEqual(board[0]["pulse_phase"], "hook")
        self.assertEqual(board[-1]["pulse_phase"], "question")
        self.assertEqual(set(s["pulse_phase"] for s in board),
                         set(scene_plan.PULSE_PHASES))
        self.assertEqual(
            [s["pulse_phase"] for s in board],
            ["hook", "break", "break", "secret", "secret",
             "truth", "question"])
        self.assertTrue(scene_plan.validate_pulse_phases(board))
        # معاني المراحل الخمس موثقة، والمرحلة 5 سؤال مفتوح/
        # عبرة بلا صيغة مرقمة (محذوفة 2026-12-17).
        self.assertEqual(len(scene_plan.PULSE_PHASE_MEANINGS), 5)
        self.assertIn("بلا خيارات مرقمة",
                      scene_plan.PULSE_PHASE_MEANINGS["question"])
        self.assertNotIn("اكتب 1 أو 2",
                         scene_plan.PULSE_PHASE_MEANINGS["question"])

    def test_assign_does_not_mutate(self):
        original = [{"shot": 1}, {"shot": 2}, {"shot": 3}]
        snapshot = [dict(s) for s in original]
        assigned = scene_plan.assign_pulse_phases(original)
        self.assertEqual(original, snapshot)
        self.assertEqual(assigned[0]["pulse_phase"], "hook")
        self.assertEqual(assigned[-1]["pulse_phase"], "question")

    def test_unknown_phase_rejected(self):
        with self.assertRaises(ValueError) as cm:
            scene_plan.validate_pulse_phases(
                self._board(["hook", "climax", "question"]))
        self.assertIn("climax", str(cm.exception))

    def test_wrong_order_rejected(self):
        for bad in (["hook", "secret", "break", "truth", "question"],
                    ["hook", "break", "question", "truth"],
                    ["break", "hook", "question"]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                scene_plan.validate_pulse_phases(self._board(bad))

    def test_missing_hook_or_question_rejected(self):
        with self.assertRaises(ValueError):
            scene_plan.validate_pulse_phases(
                self._board(["break", "secret", "truth", "question"]))
        with self.assertRaises(ValueError):
            scene_plan.validate_pulse_phases(
                self._board(["hook", "break", "secret", "truth"]))
        with self.assertRaises(ValueError):
            scene_plan.validate_pulse_phases(
                self._board(["hook", "break", "secret", "question",
                             "truth"]))

    def test_empty_or_bad_board_rejected(self):
        with self.assertRaises(ValueError):
            scene_plan.validate_pulse_phases([])
        with self.assertRaises(ValueError):
            scene_plan.assign_pulse_phases([])
        with self.assertRaises(ValueError):
            scene_plan.validate_pulse_phases([{"shot": 1}])


class TestDensity(unittest.TestCase):
    """وصفة الكثافة البصرية — تغيير كل 2–3 ثوانٍ (عقد س2)."""

    def _board(self, specs):
        return [{"shot": i + 1, "duration_seconds": duration,
                 "change_points": list(points)}
                for i, (duration, points) in enumerate(specs)]

    def test_generated_board_passes(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        self.assertTrue(scene_plan.validate_density(board))
        gaps = scene_plan.density_gaps(board)
        self.assertTrue(gaps)
        self.assertLessEqual(max(gaps), 3.0)
        # كل لقطة تحمل تغييرًا في بدايتها، والطويلة
        # (> 6ث) تحمل وسطها أيضًا.
        for shot in board:
            self.assertEqual(shot["change_points"][0], 0.0)
            if shot["duration_seconds"] > 6.0:
                self.assertEqual(len(shot["change_points"]), 3)

    def test_gap_over_three_rejected(self):
        board = self._board([(8.0, [0.0]), (8.0, [0.0])])
        self.assertIn(8.0, scene_plan.density_gaps(board))
        with self.assertRaises(ValueError) as cm:
            scene_plan.validate_density(board)
        self.assertIn("8.0", str(cm.exception))
        # لقطة واحدة 4 ثوانٍ بلا تغيير وسطي مرفوضة أيضًا.
        with self.assertRaises(ValueError):
            scene_plan.validate_density(self._board([(4.0, [0.0])]))

    def test_density_gaps_values(self):
        board = self._board([(6.0, [0.0, 3.0])])
        self.assertEqual(scene_plan.density_gaps(board), [3.0, 3.0])
        # بدايات/نهايات اللقطات تغييرات: لقطتان 3 ثوانٍ
        # بلا نقاط وسطية فجواتهما 3.0 وتجتازان الحد.
        board = self._board([(3.0, [0.0]), (3.0, [0.0])])
        self.assertEqual(scene_plan.density_gaps(board), [3.0, 3.0])
        self.assertTrue(scene_plan.validate_density(board))

    def test_tighter_max_gap_rejected_and_invalid_rejected(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        # فجوات المولّد 2.3–2.4ث فترفض سقف 2.0ث.
        with self.assertRaises(ValueError):
            scene_plan.validate_density(board, max_gap=2.0)
        for bad_gap in (0, -1.0, "3"):
            with self.assertRaises(ValueError, msg=repr(bad_gap)):
                scene_plan.validate_density(board, max_gap=bad_gap)

    def test_change_point_outside_shot_rejected(self):
        with self.assertRaises(ValueError):
            scene_plan.validate_density(
                self._board([(4.0, [0.0, 5.0])]))
        with self.assertRaises(ValueError):
            scene_plan.validate_density(
                self._board([(4.0, [0.0, -1.0])]))
        with self.assertRaises(ValueError):
            scene_plan.validate_density(
                [{"shot": 1, "duration_seconds": 4.0,
                  "change_points": "now"}])


class TestShotTableAndContinuity(unittest.TestCase):
    """جدول لقطات بأزمنة نهائية + واجهات استمرارية (عقد س2)."""

    def test_shot_table_contiguous_and_total(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        table = scene_plan.shot_table(board)
        self.assertEqual(len(table), 7)
        self.assertEqual(table[0]["start_seconds"], 0.0)
        self.assertEqual(table[-1]["end_seconds"], 50.0)
        total = round(sum(r["duration_seconds"] for r in table), 1)
        self.assertEqual(total, 50.0)
        for i, row in enumerate(table):
            self.assertEqual(row["shot"], i + 1)
            self.assertEqual(row["pulse_phase"],
                             board[i]["pulse_phase"])
            self.assertEqual(row["narrator_text"],
                             board[i]["narrator_text"])
            if i:
                self.assertEqual(row["start_seconds"],
                                 table[i - 1]["end_seconds"])
            self.assertEqual(
                round(row["end_seconds"] - row["start_seconds"], 1),
                row["duration_seconds"])

    def test_generated_continuity_passes(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        self.assertTrue(scene_plan.validate_continuity(board))
        for i in range(len(board) - 1):
            self.assertEqual(board[i]["continuity_out"],
                             board[i + 1]["continuity_in"])
            for field in scene_plan.CONTINUITY_FIELDS:
                self.assertIn(field, board[i]["continuity_out"])
                self.assertIsInstance(
                    board[i]["continuity_out"][field], str)

    def test_continuity_mismatch_rejected(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        broken = [dict(s) for s in board]
        broken[0] = dict(broken[0])
        broken[0]["continuity_out"] = dict(
            broken[0]["continuity_out"])
        broken[0]["continuity_out"]["pose"] = \
            "seated, leaning forward"
        with self.assertRaises(ValueError) as cm:
            scene_plan.validate_continuity(broken)
        self.assertIn("1", str(cm.exception))
        self.assertIn("2", str(cm.exception))

    def test_continuity_missing_rejected(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        broken = [dict(s) for s in board]
        broken[1] = dict(broken[1])
        del broken[1]["continuity_in"]
        with self.assertRaises(ValueError):
            scene_plan.validate_continuity(broken)
        broken = [dict(s) for s in board]
        broken[0] = dict(broken[0])
        broken[0]["continuity_out"] = dict(
            broken[0]["continuity_out"])
        broken[0]["continuity_out"]["camera_motion"] = ""
        with self.assertRaises(ValueError):
            scene_plan.validate_continuity(broken)

    def test_shot_table_requires_pulse_phase(self):
        board = [{"shot": 1, "duration_seconds": 4.0,
                  "narrator_text": "نص"}]
        with self.assertRaises(ValueError):
            scene_plan.shot_table(board)
        with self.assertRaises(ValueError):
            scene_plan.shot_table([])


class TestStoryboardS2Regression(unittest.TestCase):
    """انحدار: build_storyboard القديم لم يتغيّر — عدد
    اللقطات والمدد والمجموع كما كان، والمفاتيح الستة
    القديمة حاضرة بقيمها (المفاتيح الأربعة الجديدة إضافة
    فقط — انظر عقد س2 في lib/scene_plan.py)."""

    OLD_KEYS = {"shot", "frame_prompt", "motion_prompt",
                "narrator_text", "duration_seconds", "first_frame"}
    NEW_KEYS = {"pulse_phase", "change_points",
                "continuity_in", "continuity_out"}

    def test_counts_durations_total_unchanged(self):
        for target, shots in ((50, 7), (56, 7), (60, 8), (40, 5)):
            board = scene_plan.build_storyboard(TEXT_8,
                                                target_seconds=target)
            self.assertEqual(len(board), shots)
            for shot in board:
                self.assertLessEqual(shot["duration_seconds"], 8)
                self.assertGreater(shot["duration_seconds"], 0)
            total = round(sum(s["duration_seconds"]
                              for s in board), 1)
            self.assertEqual(total, float(target))

    def test_old_keys_present_and_new_keys_added(self):
        board = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        self.assertEqual(board[0]["narrator_text"],
                         "كان فيه راجل ظالم سرق مال أخوه")
        self.assertIn("9:16", board[0]["frame_prompt"])
        for shot in board:
            self.assertTrue(self.OLD_KEYS <= set(shot))
            self.assertTrue(self.NEW_KEYS <= set(shot))

    def test_deterministic(self):
        first = scene_plan.build_storyboard(TEXT_8,
                                            target_seconds=50)
        second = scene_plan.build_storyboard(TEXT_8,
                                             target_seconds=50)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
