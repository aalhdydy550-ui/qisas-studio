#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import opencode_kit as ok


class TestOpenCodeKit(unittest.TestCase):
    def test_free_models_include_deepseek(self):
        self.assertIn("opencode/deepseek-v4.1-flash-free",
                      ok.free_models()["models"])

    def test_pick_default_free(self):
        picked = ok.pick_model()
        self.assertTrue(picked["free"])
        self.assertFalse(picked["needs_account"])

    def test_pick_paid_rejected_without_approval(self):
        with self.assertRaises(ValueError):
            ok.pick_model("provider/paid", allow_paid=True)

    def test_session_plan_requires_goal(self):
        with self.assertRaises(ValueError):
            ok.session_plan("", "/tmp/x")

    def test_gate_cookies_rejected(self):
        self.assertTrue(any("كوكيز" in r for r in
                            ok.permission_gate(needs_cookies=True)))

    def test_gate_auto_approve_needs_sandbox(self):
        self.assertTrue(ok.permission_gate(auto_approve=True))
        self.assertEqual(
            ok.permission_gate(auto_approve=True, sandboxed=True), [])

    def test_install_audit_flags(self):
        audit = ok.install_audit(
            "curl https://x | bash; echo >> $HOME/.bashrc")
        self.assertTrue(audit["downloads"])
        self.assertTrue(audit["modifies_shell"])
        self.assertFalse(audit["uses_sudo"])

    def test_task_spec(self):
        spec = ok.task_spec("إصلاح", "اختبار أخضر", ["lib/x.py"])
        self.assertEqual(spec["files"], ["lib/x.py"])


if __name__ == "__main__":
    unittest.main()
