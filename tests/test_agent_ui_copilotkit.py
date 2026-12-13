# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط CopilotKit المكيفة: أحداث/حالة/واجهة توليدية/مسارات."""
import unittest

from lib import agent_ui as aui

GOOD = [
    {"type": "run_started"},
    {"type": "state_snapshot", "state": {"city": "القاهرة", "n": 1}},
    {"type": "text_start"}, {"type": "text_delta", "delta": "مرحبا"},
    {"type": "text_end"},
    {"type": "tool_start", "name": "search"},
    {"type": "tool_args", "args": "{}"}, {"type": "tool_end"},
    {"type": "tool_result", "result": "ok"},
    {"type": "state_delta",
     "delta": [{"op": "set", "path": "/n", "value": 2}]},
    {"type": "run_finished"},
]


class TestEvents(unittest.TestCase):
    def test_good_stream_and_replay(self):
        self.assertTrue(aui.validate_event_stream(GOOD)["ok"])
        self.assertEqual(aui.replay_state(GOOD),
                         {"city": "القاهرة", "n": 2})

    def test_bad_pairing_and_delta_before_snapshot(self):
        bad = [{"type": "run_started"}, {"type": "text_end"},
               {"type": "state_delta", "delta": []},
               {"type": "bogus"}, {"type": "run_finished"}]
        r = aui.validate_event_stream(bad)
        self.assertFalse(r["ok"])
        self.assertGreaterEqual(len(r["errors"]), 3)

    def test_unclosed_run(self):
        r = aui.validate_event_stream([{"type": "run_started"}])
        self.assertFalse(r["ok"])


class TestState(unittest.TestCase):
    def test_diff_apply_roundtrip(self):
        old = {"a": 1, "b": {"c": 2, "d": 3}, "gone": True}
        new = {"a": 1, "b": {"c": 9}, "fresh": [1]}
        delta = aui.diff_state(old, new)
        self.assertEqual(aui.apply_delta(old, delta), new)

    def test_apply_rejects_bad_op(self):
        with self.assertRaises(aui.AgentUIError):
            aui.apply_delta({}, [{"op": "move", "path": "/x"}])


class TestSpec(unittest.TestCase):
    def test_valid_spec(self):
        spec = [{"component": "card",
                 "props": {"title": "t", "body": "b"}},
                {"component": "choice",
                 "props": {"question": "؟", "options": ["1", "2"]}}]
        self.assertTrue(aui.validate_ui_spec(spec)["ok"])

    def test_unknown_component_and_prop_rejected(self):
        spec = [{"component": "iframe", "props": {"src": "x"}},
                {"component": "card",
                 "props": {"title": "t", "body": "b", "onclick": "x"}}]
        r = aui.validate_ui_spec(spec)
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["errors"]), 2)


class TestContextTrajectoriesSuggestions(unittest.TestCase):
    def test_context_ttl(self):
        ctx = aui.ReadableContext()
        ctx.set("live", 1, ttl_seconds=100, now=1000)
        ctx.set("dead", 2, ttl_seconds=10, now=1000)
        snap = ctx.snapshot(now=1050)
        self.assertEqual(snap["context"], {"live": 1})
        self.assertEqual(snap["stale"], ["dead"])

    def test_trajectory_proposals_need_support_and_review(self):
        trajs = [{"id": str(i), "outcome": "success",
                  "tools": ["search", "publish"]} for i in range(3)]
        trajs.append({"id": "x", "outcome": "failure",
                      "tools": ["search", "publish"]})
        r = aui.trajectory_skill_proposals(trajs, min_support=3)
        self.assertEqual(len(r["proposals"]), 1)
        self.assertEqual(r["proposals"][0]["status"],
                         "needs_human_review")
        self.assertEqual(r["proposals"][0]["evidence"],
                         ["0", "1", "2"])

    def test_suggestions_require_state(self):
        actions = [{"id": "publish", "label": "انشر",
                    "requires": ["video"]},
                   {"id": "help", "label": "مساعدة"}]
        r = aui.suggestions({}, actions)
        self.assertEqual([s["id"] for s in r["suggestions"]], ["help"])
        r = aui.suggestions({"video": "v.mp4"}, actions)
        self.assertEqual(len(r["suggestions"]), 2)


if __name__ == "__main__":
    unittest.main()
