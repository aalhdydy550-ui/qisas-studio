#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات فحص APK الساكن (``lib/apk_audit``) — درس MADOO-PRO.

مكتبة قياسية فقط، بلا شبكة وبلا APK حقيقي: مانيفست AXML ثنائي
يُبنى هنا من الصفر (تجمع نصوص UTF-8 + عناصر/سمات مكتوبة النوع)
ويُحزم في ZIP مؤقت مع شهادات DER اصطناعية.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import apk_audit

STUDIO_ROOT = Path(__file__).resolve().parent.parent


def _u8len(value):
    return bytes([value]) if value < 0x80 else bytes(
        [0x80 | (value >> 8), value & 0xFF])


def build_axml(elements):
    """يبني AXML من قائمة (اسم، سمات، أبناء) متداخلة.

    قيمة السمة: str أو int أو bool — تُكتب كنوعها الحقيقي.
    """
    strings = []

    def intern(text):
        if text not in strings:
            strings.append(text)
        return strings.index(text)

    def collect(node):
        name, attrs, children = node
        intern(name)
        for key, value in attrs.items():
            intern(key)
            if isinstance(value, str):
                intern(value)
        for child in children:
            collect(child)

    for element in elements:
        collect(element)

    pool_data = b""
    offsets = []
    for text in strings:
        offsets.append(len(pool_data))
        encoded = text.encode("utf-8")
        pool_data += _u8len(len(text)) + _u8len(len(encoded)) \
            + encoded + b"\x00"
    while len(pool_data) % 4:
        pool_data += b"\x00"
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    pool = struct.pack("<HHIIIII", 0x0001, header_size,
                       strings_start + len(pool_data), len(strings),
                       0, 0x100, strings_start) \
        + struct.pack("<I", 0) \
        + b"".join(struct.pack("<I", off) for off in offsets) \
        + pool_data

    def chunk(node):
        name, attrs, children = node
        attr_bytes = b""
        for key, value in attrs.items():
            if isinstance(value, bool):
                raw, vtype, vdata = 0xFFFFFFFF, 0x12, int(value)
            elif isinstance(value, int):
                raw, vtype, vdata = 0xFFFFFFFF, 0x10, value
            else:
                raw = vtype_data = intern(value)
                vtype, vdata = 0x03, vtype_data
            attr_bytes += struct.pack(
                "<IIIHBBI", 0xFFFFFFFF, intern(key), raw, 8, 0,
                vtype, vdata)
        start = struct.pack(
            "<HHIIIIIHHHHHH", 0x0102, 16, 36 + len(attr_bytes), 0,
            0xFFFFFFFF, 0xFFFFFFFF, intern(name), 20, 20,
            len(attrs), 0, 0, 0) + attr_bytes
        body = b"".join(chunk(child) for child in children)
        end = struct.pack("<HHIIIII", 0x0103, 16, 24, 0, 0xFFFFFFFF,
                          0xFFFFFFFF, intern(name))
        return start + body + end

    body = pool + b"".join(chunk(element) for element in elements)
    return struct.pack("<II", 0x00080003, 8 + len(body)) + body


def fake_cert(cn, org=None):
    """DER اصطناعي فيه CN/O بصيغة OID + UTF8String."""
    der = b"\x30\x82\x01\x00"  # غلاف شكلي — المسح لا يفك البنية
    der += b"\x55\x04\x03\x0c" + bytes([len(cn)]) + cn.encode()
    if org:
        der += b"\x55\x04\x0a\x0c" + bytes([len(org)]) + org.encode()
    return der


def manifest(permissions=(), app_attrs=None, components=(),
             target=34):
    app = dict(app_attrs or {})
    return build_axml([("manifest", {
        "package": "com.example.app", "versionCode": 7,
        "versionName": "1.2",
    }, [
        ("uses-sdk", {"minSdkVersion": 24,
                      "targetSdkVersion": target}, []),
    ] + [("uses-permission", {"name": perm}, [])
         for perm in permissions]
      + [("application", app, list(components))])])


def launcher():
    return ("activity", {"name": ".MainActivity", "exported": True}, [
        ("intent-filter", {}, [
            ("action", {"name": "android.intent.action.MAIN"}, []),
            ("category",
             {"name": "android.intent.category.LAUNCHER"}, []),
        ]),
    ])


class ApkAuditTest(unittest.TestCase):
    def _audit(self, manifest_bytes, certs=None, extra=None):
        certs = {"META-INF/CERT.RSA": fake_cert("Example Dev")} \
            if certs is None else certs
        with tempfile.NamedTemporaryFile(
                suffix=".apk", delete=False) as handle:
            path = handle.name
        try:
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("AndroidManifest.xml", manifest_bytes)
                archive.writestr("classes.dex", b"dex\n035\x00")
                for name, data in certs.items():
                    archive.writestr(name, data)
                for name, data in (extra or {}).items():
                    archive.writestr(name, data)
            return apk_audit.audit_apk(path), path
        except Exception:
            os.unlink(path)
            raise

    def _codes(self, report):
        return {f["code"]: f["level"] for f in report["findings"]}

    def test_clean_apk_parses_and_passes(self):
        report, path = self._audit(manifest(
            permissions=["android.permission.INTERNET"],
            app_attrs={"allowBackup": False,
                       "usesCleartextTraffic": False},
            components=[launcher()]))
        try:
            self.assertEqual(report["package"], "com.example.app")
            self.assertEqual(report["version_code"], 7)
            self.assertEqual(report["version_name"], "1.2")
            self.assertEqual(report["min_sdk"], 24)
            self.assertEqual(report["target_sdk"], 34)
            self.assertEqual(report["permissions"],
                             ["android.permission.INTERNET"])
            self.assertEqual(len(report["exported_components"]), 1)
            self.assertTrue(
                report["exported_components"][0]["launcher"])
            codes = self._codes(report)
            self.assertNotIn("debug-signing", codes)
            self.assertNotIn("exported-component", codes)
            # v1 فقط ملحوظة لا أكثر.
            self.assertEqual(codes.get("v1-only-signing"), "info")
            self.assertEqual(
                apk_audit.main([path]), 0)
        finally:
            os.unlink(path)

    def test_debug_signing_is_critical(self):
        report, path = self._audit(
            manifest(app_attrs={"allowBackup": False}),
            certs={"META-INF/DEBUG.RSA":
                   fake_cert("Android Debug", "Android")})
        try:
            self.assertTrue(report["signing"]["debug"])
            self.assertEqual(self._codes(report)["debug-signing"],
                             "critical")
            self.assertEqual(apk_audit.main([path]), 1)
        finally:
            os.unlink(path)

    def test_debug_filename_with_private_cn_is_not_critical(self):
        # درس حي: DEBUG.RSA قد يحمل مفتاحًا خاصًا (CN مختلف).
        report, path = self._audit(
            manifest(app_attrs={"allowBackup": False}),
            certs={"META-INF/DEBUG.RSA": fake_cert("Worshaty")})
        try:
            self.assertFalse(report["signing"]["debug"])
            codes = self._codes(report)
            self.assertNotIn("debug-signing", codes)
            self.assertEqual(codes.get("debug-filename"), "info")
        finally:
            os.unlink(path)

    def test_unsigned_is_critical(self):
        report, path = self._audit(
            manifest(app_attrs={"allowBackup": False}), certs={})
        try:
            self.assertEqual(self._codes(report)["unsigned"],
                             "critical")
        finally:
            os.unlink(path)

    def test_install_packages_and_dangerous_and_deprecated(self):
        report, path = self._audit(manifest(
            permissions=[
                "android.permission.REQUEST_INSTALL_PACKAGES",
                "android.permission.CAMERA",
                "android.permission.USE_FINGERPRINT",
            ],
            app_attrs={"allowBackup": False}))
        try:
            codes = self._codes(report)
            self.assertEqual(codes["install-packages"], "warn")
            self.assertEqual(codes["dangerous-permission"], "warn")
            self.assertEqual(codes["deprecated-permission"], "info")
            # التحذير لا يُسقط بلا --strict، ويُسقط معه.
            self.assertEqual(apk_audit.main([path]), 0)
            self.assertEqual(
                apk_audit.main([path, "--strict"]), 1)
        finally:
            os.unlink(path)

    def test_debuggable_backup_cleartext(self):
        report, path = self._audit(manifest(app_attrs={
            "debuggable": True, "usesCleartextTraffic": True}))
        try:
            codes = self._codes(report)
            self.assertEqual(codes["debuggable"], "critical")
            self.assertEqual(codes["allow-backup"], "warn")
            self.assertEqual(codes["cleartext"], "warn")
        finally:
            os.unlink(path)

    def test_exported_component_without_permission(self):
        receiver = ("receiver", {"name": ".BootReceiver",
                                 "exported": True}, [])
        guarded = ("service", {"name": ".SyncService",
                               "exported": True,
                               "permission": "com.example.GUARD"}, [])
        hidden = ("activity", {"name": ".Inner",
                               "exported": False}, [])
        report, path = self._audit(manifest(
            app_attrs={"allowBackup": False},
            components=[launcher(), receiver, guarded, hidden]))
        try:
            names = {c["name"]
                     for c in report["exported_components"]}
            self.assertEqual(names, {".MainActivity", ".BootReceiver",
                                     ".SyncService"})
            messages = [f["message"] for f in report["findings"]
                        if f["code"] == "exported-component"]
            self.assertEqual(len(messages), 1)
            self.assertIn(".BootReceiver", messages[0])
        finally:
            os.unlink(path)

    def test_implicit_exported_target31(self):
        activity = ("activity", {"name": ".ShareActivity"}, [
            ("intent-filter", {}, [
                ("action",
                 {"name": "android.intent.action.SEND"}, []),
            ]),
        ])
        report, path = self._audit(manifest(
            app_attrs={"allowBackup": False},
            components=[activity], target=34))
        try:
            self.assertEqual(
                self._codes(report)["implicit-exported"], "warn")
            self.assertTrue(
                report["exported_components"][0]["implicit"])
        finally:
            os.unlink(path)

    def test_native_libs_many_abis(self):
        extra = {"lib/%s/libx.so" % abi: b"\x7fELF" + b"\0" * 100
                 for abi in ("arm64-v8a", "armeabi-v7a", "x86",
                             "x86_64")}
        report, path = self._audit(
            manifest(app_attrs={"allowBackup": False}), extra=extra)
        try:
            self.assertEqual(sorted(report["native_libs"]),
                             ["arm64-v8a", "armeabi-v7a", "x86",
                              "x86_64"])
            self.assertEqual(self._codes(report)["many-abis"], "info")
        finally:
            os.unlink(path)

    def test_not_an_apk_and_missing_file(self):
        with tempfile.NamedTemporaryFile(
                suffix=".apk", delete=False) as handle:
            handle.write(b"not a zip")
            path = handle.name
        try:
            report = apk_audit.audit_apk(path)
            self.assertEqual(self._codes(report)["not-an-apk"],
                             "critical")
        finally:
            os.unlink(path)
        self.assertEqual(
            apk_audit.main(["/nonexistent/nope.apk"]), 2)

    def test_json_output_is_one_document(self):
        report, path = self._audit(
            manifest(app_attrs={"allowBackup": False}))
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = apk_audit.main([path, "--json"])
            self.assertEqual(rc, 0)
            doc = json.loads(out.getvalue())
            self.assertEqual(doc["package"], "com.example.app")
            self.assertIn("findings", doc)
        finally:
            os.unlink(path)

    def test_axml_rejects_plain_xml(self):
        with self.assertRaises(ValueError):
            apk_audit.parse_axml(b"<?xml version='1.0'?><manifest/>")


class ApkAuditWiringTest(unittest.TestCase):
    def test_command_registered_in_group_and_help(self):
        from lib import command_groups, help_ar
        self.assertIn("apk-audit",
                      command_groups.GROUPS["reliability"])
        entries = {entry[0] for entry in help_ar.COMMANDS}
        self.assertIn("apk-audit", entries)


if __name__ == "__main__":
    unittest.main()
