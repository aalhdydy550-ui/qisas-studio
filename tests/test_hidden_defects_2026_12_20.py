#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيوب مخفية 2026-12-20: fail-open وtruthiness وNaN."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import (alphacode_patterns as ac, freefall_patterns as ff,
                 google_vids_patterns as gv, hermes_patterns as hp,
                 sfx_kit as sfx, token_claim_guard as tg)


class TestFailClosed(unittest.TestCase):
    def test_vids_unknown_surface_rejected(self):
        self.assertFalse(gv.export_gate("evil")["ok"])
        self.assertFalse(gv.export_gate(None)["ok"])
        self.assertFalse(gv.export_gate("cookies_sessions")["ok"])
        with self.assertRaises(ValueError):
            gv.session_manifest("x", surface="evil")
        with self.assertRaises(ValueError):
            gv.vids_quota_plan(clip_seconds=True)
        with self.assertRaises(ValueError):
            gv.vids_quota_plan(clip_seconds=math.inf)

    def test_token_unknown_not_legitimate(self):
        self.assertFalse(tg.reject_banned(None)["allowed"])
        self.assertFalse(
            tg.reject_banned(" UNLIMITED_ACCOUNT_CREATION ")["allowed"])
        self.assertFalse(tg.reject_banned("something_new")["allowed"])
        self.assertTrue(
            tg.reject_banned("official_subscription")["allowed"])
        with self.assertRaises(ValueError):
            tg.legitimate_budget_plan(1e308, 1e-308)
        self.assertEqual(tg.audit_token_claim(None)["risk"], "low")

    def test_string_false_is_not_approval(self):
        self.assertFalse(hp.gateway_plan(
            "telegram", own_account="false",
            send_approved="false")["send"])
        self.assertFalse(hp.trajectory_plan(consent="false")["enabled"])
        r = hp.model_router_plan([{
            "name": "paid", "paid": True, "available": "false",
            "amount_approved": "false", "local": False}])
        self.assertIsNone(r["chosen"])
        g = ff.approval_gate("execute_with_approval", "send",
                             approved="false", input_complete="false")
        self.assertNotEqual(g["decision"], "approved_to_execute")
        m = ff.session_manifest(screen="false", audio="false",
                                external_consent="false")
        self.assertFalse(m["external_send_allowed"])
        self.assertFalse(m["screen_enabled"])

    def test_hermes_secret_shapes_and_migration(self):
        idx = hp.SessionIndex()
        for body in ("Bearer abcdefghij", "sk-abcdefgh1234",
                     "ghp_abcdefgh1234", "password is hunter2x"):
            self.assertFalse(idx.add("s", body)["added"], body)
        prev = hp.migration_preview(
            ["id_rsa", "credentials.json", "a.env.txt",
             "x.key.bak", ".env ", "notes.md"])
        self.assertEqual(prev["import"], ["notes.md"])
        self.assertEqual(hp.learning_loop_plan(
            "t", tool_calls=math.inf)["create_skill"], False)
        self.assertEqual(hp.skill_curator(
            [{"name": "a", "unused_days": math.nan}])[0]["action"],
            "keep")

    def test_numeric_guards(self):
        with self.assertRaises(ValueError):
            ff.route_judgment(complexity=math.inf)
        with self.assertRaises(ValueError):
            ff.select_model(budget_tier=math.nan)
        entry = sfx.BUILTIN_CATALOG[0]
        with self.assertRaises(ValueError):
            sfx.plan_cue(entry, 1.0, fps=0)
        with self.assertRaises(ValueError):
            sfx.plan_cue(entry, 1.0, narrator_db=math.nan)
        plan = sfx.plan_for_daily({"sfx": "x"}, [
            {"event": "hook_hit", "time_s": 0.5}, "junk",
            {"event": "hook_hit", "time_s": math.nan}])
        self.assertIn("cues", plan)
        with self.assertRaises(ValueError):
            ac.ingest_tool_output("t", "x", max_chars=-1)
        sess = ac.AuditSession("defensive audit")
        with self.assertRaises(ValueError):
            sess.add_work("audio", "music_level", priority=True)
        with self.assertRaises(ac.OffensiveActionRejected):
            ac.assert_defensive("")

    def test_daily_sfx_event_shape(self):
        # شكل أحداث daily يجب أن ينتج إشارة فعلية لا صفرًا صامتًا.
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            hook = [e for e in sfx.BUILTIN_CATALOG
                    if "hook_hit" in e.use_when]
            sfx.generate_catalog(td, entries=hook)
            plan = sfx.plan_sfx_mix(
                [{"event": "hook_hit", "time_s": 0.5}], td)
            self.assertGreaterEqual(len(plan["cues"]), 1)


if __name__ == "__main__":
    unittest.main()
