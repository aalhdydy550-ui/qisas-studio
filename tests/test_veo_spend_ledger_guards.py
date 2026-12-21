#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيبين مؤجلين (2026-12-20 بندا 1-2، أُصلحا 2026-12-21):

1. إنفاق Veo اليومي لا يتراكم: بوابة السقف في lib/daily.py
   تقرأ veo.spent_today_units ولا أحد يكتبه، فكل تشغيل يبدأ
   من صفر. الآن record_veo_spend يراكمه بتاريخ القاهرة تحت
   قفل وكتابة ذرية، والبوابة تقرأه بتاريخه.
2. قيود دفتر سالبة تمحو الإنفاق وتعيد فتح السقوف: تُرفض
   عند الكتابة وتُتخطى/تُرفض عند القراءة والجمع.
"""
import datetime
import json
import os
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import ab, balance, cost_ledger, daily, job_registry
from lib import usage_caps
from lib import format_decisions as fd

NOW = datetime.datetime(2026, 12, 21, 10, 0,
                        tzinfo=datetime.timezone.utc)
# 10:00 UTC = 12:00 القاهرة في الشتاء (+02:00) — اليوم نفسه.
TODAY = "2026-12-21"


def _config(td, text='veo:\n  balance_units: 680\n'
                     '  renews: "2026-12-13"\n'):
    path = os.path.join(td, "config.yaml")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class TestVeoSpendAccumulates(unittest.TestCase):
    def test_spend_accumulates_same_day_and_stamps_date(self):
        with tempfile.TemporaryDirectory() as td:
            path = _config(td)
            self.assertEqual(
                balance.record_veo_spend(path, 50, now=NOW), 630)
            self.assertEqual(
                balance.record_veo_spend(path, 30, now=NOW), 600)
            text = _read(path)
            self.assertIn("spent_today_units: 80", text)
            self.assertIn('spent_today_date: "%s"' % TODAY, text)
            self.assertIn("balance_units: 600", text)

    def test_accumulated_spend_blocks_gate(self):
        # إعادة إنتاج العيب: إنفاقان 50+50 ثم بوابة ثالثة —
        # قبل الإصلاح spent=0 دائمًا فتمرّ، الآن تُحجب.
        with tempfile.TemporaryDirectory() as td:
            path = _config(td)
            balance.record_veo_spend(path, 50, now=NOW)
            veo_cfg = {"spent_today_units": 50,
                       "spent_today_date": TODAY}
            spent = balance.spent_today_units(veo_cfg, now=NOW)
            self.assertEqual(spent, 50)
            with self.assertRaises(fd.FormatDecisionError):
                fd.veo_lite_gate(50, spent_today=spent)

    def test_new_day_resets_accumulation(self):
        with tempfile.TemporaryDirectory() as td:
            path = _config(
                td, 'veo:\n  balance_units: 680\n'
                    '  spent_today_units: 50\n'
                    '  spent_today_date: "2026-12-20"\n')
            balance.record_veo_spend(path, 10, now=NOW)
            text = _read(path)
            self.assertIn("spent_today_units: 10", text)
            self.assertIn('spent_today_date: "%s"' % TODAY, text)
            self.assertEqual(balance.spent_today_units(
                {"spent_today_units": 50,
                 "spent_today_date": "2026-12-20"}, now=NOW), 0)

    def test_spent_without_date_counts_today_fail_closed(self):
        self.assertEqual(balance.spent_today_units(
            {"spent_today_units": 40}, now=NOW), 40)
        with tempfile.TemporaryDirectory() as td:
            path = _config(
                td, "veo:\n  balance_units: 680\n"
                    "  spent_today_units: 40\n")
            balance.record_veo_spend(path, 10, now=NOW)
            self.assertIn("spent_today_units: 50", _read(path))

    def test_no_balance_still_accumulates(self):
        with tempfile.TemporaryDirectory() as td:
            path = _config(td, 'veo:\n  renews: "2026-12-13"\n')
            self.assertIsNone(
                balance.record_veo_spend(path, 50, now=NOW))
            self.assertIn("spent_today_units: 50", _read(path))
            balance.record_veo_spend(path, 50, now=NOW)
            self.assertIn("spent_today_units: 100", _read(path))

    def test_no_veo_section_still_accumulates(self):
        with tempfile.TemporaryDirectory() as td:
            path = _config(td, "# إعداد بلا قسم veo\n")
            self.assertIsNone(
                balance.record_veo_spend(path, 20, now=NOW))
            self.assertIn("spent_today_units: 20", _read(path))

    def test_invalid_units_rejected_without_write(self):
        with tempfile.TemporaryDirectory() as td:
            path = _config(td)
            before = _read(path)
            for bad in (0, -5, True, float("nan"), float("inf"),
                        "abc", None, 10.5):
                with self.assertRaises(ValueError):
                    balance.record_veo_spend(path, bad, now=NOW)
            self.assertEqual(_read(path), before)

    def test_invalid_stored_spent_rejected_not_reset(self):
        for stored in ("-50", "true", ".nan", ".inf", "abc"):
            with tempfile.TemporaryDirectory() as td:
                path = _config(
                    td, "veo:\n  balance_units: 680\n"
                        "  spent_today_units: %s\n"
                        '  spent_today_date: "%s"\n'
                        % (stored, TODAY))
                before = _read(path)
                with self.assertRaises(ValueError):
                    balance.record_veo_spend(path, 10, now=NOW)
                # لا تصفير/كتابة فوق القيمة الفاسدة.
                self.assertEqual(_read(path), before)
        for bad in (-1, True, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                balance.spent_today_units(
                    {"spent_today_units": bad,
                     "spent_today_date": TODAY}, now=NOW)

    def test_concurrent_spends_all_accumulate(self):
        with tempfile.TemporaryDirectory() as td:
            path = _config(td)
            errors = []

            def spend():
                try:
                    balance.record_veo_spend(path, 10, now=NOW)
                except Exception as exc:  # noqa: BLE001
                    errors.append(exc)

            threads = [threading.Thread(target=spend)
                       for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(errors, [])
            text = _read(path)
            self.assertIn("spent_today_units: 80", text)
            self.assertIn("balance_units: 600", text)


class TestDailyGateUsesAccumulation(unittest.TestCase):
    def _plan(self, td, total_units=50):
        return {
            "slot": "morning",
            "story": {"number": 999, "title": "اختبار",
                      "note": "", "parts": 1},
            "path": "veo", "path_reason": "اختبار",
            "video": os.path.join(td, "v.mp4"),
            "video_ready": False, "ready": True,
            "slug": "test", "project": None, "reason": "",
            "title": "اختبار", "caption": "كابشن",
            "question": "", "first_comment": "تعليق",
            "scene_plan": {"total_units": total_units,
                           "slug": "test", "scenes": []},
        }

    def _run(self, td, cfg, spent):
        return daily.execute_daily(
            cfg, self._plan(td),
            produce_fn=lambda *a: 0,
            check_fn=lambda v: {"passed": True},
            thumbnail_fn=lambda *a: "t.jpg",
            publish_fn=lambda *a: 0,
            runs_dir=td, auto_approve=True,
            record_spend_fn=lambda u: spent.append(u) or 0,
            idempotency_store=False)

    def test_second_run_same_day_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = {}
            spent = []
            rc, result = self._run(td, cfg, spent)
            self.assertTrue(
                result["steps"]["paid_gate"]["approved"])
            self.assertEqual(spent, [50])
            # cfg الذاكرة راكم الإنفاق — التشغيل الثاني
            # في العملية نفسها يُحجب قبل أي خصم جديد.
            self.assertEqual(
                cfg["veo"]["spent_today_units"], 50)
            rc, result = self._run(td, cfg, spent)
            self.assertEqual(rc, 1)
            self.assertFalse(
                result["steps"]["paid_gate"]["approved"])
            self.assertEqual(spent, [50])

    def test_yesterday_spent_does_not_block_today(self):
        with tempfile.TemporaryDirectory() as td:
            cairo_today = datetime.date.fromisoformat(
                balance.now_iso_cairo()[:10])
            yesterday = (cairo_today
                         - datetime.timedelta(days=1)).isoformat()
            cfg = {"veo": {"spent_today_units": 50,
                           "spent_today_date": yesterday}}
            spent = []
            rc, result = self._run(td, cfg, spent)
            self.assertTrue(
                result["steps"]["paid_gate"]["approved"])
            self.assertEqual(spent, [50])

    def test_negative_stored_spent_blocks_gate(self):
        with tempfile.TemporaryDirectory() as td:
            today = balance.now_iso_cairo()[:10]
            cfg = {"veo": {"spent_today_units": -1000,
                           "spent_today_date": today}}
            spent = []
            rc, result = self._run(td, cfg, spent)
            self.assertEqual(rc, 1)
            self.assertFalse(
                result["steps"]["paid_gate"]["approved"])
            self.assertEqual(spent, [])


class TestNegativeLedgerEntries(unittest.TestCase):
    def _write_ledger(self, td, rows):
        os.makedirs(os.path.join(td, "runs"), exist_ok=True)
        path = cost_ledger.ledger_path(td)
        with open(path, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return path

    def test_history_skips_negative_entries(self):
        with tempfile.TemporaryDirectory() as td:
            self._write_ledger(td, [
                {"date": TODAY + " 10:00", "video": "أ",
                 "clips": 5, "units": 50},
                {"date": TODAY + " 11:00", "video": "مزروع",
                 "clips": -5, "units": -50},
                {"date": TODAY + " 12:00", "video": "مزروع٢",
                 "units": -1000},
                {"date": TODAY + " 13:00", "video": "مزروع٣",
                 "units": 10, "credits_used": -10},
                {"date": TODAY + " 14:00", "video": "مزروع٤",
                 "units": True},
                {"date": TODAY + " 15:00", "video": "ب",
                 "clips": 1, "units": 10},
            ])
            entries = cost_ledger.history(td)
            self.assertEqual([e["video"] for e in entries],
                             ["أ", "ب"])
            self.assertEqual(cost_ledger.totals(entries),
                             {"entries": 2, "units": 60,
                              "clips": 6})

    def test_totals_rejects_negative_explicit_entries(self):
        for entry in ({"units": -50}, {"units": 50, "clips": -5},
                      {"units": 10.5}):
            with self.assertRaises(ValueError):
                cost_ledger.totals([{"units": 50}, entry])
            with self.assertRaises(ValueError):
                cost_ledger.format_history(
                    [{"units": 50, "video": "أ"}, entry])

    def test_usage_caps_negative_entry_not_counted(self):
        with tempfile.TemporaryDirectory() as td:
            self._write_ledger(td, [
                {"date": TODAY + " 10:00", "video": "أ",
                 "units": 50, "usd": 2, "tokens": 100},
                {"date": TODAY + " 11:00", "video": "مزروع",
                 "units": -50, "usd": -2, "tokens": -100},
            ])
            usage_caps.reset_state()
            totals = usage_caps.current_totals(
                td, now=datetime.datetime(2026, 12, 21, 12, 0),
                refresh=True)
            self.assertEqual(totals["dailyUnits"], 50)
            self.assertEqual(totals["dailyUsd"], 2)
            self.assertEqual(totals["dailyTokens"], 100)
            self.assertEqual(totals["entries"], 1)

    def test_write_side_rejects_negative(self):
        with tempfile.TemporaryDirectory() as td:
            for bad in (0, -5, True, float("nan")):
                with self.assertRaises(ValueError):
                    cost_ledger.record(td, bad, "أ")
            with self.assertRaises(ValueError):
                cost_ledger.record(td, 10, "أ", clips=-1)
            with self.assertRaises(ValueError):
                cost_ledger.record_generation_cost(
                    td, "أ", credits_before=100, credits_cost=-10)
            with self.assertRaises(ValueError):
                cost_ledger.record_generation_cost(
                    td, "أ", credits_before=100, credits_after=50,
                    duration_seconds=-8)
            self.assertEqual(cost_ledger.history(td), [])

    def test_average_ignores_negative_entries(self):
        self.assertEqual(ab.average_units_per_clip([
            {"clips": 5, "units": 50},
            {"clips": 5, "units": -50},
            {"clips": -5, "units": 50},
            {"clips": True, "units": 10},
        ]), 10.0)

    def test_job_registry_rejects_negative_credits(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.record_generation(
                    td, "job-neg", credits_used=-50)
            self.assertIsNone(
                job_registry.get_generation(td, "job-neg"))
            record = job_registry.record_generation(
                td, "job-ok", credits_used=50)
            self.assertEqual(record["credits_used"], 50)
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.update_generation(
                    td, "job-ok", credits_used=-50)
            self.assertEqual(
                job_registry.get_generation(td, "job-ok")
                ["credits_used"], 50)
            for bad in (True, float("nan"), float("inf")):
                with self.assertRaises(
                        job_registry.JobRegistryError):
                    job_registry.record_generation(
                        td, "job-bad", credits_spent=bad)


if __name__ == "__main__":
    unittest.main()
