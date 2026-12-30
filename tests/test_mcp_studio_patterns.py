#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import mcp_studio_patterns as m


class AddonClaimTest(unittest.TestCase):
    def test_missing_is_unverified_not_free(self):
        r = m.addon_claim_gate(name="Comfy MCP")
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "لم أتحقق")
        self.assertIn("repo", r["missing"])

    def test_account_required_is_owner_step(self):
        r = m.addon_claim_gate(
            name="X", repo="a/b", license_name="MIT",
            local_only=True, paid_units="مفتاح مزوّد",
            watermark=False, arabic_verified=True,
            account_required=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "حساب مطلوب")

    def test_documented_units_pass(self):
        r = m.addon_claim_gate(
            name="Whisper MCP", repo="a/b", license_name="MIT",
            local_only=True, paid_units="تنزيل نموذج وCPU",
            watermark=False, arabic_verified=True,
            account_required=False)
        self.assertTrue(r["ok"])


class LocalBridgeTest(unittest.TestCase):
    def test_loopback_token_approval_undo_passes(self):
        r = m.local_bridge_gate(
            host="127.0.0.1", token_required=True,
            arbitrary_code=False, read_default=True,
            write_approval=True, undo=True)
        self.assertTrue(r["ok"])

    def test_public_host_rejected(self):
        r = m.local_bridge_gate(
            host="0.0.0.0", token_required=True,
            arbitrary_code=False, read_default=True,
            write_approval=True, undo=True)
        self.assertFalse(r["ok"])

    def test_arbitrary_code_rejected(self):
        r = m.local_bridge_gate(
            host="127.0.0.1", token_required=True,
            arbitrary_code=True, read_default=True,
            write_approval=True, undo=True)
        self.assertFalse(r["ok"])
        self.assertIn("تنفيذ كود اعتباطي", r["problems"])


class LayerPlanTest(unittest.TestCase):
    def test_layers_manifest(self):
        r = m.layer_edit_plan([
            {"name": "bg", "role": "خلفية"},
            {"name": "hero", "role": "بطل"}])
        self.assertTrue(r["ok"])
        self.assertEqual(r["layers"][1]["export"], "hero.png")

    def test_duplicate_layer_rejected(self):
        r = m.layer_edit_plan([
            {"name": "a", "role": "x"}, {"name": "a", "role": "y"}])
        self.assertFalse(r["ok"])

    def test_empty_layers_unavailable(self):
        self.assertFalse(m.layer_edit_plan([])["ok"])


class WorkflowJobTest(unittest.TestCase):
    def test_job_stages_with_preview(self):
        r = m.workflow_job_plan("scene-v1", timeout_s=600)
        self.assertTrue(r["ok"])
        self.assertIn("preview", r["stages"])

    def test_no_timeout_rejected(self):
        self.assertFalse(m.workflow_job_plan("scene-v1")["ok"])


class CodeMotionTest(unittest.TestCase):
    def test_individual_free_with_still(self):
        r = m.code_motion_gate(team_size=1, still_approved=True,
                               deterministic=True)
        self.assertTrue(r["ok"])

    def test_team_over_three_paid_license(self):
        r = m.code_motion_gate(team_size=4, still_approved=True,
                               deterministic=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "رخصة مدفوعة")

    def test_no_still_no_render(self):
        r = m.code_motion_gate(team_size=1, still_approved=False,
                               deterministic=True)
        self.assertFalse(r["ok"])

    def test_unknown_team_unverified(self):
        r = m.code_motion_gate(still_approved=True,
                               deterministic=True)
        self.assertEqual(r["verdict"], "لم أتحقق")


class TranscriptCaptionTest(unittest.TestCase):
    def test_frozen_text_governs(self):
        r = m.transcript_caption_gate(
            frozen_script="نص مجمد", asr_text="نص مختلف",
            caption_position="below_picture")
        self.assertTrue(r["ok"])
        self.assertEqual(r["text_source"], "frozen_script")
        self.assertEqual(r["asr_role"], "timing_only")

    def test_top_caption_rejected(self):
        r = m.transcript_caption_gate(
            frozen_script="نص", caption_position="top")
        self.assertFalse(r["ok"])

    def test_no_frozen_no_caption(self):
        r = m.transcript_caption_gate(
            caption_position="below_picture")
        self.assertFalse(r["ok"])


class FfmpegOpTest(unittest.TestCase):
    def test_default_suffix_output(self):
        r = m.ffmpeg_op_plan("clip.mp4", "trimmed",
                             frame_accurate=True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["output"], "clip_trimmed.mp4")
        self.assertEqual(r["mode"], "re_encode")

    def test_overwrite_original_rejected(self):
        r = m.ffmpeg_op_plan("clip.mp4", "trimmed",
                             output_name="clip.mp4")
        self.assertFalse(r["ok"])


class AutoInstallTest(unittest.TestCase):
    def test_pasted_links_auto_install_rejected(self):
        r = m.auto_install_gate(links_pasted=True)
        self.assertFalse(r["ok"])

    def test_explicit_isolated_static_passes(self):
        r = m.auto_install_gate(static_checked=True, isolated=True,
                                explicit_word=True)
        self.assertTrue(r["ok"])

    def test_no_explicit_word_rejected(self):
        r = m.auto_install_gate(static_checked=True, isolated=True)
        self.assertFalse(r["ok"])


class RenderBudgetTest(unittest.TestCase):
    def test_two_hour_render_over_slot_rejected(self):
        r = m.render_budget_gate(estimated_minutes=120,
                                 slot_minutes=60,
                                 preview_first=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "فوق النافذة")

    def test_inside_budget_with_preview_passes(self):
        r = m.render_budget_gate(estimated_minutes=20,
                                 slot_minutes=60,
                                 preview_first=True)
        self.assertTrue(r["ok"])

    def test_unknown_estimate_unavailable(self):
        r = m.render_budget_gate(slot_minutes=60,
                                 preview_first=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "لم أتحقق")

    def test_no_preview_rejected(self):
        r = m.render_budget_gate(estimated_minutes=20,
                                 slot_minutes=60)
        self.assertFalse(r["ok"])


class CreditScopeTest(unittest.TestCase):
    def test_balance_not_covering_video_is_zero_video(self):
        r = m.credit_scope_gate(balance=1000000000,
                                covers_video=False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "لا يغطي الفيديو")

    def test_weekly_limit_hit_rejected(self):
        r = m.credit_scope_gate(balance=50, covers_video=True,
                                weekly_limit_hit=True)
        self.assertFalse(r["ok"])

    def test_valid_video_credit_passes(self):
        r = m.credit_scope_gate(balance=50, covers_video=True)
        self.assertTrue(r["ok"])

    def test_unknown_balance_unavailable_not_zero(self):
        r = m.credit_scope_gate(covers_video=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["verdict"], "لم أتحقق")


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        r = m.plan_mcp_studio_patterns()
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["gates"]), 10)
        self.assertIn("عمر", r["detail_ar"])


if __name__ == "__main__":
    unittest.main()


class GateHardening20261229Test(unittest.TestCase):
    """تدقيق 29 ديسمبر: محلية/علامة وNaN ومسار ../evil."""

    def _addon(self, **kw):
        base = dict(name="X", repo="a/b", license_name="MIT",
                    local_only=True, paid_units="GPU",
                    watermark=False, arabic_verified=True,
                    account_required=False)
        base.update(kw)
        return m.addon_claim_gate(**base)

    def test_non_local_or_watermark_rejected(self):
        self.assertFalse(self._addon(local_only=False)["ok"])
        self.assertFalse(self._addon(
            local_only=False, watermark=True)["ok"])
        self.assertFalse(self._addon(watermark=True)["ok"])
        self.assertFalse(self._addon(local_only="yes")["ok"])
        self.assertFalse(self._addon(watermark="false")["ok"])
        self.assertTrue(self._addon()["ok"])

    def test_nan_budgets_rejected(self):
        nan = float("nan")
        self.assertFalse(m.render_budget_gate(
            estimated_minutes=nan, slot_minutes=60,
            preview_first=True)["ok"])
        self.assertFalse(m.render_budget_gate(
            estimated_minutes=20, slot_minutes=nan,
            preview_first=True)["ok"])
        self.assertFalse(m.credit_scope_gate(
            balance=nan, covers_video=True)["ok"])
        self.assertFalse(m.credit_scope_gate(
            balance=-5, covers_video=True)["ok"])
        self.assertFalse(m.workflow_job_plan(
            "scene", timeout_s=nan)["ok"])

    def test_ffmpeg_path_traversal_rejected(self):
        self.assertFalse(m.ffmpeg_op_plan(
            "../evil.mp4", "trimmed")["ok"])
        self.assertFalse(m.ffmpeg_op_plan(
            "clip.mp4", "trimmed",
            output_name="../evil.mp4")["ok"])
        self.assertFalse(m.ffmpeg_op_plan(
            "/etc/clip.mp4", "trimmed")["ok"])
        self.assertFalse(m.ffmpeg_op_plan(
            "clip.mp4", "../evil")["ok"])
        self.assertFalse(m.ffmpeg_op_plan(
            "clip.mp4", "trimmed", frame_accurate="false")["ok"])
        self.assertTrue(m.ffmpeg_op_plan(
            "clip.mp4", "trimmed",
            output_name="clip_out.mp4")["ok"])

    def test_flag_and_case_hardening(self):
        self.assertFalse(m.local_bridge_gate(
            host="LOCALHOST", token_required=True,
            arbitrary_code="false", read_default=True,
            write_approval=True, undo=True)["ok"])
        self.assertTrue(m.local_bridge_gate(
            host="LOCALHOST", token_required=True,
            arbitrary_code=False, read_default=True,
            write_approval=True, undo=True)["ok"])
        self.assertTrue(m.transcript_caption_gate(
            frozen_script="نص",
            caption_position=" Below_Picture ")["ok"])
        self.assertFalse(m.layer_edit_plan(
            [{"name": "../evil", "role": "x"}])["ok"])
        self.assertFalse(m.credit_scope_gate(
            balance=50, covers_video=True,
            weekly_limit_hit="false")["ok"])
