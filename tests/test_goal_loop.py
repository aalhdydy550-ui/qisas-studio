#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات goal-loop — عقد هدف بمعايير مقاسة (أنماط DevEco).

وقت مُحقن دائمًا؛ الحالة في مجلد مؤقت لكل اختبار.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import goal_loop as gl  # noqa: E402

T0 = 1_800_000_000.0
DAY = 86400


class TestGoalLoop(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "goal.json")
        self.goal = gl.GoalLoop(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def _init(self, **kw):
        return self.goal.init(
            "ألف مشترك", ["مشتركون:>=:1000", "احتفاظ:>=:30:%"],
            T0, baseline={"مشتركون": 65, "احتفاظ": 10}, **kw)

    def test_plan_before_build(self):
        self._init()
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({"مشتركون": 100}, T0,
                              evidence="يوتيوب ستوديو")
        self.goal.approve(T0, by="المستخدم")
        result = self.goal.attempt(
            {"مشتركون": 500}, T0, evidence="يوتيوب ستوديو")
        self.assertEqual(result["state"], "in_progress")
        row = result["criteria"][0]
        self.assertFalse(row["met"])
        self.assertEqual(row["gap"], 500)
        # تقدم محسوب من خط الأساس 65 نحو 1000
        self.assertAlmostEqual(row["progress_pct"], 46.5, places=1)
        # معيار بلا قياس لا يُحسب محققًا
        self.assertFalse(result["criteria"][1]["measured"])
        self.assertFalse(result["criteria"][1]["met"])

    def test_achieved_only_when_all_met(self):
        self._init()
        self.goal.approve(T0)
        self.goal.attempt({"مشتركون": 1200}, T0, evidence="ستوديو")
        result = self.goal.attempt(
            {"احتفاظ": 31}, T0 + DAY, evidence="تحليلات")
        self.assertEqual(result["state"], "achieved")
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({"مشتركون": 1300}, T0 + 2 * DAY,
                              evidence="ستوديو")

    def test_attempt_requires_evidence_and_known_criterion(self):
        self._init()
        self.goal.approve(T0)
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({"مشتركون": 100}, T0, evidence="")
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({"مجهول": 1}, T0, evidence="مصدر")
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({}, T0, evidence="مصدر")

    def test_amend_invalidates_approval(self):
        self._init()
        self.goal.approve(T0)
        result = self.goal.amend_criterion("مشتركون:>=:2000", T0)
        self.assertEqual(result["status"], "planned")
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({"مشتركون": 100}, T0, evidence="مصدر")

    def test_plateau_stops_loop(self):
        self._init(plateau=2, max_attempts=10)
        self.goal.approve(T0)
        self.goal.attempt({"مشتركون": 200}, T0, evidence="ستوديو")
        self.goal.attempt({"مشتركون": 200}, T0 + DAY,
                          evidence="ستوديو")
        result = self.goal.attempt(
            {"مشتركون": 190}, T0 + 2 * DAY, evidence="ستوديو")
        self.assertEqual(result["state"], "stopped")
        self.assertIn("ركود", result["state_ar"])
        with self.assertRaises(gl.GoalError):
            self.goal.attempt({"مشتركون": 300}, T0 + 3 * DAY,
                              evidence="ستوديو")

    def test_max_attempts_and_reopen_with_reason(self):
        self._init(max_attempts=2, plateau=99)
        self.goal.approve(T0)
        self.goal.attempt({"مشتركون": 200}, T0, evidence="ستوديو")
        result = self.goal.attempt(
            {"مشتركون": 300}, T0 + DAY, evidence="ستوديو")
        self.assertEqual(result["state"], "stopped")
        self.assertIn("نفدت", result["state_ar"])
        with self.assertRaises(gl.GoalError):
            self.goal.reopen(T0 + DAY, reason="")
        result = self.goal.reopen(
            T0 + DAY, reason="طريقة جديدة: شورتات تراثية",
            extra_attempts=5)
        self.assertEqual(result["state"], "in_progress")
        self.assertEqual(result["attempts_left"], 5)

    def test_deadline_stops(self):
        self._init(deadline=T0 + DAY)
        self.goal.approve(T0)
        result = self.goal.verdict(T0 + 2 * DAY)
        self.assertEqual(result["state"], "stopped")
        self.assertIn("الموعد", result["state_ar"])

    def test_criterion_parsing_and_validation(self):
        self.assertEqual(
            gl.parse_criterion("تكلفة:<=:50:جنيه"),
            {"name": "تكلفة", "op": "<=", "target": 50.0,
             "unit": "جنيه"})
        for bad in ("بلا عامل", "x:>:5", "x:>=:نص", ":>=:5"):
            with self.assertRaises(gl.GoalError):
                gl.parse_criterion(bad)
        with self.assertRaises(gl.GoalError):
            self.goal.init("هدف", ["أ:>=:1", "أ:>=:2"], T0)
        self._init()
        with self.assertRaises(gl.GoalError):
            gl.GoalLoop(self.path).init("ثانٍ", ["ب:>=:1"], T0)

    def test_state_persists_across_instances(self):
        self._init()
        self.goal.approve(T0)
        self.goal.attempt({"مشتركون": 500, "احتفاظ": 30}, T0,
                          evidence="ستوديو")
        again = gl.GoalLoop(self.path).verdict(T0)
        self.assertEqual(again["attempts"], 1)
        self.assertTrue(again["criteria"][1]["met"])


if __name__ == "__main__":
    unittest.main()
