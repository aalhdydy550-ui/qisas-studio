#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حارس الإصدار (lib.release_guard) — نمط AlphaCLI §4.1.

تعمل بـ `env -u PYTHONNOUSERSITE STUDIO_ENV_RESTORED=1 python3
-m unittest tests.test_release_guard -v` من ~/workspace/studio.

الـfixtures تحت tests/fixtures/release-guard/ — منها «معطوب معروف»
يعيد إنتاج الكشف (tainted-*.bin / tainted.zip / tainted.apk)،
وAPK بلا versionName (no-version.apk)، وAPK بمانيفست ثنائي
(binary-manifest.apk) لحكم «غير معروف»، ونظيفة (clean.*).
"""
import os
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import release_guard

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "fixtures", "release-guard")

IDENTITIES = ["/home/hatch", "/home/runner", "hatch"]


def _fixture(name):
    return os.path.join(FIXTURES, name)


def _kinds(result):
    return [f["kind"] for f in result["findings"]]


class TestBuilderIdentityScan(unittest.TestCase):
    def test_ascii_home_path_detected(self):
        result = release_guard.check([_fixture("tainted-ascii.bin")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "fail")
        hits = [f for f in result["findings"]
                if f["kind"] == "builder_identity"
                and f["identity"] == "/home/hatch"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["encoding"], "ascii")
        self.assertTrue(hits[0]["offsets"])
        self.assertIsNone(hits[0]["entry"])

    def test_utf16le_home_path_detected(self):
        result = release_guard.check([_fixture("tainted-utf16.bin")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "fail")
        hits = [f for f in result["findings"]
                if f["kind"] == "builder_identity"
                and f["identity"] == "/home/hatch"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["encoding"], "utf-16le")

    def test_builder_path_inside_zip_entry(self):
        result = release_guard.check([_fixture("tainted.zip")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "fail")
        hits = [f for f in result["findings"]
                if f["kind"] == "builder_identity"]
        self.assertTrue(hits)
        self.assertTrue(any(f["entry"] == "assets/data.txt"
                            for f in hits))
        self.assertTrue(any(f["identity"] == "/home/runner"
                            for f in hits))

    def test_builder_path_inside_apk_entry(self):
        result = release_guard.check([_fixture("tainted.apk")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "fail")
        hits = [f for f in result["findings"]
                if f["kind"] == "builder_identity"]
        self.assertTrue(any(f["entry"] == "assets/config.txt"
                            for f in hits))

    def test_account_name_detected(self):
        with tempfile.NamedTemporaryFile("wb", suffix=".bin",
                                         delete=False) as fh:
            fh.write(b"built by hatch on this machine\n")
            path = fh.name
        try:
            result = release_guard.check([path], identities=["hatch"])
            self.assertEqual(result["verdict"], "fail")
            self.assertIn("builder_identity", _kinds(result))
        finally:
            os.unlink(path)


class TestApkVersionMetadata(unittest.TestCase):
    def test_apk_without_version_name_reported(self):
        # بلا aapt2 في PATH هنا: الـmanifest نصي فيقطع بغياب versionName.
        result = release_guard.check([_fixture("no-version.apk")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "fail")
        missing = [f for f in result["findings"]
                   if f["kind"] == "version_missing"]
        self.assertEqual(len(missing), 1)
        self.assertIn("versionName", missing[0]["detail"])

    def test_apk_with_version_passes_without_aapt2(self):
        result = release_guard.check([_fixture("clean.apk")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["findings"], [])

    def test_binary_manifest_is_unknown_not_pass_or_fail(self):
        result = release_guard.check([_fixture("binary-manifest.apk")],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "unknown")
        unknown = [f for f in result["findings"]
                   if f["kind"] == "version_unknown"]
        self.assertEqual(len(unknown), 1)
        self.assertNotIn("version_missing", _kinds(result))

    def _write_fake_aapt2(self, directory, badging_line):
        path = os.path.join(directory, "aapt2")
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\nprintf '%%s\\n' '%s'\n"
                     % badging_line.replace("'", "'\\''"))
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
        return path

    def test_aapt2_reports_version_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = self._write_fake_aapt2(
                tmp, "package: name='com.example' versionCode='3' "
                     "versionName='1.2.0'")
            result = release_guard.check([_fixture("clean.apk")],
                                         identities=IDENTITIES, aapt2=fake)
            self.assertEqual(result["verdict"], "pass")
            self.assertEqual(result["findings"], [])

    def test_aapt2_reports_version_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = self._write_fake_aapt2(
                tmp, "package: name='com.example' versionCode='3'")
            result = release_guard.check([_fixture("clean.apk")],
                                         identities=IDENTITIES, aapt2=fake)
            self.assertEqual(result["verdict"], "fail")
            self.assertIn("version_missing", _kinds(result))

    def test_broken_aapt2_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = os.path.join(tmp, "aapt2")
            with open(fake, "w") as fh:
                fh.write("#!/bin/sh\nexit 1\n")
            os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR)
            result = release_guard.check([_fixture("clean.apk")],
                                         identities=IDENTITIES, aapt2=fake)
            self.assertEqual(result["verdict"], "unknown")
            self.assertIn("version_unknown", _kinds(result))


class TestCleanAndStructure(unittest.TestCase):
    def test_clean_fixtures_pass_with_no_findings(self):
        result = release_guard.check(
            [_fixture("clean.txt"), _fixture("clean.zip")],
            identities=IDENTITIES)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["files_checked"], 2)

    def test_directory_walk(self):
        result = release_guard.check([FIXTURES], identities=IDENTITIES)
        # المجلد يحوي المعطوب والنظيف معًا: الحكم fail لا pass.
        self.assertEqual(result["verdict"], "fail")
        self.assertGreaterEqual(result["files_checked"], 9)

    def test_missing_path_reported(self):
        result = release_guard.check(["/no/such/path.bin"],
                                     identities=IDENTITIES)
        self.assertEqual(result["verdict"], "fail")
        self.assertIn("missing_path", _kinds(result))

    def test_check_returns_verdict_and_findings(self):
        result = release_guard.check([_fixture("clean.txt")],
                                     identities=IDENTITIES)
        self.assertEqual(set(result), {"verdict", "findings",
                                       "files_checked"})
        self.assertEqual(result["verdict"], "pass")

    def test_default_identities_cover_current_home(self):
        identities = release_guard.default_identities()
        self.assertIn(os.path.expanduser("~"), identities)
        self.assertIn("/home/runner", identities)

    def test_cli_exit_codes(self):
        self.assertEqual(
            release_guard.main([_fixture("clean.txt")]), 0)
        # الـfixture يحوي حرفيًا "/home/hatch"؛ مرّرها صراحةً
        # لتظل الهوية مطابَقة على أي مضيف (على CI لا يغطيها
        # default_identities() فيرجع main() ‏0 خطأً).
        self.assertEqual(
            release_guard.main([_fixture("tainted-ascii.bin"),
                                "--identity", "/home/hatch"]), 1)
        self.assertEqual(
            release_guard.main([_fixture("binary-manifest.apk")]), 1)


if __name__ == "__main__":
    unittest.main()
