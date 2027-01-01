# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import self_improvement as si  # noqa: E402


def candidate(**overrides):
    item = {
        "domain": "reliability",
        "kind": "code",
        "title": "حارس لعيب متكرر",
        "target": "lib/example.py",
        "risk": "low",
        "evidence_count": 3,
        "heldout_cases": 5,
        "edit_count": 2,
        "baseline_score": 0.70,
        "candidate_score": 0.82,
        "reversible": True,
        "tests_passed": True,
        "guard_added": True,
    }
    item.update(overrides)
    return item


class TestSelfImprovement(unittest.TestCase):
    def test_weakest_measured_domain_is_focus(self):
        focus = si.choose_daily_focus({
            "reliability": {"score": 0.91, "sample": 20},
            "retention": {"score": 0.42, "sample": 6},
            "growth": {"score": 0.55, "sample": 30},
        })
        self.assertEqual(focus["domain"], "retention")
        self.assertEqual(focus["reason"],
                         "weakest_measured_domain")

    def test_no_metric_means_measure_first_not_invented_focus(self):
        focus = si.choose_daily_focus({
            "retention": {"score": "bad", "sample": 6},
            "growth": {"score": 0.5, "sample": 0},
        })
        self.assertEqual(focus["domain"], "measure_first")

    def test_critical_domain_overrides_weakest(self):
        focus = si.choose_daily_focus(
            {"retention": {"score": 0.1, "sample": 3}},
            critical_domain="security_guards")
        self.assertEqual(focus["domain"], "security_guards")
        self.assertEqual(focus["reason"], "critical_override")

    def test_code_candidate_with_strict_gain_adopted_locally(self):
        item = si.evaluate_candidate(candidate())
        self.assertEqual(item["status"], "adopt_locally")
        self.assertEqual(item["gain"], 0.12)
        self.assertFalse(item["auto_push"])

    def test_tie_and_regression_are_rejected(self):
        for score in (0.70, 0.69):
            item = si.evaluate_candidate(
                candidate(candidate_score=score))
            self.assertEqual(item["status"], "rejected_buffer")
            self.assertIn("no_strict_heldout_gain", item["reasons"])

    def test_code_needs_tests_and_permanent_guard(self):
        item = si.evaluate_candidate(candidate(
            tests_passed=False, guard_added=False))
        self.assertEqual(item["status"], "rejected_buffer")
        self.assertIn("tests_not_passed", item["reasons"])
        self.assertIn("permanent_guard_missing", item["reasons"])

    def test_skill_gain_is_draft_never_silent_adoption(self):
        item = si.evaluate_candidate(candidate(kind="skill"))
        self.assertEqual(item["status"], "draft_for_human_review")

    def test_paid_high_risk_and_unknown_fail_closed(self):
        for overrides in (
                {"paid": True},
                {"risk": "high"},
                {"domain": "unknown"},
                {"kind": "unknown"},
                {"reversible": False},
                {"evidence_count": 1},
                {"heldout_cases": 2},
                {"edit_count": 5}):
            item = si.evaluate_candidate(candidate(**overrides))
            self.assertEqual(item["status"], "rejected_buffer",
                             overrides)

    def test_only_one_candidate_adopted_per_day(self):
        plan = si.plan_self_improvement(candidates=[
            candidate(title="أول", candidate_score=0.80),
            candidate(title="ثانٍ", candidate_score=0.90),
            candidate(title="ثالث", candidate_score=0.85),
        ])
        self.assertEqual(plan["adopted_count"], 1)
        self.assertEqual(plan["adopted"][0]["title"], "ثانٍ")
        self.assertEqual(plan["draft_count"], 2)

    def test_known_and_duplicate_candidates_not_reopened(self):
        item = candidate()
        plan = si.plan_self_improvement(
            candidates=[item, dict(item)],
            known_fingerprints=[si.fingerprint(item)])
        self.assertEqual(plan["candidate_count"], 0)
        self.assertEqual(plan["duplicates"], 1)
        self.assertEqual(plan["already_known"], 1)

    def test_no_candidate_means_no_forced_change(self):
        plan = si.plan_self_improvement()
        self.assertEqual(plan["adopted_count"], 0)
        self.assertIn("بلا تغيير مفروض", plan["detail_ar"])
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])


    def test_publish_lateness_names_late_and_missed(self):
        # حاجز دائم: تأخر 24 ديسمبر (83 دقيقة) وفوات 09:00
        # يجب أن يُسمّيا بنيويًا لا يمرّا بلا سبب موثق.
        result = si.publish_lateness([
            {"slot": "morning", "planned": "09:00",
             "actual": None},
            {"slot": "top_shorts", "planned": "15:00",
             "actual": "16:23"},
            {"slot": "evening", "planned": "20:30",
             "actual": "20:30"},
        ])
        self.assertEqual(
            [row["status"] for row in result["slots"]],
            ["missed", "late", "on_time"])
        self.assertEqual(result["slots"][1]["delay_minutes"], 83)
        self.assertEqual(result["on_time_rate"], round(1 / 3, 4))

    def test_publish_lateness_heldout_and_fail_closed(self):
        result = si.publish_lateness([
            {"slot": "early", "planned": "09:00",
             "actual": "08:50"},
            {"slot": "edge", "planned": "09:00",
             "actual": "09:15"},
            {"slot": "bad", "planned": "25:99",
             "actual": "09:00"},
            {"slot": "bad_actual", "planned": "09:00",
             "actual": "soon"},
        ])
        self.assertEqual(
            [row["status"] for row in result["slots"]],
            ["on_time", "on_time", "unknown", "unknown"])
        self.assertEqual(result["measured"], 2)
        empty = si.publish_lateness()
        self.assertIsNone(empty["on_time_rate"])
        self.assertEqual(empty["measured"], 0)
        plan = si.plan_self_improvement(publish_slots=[
            {"slot": "evening", "planned": "20:30",
             "actual": "21:00"}])
        self.assertEqual(
            plan["publish_timing"]["counts"]["late"], 1)

    def test_publish_lateness_records_miss_reason(self):
        # حاجز دائم: فواتا 25 ديسمبر (كابتشا/دخول) بسببين
        # معروفين يجب أن يُحفظ السبب بنيويًا، وبلا سبب يُعدّ.
        result = si.publish_lateness([
            {"slot": "tiktok", "planned": "09:00",
             "actual": None, "reason": "captcha"},
            {"slot": "novel", "planned": "21:00",
             "actual": None},
            {"slot": "evening", "planned": "20:30",
             "actual": "21:30", "reason": "render slow"},
            {"slot": "morning", "planned": "09:00",
             "actual": "09:00"},
        ])
        self.assertEqual(result["slots"][0]["reason"], "captcha")
        self.assertIsNone(result["slots"][1]["reason"])
        self.assertEqual(
            result["slots"][2]["reason"], "render slow")
        self.assertEqual(result["reason_missing"], 1)
        # حاجز دائم: جاهزية 26 ديسمبر سجّلت not_ready قبل
        # المواعيد ثم نُشرت، فلا تُحسب فائتة ولا مكررة.
        merged = si.publish_lateness([
            {"slot": "fb 20:30 story", "planned": "20:30",
             "actual": None, "status": "not_ready",
             "minutes_until": 44, "reason": "pack missing"},
            {"slot": "fb 20:30 story", "planned": "20:30",
             "actual": "21:16", "reason": "published late"},
            {"slot": "yt 21:00 story", "planned": "21:00",
             "actual": None, "status": "not_ready",
             "minutes_until": 74, "reason": "session"},
            {"slot": "yt 21:01 story", "planned": "21:01",
             "actual": "21:06"},
            {"slot": "tt 22:30 long", "planned": "22:30",
             "actual": None, "status": "not_ready",
             "minutes_until": 43, "reason": "uncovered"},
        ])
        self.assertEqual(
            [row["status"] for row in merged["slots"]],
            ["late", "on_time", "unresolved"])
        self.assertEqual(merged["measured"], 2)
        self.assertEqual(merged["counts"]["missed"], 0)
        self.assertEqual(merged["on_time_rate"], 0.5)
        # تخطٍّ مقرر (تيك توك 27 ديسمبر 09:00) لا فوات.
        skipped = si.publish_lateness([
            {"slot": "tt 09:00 story", "planned": "09:00",
             "actual": None, "status": "skipped_deferred",
             "reason": "no eligible short; 20:00 picks it"},
        ])
        self.assertEqual(skipped["slots"][0]["status"],
                         "skipped")
        self.assertEqual(skipped["measured"], 0)
        self.assertEqual(skipped["reason_missing"], 0)
        # حاجز دائم: صف ready_correction قبل موعد تيك توك
        # 27 ديسمبر 20:00 لا يخترع فواتًا، ونصه ليس سببًا؛
        # فوات صريح بعده يبقى فائتًا بسببه هو.
        corrected = si.publish_lateness([
            {"slot": "tt 20:00 story", "planned": "20:00",
             "actual": None, "status": "not_ready",
             "minutes_until": 105, "reason": "pack missing"},
            {"slot": "tt 20:00 story", "planned": "20:00",
             "actual": None, "status": "ready_correction",
             "minutes_until": 47,
             "reason": "correction: prior row void"},
            {"slot": "fb 20:30 story", "planned": "20:30",
             "actual": None, "status": "ready",
             "minutes_until": 60, "reason": "ready ok"},
            {"slot": "fb 20:30 story", "planned": "20:30",
             "actual": None,
             "status": "not_published_approval_timeout",
             "minutes_until": -94, "reason": "card timed out"},
        ])
        self.assertEqual(
            [row["status"] for row in corrected["slots"]],
            ["unresolved", "missed"])
        self.assertEqual(corrected["slots"][0]["reason"],
                         "pack missing")
        self.assertEqual(corrected["slots"][1]["reason"],
                         "card timed out")
        self.assertEqual(corrected["measured"], 1)
        # حاجز دائم: 28 ديسمبر 2026 صف scheduled قبل موعد
        # فيسبوك 20:30 وصف corrected_guard_ok قبل يوتيوب
        # حُسبا فائتين مخترعين؛ scheduled وحده unresolved
        # حتى actual، والتصحيح بصيغة corrected_* لا يكسر
        # ما قبل الموعد ولا يُختار سببًا، وفوات صريح بعده
        # يبقى فائتًا بسببه.
        scheduled = si.publish_lateness([
            {"slot": "fb 20:30 story", "planned": "20:30",
             "actual": None, "status": "scheduled",
             "minutes_until": 43,
             "reason": "scheduled post created"},
            {"slot": "yt 21:01 story", "planned": "21:01",
             "actual": None, "status": "not_ready",
             "minutes_until": 43, "reason": "session unproven"},
            {"slot": "yt 21:01 story", "planned": "21:01",
             "actual": None, "status": "corrected_guard_ok",
             "minutes_until": 41,
             "reason": "correction: recording exists"},
            {"slot": "fb 09:00 story", "planned": "09:00",
             "actual": None, "status": "corrected_guard_ok",
             "minutes_until": 60, "reason": "correction: ok"},
            {"slot": "fb 09:00 story", "planned": "09:00",
             "actual": None,
             "status": "approval_card_timed_out",
             "minutes_until": -7, "reason": "card timed out"},
            {"slot": "fb 15:00 story", "planned": "15:00",
             "actual": None, "status": "scheduled",
             "minutes_until": 43, "reason": "scheduled"},
            {"slot": "fb 15:00 story", "planned": "15:00",
             "actual": "15:00", "status": "published",
             "minutes_until": -1, "reason": "published"},
        ])
        self.assertEqual(
            [row["status"] for row in scheduled["slots"]],
            ["unresolved", "unresolved", "missed",
             "on_time"])
        self.assertEqual(scheduled["slots"][1]["reason"],
                         "session unproven")
        self.assertEqual(scheduled["slots"][2]["reason"],
                         "card timed out")
        self.assertEqual(scheduled["measured"], 2)

    def test_secret_shaped_title_is_redacted(self):
        item = si.evaluate_candidate(candidate(
            title="token=abc123 تحسين"))
        self.assertNotIn("abc123", item["title"])
        self.assertIn("[REDACTED]", item["title"])

    def test_rejected_methods_and_schedule_policy(self):
        for method in si.REJECTED:
            self.assertFalse(si.reject_banned(method)["allowed"])
        self.assertFalse(si.reject_banned("whatever")["allowed"])
        self.assertTrue(
            si.reject_banned("heldout_strict_gain_gate")["allowed"])
        policy = si.schedule_policy()
        self.assertEqual(policy["cadence"], "daily")
        self.assertEqual(policy["run_time_cairo"], "06:30")
        self.assertEqual(policy["max_adopted_per_day"], 1)
        self.assertFalse(policy["auto_push"])
        self.assertTrue(policy["no_forced_change"])


class TestAuditFixes20261229(unittest.TestCase):
    """عيوب تدقيق 29 ديسمبر 2026 — حاجز دائم لكل عيب."""

    def test_paid_ambiguous_values_fail_closed(self):
        # paid="yes" كان يمر لأن الفحص `is True` فقط.
        for paid in ("yes", True, 1, "false", None):
            item = si.evaluate_candidate(candidate(paid=paid))
            self.assertEqual(item["status"], "rejected_buffer",
                             paid)
            self.assertIn("paid_requires_amount_approval",
                          item["reasons"], paid)
        for overrides in ({}, {"paid": False}):
            item = si.evaluate_candidate(candidate(**overrides))
            self.assertEqual(item["status"], "adopt_locally",
                             overrides)

    def test_lateness_wraps_midnight(self):
        result = si.publish_lateness([
            {"slot": "late_night", "planned": "23:50",
             "actual": "00:10", "reason": "card late"},
            {"slot": "early", "planned": "00:10",
             "actual": "23:50"},
            {"slot": "same_day_late", "planned": "09:00",
             "actual": "21:00", "reason": "slow"},
        ])
        self.assertEqual(
            [row["status"] for row in result["slots"]],
            ["late", "on_time", "late"])
        self.assertEqual(result["slots"][0]["delay_minutes"], 20)
        self.assertEqual(result["slots"][1]["delay_minutes"], -20)

    def test_row_without_planned_does_not_merge_or_vanish(self):
        result = si.publish_lateness([
            {"slot": "fb story", "planned": "20:30",
             "actual": "20:30"},
            {"slot": "fb story", "actual": None,
             "reason": "no planned recorded"},
            {"slot": "fb story", "planned": "20:30",
             "actual": None, "status": "scheduled",
             "minutes_until": 43, "reason": "scheduled"},
        ])
        # الصف بلا planned يظهر unknown بنفسه، والمخطط
        # يندمج مع الفعلي في الموعد — لا اختفاء ولا تكرار.
        self.assertEqual(
            [row["status"] for row in result["slots"]],
            ["on_time", "unknown"])
        self.assertEqual(result["counts"]["unknown"], 1)
        self.assertEqual(result["measured"], 1)

    def test_scheduled_past_its_date_becomes_missed(self):
        # حاجز دائم 30 ديسمبر 2026: أُزيل حكم missed
        # القديم لأن ملف 29 ديسمبر (جاهزية بلا actual)
        # حسب 6 فائتة والواقع 4 منشورة و1 متأخرة و1
        # فائتة؛ التجهيز الأخير بلا actual نتيجة غير
        # مسجلة، والفشل المعروف الأخير وحده missed.
        rows = [
            {"slot": "fb story", "planned": "20:30",
             "actual": None, "status": "scheduled",
             "minutes_until": 43,
             "checked_at": "2026-12-28 19:47:00",
             "reason": "scheduled post created"},
        ]
        past = si.publish_lateness(rows, now="2026-12-29")
        self.assertEqual(past["slots"][0]["status"],
                         "unresolved")
        self.assertEqual(past["measured"], 0)
        for status, expected in (
                ("ready", "unresolved"),
                ("guard_ok_session_unavailable",
                 "unresolved"),
                # 1 يناير 2027: not_created قبل الموعد
                # (minutes_until=43) حالة وسيطة unresolved
                # لا فائت؛ أُزيل توقع missed القديم لأن
                # بهلول وعم سيد نُشرا متأخرين بعد صفّين
                # كهذا.
                ("not_created_approval_card_timed_out",
                 "unresolved"),
                ("long_uncovered", "missed")):
            held = si.publish_lateness(
                [dict(rows[0], status=status)],
                now="2026-12-29")
            self.assertEqual(held["slots"][0]["status"],
                             expected, status)
        same_day = si.publish_lateness(rows, now="2026-12-28")
        self.assertEqual(same_day["slots"][0]["status"],
                         "unresolved")
        # بلا تاريخ صف لا حكم مخترع مهما تأخر now.
        undated = si.publish_lateness(
            [dict(rows[0], checked_at=None)], now="2027-01-05")
        self.assertEqual(undated["slots"][0]["status"],
                         "unresolved")
        # حاجز دائم 31 ديسمبر 2026: صفوف النشر الفعلية
        # كتبت reason="scheduled_ready" بلا status فحُسب
        # منشوران مجدولان منشوران فائتين، وlate_check بلا
        # حاجب (يوتيوب نُشر فعلًا) حُسب فائتًا لفوات
        # تاريخه؛ التجهيز بالسبب الصريح وlate_check بلا
        # حاجب unresolved، وبحاجب يبقى missed.
        for row, expected in (
                ({"slot": "fb am", "planned": "09:00",
                  "actual": None, "reason": "scheduled_ready",
                  "checked_at": "2026-12-30 08:26:00"},
                 "unresolved"),
                ({"slot": "yt", "planned": "21:01",
                  "actual": None, "status": "late_check",
                  "blockers": [], "minutes_until": 40,
                  "checked_at": "2026-12-30 20:20:03",
                  "reason": "فحص متأخر"}, "unresolved"),
                ({"slot": "yt blocked", "planned": "21:01",
                  "actual": None, "status": "late_check",
                  "blockers": ["pack_incomplete"],
                  "checked_at": "2026-12-30 20:20:03",
                  "reason": "حزمة ناقصة"}, "missed")):
            held = si.publish_lateness([row], now="2026-12-31")
            self.assertEqual(held["slots"][0]["status"],
                             expected, row["slot"])
        # حاجز دائم 1 يناير 2027: not_created قبل الموعد
        # unresolved، وعند الموعد/بعده missed (4 حالات).
        for row, expected in (
                ({"slot": "fb eve", "planned": "20:30",
                  "actual": None,
                  "status":
                      "not_created_approval_card_pending",
                  "minutes_until": 132,
                  "checked_at": "2026-12-31 18:17:00",
                  "reason": "card pending"}, "unresolved"),
                ({"slot": "fb top", "planned": "15:00",
                  "actual": None,
                  "status":
                      "not_created_approval_card_timed_out",
                  "minutes_until": -4,
                  "checked_at": "2026-12-30 15:04:00",
                  "reason": "card timed out"}, "missed"),
                ({"slot": "fb am late", "planned": "09:00",
                  "actual": None,
                  "status":
                      "not_created_approval_card_timed_out",
                  "checked_at": "2026-12-31 09:49:00",
                  "reason": "checked after"}, "missed"),
                ({"slot": "fb am early", "planned": "09:00",
                  "actual": None,
                  "status":
                      "not_created_approval_card_timed_out",
                  "checked_at": "2026-12-31 08:28:00",
                  "reason": "checked before"}, "unresolved")):
            held = si.publish_lateness([row], now="2027-01-01")
            self.assertEqual(held["slots"][0]["status"],
                             expected, row["slot"])

    def test_candidate_cap_applies_after_dedupe_and_known(self):
        known_item = candidate(title="معروف")
        plan = si.plan_self_improvement(
            candidates=[
                known_item, dict(known_item),
                candidate(title="جديد أول"),
                candidate(title="جديد ثانٍ"),
                candidate(title="جديد ثالث"),
                candidate(title="جديد رابع"),
            ],
            known_fingerprints=[si.fingerprint(known_item)])
        # المكرر/المعروف لا يحجزان مكانًا: ثلاثة جدد
        # يُقيَّمون والرابع فوق السقف.
        self.assertEqual(plan["candidate_count"], 3)
        self.assertEqual(plan["duplicates"], 1)
        self.assertEqual(plan["already_known"], 1)
        titles = {item["title"] for item in
                  plan["adopted"] + plan["drafts"]}
        self.assertEqual(
            titles, {"جديد أول", "جديد ثانٍ", "جديد ثالث"})

    def test_plan_derives_reliability_from_measured_slots(self):
        plan = si.plan_self_improvement(publish_slots=[
            {"slot": "morning", "planned": "09:00",
             "actual": "09:00"},
            {"slot": "evening", "planned": "20:30",
             "actual": "21:30", "reason": "card"},
        ])
        self.assertEqual(plan["focus"]["domain"], "reliability")
        self.assertEqual(plan["focus"]["score"], 0.5)
        self.assertEqual(plan["focus"]["sample"], 2)
        # بلا صفوف مقاسة يبقى «القياس أولًا» بلا رقم مخترع.
        empty = si.plan_self_improvement()
        self.assertEqual(empty["focus"]["domain"],
                         "measure_first")


if __name__ == "__main__":
    unittest.main()
