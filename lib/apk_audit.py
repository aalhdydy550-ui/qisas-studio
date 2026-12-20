#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص APK ساكن قبل التسليم — ``apk-audit``.

الاستوديو يبني ويسلّم APKs أحيانًا (تطبيق النفق، ورشتي)، ودرس
تحليل MADOO-PRO (2026-12-14) أن أخطر عيب ثقة قد يمرّ صامتًا:
APK موقّع بمفتاح Android Debug العام، وصلاحية
``REQUEST_INSTALL_PACKAGES`` للتحديث الذاتي، وسطح صلاحيات
ومكونات مصدّرة لا يراه أحد قبل التسليم. هذا الأمر يفحص APK
محليًا فحصًا ساكنًا خالصًا — بلا شبكة وبلا تنفيذ أي كود منه:

(أ) التوقيع: شهادات ``META-INF/*.RSA|DSA|EC`` (v1) وكتلة توقيع
    v2/v3 (``APK Sig Block 42``)، وكشف توقيع Debug من اسم
    الشهادة (``CN=Android Debug``) أو اسم ملفها (``DEBUG.*``)؛
(ب) ``AndroidManifest.xml`` الثنائي (AXML) بتحليل بايثون خالص:
    الحزمة والإصدار وSDK، الصلاحيات (مع تمييز الخطرة
    و``REQUEST_INSTALL_PACKAGES`` والمهجورة)، المكونات
    المصدّرة صراحةً أو ضمنيًا عبر intent-filter، وسمات
    التطبيق (debuggable/allowBackup/usesCleartextTraffic)؛
(ج) المكتبات الأصلية لكل معمارية وحجمها (تضخّم الحجم بأربع
    معماريات درس ثانٍ من التحليل نفسه).

الخروج 1 عند وجود نتيجة حرجة (توقيع Debug أو debuggable)،
و``--strict`` يجعل التحذيرات أيضًا تُسقط الفحص — بوابة تسليم.
``--json`` يطبع وثيقة واحدة بدل التقرير العربي.

الاستخدام::

    python3 studio.py apk-audit app.apk
    python3 studio.py apk-audit app.apk --strict --json

مذكرة ربط: الأمر ``apk-audit`` في ``studio.py`` يستدعي
``main()`` هنا؛ لا تربط من هذا الملف. من الصفر بالكامل —
بلا كود منسوخ من أي تطبيق محلَّل.
"""

import argparse
import json
from pathlib import Path
import struct
import sys
import zipfile

# صلاحيات خطرة (runtime) أو خاصة تستحق أن تُرى قبل التسليم.
_DANGEROUS = frozenset({
    "android.permission.CAMERA",
    "android.permission.RECORD_AUDIO",
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.ACCESS_COARSE_LOCATION",
    "android.permission.ACCESS_BACKGROUND_LOCATION",
    "android.permission.READ_CONTACTS",
    "android.permission.WRITE_CONTACTS",
    "android.permission.GET_ACCOUNTS",
    "android.permission.READ_CALL_LOG",
    "android.permission.WRITE_CALL_LOG",
    "android.permission.CALL_PHONE",
    "android.permission.READ_PHONE_STATE",
    "android.permission.READ_PHONE_NUMBERS",
    "android.permission.SEND_SMS",
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.READ_EXTERNAL_STORAGE",
    "android.permission.WRITE_EXTERNAL_STORAGE",
    "android.permission.MANAGE_EXTERNAL_STORAGE",
    "android.permission.READ_MEDIA_IMAGES",
    "android.permission.READ_MEDIA_VIDEO",
    "android.permission.READ_MEDIA_AUDIO",
    "android.permission.BODY_SENSORS",
    "android.permission.ACTIVITY_RECOGNITION",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.QUERY_ALL_PACKAGES",
    "android.permission.BIND_ACCESSIBILITY_SERVICE",
    "android.permission.BIND_DEVICE_ADMIN",
})
# صلاحيات مهجورة/مستبدَلة — وجودها علامة قالب قديم.
_DEPRECATED = {
    "android.permission.USE_FINGERPRINT": "استُبدلت بـUSE_BIOMETRIC",
    "android.permission.GET_TASKS": "مهجورة منذ API 21",
    "android.permission.AUTHENTICATE_ACCOUNTS": "مهجورة منذ API 23",
}
_INSTALL_PACKAGES = "android.permission.REQUEST_INSTALL_PACKAGES"
_COMPONENT_TAGS = ("activity", "activity-alias", "service",
                   "receiver", "provider")


# ---------------------------------------------------------------- AXML

def _read_string_pool(data, offset):
    """يقرأ تجمع نصوص AXML (UTF-8 أو UTF-16) ويرجع قائمة النصوص."""
    _type, header_size, _size = struct.unpack_from("<HHI", data, offset)
    count, _styles, flags, strings_start = struct.unpack_from(
        "<IIII", data, offset + 8)
    utf8 = bool(flags & 0x100)
    offsets_at = offset + header_size
    base = offset + strings_start
    strings = []
    for index in range(count):
        (rel,) = struct.unpack_from("<I", data, offsets_at + 4 * index)
        pos = base + rel
        if utf8:
            # طولان بصيغة u8len: عدد الحروف ثم عدد البايتات.
            for _ in range(2):
                first = data[pos]
                pos += 2 if first & 0x80 else 1
            end = data.index(b"\x00", pos)
            strings.append(data[pos:end].decode("utf-8", "replace"))
        else:
            (length,) = struct.unpack_from("<H", data, pos)
            pos += 2
            if length & 0x8000:
                (low,) = struct.unpack_from("<H", data, pos)
                pos += 2
                length = ((length & 0x7FFF) << 16) | low
            raw = data[pos:pos + 2 * length]
            strings.append(raw.decode("utf-16-le", "replace"))
    return strings


def _typed_value(data_type, value, strings):
    """يحوّل قيمة سمة مكتوبة النوع إلى قيمة بايثون."""
    if data_type == 0x03:  # TYPE_STRING
        return strings[value] if 0 <= value < len(strings) else ""
    if data_type in (0x10, 0x11):  # int dec/hex
        return value if value < 0x80000000 else value - 0x100000000
    if data_type == 0x12:  # boolean
        return value != 0
    if data_type in (0x01, 0x02):  # reference/attribute
        return "@%08x" % value
    return value


def parse_axml(data):
    """يحلّل AndroidManifest.xml الثنائي إلى شجرة عناصر.

    كل عنصر: ``{"name", "attrs": {اسم محلي: قيمة}, "children"}``.
    يرفع ``ValueError`` إن لم تكن البيانات AXML صالحًا.
    """
    if len(data) < 8:
        raise ValueError("بيانات قصيرة جدًا ليست AXML")
    magic, _file_size = struct.unpack_from("<II", data, 0)
    if magic != 0x00080003:
        raise ValueError("ليست AXML ثنائية (magic=%08x)" % magic)
    strings = []
    root = None
    stack = []
    offset = 8
    while offset + 8 <= len(data):
        chunk_type, header_size, chunk_size = struct.unpack_from(
            "<HHI", data, offset)
        if chunk_size < 8 or offset + chunk_size > len(data) + 8:
            break
        if chunk_type == 0x0001:  # string pool
            strings = _read_string_pool(data, offset)
        elif chunk_type == 0x0102:  # start element
            (_line, _comment, _ns, name_idx, attr_start, attr_size,
             attr_count, _id, _cls, _style) = struct.unpack_from(
                 "<IIIIHHHHHH", data, offset + 8)
            # attr_start نسبةً إلى بداية بنية الامتداد (offset+16).
            attrs = {}
            for i in range(attr_count):
                at = offset + 16 + attr_start + i * attr_size
                _ans, aname, raw, _vsize, _res0, vtype, vdata = \
                    struct.unpack_from("<IIIHBBI", data, at)
                key = strings[aname] if 0 <= aname < len(strings) \
                    else str(aname)
                if raw != 0xFFFFFFFF and 0 <= raw < len(strings):
                    attrs[key] = strings[raw]
                else:
                    attrs[key] = _typed_value(vtype, vdata, strings)
            element = {
                "name": strings[name_idx]
                        if 0 <= name_idx < len(strings) else "",
                "attrs": attrs,
                "children": [],
            }
            if stack:
                stack[-1]["children"].append(element)
            elif root is None:
                root = element
            stack.append(element)
        elif chunk_type == 0x0103:  # end element
            if stack:
                stack.pop()
        offset += chunk_size
    if root is None:
        raise ValueError("لا عنصر جذر في AXML")
    return root


# -------------------------------------------------------------- التوقيع

def _cert_names(der):
    """يستخرج قيم CN وO من شهادة DER بمسح OIDs المعروفة.

    مسح بسيط مقصود: يبحث عن ``55 04 03`` (CN) و``55 04 0A`` (O)
    متبوعةً بقيمة نصية ASN.1 — يكفي لكشف ``Android Debug`` وعرض
    هوية الموقّع، بلا محلّل X.509 كامل.
    """
    names = {"CN": [], "O": []}
    for oid, key in ((b"\x55\x04\x03", "CN"), (b"\x55\x04\x0a", "O")):
        pos = 0
        while True:
            pos = der.find(oid, pos)
            if pos < 0 or pos + 5 > len(der):
                break
            tag, length = der[pos + 3], der[pos + 4]
            start = pos + 5
            if length & 0x80:  # طول طويل — تخطَّ هذا الموضع
                pos += 3
                continue
            raw = der[start:start + length]
            encoding = "utf-16-be" if tag == 0x1E else "utf-8"
            try:
                value = raw.decode(encoding)
            except UnicodeDecodeError:
                value = raw.decode("latin-1", "replace")
            if value and value not in names[key]:
                names[key].append(value)
            pos = start + length
    return names


def _has_signing_block(path):
    """هل توجد كتلة توقيع v2/v3 قبل الدليل المركزي؟"""
    try:
        with open(path, "rb") as handle:
            handle.seek(0, 2)
            size = handle.tell()
            tail_len = min(size, 65557)  # EOCD + تعليق أقصى
            handle.seek(size - tail_len)
            tail = handle.read()
            eocd = tail.rfind(b"PK\x05\x06")
            if eocd < 0:
                return False
            (cd_offset,) = struct.unpack_from("<I", tail, eocd + 16)
            if cd_offset < 16:
                return False
            handle.seek(cd_offset - 16)
            return handle.read(16) == b"APK Sig Block 42"
    except OSError:
        return False


# ---------------------------------------------------------------- الفحص

def _finding(level, code, message):
    return {"level": level, "code": code, "message": message}


def _component_exported(element, target_sdk):
    """(مصدَّر؟، ضمني؟، لانشر؟) لمكون من المانيفست."""
    attrs = element["attrs"]
    has_filter = any(child["name"] == "intent-filter"
                     for child in element["children"])
    launcher = False
    for child in element["children"]:
        if child["name"] != "intent-filter":
            continue
        actions = {c["attrs"].get("name")
                   for c in child["children"] if c["name"] == "action"}
        categories = {c["attrs"].get("name")
                      for c in child["children"]
                      if c["name"] == "category"}
        if ("android.intent.action.MAIN" in actions
                and "android.intent.category.LAUNCHER" in categories):
            launcher = True
    exported = attrs.get("exported")
    if isinstance(exported, bool):
        return exported, False, launcher
    if element["name"] == "provider":
        # الافتراضي false منذ targetSdk 17.
        return (target_sdk is not None and target_sdk < 17), \
            has_filter, launcher
    if has_filter:
        # ضمني: مصدَّر قبل API 31، وخطأ تركيب بعده إن غاب التصريح.
        return True, True, launcher
    return False, False, launcher


def audit_apk(path):
    """يفحص APK محليًا ويرجع تقريرًا قاموسيًا (بلا شبكة/تنفيذ)."""
    path = Path(path)
    report = {
        "path": str(path),
        "size": path.stat().st_size if path.exists() else 0,
        "package": None, "version_code": None, "version_name": None,
        "min_sdk": None, "target_sdk": None,
        "permissions": [], "exported_components": [],
        "native_libs": {}, "dex_files": [],
        "signing": {"v1_certs": [], "signing_block": False,
                    "debug": False},
        "findings": [],
    }
    findings = report["findings"]
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        findings.append(_finding(
            "critical", "not-an-apk",
            "لا يُفتح كحزمة ZIP/APK: %s" % exc))
        return report
    with archive:
        names = archive.namelist()
        for name in names:
            info = archive.getinfo(name)
            if name.startswith("lib/") and name.endswith(".so"):
                abi = name.split("/")[1]
                entry = report["native_libs"].setdefault(
                    abi, {"count": 0, "bytes": 0})
                entry["count"] += 1
                entry["bytes"] += info.file_size
            elif name.endswith(".dex"):
                report["dex_files"].append(
                    {"name": name, "bytes": info.file_size})
            elif (name.startswith("META-INF/")
                    and name.upper().endswith((".RSA", ".DSA", ".EC"))):
                cert = _cert_names(archive.read(name))
                cert["file"] = name
                report["signing"]["v1_certs"].append(cert)
                # الحسم بالشهادة لا باسم الملف: اسم DEBUG.* قد يأتي
                # من alias لمفتاح خاص (شوهد حيًا: CN=Worshaty في
                # DEBUG.RSA) — فلا حرج إلا بـCN=Android Debug نفسه.
                if "Android Debug" in cert["CN"]:
                    report["signing"]["debug"] = True
                elif Path(name).stem.upper() == "DEBUG":
                    cert["debug_filename"] = True
        manifest_data = None
        if "AndroidManifest.xml" in names:
            manifest_data = archive.read("AndroidManifest.xml")
    report["signing"]["signing_block"] = _has_signing_block(path)

    # --- التوقيع
    if report["signing"]["debug"]:
        findings.append(_finding(
            "critical", "debug-signing",
            "موقّع بمفتاح Android Debug العام — أي شخص يقدر يوقّع "
            "نسخة معدّلة بنفس المفتاح، فلا ثقة في التحديث فوقه "
            "ولا في فحص أصالة. وقّع بمفتاح إصدار خاص قبل التسليم"))
    elif not report["signing"]["v1_certs"] \
            and not report["signing"]["signing_block"]:
        findings.append(_finding(
            "critical", "unsigned",
            "لا شهادة توقيع v1 ولا كتلة توقيع v2/v3 — APK غير موقّع"))
    elif not report["signing"]["signing_block"]:
        findings.append(_finding(
            "info", "v1-only-signing",
            "توقيع v1 فقط (بلا كتلة v2/v3) — مقبول للأجهزة القديمة "
            "لكن v2 أسرع تحققًا وأقوى"))
    for cert in report["signing"]["v1_certs"]:
        if cert.get("debug_filename"):
            findings.append(_finding(
                "info", "debug-filename",
                "ملف الشهادة اسمه %s لكن CN=%s — الاسم وحده لا "
                "يعني مفتاح Debug؛ تأكد فقط أن المفتاح خاص ومحفوظ"
                % (cert["file"], "/".join(cert["CN"]) or "؟")))
    if len(report["signing"]["v1_certs"]) > 1:
        findings.append(_finding(
            "warn", "multiple-certs",
            "%d شهادات توقيع v1 — تأكد أن التعدد مقصود"
            % len(report["signing"]["v1_certs"])))

    # --- المانيفست
    if manifest_data is None:
        findings.append(_finding(
            "critical", "no-manifest",
            "لا AndroidManifest.xml داخل الحزمة"))
        return report
    try:
        root = parse_axml(manifest_data)
    except (ValueError, struct.error, IndexError) as exc:
        findings.append(_finding(
            "critical", "bad-manifest",
            "تعذّر تحليل AndroidManifest.xml الثنائي: %s" % exc))
        return report
    attrs = root["attrs"]
    report["package"] = attrs.get("package")
    report["version_code"] = attrs.get("versionCode")
    report["version_name"] = attrs.get("versionName")
    application = None
    for child in root["children"]:
        if child["name"] == "uses-sdk":
            report["min_sdk"] = child["attrs"].get("minSdkVersion")
            report["target_sdk"] = child["attrs"].get(
                "targetSdkVersion")
        elif child["name"] in ("uses-permission",
                               "uses-permission-sdk-23"):
            name = child["attrs"].get("name")
            if name:
                report["permissions"].append(name)
        elif child["name"] == "application":
            application = child
    target_sdk = report["target_sdk"]
    if isinstance(target_sdk, str):  # مرجع مورد — عاملْه كمجهول
        target_sdk = None

    for permission in report["permissions"]:
        if permission == _INSTALL_PACKAGES:
            findings.append(_finding(
                "warn", "install-packages",
                "REQUEST_INSTALL_PACKAGES: التطبيق يثبّت APKs "
                "(تحديث ذاتي خارج المتجر) — تأكد أن مصدر التحديث "
                "وتحقق توقيعه موثوقان، خصوصًا مع توقيع Debug"))
        elif permission in _DANGEROUS:
            findings.append(_finding(
                "warn", "dangerous-permission",
                "صلاحية خطرة: %s" % permission))
        elif permission in _DEPRECATED:
            findings.append(_finding(
                "info", "deprecated-permission",
                "صلاحية مهجورة %s (%s)"
                % (permission, _DEPRECATED[permission])))

    if application is not None:
        app_attrs = application["attrs"]
        if app_attrs.get("debuggable") is True:
            findings.append(_finding(
                "critical", "debuggable",
                "android:debuggable=true — نسخة تصحيح لا تُسلَّم"))
        if app_attrs.get("allowBackup") is not False:
            findings.append(_finding(
                "warn", "allow-backup",
                "allowBackup غير معطَّل (الافتراضي true) — بيانات "
                "التطبيق قابلة للنسخ عبر adb/النسخ السحابي"))
        cleartext = app_attrs.get("usesCleartextTraffic")
        if cleartext is True or (cleartext is None
                                 and target_sdk is not None
                                 and target_sdk < 28):
            findings.append(_finding(
                "warn", "cleartext",
                "usesCleartextTraffic مسموح — حركة HTTP صريحة "
                "ممكنة؛ عطّله أو قيّده بـnetworkSecurityConfig"))
        for child in application["children"]:
            if child["name"] not in _COMPONENT_TAGS:
                continue
            exported, implicit, launcher = _component_exported(
                child, target_sdk)
            if not exported:
                continue
            name = child["attrs"].get("name", "?")
            report["exported_components"].append({
                "tag": child["name"], "name": name,
                "implicit": implicit, "launcher": launcher,
                "permission": child["attrs"].get("permission"),
            })
            if launcher:
                continue
            if implicit and target_sdk is not None \
                    and target_sdk >= 31:
                findings.append(_finding(
                    "warn", "implicit-exported",
                    "%s %s له intent-filter بلا android:exported "
                    "صريح مع targetSdk %d — خطأ تركيب على "
                    "Android 12+" % (child["name"], name, target_sdk)))
            elif not child["attrs"].get("permission"):
                findings.append(_finding(
                    "warn", "exported-component",
                    "%s مصدَّر بلا صلاحية حارسة: %s"
                    % (child["name"], name)))

    abis = report["native_libs"]
    if len(abis) > 2:
        total = sum(e["bytes"] for e in abis.values())
        findings.append(_finding(
            "info", "many-abis",
            "مكتبات أصلية لـ%d معماريات (%s) بحجم %.1fMB — "
            "تقليصها لمعماريتي ARM يوفّر حجمًا كبيرًا عادةً"
            % (len(abis), "، ".join(sorted(abis)),
               total / 1048576)))
    return report


_LEVEL_AR = {"critical": "حرج", "warn": "تحذير", "info": "ملحوظة"}


def render_report(report):
    """يحوّل تقرير الفحص إلى نص عربي مقروء."""
    lines = ["فحص APK ساكن: %s (%.1fKB)"
             % (report["path"], report["size"] / 1024)]
    if report["package"]:
        lines.append("الحزمة: %s — إصدار %s (%s)، SDK %s–%s"
                     % (report["package"], report["version_name"],
                        report["version_code"], report["min_sdk"],
                        report["target_sdk"]))
    signing = report["signing"]
    certs = "، ".join(
        "%s [CN=%s]" % (c["file"], "/".join(c["CN"]) or "؟")
        for c in signing["v1_certs"]) or "لا شهادات v1"
    lines.append("التوقيع: %s؛ كتلة v2/v3: %s"
                 % (certs, "موجودة" if signing["signing_block"]
                    else "غائبة"))
    lines.append("الصلاحيات (%d): %s"
                 % (len(report["permissions"]),
                    "، ".join(report["permissions"]) or "لا شيء"))
    exported = report["exported_components"]
    lines.append("المكونات المصدّرة (%d): %s"
                 % (len(exported),
                    "، ".join("%s %s" % (c["tag"], c["name"])
                              for c in exported) or "لا شيء"))
    if report["native_libs"]:
        lines.append("المكتبات الأصلية: %s"
                     % "، ".join(
                         "%s: %d ملفًا %.1fMB"
                         % (abi, e["count"], e["bytes"] / 1048576)
                         for abi, e in sorted(
                             report["native_libs"].items())))
    if report["dex_files"]:
        lines.append("ملفات dex: %s"
                     % "، ".join("%s %.1fKB"
                                 % (d["name"], d["bytes"] / 1024)
                                 for d in report["dex_files"]))
    if report["findings"]:
        lines.append("النتائج:")
        for finding in report["findings"]:
            lines.append("- [%s] %s"
                         % (_LEVEL_AR.get(finding["level"],
                                          finding["level"]),
                            finding["message"]))
    else:
        lines.append("النتائج: نظيف — لا ملاحظات.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="فحص APK ساكن قبل التسليم (توقيع/صلاحيات/"
                    "مكونات مصدّرة/معماريات) بلا شبكة وبلا تنفيذ")
    parser.add_argument("apk", help="مسار ملف APK المحلي")
    parser.add_argument("--strict", action="store_true",
                        help="التحذيرات أيضًا تُسقط الفحص (بوابة "
                             "تسليم)")
    parser.add_argument("--json", action="store_true", dest="json_out",
                        help="اطبع التقرير JSON بدل النص العربي")
    args = parser.parse_args(argv)
    if not Path(args.apk).is_file():
        print("لا ملف APK في: %s" % args.apk, file=sys.stderr)
        return 2
    report = audit_apk(args.apk)
    if args.json_out:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        print(render_report(report))
    levels = {f["level"] for f in report["findings"]}
    if "critical" in levels or (args.strict and "warn" in levels):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
