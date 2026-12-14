#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات إعلان نتيجة المعضلة في الفيديو التالي (مرة واحدة).

المصدر: عدّ 2026-12-14 — صوت جمهور واحد فقط على 6 فيديوهات
(«السبابة الشاهدة»: «1» الصبر مقابل 0 لـ«2»)، فلا «أغلبكم
اختار» مخترعة. الآلية: سطر معلَّق في ملف حالة يقرأه التخطيط
اليومي بلا استهلاك، يظهر في الكابشن وأول تعليق، ويُستهلك
عند نجاح النشر فقط فلا يتكرر كل يوم ولا يضيع عند الفشل.
كل الكتابة في مجلدات مؤقتة وبلا أي نشر حقيقي.
"""
import json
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
             "بس اختار «1» الصبر… لسه مستنيين صوتك في معضلة "
             "النهارده: اكتب 1 أو 2 في تعليق، والنتيجة "
             "هنعلنها أول ما الأصوات تكمل.")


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
        self.assertIn("اكتب 1 أو 2", line)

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

    def test_pending_in_caption_and_first_comment_not_consumed(self):
        dv.queue_announcement(self.path, REAL_LINE,
                              source="عدّ 2026-12-14")
        plan = self._plan()
        caption_lines = plan["caption"].splitlines()
        # معضلة اليوم أول سطر دائمًا، والإعلان في جسم الكابشن.
        self.assertTrue(caption_lines[0].startswith("اكتب 1 أو 2"))
        self.assertIn(REAL_LINE, plan["caption"])
        comment_lines = plan["first_comment"].splitlines()
        self.assertTrue(comment_lines[0].startswith("اكتب 1 أو 2"))
        self.assertEqual(comment_lines[1], REAL_LINE)
        # لا يتسرب لوصف يوتيوب.
        self.assertNotIn(REAL_LINE, plan["youtube_description"])
        # التخطيط (والتجريبي) لا يستهلك: خطة ثانية تراه أيضًا.
        self.assertIsNotNone(dv.peek_announcement(self.path))
        self.assertIn(REAL_LINE, self._plan()["caption"])
        self.assertIn(REAL_LINE, daily.format_plan(plan))

    def test_publish_success_consumes_once(self):
        dv.queue_announcement(self.path, REAL_LINE)
        plan = self._plan()
        published = []
        rc, result = daily.execute_daily(
            self.cfg, plan, *_fakes(calls=published),
            runs_dir=self.runs_dir)
        self.assertEqual(rc, 0)
        self.assertIn(REAL_LINE, published[0])
        step = result["steps"]["dilemma_announcement"]
        self.assertEqual(step["status"], "consumed")
        self.assertIsNone(dv.peek_announcement(self.path))
        # الفيديو التالي بلا إعلان — لا تكرار كل يوم.
        next_plan = self._plan()
        self.assertIsNone(next_plan["dilemma_announcement"])
        self.assertNotIn(REAL_LINE, next_plan["caption"])
        self.assertNotIn(REAL_LINE, next_plan["first_comment"])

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

    def test_corrupt_state_warns_and_plan_proceeds(self):
        os.makedirs(self.runs_dir, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{تالف")
        plan = self._plan()
        self.assertIsNone(plan["dilemma_announcement"])
        self.assertTrue(any("إعلان نتيجة المعضلة لم يُقرأ" in w
                            for w in plan["warnings"]))
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "{تالف")

    def test_ai_caption_keeps_announcement_on_top(self):
        dv.queue_announcement(self.path, REAL_LINE)

        def ai_fn(task, prompt, **kw):
            text = ("هوك اليوم" if task == "hook"
                    else "جسم كابشن من النموذج يشوّق للقصة")
            return {"text": text, "provider": "fake",
                    "cached": False, "score": {"score": 90}}

        plan = self._plan(ai_fn=ai_fn)
        self.assertEqual(plan["caption_source"], "studio-ai")
        self.assertIn(REAL_LINE, plan["caption"])
        self.assertLess(plan["caption"].index(REAL_LINE),
                        plan["caption"].index("جسم كابشن"))

    def test_long_ai_caption_falls_back_keeping_announcement(self):
        dv.queue_announcement(self.path, REAL_LINE)

        def ai_fn(task, prompt, **kw):
            text = ("هوك اليوم" if task == "hook"
                    else "تشويق " * 400)
            return {"text": text, "provider": "fake",
                    "cached": False, "score": {"score": 90}}

        plan = self._plan(ai_fn=ai_fn)
        self.assertIn(REAL_LINE, plan["caption"])
        self.assertIn("العبرة هنا", plan["caption"])
        self.assertLessEqual(len(plan["caption"]), 1024)

    def test_explicit_path_config_wins(self):
        explicit = os.path.join(self.tmp, "elsewhere.json")
        self.cfg["paths"]["dilemma_announcement_file"] = explicit
        self.assertEqual(daily.announcement_path(self.cfg), explicit)
        dv.queue_announcement(explicit, REAL_LINE)
        self.assertIn(REAL_LINE, self._plan()["caption"])


if __name__ == "__main__":
    unittest.main()
