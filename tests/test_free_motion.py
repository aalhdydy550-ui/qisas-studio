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
