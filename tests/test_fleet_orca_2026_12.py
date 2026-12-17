# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط Orca (fleet) — مسح 2026-12-13."""
import unittest
from datetime import datetime

from lib import fleet_orca as fo

DIFF = """diff --git a/lib/x.py b/lib/x.py
--- a/lib/x.py
+++ b/lib/x.py
@@ -1,3 +1,4 @@
 import os
+import sys
 x = 1
-print(x)
+print(x, sys.argv)
"""


class TestPlan(unittest.TestCase):
    def test_layers_and_safe(self):
        r = fo.plan_workspaces([
            {"name": "a", "files": ["lib/a.py"]},
            {"name": "b", "files": ["lib/b.py"]},
            {"name": "merge", "files": ["studio.py"],
             "depends_on": ["a", "b"]}])
        self.assertTrue(r["parallel_safe"])
        self.assertEqual(r["layers"], [["a", "b"], ["merge"]])
        self.assertEqual(r["workspaces"][0]["workspace"], "ws-a")

    def test_conflict_named(self):
        r = fo.plan_workspaces([
            {"name": "a", "files": ["studio.py"]},
            {"name": "b", "files": ["studio.py"]}])
        self.assertFalse(r["parallel_safe"])
        self.assertEqual(r["conflicts"][0]["owners"], ["a", "b"])

    def test_cycle_and_unknown(self):
        with self.assertRaises(ValueError):
            fo.plan_workspaces([{"name": "a", "depends_on": ["b"]},
                                {"name": "b", "depends_on": ["a"]}])
        with self.assertRaises(ValueError):
            fo.plan_workspaces([{"name": "a", "depends_on": ["zzz"]}])


class TestReview(unittest.TestCase):
    def test_anchored_and_orphaned(self):
        r = fo.check_review_notes(DIFF, [
            {"file": "lib/x.py", "line": 2, "text": "ليه sys؟"},
            {"file": "lib/x.py", "line": 99, "text": "تاهت"}])
        self.assertEqual(len(r["anchored"]), 1)
        self.assertEqual(len(r["orphaned"]), 1)
        self.assertIn("lib/x.py:2", r["feedback"])


class TestUsageTriggerJumpMove(unittest.TestCase):
    def test_usage_suggests_lightest(self):
        r = fo.usage_report([
            {"name": "claude", "used": 90, "limit": 100,
             "resets_at": "2026-12-14T00:00:00"},
            {"name": "codex", "used": 10, "limit": 100}],
            now=datetime(2026, 12, 13, 12, 0))
        self.assertEqual(r["suggested"], "codex")
        self.assertEqual(r["soonest_reset"]["in_hours"], 12.0)

    def test_usage_reset_with_offset_converted_not_stripped(self):
        # 02:00+02:00 = 00:00 UTC؛ تجريد المنطقة دون تحويل كان
        # يعطي 14 ساعة بدل 12 على جهاز توقيته UTC.
        import time
        if time.localtime().tm_gmtoff != 0:
            self.skipTest("يفترض توقيت جهاز UTC")
        r = fo.usage_report([
            {"name": "a", "used": 1, "limit": 10,
             "resets_at": "2026-12-14T02:00:00+02:00"}],
            now=datetime(2026, 12, 13, 12, 0))
        self.assertEqual(r["accounts"][0]["reset_in_hours"], 12.0)

    def test_usage_rejects_bool_and_nan(self):
        for bad in ({"name": "a", "used": True, "limit": 10},
                    {"name": "a", "used": 1, "limit": float("nan")},
                    {"name": "a", "used": float("inf"), "limit": 10}):
            with self.assertRaises(ValueError):
                fo.usage_report([bad])

    def test_trigger_schedule_next(self):
        # 2026-12-13 أحد؛ الاثنين=0 فالإطلاق الاثنين 14 ديسمبر 09:00
        r = fo.check_trigger({"kind": "schedule", "weekdays": [0, 1, 2, 3, 4],
                              "time": "09:00"},
                             now=datetime(2026, 12, 13, 12, 0))
        self.assertEqual(r["next_fire"], "2026-12-14T09:00")
        with self.assertRaises(ValueError):
            fo.check_trigger({"kind": "event", "event": "nope"})

    def test_jump_fuzzy(self):
        r = fo.jump_search(["ws-alpha", "ws-beta", "docs"], "wb")
        self.assertEqual(r["matches"][0]["name"], "ws-beta")

    def test_move_roundtrip_preserves(self):
        msgs = [{"role": "user", "text": "صلّح الخطأ"},
                {"role": "assistant", "text": "تم"}]
        term = fo.move_context(msgs, "terminal")
        self.assertIn("$ صلّح الخطأ", term["text"])
        chat = fo.move_context(term["messages"], "chat")
        self.assertEqual(chat["messages"], msgs)


if __name__ == "__main__":
    unittest.main()
