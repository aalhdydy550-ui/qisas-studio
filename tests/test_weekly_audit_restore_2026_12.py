#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات التقرير الأسبوعي وتدقيق الأوامر واسترجاع النسخ."""
import hashlib
import os
import tarfile
import tempfile
import unittest
from datetime import datetime, timezone

from lib import backup_restore, command_audit, weekly_report


class TestWeeklyReport(unittest.TestCase):
    def test_report_combines_sections(self):
        board = {"generated_at": "2026-12-14T00:00:00+00:00",
                  "youtube": {}, "facebook": {}, "tiktok": {}}
        text = weekly_report.build_weekly_report(
            board=board, records=[], backup_dir="/nonexistent",
            now=datetime(2026, 12, 14, tzinfo=timezone.utc))
        self.assertIn("التقرير الأسبوعي", text)
        self.assertIn("ذاكرة الأداء: عينة 0", text)
        self.assertIn("لا لقطة أسبوعية", text)

    def test_report_loads_perf_records_from_file(self):
        # انحدار 2026-12-14: load_records يرجع قاموسًا فيه
        # records/bad_lines — تمرير القاموس كله إلى suggest
        # كان يفجّر التقرير الأسبوعي بـAttributeError.
        import json
        from unittest import mock

        from lib import perf_memory
        rows = [
            {"platform": "youtube", "title": "قصة أ",
             "hook": "هوك قصير", "source": "اختبار",
             "views": 100, "duration_s": 55,
             "published_at": "2026-12-10T09:00:00",
             "measured_at": "2026-12-12T09:00:00"},
            {"platform": "facebook", "title": "قصة ب",
             "hook": "هوك آخر أطول قليلًا هنا", "source": "اختبار",
             "views": 250, "duration_s": None,
             "published_at": "2026-12-11T20:30:00"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "perf.jsonl")
            with open(path, "w", encoding="utf-8") as fh:
                for row in rows:
                    fh.write(json.dumps(row, ensure_ascii=False)
                             + "\n")
                fh.write("سطر فاسد\n")
            board = {"generated_at": "2026-12-14T00:00:00+00:00",
                     "youtube": {}, "facebook": {}, "tiktok": {}}
            with mock.patch.object(perf_memory, "DEFAULT_FILE",
                                   path):
                text = weekly_report.build_weekly_report(
                    board=board, backup_dir="/nonexistent",
                    now=datetime(2026, 12, 14,
                                 tzinfo=timezone.utc))
        self.assertIn("ذاكرة الأداء: عينة 2", text)
        self.assertIn("سطرًا فاسدًا", text)

    def test_backup_status_sha_and_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            snap = os.path.join(
                tmp, "studio-weekly-20261201-000000.tar.gz")
            with open(snap, "wb") as fh:
                fh.write(b"fake")
            digest = hashlib.sha256(b"fake").hexdigest()
            with open(snap + ".sha256", "w") as fh:
                fh.write(digest + "  x\n")
            old = datetime(2026, 12, 1, tzinfo=timezone.utc)
            os.utime(snap, (old.timestamp(), old.timestamp()))
            status = weekly_report.backup_status(
                tmp, now=datetime(2026, 12, 14,
                                  tzinfo=timezone.utc))
            self.assertTrue(status["available"])
            self.assertTrue(status["sha256_ok"])
            self.assertTrue(status["stale"])


class TestCommandAudit(unittest.TestCase):
    def test_tiers(self):
        rows = command_audit.audit(
            names=["daily", "orphan-cmd", "doc-only"],
            cron_text="run studio.py daily now",
            doc_text="doc-only is documented",
            test_text="")
        by = {r["command"]: r["tier"] for r in rows}
        self.assertEqual(by["daily"], "حي مجدول")
        self.assertEqual(by["doc-only"], "موثّق/مختبَر بلا جدولة")
        self.assertEqual(by["orphan-cmd"], "مرشح إخفاء/دمج")
        text = command_audit.format_audit(rows)
        self.assertIn("orphan-cmd", text)
        self.assertIn("لا حذف", text)

    def test_word_boundary_no_partial(self):
        rows = command_audit.audit(
            names=["run"], cron_text="running daily-run",
            doc_text="", test_text="")
        self.assertEqual(rows[0]["cron"], 0)


class TestBackupRestore(unittest.TestCase):
    def _make_snapshot(self, tmp, with_studio=True):
        src = os.path.join(tmp, "src")
        os.makedirs(os.path.join(src, "lib"))
        os.makedirs(os.path.join(src, "tests"))
        if with_studio:
            with open(os.path.join(src, "studio.py"), "w") as fh:
                fh.write("import sys\n"
                         "print('studio 9.9.9-test')\n")
        with open(os.path.join(src, "AGENTS.md"), "w") as fh:
            fh.write("# x\n")
        snap = os.path.join(
            tmp, "studio-weekly-20261213-000000.tar.gz")
        with tarfile.open(snap, "w:gz") as tar:
            tar.add(src, arcname=".")
        digest = hashlib.sha256()
        with open(snap, "rb") as fh:
            digest.update(fh.read())
        with open(snap + ".sha256", "w") as fh:
            fh.write(digest.hexdigest() + "  x\n")
        return snap

    def test_restore_ok_and_cleaned(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_snapshot(tmp)
            result = backup_restore.verify_restore(backup_dir=tmp)
            self.assertTrue(result["ok"], result["steps"])
            self.assertTrue(result["temp_cleaned"])
            self.assertIn("9.9.9", result["version_output"])

    def test_restore_bad_sha_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            snap = self._make_snapshot(tmp)
            with open(snap + ".sha256", "w") as fh:
                fh.write("0" * 64 + "  x\n")
            result = backup_restore.verify_restore(backup_dir=tmp)
            self.assertFalse(result["ok"])
            # تدقيق 2026-12-20: بصمة خاطئة = لا فكّ ولا تشغيل
            # كود اللقطة أصلًا، لا مجرد ok=False في النهاية.
            names = [step[0] for step in result["steps"]]
            self.assertNotIn("فك الأرشيف", names)
            self.assertNotIn("studio.py version", names)

    def test_restore_empty_sha_fails_without_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            snap = self._make_snapshot(tmp)
            with open(snap + ".sha256", "w") as fh:
                fh.write("")
            result = backup_restore.verify_restore(backup_dir=tmp)
            self.assertFalse(result["ok"])
            self.assertEqual(len(result["steps"]), 1)

    def test_no_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = backup_restore.verify_restore(backup_dir=tmp)
            self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
