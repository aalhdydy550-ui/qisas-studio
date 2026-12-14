#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار عيبين مثبتين (2026-12-14):

(أ) `status` كان يقول «الحكم: جاهز ✅» بينما الذاكرة المتاحة
0.7/7.8 جيجا (8%) وسطرها يحذّر «الريندر قد يفشل» — الحكم
الآن يعكس التحذير: «غير جاهز للريندر» للحرجة و«جاهز مع
تحذير» للضيقة/المجهولة، ولا ✅ إلا بذاكرة كافية فعلًا.

(ب) `version` كان يقول «آخر نسخة محفوظة على GitHub (التزام
9cd34238)» وهو سجل مزامنة محلي قديم لا آخر دفع فعلي — الآن
«آخر مزامنة مسجلة محليًا» مع تاريخها إن توفر، وتنبيه صريح
أن نسخة أحدث قد توجد، بلا ادعاء أنها الأحدث.
"""
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import status_ar, version_info


class TestStatusVerdictMemory(unittest.TestCase):
    def test_critical_memory_not_ready_for_render(self):
        # حالة البلاغ: 0.7 جيجا متاحة من 7.8.
        verdict, warnings = status_ar.verdict_line([], 716)
        self.assertIn("غير جاهز للريندر", verdict)
        self.assertNotIn("جاهز ✅", verdict)
        self.assertIn("الريندر قد يفشل", verdict)
        self.assertTrue(warnings)
        # الحكم وسطر الذاكرة متفقان على نفس القراءة.
        self.assertIn("الريندر قد يفشل",
                      status_ar.memory_line(716, 7987))

    def test_tight_memory_ready_with_warning(self):
        verdict, warnings = status_ar.verdict_line([], 1500)
        self.assertIn("جاهز مع تحذير", verdict)
        self.assertNotIn("✅", verdict)
        self.assertTrue(warnings)

    def test_unknown_memory_ready_with_warning(self):
        verdict, warnings = status_ar.verdict_line([], None)
        self.assertIn("جاهز مع تحذير", verdict)
        self.assertIn("تعذّرت قراءة الذاكرة", verdict)
        self.assertTrue(warnings)

    def test_enough_memory_plain_ready(self):
        verdict, warnings = status_ar.verdict_line([], 4096)
        self.assertIn("جاهز ✅", verdict)
        self.assertEqual(warnings, [])

    def test_missing_plus_critical_keeps_both(self):
        verdict, warnings = status_ar.verdict_line(
            ["~/x: غير موجود"], 512)
        self.assertIn("ينقصك كذا", verdict)
        self.assertIn("غير موجود", verdict)
        self.assertIn("الريندر قد يفشل", verdict)
        self.assertTrue(warnings)

    def test_threshold_boundaries(self):
        self.assertEqual(status_ar.memory_level(1023), "critical")
        self.assertEqual(status_ar.memory_level(1024), "tight")
        self.assertEqual(status_ar.memory_level(2047), "tight")
        self.assertEqual(status_ar.memory_level(2048), "ok")
        self.assertEqual(status_ar.memory_level(None), "unknown")

    def test_cmd_status_verdict_reflects_low_memory(self):
        cfg = {"omniroute": {"base_url": "http://localhost:20128"},
               "openmontage": {"root": "/tmp"},
               "concat": {"bin": os.path.abspath(__file__)},
               "headless": {"editor": os.path.abspath(__file__)}}
        resp = mock.MagicMock()
        resp.status = 200
        resp.__enter__ = mock.MagicMock(return_value=resp)
        resp.__exit__ = mock.MagicMock(return_value=False)
        patches = [
            mock.patch("studio.urllib.request.urlopen",
                       return_value=resp),
            mock.patch("studio.subprocess.run",
                       return_value=mock.MagicMock(
                           stdout="provider-x active\n")),
            mock.patch("studio.shutil_which",
                       return_value="/usr/bin/x"),
            mock.patch.object(status_ar, "read_memory_mb",
                              return_value=(716, 7987)),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = studio.cmd_status(cfg)
        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertTrue(out.splitlines()[0].startswith(
            "الحكم: غير جاهز للريندر"), out)
        self.assertNotIn("جاهز ✅", out)
        self.assertIn("الريندر قد يفشل", out)
        buf = io.StringIO()
        with redirect_stdout(buf):
            studio.cmd_status(cfg, as_json=True)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])  # الطبقات سليمة؛ التحذير ذاكرة
        self.assertIn("غير جاهز للريندر", data["verdict"])
        self.assertTrue(data["warnings"])


class TestVersionHonestSync(unittest.TestCase):
    def _log(self, entries):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(entries, f)
        self.addCleanup(os.unlink, path)
        return path

    def test_no_claim_of_latest_on_github(self):
        path = self._log([{
            "owner": "aalhdydy550-ui", "repo": "qisas-studio",
            "branch": "main",
            "commit_sha": "9cd3423895b5ff24fa0456e4eb26a104d9569fd5",
            "paths": ["studio.py"]}])
        state = version_info.read_sync_state(path)
        text = version_info.format_version("0.2.1", state)
        self.assertIn("آخر مزامنة مسجلة محليًا", text)
        self.assertIn("9cd34238", text)
        self.assertIn("قد توجد نسخة أحدث على GitHub", text)
        self.assertNotIn("آخر نسخة محفوظة على GitHub", text)
        doc = version_info.version_dict("0.2.1", state)
        self.assertTrue(doc["update"]["may_be_stale"])
        self.assertEqual(doc["update"]["source"], "local_sync_log")

    def test_entry_date_shown_when_present(self):
        path = self._log([{
            "owner": "o", "repo": "r",
            "commit_sha": "abcdef1234567890",
            "synced_at": "2026-12-06T15:26:39"}])
        state = version_info.read_sync_state(path)
        self.assertEqual(state["date"], "2026-12-06")
        self.assertFalse(state["date_is_log_mtime"])
        text = version_info.format_version("0.2.1", state)
        self.assertIn("بتاريخ 2026-12-06", text)
        doc = version_info.version_dict("0.2.1", state)
        self.assertEqual(doc["update"]["date"], "2026-12-06")

    def test_log_mtime_named_as_such_when_no_entry_date(self):
        path = self._log([{
            "owner": "o", "repo": "r",
            "commit_sha": "abcdef1234567890"}])
        stamp = datetime.datetime(2026, 12, 6, 15, 26).timestamp()
        os.utime(path, (stamp, stamp))
        state = version_info.read_sync_state(path)
        self.assertEqual(state["date"], "2026-12-06")
        self.assertTrue(state["date_is_log_mtime"])
        text = version_info.format_version("0.2.1", state)
        self.assertIn("آخر تحديث للسجل المحلي بتاريخ 2026-12-06",
                      text)


if __name__ == "__main__":
    unittest.main()
