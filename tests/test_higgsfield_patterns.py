# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import higgsfield_patterns as h


class TestHiggsfieldPatterns(unittest.TestCase):
    def test_camera_library_and_unknown_rejected(self):
        move = h.camera_move("slow_push_in")
        self.assertIn("dolly", move["tag"])
        self.assertIn("hook", move["beats"])
        with self.assertRaises(ValueError):
            h.camera_move("zoom_pan_local")
        with self.assertRaises(ValueError):
            h.camera_move(None)

    def test_stack_limits_and_incompatible(self):
        ok = h.stack_moves(["slow_push_in", "rack_focus"])
        self.assertEqual(ok["total_intensity"], 2)
        with self.assertRaises(ValueError):
            h.stack_moves(["locked_static", "crash_zoom"])
        with self.assertRaises(ValueError):
            h.stack_moves(["slow_push_in", "arc_orbit",
                           "crane_up"])
        with self.assertRaises(ValueError):
            h.stack_moves(["crash_zoom", "crash_zoom"])
        with self.assertRaises(ValueError):
            h.stack_moves([])

    def test_direct_beat_defaults_and_mismatch(self):
        hook = h.direct_beat("hook", "رجل يفتح صندوقًا")
        self.assertEqual(hook["move"], "slow_push_in")
        self.assertIn("9:16", hook["prompt_en"])
        self.assertEqual(hook["grade"], "match")
        with self.assertRaises(ValueError):
            h.direct_beat("moral", move="crash_zoom")
        with self.assertRaises(ValueError):
            h.direct_beat("climax")

    def test_shot_plan_one_crash_max_flag(self):
        plan = h.shot_plan([
            {"beat": "hook"}, {"beat": "escalation"},
            {"beat": "reveal"}, {"beat": "moral"}])
        self.assertEqual(plan["crash_zoom_count"], 1)
        self.assertTrue(plan["crash_zoom_ok"])
        two = h.shot_plan([
            {"beat": "hook", "move": "crash_zoom"},
            {"beat": "reveal"}])
        self.assertFalse(two["crash_zoom_ok"])
        with self.assertRaises(ValueError):
            h.shot_plan([])

    def test_consistency_registry_frozen_only(self):
        assets = {axis: {"id": axis + "-1",
                         "source": "frozen_asset"}
                  for axis in h.CONSISTENCY_AXES}
        reg = h.consistency_registry(assets)
        self.assertTrue(reg["all_locked"])
        assets["character"] = {
            "id": "c2", "source": "generated_output"}
        reg2 = h.consistency_registry(assets)
        self.assertFalse(reg2["all_locked"])
        self.assertEqual(
            reg2["axes"]["character"]["reason"],
            "chained_generated_reference_drifts")
        missing = h.consistency_registry({})
        self.assertEqual(missing["locked_axes"], [])
        with self.assertRaises(ValueError):
            h.consistency_registry(
                {"character": {"source": "frozen_asset"}})

    def test_identity_gate_consent_fail_closed(self):
        self.assertTrue(h.identity_gate("fictional")["allowed"])
        real = h.identity_gate("real_person", photos_count=30)
        self.assertFalse(real["allowed"])
        self.assertIn("written_consent_required",
                      real["blocked_reasons"])
        few = h.identity_gate(
            "real_person", written_consent=True,
            photos_count=5)
        self.assertFalse(few["allowed"])
        ok = h.identity_gate(
            "real_person", written_consent=True,
            photos_count=20)
        self.assertTrue(ok["allowed"])
        self.assertFalse(ok["exportable"])
        with self.assertRaises(ValueError):
            h.identity_gate("celebrity")
        with self.assertRaises(ValueError):
            h.identity_gate("fictional", photos_count=True)

    def test_credit_math_and_free_unusable(self):
        free = h.credit_math("free", 10, 9)
        self.assertFalse(free["usable_for_monetized_line"])
        self.assertTrue(free["watermark"])
        starter = h.credit_math("starter", 10, 9,
                                retry_rate=0.5)
        self.assertEqual(starter["expected_attempts"], 13.5)
        self.assertEqual(starter["credits_needed"], 135.0)
        self.assertEqual(starter["credits_expire_days"], 30)
        self.assertTrue(starter["preview_low_res_first"])
        with self.assertRaises(ValueError):
            h.credit_math("starter", float("nan"), 9)
        with self.assertRaises(ValueError):
            h.credit_math("starter", 10, 0)
        with self.assertRaises(ValueError):
            h.credit_math("gold", 10, 9)

    def test_amount_gate_exact_approval(self):
        self.assertFalse(h.amount_gate("starter")["allowed"])
        self.assertFalse(h.amount_gate(
            "starter", approved="true",
            approved_usd=19)["allowed"])
        self.assertFalse(h.amount_gate(
            "starter", approved=True,
            approved_usd=10)["allowed"])
        self.assertTrue(h.amount_gate(
            "starter", approved=True,
            approved_usd=19)["allowed"])
        self.assertFalse(h.amount_gate(
            "free", approved=True, approved_usd=0)["allowed"])

    def test_engine_router_existing_routes_only(self):
        hero = h.engine_router("hero_motion")
        self.assertEqual(hero["primary"],
                         "google_flow_veo_lite")
        self.assertEqual(hero["higgsfield_role"],
                         "paid_approval_only")
        draft = h.engine_router("draft_trial")
        self.assertEqual(draft["primary"],
                         "seedance_draft_only")
        with self.assertRaises(ValueError):
            h.engine_router("higgsfield_free")

    def test_marketing_own_product_and_disclosure(self):
        plan = h.marketing_plan(
            {"name": "سمسار الذاكرة", "own_product": True},
            formats=("vertical", "square"), variants=2)
        self.assertEqual(plan["total_outputs"], 4)
        self.assertFalse(plan["fake_testimonial"])
        self.assertIn("إعلان", plan["disclosure_ar"])
        with self.assertRaises(ValueError):
            h.marketing_plan(
                {"name": "منتج غيرنا", "own_product": False})
        with self.assertRaises(ValueError):
            h.marketing_plan(
                {"name": "x", "own_product": "true"})
        with self.assertRaises(ValueError):
            h.marketing_plan(
                {"name": "x", "own_product": True},
                formats=("banner",))

    def test_rights_gate(self):
        self.assertFalse(
            h.rights_gate("motion_transfer")["allowed"])
        self.assertTrue(h.rights_gate(
            "motion_transfer",
            own_or_licensed=True)["allowed"])
        self.assertFalse(h.rights_gate(
            "lipsync", own_or_licensed=True)["allowed"])
        self.assertTrue(h.rights_gate(
            "lipsync", own_or_licensed=True,
            consent=True)["allowed"])
        with self.assertRaises(ValueError):
            h.rights_gate("face_swap")

    def test_pipeline_and_daily_plan(self):
        pipe = h.pipeline_template()
        self.assertTrue(pipe["preview_before_hd"])
        self.assertFalse(pipe["blocks_publishing"])
        plan = h.plan_higgsfield_patterns(title="قصة اختبار")
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertEqual(len(plan["shot_plan"]["shots"]), 4)
        self.assertIn("referral_link_use", plan["rejected"])
        self.assertIn("fake_ugc_testimonial",
                      plan["rejected"])
        text = h.manifest_json(plan)
        self.assertIn("higgsfield_patterns_plan", text)

    def test_non_modifiable_parts_all_adapted(self):
        self.assertEqual(len(h.ADAPTED_MAP), 12)
        for part in h.ADAPTED_MAP:
            entry = h.adapted_equivalent(part)
            self.assertFalse(entry["copied"])
            self.assertTrue(entry["adapted"])
            self.assertTrue(entry["limit_ar"])
        with self.assertRaises(ValueError):
            h.adapted_equivalent("their_weights")

    def test_post_chain_and_agent_connector(self):
        chain = h.post_chain()
        self.assertEqual(chain["grade"], "match")
        self.assertFalse(chain["invented_face_detail"])
        self.assertFalse(h.agent_connector_plan()["allowed"])
        self.assertFalse(h.agent_connector_plan(
            service_approved="true",
            amount_approved_usd=19)["allowed"])
        ok = h.agent_connector_plan(
            service_approved=True, amount_approved_usd=19)
        self.assertTrue(ok["allowed"])
        self.assertFalse(ok["cookies"])
        self.assertFalse(ok["account_created_by_agent"])


if __name__ == "__main__":
    unittest.main()
