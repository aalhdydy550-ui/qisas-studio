# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import gemini_bridge_patterns as g


class TestGeminiBridge(unittest.TestCase):
    def test_seven_capabilities(self):
        self.assertEqual(len(g.CAPABILITIES), 7)

    def test_unknown_fail_closed(self):
        self.assertFalse(g.route_capability("nope")["ok"])

    def test_image_paid_gate_fallback(self):
        r = g.route_capability("image")
        self.assertFalse(r["ok"])
        self.assertEqual(r["route"], "local_stills_pipeline")
        self.assertTrue(g.route_capability(
            "image", amount_approved=True)["ok"])
        self.assertFalse(g.route_capability(
            "image", amount_approved="false")["ok"])

    def test_manifest_no_secrets(self):
        m = g.output_manifest("my proj!", "pdf", 2)
        self.assertFalse(m["secrets_included"])
        self.assertEqual(len(m["files"]), 2)
        with self.assertRaises(ValueError):
            g.output_manifest("x", "nope")
        with self.assertRaises(ValueError):
            g.output_manifest("x", "pdf", True)

    def test_research_429_hard_stop(self):
        p = g.background_research_plan("موضوع")
        self.assertIn("hard_stop", p["on_429"])
        with self.assertRaises(ValueError):
            g.background_research_plan("x", timeout_s=float("nan"))

    def test_plan_shape(self):
        p = g.plan_gemini_bridge()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertIn("paste_api_key_in_chat_or_file",
                      p["rejected"])


if __name__ == "__main__":
    unittest.main()
