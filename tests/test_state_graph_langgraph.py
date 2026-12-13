# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات رسم الحالة التصريحي (مسح LangGraph 2026-12-13)."""
import tempfile
import unittest

from lib import state_graph as sg

SPEC = {
    "channels": {"log": {"reducer": "append"},
                 "total": {"reducer": "sum"}},
    "entry": "start",
    "nodes": {
        "start": {"ops": [{"append": "log", "value": "بدء"}]},
        "gate": {"interrupt": {"prompt": "موافقة؟", "into": "approved"}},
        "fan": {"send": {"over": "items", "node": "worker", "as": "item"}},
        "worker": {"ops": [{"inc": "total", "by": 1},
                           {"append": "log", "value": "عمل"}]},
        "skip": {"ops": [{"set": "skipped", "value": True}]},
    },
    "edges": {"start": "gate",
              "gate": {"when": {"key": "approved", "eq": True},
                       "then": "fan", "else": "skip"},
              "fan": "END", "skip": "END"},
}


class TestValidate(unittest.TestCase):
    def test_ok_no_warnings(self):
        r = sg.validate_spec(SPEC)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["warnings"], [])

    def test_bad_entry_and_edge(self):
        bad = {"entry": "x", "nodes": {"a": {}}, "edges": {"a": "zzz"}}
        r = sg.validate_spec(bad)
        self.assertFalse(r["ok"])
        self.assertGreaterEqual(len(r["errors"]), 2)


class TestRunInterruptResume(unittest.TestCase):
    def test_interrupt_then_resume_fanout(self):
        with tempfile.TemporaryDirectory() as td:
            store = sg.CheckpointStore(td)
            r = sg.run_graph(SPEC, {"items": [1, 2, 3]}, thread="t1",
                             store=store)
            self.assertEqual(r["status"], "interrupted")
            self.assertEqual(r["interrupt"]["prompt"], "موافقة؟")
            r2 = sg.run_graph(SPEC, thread="t1", store=store,
                              resume_value=True, _resuming=True)
            self.assertEqual(r2["status"], "done")
            self.assertEqual(r2["state"]["total"], 3)
            self.assertEqual(r2["state"]["log"].count("عمل"), 3)
            hist = store.history("t1")
            self.assertTrue(any(h.get("interrupt") for h in hist))

    def test_reject_routes_else(self):
        with tempfile.TemporaryDirectory() as td:
            store = sg.CheckpointStore(td)
            sg.run_graph(SPEC, {"items": []}, thread="t2", store=store)
            r = sg.run_graph(SPEC, thread="t2", store=store,
                             resume_value=False, _resuming=True)
            self.assertTrue(r["state"]["skipped"])

    def test_fork_time_travel(self):
        with tempfile.TemporaryDirectory() as td:
            store = sg.CheckpointStore(td)
            sg.run_graph(SPEC, {"items": [1]}, thread="t3", store=store)
            f = store.fork("t3", 1, "t3-fork")
            self.assertEqual(f["copied"], 1)
            with self.assertRaises(ValueError):
                store.fork("t3", 1, "t3-fork")

    def test_recursion_limit(self):
        loop = {"entry": "a", "nodes": {"a": {"ops": [
            {"inc": "n", "by": 1}]}}, "edges": {"a": "a"}}
        with self.assertRaises(ValueError):
            sg.run_graph(loop, {}, max_steps=5)


if __name__ == "__main__":
    unittest.main()
