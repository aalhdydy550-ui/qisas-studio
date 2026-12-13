#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات ربط CLI لجولة Ibrahim (v0.1.67، T9): الأوامر السبعة —
publish-guard وmodel-router وstock-dashboard وcomment-triage و
trend-radar وcode-graph وops — عبر main() بإعداد مؤقت.

بلا شبكة وبلا توليد حي وبلا استهلاك حصة: التوليد والجالبان
محاكيان (mock)؛ ومسارات الخطأ الحقيقية تُختبر بلا شبكة.
عقد JSON: --json يطبع وثيقة واحدة {"ok": true, ...} على
stdout، ورمز الخروج يطابق ok؛ ومدخل فاسد يرجع 2 مع خطأ عربي.
"""
import argparse
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio

CAPTION = "قصة قصيرة عن الأمانة وعاقبتها الحسنة."
ALMANI_PAGE_ID = "1317605784778181"

FAKE_RADAR_RESULT = {
    "candidates": [{
        "title": "قصة رجل وجد محفظة فأعادها",
        "channel": "قناة القصص",
        "url": "https://www.youtube.com/watch?v=xxxx",
        "video_id": "xxxx",
        "published_at": "2026-11-29T10:00:00Z",
        "views": 123456,
        "pattern": "قصة أخلاقية",
        "status": "مرشح",
        "score": 82.5,
        "reason": "هوك قوي ومعدل حفظ عالٍ.",
    }],
    "ideas": [{
        "title": "قصة رجل وجد محفظة فأعادها",
        "channel": "قناة القصص",
        "url": "https://www.youtube.com/watch?v=xxxx",
        "video_id": "xxxx",
        "published_at": "2026-11-29T10:00:00Z",
        "views": 123456,
        "pattern": "قصة أخلاقية",
        "status": "مرشح",
        "score": 82.5,
        "reason": "هوك قوي ومعدل حفظ عالٍ.",
    }],
    "total": 1,
    "ideas_total": 1,
    "fetched": 5,
    "duplicates_removed": 0,
    "already_seen": 0,
    "new_count": 1,
    "window_hours": 48,
    "published_after": "2026-11-27T10:00:00Z",
    "keywords": ["قصة"],
    "query": "قصة",
    "quota": {"search_units": 100, "searches_per_run": 1,
              "units_per_run": 100, "daily_quota_units": 10000,
              "run_share_percent": 1.0},
    "scout": {},
}


def _cfg(td):
    """إعداد أدنى بمجلدات مؤقتة (نمط test_hermes_cli)."""
    cfg = json.loads(json.dumps(studio.DEFAULTS))
    cfg["paths"]["runs_dir"] = td
    cfg["paths"]["videos_dir"] = td
    cfg["paths"]["queue_file"] = os.path.join(td, "queue.md")
    return cfg


def _one_doc(text):
    """أكد أن النص وثيقة JSON واحدة (سطر واحد غير فارغ) وارجعها."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    assert len(lines) == 1, "expected one JSON line, got %d: %r" % (
        len(lines), text[:500])
    return json.loads(lines[0])


def _write(td, name, data):
    path = os.path.join(td, name)
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, ensure_ascii=False)
    return path


class _MainMixin(unittest.TestCase):
    def _main(self, td, argv):
        cfg = _cfg(td)
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", argv), \
                mock.patch.object(studio, "load_config",
                                  return_value=cfg), \
                redirect_stdout(buf):
            rc = studio.main()
        return rc, buf.getvalue()

    def _main_json(self, td, argv):
        rc, out = self._main(td, argv)
        return rc, _one_doc(out)


class TestPublishGuardCli(_MainMixin):
    def _asset_files(self, td):
        video = _write(td, "v.mp4", "fake-video")
        image = _write(td, "i.jpg", "fake-image")
        return video, image

    def test_check_missing_video_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            _, image = self._asset_files(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard", "check",
                     "--platform", "facebook",
                     "--video", os.path.join(td, "nope.mp4"),
                     "--caption", CAPTION, "--image", image])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("غير موجود", doc["error"])

    def test_check_missing_caption_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            video, image = self._asset_files(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard", "check",
                     "--platform", "facebook", "--video", video,
                     "--caption", "   ", "--image", image])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("الكابشن", doc["error"])

    def test_check_excluded_almani_page_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            video, image = self._asset_files(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard", "check",
                     "--platform", "facebook", "--video", video,
                     "--caption", CAPTION, "--image", image,
                     "--page-id", ALMANI_PAGE_ID])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("الألماني", doc["error"])

    def test_check_success_mocked(self):
        with tempfile.TemporaryDirectory() as td:
            video, image = self._asset_files(td)
            result = {"ok": True, "platform": "facebook",
                      "checks": ["scope", "asset", "caption",
                                 "limits", "facebook_token_preflight"]}
            with mock.patch("lib.publish_guard.check",
                            return_value=result):
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "publish-guard",
                         "check", "--platform", "facebook",
                         "--video", video, "--caption", CAPTION,
                         "--image", image])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["platform"], "facebook")
            self.assertIn("facebook_token_preflight", doc["checks"])

    def test_verify_tiktok_not_verifiable(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard",
                     "verify", "--platform", "tiktok",
                     "--post-id", "123", "--caption", CAPTION])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["status"], "not_verifiable")
            self.assertIn("غير قابلة للتحقق", doc["reason"])

    def test_verify_success_mocked_with_expected_file(self):
        with tempfile.TemporaryDirectory() as td:
            expected = _write(td, "expected.json",
                              {"caption": CAPTION, "title": "عنوان"})
            result = {"status": "verified", "platform": "facebook",
                      "post_id": "456", "level1": {"reported": None,
                                                  "state": None},
                      "level2": {"tool": "facebook-cli post read",
                                 "matched": True, "diffs": []},
                      "evidence": {"level2_tool":
                                   "facebook-cli post read",
                                   "post_id": "456",
                                   "matched": True}}
            with mock.patch("lib.publish_guard.verify",
                            return_value=result) as verify_fn:
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "publish-guard",
                         "verify", "--platform", "facebook",
                         "--post-id", "456",
                         "--expected-file", expected])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["status"], "verified")
            passed = verify_fn.call_args[0][2]
            self.assertEqual(passed["caption"], CAPTION)

    def test_watch_no_ledger_unknown_no_notify(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard", "watch",
                     "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(len(doc["slots"]), 4)
            self.assertEqual(doc["notified"], [])
            routines = [s["routine"] for s in doc["slots"]]
            self.assertEqual(routines,
                             ["qisas-morning-publish",
                              "qisas-top-shorts",
                              "qisas-evening-publish",
                              "novel-daily-chapter"])

    def test_watch_explicit_slots(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "publish-guard", "watch",
                     "--runs-dir", runs, "--slot", "09:00",
                     "--slot", "21:00"])
            self.assertEqual(rc, 0)
            self.assertEqual(len(doc["slots"]), 2)
            self.assertEqual(doc["slots"][0]["slot"], "09:00")


class TestModelRouterCli(_MainMixin):
    def test_budget_real_no_network(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "model-router", "budget",
                     "--task", "رواية", "--estimated-calls", "3"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["task"], "رواية")
            self.assertEqual(doc["direct_provider"], "gemini")
            self.assertTrue(doc["direct_can_run"])
            self.assertEqual(
                doc["providers"]["gemini"]["daily_limit"], 20)
            self.assertEqual(
                doc["providers"]["ernie"]["daily_limit"], 50)
            self.assertEqual(
                doc["providers"]["gemini-lite"]["daily_limit"], 500)

    def test_budget_bad_calls_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "model-router", "budget",
                     "--task", "رواية", "--estimated-calls", "0"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("عدد المكالمات", doc["error"])

    def test_usage_real_no_network(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "model-router", "usage"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(set(doc["providers"]),
                             {"gemini", "ernie", "gemini-lite"})
            for entry in doc["providers"].values():
                self.assertIn("remaining", entry)
                self.assertIn("daily_limit", entry)

    def test_usage_includes_estimated_tokens(self):
        # جولة FCC: ملخص الاستخدام يحمل الرموز التقديرية
        # لليوم لكل مزود، موسومة تقديرية صراحةً.
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "model-router", "usage"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            for entry in doc["providers"].values():
                self.assertIn("tokens_estimated_today", entry)
                self.assertIsInstance(
                    entry["tokens_estimated_today"], int)
                self.assertTrue(entry["tokens_estimated"])

    def test_generate_empty_prompt_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "model-router",
                     "generate", "--prompt", "   ",
                     "--task", "رواية"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("البرومبت", doc["error"])

    def test_generate_mocked_no_live_call(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch(
                    "lib.model_router.generate",
                    return_value="نص مولّد وهمي") as gen_fn:
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "model-router",
                         "generate", "--prompt", "اكتب فصلًا",
                         "--task", "رواية",
                         "--provider", "ernie"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["text"], "نص مولّد وهمي")
            self.assertEqual(doc["task"], "رواية")
            gen_fn.assert_called_once()
            self.assertEqual(gen_fn.call_args[0][0], "اكتب فصلًا")
            self.assertEqual(gen_fn.call_args[0][1], "رواية")
            self.assertEqual(
                gen_fn.call_args[1]["provider"], "ernie")

    def test_review_mocked(self):
        with tempfile.TemporaryDirectory() as td:
            result = {"verdict": "اقبل", "evidence": "",
                      "writer": "gemini", "reviewer": "ernie",
                      "rounds": 1, "usage": {}}
            with mock.patch("lib.second_review.review_once",
                            return_value=result):
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "model-router",
                         "review", "--text", "نص الفصل",
                         "--writer", "gemini"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["verdict"], "اقبل")
            self.assertEqual(doc["reviewer"], "ernie")

    def test_review_same_writer_reviewer_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "model-router",
                     "review", "--text", "نص الفصل",
                     "--writer", "gemini", "--reviewer", "gemini"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("المزود الآخر", doc["error"])

    def test_bakeoff_mocked(self):
        with tempfile.TemporaryDirectory() as td:
            result = {"task": "فصل", "n": 1, "wins_with_layer": 1,
                      "wins_without_layer": 0, "ties": 0,
                      "p_value": 1.0, "significant": False,
                      "decision": "لا دلالة إحصائية",
                      "significance_note": "العينة أصغر من أن تبلغ "
                                           "الدلالة.",
                      "blind": True, "judge_provider": "ernie",
                      "verdicts": []}
            with mock.patch("lib.bakeoff.bakeoff",
                            return_value=result):
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "model-router",
                         "bakeoff", "--task", "فصل",
                         "--with-layer", "نص بطبقة",
                         "--without-layer", "نص بلا طبقة"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["decision"], "لا دلالة إحصائية")
            self.assertFalse(doc["significant"])


class TestStockDashboardCli(_MainMixin):
    def _sources(self, td):
        novels = os.path.join(td, "studio-work")
        novel = os.path.join(novels, "novel-test", "chapters")
        os.makedirs(novel)
        _write(novel, "chapter-01.md", "# الفصل 1\nنص.")
        _write(novel, "chapter-02.md", "# الفصل 2\nنص.")
        videos = os.path.join(td, "videos")
        blogger = os.path.join(td, "blogger")
        os.makedirs(videos)
        os.makedirs(blogger)
        return novels, videos, blogger

    def test_dashboard_real_temp_sources(self):
        with tempfile.TemporaryDirectory() as td:
            novels, videos, blogger = self._sources(td)
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "stock-dashboard",
                     "--novels-root", novels, "--videos-dir", videos,
                     "--blogger-dir", blogger, "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertTrue(os.path.isfile(doc["json_path"]))
            self.assertTrue(os.path.isfile(doc["html_path"]))
            novel_stock = next(
                s for s in doc["stocks"] if s["kind"] == "novel")
            self.assertEqual(novel_stock["ready"], 2)
            self.assertEqual(novel_stock["remaining"], 2)
            self.assertTrue(novel_stock["alert"])
            self.assertEqual(len(doc["alerts"]), 2)

    def test_dashboard_missing_queue_file_error(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "stock-dashboard",
                     "--queue", os.path.join(td, "nope.md")])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("الطابور", doc["error"])

    def test_dashboard_with_providers(self):
        # جولة FCC: علَم --providers يضيف قسم المزودين
        # (استخدام + صحة) إلى JSON/HTML بالمخطط v2.
        with tempfile.TemporaryDirectory() as td:
            novels, videos, blogger = self._sources(td)
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "stock-dashboard",
                     "--novels-root", novels, "--videos-dir", videos,
                     "--blogger-dir", blogger, "--runs-dir", runs,
                     "--providers"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertIsNotNone(doc["providers"])
            self.assertEqual(len(doc["providers"]["usage"]), 3)
            self.assertEqual(len(doc["providers"]["health"]), 3)
            with open(doc["json_path"], encoding="utf-8") as fh:
                saved = json.load(fh)
            self.assertEqual(saved["schema_version"], 2)
            self.assertIn("providers", saved)
            with open(doc["html_path"], encoding="utf-8") as fh:
                html = fh.read()
            self.assertIn("المزودون", html)


class TestCommentTriageCli(_MainMixin):
    def test_no_targets_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "comment-triage",
                     "--runs-dir", os.path.join(td, "runs")])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("منشورات أو فيديوهات", doc["error"])

    def test_triage_mocked_repeatable_targets(self):
        with tempfile.TemporaryDirectory() as td:
            summary = {"fetched": 3, "new": 2, "classified": 2,
                       "by_category": {"سؤال": 1, "مدح": 1,
                                       "سبام": 0, "تجاري": 0},
                       "spam": 0, "errors": [],
                       "seen_path": os.path.join(td, "seen.json"),
                       "review_path": os.path.join(td, "r.md")}
            with mock.patch("lib.comment_triage.run_triage",
                            return_value=summary) as run_fn:
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "comment-triage",
                         "--post-id", "111", "--post-id", "222",
                         "--video-id", "abc"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["fetched"], 3)
            self.assertEqual(doc["new"], 2)
            kwargs = run_fn.call_args[1]
            self.assertEqual(kwargs["post_ids"], ["111", "222"])
            self.assertEqual(kwargs["video_ids"], ["abc"])


class TestTrendRadarCli(_MainMixin):
    def test_radar_mocked_no_quota_used(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch("lib.trend_radar.run_radar",
                            return_value=FAKE_RADAR_RESULT) as run_fn:
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "trend-radar"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["total"], 1)
            self.assertEqual(doc["quota"]["units_per_run"], 100)
            self.assertEqual(doc["candidates"][0]["title"],
                             "قصة رجل وجد محفظة فأعادها")
            run_fn.assert_called_once()

    def test_radar_ideas_mode_narrows_output(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch("lib.trend_radar.run_radar",
                            return_value=FAKE_RADAR_RESULT):
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "trend-radar",
                         "--ideas"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["mode"], "ideas")
            self.assertEqual(doc["ideas_total"], 1)
            self.assertEqual(len(doc["ideas"]), 1)
            self.assertNotIn("candidates", doc)

    def test_radar_empty_result_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch(
                    "lib.trend_radar.run_radar",
                    side_effect=ValueError(
                        "لم يعثر بحث اليوم على فيديوهات جديدة — "
                        "لا مرشحين لهذا التشغيل.")):
                rc, doc = self._main_json(
                    td, ["studio.py", "--json", "trend-radar"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("فيديوهات جديدة", doc["error"])


class TestCodeGraphCli(_MainMixin):
    def test_graph_real_tiny_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, "tree")
            os.makedirs(root)
            _write(root, "a.py", "def f():\n    g()\n\ndef g():\n    pass\n")
            out_path = os.path.join(td, "runs", "code-graph.json")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "code-graph",
                     "--root", root, "--output", out_path])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["path"], out_path)
            self.assertTrue(os.path.isfile(out_path))
            self.assertEqual(doc["summary"]["files"], 1)
            self.assertEqual(doc["summary"]["nodes"], 3)
            self.assertEqual(doc["summary"]["call_edges"], 1)

    def test_graph_missing_root_error(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "code-graph",
                     "--root", os.path.join(td, "nope")])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("غير موجود", doc["error"])

    def test_graph_direct_call_json_contract(self):
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, "tree")
            os.makedirs(root)
            _write(root, "a.py", "def f():\n    pass\n")
            out_path = os.path.join(td, "g.json")
            args = argparse.Namespace(root=root, output=out_path)
            buf = io.StringIO()
            from lib import cli_output
            out = cli_output.Output(json_mode=True)
            with redirect_stdout(buf):
                rc = studio.cmd_code_graph(args, out)
            self.assertEqual(rc, 0)
            doc = _one_doc(buf.getvalue())
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["summary"]["files"], 1)


class TestOpsCli(_MainMixin):
    def test_status_real_empty_runs(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "status",
                     "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["schedule"]["routines"], [])
            self.assertEqual(doc["pending"]["count"], 0)
            self.assertIn("notes", doc)

    def test_pending_add_list_resolve(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "pending", "add",
                     "--title", "كلمة سر فيسبوك",
                     "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["item"]["id"], "dec-001")
            self.assertEqual(doc["item"]["status"], "pending")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "pending",
                     "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["count"], 1)
            self.assertEqual(doc["items"][0]["id"], "dec-001")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "pending",
                     "resolve", "--id", "dec-001",
                     "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["item"]["status"], "resolved")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "pending",
                     "--runs-dir", runs])
            self.assertEqual(doc["count"], 0)

    def test_pending_resolve_unknown_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "pending",
                     "resolve", "--id", "dec-999",
                     "--runs-dir", runs])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("غير موجود", doc["error"])

    def test_pending_add_empty_title_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            buf = io.StringIO()
            argv = ["studio.py", "ops", "pending", "add",
                    "--title", "   "]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(studio, "load_config",
                                      return_value=cfg), \
                    redirect_stdout(buf):
                # العنوان الفارغ يرفضه المتعقّب (لا المحلل) برمز 2.
                rc = studio.main()
            self.assertEqual(rc, 2)

    def test_remind_real_no_asset(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "remind",
                     "--slot", "23:59", "--runs-dir", runs])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["slot"]["time"], "23:59")
            self.assertTrue(len(doc["checklist"]) >= 1)
            self.assertFalse(doc["asset_status"]["checked"])
            self.assertIn("notified", doc)

    def test_remind_bad_slot_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            runs = os.path.join(td, "runs")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "ops", "remind",
                     "--slot", "25:99", "--runs-dir", runs])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("صيغة موعد", doc["error"])


class TestIbrahimSchemaAndHelp(_MainMixin):
    def test_schema_lists_seven_commands_and_count_163(self):
        # جولة أنماط المشاريع v0.1.68: 139 + 6 أوامر داخلية
        # صغيرة = 145؛ وجولة أنماط Mimvox: + 7 أوامر جديدة
        # (narration-gate/voice-roster/audiobook/redub/
        # phoneme-coverage/tts-serve/tts-mcp) = 152؛ +6 جولة التكييف الشامل (caption-qc/notify-outbox/quote-video/trend-watch/settings/transcode) = 158؛ +4 توصيل وحدات مكتبية 2026-12-12 (compress-output/tools-compact/puppet/stage-gate) = 163.
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(td, ["studio.py", "schema"])
            self.assertEqual(rc, 0)
            doc = json.loads(out)
            names = [c["name"] for c in doc["commands"]]
            self.assertEqual(len(names), 177)
            self.assertEqual(len(names), len(set(names)))
            for want in ("publish-guard", "model-router",
                         "stock-dashboard", "comment-triage",
                         "trend-radar", "code-graph", "ops"):
                self.assertIn(want, names)
            guard = next(c for c in doc["commands"]
                         if c["name"] == "publish-guard")
            self.assertEqual([s["name"] for s in
                              guard["subcommands"]],
                             ["check", "verify", "watch", "matrix"])
            router = next(c for c in doc["commands"]
                          if c["name"] == "model-router")
            self.assertEqual([s["name"] for s in
                              router["subcommands"]],
                             ["generate", "budget", "usage",
                              "review", "bakeoff"])
            ops = next(c for c in doc["commands"]
                       if c["name"] == "ops")
            self.assertEqual([s["name"] for s in
                              ops["subcommands"]],
                             ["status", "pending", "remind"])

    def test_help_lists_seven_commands(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            buf = io.StringIO()
            with mock.patch.object(
                    sys, "argv", ["studio.py", "--help"]), \
                    mock.patch.object(studio, "load_config",
                                      return_value=cfg), \
                    redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    studio.main()
            self.assertEqual(ctx.exception.code, 0)
            out = buf.getvalue()
            for want in ("publish-guard", "model-router",
                         "stock-dashboard", "comment-triage",
                         "trend-radar", "code-graph", "ops"):
                self.assertIn(want, out)


if __name__ == "__main__":
    unittest.main()
