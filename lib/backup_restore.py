#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبار استرجاع النسخ الاحتياطي الأسبوعي — تحقق لا استعادة إنتاج.

يستعيد أحدث لقطة ``studio-weekly-*.tar.gz`` في مجلد مؤقت،
ويتحقق من: بصمة SHA-256 مقابل ملف البصمة، سلامة الأرشيف
وعدد ملفاته، وجود ملفات جوهرية (studio.py وlib وtests)،
وتشغيل ``studio.py version`` من النسخة المستعادة إن أمكن.
المجلد المؤقت يُنظَّف دائمًا. لا يلمس الاستوديو الحي.
"""
import glob
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

DEFAULT_BACKUP_DIR = os.path.expanduser("~/workspace/backups")
PREFIX = "studio-weekly-"
CORE_PATHS = ("studio.py", "lib", "tests", "AGENTS.md")
# سقفا فكّ الأرشيف (تدقيق 2026-12-20): اللقطة الأسبوعية
# الفعلية ~3MB؛ السقفان سخيان جدًا لها ويمنعان قنبلة فكّ.
MAX_MEMBERS = 20000
MAX_UNCOMPRESSED_BYTES = 500 * 1024 * 1024


def latest_snapshot(backup_dir=None):
    backup_dir = backup_dir or DEFAULT_BACKUP_DIR
    snaps = sorted(glob.glob(os.path.join(
        backup_dir, PREFIX + "*.tar.gz")))
    return snaps[-1] if snaps else None


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_restore(backup_dir=None, snapshot=None, run_version=True):
    """استعادة تجريبية كاملة — dict بالنتيجة خطوة بخطوة."""
    snapshot = snapshot or latest_snapshot(backup_dir)
    result = {"snapshot": snapshot, "ok": False, "steps": []}
    if not snapshot or not os.path.exists(snapshot):
        result["steps"].append(
            ("وجود لقطة", False, "لا لقطة أسبوعية متاحة"))
        return result
    # 1) البصمة — بوابة صلبة (تدقيق 2026-12-20): غيابها أو
    # فراغها أو عدم مطابقتها يوقف قبل الفكّ والتشغيل؛ كانت
    # الخطوة تُسجَّل فاشلة ثم يُفكّ الأرشيف ويُشغَّل كوده
    # (studio.py version) رغم ذلك، فلا تحمي البصمة شيئًا.
    sha_file = snapshot + ".sha256"
    expected = ""
    if os.path.exists(sha_file):
        try:
            with open(sha_file, encoding="utf-8") as fh:
                tokens = fh.read().split()
            expected = tokens[0].strip().lower() if tokens else ""
        except OSError:
            expected = ""
    if not expected:
        result["steps"].append(
            ("بصمة SHA-256", False,
             "لا بصمة صالحة بجانب اللقطة — لا فكّ ولا تشغيل"))
        return result
    actual = _sha256(snapshot)
    result["steps"].append(
        ("بصمة SHA-256", actual == expected,
         "مطابقة" if actual == expected else "غير مطابقة"))
    if actual != expected:
        return result
    tmp = tempfile.mkdtemp(prefix="studio-restore-test-")
    try:
        # 2) فك الأرشيف بأمان (بلا مسارات هاربة)
        try:
            with tarfile.open(snapshot, "r:gz") as tar:
                members = tar.getmembers()
                unsafe = [m.name for m in members
                          if m.name.startswith("/")
                          or ".." in m.name.split("/")]
                if unsafe:
                    result["steps"].append(
                        ("سلامة الأرشيف", False,
                         "مسارات هاربة: %s" % unsafe[:3]))
                    return result
                total = sum(m.size for m in members if m.isfile())
                if len(members) > MAX_MEMBERS \
                        or total > MAX_UNCOMPRESSED_BYTES:
                    result["steps"].append(
                        ("سلامة الأرشيف", False,
                         "الأرشيف فوق سقف الفكّ (%d عضوًا، "
                         "%d بايت)" % (len(members), total)))
                    return result
                tar.extractall(tmp, filter="data")
            files = [m for m in members if m.isfile()]
            result["steps"].append(
                ("فك الأرشيف", True, "%d ملفًا" % len(files)))
            result["file_count"] = len(files)
        except (tarfile.TarError, OSError) as exc:
            result["steps"].append(
                ("فك الأرشيف", False, str(exc)))
            return result
        # جذر الاستوديو داخل اللقطة (قد يكون مجلدًا وسيطًا)
        root = tmp
        if not os.path.exists(os.path.join(root, "studio.py")):
            for name in sorted(os.listdir(tmp)):
                cand = os.path.join(tmp, name)
                if os.path.exists(os.path.join(cand, "studio.py")):
                    root = cand
                    break
        # 3) ملفات جوهرية
        missing = [p for p in CORE_PATHS
                   if not os.path.exists(os.path.join(root, p))]
        result["steps"].append(
            ("ملفات جوهرية", not missing,
             "كلها موجودة" if not missing
             else "ناقص: %s" % "، ".join(missing)))
        # 4) تشغيل version من النسخة المستعادة
        if run_version and not missing:
            try:
                proc = subprocess.run(
                    [sys.executable, "studio.py", "version"],
                    cwd=root, capture_output=True, text=True, errors="replace",
                    timeout=60,
                    env={**os.environ, "PYTHONNOUSERSITE": "1"})
                out = (proc.stdout or proc.stderr).strip()
                result["steps"].append(
                    ("studio.py version", proc.returncode == 0,
                     out.splitlines()[0] if out else "بلا مخرج"))
                result["version_output"] = out
            except (OSError, subprocess.TimeoutExpired) as exc:
                result["steps"].append(
                    ("studio.py version", False, str(exc)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        result["temp_cleaned"] = not os.path.exists(tmp)
    result["ok"] = all(step[1] for step in result["steps"])
    return result


def format_result(result):
    lines = ["اختبار استرجاع النسخ الاحتياطي: %s"
             % (os.path.basename(result["snapshot"])
                if result.get("snapshot") else "لا لقطة")]
    for name, ok, detail in result["steps"]:
        lines.append("%s %s — %s" % ("✓" if ok else "✗", name, detail))
    lines.append("النتيجة: %s" % ("صالحة للاسترجاع ✓"
                                  if result["ok"] else "فشل ✗"))
    return "\n".join(lines)
