#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أرشفة الفيديوهات القديمة — جرد أولًا، نقل قابل للاسترجاع.

``~/workspace/videos`` يكبر بلا حد (3.2GB في 2026-12-13).
هذه الوحدة:

- **تجرد** الفيديوهات الأقدم من حدّ أيام وأكبر من حدّ حجم
  (قائمة بأحجامها وأعمارها ومجموعها) — بلا لمس أي ملف.
- **تؤرشف** عند طلب صريح فقط: نقل (لا حذف أبدًا) إلى
  ``<archive>/YYYY-MM/<المسار النسبي>`` مع بيان JSON لكل
  عملية (المسار الأصلي، الحجم، بصمة SHA-256) — الاسترجاع
  نقل عكسي موثّق بالبيان.
- **ترفض** ما قد يكون قيد النشر: أي ملف أحدث من الحدّ لا
  يُلمس، والأرشفة لا تعمل افتراضيًا أبدًا (``--execute``
  صريح في السكربت).

النقل وحده لا يحرّر مساحة على القرص نفسه؛ قيمته تنظيم
المجلد الحي وفصل المنشور المنتهي عن قيد العمل، والضغط
اللاحق (إعادة ترميز) قرار منفصل لا يُفرض هنا لأن جودة
الأصل قد تلزم لإعادة نشر.
"""
import hashlib
import json
import os
import shutil
import time

VIDEO_SUFFIXES = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
DEFAULT_ROOT = os.path.join(os.path.expanduser("~"),
                            "workspace", "videos")
DEFAULT_ARCHIVE = os.path.join(os.path.expanduser("~"),
                               "workspace", "videos-archive")


class VideoArchiveError(Exception):
    """خطأ أرشفة (رسالته عربية)."""


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(root=DEFAULT_ROOT, older_than_days=14,
              min_size_mb=5, now=None):
    """جرد جاف: مرشحون للأرشفة بأحجامهم وأعمارهم ومجموعهم.

    يرجع {"root", "older_than_days", "min_size_mb",
    "candidates": [{path, rel, size_bytes, age_days, mtime}],
    "candidate_count", "candidate_bytes", "total_videos",
    "total_bytes"} — المرشحون الأكبر أولًا.
    """
    root = os.path.abspath(os.path.expanduser(root))
    if not os.path.isdir(root):
        raise VideoArchiveError("مجلد الفيديوهات غير موجود: %s"
                                % root)
    now = now or time.time()
    min_bytes = int(min_size_mb * 1024 * 1024)
    candidates = []
    total_videos = 0
    total_bytes = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in ("__pycache__",)]
        for name in filenames:
            if not name.lower().endswith(VIDEO_SUFFIXES):
                continue
            full = os.path.join(dirpath, name)
            try:
                stat = os.stat(full)
            except OSError:
                continue
            total_videos += 1
            total_bytes += stat.st_size
            age_days = (now - stat.st_mtime) / 86400.0
            if age_days >= older_than_days \
                    and stat.st_size >= min_bytes:
                candidates.append({
                    "path": full,
                    "rel": os.path.relpath(full, root),
                    "size_bytes": stat.st_size,
                    "age_days": round(age_days, 1),
                    "mtime": stat.st_mtime,
                })
    candidates.sort(key=lambda c: -c["size_bytes"])
    return {"root": root,
            "older_than_days": older_than_days,
            "min_size_mb": min_size_mb,
            "candidates": candidates,
            "candidate_count": len(candidates),
            "candidate_bytes": sum(c["size_bytes"]
                                   for c in candidates),
            "total_videos": total_videos,
            "total_bytes": total_bytes}


def archive_candidates(report, archive_root=DEFAULT_ARCHIVE,
                       now=None):
    """انقل مرشحي الجرد إلى الأرشيف مع بيان استرجاع.

    نقل فقط — لا حذف. وجهة موجودة مسبقًا تُرفض لذلك الملف
    (لا كتابة فوق أصل). يرجع {moved: [...], refused: [...],
    manifest: مسار البيان}.
    """
    archive_root = os.path.abspath(
        os.path.expanduser(archive_root))
    stamp = time.strftime("%Y-%m", time.localtime(now or time.time()))
    moved, refused = [], []
    for cand in report["candidates"]:
        src = cand["path"]
        dest = os.path.join(archive_root, stamp, cand["rel"])
        if not os.path.isfile(src):
            refused.append({"rel": cand["rel"],
                            "reason": "المصدر غائب وقت التنفيذ"})
            continue
        if os.path.exists(dest):
            refused.append({"rel": cand["rel"],
                            "reason": "الوجهة موجودة: %s" % dest})
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        entry = {"rel": cand["rel"], "from": src, "to": dest,
                 "size_bytes": cand["size_bytes"],
                 "sha256": _sha256(src),
                 "archived_at": time.strftime(
                     "%Y-%m-%d %H:%M:%S",
                     time.localtime(now or time.time()))}
        shutil.move(src, dest)
        if os.path.getsize(dest) != entry["size_bytes"]:
            # نقل ناقص: أعد الأصل مكانه وبلّغ — لا فقد صامت.
            shutil.move(dest, src)
            refused.append({"rel": cand["rel"],
                            "reason": "حجم الوجهة لا يطابق "
                                      "المصدر — أُعيد الأصل"})
            continue
        moved.append(entry)
    manifest = None
    if moved:
        os.makedirs(archive_root, exist_ok=True)
        # اسم بيان فريد دائمًا (عيب 2026-12-13: أرشفتان في
        # الثانية نفسها كتبت ثانيتهما فوق بيان الأولى ففُقد
        # توثيقها): ميكروثانية + معرّف عملية، وفتح حصري
        # "x" مع عدّاد عند أي تصادم متبقٍّ — لا كتابة فوق
        # بيان سابق أبدًا.
        moment = time.localtime(now or time.time())
        base = "manifest-%s-%06d-%d" % (
            time.strftime("%Y%m%d-%H%M%S", moment),
            int(((now or time.time()) % 1) * 1000000),
            os.getpid())
        manifest = os.path.join(archive_root, base + ".json")
        suffix = 2
        while True:
            try:
                with open(manifest, "x", encoding="utf-8") as f:
                    json.dump({"moved": moved,
                               "refused": refused},
                              f, ensure_ascii=False, indent=2)
                break
            except FileExistsError:
                manifest = os.path.join(
                    archive_root,
                    "%s-%d.json" % (base, suffix))
                suffix += 1
    return {"moved": moved, "refused": refused,
            "manifest": manifest}


def restore_from_manifest(manifest_path):
    """استرجع كل ما في بيان أرشفة إلى مساراته الأصلية.

    وجهة أصلية مشغولة تُرفض لذلك الملف. يرجع
    {restored: [...], refused: [...]}.
    """
    if not os.path.isfile(manifest_path):
        raise VideoArchiveError("بيان الأرشفة غير موجود: %s"
                                % manifest_path)
    with open(manifest_path, encoding="utf-8") as f:
        data = json.load(f)
    restored, refused = [], []
    for entry in data.get("moved", []):
        src, dest = entry["to"], entry["from"]
        if not os.path.isfile(src):
            refused.append({"rel": entry["rel"],
                            "reason": "الملف المؤرشف غائب"})
            continue
        if os.path.exists(dest):
            refused.append({"rel": entry["rel"],
                            "reason": "المسار الأصلي مشغول"})
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.move(src, dest)
        restored.append(entry["rel"])
    return {"restored": restored, "refused": refused}


def format_bytes(num):
    """حجم مقروء: B/KB/MB/GB."""
    value = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return "%.1f %s" % (value, unit)
        value /= 1024.0
    return "%.1f GB" % value
