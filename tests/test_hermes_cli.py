#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات ربط CLI لجولة Hermes (v0.1.66، T4): clip-rank وround-state
وcaption-templates — عبر main() بإعداد مؤقت، بلا شبكة وبلا زمن
(لا تأكيد على الطوابع الزمنية) وبلا عشوائية.

عقد JSON: --json يطبع وثيقة واحدة {"ok": true, ...} على stdout،
ورمز الخروج يطابق ok؛ ومدخل فاسد يرجع 2 مع خطأ عربي.
"""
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
from lib import cli_output

# عبارات موقَّتة ثابتة لنافذتين 70 ثانية: الأولى بهوك وانقلاب
# وعبرة (درجة عالية)، والثانية بلا هوك وبلا عبرة (درجة منخفضة).
PHRASES = [
    {"start": 0, "end": 8,
     "text": "هل تصدق ما حدث في تلك الليلة؟ رجل فقير وجد محفظة "
             "مليئة بالمال."},
    {"start": 8, "end": 20,
     "text": "تردد طويلا بين حاجته وفقره، ثم قرر أن يعيدها لصاحبها."},
    {"start": 20, "end": 40,
     "text": "لكن المفاجأة أن صاحب المحفظة كان يبحث عنه منذ "
             "سنوات ليكافئه."},
    {"start": 40, "end": 70,
     "text": "وهكذا عرف أن الأمانة طريق العوض، وأن الخير يعود "
             "لصاحبه."},
    {"start": 100, "end": 110,
     "text": "في يوم آخر حدث موقف مشابه مع جار آخر."},
    {"start": 150, "end": 170,
     "text": "وانتهت القصة بلا عبرة واضحة."},
]
WINDOWS = [[0, 70, 60], [100, 170, 55]]
# خطة مشاهد: جزء مكتمل 70ث + جزء غير مكتمل 30ث (يُستبعد).
PLAN = {"parts": [{"start": 0, "end": 70, "duration": 70,
                   "scenes": ["المشهد الأول"], "status": "مكتمل"},
                  {"start": 100, "end": 130, "duration": 30,
                   "scenes": ["المشهد الثاني"], "status": "غير مكتمل"}]}
TASKS = [
    {"id": "T1", "title": "مهمة أولى", "owner": "worker-a",
     "files": ["a.py"], "depends_on": []},
    {"id": "T2", "title": "مهمة ثانية", "owner": "worker-b",
     "files": ["b.py"], "depends_on": ["T1"]},
]
DONE_RESULT = {"summary": "تم", "report": "r.md", "tests": "3/3 OK"}
TITLE = "رجل وجد محفظة فأعادها"
CAPTION = "رجل فقير وجد محفظة مليئة بالمال فأعادها لصاحبها رغم حاجته."
MORAL = "الأمانة طريق العوض."


def _cfg(td):
    """إعداد أدنى بمجلدات مؤقتة (نمط test_i18n._base_cfg)."""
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


class TestClipRankCli(_MainMixin):
    def _files(self, td):
        return (_write(td, "windows.json", WINDOWS),
                _write(td, "phrases.json", PHRASES))

    def test_windows_json_ranked(self):
        with tempfile.TemporaryDirectory() as td:
            windows, phrases = self._files(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows,
                     "--phrases", phrases])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["source"], "long.mp4")
            self.assertFalse(doc["compare"])
            results = doc["results"]
            self.assertEqual(len(results), 2)
            self.assertEqual([r["rank"] for r in results], [1, 2])
            self.assertEqual(results[0]["start"], 0.0)
            self.assertGreater(results[0]["score"],
                               results[1]["score"])
            for r in results:
                for key in ("rank", "start", "end", "duration",
                            "score", "dimensions", "baseline_score",
                            "reason"):
                    self.assertIn(key, r)
                for dim in ("hook", "self_contained", "value_peak"):
                    self.assertIn(dim, r["dimensions"])
                self.assertIsNotNone(r["baseline_score"])
                self.assertGreaterEqual(r["baseline_score"], 0.0)
                self.assertLessEqual(r["baseline_score"], 1.0)

    def test_top_limits_to_best(self):
        with tempfile.TemporaryDirectory() as td:
            windows, phrases = self._files(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows,
                     "--phrases", phrases, "--top", "1"])
            self.assertEqual(rc, 0)
            self.assertEqual(len(doc["results"]), 1)
            self.assertEqual(doc["results"][0]["rank"], 1)
            self.assertEqual(doc["results"][0]["start"], 0.0)

    def test_compare_json_carries_baseline(self):
        with tempfile.TemporaryDirectory() as td:
            windows, phrases = self._files(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows,
                     "--phrases", phrases, "--compare"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["compare"])
            for r in doc["results"]:
                self.assertIsInstance(r["baseline_score"], float)
                self.assertNotEqual(r["baseline_score"], r["score"])

    def test_compare_human_shows_old_and_new(self):
        with tempfile.TemporaryDirectory() as td:
            windows, phrases = self._files(td)
            rc, out = self._main(
                td, ["studio.py", "clip-rank", "--video", "long.mp4",
                     "--windows", windows, "--phrases", phrases,
                     "--compare"])
            self.assertEqual(rc, 0)
            self.assertIn("ترتيب المقاطع المرشحة", out)
            self.assertIn("مقارنة الدرجة القديمة بالجديدة", out)
            self.assertIn("قديمة", out)
            self.assertIn("جديدة", out)

    def test_human_report_arabic(self):
        with tempfile.TemporaryDirectory() as td:
            windows, phrases = self._files(td)
            rc, out = self._main(
                td, ["studio.py", "clip-rank", "--video", "long.mp4",
                     "--windows", windows, "--phrases", phrases])
            self.assertEqual(rc, 0)
            self.assertIn("المصدر: long.mp4", out)
            self.assertIn("عدد المرشحات: 2", out)

    def test_scenes_plan_excludes_incomplete_part(self):
        with tempfile.TemporaryDirectory() as td:
            scenes = _write(td, "scenes.json", PLAN)
            phrases = _write(td, "phrases.json", PHRASES)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--scenes", scenes,
                     "--phrases", phrases])
            self.assertEqual(rc, 0)
            self.assertEqual(len(doc["results"]), 1)
            self.assertEqual(doc["results"][0]["start"], 0.0)
            self.assertEqual(doc["results"][0]["end"], 70.0)

    def test_no_phrases_still_ranks_low(self):
        with tempfile.TemporaryDirectory() as td:
            windows = _write(td, "windows.json", WINDOWS)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows])
            self.assertEqual(rc, 0)
            self.assertEqual(len(doc["results"]), 2)
            for r in doc["results"]:
                self.assertEqual(r["dimensions"]["hook"], 0.0)
                self.assertIn("بلا عبارات", r["reason"])

    def test_missing_windows_file_is_bad_input(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows",
                     os.path.join(td, "nope.json")])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 2)
            self.assertIn("غير موجود", doc["error"])

    def test_corrupt_json_is_bad_input(self):
        with tempfile.TemporaryDirectory() as td:
            bad = _write(td, "bad.json", "{ليس json")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", bad])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("فاسد", doc["error"])

    def test_windows_and_scenes_together_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            windows = _write(td, "windows.json", WINDOWS)
            scenes = _write(td, "scenes.json", PLAN)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows,
                     "--scenes", scenes])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("واحدًا فقط", doc["error"])

    def test_neither_windows_nor_scenes_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])

    def test_bad_top_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            windows = _write(td, "windows.json", WINDOWS)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows,
                     "--top", "0"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])

    def test_out_of_range_window_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            windows = _write(td, "windows.json", [[0, 30, 25]])
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "clip-rank",
                     "--video", "long.mp4", "--windows", windows])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("60–100", doc["error"])


class TestRoundStateCli(_MainMixin):
    def _init(self, td, tasks=True):
        argv = ["studio.py", "--json", "round-state", "--file",
                os.path.join(td, "state.json"), "init",
                "--round", "hermes-test"]
        if tasks:
            argv += ["--tasks", _write(td, "tasks.json", TASKS)]
        return self._main_json(td, argv)

    def test_init_show_resume_flow(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._init(td)
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["round"], "hermes-test")
            self.assertEqual(doc["tasks"], 2)
            state_path = os.path.join(td, "state.json")
            self.assertTrue(os.path.isfile(state_path))
            from lib import round_state as _rs
            state = _rs.load_state(state_path)
            self.assertEqual(state["status"], "مخطط")
            self.assertEqual(state["version"], 1)
            rc, out = self._main(
                td, ["studio.py", "round-state", "--file", state_path,
                     "show"])
            self.assertEqual(rc, 0)
            self.assertIn("الجولة: hermes-test — الحالة: مخطط", out)
            self.assertIn("T1 — مهمة أولى — مخطط (worker-a)", out)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     state_path, "resume"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual([t["id"] for t in doc["remaining"]],
                             ["T1", "T2"])
            self.assertEqual(doc["completed"], [])
            self.assertEqual(doc["blocked"], [])

    def test_update_to_done_then_resume_excludes_it(self):
        with tempfile.TemporaryDirectory() as td:
            self._init(td)
            state_path = os.path.join(td, "state.json")
            result = _write(td, "result.json", DONE_RESULT)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     state_path, "update", "--task", "T1",
                     "--status", "منجز", "--result", result,
                     "--note", "أنجزت"])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["task"], "T1")
            self.assertEqual(doc["task_status"], "منجز")
            self.assertEqual(doc["status"], "جارٍ")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     state_path, "resume"])
            self.assertEqual(rc, 0)
            self.assertEqual([t["id"] for t in doc["remaining"]],
                             ["T2"])
            self.assertEqual(doc["completed"], ["T1"])
            rc, out = self._main(
                td, ["studio.py", "round-state", "--file", state_path,
                     "resume"])
            self.assertEqual(rc, 0)
            self.assertIn("T2 — مهمة ثانية — مخطط", out)
            self.assertIn("يعتمد على: T1", out)

    def test_update_to_running_needs_no_result(self):
        with tempfile.TemporaryDirectory() as td:
            self._init(td)
            state_path = os.path.join(td, "state.json")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     state_path, "update", "--task", "T2",
                     "--status", "جارٍ"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["task_status"], "جارٍ")

    def test_update_done_without_result_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            self._init(td)
            state_path = os.path.join(td, "state.json")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     state_path, "update", "--task", "T1",
                     "--status", "منجز"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("بلا نص", doc["error"])

    def test_update_unknown_task_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            self._init(td)
            state_path = os.path.join(td, "state.json")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     state_path, "update", "--task", "T9",
                     "--status", "جارٍ"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("مهمة مجهولة", doc["error"])

    def test_update_bad_status_rejected_by_parser(self):
        with tempfile.TemporaryDirectory() as td:
            self._init(td)
            state_path = os.path.join(td, "state.json")
            cfg = _cfg(td)
            buf = io.StringIO()
            argv = ["studio.py", "round-state", "--file", state_path,
                    "update", "--task", "T1", "--status", "تم"]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(studio, "load_config",
                                      return_value=cfg), \
                    redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    studio.main()
            self.assertEqual(ctx.exception.code, 2)

    def test_init_refuses_existing_file(self):
        with tempfile.TemporaryDirectory() as td:
            self._init(td)
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     os.path.join(td, "state.json"), "init",
                     "--round", "hermes-test"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("موجود أصلًا", doc["error"])

    def test_show_missing_file_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     os.path.join(td, "nope.json"), "show"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("غير موجود", doc["error"])

    def test_corrupt_state_rejected_and_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            bad_path = _write(td, "bad.json", "{تالف")
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "round-state", "--file",
                     bad_path, "show"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("تالف", doc["error"])
            with open(bad_path, encoding="utf-8") as f:
                self.assertEqual(f.read(), "{تالف")


class TestCaptionTemplatesCli(_MainMixin):
    def test_all_platforms_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "caption-templates",
                     "--title", TITLE, "--caption", CAPTION,
                     "--moral", MORAL])
            self.assertEqual(rc, 0)
            self.assertTrue(doc["ok"])
            self.assertEqual(set(doc["platforms"]),
                             {"facebook", "youtube", "tiktok"})
            texts = list(doc["platforms"].values())
            self.assertTrue(all(texts))
            # القوالب الثلاثة تختلف فعلًا (هوك/طول/دعوة).
            self.assertEqual(len(set(texts)), 3)
            self.assertIn("عندك قصة حصلتلك؟", doc["platforms"]["facebook"])
            self.assertIn("اشترك في القناة", doc["platforms"]["youtube"])
            self.assertIn("العبرة: %s" % MORAL,
                          doc["platforms"]["youtube"])
            self.assertIn("لو كنت مكانه، كنت هتعمل إيه؟",
                          doc["platforms"]["tiktok"])
            self.assertLessEqual(len(doc["platforms"]["facebook"]), 1024)
            self.assertLessEqual(len(doc["platforms"]["tiktok"]), 2200)

    def test_single_platform_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "caption-templates",
                     "--title", TITLE, "--caption", CAPTION,
                     "--platform", "tiktok"])
            self.assertEqual(rc, 0)
            self.assertEqual(doc["platform"], "tiktok")
            self.assertIn("لو كنت مكانه، كنت هتعمل إيه؟",
                          doc["caption"])
            self.assertNotIn("platforms", doc)

    def test_human_previews_all_platforms(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "caption-templates",
                     "--title", TITLE, "--caption", CAPTION])
            self.assertEqual(rc, 0)
            self.assertIn("== فيسبوك ==", out)
            self.assertIn("== يوتيوب ==", out)
            self.assertIn("== تيك توك ==", out)

    def test_missing_title_rejected_by_parser(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            buf = io.StringIO()
            argv = ["studio.py", "caption-templates",
                    "--caption", CAPTION]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(studio, "load_config",
                                      return_value=cfg), \
                    redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    studio.main()
            self.assertEqual(ctx.exception.code, 2)

    def test_unknown_platform_rejected_by_parser(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            buf = io.StringIO()
            argv = ["studio.py", "caption-templates",
                    "--title", TITLE, "--caption", CAPTION,
                    "--platform", "instagram"]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(studio, "load_config",
                                      return_value=cfg), \
                    redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    studio.main()
            self.assertEqual(ctx.exception.code, 2)

    def test_too_long_facebook_caption_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rc, doc = self._main_json(
                td, ["studio.py", "--json", "caption-templates",
                     "--title", TITLE,
                     "--caption", "نص طويل " * 300,
                     "--platform", "facebook"])
            self.assertEqual(rc, 2)
            self.assertFalse(doc["ok"])
            self.assertIn("1024", doc["error"])


class TestHermesSchemaAndHelp(_MainMixin):
    def test_schema_lists_three_commands_and_count_163(self):
        # جولة Ibrahim (v0.1.67، T9): 127 + 7 أوامر جديدة = 134؛
        # وجولة AlphaCLI: + 4 أوامر جديدة = 138؛
        # وجولة يوتيوب للربح: + أمر واحد (subscribe-cta) = 139؛
        # وجولة أنماط المشاريع v0.1.68: + 6 أوامر داخلية صغيرة
        # (generate-clip/check-job/show-latest/build-storyboard/
        # rank-ideas/review-draft) = 145؛
        # وجولة أنماط Mimvox: + 7 أوامر جديدة
        # (narration-gate/voice-roster/audiobook/redub/
        # phoneme-coverage/tts-serve/tts-mcp) = 152؛ +6 جولة التكييف الشامل (caption-qc/notify-outbox/quote-video/trend-watch/settings/transcode) = 158؛ +4 توصيل وحدات مكتبية 2026-12-12 (compress-output/tools-compact/puppet/stage-gate) = 163.
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(td, ["studio.py", "schema"])
            self.assertEqual(rc, 0)
            doc = json.loads(out)
            names = [c["name"] for c in doc["commands"]]
            self.assertEqual(len(names), 163)
            self.assertEqual(len(names), len(set(names)))
            for want in ("clip-rank", "round-state",
                         "caption-templates"):
                self.assertIn(want, names)
            round_state = next(c for c in doc["commands"]
                               if c["name"] == "round-state")
            self.assertEqual(
                [s["name"] for s in round_state["subcommands"]],
                ["init", "update", "show", "resume"])

    def test_help_lists_three_commands(self):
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
            for want in ("clip-rank", "round-state",
                         "caption-templates"):
                self.assertIn(want, out)

    def test_clip_rank_direct_call_json_contract(self):
        # استدعاء المعالج مباشرة بـ Output JSON (نمط العقد):
        # وثيقة واحدة {"ok": true} ورمز 0.
        with tempfile.TemporaryDirectory() as td:
            windows = _write(td, "windows.json", WINDOWS)
            phrases = _write(td, "phrases.json", PHRASES)
            import argparse
            args = argparse.Namespace(
                video="long.mp4", windows=windows, scenes=None,
                phrases=phrases, segments=None, top=None,
                compare=False)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = studio.cmd_clip_rank(
                    args, cli_output.Output(json_mode=True))
            self.assertEqual(rc, 0)
            doc = _one_doc(buf.getvalue())
            self.assertTrue(doc["ok"])
            self.assertEqual(len(doc["results"]), 2)


if __name__ == "__main__":
    unittest.main()
