#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import rscode_kit as rk


class TestRscodeKit(unittest.TestCase):
    def test_benchmark_median(self):
        runs = [
            {"name": "a", "ready_s": 2.0, "rss_mib": 300},
            {"name": "a", "ready_s": 4.0, "rss_mib": 500},
            {"name": "b", "ready_s": 12.0, "rss_mib": 1900},
        ]
        out = rk.benchmark(runs)
        self.assertEqual(out["summary"]["a"]["ready_s"], 3.0)
        self.assertEqual(out["warnings"], [])

    def test_benchmark_unfair_warnings(self):
        runs = [{"name": "a", "ready_s": 1.0}]
        out = rk.benchmark(runs, warm_cache=False, same_window=False)
        self.assertEqual(len(out["warnings"]), 2)

    def test_memory_saving(self):
        self.assertEqual(rk.memory_saving_pct(1000, 200), 80.0)
        with self.assertRaises(ValueError):
            rk.memory_saving_pct(0, 1)

    def test_parity_ledger(self):
        out = rk.parity_ledger([("editor", True), ("terminal", False)])
        self.assertEqual(out["pct"], 50.0)
        self.assertEqual(out["missing"], ["terminal"])

    def test_port_plan_isolated(self):
        plan = rk.port_plan("vscode", "rust")
        self.assertIn("معزول", plan["extension_host_note"])
        with self.assertRaises(ValueError):
            rk.port_plan("x", "y", extension_host="magic")

    def test_telemetry_audit(self):
        self.assertEqual(rk.telemetry_audit(), [])
        self.assertEqual(len(rk.telemetry_audit(telemetry=True)), 1)

    def test_cost_ledger(self):
        out = rk.cost_ledger(100, 1.5, 1000)
        self.assertEqual(out["usd_per_session"], 10.0)
        self.assertIn("ليس مبلغًا", out["note"])

    def test_adoption_gate(self):
        self.assertEqual(rk.adoption_gate(tried_locally=True), [])
        reasons = rk.adoption_gate(signed=False, preview=True)
        self.assertTrue(len(reasons) >= 3)

    def test_dispatch_gate_and_human(self):
        import argparse
        args = argparse.Namespace(
            action="gate", baseline=1000.0, candidate=500.0,
            telemetry=False, vendor=False, unsigned=False,
            preview=False, marketplace_broken=False, tried=True,
            license_unclear=False, sessions=1, tokens=0.0,
            price=0.0)
        out = rk.dispatch(args)
        self.assertEqual(out["reasons"], [])
        self.assertIn("مقبول", rk._human(out))

    def test_nan_inputs_rejected(self):
        nan = float("nan")
        with self.assertRaises(ValueError):
            rk.memory_saving_pct(nan, 10)
        with self.assertRaises(ValueError):
            rk.cost_ledger(nan, 1, 100)
        with self.assertRaises(ValueError):
            rk.benchmark([{"name": "a", "ready_s": nan}])
        with self.assertRaises(ValueError):
            rk.benchmark([{"name": "a", "rss_mib": -5}])

    def test_github_url_variants_local_only(self):
        out = rk.github_url_variants(
            "https://github.com/aalhdydy550-ui/qisas-studio")
        self.assertIn("gitingest.com", out["variants"]["gitingest"])
        self.assertIn("لا تُرسل", out["external_warning"])
        with self.assertRaises(ValueError):
            rk.github_url_variants("https://example.com/a/b")
        with self.assertRaises(ValueError):
            rk.github_url_variants("https://user:pass@github.com/a/b")

    def test_repo_local_alternatives_no_secrets(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "lib"))
            pathlib.Path(d, "README.md").write_text(
                "# مشروع تجريبي\n", encoding="utf-8")
            fake = "SHOULD_" + "NOT_LEAK"
            pathlib.Path(d, "lib", "core.py").write_text(
                f"api_key = '{fake}'\n"
                "def run_story():\n    return 1\n", encoding="utf-8")
            pathlib.Path(d, ".env").write_text(
                f"TOKEN={fake}\n", encoding="utf-8")
            pathlib.Path(d, "service.json").write_text(
                '{"password": "JSON_' + 'SECRET_LEAK"}', encoding="utf-8")
            pathlib.Path(d, "cfg.json").write_text(
                '{"password": "JSON_' + 'PW_LEAK", "model": "x"}',
                encoding="utf-8")
            digest = rk.repo_digest(d, max_chars=5000)
            self.assertNotIn(fake, digest["text"])
            self.assertNotIn("JSON_" + "SECRET_LEAK", digest["text"])
            self.assertNotIn("JSON_" + "PW_LEAK", digest["text"])
            self.assertEqual(digest["skipped"]["secret"], 2)
            self.assertIn("flowchart TD", rk.repo_diagram(d)["mermaid"])
            docs = rk.repo_docs(d, query="run_story")
            self.assertEqual(len(docs["hits"]), 1)
            self.assertIn("دون نسخ", rk.repo_reverse_prompt(d)["prompt"])
            browse = rk.repo_browse(d, query="core")
            self.assertTrue(browse["read_only"])
            self.assertTrue(browse["hits"])
            # حدود OmniRoute (2026-12-18): استيراد TS نسبي،
            # وفهرسة .tsx/.mjs، وعناوين README رغم اقتطاع الفهرس
            os.makedirs(os.path.join(d, "src"))
            os.makedirs(os.path.join(d, "open-sse"))
            pathlib.Path(d, "src", "app.ts").write_text(
                'import { x } from "../open-sse/mod";\n',
                encoding="utf-8")
            pathlib.Path(d, "src", "Widget.tsx").write_text(
                "export function Widget() { return null; }\n",
                encoding="utf-8")
            pathlib.Path(d, "open-sse", "util.mjs").write_text(
                "export const helper = 1;\n", encoding="utf-8")
            diagram = rk.repo_diagram(d)
            self.assertIn(("src", "open-sse"),
                          [tuple(e) for e in diagram["import_edges"]])
            self.assertEqual(
                len(rk.repo_docs(d, query="Widget")["hits"]), 1)
            self.assertEqual(
                len(rk.repo_docs(d, query="helper")["hits"]), 1)
            self.assertIn("مشروع تجريبي",
                          rk.repo_reverse_prompt(d)["prompt"])

    def test_digest_cap_priority_and_redaction_shapes(self):
        # دروس مخرجات 18 ديسمبر: سقف صارم، أولوية ممثّلة،
        # وأشكال أسرار لا يلتقطها مفتاح=قيمة وحده
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "aaa"))
            os.makedirs(os.path.join(d, "lib"))
            pathlib.Path(d, "README.md").write_text(
                "# دليل المشروع\n", encoding="utf-8")
            pathlib.Path(d, "package.json").write_text(
                '{"name": "x"}\n', encoding="utf-8")
            pathlib.Path(d, "package-lock.json").write_text(
                "x" * 5000, encoding="utf-8")
            pathlib.Path(d, "aaa", "big.py").write_text(
                "# حشو\n" + "y = 1\n" * 3000, encoding="utf-8")
            bearer = "BEARER_" + "SHOULD_NOT_LEAK"
            cookie = "COOKIE_" + "SHOULD_NOT_LEAK"
            urlpw = "URLPW_" + "SHOULD_NOT_LEAK"
            gh = "ghp_" + "A" * 30
            pathlib.Path(d, "lib", "core.py").write_text(
                "Authorization: Bearer " + bearer + "\n"
                "Cookie: session=" + cookie + "\n"
                "u = 'https://user:" + urlpw + "@example.com/x'\n"
                "t = '" + gh + "'\n"
                "def run_story():\n    return 1\n",
                encoding="utf-8")
            pathlib.Path(d, "id_ed25519").write_text(
                "KEY_" + "SHOULD_NOT_LEAK\n", encoding="utf-8")
            try:
                os.symlink(os.path.join(d, "id_ed25519"),
                           os.path.join(d, "notes.txt"))
            except OSError:
                pass
            digest = rk.repo_digest(d, max_chars=4000)
            self.assertLessEqual(digest["chars"], 4000)
            self.assertLessEqual(len(digest["text"]), 4000)
            for fake in (bearer, cookie, urlpw, gh,
                         "KEY_" + "SHOULD_NOT_LEAK"):
                self.assertNotIn(fake, digest["text"])
            self.assertGreaterEqual(digest["redactions"], 4)
            self.assertEqual(digest["skipped"]["generated"], 1)
            self.assertEqual(digest["skipped"]["secret"], 1)
            # الأولوية: README وpackage.json قبل حشو aaa الأبجدي
            self.assertLess(digest["text"].index("دليل المشروع"),
                            digest["text"].index("حشو")
                            if "حشو" in digest["text"] else 10 ** 9)
            self.assertIn("package.json", digest["text"])
            self.assertGreaterEqual(digest["included"], 3)
            self.assertIn("omitted", digest)
            self.assertFalse(digest["walk_truncated"])
            docs = rk.repo_docs(d, query="run_story")
            self.assertFalse(docs["index_truncated"])
            browse = rk.repo_browse(d, query="core")
            self.assertFalse(browse["tree_truncated"])
            rev = rk.repo_reverse_prompt(d)
            self.assertIn("package.json", rev["manifests"])
            with self.assertRaises(ValueError):
                rk.repo_docs(d, limit=0)
            with self.assertRaises(ValueError):
                rk.repo_browse(d, limit=True)

    def test_symlink_audit_safe_categories(self):
        # دروس الروابط الرمزية: بيئة مولّدة/مكتبات مجمّعة/
        # سلاسل soname/خارجي مطلق/سرّي الاسم/مكسور/دورة
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".venv-x", "bin"))
            os.makedirs(os.path.join(d, "squashfs-root", "usr", "lib"))
            pathlib.Path(d, "README.md").write_text("# x\n")
            pathlib.Path(d, "CLAUDE.md").write_text("# c\n")
            pathlib.Path(d, "squashfs-root", "usr", "lib",
                         "libx.so.1.0").write_text("bin")
            pathlib.Path(d, "squashfs-root", "AppRun").write_text("x")
            secret = "SECRET_" + "TARGET_LEAK"
            pathlib.Path(d, ".env").write_text(secret)
            links = [
                ("/usr/bin/python3", ".venv-x/bin/python3"),
                ("python3", ".venv-x/bin/python"),
                ("libx.so.1", "squashfs-root/usr/lib/libx.so"),
                ("libx.so.1.0", "squashfs-root/usr/lib/libx.so.1"),
                ("usr/lib/libx.so", "squashfs-root/AppRun-link"),
                ("CLAUDE.md", "AGENTS.md"),
                ("missing.txt", "broken.txt"),
                ("loop2", "loop1"), ("loop1", "loop2"),
                (".env", "notes-link.txt"),
                ("../outside.txt", "escape.txt"),
            ]
            try:
                for target, rel in links:
                    os.symlink(target, os.path.join(d, rel))
                os.symlink("lib", os.path.join(
                    d, "squashfs-root", "usr", "lib-link"))
            except OSError:
                self.skipTest("symlinks unavailable")
            audit = rk.repo_symlinks(d)
            self.assertEqual(audit["total"], 12)
            self.assertEqual(
                audit["categories"]["generated_environment"], 2)
            self.assertGreaterEqual(
                audit["categories"]["versioned_library"], 2)
            self.assertGreaterEqual(
                audit["categories"]["bundled_runtime"], 2)
            self.assertEqual(audit["categories"]["docs_alias"], 1)
            self.assertEqual(audit["categories"]["secret_named"], 1)
            self.assertEqual(audit["scopes"]["external_absolute"], 1)
            self.assertEqual(audit["scopes"]["external_relative"], 1)
            self.assertIn("broken.txt", audit["broken_internal"])
            self.assertGreaterEqual(audit["max_chain"], 3)
            self.assertGreaterEqual(audit["cycles"], 1)
            blob = repr(audit)
            self.assertNotIn(secret, blob)
            self.assertNotIn("/usr/bin/python3", blob)
            self.assertNotIn("outside.txt", blob)
            # digest/browse/reverse تحمل الملخص، والمولّد لا يدخل
            digest = rk.repo_digest(d, max_chars=5000)
            self.assertEqual(digest["symlinks"]["total"], 12)
            self.assertNotIn(".venv-x", digest["text"].split(
                "## المحتوى")[1])
            browse = rk.repo_browse(d)
            self.assertEqual(browse["symlink_summary"]["total"], 12)
            self.assertIn("روابط رمزية",
                          rk.repo_reverse_prompt(d)["prompt"])
            with self.assertRaises(ValueError):
                rk.repo_symlinks(d, max_links=0)


import pathlib

if __name__ == "__main__":
    unittest.main()
