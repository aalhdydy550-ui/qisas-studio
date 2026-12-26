#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""جولة التطبيق المجمعة 23 ديسمبر 2026 — بوابات وأنماط من الصفر."""
import json
import os
import tempfile
import unittest

from lib import audio_qc, caption_templates, check, clip_evaluator
from lib import fetch_public, higgsfield_patterns
from lib import html_frame, pre_push_gate
from lib import relay_kit, script_check, sfx_kit
from lib import transcript_edit

GOOD = {
    "title": "القاضي رفض هدية تفضح شرف ابنه",
    "hook": "القاضي رفض هدية تفضح شرف ابنه",
    "opponent": "التاجر الغني",
    "opponent_threat": "هدد القاضي بفضح سر ابنه",
    "price": "شرف ابنه",
    "phrases": ["القاضي رفض هدية تفضح شرف ابنه",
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
        gate = script_check.fierce_critic_gate(GOOD)
        self.assertTrue(gate["ok"])
        self.assertEqual(len(gate["items"]), 9)
        generic = dict(GOOD, title="قصة مؤثرة لن تصدق",
                       hook="قصة مؤثرة لن تصدق")
        self.assertFalse(script_check.taste_review(generic)["ok"])
        self.assertFalse(
            script_check.fierce_critic_gate(generic)["ok"])

    def test_price_in_third_phrase_rejected_item38(self):
        # حالة «التاجر» مساء 26 ديسمبر 2026: ثمنه في العبارة
        # الثالثة لا داخل الهوك — بند 38 المحدّث يرفض تكراره
        # في أي تجميد جديد (النص المجمّد بتسجيل عمر لا يُمسّ).
        trader = dict(
            GOOD,
            title="تاجر اختبر تلات ولاد بألغاز مستحيلة؟",
            hook="تاجر اختبر تلات ولاد بألغاز مستحيلة؟",
            price="فرصة عمره في الشغل",
            phrases=[
                "تاجر اختبر تلات ولاد بألغاز مستحيلة؟",
                "وكريم وسامي جاوبوا بثقة والتاجر هز راسه!",
                "لو الولد الصغير غروره غلبه، "
                "فرصة عمره في الشغل تضيع."])
        gate = script_check.fierce_critic_gate(trader)
        self.assertFalse(gate["ok"])
        item = [i for i in gate["items"]
                if i["name"].startswith("هوك بند 38")][0]
        self.assertFalse(item["ok"])
        self.assertIn("عبارة 3", item["detail"])
        # الحالة السليمة: الثمن داخل عبارة الهوك نفسها.
        good = dict(
            trader, title="تاجر هيضيّع فرصة شغل الصغير؟",
            hook="تاجر هيضيّع فرصة شغل الصغير؟",
            price="فرصة شغل الصغير",
            phrases=["تاجر هيضيّع فرصة شغل الصغير؟",
                     "وكريم وسامي جاوبوا بثقة والتاجر هز راسه!",
                     "الصغير سكت وقال: أنا مش عارف أجاوب."])
        gate = script_check.fierce_critic_gate(good)
        item = [i for i in gate["items"]
                if i["name"].startswith("هوك بند 38")][0]
        self.assertTrue(item["ok"], item["detail"])

    def test_abstract_hook_actor_rejected_item38(self):
        # «كلمة حق وقفت قدام جنود الحاكم؟» 5.43% في 25 ديسمبر.
        bad = dict(
            GOOD, title="كلمة حق وقفت قدام جنود الحاكم؟",
            hook="كلمة حق وقفت قدام جنود الحاكم؟",
            price="جنود الحاكم",
            phrases=["كلمة حق وقفت قدام جنود الحاكم؟",
                     "الشيخ قال كلمة واحدة قدام الجنود!",
                     "عيال القرية ممكن تموت من الجوع."])
        gate = script_check.fierce_critic_gate(bad)
        self.assertFalse(gate["ok"])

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
        # Hermetic (إصلاح CI #520): كتالوج fixture في مجلد مؤقت،
        # لا مكتبة البيت الخارجية (320 محليًا وغائبة في CI فأسقطت
        # الاختبار). الغياب نفسه يُختبر: فارغ ورجوع للمحلي.
        with tempfile.TemporaryDirectory() as td:
            sounds = [{
                "id": "s%d" % i, "file": "s%d.wav" % i,
                "tags": ["whoosh"] if i == 0 else ["other"],
                "avoid_for": [], "sync": {"at": 0.5},
                "under_voiceover_db": -30.0} for i in range(320)]
            with open(os.path.join(td, "sounds.json"), "w",
                      encoding="utf-8") as fh:
                json.dump({"license": "CC0-1.0", "sounds": sounds}, fh)
            open(os.path.join(td, "s0.wav"), "wb").close()
            catalog = sfx_kit.load_external_catalog(base_dir=td)
            self.assertEqual(len(catalog), 320)
            snd = sfx_kit.select_external(["whoosh"],
                                          catalog=catalog)
            self.assertIsNotNone(snd)
            plan = sfx_kit.plan_external_cue(snd, 10.0, base_dir=td)
            self.assertTrue(plan["ok"])
            self.assertEqual(plan["start_s"], 9.5)
            self.assertFalse(plan["narrator_touched"])
            self.assertEqual(sfx_kit.load_external_catalog(
                base_dir=os.path.join(td, "absent")), [])
        self.assertEqual(
            sfx_kit.plan_external_cue(None, 1.0)["fallback"], "local")

    def test_judge_and_telemetry_off(self):
        self.assertEqual(fetch_public.judge_run(True)["telemetry"],
                         "off")
        env = fetch_public.telemetry_off_env({})
        self.assertEqual(env["ANONYMIZED_TELEMETRY"], "false")
        self.assertEqual(fetch_public.quota_guard(85, 100)["action"],
                         "warn")
        hard = fetch_public.quota_guard(100, 100, status=429)
        self.assertTrue(hard["hard_stop"])
        self.assertEqual(hard["action"], "wait_reset_or_local")
        diag = check.two_number_diagnosis(1.0, 65.0)
        self.assertEqual(diag["weakest"], "thumbnail_ctr")
        self.assertIsNone(check.two_number_diagnosis(None, 50)["ok"])
        self.assertFalse(check.survivorship_guard({})["ok"])
        self.assertEqual(fetch_public.certainty_stamp(
            "measured", source="قياسنا")["layer"], "deterministic")
        self.assertFalse(fetch_public.certainty_stamp(
            "confirmed")["ok"])
        self.assertFalse(fetch_public.memory_poison_gate(
            "facebook_post")["store"])
        self.assertTrue(fetch_public.memory_poison_gate(
            "facebook_post", verified=True,
            owner_approved=True)["store"])
        self.assertEqual(fetch_public.rust_tools_plan(
            "speed_claim")["tools"], ["hyperfine"])
        self.assertFalse(fetch_public.muse_video_candidate(
            )["publish_allowed"])
        rules = relay_kit.relay_token_rules()
        self.assertIn("sync_is_not_backup", rules["rules"])
        self.assertFalse(rules["region_bypass"])
        self.assertFalse(check.automation_gate(0)["ok"])
        self.assertTrue(check.automation_gate(1, measured=True)["ok"])
        self.assertEqual(len(check.video_folder_manifest(
            "2026-12-23", "قصة")["files"]), 4)
        self.assertTrue(check.weekly_three_numbers(
            0.5, 0.2, "هوك")["ok"])
        equiv = fetch_public.rejected_equivalents()
        self.assertGreaterEqual(len(equiv), 15)
        self.assertIn("quota_guard",
                      equiv["ip_changer"]["equivalent"])
        self.assertFalse(fetch_public.provider_gate(
            {})["register_allowed"])
        self.assertTrue(fetch_public.daily_quota_buckets(
            {"flow": (85, 100)})["any_warn"])
        self.assertTrue(fetch_public.scoped_key_policy(
            "read", expires_at="2027-01-01", spend_cap=0,
            worst_case_cost=0, leaked=True)["suspended"])
        self.assertEqual(fetch_public.unified_provider_interface(
            [{"name": "local", "provider_gate_ok": True},
             {"name": "hollow"}])["rejected"], ["hollow"])
        self.assertFalse(fetch_public.task_classification(
            "my token")["external_allowed"])
        self.assertFalse(fetch_public.honest_marketing(
            ["unlimited free"])["ok"])
        self.assertTrue(fetch_public.referral_reward()["deferred"])
        be = fetch_public.breakeven_point(16000, 20)
        self.assertFalse(be["ok"])
        self.assertGreater(be["years"], 60)

    def test_export_and_rhythm(self):
        self.assertTrue(check.eval_export(
            720, 1280, 30, "below-picture", "CC0")["ok"])
        self.assertFalse(check.eval_export(
            1280, 720, 30, "top", "unknown")["ok"])
        rhythm = check.rhythm_report([5, 10, 15], 60)
        self.assertEqual(rhythm["longest_hold_s"], 45.0)
        timing = check.timing_principles([4.85, 9.9], 12,
                                         phrase_ends=[5.0, 10.0])
        self.assertEqual(timing["anticipations_s"], [0.15])
        scene = html_frame.support_scene(
            "counter", {"label": "الثمن", "value": 50}, seed=7)
        again = html_frame.support_scene(
            "counter", {"value": 50, "label": "الثمن"}, seed=7)
        self.assertEqual(scene["fingerprint"],
                         again["fingerprint"])
        self.assertEqual(scene["text_zone"], "bottom")
        self.assertFalse(scene["external_assets"])
        words = [{"word": "كلمة%d" % i, "start": i * 10.0,
                  "end": i * 10.0 + 9.0} for i in range(40)]
        words[5] = {"word": "يعني", "start": 50.0, "end": 59.0}
        long_plan = transcript_edit.long_form_plan(
            words, fillers=["يعني"])
        self.assertTrue(long_plan["all_cuts_checked"])
        self.assertTrue(long_plan["local_transcription_only"])
        take = higgsfield_patterns.take_check(
            [{"problem": "يد مشوهة", "fix": "يدان خلف الظهر"}])
        self.assertTrue(take["regenerate"])
        self.assertFalse(higgsfield_patterns.take_check(
            [{"problem": "أ", "fix": "ب"},
             {"problem": "ج", "fix": "د"}])["regenerate"])
        block = higgsfield_patterns.continuity_block(
            "قاضٍ عجوز", "عباءة سوداء", "محكمة")
        self.assertTrue(higgsfield_patterns.check_continuity(
            ["مشهد " + block, block + " مشهد"], block)["ok"])
        self.assertFalse(higgsfield_patterns.check_continuity(
            ["مشهد بلا كتلة"], block)["ok"])
        self.assertTrue(higgsfield_patterns.beat_cap(10, 4)["ok"])
        self.assertFalse(higgsfield_patterns.beat_cap(10, 5)["ok"])
        phys = higgsfield_patterns.prompt_physics(
            "weight friction light from left foreground background")
        self.assertTrue(phys["ok"])
        previz = higgsfield_patterns.previz_plan(["هوك", "كشف"])
        self.assertEqual(previz["credit_cost"], 0)
        sheet = higgsfield_patterns.character_reference_sheet(
            "القاضي", ["عباءة سوداء"])
        self.assertIn("profile", sheet["angles"])
        cmd = pre_push_gate.build_command(["tests.test_x"])
        self.assertIn("-v", cmd)
        self.assertIn("-f", cmd)


if __name__ == "__main__":
    unittest.main()
