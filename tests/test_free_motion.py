# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import free_motion as fm  # noqa: E402


class TestFreeMotion(unittest.TestCase):
    def test_capacity_math(self):
        cap = fm.daily_capacity()
        self.assertEqual(cap["flow_clips"], 5)
        self.assertEqual(cap["dreamina_clips"], 4)
        self.assertEqual(cap["total_numeric_clips"], 9)
        self.assertGreater(cap["surplus_for_retries"], 0)
        self.assertFalse(cap["paid"])

    def test_banned_methods_rejected(self):
        for m in fm.BANNED_METHODS:
            self.assertFalse(fm.reject_banned(m)["allowed"], m)
        self.assertTrue(fm.reject_banned(
            "official_free_tier")["allowed"])

    def test_monetized_route_prefers_flow_not_dreamina(self):
        r = fm.route(clips_needed=3, monetized=True)
        self.assertEqual(r["plan"][0]["provider"], "flow_veo_lite")
        self.assertEqual(r["plan"][0]["clips"], 3)
        self.assertNotIn("dreamina_seedance_mini",
                         [p["provider"] for p in r["plan"]])

    def test_monetized_overflow_falls_back_still(self):
        r = fm.route(clips_needed=9, monetized=True)
        providers = [p["provider"] for p in r["plan"]]
        self.assertIn("still_fallback", providers)
        self.assertNotIn("dreamina_seedance_mini", providers)
        self.assertEqual(sum(p["clips"] for p in r["plan"]), 9)

    def test_nonmonetized_may_use_dreamina_last(self):
        r = fm.route(clips_needed=9, monetized=False)
        providers = [p["provider"] for p in r["plan"]]
        self.assertIn("dreamina_seedance_mini", providers)

    def test_local_wan_only_with_gpu(self):
        r = fm.route(clips_needed=3, gpu_vram_gb=0)
        self.assertNotIn("local_wan22",
                         [p["provider"] for p in r["plan"]])
        r2 = fm.route(clips_needed=3, gpu_vram_gb=12)
        self.assertEqual(r2["plan"][0]["provider"], "local_wan22")

    def test_prompt_pack_and_missing_clip(self):
        pack = fm.prompt_pack("an old shopkeeper opens his shop")
        self.assertIn("9:16", pack["prompt"])
        self.assertIn("no text", pack["prompt"])
        self.assertFalse(fm.check_clip("/nonexistent/x.mp4")["ok"])

    def test_plan_disabled_falls_back(self):
        r = fm.plan_free_motion(cfg={"motion": {"enabled": False}})
        self.assertEqual(r["mode"], "still")
        self.assertFalse(r["paid"])


if __name__ == "__main__":
    unittest.main()


class TestGithubScan(unittest.TestCase):
    def test_cpu_now_nothing_local_usable(self):
        r = fm.github_fit(gpu_vram_gb=0)
        self.assertEqual(r["usable_now"], [])
        self.assertIn("credit_generator",
                      r["banned_methods_rejected"])

    def test_gpu_apache_first(self):
        r = fm.github_fit(gpu_vram_gb=24)
        self.assertIn("wan22", r["usable_now"])
        self.assertIn("cogvideox_2b", r["usable_now"])
        # ترخيص مشروط لا يدخل خط الربح تلقائيًا
        self.assertNotIn("ltx", r["usable_now"])
        self.assertNotIn("framepack", r["usable_now"])

    def test_manifest_audit(self):
        self.assertTrue(fm.workflow_manifest_audit(
            ["a.gguf"], ["a.gguf"])["ok"])
        bad = fm.workflow_manifest_audit(["a.gguf", "b.gguf"],
                                         ["a.gguf"])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["undeclared"], ["b.gguf"])

    def test_section_plan(self):
        self.assertEqual(fm.section_plan(6, 1.2)["sections"], 5)


class TestHardware(unittest.TestCase):
    def test_detect_hardware_honest(self):
        d = fm.detect_hardware()
        self.assertGreaterEqual(d["cpu_cores"], 1)
        self.assertIsInstance(d["local_video_model_usable"], bool)
        if not d["gpu"]:
            self.assertFalse(d["local_video_model_usable"])

    def test_hardware_plan_verdicts(self):
        p = fm.hardware_plan()
        self.assertEqual(p["recommended"], "kaggle_t4x2")
        by_id = {o["hardware"]: o for o in p["options"]}
        self.assertTrue(by_id["kaggle_t4x2"]["his_step"])
        self.assertIn("cogvideox_2b",
                      by_id["kaggle_t4x2"]["clean_models_fit"])
        self.assertEqual(by_id["user_phones"]["clean_models_fit"],
                         [])
        self.assertIn("idle_timeout_bypass_automation",
                      p["banned_methods_rejected"])
        self.assertFalse(fm.reject_banned(
            "multi_account_quota_multiplication")["allowed"])


class TestBetelgeuseMuseVideoPatterns(unittest.TestCase):
    def test_negative_prompt_verbatim_every_motion_prompt(self):
        pack = fm.prompt_pack("a shopkeeper opens his shop")
        self.assertIn(fm.NEGATIVE_PROMPT, pack["prompt"])
        for term in ("deformed face", "deformed hands",
                     "extra fingers", "costume change",
                     "no text", "no subtitles", "no logo",
                     "no watermark"):
            self.assertIn(term, fm.NEGATIVE_PROMPT)
        self.assertTrue(fm.negative_prompt_present(pack["prompt"]))
        self.assertFalse(fm.negative_prompt_present(
            "no deformed face only"))
        self.assertEqual(
            fm.with_negative_prompt(pack["prompt"]), pack["prompt"])

    def test_reference_limits_fail_closed(self):
        self.assertTrue(fm.check_reference(
            "video", seconds=8, size_bytes=1024)["ok"])
        self.assertTrue(fm.check_reference(
            "audio", seconds=15, size_bytes=1024)["ok"])
        self.assertFalse(fm.check_reference(
            "video", seconds=11, size_bytes=1024)["ok"])
        self.assertFalse(fm.check_reference(
            "audio", seconds=5,
            size_bytes=fm.REFERENCE_LIMITS["audio"]["max_bytes"] + 1
        )["ok"])
        self.assertFalse(fm.check_reference("video")["ok"])
        self.assertFalse(fm.check_reference(
            "image", seconds=1, size_bytes=1)["ok"])
        self.assertFalse(fm.check_reference(
            "video", seconds=float("nan"), size_bytes=1)["ok"])

    def test_cost_before_execution_failed_not_charged(self):
        quote = fm.generation_quote("flow_veo_lite", clips=2)
        self.assertTrue(quote["show_before_execution"])
        self.assertEqual(quote["total_cost_credits"], 20)
        self.assertEqual(quote["charged_on_failure"], 0)
        self.assertEqual(
            fm.settle_generation(quote, False)["charged_credits"], 0)
        self.assertEqual(
            fm.settle_generation(quote, True)["charged_credits"], 20)
        self.assertEqual(
            fm.settle_generation(quote, 1)["charged_credits"], 0)

    def test_daily_counter_remaining_and_no_double_charge(self):
        counter = fm.DailyCreditCounter("flow_veo_lite")
        self.assertEqual(
            counter.remaining()["remaining_credits"], 40)
        quote = counter.quote(clips=1)
        self.assertTrue(quote["allowed"])
        failed = counter.settle(quote, False)
        self.assertEqual(failed["remaining_credits"], 40)
        quote2 = counter.quote(clips=1)
        done = counter.settle(quote2, True)
        self.assertEqual(done["remaining_credits"], 30)
        with self.assertRaises(ValueError):
            counter.settle(quote2, True)

    def test_planning_on_worst_case_lowest_quota(self):
        plan = fm.planning_credits(
            "flow_veo_lite", observed_daily_credits=[50, 30, 45])
        self.assertEqual(plan["planning_daily_credits"], 30)
        self.assertEqual(plan["planning_clips"], 3)
        cap = fm.daily_capacity(
            {"flow_veo_lite": [20]})
        self.assertEqual(cap["worst_case_flow_clips"], 2)
        route = fm.route(
            clips_needed=5, monetized=True,
            observed_daily_credits={"flow_veo_lite": [20]})
        flow = [p for p in route["plan"]
                if p["provider"] == "flow_veo_lite"]
        self.assertEqual(flow[0]["clips"], 2)
        self.assertEqual(route["planning_basis"],
                         "worst_case_lowest_quota")

    def test_commercial_gate_fail_closed(self):
        self.assertTrue(fm.commercial_terms_gate(
            "flow_veo_lite")["allowed"])
        self.assertFalse(fm.commercial_terms_gate(
            "dreamina_seedance_mini")["allowed"])
        self.assertFalse(fm.commercial_terms_gate(
            "unknown_aggregator")["allowed"])
        self.assertFalse(fm.commercial_terms_gate(
            "unknown_aggregator", terms_verified=True)["allowed"])
        self.assertTrue(fm.commercial_terms_gate(
            "unknown_aggregator", terms_verified=True,
            commercial_status="apache_2_0")["allowed"])
        self.assertFalse(fm.prompt_pack(
            "scene", provider_id="dreamina_seedance_mini"
        )["commercial_gate"]["allowed"])

    def test_assets_outside_install_dir(self):
        home = os.path.expanduser("~")
        inside = os.path.join(home, "tools", "app", "model.gguf")
        install = os.path.join(home, "tools", "app")
        self.assertFalse(fm.asset_location_check(
            inside, install_dirs=[install], home=home)["ok"])
        good = os.path.join(home, "workspace", "assets", "m.gguf")
        self.assertTrue(fm.asset_location_check(
            good, install_dirs=[install], home=home)["ok"])
        self.assertFalse(fm.asset_location_check(
            "/etc/model.gguf", home=home)["ok"])
        audit = fm.workflow_manifest_audit(
            [inside], [inside], install_dirs=[install], home=home)
        self.assertFalse(audit["ok"])
        self.assertEqual(audit["rejected_asset_paths"],
                         [os.path.realpath(inside)])

    def test_resource_accounting_separates_and_peak_sustained(self):
        report = fm.resource_accounting(
            total_size_gb=40, active_size_gb=3,
            actual_memory_gb=11, throughput_samples=[60, 65, 195],
            device="RTX test", conditions="coding, ctx 8k",
            available_memory_gb=12)
        self.assertEqual(report["total_size_gb"], 40)
        self.assertEqual(report["active_size_gb"], 3)
        self.assertEqual(report["actual_memory_gb"], 11)
        self.assertTrue(report["fits_actual_memory"])
        self.assertEqual(report["throughput"]["peak_rate"], 195)
        self.assertEqual(
            report["throughput"]["sustained_rate"], 65)
        self.assertEqual(report["throughput"]["planning_rate"], 65)
        with self.assertRaises(ValueError):
            fm.throughput_report([10], "", "conditions")
        with self.assertRaises(ValueError):
            fm.resource_accounting(3, 4, 1, [10], "d", "c")
