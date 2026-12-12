#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات صندوق صادر الإشعارات (نمط مسح Y2A-Auto)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib.notify_outbox import NotifyOutbox


class TestOutbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "outbox.json")
        self.box = NotifyOutbox(self.path, delays_s=(60, 300))

    def tearDown(self):
        self.tmp.cleanup()

    def test_subscription_filter(self):
        added = self.box.enqueue(
            "task_failed", "فشل", ["a", "b"],
            subscriptions={"a": {"task_failed"},
                           "b": {"task_completed"}}, now=0)
        self.assertEqual(added, 1)
        self.assertEqual(self.box.pending()[0]["channel"], "a")

    def test_rich_fallback_to_plain(self):
        self.box.enqueue("task_failed", "فشل", ["a"], now=0)
        calls = []

        def deliver(channel, message, rich):
            calls.append(rich)
            return not rich  # الغني يفشل، العادي ينجح

        counts = self.box.deliver_due(deliver, now=0)
        self.assertEqual(calls, [True, False])
        self.assertEqual(counts["delivered"], 1)

    def test_escalating_retry_then_dead_letter(self):
        self.box.enqueue("task_failed", "فشل", ["a"], now=0)
        never = lambda c, m, r: False
        self.assertEqual(
            self.box.deliver_due(never, now=0)["retried"], 1)
        # قبل حلول الفاصل الأول لا محاولة
        self.assertEqual(
            self.box.deliver_due(never, now=30)["retried"], 0)
        self.assertEqual(
            self.box.deliver_due(never, now=60)["retried"], 1)
        counts = self.box.deliver_due(never, now=60 + 300)
        self.assertEqual(counts["dead"], 1)
        self.assertEqual(len(self.box.dead_letters()), 1)
        self.assertEqual(self.box.pending(), [])

    def test_persistence_across_instances(self):
        self.box.enqueue("task_completed", "تم", ["a"], now=0)
        reopened = NotifyOutbox(self.path, delays_s=(60, 300))
        self.assertEqual(len(reopened.pending()), 1)

    def test_deliver_exception_counts_as_failure(self):
        self.box.enqueue("task_failed", "فشل", ["a"], now=0)

        def boom(c, m, r):
            raise RuntimeError("شبكة")

        counts = self.box.deliver_due(boom, now=0)
        self.assertEqual(counts["retried"], 1)


if __name__ == "__main__":
    unittest.main()
