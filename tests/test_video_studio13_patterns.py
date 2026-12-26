#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import video_studio13_patterns as vs


class CatalogClaimTest(unittest.TestCase):
    def test_99_lemo(self):
        self.assertTrue(vs.catalog_claim_audit(
            99, "lemo-opuscar", "2026-12-26")["ok"])

    def test_244_pixelfx_not_effectcraft(self):
        self.assertFalse(vs.catalog_claim_audit(
            244, "effectcraft", "2026-12-26")["ok"])
        self.assertTrue(vs.catalog_claim_audit(
            308, "effectcraft", "2026-12-26")["ok"])

    def test_703_unattributed(self):
        r = vs.catalog_claim_audit(703, "lemo-opuscar",
                                   "2026-12-26")
        self.assertFalse(r["ok"])
        self.assertIn("لم أتحقق", r["detail_ar"])

    def test_undated(self):
        self.assertFalse(vs.catalog_claim_audit(
            99, "lemo-opuscar", None)["ok"])


class LicenseGateTest(unittest.TestCase):
    def test_mit_commercial(self):
        self.assertTrue(vs.license_scope_gate("mit")["ok"])

    def test_unknown_fail_closed(self):
        self.assertFalse(vs.license_scope_gate("unknown")["ok"])
        self.assertFalse(vs.license_scope_gate("weird")["ok"])

    def test_remotion_headcount(self):
        self.assertTrue(vs.license_scope_gate(
            "remotion", team_size=3)["ok"])
        self.assertFalse(vs.license_scope_gate(
            "remotion", team_size=4)["ok"])

    def test_gpl_distribution(self):
        r = vs.license_scope_gate("gpl-3.0",
                                  distributes_code=True)
        self.assertTrue(r["ok"])
        self.assertTrue(r["copyleft_on_distribution"])

    def test_nc_prompts_not_copied(self):
        self.assertFalse(vs.license_scope_gate(
            "cc-by-nc-4.0", copies_prompts=True)["ok"])
        self.assertTrue(vs.license_scope_gate(
            "cc-by-nc-4.0")["ok"])

    def test_gsap_competing(self):
        self.assertFalse(vs.license_scope_gate(
            "gsap", competing_tool=True)["ok"])
        self.assertTrue(vs.license_scope_gate("gsap")["ok"])


class AgentSkillGateTest(unittest.TestCase):
    def test_network_exposed_rejected(self):
        self.assertFalse(vs.agent_skill_gate(
            network_exposed=True)["ok"])

    def test_telemetry_must_off(self):
        self.assertFalse(vs.agent_skill_gate(
            telemetry=True)["ok"])
        self.assertTrue(vs.agent_skill_gate(
            telemetry=True, telemetry_off=True)["ok"])

    def test_exec_download_review(self):
        r = vs.agent_skill_gate(executes_code=True,
                                downloads=True)
        self.assertTrue(r["ok"])
        self.assertTrue(r["review_required"])

    def test_account_needs_approval(self):
        self.assertFalse(vs.agent_skill_gate(
            needs_account=True)["ok"])


class EffectRecipeTest(unittest.TestCase):
    def test_ok_below_picture_omar(self):
        self.assertTrue(vs.effect_recipe(
            "نبضة", 2.0, 7, still_approved=True)["ok"])

    def test_tts_rejected(self):
        self.assertFalse(vs.effect_recipe(
            "نبضة", 2.0, 7, voice="tts",
            still_approved=True)["ok"])

    def test_top_text_rejected(self):
        self.assertFalse(vs.effect_recipe(
            "نبضة", 2.0, 7, top_text=True,
            still_approved=True)["ok"])

    def test_still_first(self):
        self.assertFalse(vs.effect_recipe(
            "نبضة", 2.0, 7)["ok"])


class StyleBriefTest(unittest.TestCase):
    def test_copied_prompt_rejected(self):
        self.assertFalse(vs.style_brief(
            "دافئة", "ثابتة", "ناعمة",
            copied_prompt=True)["ok"])

    def test_rtl_check_flagged(self):
        r = vs.style_brief("دافئة", "ثابتة", "ناعمة",
                           arabic_rtl=True)
        self.assertTrue(r["ok"])
        self.assertTrue(r["rtl_check_required"])

    def test_incomplete(self):
        self.assertFalse(vs.style_brief("", "ثابتة", "")["ok"])


class RenderPipelineTest(unittest.TestCase):
    def test_full_stages(self):
        r = vs.render_pipeline_plan(
            ("plan", "still", "render", "qa"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["cost_units"], "غير متاح")

    def test_missing_stage(self):
        self.assertFalse(vs.render_pipeline_plan(
            ("render", "qa"))["ok"])

    def test_no_fallback_rejected(self):
        self.assertFalse(vs.render_pipeline_plan(
            ("plan", "still", "render", "qa"),
            fallback_stills=False)["ok"])


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        r = vs.plan_video_studio13_patterns()
        self.assertTrue(r["ok"])
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertIn("703", r["detail_ar"])


if __name__ == "__main__":
    unittest.main()
