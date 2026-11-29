#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات فرز التعليقات — جولة Ibrahim (v0.1.67، المرحلة 4).

معزولة: جالبان وهميان ومصنّف وهمي يُحقنان في الدوال — بلا شبكة
أبدًا، وبلا قراءة ملفات خارج الشجرة (قائمة المشاهدات وملف
المراجعة في مجلد مؤقت).
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import comment_triage


class FakeProc:
    """مخرجات عملية وهمية (returncode/stdout/stderr)."""

    def __init__(self, stdout="", returncode=0, stderr=""):
        self.stdout = stdout
        self.returncode = returncode
        self.stderr = stderr


def _fb_payload(comments):
    return json.dumps({"data": comments}, ensure_ascii=False)


def _fb_comment(comment_id, text, sender="أحمد", created=1700000000):
    return {"id": comment_id, "text": text, "author_name": sender,
            "created_time": created,
            "comment_url": "https://facebook.com/comment/%s" % comment_id,
            "reply_count": 0}


def _yt_payload(comments):
    inner = json.dumps({"comments": comments}, ensure_ascii=False)
    return json.dumps({"isError": False,
                       "content": [{"type": "text", "text": inner}]},
                      ensure_ascii=False)


def _yt_comment(comment_id, text, sender="سارة"):
    return {"id": comment_id, "text": text,
            "authorDisplayName": sender,
            "publishedAt": "2026-11-29T10:00:00Z"}


def _fake_triage(items, client=None):
    """مصنّف وهمي: يحدد النوع من نص التعليق (بلا نموذج)."""
    results = []
    for item in items:
        text = item.get("text") or ""
        if "سبام" in text or "http" in text and "اربح" in text:
            kind, decision = "سبام", "تخطٍّ"
        elif "رعاية" in text:
            kind, decision = "أخرى", "مهم"
        elif "رائع" in text or "جميل" in text:
            kind, decision = "مدح", "تخطٍّ"
        elif "متى" in text or "؟" in text:
            kind, decision = "سؤال", "يحتاج ردًا"
        else:
            kind, decision = "أخرى", "يحتاج ردًا"
        results.append({
            "id": item.get("id"), "status": decision,
            "reading": {"sender": item.get("sender"),
                        "request": text[:20], "deadline": None,
                        "amount": None, "awaits_reply": True,
                        "kind": kind},
            "decision": decision, "reason": "وهمي"})
    return results


class TestFacebookFetch(unittest.TestCase):
    def test_parses_comments(self):
        run = lambda cmd, **kw: FakeProc(_fb_payload([
            _fb_comment("c1", "متى الجزء الثاني؟"),
            _fb_comment("c2", "رائع جدًا"),
        ]))
        comments, errors = comment_triage.fetch_facebook_comments(
            ["p1"], run=run)
        self.assertEqual(errors, [])
        self.assertEqual(len(comments), 2)
        self.assertEqual(comments[0]["id"], "facebook:c1")
        self.assertEqual(comments[0]["platform"], "facebook")
        self.assertEqual(comments[0]["sender"], "أحمد")
        self.assertEqual(comments[1]["text"], "رائع جدًا")

    def test_bad_json_reports_arabic_error(self):
        run = lambda cmd, **kw: FakeProc("ليس JSON")
        comments, errors = comment_triage.fetch_facebook_comments(
            ["p1"], run=run)
        self.assertEqual(comments, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("JSON", errors[0])

    def test_nonzero_exit_reports_arabic_error(self):
        run = lambda cmd, **kw: FakeProc("", returncode=1,
                                         stderr="boom")
        comments, errors = comment_triage.fetch_facebook_comments(
            ["p1"], run=run)
        self.assertEqual(comments, [])
        self.assertIn("فشل قراءة", errors[0])


class TestYoutubeFetch(unittest.TestCase):
    def test_parses_comments(self):
        run = lambda cmd, **kw: FakeProc(_yt_payload([
            _yt_comment("y1", "متى الجزء الثاني؟"),
        ]))
        comments, errors = comment_triage.fetch_youtube_comments(
            ["v1"], run=run)
        self.assertEqual(errors, [])
        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0]["id"], "youtube:y1")
        self.assertEqual(comments[0]["platform"], "youtube")
        self.assertEqual(comments[0]["sender"], "سارة")

    def test_allowlist_refusal_reports_arabic_error(self):
        run = lambda cmd, **kw: FakeProc(
            "", returncode=2,
            stderr="refused: tool 'youtube_list_comments' is not "
                   "in ALLOWED_TOOLS")
        comments, errors = comment_triage.fetch_youtube_comments(
            ["v1"], run=run)
        self.assertEqual(comments, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("ALLOWED_TOOLS", errors[0])
        self.assertIn("youtube_list_comments", errors[0])


class TestSeenList(unittest.TestCase):
    def test_second_run_finds_zero_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            comments = [{"id": "facebook:c1", "text": "أ"},
                        {"id": "facebook:c2", "text": "ب"}]
            seen_path = os.path.join(tmp, "seen.json")
            seen = comment_triage.load_seen(seen_path)
            new, updated = comment_triage.filter_new(comments, seen)
            self.assertEqual(len(new), 2)
            comment_triage.save_seen(seen_path, updated)
            seen2 = comment_triage.load_seen(seen_path)
            new2, _ = comment_triage.filter_new(comments, seen2)
            self.assertEqual(new2, [])

    def test_load_seen_missing_file_is_empty(self):
        self.assertEqual(comment_triage.load_seen("/tmp/لا-يوجد.json"),
                         set())


class TestClassifyCallsRealTriage(unittest.TestCase):
    def test_spy_proves_inbox_triage_triage_is_called(self):
        comments = [{"id": "facebook:c1", "text": "متى الجزء الثاني؟",
                     "sender": "أحمد", "platform": "facebook"}]
        calls = []

        def spy(items, client=None):
            calls.append(list(items))
            return _fake_triage(items, client=client)

        with mock.patch.object(comment_triage.inbox_triage, "triage",
                               spy):
            classified = comment_triage.classify_comments(comments)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0]["id"], "facebook:c1")
        self.assertEqual(classified[0]["category"],
                         comment_triage.CATEGORY_QUESTION)

    def test_category_mapping_four_categories(self):
        comments = [
            {"id": "a", "text": "متى الجزء الثاني؟",
             "sender": "أ", "platform": "facebook"},
            {"id": "b", "text": "رائع جدًا", "sender": "ب",
             "platform": "facebook"},
            {"id": "c", "text": "سبام اربح http://x.test",
             "sender": "ج", "platform": "facebook"},
            {"id": "d", "text": "عرض رعاية لقناتك",
             "sender": "د", "platform": "facebook"},
        ]
        classified = comment_triage.classify_comments(
            comments, triage_fn=_fake_triage)
        by_id = {c["comment"]["id"]: c["category"] for c in classified}
        self.assertEqual(by_id["a"], comment_triage.CATEGORY_QUESTION)
        self.assertEqual(by_id["b"], comment_triage.CATEGORY_PRAISE)
        self.assertEqual(by_id["c"], comment_triage.CATEGORY_SPAM)
        self.assertEqual(by_id["d"], comment_triage.CATEGORY_COMMERCIAL)

    def test_deferred_item_stays_in_review(self):
        def deferred_triage(items, client=None):
            return [{"id": items[0]["id"], "status": "deferred",
                     "reading": None, "decision": None,
                     "reason": "تعذّر الفرز"}]

        classified = comment_triage.classify_comments(
            [{"id": "a", "text": "نص", "sender": "أ",
              "platform": "facebook"}],
            triage_fn=deferred_triage)
        self.assertEqual(classified[0]["status"], "deferred")
        review = comment_triage.build_review(classified,
                                             review_date="2026-11-29")
        self.assertIn("مؤجلة للفحص التالي", review)


class TestReviewFile(unittest.TestCase):
    def _classified(self, count):
        out = []
        for i in range(count):
            out.append({
                "comment": {"id": "facebook:c%d" % i,
                            "platform": "facebook",
                            "text": "متى الجزء الثاني؟ %d" % i,
                            "sender": "سائل %d" % i,
                            "created_time": 1700000000 + i,
                            "url": ""},
                "category": comment_triage.CATEGORY_QUESTION,
                "status": "يحتاج ردًا", "reason": "",
                "reading": None})
        out.append({
            "comment": {"id": "facebook:spam1", "platform": "facebook",
                        "text": "اربح http://x.test", "sender": "مجهول",
                        "created_time": 1700000000, "url": ""},
            "category": comment_triage.CATEGORY_SPAM,
            "status": "تخطٍّ", "reason": "", "reading": None})
        return out

    def test_top_ten_drafts_and_spam_separate(self):
        review = comment_triage.build_review(
            self._classified(12), review_date="2026-11-29")
        self.assertIn("# مراجعة تعليقات الصباح — 2026-11-29", review)
        self.assertIn("## أهم 10 تعليقات", review)
        # أهم 10 فقط (الأحدث أولًا): الأقدم — سائل 0 وسائل 1 — لا يظهران.
        self.assertEqual(review.count("### "), 10)
        self.assertNotIn("سائل 0 (", review)
        self.assertNotIn("سائل 1 (", review)
        # مسودة رد لكل من العشرة.
        self.assertEqual(review.count("مسودة الرد المقترحة:**"), 10)
        # السبام في قسم منفصل لا في قائمة الأهم.
        spam_section = review.split("## سبام — للحذف اليدوي")[1]
        self.assertIn("اربح http://x.test", spam_section)
        top_section = review.split("## سبام — للحذف اليدوي")[0]
        self.assertNotIn("اربح http://x.test", top_section)
        # قاعدة الحوكمة مكتوبة في الملف نفسه.
        self.assertIn("لا رد تلقائي ولا حذف تلقائي", review)

    def test_spam_has_no_draft(self):
        item = {"comment": {"id": "facebook:s", "platform": "facebook",
                            "text": "سبام", "sender": "مجهول",
                            "created_time": 1, "url": ""},
                "category": comment_triage.CATEGORY_SPAM,
                "status": "تخطٍّ", "reason": "", "reading": None}
        self.assertEqual(comment_triage.draft_reply(item), "")

    def test_empty_review_states_no_new_comments(self):
        review = comment_triage.build_review([], review_date="2026-11-29")
        self.assertIn("لا تعليقات جديدة تحتاج ردًا اليوم.", review)
        self.assertIn("لا سبام جديد اليوم.", review)


class TestRunTriageEndToEnd(unittest.TestCase):
    def test_full_cycle_and_second_run_zero_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            fb_run = lambda cmd, **kw: FakeProc(_fb_payload([
                _fb_comment("c1", "متى الجزء الثاني؟"),
                _fb_comment("c2", "رائع جدًا"),
            ]))
            yt_run = lambda cmd, **kw: FakeProc(_yt_payload([
                _yt_comment("y1", "عرض رعاية لقناتك"),
            ]))
            first = comment_triage.run_triage(
                post_ids=["p1"], video_ids=["v1"], runs_dir=tmp,
                review_date="2026-11-29", triage_fn=_fake_triage,
                facebook_run=fb_run, youtube_run=yt_run)
            self.assertEqual(first["fetched"], 3)
            self.assertEqual(first["new"], 3)
            self.assertEqual(first["by_category"]
                             [comment_triage.CATEGORY_QUESTION], 1)
            self.assertEqual(first["by_category"]
                             [comment_triage.CATEGORY_PRAISE], 1)
            self.assertEqual(first["by_category"]
                             [comment_triage.CATEGORY_COMMERCIAL], 1)
            self.assertTrue(os.path.exists(first["review_path"]))
            self.assertTrue(os.path.exists(first["seen_path"]))
            with open(first["review_path"], encoding="utf-8") as handle:
                review = handle.read()
            self.assertIn("## أهم 3 تعليقات", review)
            second = comment_triage.run_triage(
                post_ids=["p1"], video_ids=["v1"], runs_dir=tmp,
                review_date="2026-11-29", triage_fn=_fake_triage,
                facebook_run=fb_run, youtube_run=yt_run)
            self.assertEqual(second["fetched"], 3)
            self.assertEqual(second["new"], 0)
            self.assertEqual(second["classified"], 0)

    def test_no_targets_raises_arabic_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(comment_triage.CommentTriageError) \
                    as ctx:
                comment_triage.run_triage(runs_dir=tmp)
            self.assertIn("لا توجد منشورات", str(ctx.exception))


class TestNoSendOrDelete(unittest.TestCase):
    def test_module_contains_no_send_or_delete_call(self):
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "lib", "comment_triage.py")
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
        forbidden = (
            "post comments add",      # كتابة تعليق على فيسبوك
            "youtube_post_comment",   # كتابة تعليق على يوتيوب
            "youtube_reply_to_comment",
            "youtube_delete_comment",
            "delete_comment",
            "send_message",
            "social_publish",
            "youtube_upload",
        )
        for token in forbidden:
            self.assertNotIn(token, source,
                             "الوحدة تحوي استدعاء إرسال/حذف: %s"
                             % token)
        self.assertNotIn("import subprocess as", source)


if __name__ == "__main__":
    unittest.main()
