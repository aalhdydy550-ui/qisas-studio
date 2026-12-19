#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import tempfile
import unittest

from lib import alphacode_patterns as ap


def full_session():
    s = ap.AuditSession("تدقيق فيديو اليوم", target="daily")
    s.seed_all_categories()
    for category, spec in ap.CATEGORIES.items():
        for check in spec["checks"]:
            s.record(category, check, "pass", evidence="فحص موثق",
                     confidence="strong")
    return s


class TestRejected(unittest.TestCase):
    def test_offensive_named_and_rejected(self):
        for action in ("exploit third party", "offensive fuzzing",
                       "auth bypass", "اختبار اختراق ضد أنظمة الغير",
                       "تجاوز مصادقة"):
            with self.assertRaises(ap.OffensiveActionRejected):
                ap.assert_defensive(action)
        self.assertIn("offensive fuzzing", ap.REJECTED_ACTIONS)
        self.assertIn("authentication bypass", ap.REJECTED_ACTIONS)

    def test_defensive_scope_ok(self):
        self.assertTrue(ap.assert_defensive("تدقيق كابشن فيديونا"))
        with self.assertRaises(ap.OffensiveActionRejected):
            ap.AuditSession("pentest against others")


class TestConfidenceSeverity(unittest.TestCase):
    def test_five_confidence_levels(self):
        self.assertEqual(len(ap.CONFIDENCE), 5)
        self.assertEqual(set(ap.CONFIDENCE_AR), set(ap.CONFIDENCE))

    def test_unconfirmed_not_inflated(self):
        self.assertEqual(ap.capped_severity("inconclusive", "critical"),
                         "low")
        self.assertEqual(ap.capped_severity("strong", "critical"),
                         "medium")
        self.assertEqual(ap.capped_severity("false_positive", "high"),
                         "none")
        self.assertEqual(ap.capped_severity("informational", "high"),
                         "info")
        self.assertEqual(ap.capped_severity("confirmed", "critical"),
                         "critical")

    def test_invalid_values(self):
        with self.assertRaises(ValueError):
            ap.capped_severity("sure", "low")
        with self.assertRaises(ValueError):
            ap.capped_severity("strong", "huge")


class TestWorklist(unittest.TestCase):
    def test_ordered_by_priority_impact_phase(self):
        s = ap.AuditSession("تدقيق")
        low = s.add_work("retention", "retention_vs_previous", 1, 1)
        high = s.add_work("script_gate", "hook_words", 5, 5)
        report = s.add_work("publish", "open_question_first_comment",
                            5, 5, phase="report")
        ordered = [it["id"] for it in s.ordered_worklist()]
        self.assertEqual(ordered, [high, low, report])

    def test_unchecked_blocked_inconclusive_discovered(self):
        s = ap.AuditSession("تدقيق")
        s.seed_all_categories()
        s.record("captions", "phrase_sync", "blocked",
                 reason="لا ملف صوت بعد")
        s.record("audio", "music_level", "inconclusive",
                 evidence="قياس متذبذب")
        self.assertEqual(len(s.by_outcome("blocked")), 1)
        self.assertEqual(len(s.by_outcome("inconclusive")), 1)
        self.assertTrue(s.unchecked())
        self.assertNotIn("captions:phrase_sync",
                         [f"{i['category']}:{i['check']}"
                          for i in s.unchecked()])

    def test_parallel_batches_respect_deps(self):
        s = ap.AuditSession("تدقيق")
        a = s.add_work("script_gate", "hook_words", 5, 5)
        b = s.add_work("captions", "phrase_sync", 4, 4)
        c = s.add_work("publish", "open_question_first_comment",
                       5, 5, deps=[a, b])
        batches = s.parallel_batches()
        self.assertEqual(set(batches[0]), {a, b})
        self.assertEqual(batches[1], [c])

    def test_parallel_cycle_rejected(self):
        s = ap.AuditSession("تدقيق")
        a = s.add_work("script_gate", "hook_words", deps=[2])
        s.add_work("captions", "phrase_sync", deps=[a])
        with self.assertRaises(ValueError):
            s.parallel_batches()


class TestCoverageAndReport(unittest.TestCase):
    def test_minimum_per_category(self):
        s = ap.AuditSession("تدقيق")
        matrix = s.coverage_matrix()
        self.assertFalse(matrix["script_gate"]["min_met"])
        self.assertEqual(matrix["script_gate"]["min_checks"], 3)
        s = full_session()
        self.assertTrue(all(r["min_met"]
                            for r in s.coverage_matrix().values()))

    def test_blocked_does_not_count_toward_minimum(self):
        s = ap.AuditSession("تدقيق")
        s.record("retention", "retention_vs_previous", "blocked",
                 reason="لا أرقام بعد")
        self.assertFalse(s.coverage_matrix()["retention"]["min_met"])

    def test_report_rejects_incomplete(self):
        s = ap.AuditSession("تدقيق")
        with self.assertRaises(ap.IncompleteReportError) as ctx:
            s.build_report()
        self.assertTrue(any("الحد الأدنى" in g for g in ctx.exception.missing))

    def test_report_nine_sections_with_negative_blocked_inconclusive(self):
        s = full_session()
        # محجوب بسبب + غير حاسم فوق الحد الأدنى: يظهران ولا يمنعان.
        s.record("retention", "extra_blocked", "blocked",
                 reason="منصة لا تعرض الرقم")
        s.record("retention", "extra_unclear", "inconclusive",
                 evidence="عينة صغيرة")
        report = s.build_report()
        self.assertEqual(len(report), 9)
        self.assertTrue(report["6_negative_results"])
        self.assertEqual(len(report["7_blocked_and_inconclusive"]
                             ["blocked"]), 1)
        self.assertEqual(len(report["7_blocked_and_inconclusive"]
                             ["inconclusive"]), 1)
        self.assertEqual(report["8_missing_evidence"], [])
        self.assertIn("script_gate", report["3_coverage_matrix"])

    def test_missing_evidence_and_unexplained_blocked_reject(self):
        s = full_session()
        s.record("captions", "extra_fail", "fail", evidence="",
                 confidence="strong", claimed_severity="high")
        s.record("audio", "extra_blocked", "blocked", reason="")
        gaps = s.report_gaps()
        self.assertTrue(any("دليل ناقص" in g for g in gaps))
        self.assertTrue(any("محجوب بلا سبب" in g for g in gaps))
        with self.assertRaises(ap.IncompleteReportError):
            s.build_report()


class TestVerificationGate(unittest.TestCase):
    def test_gate_blocks_unverified_confirmation(self):
        s = ap.AuditSession("تدقيق")
        fid = s.add_finding("كابشن غير متزامن", "captions",
                            confidence="inconclusive",
                            claimed_severity="critical")
        # الخطورة مقصوصة ما دام غير مؤكد.
        self.assertEqual(s._finding(fid)["severity"], "low")
        ok, missing = s.verification_gate(fid)
        self.assertFalse(ok)
        self.assertEqual(len(missing), 4)
        with self.assertRaises(ap.VerificationGateError):
            s.confirm_finding(fid)

    def test_gate_passes_with_evidence_tests_recheck(self):
        s = ap.AuditSession("تدقيق")
        fid = s.add_finding("هوك طويل", "script_gate", confidence="strong",
                            claimed_severity="high",
                            evidence=["السكربت: 11 كلمة"])
        s.link_tests(fid, ["tests/test_alphacode_patterns.py"])
        s.link_tests(fid, ["tests/test_alphacode_patterns.py"])  # بلا تكرار
        self.assertEqual(len(s._finding(fid)["related_tests"]), 1)
        s.recheck(fid, evidence="إعادة قياس: 11 كلمة")
        finding = s.confirm_finding(fid)
        self.assertTrue(finding["confirmed"])
        self.assertEqual(finding["severity"], "high")  # بعد التأكيد فقط


class TestStateAndTools(unittest.TestCase):
    def test_save_load_resume_no_progress_loss(self):
        s = ap.AuditSession("تدقيق اليوم", target="daily")
        s.seed_all_categories()
        s.record("script_gate", "hook_words", "pass", evidence="5 كلمات",
                 confidence="confirmed")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nested", "state.json")
            s.save(path)
            loaded = ap.AuditSession.load(path)
        self.assertEqual(loaded.state["scope"], "تدقيق اليوم")
        self.assertIn("script_gate:hook_words", loaded.state["results"])
        self.assertTrue(loaded.unchecked())  # الباقي ظاهر للاستكمال
        self.assertEqual(loaded.coverage_matrix()["script_gate"]
                         ["executed"], 1)

    def test_tool_output_managed(self):
        out = ap.ingest_tool_output("check", "سطر\n" * 5000, max_chars=100)
        self.assertTrue(out["truncated"])
        self.assertEqual(len(out["excerpt"]), 100)
        self.assertEqual(out["lines"], 5000)
        self.assertEqual(len(out["sha256"]), 16)


class TestDailyPlan(unittest.TestCase):
    def test_daily_audit_plan(self):
        plan = ap.daily_audit_plan(slot="20:30", title="قصة",
                                   previous_analysed=True)
        self.assertTrue(plan["defensive_only"])
        # بوابة السكربت (أعلى أولوية×أثر) أول الـworklist.
        self.assertEqual(plan["worklist"][0]["category"], "script_gate")
        self.assertTrue(plan["parallel_batches"])
        self.assertEqual(set(plan["coverage_matrix"]), set(ap.CATEGORIES))
        # تحليل الأمس مسجل، والتقرير ما زال ناقصًا بصدق قبل الفحص.
        self.assertTrue(plan["report_gaps"])
        session = plan["session"]
        self.assertEqual(session.coverage_matrix()["publish"]["executed"], 1)


if __name__ == "__main__":
    unittest.main()
