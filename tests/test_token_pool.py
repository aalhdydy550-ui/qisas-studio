#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مخطط الرصيد اليومي (``lib/token_pool``) — نمط free.ai."""
import contextlib
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import token_pool


class ParseTest(unittest.TestCase):
    def test_plan_sums_duplicates(self):
        self.assertEqual(
            token_pool.parse_plan(["story=2", "story=1", "hook=3"]),
            {"story": 3, "hook": 3})

    def test_unknown_task_rejected(self):
        with self.assertRaises(ValueError):
            token_pool.parse_plan(["nope=1"])

    def test_bad_count_rejected(self):
        with self.assertRaises(ValueError):
            token_pool.parse_plan(["story=x"])
        with self.assertRaises(ValueError):
            token_pool.parse_plan(["story=-1"])

    def test_limits_override_and_unlimited(self):
        self.assertEqual(token_pool.parse_limits(["veo=20"]),
                         {"veo": 20})
        self.assertEqual(token_pool.parse_limits(["veo=none"]),
                         {"veo": None})
        with self.assertRaises(ValueError):
            token_pool.parse_limits(["nope=1"])


class EvaluateTest(unittest.TestCase):
    def test_daily_plan_fits(self):
        report = token_pool.evaluate(
            {"story": 3, "hook": 3, "caption": 3, "image": 6,
             "video-clip": 5, "voice": 3, "music": 3})
        self.assertTrue(report["fits_free_pool"])
        self.assertEqual(report["pools"]["veo"]["used"], 50)
        self.assertEqual(report["pools"]["veo"]["remaining"], 0)
        self.assertIsNone(report["pools"]["local"]["limit"])

    def test_veo_over_suggests_local_alternative(self):
        report = token_pool.evaluate({"video-clip": 6})
        self.assertFalse(report["fits_free_pool"])
        self.assertTrue(report["pools"]["veo"]["over"])
        self.assertTrue(any("video-local" in s
                            for s in report["suggestions"]))

    def test_over_without_local_alt_needs_approval_note(self):
        report = token_pool.evaluate({"story": 600})
        self.assertFalse(report["fits_free_pool"])
        self.assertTrue(any("موافقة مبلغ" in s
                            for s in report["suggestions"]))

    def test_limit_override_changes_verdict(self):
        report = token_pool.evaluate({"video-clip": 6},
                                     {"veo": 60})
        self.assertTrue(report["fits_free_pool"])

    def test_report_is_json_serializable(self):
        json.dumps(token_pool.evaluate({"story": 1}),
                   ensure_ascii=False)


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = token_pool.main(argv)
        return code, buf.getvalue()

    def test_catalog_and_pools(self):
        code, out = self.run_cli(["catalog"])
        self.assertEqual(code, 0)
        self.assertIn("video-clip", out)
        code, out = self.run_cli(["pools"])
        self.assertEqual(code, 0)
        self.assertIn("بلا سقف", out)

    def test_plan_exit_codes(self):
        code, _ = self.run_cli(["plan", "story=2", "video-clip=5"])
        self.assertEqual(code, 0)
        code, out = self.run_cli(["plan", "video-clip=9"])
        self.assertEqual(code, 1)
        self.assertIn("تتجاوز", out)

    def test_plan_json(self):
        code, out = self.run_cli(["plan", "story=1", "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["fits_free_pool"])


if __name__ == "__main__":
    unittest.main()
