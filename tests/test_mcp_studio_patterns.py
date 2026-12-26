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


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        r = m.plan_mcp_studio_patterns()
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["gates"]), 8)
        self.assertIn("عمر", r["detail_ar"])


if __name__ == "__main__":
    unittest.main()
