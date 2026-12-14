#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط مشاريع Flow (ميزانية كريدت + سجل توليد موحّد
+ job_id/استطلاع + عقد طلب موحّد) — جولة v0.1.68.

كل الكتابة في مجلدات مؤقتة — بلا مساس بشجرة الاستوديو
الحقيقية، وبلا أي شبكة. تشغيل الملف وحده:
  env -u PYTHONNOUSERSITE python3 -m unittest tests.test_credit_jobs_2026_12 -v
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import api_contract
from lib import balance
from lib import cost_ledger
from lib import failure_classify
from lib import job_registry
from lib import queue as queue_lib
from lib import retry_policy
from lib import run_record
from lib import usage_caps


class TestEstimateCost(unittest.TestCase):
    def test_flat_models(self):
        self.assertEqual(
            cost_ledger.estimate_generation_cost("lite", 8), 10)
        self.assertEqual(
            cost_ledger.estimate_generation_cost("veo-3.1-fast", 8),
            20)
        self.assertEqual(
            cost_ledger.estimate_generation_cost("quality", 8), 100)

    def test_omni_per_second(self):
        self.assertEqual(
            cost_ledger.estimate_generation_cost("omni", 8), 24)
        self.assertEqual(
            cost_ledger.estimate_generation_cost(
                "omni-flash", 8, quality="360p"), 8)
        self.assertEqual(
            cost_ledger.estimate_generation_cost("omni", 4), 12)

    def test_unknown_model_duration_quality_raise(self):
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost("nope", 8)
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost("lite", 5)
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost("lite", 12)
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost("lite", 0)
        with self.assertRaises(ValueError):
            cost_ledger.estimate_generation_cost(
                "lite", 8, quality="1080p")

    def test_custom_price_table(self):
        table = {"veo-3.1-lite": {"per_clip": 5},
                 "omni-flash": {"per_second": 2,
                                "per_second_360p": 1}}
        self.assertEqual(
            cost_ledger.estimate_generation_cost(
                "lite", 8, price_table=table), 5)
        self.assertEqual(
            cost_ledger.estimate_generation_cost(
                "omni", 8, price_table=table), 16)

    def test_budget_file_defaults(self):
        config = cost_ledger.load_budget_config()
        self.assertEqual(config["daily_cap_credits"], 50)
        self.assertEqual(config["per_task_cap_credits"], 20)
        self.assertEqual(config["warn_ratio"], 0.8)
        self.assertEqual(config["prices"]["veo-3.1-lite"]["per_clip"],
                         10)
        self.assertEqual(config["prices"]["omni-flash"]["per_second"],
                         3)
        self.assertEqual(config["cloud_usd_per_clip_8s"], 3.20)

    def test_budget_file_missing_means_defaults(self):
        with tempfile.TemporaryDirectory() as td:
            config = cost_ledger.load_budget_config(
                os.path.join(td, "no-such.yaml"))
            self.assertEqual(config["daily_cap_credits"], 50)
            self.assertEqual(config["per_task_cap_credits"], 20)

    def test_credits_to_usd(self):
        self.assertEqual(cost_ledger.credits_to_usd(100), 2.0)
        self.assertEqual(cost_ledger.credits_to_usd(10), 0.2)


class TestRecordGenerationCost(unittest.TestCase):
    def test_certain_from_before_after(self):
        with tempfile.TemporaryDirectory() as td:
            entry = cost_ledger.record_generation_cost(
                td, "فيديو أ", 680, credits_after=660,
                job_id="job-x", model="veo-3.1-lite")
            self.assertEqual(entry["credits_used"], 20)
            self.assertTrue(entry["credits_certain"])
            self.assertFalse(entry["credits_uncertain"])
            self.assertEqual(entry["units"], 20)
            self.assertEqual(cost_ledger.totals(
                cost_ledger.history(td))["units"], 20)

    def test_uncertain_when_no_discount_value(self):
        with tempfile.TemporaryDirectory() as td:
            entry = cost_ledger.record_generation_cost(
                td, "فيديو ب", 680)
            self.assertIsNone(entry["credits_used"])
            self.assertFalse(entry["credits_certain"])
            self.assertTrue(entry["credits_uncertain"])
            # لا صفر مضلل في المجاميع.
            self.assertEqual(cost_ledger.totals(
                cost_ledger.history(td))["units"], 0)

    def test_cost_only_is_certain(self):
        with tempfile.TemporaryDirectory() as td:
            entry = cost_ledger.record_generation_cost(
                td, "فيديو ج", 680, credits_cost=10)
            self.assertEqual(entry["credits_used"], 10)
            self.assertTrue(entry["credits_certain"])

    def test_inconsistent_after_raises(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                cost_ledger.record_generation_cost(
                    td, "فيديو د", 100, credits_after=120)

    def test_mirrors_into_flow_db(self):
        with tempfile.TemporaryDirectory() as td:
            runs_dir = os.path.join(td, "runs")
            os.makedirs(runs_dir)
            cost_ledger.record_generation_cost(
                td, "فيديو هـ", 680, credits_after=670,
                job_id="job-mirror-1", model="veo-3.1-lite")
            found = job_registry.get_generation(runs_dir,
                                                "job-mirror-1")
            self.assertIsNotNone(found)
            self.assertEqual(found["credits_used"], 10)
            self.assertEqual(found["credits_before"], 680)


class TestCheckBudget(unittest.TestCase):
    def test_defaults_allow_small_request(self):
        ok, message = balance.check_budget(10)
        self.assertTrue(ok)
        self.assertIn("ضمن الميزانية", message)

    def test_per_task_cap_rejects(self):
        ok, message = balance.check_budget(21)
        self.assertFalse(ok)
        self.assertIn("سقف المهمة", message)
        ok, _ = balance.check_budget(20)
        self.assertTrue(ok)

    def test_daily_cap_hard_stop(self):
        ok, message = balance.check_budget(10, spent_today=45)
        self.assertFalse(ok)
        self.assertIn("السقف اليومي", message)

    def test_warn_at_80_percent(self):
        ok, message = balance.check_budget(10, spent_today=30)
        self.assertTrue(ok)
        self.assertIn("تحذير", message)
        self.assertIn("80%", message)

    def test_balance_units_rejects(self):
        ok, message = balance.check_budget(
            10, spent_today=0, balance_units=5)
        self.assertFalse(ok)
        self.assertIn("الرصيد", message)

    def test_invalid_estimate_raises(self):
        with self.assertRaises(ValueError):
            balance.check_budget(0)
        with self.assertRaises(ValueError):
            balance.check_budget(-5)

    def test_budget_file_overrides(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "veo-budget.yaml")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("daily_cap_credits: 100\n"
                         "per_task_cap_credits: 30\n"
                         "warn_ratio: 0.5\n")
            ok, _ = balance.check_budget(25, budget_path=path)
            self.assertTrue(ok)
            ok, message = balance.check_budget(31, budget_path=path)
            self.assertFalse(ok)
            self.assertIn("سقف المهمة", message)

    def test_stored_and_live_balance(self):
        veo = {"balance_units": 680,
               "updated_at": "2026-12-01T10:00:00+02:00"}
        stored = balance.stored_balance(veo)
        self.assertEqual(stored["balance_units"], 680)
        self.assertEqual(stored["source"], "stored")
        live = balance.refresh_balance(veo, 660)
        self.assertEqual(live["balance_units"], 660)
        self.assertEqual(live["source"], "live")
        self.assertEqual(veo["balance_units"], 680)


class TestUsageCapsCredits(unittest.TestCase):
    def setUp(self):
        usage_caps.reset_state()

    def test_load_caps_daily_credits(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "usage-caps.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"dailyCredits": 50}, fh)
            caps = usage_caps.load_caps(config_path=path, env={})
            self.assertEqual(caps["dailyCredits"], 50)
        caps = usage_caps.load_caps(
            config_path="/no/such.json",
            env={"QISAS_USAGE_CAP_DAILY_CREDITS": "40"})
        self.assertEqual(caps["dailyCredits"], 40)

    def test_veo_budget_caps(self):
        caps = usage_caps.veo_budget_caps()
        self.assertEqual(caps["dailyCredits"], 50)
        self.assertEqual(caps["perTaskCredits"], 20)
        self.assertEqual(caps["warn_ratio"], 0.8)

    def test_check_blocks_on_daily_credit_cap(self):
        from datetime import datetime
        with tempfile.TemporaryDirectory() as td:
            ledger = os.path.join(td, "runs", "cost-ledger.jsonl")
            os.makedirs(os.path.dirname(ledger))
            with open(ledger, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(
                    {"date": "2026-12-01 10:00", "video": "أ",
                     "units": 50}, ensure_ascii=False) + "\n")
            caps = {"dailyUsd": None, "monthlyUsd": None,
                    "dailyTokens": None, "monthlyTokens": None,
                    "dailyCredits": 50, "stops": "unattended"}
            result = usage_caps.check(
                "unattended", studio_root=td, caps=caps,
                now=datetime(2026, 12, 1, 12, 0, 0))
            self.assertFalse(result["allowed"])
            self.assertEqual(result["blocked_by"], "dailyCredits")
            self.assertEqual(result["code"], "spend_cap")

    def test_format_caps_shows_credit_line(self):
        text = usage_caps.format_caps(
            {"dailyUsd": None, "monthlyUsd": None,
             "dailyTokens": None, "monthlyTokens": None,
             "dailyCredits": 50, "stops": "unattended"})
        self.assertIn("الحد اليومي بالكريدت: 50", text)


class TestFlowDbAndJobs(unittest.TestCase):
    def test_record_get_list_generation(self):
        with tempfile.TemporaryDirectory() as td:
            record = job_registry.record_generation(
                td, "job-1", prompt="مشهد فانوس", kind="video",
                aspect="9:16", duration_seconds=8,
                status="succeeded", credits_spent=20,
                file_path="/tmp/clip.mp4")
            self.assertEqual(record["job_id"], "job-1")
            self.assertEqual(record["status"], "succeeded")
            self.assertTrue(record["credits_certain"])
            found = job_registry.get_generation(td, "job-1")
            self.assertEqual(found["file_path"], "/tmp/clip.mp4")
            self.assertIsNone(job_registry.get_generation(td, "nope"))
            rows = job_registry.list_generations(td, kind="video")
            self.assertEqual(len(rows), 1)

    def test_invalid_kind_status_raise(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.record_generation(
                    td, "job-1", kind="audio")
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.record_generation(
                    td, "job-1", status="done")

    def test_media_and_accounts(self):
        with tempfile.TemporaryDirectory() as td:
            media = job_registry.record_media(
                td, "media-1", "job-1", "/tmp/frame.jpg",
                kind="image")
            self.assertEqual(media["media_id"], "media-1")
            self.assertEqual(
                job_registry.get_media(td, "media-1")["job_id"],
                "job-1")
            account = job_registry.record_account(
                td, "main", label="الحساب الوحيد",
                balance_units=680)
            self.assertEqual(account["balance_units"], 680)

    def test_start_job_returns_id_immediately(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "مشهد كهف", "duration_seconds": 8},
                runs_dir=td)
            self.assertTrue(job_id.startswith("job-"))
            record = job_registry.get_generation(td, job_id)
            self.assertEqual(record["status"], "queued")
            self.assertEqual(record["prompt"], "مشهد كهف")
            # اسم بديل للنوع يُطبَّع.
            job_id2 = job_registry.start_job(
                "text_to_video", {"prompt": "س", "duration_seconds": 4},
                runs_dir=td)
            self.assertEqual(
                job_registry.get_generation(td, job_id2)["kind"],
                "video")

    def test_start_job_validates(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.start_job(
                    "video", {"prompt": "   "}, runs_dir=td)
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.start_job(
                    "video", {"prompt": "س", "duration_seconds": 5},
                    runs_dir=td)
            with self.assertRaises(job_registry.JobRegistryError):
                job_registry.start_job(
                    "image", {"prompt": "س", "duration_seconds": 8},
                    runs_dir=td)

    def test_start_job_idempotent_resume(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td, job_id="job-fixed-1")
            job_registry.update_generation(
                td, "job-fixed-1", status="succeeded",
                file_path="/tmp/a.mp4")
            again = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td, job_id="job-fixed-1")
            self.assertEqual(again, "job-fixed-1")
            self.assertEqual(
                job_registry.get_generation(td, "job-fixed-1")
                ["status"], "succeeded")

    def test_check_job_terminal_returns_immediately(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            job_registry.update_generation(
                td, job_id, status="succeeded",
                file_path="/tmp/a.mp4", credits_spent=20)
            result = job_registry.check_job(job_id, runs_dir=td)
            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(result["file_path"], "/tmp/a.mp4")
            self.assertEqual(result["credits_spent"], 20)
            self.assertFalse(result["timed_out"])

    def test_check_job_wait_zero_times_out(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            result = job_registry.check_job(
                job_id, wait_seconds=0, runs_dir=td)
            self.assertEqual(result["status"], "queued")
            self.assertTrue(result["timed_out"])

    def test_check_job_reader_flips_to_done(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            calls = {"n": 0}

            def reader(jid):
                calls["n"] += 1
                if calls["n"] >= 2:
                    return {"status": "succeeded",
                            "file_path": "/tmp/b.mp4",
                            "credits_spent": 20}
                return {"status": "running"}

            result = job_registry.check_job(
                job_id, wait_seconds=45, runs_dir=td,
                status_reader=reader, sleep_fn=lambda s: None,
                poll_interval=0.05)
            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(result["file_path"], "/tmp/b.mp4")

    def test_check_job_missing_result_reloads_twice_then_fails(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            result = job_registry.check_job(
                job_id, wait_seconds=45, runs_dir=td,
                status_reader=lambda jid: None,
                sleep_fn=lambda s: None, poll_interval=0.05)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["reload_attempts"], 2)
            self.assertIn("إعادة تحميل", result["error"])

    def test_check_job_unknown_job_fails(self):
        with tempfile.TemporaryDirectory() as td:
            result = job_registry.check_job(
                "job-ghost", wait_seconds=0, runs_dir=td)
            self.assertEqual(result["status"], "failed")
            self.assertIn("غير موجودة", result["error"])

    def test_check_job_max_wait_deadline(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            # أرجع وقت البدء إلى الأمس (فوق مهلة الفيديو 10 دقائق).
            job_registry.update_generation(
                td, job_id, created_at="2026-11-30T09:00:00+02:00")
            result = job_registry.check_job(
                job_id, wait_seconds=0, runs_dir=td)
            self.assertEqual(result["status"], "failed")
            self.assertIn("المهلة القصوى", result["error"])

    def test_show_latest(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(job_registry.show_latest(runs_dir=td))
            first = job_registry.start_job(
                "video", {"prompt": "أ", "duration_seconds": 8},
                runs_dir=td)
            # show_latest يشترط ملفًا موجودًا فعلًا على القرص
            # (توحيد الحالة) — فالملفات حقيقية داخل td.
            video_path = os.path.join(td, "a.mp4")
            with open(video_path, "wb") as f:
                f.write(b"x")
            job_registry.update_generation(
                td, first, status="succeeded",
                file_path=video_path)
            second = job_registry.start_job(
                "image", {"prompt": "ب", "duration_seconds": None},
                runs_dir=td)
            image_path = os.path.join(td, "b.jpg")
            with open(image_path, "wb") as f:
                f.write(b"x")
            job_registry.update_generation(
                td, second, status="succeeded",
                file_path=image_path)
            latest = job_registry.show_latest(runs_dir=td)
            self.assertEqual(latest["job_id"], second)
            latest_video = job_registry.show_latest(
                "video", runs_dir=td)
            self.assertEqual(latest_video["job_id"], first)
            latest_image = job_registry.show_latest(
                "image", runs_dir=td)
            self.assertEqual(latest_image["job_id"], second)
            self.assertEqual(latest_image["file_path"], image_path)

    def test_empty_status_is_terminal(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            job_registry.update_generation(td, job_id,
                                          status="empty")
            result = job_registry.check_job(
                job_id, wait_seconds=0, runs_dir=td)
            self.assertEqual(result["status"], "empty")
            self.assertFalse(result["timed_out"])


class TestGenerationQueue(unittest.TestCase):
    def test_claim_one_at_a_time_fifo(self):
        with tempfile.TemporaryDirectory() as td:
            first = job_registry.start_job(
                "video", {"prompt": "أ", "duration_seconds": 8},
                runs_dir=td)
            second = job_registry.start_job(
                "video", {"prompt": "ب", "duration_seconds": 8},
                runs_dir=td)
            status = queue_lib.generation_queue_status(td)
            self.assertEqual(status, {"queued": 2, "running": 0,
                                      "max_concurrent": 1})
            claimed = queue_lib.claim_next_generation(td)
            self.assertEqual(claimed["job_id"], first)
            self.assertEqual(claimed["status"], "running")
            # طلب قيد التنفيذ يمنع ادعاء الثاني.
            self.assertIsNone(queue_lib.claim_next_generation(td))
            job_registry.update_generation(
                td, first, status="succeeded",
                file_path="/tmp/a.mp4")
            claimed2 = queue_lib.claim_next_generation(td)
            self.assertEqual(claimed2["job_id"], second)
            self.assertEqual(
                [j["job_id"]
                 for j in queue_lib.generation_queue(td)], [])

    def test_enqueue_generation(self):
        with tempfile.TemporaryDirectory() as td:
            job_id = job_registry.start_job(
                "video", {"prompt": "س", "duration_seconds": 8},
                runs_dir=td)
            job_registry.update_generation(td, job_id,
                                          status="failed")
            record = queue_lib.enqueue_generation(td, job_id)
            self.assertEqual(record["status"], "queued")
            with self.assertRaises(queue_lib.QueueError):
                queue_lib.enqueue_generation(td, "job-ghost")


class TestGenerationRetryAndClassify(unittest.TestCase):
    def test_delay_sequence(self):
        self.assertEqual(
            retry_policy.generation_delay_sequence(3), [10, 20, 40])
        self.assertEqual(
            retry_policy.generation_delay_sequence(0), [])

    def test_should_retry_only_transient(self):
        self.assertTrue(
            retry_policy.should_retry_generation("transient", 0))
        self.assertTrue(
            retry_policy.should_retry_generation("transient", 2))
        self.assertFalse(
            retry_policy.should_retry_generation("transient", 3))
        self.assertFalse(
            retry_policy.should_retry_generation("permanent", 0))
        self.assertFalse(
            retry_policy.should_retry_generation(
                "credits_exhausted", 0))

    def test_policy_object(self):
        policy = retry_policy.GenerationRetryPolicy(jitter=False)
        self.assertEqual(policy.delay_for(0), 10)
        self.assertEqual(policy.delay_for(1), 20)
        self.assertTrue(policy.should_retry("transient", 1))
        self.assertFalse(policy.should_retry("permanent", 1))

    def test_classify_credits_exhausted(self):
        result = failure_classify.classify_generation_failure(
            "Flow error: insufficient credits for this generation")
        self.assertEqual(result["class"], "credits_exhausted")
        self.assertFalse(result["retryable"])
        result = failure_classify.classify_generation_failure(
            "نفد الكريدت — لا رصيد متبقٍ")
        self.assertEqual(result["class"], "credits_exhausted")

    def test_classify_transient(self):
        result = failure_classify.classify_generation_failure(
            "HTTP 503 Service Unavailable — try again later")
        self.assertEqual(result["class"], "transient")
        self.assertTrue(result["retryable"])
        result = failure_classify.classify_generation_failure(
            "HTTP 429 Too Many Requests")
        self.assertEqual(result["class"], "transient")

    def test_classify_permanent(self):
        result = failure_classify.classify_generation_failure(
            "HTTP 400 invalid prompt: duration 5s not supported")
        self.assertEqual(result["class"], "permanent")
        self.assertFalse(result["retryable"])

    def test_classify_unknown_is_fail_closed(self):
        result = failure_classify.classify_generation_failure("")
        self.assertEqual(result["class"], "permanent")
        self.assertFalse(result["retryable"])
        self.assertTrue(
            failure_classify.generation_failure_retryable(
                "HTTP 503 Service Unavailable"))


class TestApiContractGeneration(unittest.TestCase):
    def test_build_video_defaults(self):
        request = api_contract.build_generation_request(
            "video", "مشهد كهف مضيء")
        self.assertEqual(request["aspect"], "9:16")
        self.assertEqual(request["duration_seconds"], 8)
        self.assertEqual(request["quality"], "720p")
        self.assertEqual(request["count"], 1)
        self.assertEqual(request["size"], (1024, 1792))
        self.assertIsNone(request["start_frame"])
        self.assertIsNone(request["max_budget_credits"])

    def test_build_image_requires_no_duration(self):
        request = api_contract.build_generation_request(
            "image", "صورة فانوس", duration_seconds=None,
            start_frame=None, model="veo-3.1-lite")
        self.assertEqual(request["kind"], "image")
        self.assertIsNone(request["duration_seconds"])
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "image", "صورة", duration_seconds=8)

    def test_build_rejects_bad_values(self):
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "video", "س", duration_seconds=5)
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "video", "س", quality="1080p")
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "video", "س", count=5)
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "video", "   ")
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "video", "س", aspect="2:1")
        with self.assertRaises(ValueError):
            api_contract.build_generation_request(
                "video", "س", model="nope")

    def test_validate_collects_errors(self):
        ok, errors = api_contract.validate_generation_request(
            {"kind": "video", "prompt": "", "duration_seconds": 5,
             "quality": "1080p", "count": 9})
        self.assertFalse(ok)
        self.assertGreaterEqual(len(errors), 3)
        ok, errors = api_contract.validate_generation_request(
            api_contract.build_generation_request("video", "س"))
        self.assertTrue(ok)
        self.assertEqual(errors, [])

    def test_size_for_aspect(self):
        self.assertEqual(api_contract.size_for_aspect("9:16"),
                         (1024, 1792))
        self.assertEqual(api_contract.size_for_aspect("16:9"),
                         (1792, 1024))
        self.assertEqual(api_contract.size_for_aspect("portrait"),
                         (1024, 1792))
        with self.assertRaises(ValueError):
            api_contract.size_for_aspect("2:1")

    def test_translate_flow_manual(self):
        request = api_contract.build_generation_request(
            "video", "س", start_frame="/tmp/frame.jpg",
            max_budget_credits=20, model="veo-3.1-lite")
        translated = api_contract.translate_generation_request(
            request, "flow_manual")
        self.assertEqual(translated["provider"], "flow_manual")
        self.assertEqual(translated["mode"], "manual")
        self.assertEqual(translated["start_frame"], "/tmp/frame.jpg")
        self.assertEqual(translated["max_budget_credits"], 20)

    def test_translate_gemini_warns_video_closed(self):
        request = api_contract.build_generation_request(
            "video", "س")
        translated = api_contract.translate_generation_request(
            request, "gemini_api")
        self.assertIn("مغلق", translated["warning"])
        with self.assertRaises(ValueError):
            api_contract.translate_generation_request(
                request, "openai")


class TestRunRecordMirror(unittest.TestCase):
    def test_mirror_generation(self):
        with tempfile.TemporaryDirectory() as td:
            record = run_record.mirror_generation(
                td, "job-rr-1", prompt="مشهد", kind="video",
                status="succeeded", file_path="/tmp/c.mp4",
                credits_spent=20)
            self.assertIsNotNone(record)
            self.assertEqual(record["status"], "succeeded")
            self.assertEqual(
                job_registry.get_generation(td, "job-rr-1")
                ["file_path"], "/tmp/c.mp4")

    def test_begin_record_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            path, run_id = run_record.begin_record(
                td, "demo", {"voice": "piper"})
            self.assertTrue(os.path.isfile(path))
            finished = run_record.finish_record(path, "done")
            self.assertEqual(finished["status"], "done")


if __name__ == "__main__":
    unittest.main()
