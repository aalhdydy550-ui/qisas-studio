#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات عقد JSON لأوامر النواة التسعة + schema + registry
(جولة CLI-Anything، المراحل 1 و2 و4).

كل اختبار يتحقق أن stdout وثيقة JSON واحدة صالحة بالضبط وأن
رمز الخروج يطابق `exitCode` في الوثيقة (أو `ok` في وثائق
النتائج). الكتابة في مجلدات مؤقتة فقط — بلا شبكة وبلا LLM
حقيقي (يُحاكى عند الحاجة).
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import studio
from lib import cli_output
from lib import command_groups
from lib import omniroute_client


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


def _last_doc(text):
    """ارجع آخر سطر JSON في النص — للاستدعاء المباشر للمعالج
    (يطبع تقدّمًا بشريًا قبل الوثيقة؛ والتقاط main() وحده هو
    ما يجعل stdout وثيقة واحدة)."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    assert lines, "expected output, got empty"
    return json.loads(lines[-1])


def _json_out():
    return cli_output.Output(json_mode=True)


def _capture(fn, *args, **kwargs):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = fn(*args, **kwargs)
    return rc, buf.getvalue()


class TestEmitHelpers(unittest.TestCase):
    def test_emit_ok_json(self):
        rc, out = _capture(studio._emit_ok, _json_out(),
                           {"video": "x.mp4"})
        self.assertEqual(rc, 0)
        doc = _one_doc(out)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["video"], "x.mp4")

    def test_emit_ok_human(self):
        rc, out = _capture(studio._emit_ok, None, {"a": 1},
                           human="سطر بشري")
        self.assertEqual(rc, 0)
        self.assertEqual(out, "سطر بشري\n")

    def test_emit_err_json(self):
        rc, out = _capture(studio._emit_err, _json_out(),
                           "فشل ما", hint="أصلحه", code=2)
        self.assertEqual(rc, 2)
        doc = _one_doc(out)
        self.assertEqual(doc, {"ok": False, "error": "فشل ما",
                               "hint": "أصلحه", "exitCode": 2})

    def test_emit_err_human(self):
        rc, out = _capture(studio._emit_err, None, "فشل ما",
                           hint="أصلحه", code=1)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "فشل ما\nأصلحه\n")

    def test_emit_err_human_false_silent(self):
        rc, out = _capture(studio._emit_err, None, "فشل ما",
                           hint="أصلحه", code=1, human=False)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")

    def test_json_capture_swallows_progress(self):
        def _body():
            print("تقدّم بشري")
            print("سطر آخر")
            studio._emit_ok(_json_out(), {"done": True})

        buf = io.StringIO()
        with redirect_stdout(buf):
            with studio._json_capture(_json_out()):
                _body()
        doc = _one_doc(buf.getvalue())
        self.assertTrue(doc["ok"])
        self.assertTrue(doc["done"])

    def test_json_capture_human_passthrough(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            with studio._json_capture(None):
                print("سطر بشري")
        self.assertEqual(buf.getvalue(), "سطر بشري\n")

    def test_json_capture_missing_doc_fallback(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            with studio._json_capture(_json_out()):
                print("تقدّم بلا وثيقة")
        doc = _one_doc(buf.getvalue())
        self.assertFalse(doc["ok"])
        self.assertEqual(doc["exitCode"], 1)
        self.assertIn("missing result document", doc["error"])


class TestRunContract(unittest.TestCase):
    def test_unknown_backend_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(
                studio.cmd_run, _cfg(td), "anza", "anza-part1",
                "/tmp/x.mp4", True, dry_run=True, backend="nope",
                lang="en", out=_json_out())
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)
            self.assertIn("nope", doc["error"])

    def test_unknown_backend_human_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(
                studio.cmd_run, _cfg(td), "anza", "anza-part1",
                "/tmp/x.mp4", True, dry_run=True, backend="nope",
                lang="en")
            self.assertEqual(rc, 1)
            self.assertIn("Unknown assemble backend: nope", out)

    def test_dry_run_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(
                studio.cmd_run, _cfg(td), "anza", "anza-part1",
                "/tmp/x.mp4", True, dry_run=True, backend="concat",
                out=_json_out())
            self.assertEqual(rc, 0)
            doc = _last_doc(out)
            self.assertTrue(doc["ok"])
            self.assertTrue(doc["dry_run"])
            self.assertEqual(doc["story"], "anza")
            self.assertEqual(doc["project"], "anza-part1")
            self.assertEqual(doc["backend"], "concat")


class TestCheckContract(unittest.TestCase):
    def test_missing_video_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(
                studio.cmd_check, _cfg(td), "/tmp/does-not-exist.mp4",
                out=_json_out())
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)
            self.assertIn("غير موجود", doc["error"])

    def test_missing_video_as_json_fallback(self):
        # as_json القديم بلا out يبني Output بنفسه.
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(
                studio.cmd_check, _cfg(td), "/tmp/does-not-exist.mp4",
                as_json=True)
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "ffmpeg/ffprobe غير متاحين")
    def test_good_video_without_manifest_json(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "good.mp4")
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                 "-i", "color=c=black:s=720x1280:d=10",
                 "-f", "lavfi", "-i", "sine=frequency=440:d=10",
                 "-shortest", video],
                check=True)
            rc, out = _capture(studio.cmd_check, _cfg(td), video,
                               out=_json_out())
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)
            self.assertIn("checks", doc)
            self.assertIn("manifest", doc)
            self.assertEqual(doc["video"], video)


class TestQueueContract(unittest.TestCase):
    def test_missing_queue_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(studio.cmd_run_queue, _cfg(td),
                               out=_json_out())
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)

    def test_empty_queue_json(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            with open(cfg["paths"]["queue_file"], "w",
                      encoding="utf-8") as f:
                f.write("## في الانتظار\n")
            rc, out = _capture(studio.cmd_run_queue, cfg, out=_json_out())
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["stories"], [])

    def test_dry_run_with_unready_story_json(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _cfg(td)
            with open(cfg["paths"]["queue_file"], "w",
                      encoding="utf-8") as f:
                f.write("## في الانتظار\n\n1. **قصة اختبار**\n")
            rc, out = _capture(studio.cmd_run_queue, cfg, dry_run=True,
                               out=_json_out())
            self.assertEqual(rc, 0)
            doc = _last_doc(out)
            self.assertTrue(doc["ok"])
            self.assertTrue(doc["dry_run"])
            self.assertEqual(len(doc["plan"]), 1)


class TestDailyBatchContract(unittest.TestCase):
    def test_daily_missing_queue_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(studio.cmd_daily, _cfg(td),
                               out=_json_out())
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)

    def test_batch_no_spend_execute_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(studio.cmd_batch, _cfg(td),
                               no_spend=True, execute=True,
                               out=_json_out())
            self.assertEqual(rc, 2)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 2)

    def test_batch_missing_queue_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = _capture(studio.cmd_batch, _cfg(td),
                               out=_json_out())
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)


class TestMainLevelContract(unittest.TestCase):
    """عقد فروع main() (script/produce/assemble/publish/schema/
    registry) عبر استدعاء main() مباشرة مع إعداد مؤقت."""

    def _main(self, td, argv):
        cfg = _cfg(td)
        buf = io.StringIO()
        # عيب CI (2026-11-29، جولة v0.1.64): أوامر produce/
        # assemble/publish من STAR_GATED_COMMANDS، وبوابة النجمة
        # تطبع تحذير fail-open على stdout عند أول استدعاء
        # لـmain() في عملية بلا حالة نجمة محفوظة وإدخال غير
        # تفاعلي — وهي حالة عدّاء CI دائمًا، بينما لا تحدث
        # محليًا إطلاقًا (star.json موجودة عند المالك) — فكسر
        # التحذير وثيقة JSON الواحدة المتوقعة. QISAS_SKIP_STAR_CHECK
        # هو مفتاح التعطيل الموثق في lib/star_gate.py نفسه؛
        # والتأكيدات (وثيقة واحدة + رمز الخروج) تبقى صارمة.
        with mock.patch.dict(os.environ,
                             {"QISAS_SKIP_STAR_CHECK": "1"}), \
                mock.patch.object(sys, "argv", argv), \
                mock.patch.object(studio, "load_config",
                                  return_value=cfg), \
                redirect_stdout(buf):
            rc = studio.main()
        return rc, buf.getvalue()

    def test_script_llm_failure_json(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(
                    studio, "_llm_chat",
                    side_effect=omniroute_client.OmniRouteError("x")):
                rc, out = self._main(
                    td, ["studio.py", "--json", "script",
                         "--story", "anza"])
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)
            self.assertIn("فشل توليد السيناريو", doc["error"])

    def test_produce_stage_error_json(self):
        from lib import openmontage_stage
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(
                    studio, "cmd_produce",
                    side_effect=openmontage_stage.StageError("x")):
                rc, out = self._main(
                    td, ["studio.py", "--json", "produce",
                         "--project", "no-such-project"])
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)
            self.assertIn("فشل التجهيز", doc["error"])

    def test_assemble_fake_run_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "assemble",
                     "--run", "no-such-run", "--out", "/tmp/x.mp4"])
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)

    def test_publish_bad_platform_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "publish",
                     "--video", "/tmp/nope.mp4", "--title", "T",
                     "--caption", "C", "--platforms", "badplatform"])
            self.assertEqual(rc, 2)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 2)

    def test_publish_missing_video_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "publish",
                     "--video", "/tmp/nope.mp4", "--title", "T",
                     "--caption", "C", "--platforms", "facebook",
                     "--dry-run"])
            self.assertEqual(rc, 1)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 1)

    def test_schema_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(td, ["studio.py", "schema"])
            self.assertEqual(rc, 0)
            # المخطط JSON منسّق (indent=2) — وثيقة واحدة متعددة
            # الأسطر، تُقرأ كاملة لا سطرًا واحدًا.
            doc = json.loads(out)
            self.assertEqual(doc["version"], studio.VERSION)
            self.assertIn("commands", doc)
            self.assertIn("exitCodes", doc)
            self.assertEqual(len(doc["exitCodes"]), 10)
            names = [c["name"] for c in doc["commands"]]
            for want in ("run", "produce", "assemble", "publish",
                         "script", "check", "run-queue", "batch",
                         "daily", "schema", "registry"):
                self.assertIn(want, names)

    def test_registry_list_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "registry", "list"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertIn("backends", doc["plugins"])
            self.assertIn("providers", doc["plugins"])
            self.assertIn("templates", doc["plugins"])

    def test_registry_info_unknown_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "registry", "info",
                     "backends", "nope"])
            self.assertEqual(rc, 7)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 7)

    def test_registry_health_templates_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "registry", "health",
                     "--kind", "templates"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(len(doc["health"]), 6)


class TestPublishDryRunContract(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg"),
                         "ffmpeg غير متاح")
    def test_publish_dry_run_json(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                 "-i", "color=c=black:s=720x1280:d=10",
                 "-an", video],
                check=True)
            # (إصلاح فشل CI على d2dd9ff4): النشر التجريبي يستدعي
            # publish.facebook_argv الذي يرفع PublishError إن لم
            # يجد facebook-cli — ومحليًا يُوجد عبر المرشح المطلق
            # /opt/hatch/bin/facebook-cli، أما على عدّاء CI فلا
            # هذا المسار موجود ولا facebook-cli في PATH فيرجع
            # cmd_publish الرمز 1. نضع facebook-cli وهميًا
            # تنفيذيًا في مجلد الاختبار المؤقت ونلحقه في مقدمة
            # PATH (إلحاق لا استبدال — الاختبار نفسه يستدعي
            # ffmpeg عبر subprocess) فيجده shutil.which دون
            # الاعتماد على أي مسار مضيف، ويمرّ عبر كود البحث
            # الحقيقي find_facebook_bin بدل ترقيعه.
            fake_fb = os.path.join(td, "facebook-cli")
            with open(fake_fb, "w") as fh:
                fh.write("#!/bin/sh\nexit 0\n")
            os.chmod(fake_fb, 0o755)
            with mock.patch.dict(
                    os.environ,
                    {"PATH": td + os.pathsep + os.environ["PATH"]}):
                rc, out = _capture(
                    studio.cmd_publish, _cfg(td), video, "قصة اختبار",
                    "قصة قصيرة عن الأمانة والصدق",
                    platforms=["facebook"], dry_run=True, skip_check=True,
                    page_id="123456789", out=_json_out())
            self.assertEqual(rc, 0)
            doc = _last_doc(out)
            self.assertTrue(doc["ok"])
            self.assertTrue(doc["dry_run"])
            self.assertEqual(doc["platforms"], ["facebook"])


class TestMetaCommandsContract(unittest.TestCase):
    """عقد أوامر المرحلة 5 (publish-meta / templates) وskillgen
    (المرحلة 3) عبر main() — إعداد مؤقت، بلا شبكة."""

    def _main(self, td, argv):
        cfg = _cfg(td)
        buf = io.StringIO()
        # QISAS_SKIP_STAR_CHECK=1: يعطّل بوابة النجمة أثناء
        # استدعاء main() داخل العملية (انظر التعليق في
        # TestMainLevelContract._main) — فلا يلوّث أي تحذير
        # fail-open وثيقة JSON المتوقعة على عدّاء CI.
        with mock.patch.dict(os.environ,
                             {"QISAS_SKIP_STAR_CHECK": "1"}), \
                mock.patch.object(sys, "argv", argv), \
                mock.patch.object(studio, "load_config",
                                  return_value=cfg), \
                redirect_stdout(buf):
            rc = studio.main()
        return rc, buf.getvalue()

    def test_templates_list_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "templates", "list"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual([t["name"] for t in doc["templates"]],
                             ["relatives_injustice", "parents",
                              "honesty_charity"])

    def test_templates_show_unknown_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "templates", "show", "nope"])
            self.assertEqual(rc, 7)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 7)

    def test_templates_outline_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "templates", "outline",
                     "honesty_charity", "--title", "الأمانة",
                     "--hero", "أحمد", "--situation", "وجد محفظة"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["title"], "الأمانة")

    def test_publish_meta_json(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(
                    studio, "_llm_chat",
                    side_effect=Exception("no llm")):
                rc, out = self._main(
                    td, ["studio.py", "--json", "publish-meta",
                         "--story", "رجل فقير وجد محفظة فأعادها"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertIn("title", doc)
            self.assertIn("description", doc)

    def test_skillgen_check_reports_drift(self):
        # SKILL.md اليدوي منحرف فعلًا قبل التوليد النهائي —
        # العقد هنا: تقرير صالح + رمز يطابق ok.
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "skillgen", "--check"])
            doc = _one_doc(out)
            self.assertEqual(rc, 0 if doc["ok"] else 1)
            self.assertIn("missing", doc)
            self.assertIn("extra", doc)

    def test_splice_skillgen_section(self):
        text = ("# مهارة\n\n> نسخة الاستوديو: v0.1.62 — أوامر "
                "حقيقية فقط من `studio.py`.\n\n## القواعد\n")
        new_text, changed = studio._splice_skillgen_section(
            text, "> نسخة الاستوديو: v0.1.64 — أوامر حقيقية فقط "
                  "من `studio.py`.",
            "## مرجع الأوامر (مولّد من المخطط الحي)\n\n- `run`\n")
        self.assertTrue(changed)
        self.assertIn("v0.1.64", new_text)
        self.assertIn("BEGIN GENERATED COMMANDS", new_text)
        self.assertIn("## مرجع الأوامر", new_text)
        # إدخال ثانٍ بلا تغيير (idempotent) عند تطابق القسم.
        new_text2, changed2 = studio._splice_skillgen_section(
            new_text, "> نسخة الاستوديو: v0.1.64 — أوامر حقيقية "
                      "فقط من `studio.py`.",
            "## مرجع الأوامر (مولّد من المخطط الحي)\n\n- `run`\n")
        self.assertFalse(changed2)
        self.assertEqual(new_text, new_text2)

    def test_skillgen_write_on_copy(self):
        import re as _re
        import subprocess as _sp
        with tempfile.TemporaryDirectory() as td:
            copy_path = os.path.join(td, "SKILL.md")
            shutil.copy(
                os.path.join(os.path.dirname(
                    os.path.dirname(os.path.abspath(__file__))),
                    "docs", "skill", "SKILL.md"),
                copy_path)
            # محاكاة SKILL.md قبل التوليد النهائي: أزل القسم
            # المولّد وأعد الترويسة لإصدار أقدم — فالنسخة
            # الحقيقية مولّدة أصلًا، والكتابة عليها مباشرة
            # بلا تغيير لا تختبر التوليد.
            with open(copy_path, encoding="utf-8") as f:
                stale = f.read()
            stale = _re.sub(
                r"<!-- BEGIN GENERATED COMMANDS \(skillgen\) -->"
                r".*?<!-- END GENERATED COMMANDS \(skillgen\) -->\n?",
                "", stale, flags=_re.S)
            stale = stale.replace(
                "> نسخة الاستوديو: v%s —" % studio.VERSION,
                "> نسخة الاستوديو: v0.1.62 —")
            with open(copy_path, "w", encoding="utf-8") as f:
                f.write(stale)
            out = _sp.run([sys.executable, "studio.py", "schema"],
                          capture_output=True, text=True,
                          cwd=os.path.dirname(os.path.dirname(
                              os.path.abspath(__file__)))).stdout
            schema = json.loads(out)
            changed, report = studio._skillgen_write(
                copy_path, schema, studio.VERSION)
            self.assertTrue(changed)
            from lib import skillgen
            with open(copy_path, encoding="utf-8") as f:
                after = f.read()
            self.assertTrue(
                skillgen.drift_report(schema, after)["ok"])
            changed2, _ = studio._skillgen_write(
                copy_path, schema, studio.VERSION)
            self.assertFalse(changed2)


class TestWaveCCommandsContract(unittest.TestCase):
    """عقد أوامر المرحلة 6 (groups / contract / capabilities)
    عبر main() — إعداد مؤقت، بلا شبكة؛ وفحص doctor يُحاكى
    في اختبار contract (الباقي فحوصات ثابتة فقط)."""

    def _main(self, td, argv):
        cfg = _cfg(td)
        buf = io.StringIO()
        # QISAS_SKIP_STAR_CHECK=1: يعطّل بوابة النجمة أثناء
        # استدعاء main() داخل العملية (انظر التعليق في
        # TestMainLevelContract._main) — فلا يلوّث أي تحذير
        # fail-open وثيقة JSON المتوقعة على عدّاء CI.
        with mock.patch.dict(os.environ,
                             {"QISAS_SKIP_STAR_CHECK": "1"}), \
                mock.patch.object(sys, "argv", argv), \
                mock.patch.object(studio, "load_config",
                                  return_value=cfg), \
                redirect_stdout(buf):
            rc = studio.main()
        return rc, buf.getvalue()

    def test_groups_list_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "groups", "list"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            # عقد JSON: مفاتيح المجموعات هي مفاتيح GROUPS الحالية
            # نفسها (8 مجموعات) — لا قائمة قديمة مثبتة تنكسر كلما
            # أُضيفت مجموعة؛ التغطية والعدد يحرسهما test_command_groups.
            self.assertEqual(set(doc["groups"]),
                             set(command_groups.GROUPS))
            self.assertEqual(len(doc["groups"]), 8)
            for members in doc["groups"].values():
                self.assertTrue(members)
            # كل عضو {name, experimental, display} — التجريبي
            # معلَّم في JSON كما في العرض البشري.
            def names(group):
                return [c["name"] for c in doc["groups"][group]]
            self.assertIn("run", names("video"))
            self.assertIn("seo-check", names("growth"))
            self.assertIn("doctor", names("reliability"))
            self.assertIn("today", names("reliability"))
            self.assertIn("team", names("team"))
            exp = {c["name"]: c for c in doc["groups"]["reliability"]}
            self.assertTrue(exp["run-policy"]["experimental"])
            self.assertEqual(exp["run-policy"]["display"],
                             "run-policy (تجريبي)")
            self.assertFalse(exp["doctor"]["experimental"])

    def test_groups_show_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "groups", "show",
                     "growth"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["group"], "growth")
            self.assertIn("seo-check",
                          [c["name"] for c in doc["commands"]])
            self.assertTrue(all("experimental" in c
                                for c in doc["commands"]))

    def test_groups_list_human(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(td, ["studio.py", "groups", "list"])
            self.assertEqual(rc, 0)
            self.assertIn("video: run", out)
            self.assertIn("growth: seo-check", out)

    def test_capabilities_list_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "capabilities", "list"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(len(doc["capabilities"]), 11)
            ids = [c["id"] for c in doc["capabilities"]]
            self.assertIn("concat-no-generation", ids)

    def test_capabilities_show_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "capabilities", "show",
                     "concat-no-generation"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["capability"]["id"],
                             "concat-no-generation")
            self.assertEqual(doc["capability"]["status"],
                             "not-supported")

    def test_capabilities_show_unknown_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "capabilities", "show",
                     "nope"])
            self.assertEqual(rc, 7)
            doc = _one_doc(out)
            self.assertFalse(doc["ok"])
            self.assertEqual(doc["exitCode"], 7)

    def test_capabilities_check_json(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._main(
                td, ["studio.py", "--json", "capabilities", "check"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertEqual(doc["missing"], [])

    def test_contract_json(self):
        from lib import test_contract as _tc
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(
                    _tc, "check_doctor",
                    return_value={"ok": True, "returncode": 0,
                                  "stdout": "", "stderr": "",
                                  "timed_out": False,
                                  "detail": "doctor ناجح (رمز 0)"}):
                rc, out = self._main(
                    td, ["studio.py", "--json", "contract"])
            self.assertEqual(rc, 0)
            doc = _one_doc(out)
            self.assertTrue(doc["ok"])
            self.assertTrue(doc["checks"]["schema"]["ok"])
            self.assertTrue(doc["checks"]["eval_set"]["ok"])
            self.assertTrue(doc["checks"]["skill_drift"]["ok"])
            self.assertTrue(doc["checks"]["doctor"]["ok"])
            self.assertEqual(doc["checks"]["skill_drift"]["missing"], [])
            self.assertEqual(doc["checks"]["skill_drift"]["extra"], [])


if __name__ == "__main__":
    unittest.main()
