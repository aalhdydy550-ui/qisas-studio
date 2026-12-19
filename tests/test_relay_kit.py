#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات relay-kit — أنماط مسح xsser/agx من الصفر."""
import base64
import hashlib
import hmac
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import relay_kit as rk  # noqa: E402

SECRET = "test-secret-not-real"


class TokenTest(unittest.TestCase):
    def test_mint_verify_roundtrip(self):
        token, payload = rk.mint_token(SECRET, now=1000)
        result = rk.verify_token(SECRET, token, now=1100)
        self.assertTrue(result["ok"])
        self.assertEqual(result["payload"]["jti"], payload["jti"])

    def test_expired_and_tampered_and_wrong_secret(self):
        token, _ = rk.mint_token(SECRET, ttl=60, now=1000)
        self.assertFalse(rk.verify_token(SECRET, token, now=2000)["ok"])
        self.assertFalse(rk.verify_token("other", token, now=1001)["ok"])
        bad = token[:-2] + "aa"
        self.assertFalse(rk.verify_token(SECRET, bad, now=1001)["ok"])

    def test_scope_cidr_revoked(self):
        token, payload = rk.mint_token(
            SECRET, scope="readonly", cidr="100.64.0.0/10", now=1000)
        self.assertFalse(rk.verify_token(
            SECRET, token, need="write", client_ip="100.70.1.2",
            now=1001)["ok"])
        self.assertFalse(rk.verify_token(
            SECRET, token, client_ip="8.8.8.8", now=1001)["ok"])
        self.assertFalse(rk.verify_token(
            SECRET, token, client_ip="100.70.1.2",
            revoked=[payload["jti"]], now=1001)["ok"])
        self.assertTrue(rk.verify_token(
            SECRET, token, client_ip="100.70.1.2", now=1001)["ok"])

    def test_master_key_banned_in_url_and_ttl_cap(self):
        self.assertFalse(rk.verify_token(
            SECRET, SECRET, in_url=True)["ok"])
        with self.assertRaises(rk.RelayError):
            rk.mint_token(SECRET, ttl=rk.MAX_TTL + 1)
        with self.assertRaises(rk.RelayError):
            rk.mint_token("")


def _forge(secret, payload):
    """توكن موقّع يدويًا بحمولة اختيارية (لاختبار الحالات
    التي يرفض mint_token إصدارها أصلًا)."""
    body = base64.urlsafe_b64encode(
        json.dumps(payload, sort_keys=True).encode()
    ).rstrip(b"=").decode()
    sig = hmac.new(secret.encode(), body.encode(),
                   hashlib.sha256).digest()
    return "rk1." + body + "." + base64.urlsafe_b64encode(
        sig).rstrip(b"=").decode()


class TokenFailClosedTest(unittest.TestCase):
    """انحدار: سر فارغ وexp غير منتهٍ وttl bool لا تمر أبدًا."""

    def test_verify_rejects_empty_secret_even_for_forged_token(self):
        # توكن موقّع بالمفتاح الفارغ نفسه — كان يمر قبل الإصلاح.
        forged = _forge("", {"scope": "write", "iat": 1000,
                             "exp": 9999999999, "jti": "x"})
        for empty in ("", None, 0, False):
            self.assertFalse(
                rk.verify_token(empty, forged, need="write",
                                now=1100)["ok"], empty)
        token, _ = rk.mint_token(SECRET, now=1000)
        self.assertFalse(rk.verify_token("", token, now=1100)["ok"])
        with self.assertRaises(rk.RelayError):
            rk.mint_token(None)

    def test_verify_rejects_non_finite_or_bool_exp(self):
        for exp in (math.nan, math.inf, -math.inf, True, "9999",
                    None):
            forged = _forge(SECRET, {"scope": "readonly",
                                     "iat": 1000, "exp": exp,
                                     "jti": "x"})
            self.assertFalse(
                rk.verify_token(SECRET, forged, now=1100)["ok"], exp)
        # exp عدد صحيح سليم ما زال يمر.
        good = _forge(SECRET, {"scope": "readonly", "iat": 1000,
                               "exp": 2000, "jti": "x"})
        self.assertTrue(rk.verify_token(SECRET, good, now=1100)["ok"])

    def test_mint_rejects_bool_ttl(self):
        for ttl in (True, False, math.nan, math.inf, "60", None):
            with self.assertRaises(rk.RelayError, msg=repr(ttl)):
                rk.mint_token(SECRET, ttl=ttl, now=1000)


class GuardTest(unittest.TestCase):
    def test_origin(self):
        self.assertTrue(rk.origin_decision("")["ok"])
        self.assertTrue(rk.origin_decision(
            "https://box.tail123.ts.net")["ok"])
        self.assertFalse(rk.origin_decision(
            "https://evil.example.com")["ok"])

    def test_fail_ban(self):
        ban = rk.FailBan(limit=3, ban_seconds=900)
        self.assertFalse(ban.record_failure("1.2.3.4", now=0)["banned"])
        ban.record_failure("1.2.3.4", now=1)
        self.assertTrue(ban.record_failure("1.2.3.4", now=2)["banned"])
        self.assertTrue(ban.is_banned("1.2.3.4", now=100))
        self.assertFalse(ban.is_banned("1.2.3.4", now=2000))


class TaskPollTest(unittest.TestCase):
    def test_approval_gate(self):
        self.assertEqual(rk.task_transition("queued", "start"),
                         "running")
        self.assertEqual(rk.task_transition("running", "ask"),
                         "needs_approval")
        with self.assertRaises(rk.RelayError):
            rk.task_transition("needs_approval", "approve")
        self.assertEqual(rk.task_transition(
            "needs_approval", "approve", user_confirmed=True),
            "running")
        with self.assertRaises(rk.RelayError):
            rk.task_transition("done", "start")

    def test_poll_plan_backoff_and_saving(self):
        plan = rk.poll_plan(minutes=30)
        sched = plan["schedule_seconds"]
        self.assertEqual(sched[:4], [0, 5, 15, 35])
        self.assertLess(plan["polls"], 60)
        self.assertEqual(plan["relay_tokens"], 0)
        self.assertEqual(plan["saved_tokens"], plan["main_tokens"])


class ExpandConfigTest(unittest.TestCase):
    def test_expand_local_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "note.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("محتوى")
            out = rk.expand_at_files("اقرأ @" + path, roots=(tmp,))
            self.assertIn("محتوى", out)
            with self.assertRaises(rk.RelayError):
                rk.expand_at_files("@" + path, roots=(tmp,),
                                   remote=True)
            with self.assertRaises(rk.RelayError):
                rk.expand_at_files("@/etc/passwd", roots=(tmp,))

    def test_merge_preserves_and_remove_undoes(self):
        config = {"theme": "dark",
                  "mcpServers": {"other": {"command": "x"}}}
        merged, replaced = rk.merge_mcp_config(
            config, "studio", {"command": "studio.py", "args": []})
        self.assertFalse(replaced)
        self.assertEqual(merged["theme"], "dark")
        self.assertIn("other", merged["mcpServers"])
        self.assertNotIn("studio", config["mcpServers"])
        cleaned, existed = rk.remove_mcp_config(merged, "studio")
        self.assertTrue(existed)
        self.assertEqual(cleaned, config)


class TextTranslateTest(unittest.TestCase):
    def test_code_block(self):
        text = "قبل\n```python\nprint(1)\n```\nوسط\n```\nثانٍ\n```"
        self.assertEqual(rk.code_block(text, 1), "print(1)")
        self.assertEqual(rk.code_block(text, 2), "ثانٍ")
        with self.assertRaises(rk.RelayError):
            rk.code_block(text, 3)

    def test_translate_three_protocols(self):
        out, unmapped = rk.translate_request(
            {"model": "m", "messages": [], "max_tokens": 9,
             "reasoning_content": "r", "custom": 1},
            "openai", "gemini")
        self.assertEqual(out["contents"], [])
        self.assertEqual(out["maxOutputTokens"], 9)
        self.assertEqual(out["thought"], "r")
        self.assertEqual(unmapped, ["custom"])
        back, _ = rk.translate_request(out, "gemini", "anthropic")
        self.assertEqual(back["messages"], [])
        self.assertEqual(back["thinking"], "r")
        with self.assertRaises(rk.RelayError):
            rk.translate_request({}, "openai", "nope")


class CliTest(unittest.TestCase):
    def test_main_poll_and_token(self):
        os.environ["QISAS_RELAY_SECRET"] = SECRET
        try:
            self.assertEqual(rk.main(["poll-plan", "--minutes", "5"]), 0)
            self.assertEqual(rk.main(["token-mint", "--ttl", "60"]), 0)
            self.assertEqual(rk.main(["origin-check",
                                      "https://evil.example.com"]), 1)
            self.assertEqual(rk.main(["task-state", "needs_approval",
                                      "approve"]), 2)
        finally:
            os.environ.pop("QISAS_RELAY_SECRET", None)

    def test_config_merge_write_600(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "mcp.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"mcpServers": {}}, fh)
            self.assertEqual(rk.main([
                "config-merge", path, "--name", "studio",
                "--command", "studio.py", "--write"]), 0)
            self.assertEqual(oct(os.stat(path).st_mode)[-3:], "600")
            with open(path, encoding="utf-8") as fh:
                self.assertIn("studio", json.load(fh)["mcpServers"])


if __name__ == "__main__":
    unittest.main()
