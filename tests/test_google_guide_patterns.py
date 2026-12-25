#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import google_guide_patterns as g


class GuideIntake(unittest.TestCase):
    def test_official_dated_ok(self):
        r = g.guide_intake("https://blog.google/x",
                           "2026-12-21", True)
        self.assertTrue(r["ok"])

    def test_undated_rejected(self):
        r = g.guide_intake("https://blog.google/x", None, True)
        self.assertEqual(r["reason"], "undated_guide")

    def test_intermediary_rejected(self):
        r = g.guide_intake("https://example.com/x",
                           "2026-12-24", False)
        self.assertEqual(r["reason"], "not_official")


class PromptTemplate(unittest.TestCase):
    def test_full_template(self):
        r = g.prompt_template("كاتب", "ملاحظات", "سيرة",
                              "بلا اختراع", "4 نقاط")
        self.assertTrue(r["ok"])
        self.assertIn("بلا اختراع", r["template_ar"])

    def test_missing_part(self):
        r = g.prompt_template("كاتب", "", "سيرة", "x", "y")
        self.assertEqual(r["missing"], ["raw_input"])


class CitedFill(unittest.TestCase):
    def test_all_cited_ok(self):
        self.assertTrue(g.cited_fill_gate(3000, 3000)["ok"])

    def test_over_limit(self):
        self.assertEqual(g.cited_fill_gate(3001, 3001)["reason"],
                         "over_limit")

    def test_uncited(self):
        r = g.cited_fill_gate(10, 7)
        self.assertEqual(r["uncited"], 3)


class ContextAndSkill(unittest.TestCase):
    def test_notebook_ok(self):
        r = g.notebook_context("قصص", ["ملف", "محادثة"])
        self.assertTrue(r["ok"])

    def test_secrets_rejected(self):
        r = g.notebook_context("قصص", ["ملف"], True)
        self.assertEqual(r["reason"], "secrets_in_context")

    def test_untested_skill_rejected(self):
        r = g.saved_skill_gate("بحث", "ابحث", False)
        self.assertEqual(r["reason"], "untested_skill")

    def test_reserved_action_rejected(self):
        r = g.saved_skill_gate("نشر", "انشر", True,
                               ("publish",))
        self.assertEqual(r["reason"], "reserved_action")


class BrowseProvenanceScam(unittest.TestCase):
    def test_auto_browse_read_ok(self):
        r = g.auto_browse_gate(["compare", "read"])
        self.assertTrue(r["read_only"])

    def test_auto_browse_buy_needs_approval(self):
        r = g.auto_browse_gate(["buy"])
        self.assertEqual(r["reason"], "approval_required")

    def test_provenance_hit(self):
        r = g.provenance_check(True, False)
        self.assertEqual(r["verdict"], "ai_tool_involved")

    def test_provenance_miss_inconclusive(self):
        r = g.provenance_check(False, False)
        self.assertEqual(r["verdict"], "inconclusive")

    def test_scam_link_verify_first(self):
        r = g.scam_message_gate(False, True)
        self.assertEqual(r["reason"], "verify_first")

    def test_sketch_needs_functions(self):
        self.assertFalse(g.sketch_spec_gate([])["ok"])
        self.assertTrue(g.sketch_spec_gate(["تتبع"])["ok"])

    def test_claim_undated(self):
        r = g.claim_audit(4000000, 46000, None)
        self.assertEqual(r["reason"], "undated_claim")

    def test_plan(self):
        r = g.plan_google_guide_patterns()
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])


if __name__ == "__main__":
    unittest.main()
