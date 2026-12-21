# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import rustxng_patterns as r


class TestRustXngPatterns(unittest.TestCase):
    def test_profiles_fail_closed(self):
        self.assertTrue(r.profile_policy("standard")["allowed"])
        clean = r.profile_policy("clean")
        self.assertFalse(clean["external_search"])
        full = r.profile_policy("full")
        self.assertFalse(full["allowed"])
        self.assertIn("provider_permission_required",
                      full["blocked_reasons"])
        self.assertIn("amount_approval_required",
                      full["blocked_reasons"])
        allowed = r.profile_policy(
            "full", provider_permission=True, amount_approved=True)
        self.assertTrue(allowed["allowed"])
        self.assertFalse(allowed["terms_override"])
        with self.assertRaises(ValueError):
            r.profile_policy("unknown")

    def test_merge_dedupes_explains_and_caps_domain(self):
        groups = [
            [
                {"title": "A", "url": "https://Example.com/a/?utm_source=x",
                 "snippet": "one", "engines": ["github"]},
                {"title": "B", "url": "https://example.com/b",
                 "engines": ["github"]},
                {"title": "C", "url": "https://example.com/c",
                 "engines": ["github"]},
            ],
            [
                {"title": "A2", "url": "https://example.com/a#part",
                 "engines": ["wikipedia"]},
                {"title": "D", "url": "https://other.test/d",
                 "engines": ["wikipedia"]},
            ],
        ]
        merged = r.merge_results(groups, max_results=5, per_domain=2)
        self.assertEqual([item["url"] for item in merged], [
            "https://example.com/a",
            "https://example.com/b",
            "https://other.test/d",
        ])
        self.assertEqual(merged[0]["engines"],
                         ["github", "wikipedia"])
        self.assertEqual(
            merged[0]["score_breakdown"]["engine_count"], 2)
        self.assertLessEqual(len(merged[0]["snippet"]), 500)

    def test_search_defaults_top_five_and_strict(self):
        plan = r.search_plan("tokio runtime")
        self.assertEqual(plan["max_results"], 5)
        self.assertEqual(plan["snippet_max_chars"], 500)
        self.assertTrue(plan["strict_engines"])
        self.assertTrue(plan["explain"])
        with self.assertRaises(ValueError):
            r.search_plan("x", max_results=11)
        with self.assertRaises(ValueError):
            r.search_plan("x", max_results=True)

    def test_mcp_session_bound_extraction(self):
        returned = ["https://example.com/a?utm_medium=x"]
        ok = r.extraction_plan(
            "https://example.com/a", returned_urls=returned)
        self.assertTrue(ok["allowed"])
        self.assertEqual(ok["max_chars"], 4000)
        self.assertIn("markdown", ok["formats"])
        denied = r.extraction_plan(
            "https://example.com/secret", returned_urls=returned)
        self.assertFalse(denied["allowed"])
        self.assertEqual(denied["reason"],
                         "arbitrary_url_rejected")
        with self.assertRaises(ValueError):
            r.extraction_plan(
                "https://example.com/a", returned_urls=returned,
                max_chars=20001)
        with self.assertRaises(ValueError):
            r.extraction_plan(
                "https://example.com/a", returned_urls=returned,
                body_max_bytes=r.BODY_MAX_BYTES + 1)

    def test_crawl_research_and_payload_budgets(self):
        crawl = r.crawl_plan("https://example.com", max_pages=20)
        self.assertTrue(crawl["respect_robots_txt"])
        self.assertTrue(
            crawl["validate_every_redirect_public_address"])
        research = r.research_plan("tantivy bm25", depth=2)
        self.assertTrue(research["evidence_required"])
        self.assertEqual(research["independent_domains_required"], 2)
        budget = r.payload_budget(
            {"results": [{"title": "أ"}]}, max_chars=100,
            max_bytes=200)
        self.assertTrue(budget["within_budget"])
        self.assertTrue(budget["json_rpc_framing_excluded"])
        with self.assertRaises(ValueError):
            r.payload_budget({"x": 1}, max_tokens=10)
        with self.assertRaises(ValueError):
            r.payload_budget({"x": float("nan")})

    def test_readiness_and_security(self):
        ready = r.readiness_plan(True, 0, False)
        self.assertTrue(ready["liveness"])
        self.assertFalse(ready["ready"])
        self.assertFalse(ready["search_verified"])
        local = r.security_plan()
        self.assertTrue(local["allowed"])
        exposed = r.security_plan(bind="0.0.0.0", mcp_http=True)
        self.assertFalse(exposed["allowed"])
        self.assertIn("auth_required_beyond_loopback",
                      exposed["blocked_reasons"])

    def test_rejected_and_daily_plan(self):
        self.assertFalse(
            r.reject_banned("copy_agpl_code_into_studio")["allowed"])
        self.assertFalse(r.reject_banned("unknown")["allowed"])
        self.assertTrue(
            r.reject_banned("session_bound_page_read")["allowed"])
        plan = r.plan_rustxng_patterns(title="قصة وفاء")
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertEqual(plan["search"]["max_results"], 5)
        self.assertIn("arbitrary_url_through_mcp", plan["rejected"])


if __name__ == "__main__":
    unittest.main()
