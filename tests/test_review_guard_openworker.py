#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حارس المراجعة — أنماط OpenWorker (مسح 2026-12-13)."""
import os
import json
import tempfile
import unittest

from lib import approval as approval_lib
from lib import review_guard as rg


class _Tmp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()


class TestBreaker(_Tmp):
    def test_trips_after_threshold_denials(self):
        for _ in range(2):
            st = rg.record_denial(self.dir)
            self.assertFalse(st["tripped"])
        st = rg.record_denial(self.dir)
        self.assertTrue(st["tripped"])
        self.assertTrue(rg.auto_approval_paused(self.dir))

    def test_human_approval_breaks_streak_not_trip(self):
        rg.record_denial(self.dir)
        rg.record_denial(self.dir)
        rg.record_human_approval(self.dir)
        st = rg.record_denial(self.dir)
        self.assertFalse(st["tripped"])
        for _ in range(2):
            st = rg.record_denial(self.dir)
        self.assertTrue(st["tripped"])
        rg.record_human_approval(self.dir)
        self.assertTrue(rg.auto_approval_paused(self.dir))
        st = rg.reset_breaker(self.dir)
        self.assertFalse(st["tripped"])
        self.assertEqual(st["consecutive_denials"], 0)


class TestBreakerCorruptState(_Tmp):
    """عيب مؤجل 4: حالة تالفة كانت تصفّر القاطع (fail-open)."""

    CORRUPT = (
        "{corrupt",
        "[]",
        json.dumps({"breaker": "x", "guidance": {}}),
        json.dumps({"guidance": {}}),
        json.dumps({"breaker": {"tripped": "false",
                                "consecutive_denials": 0,
                                "threshold": 3},
                    "guidance": {}}),
        json.dumps({"breaker": {"tripped": False,
                                "consecutive_denials": -1,
                                "threshold": 3},
                    "guidance": {}}),
        json.dumps({"breaker": {"tripped": False,
                                "consecutive_denials": 0,
                                "threshold": 0},
                    "guidance": {}}),
        json.dumps({"breaker": {"tripped": False,
                                "consecutive_denials": True,
                                "threshold": 3},
                    "guidance": {}}),
        # رفض بلغ العتبة بلا قطع مسجل: قطع لا فتح.
        json.dumps({"breaker": {"tripped": False,
                                "consecutive_denials": 9,
                                "threshold": 3},
                    "guidance": {}}),
    )

    def _corrupt(self, payload):
        for _ in range(3):
            rg.record_denial(self.dir)
        self.assertTrue(rg.auto_approval_paused(self.dir))
        with open(os.path.join(self.dir, "review-guard.json"),
                  "w", encoding="utf-8") as fh:
            fh.write(payload)

    def test_corrupt_state_trips_and_gate_asks(self):
        for payload in self.CORRUPT:
            self._corrupt(payload)
            self.assertTrue(rg.auto_approval_paused(self.dir),
                            payload)
            self.assertTrue(rg.breaker_status(self.dir)["tripped"],
                            payload)
            gate = approval_lib.ApprovalGate(
                config_dir=self.dir,
                runs_directory=os.path.join(self.dir, "runs"))
            gate.set_level("auto")
            self.assertEqual(gate.check("publish"), "ask", payload)
            # موافقة بشرية وإرشاد لا يفكّان فسادًا؛ التصفير وحده.
            rg.record_human_approval(self.dir)
            self.assertTrue(rg.auto_approval_paused(self.dir),
                            payload)
            rg.set_guidance("ناشر", "راجع", self.dir)
            self.assertTrue(rg.auto_approval_paused(self.dir),
                            payload)
            rg.reset_breaker(self.dir)
            self.assertFalse(rg.auto_approval_paused(self.dir),
                             payload)

    def test_missing_state_is_fresh_not_tripped(self):
        self.assertFalse(rg.auto_approval_paused(self.dir))

    def test_corrupt_parked_box_raises_not_overwritten(self):
        path = os.path.join(self.dir, "parked-asks.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{corrupt")
        with self.assertRaises(rg.ReviewGuardError):
            rg.list_parked(self.dir)
        with self.assertRaises(rg.ReviewGuardError):
            rg.park_ask("publish", directory=self.dir)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "{corrupt")


class TestGuidance(_Tmp):
    def test_set_get_clear_and_cap(self):
        entry = rg.set_guidance("ناشر", "النشر بعد مراجعة الكابشن",
                                self.dir)
        self.assertFalse(entry["grants_access"])
        self.assertEqual(rg.get_guidance("ناشر", self.dir)["text"],
                         "النشر بعد مراجعة الكابشن")
        with self.assertRaises(rg.ReviewGuardError):
            rg.set_guidance("ناشر", "x" * 2401, self.dir)
        rg.set_guidance("ناشر", "", self.dir)
        self.assertIsNone(rg.get_guidance("ناشر", self.dir))


class TestParked(_Tmp):
    def test_park_list_resolve_denied_feeds_breaker(self):
        item = rg.park_ask("publish", reason="ask", context="ctx",
                           directory=self.dir)
        self.assertEqual(len(rg.list_parked(self.dir)), 1)
        done = rg.resolve_parked(item["id"], "denied", context="ctx",
                                 directory=self.dir)
        self.assertEqual(done["resolution"], "denied")
        self.assertEqual(rg.list_parked(self.dir), [])
        self.assertEqual(
            rg.breaker_status(self.dir)["consecutive_denials"], 1)

    def test_context_change_invalidates(self):
        item = rg.park_ask("publish", context="old",
                           directory=self.dir)
        with self.assertRaises(rg.ReviewGuardError):
            rg.resolve_parked(item["id"], "approved", context="new",
                              directory=self.dir)
        self.assertEqual(rg.list_parked(self.dir), [])
        all_items = rg.list_parked(self.dir, include_resolved=True)
        self.assertEqual(all_items[0]["status"], "stale")

    def test_oversized_context_uncertain_not_truncated(self):
        self.assertEqual(rg.assess_context("x" * 64001)["verdict"],
                         "uncertain-human")
        self.assertEqual(rg.assess_context("قصير")["verdict"], "ok")


class TestGateWiring(_Tmp):
    def _gate(self):
        return approval_lib.ApprovalGate(
            config_dir=self.dir,
            runs_directory=os.path.join(self.dir, "runs"))

    def test_tripped_breaker_downgrades_auto_to_ask(self):
        gate = self._gate()
        gate.set_level("auto")
        self.assertEqual(gate.check("publish"), "allow")
        for _ in range(3):
            rg.record_denial(self.dir)
        decision, reason = gate.decide("publish")
        self.assertEqual(decision, "ask")
        self.assertIn("قاطع", reason)
        rg.reset_breaker(self.dir)
        self.assertEqual(gate.check("publish"), "allow")

    def test_unattended_ask_is_parked(self):
        gate = self._gate()
        gate.set_level("ask")
        decision, reason = gate.decide(
            "publish", unattended=True, context="قصة اليوم")
        self.assertEqual(decision, "ask")
        parked = rg.list_parked(self.dir)
        self.assertEqual(len(parked), 1)
        self.assertEqual(parked[0]["action"], "publish")
        self.assertIn(parked[0]["id"], reason)

    def test_floor_still_denies_with_breaker(self):
        gate = self._gate()
        gate.set_level("full")
        self.assertEqual(gate.check("spend_money"), "deny")


if __name__ == "__main__":
    unittest.main()
