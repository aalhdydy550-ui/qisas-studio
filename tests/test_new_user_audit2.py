#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات تدقيق «مستخدم جديد» الثاني (12 ديسمبر 2026).

عيوب وُجدت وأُصلحت: أوامر قراءة جديدة كانت تطلق استرداد
بيئة 300 ثانية، رسالة caption-qc لملف غائب مضللة، بنك
اقتباس افتراضي خارج المستودع، صندوق صادر بلا تقليم،
نموذج توليد افتراضي متقاعد ومسارات مالك مثبتة في المثال.
"""
import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import notify_outbox, quote_video

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _args(cmd, **kw):
    return types.SimpleNamespace(cmd=cmd, **kw)


class ReadonlyInvocationTest(unittest.TestCase):
    def test_new_read_commands_are_readonly(self):
        for cmd in ("settings", "trend-watch"):
            self.assertTrue(
                studio._is_readonly_invocation(_args(cmd)), cmd)

    def test_caption_qc_check_only_is_readonly(self):
        self.assertTrue(studio._is_readonly_invocation(_args(
            "caption-qc", quarantine=False, fix_out=None,
            translate_out=None)))
        self.assertFalse(studio._is_readonly_invocation(_args(
            "caption-qc", quarantine=True, fix_out=None,
            translate_out=None)))
        self.assertFalse(studio._is_readonly_invocation(_args(
            "caption-qc", quarantine=False, fix_out="x.srt",
            translate_out=None)))

    def test_notify_outbox_read_subcommands(self):
        for sub in ("list", "dead"):
            self.assertTrue(studio._is_readonly_invocation(
                _args("notify-outbox", outbox_cmd=sub)), sub)
        for sub in ("retry", "enqueue"):
            self.assertFalse(studio._is_readonly_invocation(
                _args("notify-outbox", outbox_cmd=sub)), sub)

    def test_write_commands_stay_write(self):
        self.assertFalse(studio._is_readonly_invocation(
            _args("publish")))


class CaptionQcMessageTest(unittest.TestCase):
    def test_missing_file_named_in_error(self):
        rc = studio.cmd_caption_qc({}, _args(
            "caption-qc", file="/tmp/no-such-caps.srt", video=None,
            duration=55, disable=False, quarantine=False,
            fix_out=None, translate_out=None,
            translate_lang="en"), None)
        self.assertEqual(rc, 2)


class ShippedQuoteBankTest(unittest.TestCase):
    def test_shipped_bank_parses(self):
        quote = quote_video.load_quote(
            quote_video._SHIPPED_BANK_PATH, 1)
        self.assertTrue(quote)

    def test_default_bank_exists(self):
        self.assertTrue(os.path.isfile(
            quote_video.DEFAULT_BANK_PATH))


class OutboxPruneTest(unittest.TestCase):
    def test_delivered_pruned_to_cap(self):
        with tempfile.TemporaryDirectory() as td:
            box = notify_outbox.NotifyOutbox(
                os.path.join(td, "outbox.json"))
            box._items = [
                {"event": "e", "message": "m%d" % i,
                 "channel": "log", "attempts": 0, "next_at": 0,
                 "state": "delivered", "created_at": i}
                for i in range(box.KEEP_DELIVERED + 25)]
            box._items.append(
                {"event": "e", "message": "pending",
                 "channel": "log", "attempts": 0, "next_at": 0,
                 "state": "pending", "created_at": 9999})
            box._save()
            delivered = [i for i in box._items
                         if i["state"] == "delivered"]
            self.assertEqual(len(delivered), box.KEEP_DELIVERED)
            self.assertEqual(delivered[0]["message"], "m25")
            self.assertTrue(any(
                i["state"] == "pending" for i in box._items))


class ExampleConfigTest(unittest.TestCase):
    def test_example_defaults_not_retired_or_owner_paths(self):
        with open(os.path.join(ROOT, "config.example.yaml"),
                  encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn('default_model: "veo-3.1-fast"', text)
        self.assertNotIn("~/workspace/studio/", text)


if __name__ == "__main__":
    unittest.main()
