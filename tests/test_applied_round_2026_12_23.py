#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""جولة التطبيق المجمعة 23 ديسمبر 2026 — بوابات وأنماط من الصفر."""
import unittest

from lib import audio_qc, caption_templates, check, clip_evaluator
from lib import fetch_public, script_check, sfx_kit

GOOD = {
    "title": "القاضي رفض الهدية قدام الناس",
    "hook": "القاضي رفض الهدية قدام الناس",
    "opponent": "التاجر الغني",
    "opponent_threat": "هدد القاضي بفضح سر ابنه",
    "price": "شرف القاضي",
    "phrases": ["القاضي رفض الهدية قدام الناس",
                "التاجر الغني هدده بفضح سر ابنه الليلة",
                "شرف القاضي هيضيع لو سكت عن الحق"],
    "save_reason": "تتعرض عليك أمانة",
    "caption_lines": ["القاضي رفض الهدية",
                      "احفظ القصة دي وارجع لها كل ما اتعرضت عليك أمانة"],
    "comment_question": "لو كنت مكانه هتعمل إيه؟",
    "moral_family": "أمانة", "families_today": ["كرم"],
    "families_72h": ["وفاء"], "mute_test_ok": True,
}


class FierceCriticTest(unittest.TestCase):
    def test_good_script_passes(self):
        self.assertTrue(script_check.fierce_critic_gate(GOOD)["ok"])

    def test_title_leaking_ending_fails(self):
        bad = dict(GOOD, title="قالت له أنا أختك فأعطاها إبلًا وغنمًا")
        gate = script_check.fierce_critic_gate(bad)
        self.assertFalse(gate["ok"])

    def test_undeclared_is_unmeasured(self):
        gate = script_check.fierce_critic_gate({"title": "عنوان"})
        self.assertIsNone(gate["ok"])

    def test_showability_rejects_unlicensed_real_footage(self):
        out = script_check.showability_gate([
            {"beat": "هوك", "source": "flow", "rights_ok": True},
            {"beat": "كشف", "source": "real_footage",
             "rights_ok": False}])
        self.assertFalse(out["ok"])
        self.assertEqual(out["rejected"], ["كشف"])

    def test_sustainability_and_cluster(self):
        self.assertTrue(
            script_check.sustainability_check(20, 50)["ok"])
        self.assertFalse(
            script_check.sustainability_check(19, 50)["ok"])
        self.assertIsNone(script_check.cluster_verdict([10, 12])["ok"])
        verdict = script_check.cluster_verdict(
            [8, 12, 15, 9, 20])
        self.assertEqual(verdict["median"], 12.0)

    def test_comment_mining_excludes_spam(self):
        out = script_check.mine_comment_questions([
            "ليه القاضي رفض الهدية؟",
            "اشترك في قناتي واتساب؟",
            "ليه القاضي رفض الهدية؟"])
        self.assertEqual(len(out), 1)


class AudioCaptionTest(unittest.TestCase):
    def test_intake_never_modifies(self):
        out = audio_qc.eval_intake(codec="wav", silence_ratio=0.1,
                                   noise_floor_db=-50, peak_db=-3)
        self.assertTrue(out["ok"])
        self.assertFalse(out["modified"])
        bad = audio_qc.eval_intake(codec="opus", silence_ratio=0.6)
        self.assertEqual(bad["decision"], "طلب إعادة تسجيل")

    def test_preset_music_only(self):
        out = audio_qc.preset_before_after(
            "music-under-narrator", -20.0, -26.0)
        self.assertEqual(out["delta"], -6.0)
        self.assertFalse(out["narrator_touched"])

    def test_caption_preset_baseline_fixed(self):
        preset = caption_templates.arabic_caption_preset("match-soft")
        self.assertEqual(preset["baseline_pct"], 85.16)
        self.assertEqual(preset["position"], "below-picture")
        with self.assertRaises(caption_templates.CaptionTemplateError):
            caption_templates.arabic_caption_preset("unknown")

    def test_highlight_hook_word(self):
        parts = caption_templates.highlight_hook_word(
            "القاضي رفض الهدية", "رفض")
        self.assertEqual([p["highlighted"] for p in parts],
                         [False, True, False])


class ClipSfxFetchCheckTest(unittest.TestCase):
    def test_manual_timestamps_fail_closed(self):
        ok = clip_evaluator.parse_manual_timestamps(
            "0-50\n60 115", duration=300)
        self.assertTrue(ok["ok"])
        bad = clip_evaluator.parse_manual_timestamps(
            "50-40\nx-y", duration=300)
        self.assertFalse(bad["ok"])

    def test_batch_manifest_editable(self):
        out = clip_evaluator.batch_project_manifest(
            [{"start": 0, "end": 50, "title": "أ"}])
        self.assertTrue(out["clips"][0]["editable_source"])

    def test_external_sfx_select_and_plan(self):
        catalog = sfx_kit.load_external_catalog()
        self.assertEqual(len(catalog), 320)
        snd = sfx_kit.select_external(["whoosh"], catalog=catalog)
        self.assertIsNotNone(snd)
        plan = sfx_kit.plan_external_cue(snd, 10.0)
        self.assertTrue(plan["ok"])
        self.assertFalse(plan["narrator_touched"])
        self.assertEqual(
            sfx_kit.plan_external_cue(None, 1.0)["fallback"], "local")

    def test_judge_and_telemetry_off(self):
        self.assertEqual(fetch_public.judge_run(True)["telemetry"],
                         "off")
        env = fetch_public.telemetry_off_env({})
        self.assertEqual(env["ANONYMIZED_TELEMETRY"], "false")

    def test_export_and_rhythm(self):
        self.assertTrue(check.eval_export(
            720, 1280, 30, "below-picture", "CC0")["ok"])
        self.assertFalse(check.eval_export(
            1280, 720, 30, "top", "unknown")["ok"])
        rhythm = check.rhythm_report([5, 10, 15], 60)
        self.assertEqual(rhythm["longest_hold_s"], 45.0)


if __name__ == "__main__":
    unittest.main()
