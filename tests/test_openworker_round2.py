#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات جولة OpenWorker الثانية: لوحة أدلة + سياسات تشغيل."""
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import run_policy as rp
from lib import task_board as tb


class TestBoard(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.board = tb.TaskBoard(os.path.join(self.td.name, "b.json"))

    def tearDown(self):
        self.td.cleanup()

    def test_compact_list_and_cursor(self):
        for i in range(3):
            self.board.add("مهمة %d" % i, assignee="عامل")
        page = self.board.list_items(limit=2)
        self.assertEqual(len(page["items"]), 2)
        self.assertTrue(page["has_more"])
        page2 = self.board.list_items(after_item=page["next_after_item"])
        self.assertEqual(len(page2["items"]), 1)
        self.assertNotIn("comments", page["items"][0].get("body", ""))

    def test_review_requires_evidence_and_deps(self):
        a = self.board.add("أ")["id"]
        b = self.board.add("ب", deps=[a])["id"]
        with self.assertRaises(tb.BoardError):
            self.board.transition(b, "doing")
        with self.assertRaises(tb.BoardError):
            self.board.transition(a, "review")
        self.board.transition(a, "review", refs=["art-x@v1"])
        done = self.board.transition(a, "done")
        self.assertEqual(done["dependents_ready"], [b])

    def test_quiet_coordination(self):
        i = self.board.add("م")["id"]
        quiet = self.board.comment(i, "عامل", "تقدم عادي")
        self.assertFalse(quiet["wake_lead"])
        loud = self.board.comment(i, "عامل", "قرار؟",
                                  needs_attention=True)
        self.assertTrue(loud["wake_lead"])
        self.assertFalse(self.board.set_status(i, "جارٍ")["wake_lead"])

    def test_attach_versioned_content_addressed(self):
        i = self.board.add("م")["id"]
        p = os.path.join(self.td.name, "findings.md")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# نتائج\nدليل")
        rec = self.board.attach_file(i, p, caption="قبول",
                                     author="عامل",
                                     allowed_roots=[self.td.name])
        self.assertEqual(rec["version"], 1)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# نتائج v2")
        rec2 = self.board.attach_file(i, p, author="آخر",
                                      artifact_id=rec["artifact_id"])
        self.assertEqual(rec2["version"], 2)
        old = self.board.read_artifact(rec["artifact_id"], version=1)
        self.assertIn("دليل", old["text"])
        self.assertTrue(old["untrusted_evidence"])

    def test_attach_rejects_script_and_outside(self):
        i = self.board.add("م")["id"]
        p = os.path.join(self.td.name, "x.sh")
        with open(p, "w") as fh:
            fh.write("echo hi")
        with self.assertRaises(tb.BoardError):
            self.board.attach_file(i, p)
        q = os.path.join(self.td.name, "ok.md")
        with open(q, "w") as fh:
            fh.write("ok")
        with self.assertRaises(tb.BoardError):
            self.board.attach_file(i, q, allowed_roots=["/nonexistent"])

    def test_comment_paging_oversized_marked(self):
        i = self.board.add("م")["id"]
        self.board.comment(i, "أ", "x" * 30000)
        page = self.board.get_comments(i, budget=1000)
        self.assertTrue(page["comments"][0]["oversized"])
        text = self.board.get_comment_text(i, 1, max_chars=100)
        self.assertTrue(text["has_more"])
        self.assertEqual(text["next_offset"], 100)

    def test_watchdog_suppressed_by_human_decision(self):
        i = self.board.add("م")["id"]
        self.board.transition(i, "doing")
        future = time.time() + 3600
        self.assertEqual(
            self.board.watchdog(now=future)["stalled"], [i])
        self.assertEqual(self.board.watchdog(
            now=future, pending_human_decision=True)["stalled"], [])


class TestRunPolicy(unittest.TestCase):
    def test_attendance_table(self):
        self.assertEqual(rp.attendance_decide(
            "question", "auto")["action"], "auto_answer")
        self.assertEqual(rp.attendance_decide(
            "folder", "auto")["action"], "decline_by_rule")
        self.assertEqual(rp.attendance_decide(
            "approval", "auto")["action"], "refuse_recorded")
        self.assertEqual(rp.attendance_decide(
            "approval", "inbox")["action"], "park_inbox")
        self.assertEqual(rp.attendance_decide(
            "question", "auto", terminal=True)["action"], "ask_human")

    def test_exit_codes_and_retry(self):
        self.assertEqual(rp.exit_code("finished"), 0)
        self.assertEqual(rp.exit_code("interrupted"), 130)
        self.assertFalse(rp.classify_provider_error(
            "401 Unauthorized")["retry"])
        tr = rp.classify_provider_error("connection dropped")
        self.assertTrue(tr["retry"])
        self.assertEqual(tr["waits"][0], 2)

    def test_spill_bounds_and_refs(self):
        with tempfile.TemporaryDirectory() as td:
            r = rp.spill_tool_result("x" * 20000, max_bytes=1000,
                                     out_dir=td)
            self.assertTrue(r["truncated"])
            self.assertTrue(os.path.isfile(r["full_ref"]))
            with open(r["full_ref"], encoding="utf-8") as fh:
                self.assertEqual(len(fh.read()), 20000)

    def test_earned_autonomy_ladder(self):
        with tempfile.TemporaryDirectory() as td:
            ladder = rp.EarnedAutonomy(os.path.join(td, "a.json"),
                                       threshold=3)
            for _ in range(3):
                out = ladder.record("publish", "page", True)
            self.assertIsNotNone(out["proposal"])
            with self.assertRaises(ValueError):
                ladder.activate("publish", "page", human=False)
            ladder.activate("publish", "page", human=True)
            self.assertTrue(ladder.allowed("publish", "page"))
            ladder.record("publish", "page", False)
            self.assertFalse(ladder.allowed("publish", "page"))

    def test_workspace_trust_and_url_allowlist(self):
        roots = [{"path": "/work", "mode": "write"},
                 {"path": "/refs", "mode": "read"}]
        self.assertEqual(rp.workspace_access(
            "/work/a.txt", roots)["access"], "write")
        self.assertEqual(rp.workspace_access(
            "/refs/a.txt", roots)["access"], "read")
        self.assertEqual(rp.workspace_access(
            "/etc/passwd", roots)["access"], "untrusted-readonly")
        self.assertTrue(rp.url_allowed(
            "https://api.example.com/x", ["api.example.com"])["allowed"])
        self.assertFalse(rp.url_allowed(
            "https://evil.example.com/x", ["*.example.com"])["allowed"])

    def test_safe_dir_replace_backup_and_lock(self):
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "src")
            dst = os.path.join(td, "skills", "mine")
            os.makedirs(src)
            os.makedirs(dst)
            with open(os.path.join(src, "SKILL.md"), "w") as fh:
                fh.write("new")
            with open(os.path.join(dst, "old.txt"), "w") as fh:
                fh.write("old")
            with self.assertRaises(ValueError):
                rp.safe_dir_replace(src, dst)
            out = rp.safe_dir_replace(src, dst, replace=True)
            self.assertTrue(os.path.isfile(
                os.path.join(dst, "SKILL.md")))
            self.assertFalse(os.path.exists(
                os.path.join(dst, "old.txt")))
            self.assertTrue(os.path.isfile(
                os.path.join(out["backup"], "old.txt")))

    def test_safe_dir_replace_partial_copy_keeps_original(self):
        # تدقيق 2026-12-20: فشل نسخ جزئي كان يفقد الأصل.
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "src")
            dst = os.path.join(td, "skills", "mine")
            os.makedirs(src)
            os.makedirs(dst)
            with open(os.path.join(src, "ok.txt"), "w") as fh:
                fh.write("new")
            os.symlink(os.path.join(td, "missing"),
                       os.path.join(src, "broken"))
            with open(os.path.join(dst, "orig.txt"), "w") as fh:
                fh.write("orig")
            with self.assertRaises(Exception):
                rp.safe_dir_replace(src, dst, replace=True)
            with open(os.path.join(dst, "orig.txt")) as fh:
                self.assertEqual(fh.read(), "orig")
            self.assertFalse(os.path.exists(
                os.path.join(dst, "ok.txt")))

    def test_turn_summary(self):
        s = rp.turn_summary([
            {"tool": "edit", "effect": "change", "status": "ok"},
            {"tool": "read", "effect": "read", "status": "ok"},
            {"tool": "shell", "effect": "change", "status": "error"}])
        self.assertEqual((s["count"], s["reads"], s["failed"]),
                         (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
