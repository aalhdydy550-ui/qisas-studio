#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط MCP (مسح modelcontextprotocol.io 2026-12-13)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import mcp_patterns as mp


class TestMCPKit(unittest.TestCase):
    def test_discover_manifest_annotations(self):
        schema = {"commands": [
            {"name": "doctor", "help": "فحص", "subcommands": []},
            {"name": "publish", "help": "نشر", "subcommands": []}]}
        m = mp.discover_manifest(schema, readonly_names=("doctor",))
        self.assertEqual(m["toolCount"], 2)
        self.assertIn("2026-07-28", m["supportedVersions"])
        by = {t["name"]: t["annotations"] for t in m["tools"]}
        self.assertTrue(by["doctor"]["readOnlyHint"])
        self.assertTrue(by["publish"]["destructiveHint"])
        self.assertTrue(by["publish"]["openWorldHint"])

    def test_resource_template(self):
        self.assertEqual(
            mp.resource_template_match(
                "studio://runs/{run}/log", "studio://runs/r1/log"),
            {"run": "r1"})
        self.assertEqual(
            mp.resource_template_match(
                "studio://files/{path*}", "studio://files/a/b.txt"),
            {"path": "a/b.txt"})
        self.assertIsNone(mp.resource_template_match(
            "studio://runs/{run}", "studio://runs/a/b"))

    def test_prompt_declared_only(self):
        out = mp.render_prompt("قصة عن {topic}", {"topic": "الأمانة"},
                               ["topic"])
        self.assertIn("الأمانة",
                      out["messages"][0]["content"]["text"])
        with self.assertRaises(mp.MCPError):
            mp.render_prompt("x", {}, ["topic"])
        with self.assertRaises(mp.MCPError):
            mp.render_prompt("x", {"topic": "a", "z": 1}, ["topic"])

    def test_elicitation_no_secrets(self):
        ok = mp.validate_elicitation({
            "type": "object",
            "properties": {"choice": {"type": "string",
                                      "enum": ["1", "2"]}},
            "required": ["choice"]})
        self.assertTrue(ok["ok"])
        with self.assertRaises(mp.MCPError):
            mp.validate_elicitation({
                "type": "object",
                "properties": {"password": {"type": "string"}}})
        with self.assertRaises(mp.MCPError):
            mp.validate_elicitation({
                "type": "object",
                "properties": {"nested": {"type": "object"}}})

    def test_paginate_cursor(self):
        p1 = mp.paginate(list(range(10)), page_size=4)
        self.assertEqual(p1["items"], [0, 1, 2, 3])
        p2 = mp.paginate(list(range(10)), cursor=p1["nextCursor"],
                         page_size=4)
        self.assertEqual(p2["items"], [4, 5, 6, 7])
        with self.assertRaises(mp.MCPError):
            mp.paginate([1], cursor="!!bad!!")

    def test_progress_cancel_structured_diff(self):
        self.assertEqual(
            mp.progress_event("t", 3, total=10)["params"]["progress"],
            3)
        with self.assertRaises(mp.MCPError):
            mp.progress_event("t", 11, total=10)
        self.assertEqual(
            mp.cancel_event(7, "بطيء")["params"]["requestId"], 7)
        bad = mp.validate_structured(
            {"views": "كثير"},
            {"type": "object", "required": ["views", "likes"],
             "properties": {"views": {"type": "integer"}}})
        self.assertFalse(bad["ok"])
        self.assertEqual(len(bad["errors"]), 2)
        d = mp.list_changed_diff(["a", "b"], ["b", "c"])
        self.assertEqual(d["added"], ["c"])
        self.assertEqual(d["removed"], ["a"])
        self.assertTrue(d["changed"])


if __name__ == "__main__":
    unittest.main()
