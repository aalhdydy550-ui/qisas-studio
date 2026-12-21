#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تغذية ذاكرة الأداء تلقائيًا (تحسينات 2026-12-13 «كلها» أخيرة).

تسجيل يومي لأرقام الفيديوهات من مصادر رسمية فقط:

- **يوتيوب**: أحدث فيديوهات القناة عبر YouTube Data API v3
  بالمفتاح المحفوظ، ضمن سقف حصة الاستوديو اليومي ودفتر
  الحصة نفسه في ``metrics_board`` (قراءة قناة=3 وحدات مهما
  كان عدد الأحدث حتى 50).
- **فيسبوك**: أحدث منشورات الصفحة عبر ``facebook-cli pages
  posts list`` قراءة فقط (مشاهدات عمرية لكل منشور). مدة
  الفيديو غير متاحة من هذه القراءة فتُسجَّل ``None`` صراحة
  ولا تُخترع — شرائح المدة تتخطاها.

بلا تكرار: نفس المنصة + معرّف الفيديو + يوم القياس يُتخطى.
كل سجل يحمل مصدره وتاريخ قياسه. أي فشل مصدر يرجع
``available: False`` بسببه ولا يوقف المصدر الآخر ولا الموجز.
"""
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone

from lib import metrics_board as _mb
from lib import perf_memory as _pm

DEFAULT_LATEST = 25
FB_POSTS_LIMIT = 10


def _now(now=None):
    return now or datetime.now(timezone.utc)


def _existing_keys(path):
    loaded = _pm.load_records(path)
    keys = set()
    for rec in loaded["records"]:
        vid = rec.get("video_id")
        # يوم القياس قاهرة دائمًا مهما كان تمثيل الطابع
        # (UTC/offset/naive) — لا شريحة نصية (عيب مؤجل 5).
        try:
            measured = (_mb.cairo_day(rec["measured_at"])
                        if rec.get("measured_at") else "")
        except ValueError:
            measured = ""
        if vid and measured:
            keys.add((rec["platform"], vid, measured))
    return keys


def _append_new(records, path, now):
    """ألحق الجديد فقط (منصة+معرّف+يوم قياس) وارجع العدّادات.

    كل قياس جديد يُربط بصيغة هوك/معضلة فيديوه من سجلاته
    السابقة (2026-12-16) — فقياس ~24 ساعة يُقرأ مع الصيغة
    التي أنتجته، لا رقمًا معزولًا."""
    history = _pm.load_records(path)["records"]
    keys = _existing_keys(path)
    today = _mb.cairo_day(_now(now))
    added = skipped = 0
    for rec in records:
        key = (rec["platform"], rec.get("video_id"), today)
        if not rec.get("video_id") or key in keys:
            skipped += 1
            continue
        rec = _pm.enrich_from_history(rec, history)
        _pm.append_record(rec, path)
        history.append(rec)
        keys.add(key)
        added += 1
    return added, skipped


def _hook_from_title(title):
    """الهوك من العنوان: المقطع قبل أول «|» (صيغة عناويننا)."""
    hook = str(title or "").split("|")[0].strip()
    return hook or str(title or "").strip()


def feed_youtube(channel=None, latest=DEFAULT_LATEST,
                 client=None, path=None, ledger_path=None,
                 cap=_mb.DEFAULT_DAILY_QUOTA_CAP, now=None):
    """سجّل أحدث فيديوهات يوتيوب في ذاكرة الأداء — لا يرفع أبدًا."""
    now = _now(now)
    if channel is None:
        channel = _mb.resolve_settings()["youtube_channel"]
    if not channel:
        return {"available": False, "source": "youtube",
                "reason": ("غير مضبوط: ضع metrics.youtube_channel "
                           "في config.yaml أو مرّر --channel")}
    status = _mb.quota_status(cap, ledger_path, now)
    if status["used_today"] + _mb.CHANNEL_COST > int(cap):
        _mb.ledger_record(0, "perf-feed-skip", ledger_path, now,
                          note="سقف الاستوديو اليومي %d" % int(cap))
        return {"available": False, "source": "youtube",
                "reason": ("تخطّي تغذية يوتيوب: مستهلك اليوم %d "
                           "+ %d يتجاوز سقف الاستوديو %d وحدة"
                           % (status["used_today"],
                              _mb.CHANNEL_COST, int(cap))),
                "quota": status}
    try:
        if client is None:
            from lib import yt_official
            client = yt_official.YtOfficial()
        result = client.channel(channel, latest=latest)
    except Exception as e:  # لا يوقف الموجز أبدًا
        _mb.ledger_record(0, "perf-feed-failed", ledger_path, now,
                          note=type(e).__name__)
        return {"available": False, "source": "youtube",
                "reason": "غير متاح: %s" % e, "quota": status}
    _raw_units = result.get("quota_units")
    units = _raw_units if isinstance(_raw_units, int) \
        and not isinstance(_raw_units, bool) and _raw_units >= 0 \
        else _mb.CHANNEL_COST
    _mb.ledger_record(units, "perf-feed-channel", ledger_path, now)
    records = []
    for v in result.get("latest_videos") or []:
        if not v.get("video_id") or not v.get("published_at"):
            continue
        records.append({
            "platform": "youtube",
            "video_id": v["video_id"],
            "url": v.get("url") or "",
            "title": v.get("title") or v["video_id"],
            "hook": _hook_from_title(v.get("title")),
            "duration_s": v.get("duration"),
            "published_at": v["published_at"],
            "measured_at": now.isoformat(),
            "views": int(v.get("views") or 0),
            "source": "youtube-data-api-v3:channel-latest",
        })
    added, skipped = _append_new(records, path, now)
    return {"available": True, "source": "youtube",
            "channel": channel, "seen": len(records),
            "added": added, "skipped_duplicate": skipped,
            "quota": _mb.quota_status(cap, ledger_path, now)}


def _default_runner(argv):
    proc = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                          timeout=60)
    return proc.returncode, proc.stdout, proc.stderr


def _metric_value(metrics, field):
    for metric in metrics or []:
        if isinstance(metric, dict) \
                and metric.get("field") == field:
            value = metric.get("rendered_text")
            if value is None:
                value = metric.get("value")
            num = _mb._first_number(value)
            return int(num) if num is not None else None
    return None


def feed_facebook(page_id=None,
                  limit=FB_POSTS_LIMIT, runner=None, binary=None,
                  path=None, now=None):
    """سجّل أحدث منشورات فيسبوك (مشاهدات عمرية) — لا يرفع أبدًا.

    المدة غير متاحة من قراءة المنشورات فتُسجَّل None صراحة.
    """
    now = _now(now)
    if page_id is None:
        page_id = _mb.resolve_settings()["facebook_page_id"]
    if not page_id:
        return {"available": False, "source": "facebook",
                "reason": ("غير مضبوط: ضع metrics.facebook_page_id "
                           "(أو publish.page_id) في config.yaml")}
    binary = binary or shutil.which("facebook-cli") \
        or "/opt/hatch/bin/facebook-cli"
    if runner is None and not os.path.exists(binary):
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: أداة facebook-cli غير موجودة"}
    argv = [binary, "pages", "posts", "list",
            "--page-id", str(page_id),
            "--fields", "views,engagements",
            "--limit", str(max(1, min(10, int(limit)))),
            "--time-range", "LAST_28D"]
    try:
        code, stdout, stderr = (runner or _default_runner)(argv)
    except Exception as e:
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: تعذّر تشغيل facebook-cli (%s)"
                          % type(e).__name__}
    if code != 0:
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: facebook-cli خرج بـ%d — %s"
                          % (code,
                             (stderr or stdout or "").strip()[:200])}
    try:
        payload = json.loads(stdout)
    except ValueError:
        return {"available": False, "source": "facebook",
                "reason": "غير متاح: مخرجات facebook-cli ليست JSON"}
    records = []
    for item in payload.get("results") or []:
        if not isinstance(item, dict):
            continue
        object_id = str(item.get("object_id") or "")
        published = item.get("published_time") or ""
        views = _metric_value(item.get("metrics"), "views")
        caption = ((item.get("metadata") or {})
                   .get("caption_excerpt") or "").strip()
        if not object_id or not published or views is None \
                or not caption:
            continue
        first_line = caption.splitlines()[0].strip()
        records.append({
            "platform": "facebook",
            "video_id": object_id,
            "title": first_line[:160],
            "hook": _hook_from_title(first_line),
            "duration_s": None,
            "published_at": published,
            "measured_at": now.isoformat(),
            "views": views,
            "source": "facebook-cli:pages-posts-list",
        })
    added, skipped = _append_new(records, path, now)
    return {"available": True, "source": "facebook",
            "page_id": str(page_id), "seen": len(records),
            "added": added, "skipped_duplicate": skipped,
            "note": "المدة غير متاحة من قراءة المنشورات — "
                    "سُجّلت None ولا تُخترع"}


def feed_all(channel=None, latest=DEFAULT_LATEST,
             yt_client=None, fb_runner=None, include_facebook=True,
             fb_page_id=None,
             path=None, ledger_path=None,
             cap=_mb.DEFAULT_DAILY_QUOTA_CAP, now=None):
    """تغذية المصدرين — فشل أحدهما لا يوقف الآخر."""
    now = _now(now)
    out = {"generated_at": now.isoformat(),
           "youtube": feed_youtube(
               channel=channel, latest=latest, client=yt_client,
               path=path, ledger_path=ledger_path, cap=cap, now=now)}
    if include_facebook:
        out["facebook"] = feed_facebook(
            page_id=fb_page_id, runner=fb_runner, path=path,
            now=now)
    out["added"] = sum(
        (out[s].get("added") or 0)
        for s in ("youtube", "facebook") if s in out)
    out["total_records"] = len(_pm.load_records(path)["records"])
    return out


def format_feed(report):
    lines = []
    for name, label in (("youtube", "يوتيوب"),
                        ("facebook", "فيسبوك")):
        section = report.get(name)
        if not section:
            continue
        if not section.get("available"):
            lines.append("تغذية أداء %s: %s"
                         % (label, section.get("reason", "غير متاح")))
        else:
            lines.append(
                "تغذية أداء %s: شوهد %d، سُجّل جديد %d، "
                "تُخطي مكرر %d"
                % (label, section.get("seen", 0),
                   section.get("added", 0),
                   section.get("skipped_duplicate", 0)))
    lines.append("ذاكرة الأداء: %d سجلًا إجمالًا"
                 % report.get("total_records", 0))
    return "\n".join(lines)
