#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار NaN/Inf/bool — حدود/حوكمة/تغطية/مسارات/دفاتر/رصيد.

القاعدة: قيمة bool/NaN/Inf صريحة تُرفض بخطأ واضح يسمّي
الحقل وقيمته — لا تمرّ صامتًا (NaN لا يحقق أي مقارنة، وInf
حدًّا يلغي السقف، وTrue يُقرأ 1) ولا تُكتب في حالة JSON
(allow_nan=False). أسطر الدفتر التالفة تبقى تُتخطى كما هو
موثق، وcoverage ترجع FAIL واضحًا بدل تخطٍّ/نجاح صامت.
"""
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import balance  # noqa: E402
from lib import cost_ledger  # noqa: E402
from lib import coverage  # noqa: E402
from lib import credit_ledger as cl  # noqa: E402
from lib import governance as gov  # noqa: E402
from lib import usage_caps as uc  # noqa: E402
from lib.paths import check_size  # noqa: E402

BAD = (True, False, math.nan, math.inf, -math.inf)
BAD_POSITIVE = (True, math.nan, math.inf)


class TestPathsCheckSize(unittest.TestCase):
    def test_bad_dimensions_rejected(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    check_size(bad, 720)
                with self.assertRaises(ValueError):
                    check_size(1280, bad)

    def test_valid_still_passes(self):
        self.assertEqual(check_size(1280, 720), (1280, 720))


class TestCoverageBadTiming(unittest.TestCase):
    def _manifest(self, scenes, narration=10.0):
        return {"scenes": [{"start": s, "end": e, "text": "ع"}
                           for s, e in scenes],
                "narration": {"duration_seconds": narration}}

    def test_scene_bad_timing_fails_not_skips(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                man = self._manifest([(0.0, 5.0), (5.0, bad)])
                ok, detail, skipped = \
                    coverage.check_scene_coverage(man)
                self.assertFalse(ok)
                self.assertFalse(skipped)
                self.assertIn("scenes[1].end", detail)

    def test_narration_bad_fails_not_passes(self):
        for bad in BAD_POSITIVE + ("nan", "inf"):
            with self.subTest(bad=bad):
                man = self._manifest([(0.0, 10.0)], narration=bad)
                ok, detail, skipped = \
                    coverage.check_scene_coverage(man)
                self.assertFalse(ok)
                self.assertFalse(skipped)
                self.assertIn("duration_seconds", detail)

    def test_word_and_silence_bad_fail(self):
        man = self._manifest([(0.0, 5.0), (5.0, 10.0)])
        man["phrases"] = [{"words": [{"start": 0.0,
                                      "end": math.nan}]}]
        ok, detail, skipped = coverage.check_scene_boundaries(
            man, [(4.8, 5.2, 0.4)])
        self.assertFalse(ok)
        self.assertFalse(skipped)
        self.assertIn("words[0].end", detail)
        ok, detail, skipped = coverage.check_scene_boundaries(
            self._manifest([(0.0, 5.0), (5.0, 10.0)]),
            [(True, 5.2, 0.4)])
        self.assertFalse(ok)
        self.assertIn("silences[0].start", detail)
        ok, _detail, skipped = coverage.check_phrase_audio(
            self._manifest([(0.0, 5.0)]), [(0.0, math.inf, 1.0)])
        self.assertFalse(ok)
        self.assertFalse(skipped)

    def test_valid_still_passes(self):
        ok, _d, skipped = coverage.check_scene_coverage(
            self._manifest([(0.0, 5.0), (5.0, 10.0)]))
        self.assertTrue(ok)
        self.assertFalse(skipped)


class TestUsageCapsBadNumbers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = self.dir.name
        uc.reset_state()

    def tearDown(self):
        uc.reset_state()
        self.dir.cleanup()

    def test_config_bad_cap_raises(self):
        path = os.path.join(self.root, "usage-caps.json")
        for literal in ('{"dailyUsd": true}',
                        '{"dailyUsd": NaN}',
                        '{"dailyUsd": Infinity}',
                        '{"dailyUsd": "nan"}'):
            with self.subTest(literal=literal):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(literal)
                with self.assertRaises(ValueError):
                    uc.load_caps(config_path=path, env={})

    def test_env_bad_cap_raises_but_garbage_ignored(self):
        missing = os.path.join(self.root, "no.json")
        for bad in ("nan", "inf", "-inf", "1e999"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    uc.load_caps(
                        config_path=missing,
                        env={"QISAS_USAGE_CAP_DAILY_USD": bad})
        caps = uc.load_caps(
            config_path=missing,
            env={"QISAS_USAGE_CAP_DAILY_USD": "ليس رقمًا"})
        self.assertIsNone(caps["dailyUsd"])

    def test_check_bad_cap_or_total_raises(self):
        totals = {"dailyUsd": 1, "monthlyUsd": 1,
                  "dailyTokens": 0, "monthlyTokens": 0,
                  "dailyUnits": 0}
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    uc.check("unattended", studio_root=self.root,
                             caps={"dailyUsd": bad,
                                   "stops": "everything"},
                             totals=dict(totals))
                with self.assertRaises(ValueError):
                    uc.check("unattended", studio_root=self.root,
                             caps={"dailyUsd": 10,
                                   "stops": "everything"},
                             totals=dict(totals, dailyUsd=bad))

    def test_format_caps_bad_raises(self):
        with self.assertRaises(ValueError):
            uc.format_caps({"dailyUsd": math.inf})
        with self.assertRaises(ValueError):
            uc.format_caps({}, usage={"dailyUsd": math.nan})

    def test_ledger_bad_amount_line_not_counted(self):
        runs = os.path.join(self.root, "runs")
        os.makedirs(runs)
        # نفس مصدر تاريخ الكود (Africa/Cairo) لا تاريخ الجهاز:
        # بين 22:00 و24:00 UTC يختلف اليومان فيسقط الاختبار على CI.
        today = uc._cairo_now().date().isoformat()
        with open(os.path.join(runs, "cost-ledger.jsonl"), "w",
                  encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"date": today, "units": 5, "usd": 2}) + "\n")
            fh.write(json.dumps(
                {"date": today, "units": True, "usd": 100}) + "\n")
            fh.write('{"date": "%s", "units": 7, "usd": NaN}\n'
                     % today)
        totals = uc.current_totals(studio_root=self.root,
                                   refresh=True)
        self.assertEqual(totals["dailyUnits"], 5)
        self.assertEqual(totals["dailyUsd"], 2)
        self.assertEqual(totals["entries"], 1)


class TestGovernanceBadNumbers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "req.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_spend_report_bad_amount_cap_ts(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(gov.GovernanceError):
                    gov.spend_report(
                        [{"ts": 100, "amount": bad, "bot": "ب"}],
                        now=100)
                with self.assertRaises(gov.GovernanceError):
                    gov.spend_report(
                        [{"ts": 100, "amount": 5, "bot": "ب"}],
                        caps={"day": bad}, now=100)
                with self.assertRaises(gov.GovernanceError):
                    gov.spend_report(
                        [{"ts": bad, "amount": 5}], now=100)

    def test_audit_retention_skill_bad(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(gov.GovernanceError):
                    gov.audit_export([{"ts": bad, "actor": "a"}])
                with self.assertRaises(gov.GovernanceError):
                    gov.retention_plan(
                        [{"path": "x", "mtime": 0}],
                        max_age_days=bad, now=100)
                with self.assertRaises(gov.GovernanceError):
                    gov.skill_proposals([], min_repeats=bad)

    def test_access_requests_bad_now_ttl_id(self):
        store = gov.AccessRequests(self.path)
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(gov.GovernanceError):
                    store.request("bot", "ب", "publish", now=bad)
        req = store.request("bot", "ب", "publish", now=100)
        with self.assertRaises(gov.GovernanceError):
            store.decide(True, True, "أيمن", now=101)
        with self.assertRaises(gov.GovernanceError):
            store.decide(req["id"], True, "أيمن",
                         ttl_seconds=math.inf, now=101)
        with self.assertRaises(gov.GovernanceError):
            store.granted("bot", "ب", "publish", now=math.nan)
        # الطلب لم يُحسم بأي محاولة فاسدة.
        self.assertEqual(store.list()[0]["status"], "pending")

    def test_state_file_nan_rejected_and_save_allow_nan(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write('{"requests": [{"id": 1, "status": '
                     '"approved", "expires_at": NaN}]}')
        with self.assertRaises(gov.GovernanceError):
            gov.AccessRequests(self.path).list()
        store = gov.AccessRequests(
            os.path.join(self.dir.name, "ok.json"))
        with self.assertRaises(gov.GovernanceError):
            store._save({"requests": [{"id": 1,
                                       "expires_at": math.inf}]})
        self.assertFalse(os.path.isfile(store.path))

    def test_ai_label_bad_now(self):
        target = os.path.join(self.dir.name, "v.mp4")
        with open(target, "wb") as fh:
            fh.write(b"x")
        with self.assertRaises(gov.GovernanceError):
            gov.ai_label(target, "gen", now=math.nan)
        self.assertFalse(os.path.isfile(target + ".ai-label.json"))


class TestCreditLedgerBadNumbers(unittest.TestCase):
    T0 = 1_800_000_000.0

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "ledger.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_amount_plan_now_bad(self):
        led = cl.CreditLedger(self.path)
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(cl.CreditError):
                    led.spend(bad, self.T0)
                with self.assertRaises(cl.CreditError):
                    led.spend(1, self.T0, plan_remaining=bad)
                with self.assertRaises(cl.CreditError):
                    led.grant(bad)
                with self.assertRaises(cl.CreditError):
                    led.report(bad)
        with self.assertRaises(cl.CreditError):
            cl.CreditLedger(self.path, weekly_amount=math.inf)

    def test_state_file_nan_and_bool_rejected(self):
        for literal in ('{"balance": NaN}',
                        '{"balance": true}',
                        '{"grant_expires_at": Infinity}',
                        '{"history": [{"at": 1, "amount": NaN}]}'):
            with self.subTest(literal=literal):
                with open(self.path, "w", encoding="utf-8") as fh:
                    fh.write(literal)
                with self.assertRaises(cl.CreditError):
                    cl.CreditLedger(self.path)

    def test_save_allow_nan_keeps_original(self):
        led = cl.CreditLedger(self.path)
        led.grant(self.T0)
        with open(self.path, encoding="utf-8") as fh:
            before = fh.read()
        led.data["balance"] = math.nan
        with self.assertRaises(cl.CreditError):
            led._save()
        with open(self.path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), before)
        self.assertNotIn("NaN", before)


class TestCostLedgerBadNumbers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = self.dir.name

    def tearDown(self):
        self.dir.cleanup()

    def test_record_bad_units_clips(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    cost_ledger.record(self.root, bad, "فيديو")
                with self.assertRaises(ValueError):
                    cost_ledger.record(self.root, 5, "فيديو",
                                       clips=bad)
        self.assertEqual(cost_ledger.history(self.root), [])

    def test_totals_and_format_bad(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    cost_ledger.totals([{"units": bad}])
                with self.assertRaises(ValueError):
                    cost_ledger.format_history(
                        [{"units": 5, "clips": bad}])

    def test_history_skips_bad_lines(self):
        runs = os.path.join(self.root, "runs")
        os.makedirs(runs)
        with open(os.path.join(runs, "cost-ledger.jsonl"), "w",
                  encoding="utf-8") as fh:
            fh.write('{"units": 5, "clips": 1}\n')
            fh.write('{"units": true, "clips": 1}\n')
            fh.write('{"units": NaN}\n')
            fh.write('{"units": Infinity}\n')
        entries = cost_ledger.history(self.root)
        self.assertEqual(len(entries), 1)
        self.assertEqual(cost_ledger.totals(entries)["units"], 5)

    def test_budget_config_bad(self):
        path = os.path.join(self.root, "veo-budget.yaml")
        for text in ("daily_cap_credits: .inf\n",
                     "daily_cap_credits: true\n",
                     "warn_ratio: .nan\n",
                     "hard_stop_ratio: .inf\n",
                     "credit_usd_rate: .nan\n",
                     "prices:\n  veo-3.1-lite:\n"
                     "    per_clip: .nan\n"):
            with self.subTest(text=text):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
                with self.assertRaises(ValueError):
                    cost_ledger.load_budget_config(path)

    def test_estimate_and_convert_bad(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    cost_ledger.estimate_generation_cost(
                        "lite", bad)
                with self.assertRaises(ValueError):
                    cost_ledger.credits_to_usd(bad)
                with self.assertRaises(ValueError):
                    cost_ledger.credits_to_usd(10,
                                               usd_per_credit=bad)
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost(
                "lite", 8,
                price_table={"veo-3.1-lite":
                             {"per_clip": math.nan}})
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost(
                "omni", 8,
                price_table={"omni-flash":
                             {"per_second": True}})

    def test_record_generation_bad_writes_nothing(self):
        for kwargs in ({"credits_before": True},
                       {"credits_before": math.inf},
                       {"credits_before": 100,
                        "credits_after": math.nan},
                       {"credits_before": 100,
                        "credits_cost": True},
                       {"credits_before": 100,
                        "duration_seconds": math.inf},
                       {"credits_before": 100,
                        "duration_seconds": True}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    cost_ledger.record_generation_cost(
                        self.root, "فيديو", **kwargs)
        self.assertEqual(cost_ledger.history(self.root), [])
        entry = cost_ledger.record_generation_cost(
            self.root, "فيديو", 100, credits_after=90,
            duration_seconds=6)
        self.assertEqual(entry["credits_used"], 10)
        with open(cost_ledger.ledger_path(self.root),
                  encoding="utf-8") as fh:
            self.assertNotIn("NaN", fh.read())


class TestBalanceBadNumbers(unittest.TestCase):
    def test_check_budget_bad(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    balance.check_budget(10, warn_ratio=bad)
                with self.assertRaises(ValueError):
                    balance.check_budget(10, spent_today=bad)
                with self.assertRaises(ValueError):
                    balance.check_budget(bad)
                with self.assertRaises(ValueError):
                    balance.check_budget(10, daily_cap=bad)

    def test_forecast_and_stored_bad(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    balance.forecast(100, None, 10, 50,
                                     cap_units=bad)
                with self.assertRaises(ValueError):
                    balance.stored_balance(
                        {"balance_units": bad})
                with self.assertRaises(ValueError):
                    balance.is_balance_stale(
                        "2026-12-19T00:00:00+02:00",
                        stale_hours=bad)

    def test_save_veo_nan_string_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.yaml")
            for bad in ("nan", ".inf", "-Infinity", True,
                        math.nan, math.inf):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        balance.save_veo_value(
                            "balance_units", bad, path)
            self.assertTrue(balance.save_veo_value(
                "balance_units", 120, path))


if __name__ == "__main__":
    unittest.main()
