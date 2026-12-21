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
- **تحمي المراجع الحية** (درس 2026-12-13: أُرشف
  ``manqasha-part2-full.mp4`` وهو مذكور في طابور القصص
  فكسر فحص doctor): أي ملف مذكور بالاسم في طابور القصص
  أو التراكرات أو ``eval_set.json`` أو ملفات
  ``studio-work`` النصية لا يُؤرشف أبدًا — يُستبعد من
  المرشحين في الجرد ويُرفض ثانية عند التنفيذ، بسبب يسمّي
  ملف المرجع.

النقل وحده لا يحرّر مساحة على القرص نفسه؛ قيمته تنظيم
المجلد الحي وفصل المنشور المنتهي عن قيد العمل، والضغط
اللاحق (إعادة ترميز) قرار منفصل لا يُفرض هنا لأن جودة
الأصل قد تلزم لإعادة نشر.
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import time

from lib.paths import resolve_inside

VIDEO_SUFFIXES = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
DEFAULT_ROOT = os.path.join(os.path.expanduser("~"),
                            "workspace", "videos")
DEFAULT_ARCHIVE = os.path.join(os.path.expanduser("~"),
                               "workspace", "videos-archive")


class VideoArchiveError(Exception):
    """خطأ أرشفة (رسالته عربية)."""


# --- حماية المراجع الحية ---------------------------------------
# ملف مذكور بالاسم في أي مرجع حي لا يُؤرشف أبدًا. الافتراضي
# يُفحص فقط عند أرشفة مجلد الفيديوهات الحقيقي (حتى لا تمسح
# اختبارات بمجلدات مؤقتة مساحة العمل كلها)؛ تمرير
# reference_paths صراحة يفعّل الفحص دائمًا.
_HOME = os.path.expanduser("~")
DEFAULT_REFERENCE_PATHS = (
    os.path.join(_HOME, "workspace", "goals", "goal",
                 "hidden_files", "story-queue-2026-11-20.md"),
    os.path.join(_HOME, "workspace", "studio", "lib",
                 "eval_set.json"),
    os.path.join(_HOME, "workspace", "studio-work"),
)
_REFERENCE_SUFFIXES = (".md", ".txt", ".json", ".jsonl",
                       ".yaml", ".yml")
_MAX_REFERENCE_BYTES = 2 * 1024 * 1024
_VIDEO_NAME = re.compile(
    r"[\w.\-]+(?:/[\w.\-]+)*\.(?:mp4|mov|mkv|webm|m4v)",
    re.IGNORECASE)


def _reference_files(paths):
    for path in paths or []:
        path = os.path.abspath(os.path.expanduser(str(path)))
        if os.path.isfile(path):
            yield path
        elif os.path.isdir(path):
            for dirpath, dirnames, filenames in os.walk(path):
                dirnames[:] = [d for d in dirnames
                               if d not in ("__pycache__",
                                            ".git", "node_modules")]
                for name in filenames:
                    if name.lower().endswith(_REFERENCE_SUFFIXES):
                        yield os.path.join(dirpath, name)


def _grep_reference_files(paths):
    """ملفات نصية تذكر فيديو أصلًا — بحث grep سريع أولًا.

    مسح studio-work كاملًا ببايثون بطيء (دقائق)؛ grep يرشّح
    الملفات الحاوية على امتداد فيديو في ثوانٍ. غياب grep أو
    فشله يرجع None فيُستعمل المسح الكامل احتياطيًا.
    """
    grep = shutil.which("grep")
    if not grep:
        return None
    argv = [grep, "-rIlE", r"\.(mp4|mov|mkv|webm|m4v)"]
    for suffix in _REFERENCE_SUFFIXES:
        argv += ["--include=*%s" % suffix]
    argv += ["--exclude-dir=__pycache__", "--exclude-dir=.git",
             "--exclude-dir=node_modules", "--"]
    argv += [os.path.abspath(os.path.expanduser(str(p)))
             for p in paths or []]
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                              timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode not in (0, 1):
        return None
    return [line for line in proc.stdout.splitlines() if line]


def referenced_videos(reference_paths=None):
    """{اسم ملف فيديو: ملف المرجع} من كل المراجع الحية."""
    found = {}
    files = _grep_reference_files(reference_paths)
    if files is None:
        files = list(_reference_files(reference_paths))
    for ref in files:
        try:
            if os.path.getsize(ref) > _MAX_REFERENCE_BYTES:
                continue
            with open(ref, encoding="utf-8",
                      errors="ignore") as fh:
                text = fh.read()
        except OSError:
            continue
        for match in _VIDEO_NAME.findall(text):
            found.setdefault(os.path.basename(match), ref)
    return found


def _resolve_references(root, reference_paths, check_references):
    if not check_references:
        return {}
    if reference_paths is None:
        if os.path.abspath(os.path.expanduser(root)) \
                != os.path.abspath(DEFAULT_ROOT):
            return {}
        reference_paths = DEFAULT_REFERENCE_PATHS
    return referenced_videos(reference_paths)


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(root=DEFAULT_ROOT, older_than_days=14,
              min_size_mb=5, now=None, reference_paths=None,
              check_references=True):
    """جرد جاف: مرشحون للأرشفة بأحجامهم وأعمارهم ومجموعهم.

    يرجع {"root", "older_than_days", "min_size_mb",
    "candidates": [{path, rel, size_bytes, age_days, mtime}],
    "candidate_count", "candidate_bytes", "total_videos",
    "total_bytes", "protected": [{rel, reference}],
    "protected_count"} — المرشحون الأكبر أولًا، والمذكور في
    مرجع حي محمي لا مرشح أبدًا.
    """
    # حدّ سالب/NaN يجعل كل فيديو مرشحًا عند --execute — ارفضه.
    for _name, _value in (("older_than_days", older_than_days),
                          ("min_size_mb", min_size_mb)):
        if isinstance(_value, bool) \
                or type(_value) not in (int, float) \
                or not math.isfinite(_value) or _value < 0:
            raise VideoArchiveError(
                "%s يجب أن يكون رقمًا منتهيًا غير سالب: %r"
                % (_name, _value))
    root = os.path.abspath(os.path.expanduser(root))
    if not os.path.isdir(root):
        raise VideoArchiveError("مجلد الفيديوهات غير موجود: %s"
                                % root)
    now = now or time.time()
    min_bytes = int(min_size_mb * 1024 * 1024)
    references = _resolve_references(root, reference_paths,
                                     check_references)
    candidates = []
    protected = []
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
                rel = os.path.relpath(full, root)
                if name in references:
                    protected.append({
                        "rel": rel,
                        "reference": references[name],
                        "reason": "مذكور في مرجع حي: %s"
                                  % references[name],
                    })
                    continue
                candidates.append({
                    "path": full,
                    "rel": rel,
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
            "protected": protected,
            "protected_count": len(protected),
            "total_videos": total_videos,
            "total_bytes": total_bytes}


def archive_candidates(report, archive_root=DEFAULT_ARCHIVE,
                       now=None, reference_paths=None,
                       check_references=True):
    """انقل مرشحي الجرد إلى الأرشيف مع بيان استرجاع.

    نقل فقط — لا حذف. وجهة موجودة مسبقًا تُرفض لذلك الملف
    (لا كتابة فوق أصل)، والمذكور في مرجع حي يُرفض ثانية
    هنا حتى لو مرّ من جرد قديم. يرجع {moved: [...],
    refused: [...], manifest: مسار البيان}.
    """
    archive_root = os.path.abspath(
        os.path.expanduser(archive_root))
    references = _resolve_references(
        report.get("root") or DEFAULT_ROOT, reference_paths,
        check_references)
    stamp = time.strftime("%Y-%m", time.localtime(now or time.time()))
    moved, refused = [], []
    root = report.get("root") or DEFAULT_ROOT
    for cand in report["candidates"]:
        src = cand["path"]
        if os.path.basename(src) in references:
            refused.append({
                "rel": cand["rel"],
                "reason": "مذكور في مرجع حي: %s — لا يُؤرشف"
                          % references[os.path.basename(src)]})
            continue
        # حصر الجذرين (تدقيق 2026-12-20): rel هارب أو مصدر
        # خارج جذر الفيديوهات كان ينقل ملفات تعسفية.
        try:
            src = resolve_inside(root, src, "مصدر الأرشفة")
            dest = resolve_inside(
                os.path.join(archive_root, stamp),
                os.path.join(archive_root, stamp, cand["rel"]),
                "وجهة الأرشفة")
        except ValueError as exc:
            refused.append({"rel": cand["rel"], "reason": str(exc)})
            continue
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
                              f, ensure_ascii=False, indent=2, allow_nan=False)
                break
            except FileExistsError:
                manifest = os.path.join(
                    archive_root,
                    "%s-%d.json" % (base, suffix))
                suffix += 1
    return {"moved": moved, "refused": refused,
            "manifest": manifest}


def restore_from_manifest(manifest_path,
                          archive_root=DEFAULT_ARCHIVE,
                          root=DEFAULT_ROOT):
    """استرجع كل ما في بيان أرشفة إلى مساراته الأصلية.

    وجهة أصلية مشغولة تُرفض لذلك الملف. يرجع
    {restored: [...], refused: [...]}.

    حصر الجذرين (تدقيق 2026-12-20): بيان مُصاغ كان ينقل أي
    ملف لأي مكان؛ المصدر يجب أن يكون داخل جذر الأرشيف
    والوجهة داخل جذر الفيديوهات، والبصمة/الحجم في البيان
    يُتحقق منهما قبل النقل.
    """
    if not os.path.isfile(manifest_path):
        raise VideoArchiveError("بيان الأرشفة غير موجود: %s"
                                % manifest_path)
    with open(manifest_path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) \
            or not isinstance(data.get("moved", []), list):
        raise VideoArchiveError("بيان الأرشفة تالف الشكل")
    restored, refused = [], []
    for entry in data.get("moved", []):
        if not isinstance(entry, dict) \
                or not all(isinstance(entry.get(k), str)
                           for k in ("rel", "to", "from")):
            refused.append({"rel": "?",
                            "reason": "مدخل بيان تالف الشكل"})
            continue
        try:
            src = resolve_inside(archive_root, entry["to"],
                                 "مصدر الاسترجاع")
            dest = resolve_inside(root, entry["from"],
                                  "وجهة الاسترجاع")
        except ValueError as exc:
            refused.append({"rel": entry["rel"],
                            "reason": str(exc)})
            continue
        if not os.path.isfile(src):
            refused.append({"rel": entry["rel"],
                            "reason": "الملف المؤرشف غائب"})
            continue
        if os.path.exists(dest):
            refused.append({"rel": entry["rel"],
                            "reason": "المسار الأصلي مشغول"})
            continue
        expected_sha = entry.get("sha256")
        if expected_sha and _sha256(src) != expected_sha:
            refused.append({"rel": entry["rel"],
                            "reason": "بصمة الملف المؤرشف لا "
                                      "تطابق البيان — لا نقل"})
            continue
        expected_size = entry.get("size_bytes")
        if isinstance(expected_size, int) \
                and not isinstance(expected_size, bool) \
                and os.path.getsize(src) != expected_size:
            refused.append({"rel": entry["rel"],
                            "reason": "حجم الملف المؤرشف لا "
                                      "يطابق البيان — لا نقل"})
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
