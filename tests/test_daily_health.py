# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import daily_health as dh  # noqa: E402


class TestDailyHealth(unittest.TestCase):
    def test_mechanical_is_auto_fix(self):
        item = dh.classify({"kind": "doc_numbers_sync",
                            "severity": "low"})
        self.assertEqual(item["lane"], "auto_fix")
        self.assertEqual(item["sla_days"], 30)

    def test_code_defect_is_draft_not_silent(self):
        plan = dh.remediation_plan(
            {"kind": "code_defect", "severity": "high"})
        self.assertEqual(plan["lane"], "draft_patch")
        self.assertFalse(plan["auto_merge"])
        self.assertFalse(plan["direct_push"])
        self.assertTrue(any("CI" in s for s in plan["steps_ar"]))

    def test_unknown_and_major_blocked_fail_closed(self):
        for kind in ("dependency_major", "security_secret",
                     "something_new", ""):
            self.assertEqual(
                dh.classify({"kind": kind})["lane"], "blocked")

    def test_bad_severity_defaults_medium(self):
        item = dh.classify({"kind": "code_defect",
                            "severity": "urgent!!"})
        self.assertEqual(item["severity"], "medium")
        self.assertEqual(item["sla_days"], 7)

    def test_fingerprint_stable_and_dedupes(self):
        f = {"kind": "code_defect", "path": "lib/x.py",
             "rule": "r1", "title": "عيب"}
        self.assertEqual(dh.fingerprint(f), dh.fingerprint(dict(f)))
        grouped = dh.group_findings([f, dict(f)])
        self.assertEqual(grouped["duplicates"], 1)
        self.assertEqual(len(grouped["fresh"]), 1)

    def test_known_finding_not_reopened(self):
        f = {"kind": "code_defect", "path": "lib/x.py"}
        grouped = dh.group_findings(
            [f], known_fingerprints=[dh.fingerprint(f)])
        self.assertEqual(grouped["already_known"], 1)
        self.assertEqual(grouped["fresh"], [])

    def test_daily_cap_and_severity_order(self):
        findings = [{"kind": "code_defect", "path": "lib/%d.py" % i,
                     "severity": "low"} for i in range(7)]
        findings.append({"kind": "test_failure",
                         "severity": "critical"})
        grouped = dh.group_findings(findings)
        self.assertEqual(len(grouped["today"]),
                         dh.MAX_FIXES_PER_DAY)
        self.assertEqual(grouped["today"][0]["severity"],
                         "critical")
        self.assertEqual(len(grouped["deferred"]), 3)

    def test_dependency_stability_step(self):
        plan = dh.remediation_plan({"kind": "dependency_patch"})
        self.assertTrue(any("ثبات" in s for s in plan["steps_ar"]))

    def test_rejected_methods_named(self):
        for method in dh.REJECTED:
            self.assertFalse(dh.reject_banned(method)["allowed"])
        self.assertFalse(dh.reject_banned("whatever")["allowed"])
        self.assertTrue(
            dh.reject_banned("scheduled_scan")["allowed"])

    def test_plan_shape_no_network_no_paid(self):
        plan = dh.plan_daily_health(findings=[
            {"kind": "env_links_restore", "severity": "high"},
            {"kind": "dependency_major", "severity": "high"},
        ])
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertEqual(plan["today_count"], 1)
        self.assertEqual(plan["blocked_count"], 1)
        self.assertIn("فحص يومي", plan["detail_ar"])

    def test_schedule_policy_no_automerge(self):
        policy = dh.schedule_policy()
        self.assertEqual(policy["cadence"], "daily")
        self.assertFalse(policy["auto_merge"])
        self.assertTrue(policy["ci_green_required"])
        self.assertTrue(policy["routine_silence"])


if __name__ == "__main__":
    unittest.main()
