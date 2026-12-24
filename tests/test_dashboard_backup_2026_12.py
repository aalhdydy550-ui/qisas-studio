#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات اللوحة المحلية ولقطة النسخ الأسبوعية (2026-12-13)."""
import os
import tarfile
import tempfile
import unittest
import unittest.mock
from datetime import datetime, timedelta

from lib import backup_snapshot as bs
from lib import local_dashboard as ld


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _fake_studio(root):
    studio = os.path.join(root, "studio")
    _write(os.path.join(studio, "studio.py"),
           'VERSION = "9.9.9"\n')
    _write(os.path.join(studio, "config.example.yaml"), "x: 1\n")
    _write(os.path.join(studio, "config.yaml"), "secret: nope\n")
    _write(os.path.join(studio, "lib", "mod.py"), "# code\n")
    _write(os.path.join(studio, "tests", "test_mod.py"),
           "import unittest\n"
           "class T(unittest.TestCase):\n"
           "    def test_a(self): pass\n"
           "    def test_b(self): pass\n")
    _write(os.path.join(root, "studio-work", "novel-03",
                        "published-tracker.md"), "# tracker\n")
    _write(os.path.join(root, "studio-work", "survey-x",
                        "REPORT-AR.md"), "# report\n")
    return studio


class TestLocalDashboard(unittest.TestCase):
    def test_generate_page_with_status_and_reports(self):
        with tempfile.TemporaryDirectory() as root:
            studio = _fake_studio(root)
            out = os.path.join(studio, "dashboard.html")
            path, status = ld.generate(
                out, studio_dir=studio, workspace_dir=root,
                now=datetime(2026, 12, 13, 18, 46))
            self.assertEqual(path, out)
            self.assertEqual(status["version"], "9.9.9")
            self.assertEqual(status["tests"], 2)
            self.assertTrue(status["commands"] > 0)
            with open(out, encoding="utf-8") as fh:
                page = fh.read()
            self.assertIn("v9.9.9", page)
            self.assertIn("survey-x", page)
            self.assertIn("REPORT-AR.md", page)
            self.assertNotIn("http://", page)
            self.assertNotIn("https://", page.replace(
                "https://github.com/aalhdydy550-ui", ""))


class TestBackupSnapshot(unittest.TestCase):
    def test_snapshot_excludes_secrets_and_prunes(self):
        with tempfile.TemporaryDirectory() as root:
            studio = _fake_studio(root)
            out_dir = os.path.join(root, "backups")
            base = datetime(2026, 12, 13, 3, 0, 0)
            report = None
            for i in range(5):
                report = bs.make_snapshot(
                    out_dir=out_dir, studio_dir=studio,
                    workspace_dir=root, keep=4,
                    now=base + timedelta(weeks=i))
            snaps = [n for n in os.listdir(out_dir)
                     if n.endswith(".tar.gz")]
            self.assertEqual(len(snaps), 4)
            self.assertEqual(report["secret_scan"], "clean")
            self.assertTrue(os.path.isfile(report["path"] + ".sha256"))
            # تدقيق 2026-12-20: اللقطة وبصمتها 0600 لا 0644.
            self.assertEqual(
                os.stat(report["path"]).st_mode & 0o777, 0o600)
            self.assertEqual(
                os.stat(report["path"] + ".sha256").st_mode
                & 0o777, 0o600)
            with tarfile.open(report["path"], "r:gz") as tar:
                names = tar.getnames()
            self.assertIn("studio/config.example.yaml", names)
            self.assertIn(
                "studio-work/novel-03/published-tracker.md", names)
            self.assertNotIn("studio/config.yaml", names)
            self.assertFalse(any(".config" in n for n in names))

    def test_secret_content_fails_closed(self):
        with tempfile.TemporaryDirectory() as root:
            studio = _fake_studio(root)
            fake = "AIza" + "A" * 35
            _write(os.path.join(studio, "lib", "leak.py"),
                   'KEY = "%s"\n' % fake)
            with self.assertRaises(bs.SnapshotError):
                bs.make_snapshot(
                    out_dir=os.path.join(root, "backups"),
                    studio_dir=studio, workspace_dir=root)


class TestPruneRatchet20261224(unittest.TestCase):
    def _snap(self, out, stamp, sha=True):
        path = os.path.join(
            out, bs.PREFIX + stamp + ".tar.gz")
        _write(path, "x")
        if sha:
            _write(path + ".sha256", "y")
        return path

    def test_prune_missing_sha_is_fine(self):
        with tempfile.TemporaryDirectory() as out:
            old = self._snap(out, "20260101-000000", sha=False)
            self._snap(out, "20260108-000000")
            removed = bs.prune(out, keep=1)
            self.assertEqual(removed, [old])
            self.assertFalse(os.path.exists(old))

    def test_prune_failure_is_loud_not_swallowed(self):
        with tempfile.TemporaryDirectory() as out:
            self._snap(out, "20260101-000000")
            self._snap(out, "20260108-000000")
            real_remove = os.remove

            def flaky(path):
                if path.endswith(".sha256"):
                    raise PermissionError("locked")
                return real_remove(path)

            with unittest.mock.patch.object(
                    bs.os, "remove", side_effect=flaky):
                with self.assertRaises(bs.SnapshotError):
                    bs.prune(out, keep=1)

if __name__ == "__main__":
    unittest.main()
