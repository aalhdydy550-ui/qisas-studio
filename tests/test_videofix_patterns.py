#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط مصلّح الفيديو — 2026-12-29."""
import unittest

from lib import videofix_patterns as vp


class VideofixPatternsTest(unittest.TestCase):
    def test_no_moov_plan_rebuild_first(self):
        gate = vp.repair_plan_gate(["NO_MOOV"])
        self.assertTrue(gate["ok"])
        self.assertEqual(gate["plan"][0], "REBUILD")

    def test_empty_no_plan(self):
        gate = vp.repair_plan_gate(["EMPTY"])
        self.assertFalse(gate["ok"])
        self.assertEqual(gate["plan"], [])

    def test_accept_samples_despite_zero_duration(self):
        self.assertTrue(vp.accept_gate(120, 0, True, True)["ok"])
        self.assertFalse(vp.accept_gate(0, 4000, True, True)["ok"])

    def test_space_preflight(self):
        self.assertTrue(vp.space_preflight_gate(
            10 * 1024 * 1024, 500 * 1024 * 1024)["ok"])
        gate = vp.space_preflight_gate(500 * 1024 * 1024,
                                       100 * 1024 * 1024)
        self.assertFalse(gate["ok"])
        self.assertGreater(gate["need_bytes"], 100 * 1024 * 1024)

    def test_identity_different_app(self):
        gate = vp.apk_identity_gate(
            "com.zaka.videofix", "1.1", 29,
            ["android.permission.WAKE_LOCK"], "Zaka VideoFix",
            "com.videofix.free")
        self.assertFalse(gate["ours"])
        self.assertIn("min_sdk_excludes_old_phones",
                      gate["risks"])

    def test_upscale_claim_unverified(self):
        gate = vp.upscale_claim_gate(False, False, False)
        self.assertFalse(gate["ok"])
        self.assertEqual(len(gate["missing"]), 3)
        self.assertTrue(vp.upscale_claim_gate(
            True, True, True)["ok"])

    def test_upscale_route_preserve_and_warn(self):
        gate = vp.upscale_route_gate(480, 1080, "real",
                                     True, True, True)
        self.assertTrue(gate["ok"])
        self.assertEqual(gate["scale"], 2.25)
        self.assertFalse(gate["warn"])
        big = vp.upscale_route_gate(480, 2160, "anime",
                                    True, True, True)
        self.assertTrue(big["warn"])
        self.assertFalse(vp.upscale_route_gate(
            480, 1080, "real", False, True, True)["ok"])
        self.assertFalse(vp.upscale_route_gate(
            1080, 1080, "real", True, True, True)["ok"])
        self.assertFalse(vp.upscale_route_gate(
            480, 1080, "?", True, True, True)["ok"])

    def test_upscale_preview(self):
        self.assertTrue(vp.upscale_preview_gate(
            10, True, True, True, True)["ok"])
        gate = vp.upscale_preview_gate(10, False, True,
                                       True, True)
        self.assertFalse(gate["ok"])
        self.assertIn("faces", gate["failed"])
        self.assertFalse(vp.upscale_preview_gate(
            60, True, True, True, True)["ok"])
        self.assertFalse(vp.upscale_preview_gate(
            10, True, True, True, False)["ok"])

    def test_upscale_quota(self):
        self.assertTrue(vp.upscale_quota_gate(
            60, 20, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            10, 20, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            None, 20, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            600, 200, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            60, None, 120, False)["ok"])

    def test_upscale_egress(self):
        self.assertTrue(vp.upscale_egress_gate(
            True, False, True)["ok"])
        self.assertFalse(vp.upscale_egress_gate(
            True, True, True)["ok"])
        self.assertFalse(vp.upscale_egress_gate(
            False, False, True)["ok"])
        self.assertFalse(vp.upscale_egress_gate(
            True, False, False)["ok"])

    def test_upscale_accept(self):
        self.assertTrue(vp.upscale_accept_gate(
            300, 1080, 1080, True, True)["ok"])
        self.assertFalse(vp.upscale_accept_gate(
            300, 720, 1080, True, True)["ok"])
        self.assertFalse(vp.upscale_accept_gate(
            0, 1080, 1080, True, True)["ok"])

    def test_plan_shape(self):
        plan = vp.plan_videofix_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertTrue(plan["detail_ar"])
        self.assertEqual(len(plan["gates"]), 11)


if __name__ == "__main__":
    unittest.main()


class GateHardening20261229Test(unittest.TestCase):
    """تدقيق 29 ديسمبر: شهادة شريرة وNaN/سالب ومجهول."""

    def test_evil_cert_on_our_package_rejected(self):
        gate = vp.apk_identity_gate(
            "com.videofix.free", "1.3", 19,
            [], "Evil Cert", "com.videofix.free",
            our_cert_cn="Our Cert")
        self.assertFalse(gate["ours"])
        self.assertEqual(gate["reason"], "cert_mismatch")
        unverified = vp.apk_identity_gate(
            "com.videofix.free", "1.3", 19,
            [], "Evil Cert", "com.videofix.free")
        self.assertFalse(unverified["ours"])
        self.assertEqual(unverified["reason"], "cert_unverified")
        ours = vp.apk_identity_gate(
            "com.videofix.free", "1.3", 19,
            [], "Our Cert", "com.videofix.free",
            our_cert_cn="Our Cert")
        self.assertTrue(ours["ours"])

    def test_quota_nan_and_negative_rejected(self):
        nan = float("nan")
        self.assertFalse(vp.upscale_quota_gate(
            nan, 20, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            60, nan, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            -60, 20, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            60, -20, 120, False)["ok"])
        self.assertFalse(vp.upscale_quota_gate(
            60, 20, -120, True)["ok"])

    def test_preview_negative_and_nan_rejected(self):
        self.assertFalse(vp.upscale_preview_gate(
            -5, True, True, True, True)["ok"])
        self.assertFalse(vp.upscale_preview_gate(
            float("nan"), True, True, True, True)["ok"])
        self.assertFalse(vp.upscale_preview_gate(
            10, "yes", True, True, True)["ok"])

    def test_unknown_fault_and_text_not_healthy(self):
        gate = vp.repair_plan_gate(["MYSTERY_FAULT"])
        self.assertFalse(gate["ok"])
        self.assertEqual(gate["reason"], "unknown_fault")
        self.assertFalse(vp.repair_plan_gate("NO_MOOV")["ok"])
        self.assertFalse(vp.repair_plan_gate([])["ok"])
        self.assertTrue(vp.repair_plan_gate(["healthy"])["ok"])
        self.assertTrue(vp.repair_plan_gate([" no_moov "])["ok"])

    def test_numeric_and_flag_hardening(self):
        nan = float("nan")
        self.assertFalse(vp.accept_gate(nan, 0, True, True)["ok"])
        self.assertFalse(vp.accept_gate(120, -1, True, True)["ok"])
        self.assertFalse(vp.space_preflight_gate(
            -100, 10 ** 9)["ok"])
        self.assertFalse(vp.upscale_route_gate(
            nan, 1080, "real", True, True, True)["ok"])
        self.assertTrue(vp.upscale_route_gate(
            480, 1080, " REAL ", True, True, True)["ok"])
        self.assertFalse(vp.upscale_egress_gate(
            True, "false", True)["ok"])
        self.assertFalse(vp.upscale_accept_gate(
            300, 1080, 1080, "yes", True)["ok"])
