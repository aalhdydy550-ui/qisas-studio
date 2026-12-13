# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط AG-UI الرسمي فوق مسح CopilotKit (2026-12-13)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import agui_protocol as agp  # noqa: E402


def _run(outcome=None):
    evs = [{"type": "RUN_STARTED", "threadId": "t", "runId": "r"},
           {"type": "TEXT_MESSAGE_CHUNK", "messageId": "m1",
            "role": "assistant", "delta": "سلام"},
           {"type": "TOOL_CALL_START", "toolCallId": "c1",
            "toolCallName": "search"},
           {"type": "TOOL_CALL_ARGS", "toolCallId": "c1",
            "delta": "{}"},
           {"type": "TOOL_CALL_END", "toolCallId": "c1"},
           {"type": "TOOL_CALL_RESULT", "messageId": "m2",
            "toolCallId": "c1", "content": "ok"},
           {"type": "RUN_FINISHED", "threadId": "t",
            "runId": "r"}]
    if outcome:
        evs[-1]["outcome"] = outcome
    return evs


class TestProtocol(unittest.TestCase):
    def test_31_types(self):
        self.assertEqual(len(agp.EVENT_TYPES), 31)

    def test_valid_run_with_chunk(self):
        r = agp.validate_protocol(_run())
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["runs"][0]["outcome"], "success")

    def test_interrupt_needs_interrupts_and_cancelled_no_result(
            self):
        r = agp.validate_protocol(_run({"type": "interrupt"}))
        self.assertFalse(r["ok"])
        evs = _run({"type": "cancelled"})
        evs[-1]["result"] = 1
        self.assertFalse(agp.validate_protocol(evs)["ok"])

    def test_truncated_and_late_error(self):
        r = agp.validate_protocol(_run()[:-1])
        self.assertTrue(r["truncated"])
        r = agp.validate_protocol(_run() + [
            {"type": "RUN_ERROR", "message": "flush"}])
        self.assertTrue(r["late_error"])
        self.assertEqual(r["runs"][0]["outcome"], "error")

    def test_enforce_unknown_vs_malformed(self):
        r = agp.enforce([
            {"type": "FUTURE_EVENT", "x": 1},
            {"type": "RUN_STARTED", "threadId": "t",
             "runId": "r", "newProp": 1, "parentRunId": None},
            {"type": "TEXT_MESSAGE_CONTENT", "messageId": 5,
             "delta": "x"}])
        self.assertFalse(r["ok"])  # messageId رقمي قاتل
        self.assertEqual(len(r["events"]), 1)
        self.assertNotIn("newProp", r["events"][0])
        self.assertNotIn("parentRunId", r["events"][0])
        self.assertGreaterEqual(len(r["warnings"]), 3)


class TestPatchAndMessages(unittest.TestCase):
    def test_json_patch_atomic(self):
        state = {"a": [1, 2], "b": {"c": 1}}
        out = agp.apply_json_patch(state, [
            {"op": "add", "path": "/a/-", "value": 3},
            {"op": "move", "from": "/b/c", "path": "/b/d"},
            {"op": "test", "path": "/b/d", "value": 1}])
        self.assertEqual(out, {"a": [1, 2, 3], "b": {"d": 1}})
        with self.assertRaises(agp.AGUIError):
            agp.apply_json_patch(state, [
                {"op": "replace", "path": "/a/9", "value": 0}])
        self.assertEqual(state, {"a": [1, 2], "b": {"c": 1}})

    def test_reconcile_keeps_activity(self):
        cur = [{"id": "1", "role": "user"},
               {"id": "2", "role": "activity"},
               {"id": "3", "role": "assistant"}]
        snap = [{"id": "3", "role": "assistant", "content": "جديد"},
                {"id": "4", "role": "assistant"}]
        out = agp.reconcile_messages(cur, snap)
        self.assertEqual([m["id"] for m in out], ["2", "3", "4"])
        self.assertEqual(out[1]["content"], "جديد")


class TestInputResumeCapsVersion(unittest.TestCase):
    def test_run_input(self):
        r = agp.validate_run_input({
            "threadId": "t", "runId": "r", "future": 1,
            "messages": [{"role": "activity"}, {"role": "user"}],
            "forwardedProps": {"x": None}})
        self.assertTrue(r["ok"], r)
        self.assertEqual(len(r["input"]["messages"]), 1)
        self.assertEqual(r["input"]["tools"], [])
        self.assertFalse(agp.validate_run_input(
            {"runId": "r"})["ok"])

    def test_resume_coverage(self):
        ints = [{"id": "i1"}, {"id": "i2",
                               "expiresAt": "2026-01-01"}]
        r = agp.validate_resume(ints, [
            {"interruptId": "i1", "status": "resolved"}],
            now_iso="2026-12-13")
        self.assertFalse(r["ok"])
        self.assertEqual(r["uncovered"], ["i2"])
        r = agp.validate_resume(ints, [
            {"interruptId": "i1", "status": "resolved"},
            {"interruptId": "i2", "status": "abandoned"},
            {"interruptId": "zz", "status": "resolved"}],
            now_iso="2026-12-13")
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["warnings"])

    def test_capabilities_and_version(self):
        r = agp.check_capabilities(
            {"reasoning": {"supported": False}, "future": {}},
            events=[{"type": "REASONING_START"}])
        self.assertTrue(r["ok"])  # إرشادي لا رفض
        self.assertTrue(r["warnings"])
        self.assertTrue(agp.negotiate_version("1.10", "1.9")
                        ["serve"])
        self.assertFalse(agp.negotiate_version("2.0", "1.0")
                         ["serve"])

    def test_usage_downgrade_sse(self):
        r = agp.usage_totals([{"provider": "p", "model": "m",
                               "inputTokens": 100,
                               "cachedInputTokens": 40,
                               "outputTokens": 50,
                               "reasoningTokens": 10}])
        self.assertTrue(r["ok"])
        self.assertEqual(r["totals"]["p/m"]["totalTokens"], 150)
        d = agp.downgrade(
            [{"type": "TEXT_MESSAGE_CONTENT", "messageId": "m",
              "delta": "x", "subagentRunId": "s"},
             {"type": "REASONING_START", "messageId": "m"}],
            drop_families=("reasoning",))
        self.assertTrue(d["lossy"])
        self.assertNotIn("subagentRunId", d["events"][0])
        evs = _run()
        self.assertEqual(agp.sse_decode(agp.sse_encode(evs)), evs)


if __name__ == "__main__":
    unittest.main()
