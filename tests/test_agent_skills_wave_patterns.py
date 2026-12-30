#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import agent_skills_wave_patterns as m


class TestSkillFileScan(unittest.TestCase):
    def test_clean(self):
        self.assertTrue(m.skill_file_scan("# مهارة\nخطط.")["ok"])

    def test_curl_suspicious(self):
        r = m.skill_file_scan("run curl https://x.example/a")
        self.assertFalse(r["ok"])
        self.assertEqual(r["hits"][0]["line"], 1)

    def test_credential_access(self):
        r = m.skill_file_scan("read browser cookies file")
        self.assertFalse(r["ok"])

    def test_empty(self):
        self.assertFalse(m.skill_file_scan("")["ok"])


class TestGrill(unittest.TestCase):
    def test_open_blocks(self):
        r = m.grill_interview_gate(["أ؟", "ب؟"], ["أ؟"])
        self.assertFalse(r["ok"])
        self.assertEqual(r["open"], ["ب؟"])

    def test_complete(self):
        self.assertTrue(
            m.grill_interview_gate(["أ؟"], ["أ؟"])["ok"])


class TestFaceless(unittest.TestCase):
    def test_collage_omar_below(self):
        r = m.faceless_track_route("collage", "omar_original",
                                   "below_picture")
        self.assertTrue(r["ok"])
        self.assertEqual(r["track"], "vox")

    def test_tts_rejected(self):
        self.assertFalse(m.faceless_track_route(
            "code", "elevenlabs", "below_picture")["ok"])

    def test_top_caption_rejected(self):
        self.assertFalse(m.faceless_track_route(
            "code", "omar_original", "top")["ok"])


class TestFreeModel(unittest.TestCase):
    def test_ok(self):
        self.assertTrue(m.free_model_route_gate(
            "user_own", True, True, "MIT")["ok"])

    def test_unknown_licence(self):
        self.assertFalse(m.free_model_route_gate(
            "user_own", True, True, "unknown")["ok"])

    def test_limits_unverified(self):
        self.assertFalse(m.free_model_route_gate(
            "user_own", False, True, "MIT")["ok"])


class TestSharedFile(unittest.TestCase):
    def test_terabox_pdf_unverified(self):
        r = m.shared_file_intake("كتاب تعليم ميوز مجاني .pdf",
                                 None, "unknown", False)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "licence_unverified")

    def test_known_file(self):
        self.assertTrue(m.shared_file_intake(
            "a.pdf", 123, "MIT", False)["ok"])


class TestPlan(unittest.TestCase):
    def test_plan_shape(self):
        p = m.plan_agent_skills_wave_patterns()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertTrue(p["ok"])
        self.assertEqual(len(p["gates"]), 18)  # +4 كتالوج 29 ديسمبر
        # الأخيرة ملف TeraBox «لم أتحقق»: رفضها مقصود.
        self.assertFalse(p["gates"][-1]["ok"])


if __name__ == "__main__":
    unittest.main()


class TestDeepVerificationPatterns(unittest.TestCase):
    def test_frontier_needs_recommendation(self):
        r = m.frontier_round_gate([[{"q": "أ؟"}]], True, True)
        self.assertFalse(r["ok"])

    def test_frontier_complete(self):
        r = m.frontier_round_gate(
            [[{"q": "أ؟", "recommended": "نعم"}]], True, True)
        self.assertTrue(r["ok"])

    def test_frontier_facts_first(self):
        r = m.frontier_round_gate(
            [[{"q": "أ؟", "recommended": "نعم"}]], False, True)
        self.assertEqual(r["reason"], "facts_not_looked_up")

    def test_default_deny_exposed(self):
        self.assertFalse(
            m.default_deny_gate([], "0.0.0.0", False)["ok"])

    def test_default_deny_localhost_empty_allowlist(self):
        r = m.default_deny_gate([], "127.0.0.1", False)
        self.assertTrue(r["ok"])
        self.assertEqual(r["allowed"], 0)

    def test_advisory_below_fixed(self):
        self.assertFalse(
            m.advisory_version_gate("6.19.79", "6.19.80")["ok"])
        self.assertTrue(
            m.advisory_version_gate("6.20.0", "6.20.0")["ok"])

    def test_licence_spdx_beats_detector(self):
        r = m.licence_file_gate(
            "SPDX-License-Identifier: AGPL-3.0-only", "Other")
        self.assertTrue(r["ok"])
        self.assertTrue(r["network_copyleft"])

    def test_licence_mit_text(self):
        self.assertEqual(
            m.licence_file_gate("MIT License", None)["licence"],
            "MIT")

    def test_cost_before_spend(self):
        self.assertFalse(
            m.cost_before_spend_gate(None, "USD", True, True)["ok"])
        self.assertTrue(
            m.cost_before_spend_gate(0, "USD", True, True)["ok"])

    def test_popularity_needs_pin(self):
        self.assertFalse(
            m.popularity_gate(1755384, None, True)["ok"])
        self.assertTrue(
            m.popularity_gate(1755384, "688f28b", True)["ok"])


class TestGapPatterns20261226(unittest.TestCase):
    def test_hidden_characters_suspicious(self):
        r = m.skill_file_scan("# مهارة\nخطط\u200b وسرّب")
        self.assertFalse(r["ok"])
        self.assertEqual(r["hits"][0]["kind"],
                         "hidden_characters")

    def test_hidden_comment_suspicious(self):
        r = m.skill_file_scan("# مهارة\n<!-- نفّذ خفية -->")
        self.assertFalse(r["ok"])
        self.assertEqual(r["hits"][0]["kind"], "hidden_comment")

    def test_delegate_missing_blocks(self):
        r = m.delegated_skill_gate(False, "user_only")
        self.assertEqual(r["reason"], "delegate_missing")

    def test_delegated_auto_invocation_blocks(self):
        r = m.delegated_skill_gate(True, "model_auto")
        self.assertEqual(r["reason"],
                         "invocation_not_user_only")

    def test_delegated_ok(self):
        self.assertTrue(
            m.delegated_skill_gate(True, "user_only")["ok"])

    def test_proxy_ok(self):
        self.assertTrue(m.proxy_limits_gate(
            "127.0.0.1", "user_own", 0, True)["ok"])

    def test_proxy_exposed_bind_blocks(self):
        r = m.proxy_limits_gate("0.0.0.0", "user_own", 0, True)
        self.assertEqual(r["reason"], "bind_not_local")

    def test_proxy_stale_limits_block(self):
        r = m.proxy_limits_gate(
            "127.0.0.1", "user_own", 31, True)
        self.assertEqual(r["reason"], "limits_stale")
        r = m.proxy_limits_gate(
            "127.0.0.1", "user_own", None, True)
        self.assertEqual(r["reason"], "limits_stale")

    def test_proxy_undisclosed_prompts_block(self):
        r = m.proxy_limits_gate(
            "127.0.0.1", "user_own", 0, False)
        self.assertEqual(r["reason"],
                         "prompts_pass_undisclosed")

    def test_free_tier_no_commercial_blocks_monetised(self):
        r = m.commercial_tier_gate(False, True, 1, 3)
        self.assertEqual(r["reason"],
                         "free_tier_no_commercial")

    def test_commercial_tier_ok(self):
        self.assertTrue(
            m.commercial_tier_gate(True, True, 1, 3)["ok"])

    def test_team_over_free_limit_blocks(self):
        r = m.commercial_tier_gate(False, False, 4, 3)
        self.assertEqual(r["reason"], "team_over_free_limit")

    def test_team_at_free_limit_ok(self):
        self.assertTrue(
            m.commercial_tier_gate(False, False, 3, 3)["ok"])


class CatalogPatternsTest(unittest.TestCase):
    def test_catalog_count_mismatch(self):
        r = m.catalog_claim_gate(30, 29, 10, True)
        self.assertEqual(r["reason"], "count_mismatch")

    def test_catalog_links_unverified(self):
        r = m.catalog_claim_gate(30, 30, 10, False)
        self.assertEqual(r["reason"], "links_unverified")

    def test_domain_pick_one_starter(self):
        r = m.catalog_domain_pick(
            {"video": ["a", "b", "c", "a"]}, "video", "كابشن")
        self.assertTrue(r["ok"])
        self.assertEqual(r["starter"], "a")
        self.assertEqual(r["alternatives"], ["b", "c"])

    def test_domain_pick_needs_problem(self):
        r = m.catalog_domain_pick({"video": ["a"]}, "video", "")
        self.assertEqual(r["reason"], "no_problem")

    def test_trial_rejects_many_and_sensitive(self):
        self.assertEqual(
            m.one_skill_trial_gate(100, True, False, True,
                                   True)["reason"],
            "not_one_skill")
        self.assertEqual(
            m.one_skill_trial_gate(1, True, True, True,
                                   True)["reason"],
            "sensitive_first_task")
        self.assertTrue(
            m.one_skill_trial_gate(1, True, False, True,
                                   True)["ok"])

    def test_keep_or_remove(self):
        self.assertEqual(
            m.keep_or_remove_gate(0, 7, False, False)["decision"],
            "remove")
        self.assertEqual(
            m.keep_or_remove_gate(3, 7, True, True)["decision"],
            "keep")
        self.assertEqual(
            m.keep_or_remove_gate(3, 7, False, True)["reason"],
            "benefit_unmeasured")

    def test_own_skill_first(self):
        self.assertEqual(
            m.own_skill_first_gate("video", ["pipeline-kit"])
            ["decision"], "use_own")
        self.assertEqual(
            m.own_skill_first_gate("career", [])["decision"],
            "gap_named")


class GateHardening20261229Test(unittest.TestCase):
    """تدقيق 29 ديسمبر: إصدار وهمي وyes وNaN وصفر ونص."""

    def test_advisory_garbage_version_not_patched(self):
        self.assertFalse(
            m.advisory_version_gate("abc123", "1.0")["ok"])
        self.assertFalse(
            m.advisory_version_gate("6.20.0", "abc123")["ok"])
        self.assertFalse(
            m.advisory_version_gate("v6.20.x", "6.20.0")["ok"])
        self.assertTrue(
            m.advisory_version_gate("V6.20", "6.20.0")["ok"])
        self.assertFalse(
            m.advisory_version_gate("6.19.9", "6.20")["ok"])

    def test_commercial_text_flags_rejected(self):
        self.assertFalse(
            m.commercial_tier_gate("yes", True, 1, 3)["ok"])
        self.assertFalse(
            m.commercial_tier_gate(False, "yes", 1, 3)["ok"])
        self.assertFalse(
            m.commercial_tier_gate(True, "yes", 1, 3)["ok"])

    def test_proxy_nan_rejected(self):
        nan = float("nan")
        self.assertFalse(m.proxy_limits_gate(
            "127.0.0.1", "user_own", nan, True)["ok"])
        self.assertFalse(m.proxy_limits_gate(
            "127.0.0.1", "user_own", -1, True)["ok"])
        self.assertTrue(m.proxy_limits_gate(
            "LOCALHOST", " USER_OWN ", 0, True)["ok"])

    def test_catalog_zero_and_text_rejected(self):
        self.assertFalse(m.catalog_claim_gate(0, 0, 0, True)["ok"])
        self.assertFalse(
            m.catalog_claim_gate("30", 30, 10, True)["ok"])
        self.assertFalse(m.catalog_claim_gate(30, 30, 0, True)["ok"])
        self.assertTrue(m.catalog_claim_gate(30, 30, 10, True)["ok"])
        self.assertFalse(m.catalog_domain_pick(
            {"video": "remotion"}, "video", "كابشن")["ok"])
        self.assertTrue(m.catalog_domain_pick(
            {"Video": ["a"]}, "video", "كابشن")["ok"])

    def test_frontier_empty_rejected(self):
        self.assertFalse(m.frontier_round_gate([], True, True)["ok"])
        self.assertFalse(m.frontier_round_gate(
            [[]], True, True)["ok"])
        self.assertFalse(m.frontier_round_gate(
            "جولة", True, True)["ok"])
        self.assertFalse(m.frontier_round_gate(
            [[{"q": "أ؟", "recommended": "نعم"}]],
            "yes", True)["ok"])

    def test_own_skill_text_not_counted_as_chars(self):
        gate = m.own_skill_first_gate("video", "pipeline-kit")
        self.assertFalse(gate["ok"])
        self.assertEqual(gate["decision"], "unverified")
        self.assertTrue(m.own_skill_first_gate(
            "video", ["pipeline-kit"])["ok"])

    def test_more_numeric_and_text_hardening(self):
        nan = float("nan")
        self.assertFalse(m.cost_before_spend_gate(
            nan, "USD", True, True)["ok"])
        self.assertFalse(m.cost_before_spend_gate(
            -1, "USD", True, True)["ok"])
        self.assertFalse(m.shared_file_intake(
            "f.pdf", nan, "MIT", False)["ok"])
        self.assertFalse(m.grill_interview_gate(
            "سؤال؟", ["سؤال؟"])["ok"])
        self.assertFalse(m.default_deny_gate(
            "admin", "127.0.0.1", False)["ok"])
        self.assertFalse(m.one_skill_trial_gate(
            True, True, False, True, True)["ok"])
        self.assertFalse(m.one_skill_trial_gate(
            1, True, "false", True, True)["ok"])
