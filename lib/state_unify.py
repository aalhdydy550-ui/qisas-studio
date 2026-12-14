#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""توحيد مصادر الحالة — logs/jobs/show-latest/brief (بند UX 4).

المشكلة الموثقة حيًا (2026-12-13/14): كل أمر حالة يقرأ مصدرًا
مختلفًا فتتناقض الصورة:
- `logs` يقرأ `runs/*/run-log.json` + `runs/run-*.json` +
  `analyze-*.json` (lib/runlog.py).
- `jobs` يقرأ `runs/jobs.jsonl` وحده — والمسار اليومي لا
  يسجّل فيه أصلًا (register_job يُستدعى من batch/schedule
  فقط)، فكان فارغًا رغم تشغيلات اليوم في logs.
- `show-latest` يقرأ جدول generations في `runs/flow.db` وحده
  — فقال «لا مخرجات بعد» رغم مئات الفيديوهات على القرص.
- `brief` يُبنى فارغًا دائمًا في cmd_brief (انظر
  lib/daily_brief.build_brief_from_runs).
- حالة «جارٍ» عالقة (تشغيل مات مع ريستارت/قتل) تبقى «جارٍ»
  للأبد في كل العروض — detect_crashed يعمل عند بدء إنتاج
  فقط، لا عند القراءة.

هذا الملف هو نقطة التوحيد الواحدة (قراءة فقط — لا يكتب أي
ملف): كشف العالق بالمهلة، توليف مهام من سجل التشغيلات عند
غيابها من jobs.jsonl، ومسح أحدث مخرج على القرص كرجوع أخير
لـshow-latest. لا استيراد دائري: يستورد runlog فقط، و
job_registry/runlog يستوردانه كسولًا داخل الدوال.
"""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from lib import runlog as _runlog

CAIRO = ZoneInfo("Africa/Cairo")

# مهلة «جارٍ» العالقة: إنتاج يومي (50–60ث فيديو، أو طويل
# 8–12 دقيقة) لا يقترب من ساعتين؛ ما تجاوزها وهو «running»
# بلا ختم انتهاء فهو عالق عمليًا (ريستارت VM/قتل/تعليق).
# يُعلَّم في العرض فقط — لا يُكتب فوق السجل عند القراءة.
STALE_RUNNING_SECONDS = 2 * 3600

VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
MEDIA_EXTS = {"video": VIDEO_EXTS, "image": IMAGE_EXTS}

# حالة سجل التشغيلات (عربي، من runlog) ← حالة مهمة (jobs).
_STATUS_FROM_LOG = {
    "ناجح": "done",
    "فشل": "failed",
    "جارٍ": "running",
    "تعطّل": "failed",
}

# تعريب حالات العرض (عيب تجربة 2026-12-14): مخرجات عربية كانت
# تخلط done/running/pending خامًا وسط الجملة. هذا القاموس هو
# نقطة التعريب الواحدة — أي عرض بشري يمرّر الحالة على
# status_label بدل طباعتها خامًا؛ قيم JSON/التخزين لا تتغير.
STATUS_LABELS_AR = {
    "done": "ناجح", "completed": "مكتمل", "complete": "مكتمل",
    "success": "ناجح", "ok": "ناجح", "passed": "ناجح",
    "running": "جارٍ", "in_progress": "جارٍ",
    "failed": "فشل", "error": "خطأ", "crashed": "تعطّل",
    "pending": "معلّق", "queued": "في الطابور",
    "skipped": "متخطى", "cancelled": "ملغى", "canceled": "ملغى",
    "reused": "مُعاد استخدامه", "parked": "مركون",
    "stale": "قديم/مُبطَل", "approved": "معتمد",
    "denied": "مرفوض", "rejected": "مرفوض",
    "resolved": "محسوم", "ready": "جاهز",
    "published": "منشور", "verified": "متحقق منه",
    "merged": "مدمج", "dry-run": "تشغيل تجريبي",
    "unknown": "غير معروفة", "warning": "تحذير",
}


def status_label(status):
    """اسم حالة عربي للعرض — الخام لا يظهر إلا للمجهول.

    حالة عربية أصلًا تمر كما هي؛ ومجهولة تظهر «غير معروفة
    (raw)» تشخيصًا صريحًا بدل ترجمة مخترعة؛ وفارغة «؟».
    """
    text = str(status or "").strip()
    if not text:
        return "؟"
    if text in STATUS_LABELS_AR:
        return STATUS_LABELS_AR[text]
    if any("\u0600" <= ch <= "\u06ff" for ch in text):
        return text
    return "غير معروفة (%s)" % text


def parse_started(value):
    """ISO (بمنطقة أو بلاها) ← datetime واعٍ بتوقيت القاهرة."""
    if not value:
        return None
    text = str(value).strip().replace(" ", "T", 1)
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=CAIRO)
    return moment


def running_age_seconds(started_at, now=None):
    """عمر حالة «جارٍ» بالثواني منذ بدئها — أو None إن تعذّر."""
    start = parse_started(started_at)
    if start is None:
        return None
    moment = now or datetime.now(tz=CAIRO)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=CAIRO)
    return (moment - start).total_seconds()


def is_stale_running(status, started_at, now=None,
                     threshold=STALE_RUNNING_SECONDS):
    """هل «جارٍ» عالقة؟ running تجاوزت المهلة بلا انتهاء."""
    if status not in ("running", "جارٍ"):
        return False
    age = running_age_seconds(started_at, now=now)
    return age is not None and age > threshold


def stale_note(started_at, now=None,
               threshold=STALE_RUNNING_SECONDS):
    """سطر عربي لتعليم العالق: «عالقة منذ X ساعة…» أو ''."""
    age = running_age_seconds(started_at, now=now)
    if age is None or age <= threshold:
        return ""
    hours = age / 3600.0
    shown = ("%.1f ساعة" % hours) if hours < 48 else (
        "%.0f يوم" % (hours / 24.0))
    return ("عالقة منذ %s (تجاوزت مهلة %d ساعة بلا انتهاء — "
            "غالبًا ريستارت/قتل؛ تحقق قبل الاستئناف)"
            % (shown, threshold // 3600))


def annotate_job_stale(job, now=None):
    """علّم مهمة عالقة في مكانها: stale=True + stale_note."""
    if is_stale_running(job.get("status"), job.get("started_at"),
                        now=now):
        job["stale"] = True
        job["stale_note"] = stale_note(job.get("started_at"),
                                       now=now)
    else:
        job.setdefault("stale", False)
    return job


def synthesized_jobs(runs_dir, now=None, limit=200):
    """مهام مولَّفة من سجل التشغيلات (logs) بصيغة jobs.

    مصدرها collect_runs بلا دمج jobs (include_jobs=False منعًا
    للدوران). التحليلات ليست مهام فتُستبعد. كل مهمة موسومة
    synthesized=True ومصدرها «logs» حتى لا تُخلط بالمسجلة
    فعلًا في jobs.jsonl. العالق يُعلَّم هنا أيضًا.
    """
    jobs = []
    entries = _runlog.collect_runs(
        runs_dir, today_only=False, limit=limit,
        include_jobs=False, now=now)
    for entry in entries:
        if entry.get("kind") == "تحليل":
            continue
        status = _STATUS_FROM_LOG.get(entry.get("status"))
        if status is None:
            continue
        run_id = entry.get("run_id") or ""
        job = {
            "job_id": run_id or "log-%s-%s" % (
                entry.get("date", "").replace(" ", "-")
                .replace(":", ""),
                entry.get("title") or "run"),
            "kind": "run",
            "story": entry.get("title") or "",
            "title": entry.get("title") or "",
            "status": status,
            "started_at": entry.get("started_at")
            or entry.get("date") or "",
            "finished_at": None,
            "outputs": list(entry.get("outputs") or []),
            "error": entry.get("detail") or None
            if status == "failed" else None,
            "reused": False,
            "source": "logs",
            "synthesized": True,
        }
        annotate_job_stale(job, now=now)
        jobs.append(job)
    return jobs


def _scan_media(root, exts, max_depth=2):
    """ملفات وسائط تحت root حتى عمق max_depth: (mtime, path)."""
    found = []
    if not root or not os.path.isdir(root):
        return found
    stack = [(root, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            with os.scandir(current) as it:
                entries = list(it)
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith("."):
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    if depth < max_depth:
                        stack.append((entry.path, depth + 1))
                elif entry.is_file(follow_symlinks=False) and \
                        entry.name.lower().endswith(exts):
                    found.append((entry.stat().st_mtime,
                                  entry.path))
            except OSError:
                continue
    return found


def latest_output_file(runs_dir, kind=None, extra_dirs=None):
    """أحدث ملف مخرج على القرص — رجوع show-latest الأخير.

    يمسح runs_dir (عمق 2: مجلدات التشغيل) ومجلد videos
    الشقيق (`<جذر الاستوديو>/../videos` — تخطيط المالك
    الافتراضي paths.videos_dir) إن وُجد، إضافة إلى
    extra_dirs الصريحة. kind: video/image/None. يرجع قاموسًا
    بصيغة سجل توليد (file_path/kind/status/source) أو None.
    قراءة فقط.
    """
    kinds = [kind] if kind else ["video", "image"]
    roots = [(runs_dir, "runs")]
    # runs داخل جذر الاستوديو، وvideos شقيق الجذر نفسه
    # (~/workspace/studio/runs ← ~/workspace/videos).
    studio_root = os.path.dirname(os.path.abspath(
        os.path.expanduser(str(runs_dir))))
    # مجلد videos الشقيق جزء من تخطيط الاستوديو فقط — مجلد
    # runs مؤقت في اختبار لا يرث فيديوهات المالك الحقيقية.
    if os.path.isfile(os.path.join(studio_root, "studio.py")):
        roots.append((os.path.join(os.path.dirname(studio_root),
                                   "videos"), "videos"))
        roots.append((os.path.join(studio_root, "videos"),
                      "videos"))
    for extra in extra_dirs or []:
        roots.append((os.path.expanduser(str(extra)), "extra"))
    best = None
    for root, source in roots:
        for one_kind in kinds:
            for mtime, path in _scan_media(
                    root, MEDIA_EXTS[one_kind]):
                if best is None or mtime > best[0]:
                    best = (mtime, path, one_kind, source)
    if best is None:
        return None
    mtime, path, one_kind, source = best
    return {
        "job_id": None,
        "kind": one_kind,
        "status": "succeeded",
        "file_path": path,
        "source": source,
        "created_at": datetime.fromtimestamp(
            mtime, tz=CAIRO).isoformat(timespec="seconds"),
        "synthesized": True,
    }
