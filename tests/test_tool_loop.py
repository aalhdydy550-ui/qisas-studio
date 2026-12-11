#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انضباط حلقة الأدوات — النمط م3 (تقرير مسح
MCP-SuperAssistant-G، القسم 3 بند 3).

تغطي القواعد الأربع كلًا على حدة (دفعة بطيئة تُنتظر ولا
تُدمج قبل اكتمالها، تكرار ``call_id`` مرفوض، نتيجة قديمة
بعد تبديل سياق مرفوضة عند التطبيق، إعادة تشغيل تاريخ
مرفوضة افتراضيًا ومسموحة بـ ``replay=True``)، ودفعة سعيدة
كاملة، ودفعة بمهلة منتهية. كل اختبار حتمي بلا شبكة وبلا
خيوط وبلا ملفات — الساعة وهمية قابلة للتقدم يدويًا.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import tool_loop
from lib.tool_loop import (
    BatchIncomplete,
    BatchTimeout,
    DuplicateCall,
    ReplayBlocked,
    StaleResult,
    ToolLoop,
    ToolLoopError,
)


class FakeClock:
    """ساعة وهمية حتمية: تبدأ من 0 وتتقدم يدويًا."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class TestToolLoopHappyPath(unittest.TestCase):
    """دفعة سعيدة كاملة + عمليات مرفوضة على المجهول."""

    def test_full_batch_merges_in_registration_order(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1", tool="read")
        loop.register("b1", "c2", tool="write")
        loop.complete("b1", "c1", "نتيجة القراءة")
        loop.complete("b1", "c2", "نتيجة الكتابة")
        merged = loop.merged_result("b1")
        self.assertEqual(merged, {"c1": "نتيجة القراءة",
                                  "c2": "نتيجة الكتابة"})
        self.assertEqual(list(merged), ["c1", "c2"])
        self.assertEqual(loop.batch_status("b1"), "merged")
        # قراءة مكررة للنتيجة المدموجة ترجع النسخة نفسها.
        self.assertEqual(loop.merged_result("b1"), merged)

    def test_empty_batch_merges_to_empty_dict(self):
        loop = ToolLoop()
        loop.begin_batch("b-empty")
        self.assertEqual(loop.merged_result("b-empty"), {})

    def test_apply_result_once_then_returns_stored_result(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.complete("b1", "c1", 42)
        self.assertEqual(loop.apply_result("b1", "c1"), 42)
        # تطبيق النتيجة نفسها مرتين مرفوض — تنفيذ مكرر.
        with self.assertRaises(DuplicateCall):
            loop.apply_result("b1", "c1")

    def test_unknown_batch_and_call_raise(self):
        loop = ToolLoop()
        with self.assertRaises(ToolLoopError):
            loop.register("غائبة", "c1")
        with self.assertRaises(ToolLoopError):
            loop.merged_result("غائبة")
        loop.begin_batch("b1")
        with self.assertRaises(ToolLoopError):
            loop.complete("b1", "c-غائب", "x")
        with self.assertRaises(ToolLoopError):
            loop.apply_result("b1", "c-غائب")
        # معرّف دفعة مكرر مرفوض.
        with self.assertRaises(ToolLoopError):
            loop.begin_batch("b1")

    def test_apply_before_complete_rejected(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        with self.assertRaises(ToolLoopError):
            loop.apply_result("b1", "c1")


class TestToolLoopWaitForSlowBatch(unittest.TestCase):
    """القاعدة 1: انتظار الدفعة كاملة بما فيها البطيء."""

    def test_merged_before_complete_names_pending(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.register("b1", "c2")
        loop.complete("b1", "c1", "تم")
        with self.assertRaises(BatchIncomplete) as ctx:
            loop.merged_result("b1")
        self.assertEqual(ctx.exception.pending, ["c2"])
        self.assertIn("c2", str(ctx.exception))
        self.assertEqual(loop.pending_calls("b1"), ["c2"])

    def test_slow_call_is_waited_not_dropped(self):
        clock = FakeClock()
        loop = ToolLoop(clock=clock)
        loop.begin_batch("b1")
        loop.register("b1", "c-slow")
        loop.register("b1", "c-fast")
        loop.complete("b1", "c-fast", "سريع")
        # بعد 61 ثانية: البطيء معلّق ومعروف كبطيء — ولا دمج.
        clock.advance(61)
        self.assertEqual(loop.slow_pending("b1"), ["c-slow"])
        with self.assertRaises(BatchIncomplete) as ctx:
            loop.merged_result("b1")
        self.assertEqual(ctx.exception.pending, ["c-slow"])
        # عند اكتماله أخيرًا يُدمج مع السريع في رد واحد.
        loop.complete("b1", "c-slow", "بطيء أخيرًا")
        self.assertEqual(loop.merged_result("b1"),
                         {"c-slow": "بطيء أخيرًا",
                          "c-fast": "سريع"})

    def test_slow_threshold_is_sixty_seconds(self):
        clock = FakeClock()
        loop = ToolLoop(clock=clock)
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        clock.advance(60)
        self.assertEqual(loop.slow_pending("b1"), [])
        clock.advance(1)
        self.assertEqual(loop.slow_pending("b1"), ["c1"])


class TestToolLoopDuplicateCall(unittest.TestCase):
    """القاعدة 2: منع التكرار."""

    def test_same_call_id_twice_in_batch_rejected(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        with self.assertRaises(DuplicateCall) as ctx:
            loop.register("b1", "c1")
        self.assertEqual(ctx.exception.call_id, "c1")
        self.assertEqual(ctx.exception.batch_id, "b1")

    def test_same_call_id_pending_in_another_batch_rejected(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.begin_batch("b2")
        loop.register("b1", "c1")
        with self.assertRaises(DuplicateCall):
            loop.register("b2", "c1")

    def test_completing_twice_rejected(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.complete("b1", "c1", "أولى")
        with self.assertRaises(DuplicateCall):
            loop.complete("b1", "c1", "ثانية")


class TestToolLoopStaleOnContextSwitch(unittest.TestCase):
    """القاعدة 3: إلغاء النتائج القديمة عند تبديل السياق."""

    def test_apply_stale_result_rejected_after_switch(self):
        loop = ToolLoop(context_id="محادثة-أ")
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.complete("b1", "c1", "نتيجة قديمة")
        stale = loop.switch_context("محادثة-ب")
        self.assertEqual(stale, ["b1"])
        self.assertEqual(loop.current_context, "محادثة-ب")
        with self.assertRaises(StaleResult) as ctx:
            loop.apply_result("b1", "c1")
        self.assertEqual(ctx.exception.call_id, "c1")
        self.assertEqual(ctx.exception.context_id, "محادثة-أ")
        self.assertEqual(loop.batch_status("b1"), "stale")

    def test_late_complete_and_merge_on_stale_batch_rejected(self):
        loop = ToolLoop(context_id="أ")
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.switch_context("ب")
        with self.assertRaises(StaleResult):
            loop.complete("b1", "c1", "متأخرة")
        with self.assertRaises(StaleResult):
            loop.merged_result("b1")
        with self.assertRaises(StaleResult):
            loop.register("b1", "c2")

    def test_switch_to_same_context_is_noop(self):
        loop = ToolLoop(context_id="أ")
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        self.assertEqual(loop.switch_context("أ"), [])
        loop.complete("b1", "c1", "تم")
        self.assertEqual(loop.merged_result("b1"), {"c1": "تم"})

    def test_new_context_batches_work_after_switch(self):
        loop = ToolLoop(context_id="أ")
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.switch_context("ب")
        loop.begin_batch("b2")
        loop.register("b2", "c2")
        loop.complete("b2", "c2", "جديدة")
        self.assertEqual(loop.merged_result("b2"), {"c2": "جديدة"})


class TestToolLoopReplayHistory(unittest.TestCase):
    """القاعدة 4: حظر إعادة تشغيل التاريخ."""

    def test_replay_from_completed_batch_blocked_by_default(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.complete("b1", "c1", "تم")
        loop.merged_result("b1")
        loop.begin_batch("b2")
        with self.assertRaises(ReplayBlocked) as ctx:
            loop.register("b2", "c1")
        self.assertEqual(ctx.exception.call_id, "c1")

    def test_replay_from_completed_batch_allowed_with_flag(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.complete("b1", "c1", "قديمة")
        loop.merged_result("b1")
        loop.begin_batch("b2")
        loop.register("b2", "c1", replay=True)
        loop.complete("b2", "c1", "جديدة")
        self.assertEqual(loop.merged_result("b2"), {"c1": "جديدة"})

    def test_replay_from_cancelled_batch_blocked(self):
        loop = ToolLoop()
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.register("b1", "c2")
        cancelled = loop.cancel_batch("b1")
        self.assertEqual(cancelled, ["c1", "c2"])
        self.assertEqual(loop.batch_status("b1"), "cancelled")
        with self.assertRaises(ToolLoopError):
            loop.merged_result("b1")
        loop.begin_batch("b2")
        with self.assertRaises(ReplayBlocked):
            loop.register("b2", "c1")
        # صراحةً مسموح.
        loop.register("b2", "c1", replay=True)
        loop.complete("b2", "c1", "أُعيد تشغيلها صراحةً")
        self.assertEqual(loop.merged_result("b2"),
                         {"c1": "أُعيد تشغيلها صراحةً"})

    def test_replay_from_stale_batch_blocked(self):
        loop = ToolLoop(context_id="أ")
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        loop.switch_context("ب")
        loop.begin_batch("b2")
        with self.assertRaises(ReplayBlocked):
            loop.register("b2", "c1")
        loop.register("b2", "c1", replay=True)
        loop.complete("b2", "c1", "أُعيد صراحةً")
        self.assertEqual(loop.merged_result("b2"), {"c1": "أُعيد صراحةً"})


class TestToolLoopTimeout(unittest.TestCase):
    """المهلة: إبلاغ صريح بانتهائها بلا نتائج مخترعة."""

    def test_timeout_reported_and_batch_stays_pending(self):
        clock = FakeClock()
        loop = ToolLoop(clock=clock)
        loop.begin_batch("b1", timeout=10)
        loop.register("b1", "c1")
        loop.register("b1", "c2")
        loop.complete("b1", "c1", "تم")
        # قبل المهلة: غير مكتملة لا منتهية.
        clock.advance(9)
        self.assertFalse(loop.is_expired("b1"))
        with self.assertRaises(BatchIncomplete):
            loop.merged_result("b1")
        # عند المهلة: إبلاغ صريح بأسماء المعلّقة.
        clock.advance(1)
        self.assertTrue(loop.is_expired("b1"))
        with self.assertRaises(BatchTimeout) as ctx:
            loop.merged_result("b1")
        self.assertEqual(ctx.exception.pending, ["c2"])
        # المهلة لا تخترع نتائج ولا تلغي الدفعة: إكمالها
        # بعدها ما زال ممكنًا والدمج صحيح.
        self.assertEqual(loop.pending_calls("b1"), ["c2"])
        loop.complete("b1", "c2", "متأخرة لكن حقيقية")
        self.assertEqual(loop.merged_result("b1"),
                         {"c1": "تم", "c2": "متأخرة لكن حقيقية"})

    def test_zero_timeout_expires_immediately(self):
        clock = FakeClock()
        loop = ToolLoop(clock=clock)
        loop.begin_batch("b1", timeout=0)
        loop.register("b1", "c1")
        with self.assertRaises(BatchTimeout):
            loop.merged_result("b1")

    def test_no_timeout_means_unbounded_wait(self):
        clock = FakeClock()
        loop = ToolLoop(clock=clock)
        loop.begin_batch("b1")
        loop.register("b1", "c1")
        clock.advance(3600)
        self.assertFalse(loop.is_expired("b1"))
        with self.assertRaises(BatchIncomplete):
            loop.merged_result("b1")

    def test_invalid_timeout_rejected(self):
        loop = ToolLoop()
        with self.assertRaises(ToolLoopError):
            loop.begin_batch("b1", timeout=-1)
        with self.assertRaises(ToolLoopError):
            loop.begin_batch("b1", timeout="عشر ثوانٍ")


if __name__ == "__main__":
    unittest.main()
