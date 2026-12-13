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
