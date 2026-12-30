#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات أنماط LocalAI المحلية (مسح 2026-12-13)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import local_ai as la


class TestEstimate(unittest.TestCase):
    def test_q4_7b_fits_16gb_ram(self):
        est = la.estimate_memory(7, "q4_k_m", 8192)
        self.assertLess(est["total_gb"], 6)
        self.assertEqual(la.fit_verdict(est, ram_gb=16)["verdict"],
                         "cpu")

    def test_gpu_verdict_and_no_fit(self):
        est = la.estimate_memory(7, "q4_k_m", 8192)
        self.assertEqual(
            la.fit_verdict(est, vram_gb=12)["verdict"], "gpu")
        self.assertEqual(
            la.fit_verdict(est, ram_gb=4)["verdict"], "no")

    def test_exact_kv_bigger_than_estimate_flag(self):
        est = la.estimate_memory(7, "q4_k_m", 8192, layers=32,
                                 kv_heads=8, head_dim=128)
        self.assertTrue(est["kv_exact"])
        self.assertGreater(est["kv_cache_gb"], 0.5)

    def test_unknown_quant_rejected_arabic(self):
        with self.assertRaises(la.LocalAIError):
            la.estimate_memory(7, "q9_magic")


class TestRankFit(unittest.TestCase):
    def test_rank_runnable_first_largest_first(self):
        report = la.rank_models(
            [{"name": "big", "params_b": 70, "quant": "q4_k_m"},
             {"name": "small", "params_b": 3, "quant": "q4_k_m"},
             {"name": "mid", "params_b": 7, "quant": "q4_k_m"}],
            ram_gb=16)
        self.assertEqual(report["runnable"], ["mid", "small"])
        self.assertEqual(report["ranked"][-1]["name"], "big")

    def test_fit_direct_convert_no(self):
        model = {"id": "m", "capabilities": ["chat"],
                 "input_modalities": ["text"],
                 "output_modalities": ["text"],
                 "context_size": 8192}
        self.assertEqual(la.check_fit(
            model, "chat", ["text"], ["text"])["verdict"], "direct")
        self.assertEqual(la.check_fit(
            model, "chat", ["audio"], ["text"])["verdict"],
            "convert-first")
        self.assertEqual(la.check_fit(
            model, "image", ["text"], ["image"])["verdict"], "no")
        self.assertEqual(la.check_fit(
            model, "chat", ["text"], ["text"],
            context=16384)["verdict"], "no")


class TestRequestError(unittest.TestCase):
    def test_chat_request_validation(self):
        ok = la.check_request("chat", {
            "model": "m",
            "messages": [{"role": "user", "content": "hi"}]})
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["path"], "/v1/chat/completions")
        bad = la.check_request("chat", {"messages": [{"role": "user"}]})
        self.assertFalse(bad["ok"])
        self.assertGreaterEqual(len(bad["problems"]), 2)

    def test_rerank_top_n(self):
        bad = la.check_request("rerank", {
            "model": "m", "query": "q", "documents": ["d"],
            "top_n": 0})
        self.assertFalse(bad["ok"])

    def test_error_envelopes_retryable(self):
        r = la.parse_error(
            {"error": {"code": 429, "message": "busy",
                       "type": "rate_limit_error"}},
            status=429, retry_after="30")
        self.assertTrue(r["retryable"])
        self.assertEqual(r["format"], "openai-compatible")
        a = la.parse_error(
            {"type": "error",
             "error": {"type": "invalid_request_error",
                       "message": "model is required"}}, status=400)
        self.assertEqual(a["format"], "anthropic")
        self.assertFalse(a["retryable"])


class TestDiscoveryConfigStorage(unittest.TestCase):
    def test_discovery(self):
        r = la.check_discovery({
            "version": "v1",
            "endpoints": {"chat_completions": "/v1/chat/completions"},
            "capabilities": {"mcp": True, "p2p": False}})
        self.assertTrue(r["ok"])
        self.assertEqual(r["capabilities_on"], ["mcp"])
        self.assertTrue(any("لا يمنح وصولًا" in w
                            for w in r["warnings"]))

    def test_config_warns_gpu_layers(self):
        r = la.check_model_config({
            "name": "m", "backend": "llama-cpp",
            "parameters": {"model": "m.gguf", "temperature": 0.3},
            "context_size": 8192})
        self.assertTrue(r["ok"])
        self.assertTrue(any("gpu_layers" in w for w in r["warnings"]))
        bad = la.check_model_config({"name": "m"})
        self.assertFalse(bad["ok"])

    def test_storage_shared_and_missing(self):
        gb = 1024 ** 3
        r = la.storage_report({"models": [
            {"name": "a", "files": [
                {"path": "shared.gguf", "size_bytes": 4 * gb},
                {"path": "a.gguf", "size_bytes": 1 * gb}]},
            {"name": "b", "files": [
                {"path": "shared.gguf", "size_bytes": 4 * gb},
                {"path": "gone.gguf", "size_bytes": 2 * gb,
                 "exists": False}]},
        ]})
        self.assertEqual(r["total_gb"], 5.0)
        self.assertEqual(len(r["missing"]), 1)


if __name__ == "__main__":
    unittest.main()


class GgufCardTest(unittest.TestCase):
    def test_card_facts_and_fit(self):
        from lib import local_ai as la
        r = la.gguf_card(ram_gb=7, need_language="ar")
        self.assertEqual(r["card"]["license"], "apache-2.0")
        self.assertIn("q4_k_m", r["runnable_quants"])
        self.assertNotIn("f16", r["runnable_quants"])
        self.assertFalse(r["language_ok"])
        self.assertEqual(r["verdict"], "runnable")

    def test_bypass_blocked_and_small_ram(self):
        from lib import local_ai as la
        self.assertEqual(
            la.gguf_card(ram_gb=64,
                         bypass_platform_rules=True)["verdict"],
            "blocked")
        self.assertEqual(la.gguf_card(ram_gb=2)["verdict"], "no-fit")
        self.assertTrue(
            la.gguf_card(need_language="en")["language_ok"])
        with self.assertRaises(la.LocalAIError):
            la.gguf_card(ram_gb=-1)


class EnginesCatalogTest(unittest.TestCase):
    def test_reuse_and_port_collision(self):
        r = la.engine_plan(present=["ollama", "llama.cpp", "localai"])
        self.assertEqual(r["verdict"], "reuse")
        self.assertTrue(any("تصادم منفذ" in w for w in r["warnings"]))
        self.assertTrue(any("بلا نسخ" in s for s in r["steps"]))

    def test_none_and_lan_gate(self):
        self.assertEqual(la.engine_plan()["verdict"], "install-one")
        self.assertEqual(
            la.engine_plan(present=["ollama"],
                           expose_lan=True)["verdict"], "blocked")
        self.assertEqual(
            la.engine_plan(present=["ollama"], expose_lan=True,
                           token=True)["verdict"], "reuse")
        with self.assertRaises(la.LocalAIError):
            la.engine_plan(present=["magic-engine"])

    def test_catalog_marks_fit_before_download(self):
        r = la.catalog_fit(ram_gb=7, vram_gb=0)
        self.assertEqual(r["fits"], [])
        r = la.catalog_fit(ram_gb=32, vram_gb=12, modality="video")
        self.assertIn("video-heavy", r["fits"])
        self.assertTrue(all(x["modality"] == "video"
                            for x in r["lanes"]))
        self.assertEqual(
            la.catalog_fit()["lanes"][0]["verdict"], "unknown")
        with self.assertRaises(la.LocalAIError):
            la.catalog_fit(ram_gb=-1)
        with self.assertRaises(la.LocalAIError):
            la.catalog_fit(modality="smell")

    def test_budget_plan_ladders(self):
        # VM بلا GPU: ميزانية 60% من 7 = 4.2GB
        b = la.memory_budget(ram_gb=7)
        self.assertEqual(b["budget_gb"], 4.2)
        self.assertIsNone(la.memory_budget()["budget_gb"])
        plan = la.budget_plan(4, ram_gb=7, disk_free_gb=20)
        self.assertEqual(plan["verdict"], "fits")
        self.assertIn(plan["quant"], la.QUANT_LADDER)
        self.assertTrue(plan["disk_ok"])
        self.assertFalse(plan["ask_before_download"])
        # نموذج ضخم لا يدخل، وبلا عتاد لا حكم مخترع
        self.assertEqual(la.budget_plan(70, ram_gb=7)["verdict"], "no")
        self.assertEqual(la.budget_plan(4)["verdict"], "unknown")
        with self.assertRaises(la.LocalAIError):
            la.budget_plan(4, ram_gb=-1)

    def test_uncensored_selection_requires_lawful_personal_use(self):
        blocked = la.local_model_selection_plan(
            4, ram_gb=7, disk_free_gb=20, uncensored=True)
        self.assertEqual(blocked["verdict"], "blocked")
        self.assertIsNone(blocked["quant"])
        self.assertIn("الشخصي المشروع", blocked["lawful_use_gate"])
        self.assertIn("لا تنزيل", blocked["download"])

        plan = la.local_model_selection_plan(
            4, ram_gb=7, disk_free_gb=20,
            model_name="local-uncensored-4b",
            license_name="Apache-2.0", uncensored=True,
            lawful_personal_use=True)
        self.assertEqual(plan["verdict"], "fits")
        self.assertTrue(plan["model"]["uncensored"])
        self.assertEqual(plan["selection"]["quant"], plan["quant"])
        self.assertEqual(plan["selection"]["context"],
                         plan["context"])
        self.assertTrue(plan["selection"]["disk_ok"])
        self.assertFalse(plan["ask_before_download"])
        self.assertIn("لا تجاوز لضوابط منصات",
                      plan["lawful_use_gate"])

    def test_selection_blocks_non_lawful_intended_use(self):
        plan = la.local_model_selection_plan(
            4, ram_gb=7, uncensored=True,
            lawful_personal_use=True,
            intended_use="platform-bypass")
        self.assertEqual(plan["verdict"], "blocked")
        self.assertTrue(plan["problems"])


class LocallyUncensoredPost20261229Test(unittest.TestCase):
    """منشور 27 ديسمبر: إعداد مرتب وتنزيل معلن ونموذج صغير."""

    def test_setup_order_and_hardware_first(self):
        ok = la.setup_wizard_gate(("engine", "media"), True)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["next"], "chat-model")
        bad = la.setup_wizard_gate(("chat-model",), False)
        self.assertFalse(bad["ok"])
        self.assertTrue(any("قبل سابقتها" in p
                            for p in bad["problems"]))
        self.assertTrue(any("قراءة العتاد" in p
                            for p in bad["problems"]))

    def test_component_download_declared(self):
        gate = la.component_download_gate(
            "create-comfyui", 6.5, 20, False, True)
        self.assertFalse(gate["ok"])  # ترخيص مجهول
        ok = la.component_download_gate(
            "voice", 0.708, 20, True, True, beta=True)
        self.assertTrue(ok["ok"])
        self.assertTrue(any("بيتا" in w for w in ok["warnings"]))
        tight = la.component_download_gate(
            "create", 6.5, 7, True, True)
        self.assertFalse(tight["ok"])

    def test_small_model_test_only(self):
        gate = la.small_model_gate(1.7, "chat", False)
        self.assertFalse(gate["ok"])
        self.assertTrue(la.small_model_gate(
            1.7, "test", False)["ok"])
        self.assertTrue(la.small_model_gate(
            8, "chat", True)["ok"])

    def test_installer_trust(self):
        self.assertFalse(la.installer_trust_gate(
            False, True, False, False)["ok"])
        self.assertTrue(la.installer_trust_gate(
            False, True, True, True)["ok"])
        self.assertFalse(la.installer_trust_gate(
            True, False, False, True)["ok"])

    def test_cloud_fallback_paid_gate(self):
        self.assertFalse(la.cloud_fallback_gate(
            True, False, False)["ok"])
        self.assertTrue(la.cloud_fallback_gate(
            True, True, True)["ok"])
        self.assertTrue(la.cloud_fallback_gate()["ok"])

    def test_plan_shape(self):
        plan = la.plan_local_ai_patterns()
        self.assertFalse(plan["paid"])
        self.assertFalse(plan["network"])
        self.assertEqual(len(plan["gates"]), 7)  # 5 بوابات 29 ديسمبر + بوابتا Edge0 30 ديسمبر
        self.assertIn("detail_ar", plan)


class GateHardening20261229Test(unittest.TestCase):
    """تدقيق 29 ديسمبر: false نصية وChat وترتيب سياق."""

    def test_text_false_flags_do_not_open(self):
        self.assertFalse(la.cloud_fallback_gate(
            "false", "false", "false")["ok"])
        self.assertFalse(la.cloud_fallback_gate(
            True, "false", True)["ok"])
        plan = la.local_model_selection_plan(
            4, ram_gb=7, uncensored="false",
            lawful_personal_use="false")
        self.assertEqual(plan["verdict"], "blocked")
        plan = la.local_model_selection_plan(
            4, ram_gb=7, uncensored=True,
            lawful_personal_use="false")
        self.assertEqual(plan["verdict"], "blocked")
        self.assertFalse(la.installer_trust_gate(
            "false", True, False, "false")["ok"])
        self.assertFalse(la.component_download_gate(
            "x", 1, 20, "false", True)["ok"])

    def test_small_model_purpose_case_normalized(self):
        gate = la.small_model_gate(1.7, "Chat", False)
        self.assertFalse(gate["ok"])
        self.assertEqual(gate["purpose"], "chat")
        self.assertFalse(la.small_model_gate(
            1.7, "mystery", True)["ok"])
        self.assertTrue(la.small_model_gate(
            1.7, " TEST ", True)["ok"])
        with self.assertRaises(la.LocalAIError):
            la.small_model_gate(float("nan"), "chat", True)

    def test_budget_plan_context_before_quant(self):
        # ترتيب قديم: iq3 بسياق 16384؛ الوعد: أكبر سياق
        # يدخل ولو بتكميم أقل (q2 بسياق 65536).
        plan = la.budget_plan(8, ram_gb=7, disk_free_gb=30)
        self.assertEqual(plan["context"], 65536)
        self.assertEqual(plan["quant"], "q2_k")
        self.assertIn(plan["verdict"], ("fits", "slow"))

    def test_numeric_nan_rejected(self):
        nan = float("nan")
        with self.assertRaises(la.LocalAIError):
            la.estimate_memory(nan)
        with self.assertRaises(la.LocalAIError):
            la.estimate_memory(4, context=nan)
        with self.assertRaises(la.LocalAIError):
            la.budget_plan(nan, ram_gb=7)
        with self.assertRaises(la.LocalAIError):
            la.catalog_fit(ram_gb=nan)
        with self.assertRaises(la.LocalAIError):
            la.engine_plan(present="ollama")
        with self.assertRaises(la.LocalAIError):
            la.engine_plan(present=("ollama",),
                           expose_lan=True, token="false")
        self.assertFalse(la.component_download_gate(
            "x", nan, 20, True, True)["ok"])
        self.assertFalse(la.setup_wizard_gate(
            "engine", True)["ok"])


class Edge0Post20261230Test(unittest.TestCase):
    def test_streaming_claim_four_numbers(self):
        gate = la.streaming_moe_claim_gate(
            35, 3, 23, 2.9, None, None, 7.8, True, False)
        self.assertTrue(gate["ok"])
        self.assertTrue(any("العملية" in w
                            for w in gate["warnings"]))
        self.assertTrue(any("معاينة" in w
                            for w in gate["warnings"]))

    def test_streaming_claim_rejects_mixed(self):
        self.assertFalse(la.streaming_moe_claim_gate(
            3, 35, 23, 2.9)["ok"])
        self.assertFalse(la.streaming_moe_claim_gate(
            35, 3, None, 2.5)["ok"])
        self.assertFalse(la.streaming_moe_claim_gate(
            35, 3, 23, 2.9, 6.4, None, 7.8)["ok"])
        self.assertFalse(la.streaming_moe_claim_gate(
            35, 3, 23, 2.9, None, 20, 7.8)["ok"])
        self.assertFalse(la.streaming_moe_claim_gate(
            35, 3, 23, 2.9, None, None, None,
            "false")["ok"])

    def test_platform_claim_vs_support(self):
        gate = la.platform_support_gate(
            ("ios", "macos", "android", "windows"),
            ("macos",), "linux", False, False)
        self.assertFalse(gate["ok"])
        self.assertTrue(any("مدعاة" in w
                            for w in gate["warnings"]))
        ok = la.platform_support_gate(
            ("macos",), ("macos",), "macos", True, True)
        self.assertTrue(ok["ok"])
        self.assertFalse(la.platform_support_gate(
            "macos", ("macos",), "macos", True)["ok"])

    def test_plan_includes_edge0_gates(self):
        plan = la.plan_local_ai_patterns()
        self.assertIn("streaming_moe_claim_gate",
                      plan["patterns"])
        self.assertIn("platform_support_gate",
                      plan["patterns"])
        self.assertFalse(plan["gates"][-1]["ok"])
