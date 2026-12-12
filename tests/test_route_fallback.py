#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات المسارات الاحتياطية وتفاوض القدرات (نمط مسح Y2A-Auto)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import route_fallback as rf


class TestNormalize(unittest.TestCase):
    def test_alias_and_case(self):
        aliases = {"bcut": "bcut_pc"}
        known = {"auto", "bcut_pc", "web"}
        self.assertEqual(rf.normalize_route(" BCUT ", aliases, known),
                         "bcut_pc")
        self.assertEqual(rf.normalize_route("web", aliases, known),
                         "web")

    def test_unknown_is_none_not_guess(self):
        self.assertIsNone(rf.normalize_route("xyz", {}, {"web"}))
        self.assertIsNone(rf.normalize_route(None, {}, {"web"}))


class TestRouteChain(unittest.TestCase):
    def test_fallback_after_primary_failure(self):
        def attempt(route):
            return (route == "web"), ("603" if route != "web"
                                      else "ok")
        route, value, log = rf.run_route_chain(
            ["bcut_pc", "web"], attempt)
        self.assertEqual(route, "web")
        self.assertEqual(log[0]["detail"], "603")
        self.assertTrue(log[1]["ok"])

    def test_all_fail_returns_none_with_log(self):
        route, value, log = rf.run_route_chain(
            ["a", "b"], lambda r: (False, "سبب"))
        self.assertIsNone(route)
        self.assertEqual(len(log), 2)


class TestDowngrade(unittest.TestCase):
    def test_ladder_drops_until_accepted_and_learns(self):
        cache = rf.CapabilityCache()
        seen = []

        def send(params):
            seen.append(dict(params))
            if "temperature" in params or "response_format" in params:
                raise ValueError("معلمة مرفوضة")
            return True, "رد"

        value, dropped = rf.call_with_downgrade(
            send, {"model": "m", "temperature": 0.7,
                   "response_format": "json"},
            [("response_format",), ("temperature",)],
            cache=cache, endpoint="ep", model="m")
        self.assertEqual(value, "رد")
        self.assertEqual(set(dropped),
                         {"response_format", "temperature"})
        self.assertEqual(cache.rejected("ep", "m"),
                         {"response_format", "temperature"})

    def test_no_learning_without_success(self):
        cache = rf.CapabilityCache()

        def send(params):
            return False, None

        with self.assertRaises(RuntimeError):
            rf.call_with_downgrade(
                send, {"model": "m", "temperature": 1},
                [("temperature",)],
                cache=cache, endpoint="ep", model="m")
        self.assertEqual(cache.rejected("ep", "m"), set())

    def test_learned_params_dropped_upfront(self):
        cache = rf.CapabilityCache()
        cache.learn("ep", "m", ["temperature"])
        seen = []

        def send(params):
            seen.append(dict(params))
            return True, "رد"

        rf.call_with_downgrade(
            send, {"model": "m", "temperature": 1}, [],
            cache=cache, endpoint="ep", model="m")
        self.assertNotIn("temperature", seen[0])


if __name__ == "__main__":
    unittest.main()
