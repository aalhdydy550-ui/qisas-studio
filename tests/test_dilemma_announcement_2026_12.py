#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""إعلان نتيجة المعضلة: قياس تاريخي فقط منذ حذف الصيغة.

المصدر: عدّ 2026-12-14 — صوت جمهور واحد فقط. منذ حذف
«اكتب 1 أو 2» نهائيًا 2026-12-17 (صفر إجابات فيسبوك/يوتيوب)
لا يُحقن أي إعلان معلَّق في كابشن/أول تعليق جديد ولا يُستهلك؛
أداة العدّ/الحالة التاريخية (lib.dilemma_votes) تبقى للماضي.
كل الكتابة في مجلدات مؤقتة وبلا أي نشر حقيقي.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import daily
from lib import dilemma_votes as dv

QUEUE_TEXT = """# طابور قصص

## في الانتظار

4. **العنزة المباركة** — تحتاج جزأين
5. **عجائب الصدقة** — منشور واحد
"""

# سطر عدّ 2026-12-14 الحقيقي كما سيُعلَّق للفيديو التالي.
REAL_LINE = ("سألناكم: الصبر ولا العفة أصعب؟ وصلنا صوت واحد "
             "بس اختار «1» الصبر.")


def _cfg(tmpdir, balance=49):
    queue = os.path.join(tmpdir, "queue.md")
    with open(queue, "w", encoding="utf-8") as f:
        f.write(QUEUE_TEXT)
    return {
        "paths": {
            "queue_file": queue,
            "videos_dir": os.path.join(tmpdir, "videos"),
            "runs_dir": os.path.join(tmpdir, "runs"),
        },
        "publish": {"page_id": "1048148471706586"},
        "veo": {"balance_units": balance},
    }


def _ready(story):
    if story["number"] == 4:
        return True, "anza", "anza-part1", ""
    return False, None, None, "يحتاج تجهيز مشروع"


def _fakes(publish_rc=0, check_passed=True, calls=None):
    def produce_fn(cfg, slug, project, out):
        return 0

    def check_fn(video):
        return {"passed": check_passed, "checks": []}

    def thumbnail_fn(video, hook, out):
        return out

    def publish_fn(cfg, video, title, caption, thumb):
        if calls is not None:
            calls.append(caption)
        return publish_rc

    return produce_fn, check_fn, thumbnail_fn, publish_fn


class TestAnnouncementLineHonesty(unittest.TestCase):
    LABELS = {"1": "الصبر", "2": "العفة"}

    def test_no_votes_no_announcement(self):
        result = dv.tally(["تم", "تم تم"])
        self.assertIsNone(dv.announcement_line(
            result, question="الصبر ولا العفة أصعب؟",
            labels=self.LABELS))

    def test_single_vote_never_claims_majority(self):
        # عدّ 2026-12-14 الحقيقي: صوت واحد «1» على السبابة.
        result = dv.tally(["1", "تم"])
        line = dv.announcement_line(
            result, question="الصبر ولا العفة أصعب؟",
            labels=self.LABELS)
        self.assertEqual(line, REAL_LINE)
        self.assertNotIn("أغلبكم", line)
        self.assertIn("صوت واحد بس", line)
        self.assertNotIn("اكتب 1 أو 2", line)

    def test_small_sample_names_counts_not_winner(self):
        result = dv.tally(["1", "1", "2"])
        line = dv.announcement_line(result, labels=self.LABELS)
        self.assertIn("3 أصوات بس", line)
        self.assertIn("(2 من 3)", line)
        self.assertNotIn("أغلبكم", line)

    def test_tie_announced_as_tie(self):
        result = dv.tally(["1", "2"])
        line = dv.announcement_line(result, labels=self.LABELS)
        self.assertIn("متعادلين", line)
        self.assertNotIn("أغلبكم", line)

    def test_majority_only_with_enough_votes(self):
        result = dv.tally(["2"] * 8 + ["1"] * 4)
        line = dv.announcement_line(result, labels=self.LABELS)
        self.assertIn("أغلبكم اختار «2» العفة: 8 من 12", line)


class TestAnnouncementState(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(
            self.tmp, "runs", dv.ANNOUNCEMENT_FILENAME)

    def test_queue_peek_consume_exactly_once(self):
        self.assertIsNone(dv.peek_announcement(self.path))
        record = dv.queue_announcement(
            self.path, REAL_LINE, source="عدّ 2026-12-14")
        self.assertEqual(record["status"], "pending")
        peeked = dv.peek_announcement(self.path)
        self.assertEqual(peeked["line"], REAL_LINE)
        # القراءة لا تستهلك — التخطيط/التجريبي آمن.
        self.assertIsNotNone(dv.peek_announcement(self.path))
        consumed = dv.consume_announcement(
            self.path, consumed_for="daily morning story 4")
        self.assertEqual(consumed["status"], "consumed")
        self.assertEqual(consumed["consumed_for"],
                         "daily morning story 4")
        self.assertIsNone(dv.peek_announcement(self.path))
        self.assertIsNone(dv.consume_announcement(self.path))

    def test_queue_over_pending_refused(self):
        dv.queue_announcement(self.path, REAL_LINE)
        with self.assertRaises(dv.DilemmaVotesError):
            dv.queue_announcement(self.path, "سطر آخر")
        self.assertEqual(
            dv.peek_announcement(self.path)["line"], REAL_LINE)
        dv.consume_announcement(self.path)
        dv.queue_announcement(self.path, "سطر جديد")
        self.assertEqual(
            dv.peek_announcement(self.path)["line"], "سطر جديد")

    def test_empty_line_refused_and_corrupt_file_raises(self):
        with self.assertRaises(dv.DilemmaVotesError):
            dv.queue_announcement(self.path, "  ")
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{ليس json")
        with self.assertRaises(dv.DilemmaVotesError):
            dv.peek_announcement(self.path)


class TestDailyIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cfg = _cfg(self.tmp)
        self.runs_dir = self.cfg["paths"]["runs_dir"]
        self.path = daily.announcement_path(self.cfg)
        self.assertEqual(
            self.path,
            os.path.join(self.runs_dir, dv.ANNOUNCEMENT_FILENAME))

    def _plan(self, **kw):
        return daily.plan_daily(
            self.cfg, "morning", moral="العبرة هنا",
            question="كنت هتعمل زيه ولا تختار طريق تاني؟",
            ready_fn=_ready, **kw)

    def test_no_pending_no_announcement_anywhere(self):
        plan = self._plan()
        self.assertIsNone(plan["dilemma_announcement"])
        self.assertNotIn("صوت واحد", plan["caption"])
        self.assertNotIn("صوت واحد", plan["first_comment"])

    def test_pending_never_injected_into_new_production(self):
        dv.queue_announcement(self.path, REAL_LINE,
                              source="عدّ 2026-12-14")
        plan = self._plan()
        self.assertIsNone(plan["dilemma_announcement"])
        self.assertEqual(plan["caption"].splitlines()[0],
                         "العنزة المباركة")
        self.assertEqual(plan["first_comment"].splitlines()[0],
                         "«العبرة هنا»")
        for text in (plan["caption"], plan["first_comment"],
                     plan["youtube_description"],
                     daily.format_plan(plan)):
            self.assertNotIn(REAL_LINE, text)
            self.assertNotIn("اكتب 1 أو 2", text)
        # الملف المعلَّق كما هو — لا قراءة إنتاج ولا استهلاك.
        self.assertIsNotNone(dv.peek_announcement(self.path))

    def test_publish_success_does_not_consume_or_inject(self):
        dv.queue_announcement(self.path, REAL_LINE)
        plan = self._plan()
        published = []
        rc, result = daily.execute_daily(
            self.cfg, plan, *_fakes(calls=published),
            runs_dir=self.runs_dir)
        self.assertEqual(rc, 0)
        self.assertNotIn(REAL_LINE, published[0])
        self.assertNotIn("dilemma_announcement", result["steps"])
        self.assertIsNotNone(dv.peek_announcement(self.path))

    def test_publish_failure_keeps_pending(self):
        dv.queue_announcement(self.path, REAL_LINE)
        plan = self._plan()
        rc, result = daily.execute_daily(
            self.cfg, plan, *_fakes(publish_rc=1),
            runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertNotIn("dilemma_announcement", result["steps"])
        self.assertEqual(
            dv.peek_announcement(self.path)["line"], REAL_LINE)

    def test_check_failure_keeps_pending(self):
        dv.queue_announcement(self.path, REAL_LINE)
        plan = self._plan()
        rc, _result = daily.execute_daily(
            self.cfg, plan, *_fakes(check_passed=False),
            runs_dir=self.runs_dir)
        self.assertEqual(rc, 1)
        self.assertIsNotNone(dv.peek_announcement(self.path))

    def test_corrupt_state_ignored_plan_proceeds(self):
        os.makedirs(self.runs_dir, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{تالف")
        plan = self._plan()
        self.assertIsNone(plan["dilemma_announcement"])
        self.assertNotIn("اكتب 1 أو 2", plan["caption"])
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "{تالف")

    def test_ai_caption_no_announcement_on_top(self):
        dv.queue_announcement(self.path, REAL_LINE)

        def ai_fn(task, prompt, **kw):
            text = ("هوك اليوم" if task == "hook"
                    else "جسم كابشن من النموذج يشوّق للقصة")
            return {"text": text, "provider": "fake",
                    "cached": False, "score": {"score": 90}}

        plan = self._plan(ai_fn=ai_fn)
        self.assertEqual(plan["caption_source"], "studio-ai")
        self.assertNotIn(REAL_LINE, plan["caption"])
        self.assertIn("جسم كابشن", plan["caption"])

    def test_long_ai_caption_falls_back_no_announcement(self):
        dv.queue_announcement(self.path, REAL_LINE)

        def ai_fn(task, prompt, **kw):
            text = ("هوك اليوم" if task == "hook"
                    else "تشويق " * 400)
            return {"text": text, "provider": "fake",
                    "cached": False, "score": {"score": 90}}

        plan = self._plan(ai_fn=ai_fn)
        self.assertNotIn(REAL_LINE, plan["caption"])
        self.assertIn("العبرة هنا", plan["caption"])
        self.assertLessEqual(len(plan["caption"]), 1024)

    def test_explicit_path_config_not_injected(self):
        explicit = os.path.join(self.tmp, "elsewhere.json")
        self.cfg["paths"]["dilemma_announcement_file"] = explicit
        self.assertEqual(daily.announcement_path(self.cfg), explicit)
        dv.queue_announcement(explicit, REAL_LINE)
        self.assertNotIn(REAL_LINE, self._plan()["caption"])

if __name__ == "__main__":
    unittest.main()
