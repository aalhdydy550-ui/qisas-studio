#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس الإصدار — يمنع شحن منتج «يبدو برمجية خبيثة».

نمط AlphaCLI §4.1 (من الصفر، بلا نسخ كود): مسح الملفات المشحونة
(APK النفق + حزم الاستوديو) بحثًا عن هوية الباني — مسارات home
واسم الحساب كنص ASCII وUTF-16LE — في الملفات نفسها وداخل مداخل
أرشيفات ZIP/APK، والتحقق من وجود بيانات الإصدار قبل الشحن.

هذه طبقة «هوية الباني وبيانات الإصدار» فوق مهارة فحص تسليم APK
الموجودة (ABI/توقيع/min-SDK)؛ لا تحل محلها ولا تفحص التوقيع.

الاستخدام البرمجي::

    from lib import release_guard
    result = release_guard.check(["app.apk", "dist/"])
    result["verdict"]  # "pass" | "fail" | "unknown"
    result["findings"]  # قائمة قواميس، كل واحد: kind/path/...

واجهة سطر الأوامر (تُربط لاحقًا بأمر `release-guard` في studio.py)::

    python3 -m lib.release_guard app.apk dist/

قواعد الحكم:
- أي مطابقة لهوية الباني -> خطأ، والحكم ``fail``.
- غياب versionName/versionCode في APK ثابت بدليل قاطع -> خطأ.
- تعذّر إثبات بيانات الإصدار (لا aapt2 والـmanifest ثنائي AXML)
  -> حكم ``unknown`` صريح، لا تخمين بالتمرير ولا بالفشل.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile

# مداخل الأرشيف الأكبر من هذا تُتخطى بإنذار بدل قراءتها كلها.
MAX_ENTRY_BYTES = 64 * 1024 * 1024

# مسار home الافتراضي لمشغّلات CI (GitHub Actions) — ليس على هذا الجهاز.
CI_BUILDER_HOME = "/home/runner"

_VERSION_NAME_RE = re.compile(r"""versionName\s*=\s*['"]([^'"]+)['"]""")
_VERSION_CODE_RE = re.compile(r"""versionCode\s*=\s*['"]([^'"]+)['"]""")


def default_identities():
    """هويات الباني الافتراضية: home الحالي + اسم الحساب + home الـCI."""
    identities = []
    home = os.path.expanduser("~")
    if home and home != "~":
        identities.append(home)
    user = os.environ.get("USER") or os.environ.get("USERNAME") or ""
    if user:
        identities.append(user)
        if home:
            identities.append(os.path.join(os.path.dirname(home), user))
    identities.append(CI_BUILDER_HOME)
    seen = set()
    out = []
    for ident in identities:
        if ident and ident not in seen:
            seen.add(ident)
            out.append(ident)
    return out


def _encodings(identity):
    """التمثيلان الممسوحان لكل هوية: ASCII وUTF-16LE."""
    return (
        ("ascii", identity.encode("utf-8", "surrogateescape")),
        ("utf-16le", identity.encode("utf-16-le")),
    )


def _scan_bytes(data, identities, path, entry=None):
    """ابحث عن كل هوية في بايتات `data`؛ أرجع قائمة نتائج."""
    findings = []
    for identity in identities:
        for encoding, needle in _encodings(identity):
            start = 0
            offsets = []
            while True:
                idx = data.find(needle, start)
                if idx < 0:
                    break
                offsets.append(idx)
                start = idx + 1
                if len(offsets) >= 10:
                    break
            if offsets:
                findings.append({
                    "kind": "builder_identity",
                    "severity": "error",
                    "path": path,
                    "entry": entry,
                    "identity": identity,
                    "encoding": encoding,
                    "offsets": offsets,
                    "detail": (
                        "هوية الباني %r ظهرت %d مرة/مرات (%s) في %s"
                        % (identity, len(offsets), encoding,
                           entry or path)
                    ),
                })
    return findings


def _scan_zip_entries(path, identities):
    """افحص بايتات كل مدخل في أرشيف ZIP/APK."""
    findings = []
    try:
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if info.file_size > MAX_ENTRY_BYTES:
                    findings.append({
                        "kind": "skipped_large_entry",
                        "severity": "unknown",
                        "path": path,
                        "entry": info.filename,
                        "identity": None,
                        "encoding": None,
                        "offsets": [],
                        "detail": (
                            "مدخل %s أكبر من حد المسح (%d بايت) — لم يُفحص"
                            % (info.filename, MAX_ENTRY_BYTES)
                        ),
                    })
                    continue
                try:
                    data = zf.read(info.filename)
                except (KeyError, zipfile.BadZipFile, OSError) as exc:
                    findings.append({
                        "kind": "unreadable_entry",
                        "severity": "unknown",
                        "path": path,
                        "entry": info.filename,
                        "identity": None,
                        "encoding": None,
                        "offsets": [],
                        "detail": "تعذّرت قراءة المدخل %s: %s"
                                  % (info.filename, exc),
                    })
                    continue
                findings.extend(
                    _scan_bytes(data, identities, path, entry=info.filename))
    except zipfile.BadZipFile:
        pass
    return findings


def _manifest_text(path):
    """أرجع نص AndroidManifest.xml إن كان XML نصيًا، وإلا None.

    الـmanifest الثنائي (AXML) يرجع None — فحص البايتات عنه غير
    حاسم، فيُحكم «غير معروف» بدل التخمين.
    """
    try:
        with zipfile.ZipFile(path) as zf:
            try:
                raw = zf.read("AndroidManifest.xml")
            except KeyError:
                return None
    except (zipfile.BadZipFile, OSError):
        return None
    for encoding in ("utf-8", "utf-16"):
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        stripped = text.lstrip("\ufeff \t\r\n")
        if stripped.startswith("<") or stripped.startswith("<?xml"):
            return text
        return None
    return None


def _apk_version_via_aapt2(path, aapt2):
    """بيانات الإصدار عبر `aapt2 dump badging`.

    ترجع (version_name, version_code, error) حيث error نص عند تعذّر
    التشغيل أو التحليل، وإلا None.
    """
    try:
        proc = subprocess.run(
            [aapt2, "dump", "badging", path],
            capture_output=True, text=True, errors="replace", timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, None, "تعذّر تشغيل aapt2: %s" % exc
    if proc.returncode != 0:
        return None, None, "aapt2 خرج بالرمز %d: %s" % (
            proc.returncode, proc.stderr.strip()[:200])
    out = proc.stdout
    name = _VERSION_NAME_RE.search(out)
    code = _VERSION_CODE_RE.search(out)
    return (
        name.group(1) if name else None,
        code.group(1) if code else None,
        None,
    )


def _check_apk_version(path, aapt2):
    """فحص بيانات إصدار APK؛ أرجع قائمة نتائج (قد تكون فارغة)."""
    if aapt2 is None:
        aapt2 = shutil.which("aapt2")
    if aapt2:
        name, code, error = _apk_version_via_aapt2(path, aapt2)
        if error is not None:
            return [{
                "kind": "version_unknown",
                "severity": "unknown",
                "path": path,
                "entry": None,
                "identity": None,
                "encoding": None,
                "offsets": [],
                "detail": "تعذّر إثبات بيانات إصدار APK عبر aapt2 (%s) — "
                          "الحكم «غير معروف» لا تمرير ولا فشل" % error,
            }]
        missing = [label for label, val in
                   (("versionName", name), ("versionCode", code)) if not val]
        if missing:
            return [{
                "kind": "version_missing",
                "severity": "error",
                "path": path,
                "entry": None,
                "identity": None,
                "encoding": None,
                "offsets": [],
                "detail": "APK بلا بيانات إصدار (%s) حسب aapt2 dump badging"
                          % ", ".join(missing),
            }]
        return []
    # بلا aapt2: الـmanifest النصي وحده يثبت الغياب قطعًا.
    text = _manifest_text(path)
    if text is None:
        return [{
            "kind": "version_unknown",
            "severity": "unknown",
            "path": path,
            "entry": None,
            "identity": None,
            "encoding": None,
            "offsets": [],
            "detail": "لا aapt2 متاح وAndroidManifest.xml ثنائي (AXML) أو "
                      "غائب — لا يمكن إثبات versionName/versionCode من "
                      "البايتات؛ الحكم «غير معروف» لا تخمين",
        }]
    missing = [label for label, rx in
               (("versionName", _VERSION_NAME_RE),
                ("versionCode", _VERSION_CODE_RE)) if not rx.search(text)]
    if missing:
        return [{
            "kind": "version_missing",
            "severity": "error",
            "path": path,
            "entry": None,
            "identity": None,
            "encoding": None,
            "offsets": [],
            "detail": "APK بلا بيانات إصدار (%s) في AndroidManifest.xml"
                      % ", ".join(missing),
        }]
    return []


def _collect_files(paths):
    """وسّع قائمة مسارات إلى ملفات؛ والمسارات المفقودة تُبلَّغ."""
    files = []
    missing = []
    for path in paths:
        if os.path.isdir(path):
            for root, _dirs, names in os.walk(path):
                for name in sorted(names):
                    files.append(os.path.join(root, name))
        elif os.path.isfile(path):
            files.append(path)
        else:
            missing.append(path)
    return files, missing


def check(paths, identities=None, aapt2=None):
    """افحص `paths` (ملفات أو مجلدات) وأرجع حكمًا + نتائج.

    ``identities``: هويات باني إضافية/بديلة (الافتراضي من
    :func:`default_identities`). ``aapt2``: مسار ثنائي aapt2 أو None
    للبحث في PATH؛ يُمرَّر في الاختبارات كـaapt2 مزيّف.

    النتيجة::

        {"verdict": "pass" | "fail" | "unknown",
         "findings": [...], "files_checked": int}
    """
    if identities is None:
        identities = default_identities()
    findings = []
    files, missing = _collect_files(paths)
    for path in missing:
        findings.append({
            "kind": "missing_path",
            "severity": "error",
            "path": path,
            "entry": None,
            "identity": None,
            "encoding": None,
            "offsets": [],
            "detail": "المسار غير موجود: %s" % path,
        })
    for path in files:
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            findings.append({
                "kind": "unreadable_file",
                "severity": "unknown",
                "path": path,
                "entry": None,
                "identity": None,
                "encoding": None,
                "offsets": [],
                "detail": "تعذّرت قراءة الملف: %s" % exc,
            })
            continue
        findings.extend(_scan_bytes(data, identities, path))
        if zipfile.is_zipfile(path):
            findings.extend(_scan_zip_entries(path, identities))
        if path.lower().endswith(".apk"):
            findings.extend(_check_apk_version(path, aapt2))
    verdict = "pass"
    if any(f["severity"] == "error" for f in findings):
        verdict = "fail"
    elif any(f["severity"] == "unknown" for f in findings):
        verdict = "unknown"
    return {"verdict": verdict, "findings": findings,
            "files_checked": len(files)}


def main(argv=None):
    """دخول CLI (لاحقًا: أمر `release-guard` في studio.py)."""
    parser = argparse.ArgumentParser(
        prog="release-guard",
        description="حارس الإصدار: مسح الملفات المشحونة بحثًا عن هوية "
                    "الباني والتحقق من بيانات الإصدار.",
    )
    parser.add_argument("paths", nargs="+", help="ملفات أو مجلدات للفحص")
    parser.add_argument("--identity", action="append", default=[],
                        help="هوية باني إضافية للمسح (تُكرر)")
    parser.add_argument("--aapt2", default=None,
                        help="مسار ثنائي aapt2 لفحص إصدار APK")
    args = parser.parse_args(argv)
    identities = default_identities() + args.identity
    result = check(args.paths, identities=identities, aapt2=args.aapt2)
    for finding in result["findings"]:
        where = finding["path"]
        if finding["entry"]:
            where += "!%s" % finding["entry"]
        print("[%s] %s: %s" % (finding["severity"], where,
                               finding["detail"]))
    print("release-guard: %s (%d ملف، %d نتيجة)"
          % (result["verdict"], result["files_checked"],
             len(result["findings"])))
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
