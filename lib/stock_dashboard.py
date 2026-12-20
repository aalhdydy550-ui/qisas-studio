#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""لوحة مخزون المحتوى — جولة Ibrahim ‏v0.1.67 (المرحلة 3، ‏T3).

قراءة موحّدة للمخزون (قراءة ملفات فقط — بلا شبكة وبلا نشر
وبلا تعديل في أي ملف مصدر) + تاريخ نفاد بالوتيرة الحالية
+ تنبيه دون 7 أيام + دفتر تغطية (كل أصل له حالة: جاهز/
منشور وأين نُشر). المخرجات: صفحة HTML محلية + JSON في
`runs/` — بنمط إخراج مولّدات التقارير القائمة (صفحة HTML
واحدة + ملف JSON، كما في `lib/smoke_report.py`)؛ والتوليد
اليومي المجدول على الوكيل الرئيسي (كرون)، وليس في هذه
الجولة. الأمر (`stock-dashboard`) يُربط في T9 — هذه الوحدة
دوال فقط، بلا ربط CLI.

المصادر (قراءة فقط):
- مجلدات الروايات `~/workspace/studio-work/novel-*/`:
  الفصول الجاهزة ملفات `chapters/chapter-NN.md`، وحالة
  النشر من `published-tracker.md` (جداول: رقم الفصل +
  رابط + حالة تحوي «منشور» أو «بانتظار النشر»).
- الريلز الجاهزة `~/workspace/videos/`: ملف الريل
  الجاهز هو `*-final.mp4` (اتفاقية الاستوديو للعرض
  النهائي) — يُبحث عنه تكراريًا.
- طابور مقالات بلوجر `~/workspace/studio-work/blogger-content/`:
  المقال الجاهز هو `post-NN.md` (الأساسي — لا `-v2`،
  فهي توسعة لنفس المنشور لا منشورًا جديدًا)؛ والمنشور
  منها يُعرف فقط من ملف `published.json` الاختياري في
  المجلد نفسه (قائمة أرقام منشورة) — وبلاه تُعدّ كلها
  جاهزة غير منشورة وتُذكر هذه الحدود في `notes`.
- طابور القصص عبر `lib/queue.py` (قراءة فقط) مع تحققه
  عبر `lib/queue_check.py` (قراءة فقط).

قواعد الحساب (مثبّتة هنا لا في موضع آخر):
- الروايات: فصل واحد/يوم 21:00 بتوقيت القاهرة؛ أيام
  التغطية = الفصول المتبقية (الجاهزة غير المنشورة)؛
  تاريخ النفاد = تاريخ نشر آخر فصل متبقٍ، أي اليوم +
  (المتبقي − 1) يومًا — على افتراض أن موعد اليوم 21:00
  ما زال متاحًا؛ وإن فات يمرّر المستدعي `today` = الغد.
- المقالات: مقال واحد/يوم؛ أيام التغطية = المقالات
  المتبقية؛ وتاريخ النفاد = اليوم + (المتبقي − 1) يومًا.
- الريلز والقصص: بلا وتيرة يومية ثابتة، فلا تاريخ نفاد
  ولا أيام تغطية (`null`) ولا تنبيه — تُسرد جاهزة فقط.
- التنبيه: أي مخزون له أيام تغطية عددية تنزل دون 7 أيام
  (`coverage_days < 7`) — و7 أيام تمامًا بلا تنبيه.

مخطط JSON المجمّد (يقرأه عامل T7 من ملف الإخراج لا من
هذه الوحدة — لا يُغيَّر بصمت؛ أي تغيير فيه يُنسَّق معه):
  {
    "schema_version": 2,            # int — نسخة المخطط
    "generated_at": str,            # ISO-8601 بتوقيت القاهرة
    "date": "YYYY-MM-DD",           # تاريخ اللقطة (القاهرة)
    "providers": {                  # اختياري (v2) — غائب = بلا بيانات مزودين
      "usage": [                    # قسم استخدام النماذج (نمط 4)
        {"provider": str,           # مفتاح المزود
         "model": str,              # معرّف النموذج
         "calls_today": int,        # مكالمات اليوم
         "successes_today": int,
         "failures_today": int,
         "tokens_estimated_today": int|null,  # تقديري — طول النص ÷ 4
         "remaining": int|null,     # المتبقي من الحد اليومي (null = بلا حدّ)
         "daily_limit": int|null,
         "reset_at": str,           # وقت إعادة الضبط
         "cooling_down": bool},     # في تهدئة حصة؟
      ],
      "health": [                   # بطاقات صحة المزودين (نمط 6)
        {"provider": str,
         "model": str,
         "driver": str,             # اسم المحرك في سجل model_driver
         "available": bool,
         "reason": str|null,        # رمز عدم التوفر أو null
         "detail": str|null,        # تفصيل عربي أو null
         "latency_ms": float|null}, # زمن health() الخفيف (null عند الحقن بلا زمن)
      ],
    },
    "generated_at": str,            # ISO-8601 بتوقيت القاهرة
    "date": "YYYY-MM-DD",           # تاريخ اللقطة (القاهرة)
    "stocks": [                     # مخزون واحد لكل مصدر
      {"name": str,                 # اسم المخزون (عربي)
       "kind": "novel"|"reels"|"articles"|"stories",
       "ready": int,               # الأصول الجاهزة على القرص
       "published": int,           # منها المنشور فعلًا
       "remaining": int,           # الجاهز غير المنشور
       "exhaustion_date": "YYYY-MM-DD"|null,
       "coverage_days": int|null,  # أيام التغطية بالوتيرة
       "alert": bool,              # تنبيه دون 7 أيام؟
       "alert_message": str|null,  # نص التنبيه العربي أو null
       "rate_per_day": number|null},
    ],
    "coverage": [                   # دفتر التغطية — أصل لكل سطر
      {"id": str,                   # معرّف الأصل داخل مخزونه
       "stock": str,               # اسم المخزون الذي ينتمي إليه
       "kind": "novel"|"reels"|"articles"|"stories",
       "status": "ready"|"published",
       "published_where": str|null,  # رابط النشر أو null
       "title": str|null},
    ],
    "alerts": [                     # التنبيهات (فارغة = لا تنبيه)
      {"stock": str, "message": str, "coverage_days": int},
    ],
    "changes": [                    # التغييرات فقط مقابل اللقطة
      {"stock": str, "field": str,  # السابقة (انظر diff_snapshots)
       "previous": ..., "current": ...},
    ],
    "notes": [str],                 # ملاحظات وحدود القراءة
  }
مفاتيح JSON إنجليزية ASCII، والنصوص البشرية عربية.
ملاحظة v2: أضافت مفتاح `providers` الاختياري (غائب = بلا
بيانات مزودين)؛ و`load_previous_snapshot` يتخطى لقطات v1
بأمان لأنها لا تطابق `SCHEMA_VERSION` — ففجوة diff ليوم
واحد بعد الانتقال إلى v2 (اللقطة السابقة v1 لا تُقارَن،
وكل مخزون يظهر «جديدًا» في أول لقطة v2).
"""
import glob
import html
import json
import math
import os
import re
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from lib import queue as queue_lib
from lib import queue_check as queue_check_lib

__all__ = [
    "StockDashboardError",
    "LOW_STOCK_DAYS",
    "CHAPTERS_PER_DAY",
    "ARTICLES_PER_DAY",
    "NOVEL_PUBLISH_HOUR",
    "SCHEMA_VERSION",
    "count_ready_chapters",
    "parse_published_tracker",
    "scan_novel",
    "scan_reels",
    "scan_blogger",
    "scan_story_queue",
    "scan_story_queue_text",
    "scan_model_usage",
    "scan_provider_health",
    "compute_exhaustion",
    "is_low_stock",
    "validate_coverage",
    "diff_snapshots",
    "build_dashboard",
    "render_html",
    "write_dashboard",
    "load_previous_snapshot",
]

CAIRO = ZoneInfo("Africa/Cairo")
LOW_STOCK_DAYS = 7
CHAPTERS_PER_DAY = 1
ARTICLES_PER_DAY = 1
NOVEL_PUBLISH_HOUR = 21
SCHEMA_VERSION = 2

CHAPTER_FILE_RE = re.compile(r"^chapter-(\d+)\.md$", re.IGNORECASE)
REEL_FILE_RE = re.compile(r"^(.+)-final\.mp4$", re.IGNORECASE)
BLOGGER_POST_RE = re.compile(r"^post-(\d+)\.md$", re.IGNORECASE)
_TRACKER_TITLE_RE = re.compile(r"«([^»]+)»")
_CHAPTER_MENTION_RE = re.compile(r"الفصل\s*(\d+)")
_URL_RE = re.compile(r"https?://\S+")


class StockDashboardError(Exception):
    """خطأ في لوحة المخزون (رسالته عربية)."""


def _today_cairo(today=None):
    """تاريخ اليوم (القاهرة) — `today` للحقن في الاختبارات."""
    if today is None:
        return datetime.now(tz=CAIRO).date()
    if isinstance(today, datetime):
        return today.date()
    if isinstance(today, date):
        return today
    if isinstance(today, str):
        try:
            return date.fromisoformat(today.strip())
        except ValueError:
            raise StockDashboardError(
                "تاريخ غير صالح: %s (الصيغة YYYY-MM-DD)" % today)
    raise StockDashboardError(
        "تاريخ غير صالح: %r (يجب أن يكون تاريخًا أو نص ISO)"
        % (today,))


def _now_cairo_iso(now=None):
    """الآن بتوقيت القاهرة بصيغة ISO."""
    if now is None:
        return datetime.now(tz=CAIRO).isoformat(timespec="seconds")
    if isinstance(now, datetime):
        moment = now
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        return moment.astimezone(CAIRO).isoformat(timespec="seconds")
    return str(now)


def compute_exhaustion(remaining, per_day=1, today=None):
    """احسب (تاريخ النفاد، أيام التغطية) لمخزون بوتيرة ثابتة.

    `remaining`: الأصول المتبقية (الجاهزة غير المنشورة)؛
    `per_day`: الوتيرة (أصل/يوم). المتبقي 0 ← النفاد اليوم
    والتغطية 0 (نفد فعلًا). بلا وتيرة (`per_day` ‏None أو
    0) ← ‏(None, None). تاريخ النفاد = تاريخ نشر آخر أصل
    متبقٍ: اليوم + (المتبقي − 1) ÷ الوتيرة بالأيام.
    """
    today = _today_cairo(today)
    if per_day is None:
        return None, None
    try:
        rate = float(per_day)
    except (TypeError, ValueError):
        raise StockDashboardError(
            "وتيرة غير صالحة: %r (يجب أن تكون عددًا)" % (per_day,))
    if rate <= 0:
        return None, None
    try:
        remaining = int(remaining)
    except (TypeError, ValueError):
        raise StockDashboardError(
            "عدد متبقٍ غير صالح: %r (يجب أن يكون عددًا صحيحًا)"
            % (remaining,))
    if remaining <= 0:
        return today.isoformat(), 0
    # أيام التغطية = عدد الأيام حتى نشر آخر أصل متبقٍ
    # (سقف القسمة: 5 أصول بوتيرة 2/يوم = 3 أيام).
    coverage = -(-remaining // int(rate)) if rate == int(rate) \
        else int(math.ceil(remaining / rate))
    last_day = today + timedelta(days=coverage - 1)
    return last_day.isoformat(), coverage


def is_low_stock(coverage_days):
    """هل المخزون دون 7 أيام؟ (بلا تغطية عددية ← لا تنبيه)."""
    if coverage_days is None:
        return False
    try:
        return int(coverage_days) < LOW_STOCK_DAYS
    except (TypeError, ValueError):
        return False


def _alert_message(name, coverage_days, exhaustion_date):
    """نص تنبيه عربي واحد لمخزون منخفض."""
    if exhaustion_date:
        return ("تنبيه: مخزون «%s» يكفي %d أيام فقط — ينفد في %s"
                % (name, coverage_days, exhaustion_date))
    return ("تنبيه: مخزون «%s» يكفي %d أيام فقط"
            % (name, coverage_days))


def _stock_entry(name, kind, ready, published, rate_per_day,
                 today):
    """ابنِ سطر مخزون واحد بالمخطط المجمّد."""
    remaining = max(0, int(ready) - int(published))
    exhaustion, coverage = compute_exhaustion(
        remaining, rate_per_day, today)
    alert = is_low_stock(coverage)
    return {
        "name": name,
        "kind": kind,
        "ready": int(ready),
        "published": int(published),
        "remaining": remaining,
        "exhaustion_date": exhaustion,
        "coverage_days": coverage,
        "alert": alert,
        "alert_message": (_alert_message(name, coverage, exhaustion)
                          if alert else None),
        "rate_per_day": rate_per_day,
    }


def count_ready_chapters(novel_dir):
    """عدّ الفصول الجاهزة: أرقام `chapter-NN.md` مرتبة.

    يُبحث في `chapters/` أولًا، وإن غاب المجلد يُبحث في
    جذر مجلد الرواية نفسه. يرجع قائمة أرقام int مرتبة.
    """
    chapters_dir = os.path.join(novel_dir, "chapters")
    search_dir = chapters_dir if os.path.isdir(chapters_dir) \
        else novel_dir
    numbers = []
    try:
        names = os.listdir(search_dir)
    except OSError as exc:
        raise StockDashboardError(
            "تعذّر قراءة مجلد الرواية %s: %s" % (novel_dir, exc))
    for name in names:
        match = CHAPTER_FILE_RE.match(name)
        if match:
            numbers.append(int(match.group(1)))
    return sorted(numbers)


def parse_published_tracker(tracker_path):
    """اقرأ متتبع نشر رواية: {رقم الفصل: {url, status}}.

    يقرأ جداول Markdown: رقم الفصل من «الفصل N» أو من
    خلية أولى رقمية صرفة؛ والمنشور هو الصف الذي تحوي
    خليته «منشور» (مع رابط http إن وُجد)؛ و«بانتظار النشر»
    تُقرأ جاهزة غير منشورة. ملف غائب ← {} بلا خطأ.
    """
    if not tracker_path or not os.path.isfile(tracker_path):
        return {}
    try:
        with open(tracker_path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        raise StockDashboardError(
            "تعذّر قراءة متتبع النشر %s: %s" % (tracker_path, exc))
    published = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        number = None
        mention = _CHAPTER_MENTION_RE.search(cells[0])
        if mention:
            number = int(mention.group(1))
        elif cells[0].isdigit():
            number = int(cells[0])
        else:
            for cell in cells:
                mention = _CHAPTER_MENTION_RE.search(cell)
                if mention:
                    number = int(mention.group(1))
                    break
        if number is None:
            continue
        row_text = " | ".join(cells)
        if "بانتظار" in row_text:
            continue
        if "منشور" not in row_text:
            continue
        url_match = _URL_RE.search(row_text)
        url = url_match.group(0).rstrip(")>]") if url_match else None
        published[number] = {"url": url, "status": "published"}
    return published


def _novel_title(novel_dir, tracker_path):
    """اسم الرواية من عنوان المتتبع «...» أو اسم المجلد."""
    if tracker_path and os.path.isfile(tracker_path):
        try:
            with open(tracker_path, encoding="utf-8") as fh:
                for line in fh:
                    match = _TRACKER_TITLE_RE.search(line)
                    if match:
                        return match.group(1).strip()
                    if line.startswith("#"):
                        break
        except OSError:
            pass
    return os.path.basename(os.path.abspath(novel_dir))


def _has_chapters(novel_dir):
    """هل يحوي مجلد الرواية أي ملف فصل؟ (لتمييز مجلدات
    `novel-*` غير الروائية، كمسوحات، عن الروايات)."""
    try:
        return bool(count_ready_chapters(novel_dir))
    except StockDashboardError:
        return False


def _tracker_path(novel_dir):
    """مسار متتبع النشر في مجلد رواية (أو None)."""
    direct = os.path.join(novel_dir, "published-tracker.md")
    if os.path.isfile(direct):
        return direct
    matches = sorted(glob.glob(
        os.path.join(novel_dir, "*tracker*.md")))
    return matches[0] if matches else None


def scan_novel(novel_dir, today=None):
    """امسح رواية واحدة: (سطر مخزون، أصول دفتر التغطية).

    كل فصل أصل في الدفتر: منشور مع رابط النشر من المتتبع،
    أو جاهز بلا رابط. فصل مذكور في المتتبع كمنشور بلا ملف
    فصل على القرص لا يُعدّ جاهزًا ولا يدخل الدفتر (يُذكر في
    ملاحظة يضيفها المستدعي إن شاء — المسح يقرأ القرص).
    """
    today = _today_cairo(today)
    ready_numbers = count_ready_chapters(novel_dir)
    tracker = _tracker_path(novel_dir)
    published = parse_published_tracker(tracker)
    title = _novel_title(novel_dir, tracker)
    published_count = sum(
        1 for n in ready_numbers if n in published)
    entry = _stock_entry(title, "novel", len(ready_numbers),
                         published_count, CHAPTERS_PER_DAY, today)
    assets = []
    for number in ready_numbers:
        record = published.get(number)
        if record is not None:
            assets.append({
                "id": "chapter-%02d" % number,
                "stock": title,
                "kind": "novel",
                "status": "published",
                "published_where": record.get("url"),
                "title": "الفصل %d" % number,
            })
        else:
            assets.append({
                "id": "chapter-%02d" % number,
                "stock": title,
                "kind": "novel",
                "status": "ready",
                "published_where": None,
                "title": "الفصل %d" % number,
            })
    return entry, assets


def scan_reels(videos_dir):
    """امسح الريلز الجاهزة: كل `*-final.mp4` تكراريًا.

    بلا وتيرة يومية ثابتة للريلز فلا تاريخ نفاد ولا أيام
    تغطية ولا تنبيه — تُسرد جاهزة فقط، وحالة النشر غير
    معروفة من الملفات وحدها فتُعدّ «جاهزة» (انظر notes في
    build_dashboard). مجلد غائب ← مخزون صفري بلا خطأ.
    """
    assets = []
    if videos_dir and os.path.isdir(videos_dir):
        for root, _dirs, files in os.walk(videos_dir):
            for name in sorted(files):
                match = REEL_FILE_RE.match(name)
                if not match:
                    continue
                full = os.path.join(root, name)
                rel = os.path.relpath(full, videos_dir)
                assets.append({
                    "id": rel.replace(os.sep, "/"),
                    "stock": "الريلز الجاهزة",
                    "kind": "reels",
                    "status": "ready",
                    "published_where": None,
                    "title": match.group(1),
                })
    entry = _stock_entry("الريلز الجاهزة", "reels", len(assets), 0,
                         None, _today_cairo())
    return entry, assets


def scan_blogger(blogger_dir, today=None):
    """امسح طابور مقالات بلوجر: `post-NN.md` الأساسية فقط.

    `-v2` توسعة لنفس المنشور لا منشور جديد. المنشور منها
    يُعرف من `published.json` الاختياري (قائمة أرقام) —
    وبلاه تُعدّ كلها جاهزة غير منشورة. مجلد غائب ← صفري.
    """
    today = _today_cairo(today)
    numbers = []
    if blogger_dir and os.path.isdir(blogger_dir):
        try:
            names = os.listdir(blogger_dir)
        except OSError as exc:
            raise StockDashboardError(
                "تعذّر قراءة مجلد المقالات %s: %s"
                % (blogger_dir, exc))
        for name in names:
            match = BLOGGER_POST_RE.match(name)
            if match:
                numbers.append(int(match.group(1)))
    numbers.sort()
    published_numbers = set()
    published_path = os.path.join(blogger_dir, "published.json") \
        if blogger_dir else None
    if published_path and os.path.isfile(published_path):
        try:
            with open(published_path, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                for item in data:
                    try:
                        published_numbers.add(int(item))
                    except (TypeError, ValueError):
                        continue
        except (ValueError, OSError):
            published_numbers = set()
    published_count = sum(
        1 for n in numbers if n in published_numbers)
    entry = _stock_entry("مقالات بلوجر", "articles", len(numbers),
                         published_count, ARTICLES_PER_DAY, today)
    assets = []
    for number in numbers:
        is_published = number in published_numbers
        assets.append({
            "id": "post-%02d" % number,
            "stock": "مقالات بلوجر",
            "kind": "articles",
            "status": "published" if is_published else "ready",
            "published_where": ("https://qisaswaebar.blogspot.com/"
                                if is_published else None),
            "title": "المقال %d" % number,
        })
    return entry, assets


def scan_story_queue_text(text, statuses=None):
    """امسح طابور قصص من نصه (عبر lib/queue.py قراءة فقط).

    يرجع (سطر مخزون، أصول الدفتر، مشكلات التحقق). الجاهز
    = عناصر الانتظار؛ والمنشور = ما نُشر على المنصات الأربع
    كلها؛ والمتبقي = الباقي. بلا وتيرة يومية ثابتة للقصص
    فلا تاريخ نفاد ولا تغطية ولا تنبيه. مشكلات التحقق من
    `queue_check.validate_queue_text` تُرجع كملاحظات ولا
    تُسقط المسح.
    """
    entries = queue_lib.parse_waiting_entries(text, statuses)
    issues = queue_check_lib.validate_queue_text(text or "")
    ready = len(entries)
    published_count = 0
    assets = []
    for entry in entries:
        publish = entry.get("publish") or \
            queue_lib.default_publish_statuses()
        platforms_done = [p for p in queue_lib.PUBLISH_PLATFORMS
                          if publish.get(p) == "published"]
        is_published = len(platforms_done) == \
            len(queue_lib.PUBLISH_PLATFORMS)
        if is_published:
            published_count += 1
        where = None
        if platforms_done:
            where = "، ".join(platforms_done)
        assets.append({
            "id": "story-%d" % entry["number"],
            "stock": "طابور القصص",
            "kind": "stories",
            "status": "published" if is_published else "ready",
            "published_where": where,
            "title": entry.get("title"),
        })
    entry = _stock_entry("طابور القصص", "stories", ready,
                         published_count, None, _today_cairo())
    return entry, assets, issues


def scan_story_queue(queue_path):
    """امسح طابور قصص من ملف (قراءة فقط)."""
    if not queue_path or not os.path.isfile(queue_path):
        entry = _stock_entry("طابور القصص", "stories", 0, 0, None,
                             _today_cairo())
        return entry, [], ["ملف الطابور غائب: %s" % (queue_path,)]
    statuses = queue_lib.load_publish_statuses(queue_path)
    try:
        with open(queue_path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        raise StockDashboardError(
            "تعذّر قراءة ملف الطابور %s: %s" % (queue_path, exc))
    return scan_story_queue_text(text, statuses)


def _int_or(value, default=0):
    """عدد صحيح دفاعي: قيمة غير عددية ← الافتراضي."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _tokens_estimated(state, model, now=None):
    """الرموز التقديرية اليوم لنموذج من `llm_state`.

    من `provider_status(state, model, model=model)[tpd_tokens]`
    — تقديري (طول النص ÷ 4 عند التسجيل) لا عدّ فعلي من
    المزوّد، ويُوسم كذلك باسم الحقل `tokens_estimated_today`
    وفي التوثيق. عطل القراءة ← None (لا رقم مختلَق).
    """
    from lib import llm_state
    try:
        status = llm_state.provider_status(state, model,
                                           model=model, now=now)
    except Exception:  # noqa: BLE001 — القراءة لا تُسقط اللوحة
        return None
    if not isinstance(status, dict):
        return None
    tokens = status.get("tpd_tokens")
    if tokens is None:
        return None
    return _int_or(tokens, 0)


def scan_model_usage(state=None, usage=None, now=None):
    """امسح استخدام النماذج اليوم (نمط 4 — لوحة فقط).

    يرجع قائمة مرتبة بترتيب جدول الميزانيات، سطر لكل مزود:
    {provider, model, calls_today, successes_today,
    failures_today, tokens_estimated_today, remaining,
    daily_limit, reset_at, cooling_down}.

    الافتراضي من `model_router.usage_summary(state, now)`؛
    والرموز التقديرية من `llm_state.provider_status(...)`
    (انظر `_tokens_estimated`) — إلا إن حمل الملخص المحقون
    `tokens_estimated_today` أصلًا فيُستخدم كما هو. `usage`
    محقون للاختبارات (قاموس ملخص الاستخدام نفسه). كل حقل
    اختياري يُقرأ بـ `.get` دفاعيًا (بلا اعتماد على أي حقل
    جديد من خارج هذه الوحدة): غياب النموذج ← نموذج جدول
    الميزانيات، وغياب المتبقي/الحد ← حسابهما من الجدول
    والمكالمات. قراءة فقط — بلا شبكة وبلا تسجيل.
    """
    from lib import llm_state
    from lib import model_router
    if usage is None:
        usage = model_router.usage_summary(state, now)
    if not isinstance(usage, dict):
        raise StockDashboardError(
            "ملخص استخدام غير صالح: %r (يجب أن يكون قاموسًا)"
            % (usage,))
    budgets = model_router.provider_budgets()
    order = [key for key in budgets if key in usage] + \
        [key for key in usage if key not in budgets]
    resolved_state = state
    rows = []
    for key in order:
        entry = usage.get(key) or {}
        if not isinstance(entry, dict):
            entry = {}
        budget = budgets.get(key) or {}
        model = entry.get("model") or budget.get("model")
        calls = _int_or(entry.get("calls_today"), 0)
        tokens = entry.get("tokens_estimated_today")
        if tokens is None and model is not None:
            if resolved_state is None:
                resolved_state = llm_state.load_state()
            tokens = _tokens_estimated(resolved_state, model,
                                       now=now)
        daily_limit = entry.get("daily_limit")
        if daily_limit is None:
            limit = budget.get("daily_calls")
            daily_limit = limit if limit else None
        remaining = entry.get("remaining")
        if remaining is None:
            if daily_limit is None:
                remaining = None
            else:
                remaining = max(0, daily_limit - calls)
        rows.append({
            "provider": key,
            "model": model,
            "calls_today": calls,
            "successes_today": _int_or(
                entry.get("successes_today"), 0),
            "failures_today": _int_or(
                entry.get("failures_today"), 0),
            "tokens_estimated_today": tokens,
            "remaining": remaining,
            "daily_limit": daily_limit,
            "reset_at": entry.get("reset_at")
                        or budget.get("reset_at"),
            "cooling_down": bool(entry.get("cooling_down", False)),
        })
    return rows


def _latency_for(latencies, provider, driver):
    """زمن محقون: بالمحرك أولًا ثم بمفتاح المزود، أو None."""
    if not isinstance(latencies, dict):
        return None
    for lookup in (driver, provider):
        if lookup is not None and lookup in latencies:
            value = latencies[lookup]
            if value is None:
                return None
            try:
                return round(float(value), 2)
            except (TypeError, ValueError):
                return None
    return None


def scan_provider_health(health_report=None, latencies=None):
    """امسح صحة المزودين (نمط 6 — لوحة فقط).

    يرجع بطاقة لكل مزود في جدول الميزانيات (مرتبة):
    {provider, model, driver, available, reason, detail,
    latency_ms} — أسماء المحركات من
    `model_router.provider_budgets()[key]["driver"]`.

    الافتراضي من `model_driver.driver_health_all()`؛ وزمن
    الاستجابة بقياس استدعاء `health()` الخفيف نفسه لكل
    محرك (`get_driver(driver).health()` بتوقيت `perf_counter`
    — فحص ملف/أمر محلي بلا شبكة ثقيلة، حسب عقد Driver؛
    ويُستدعى `health()` مرة ثانية لهذا القياس بعد تقرير
    `driver_health_all()` لأن التقرير نفسه بلا أزمنة).
    محرك غائب من التقرير ← بطاقة غير متاح بلا سبب
    (reason/detail ‏None) لا إسقاط للبطاقة.
    `health_report` محقون للاختبارات (قاموس التقرير نفسه،
    مفاتيحه أسماء محركات — أو مفاتيح مزودين دفاعيًا)؛
    و`latencies` قاموس زمن محقون (بالمحرك أو بالمزود) —
    وعند الحقن بلا زمن يكون `latency_ms` ‏None.
    """
    from lib import model_driver
    from lib import model_router
    budgets = model_router.provider_budgets()
    injected = health_report is not None
    if injected:
        report = health_report
    else:
        try:
            report = model_driver.driver_health_all()
        except Exception:  # noqa: BLE001 — الصحة لا تُسقط اللوحة
            report = {}
    if not isinstance(report, dict):
        report = {}
    cards = []
    for key in budgets:
        entry = budgets[key]
        driver_name = entry.get("driver")
        health = report.get(driver_name)
        if health is None:
            health = report.get(key)
        if not isinstance(health, dict):
            health = {}
        if injected:
            latency = _latency_for(latencies, key, driver_name)
        else:
            latency = None
            try:
                driver = model_driver.get_driver(driver_name)
                start = time.perf_counter()
                try:
                    driver.health()
                finally:
                    latency = round(
                        (time.perf_counter() - start) * 1000.0, 2)
            except Exception:  # noqa: BLE001 — زمن بلا قياس
                latency = None
        cards.append({
            "provider": key,
            "model": entry.get("model"),
            "driver": driver_name,
            "available": bool(health.get("available")),
            "reason": health.get("reason"),
            "detail": health.get("detail"),
            "latency_ms": latency,
        })
    return cards


def _normalize_providers(providers):
    """وحّد مدخل `providers` إلى {usage: [...], health: [...]}.

    قاموس فيه قائمتا الدالتين (`usage`/`health`) ← يُنسخ
    كما هو (بقائمتين فارغتين للغائب منهما)؛ وقائمة مفردة
    ← تُفرَز حسب محتواها (بطاقة فيها `available` صحة،
    وسطر فيه `calls_today` استخدام)؛ وNone ← None (بلا
    مفتاح providers في اللوحة). نوع آخر ← خطأ عربي.
    """
    if providers is None:
        return None
    if isinstance(providers, dict):
        return {
            "usage": list(providers.get("usage") or []),
            "health": list(providers.get("health") or []),
        }
    if isinstance(providers, (list, tuple)):
        usage, health = [], []
        for item in providers:
            if not isinstance(item, dict):
                continue
            if "available" in item:
                health.append(item)
            elif "calls_today" in item:
                usage.append(item)
        return {"usage": usage, "health": health}
    raise StockDashboardError(
        "مدخل providers غير صالح: %r "
        "(يجب أن يكون قاموسًا فيه usage/health أو قائمة)"
        % (providers,))


def _merge_provider_rows(providers):
    """ادمج قائمتي الاستخدام والصحة بمفتاح المزود للعرض.

    يرجع صفًا لكل مزود ظهر في أي من القائمتين (ترتيب
    الاستخدام أولًا ثم الصحة): {provider, model, available
    (True/False/None بلا بطاقة صحة)، latency_ms، calls_today،
    tokens_estimated_today، remaining، reset_at} — وقيم
    غائبة ← None يعرضها HTML «—».
    """
    normalized = _normalize_providers(providers)
    if normalized is None:
        return []
    merged = {}
    order = []
    for row in normalized["usage"]:
        if not isinstance(row, dict):
            continue
        key = row.get("provider")
        if key is None or key in merged:
            continue
        merged[key] = {
            "provider": key,
            "model": row.get("model"),
            "available": None,
            "latency_ms": None,
            "calls_today": row.get("calls_today"),
            "tokens_estimated_today":
                row.get("tokens_estimated_today"),
            "remaining": row.get("remaining"),
            "reset_at": row.get("reset_at"),
        }
        order.append(key)
    for card in normalized["health"]:
        if not isinstance(card, dict):
            continue
        key = card.get("provider")
        if key is None:
            continue
        if key not in merged:
            merged[key] = {
                "provider": key,
                "model": card.get("model"),
                "available": None,
                "latency_ms": None,
                "calls_today": None,
                "tokens_estimated_today": None,
                "remaining": None,
                "reset_at": None,
            }
            order.append(key)
        row = merged[key]
        if row["model"] is None:
            row["model"] = card.get("model")
        row["available"] = card.get("available")
        row["latency_ms"] = card.get("latency_ms")
    return [merged[key] for key in order]


def validate_coverage(assets):
    """حقّق دفتر التغطية: كل أصل له حالة صالحة — وإلا خطأ.

    أصل بلا حالة (أو بحالة غير ready/published، أو بلا id،
    أو بلا مخزون) = StockDashboardError يسمّي الأصل.
    يرجع عدد الأصول المحققة.
    """
    count = 0
    for asset in (assets or []):
        asset_id = (asset or {}).get("id") if isinstance(asset, dict) \
            else None
        status = (asset or {}).get("status") \
            if isinstance(asset, dict) else None
        stock = (asset or {}).get("stock") \
            if isinstance(asset, dict) else None
        if not isinstance(asset, dict) or not asset_id or not stock:
            raise StockDashboardError(
                "أصل في دفتر التغطية بلا معرّف أو بلا مخزون: %r"
                % (asset,))
        if status not in ("ready", "published"):
            raise StockDashboardError(
                "أصل بلا حالة صالحة في دفتر التغطية: %s "
                "(الحالة: %r — يجب أن تكون جاهزًا ready أو منشورًا published)"
                % (asset_id, status))
        if status == "published" and not asset.get("published_where"):
            raise StockDashboardError(
                "أصل منشور بلا مكان نشر في دفتر التغطية: %s "
                "(أين نُشر؟)" % asset_id)
        count += 1
    return count


def diff_snapshots(current, previous):
    """ابرز التغييرات فقط مقابل لقطة سابقة (Deep Eye #3).

    يقارن مخزونات `current` بمخزونات `previous` (بالمخطط
    المجمّد) على الحقول: ready وpublished وremaining و
    coverage_days وexhaustion_date وalert. بلا سابقة ←
    كل مخزون «جديد» (field=added). مخزون اختفى ←
    (field=removed). الحقول المتطابقة لا تظهر إطلاقًا.
    """
    changes = []
    if not previous or not isinstance(previous, dict):
        for stock in (current or {}).get("stocks", []):
            changes.append({"stock": stock.get("name"),
                            "field": "added",
                            "previous": None,
                            "current": "مخزون جديد"})
        return changes
    prev_by_name = {}
    for stock in previous.get("stocks", []) or []:
        if isinstance(stock, dict) and stock.get("name"):
            prev_by_name[stock["name"]] = stock
    seen = set()
    for stock in (current or {}).get("stocks", []):
        name = stock.get("name")
        seen.add(name)
        prev = prev_by_name.get(name)
        if prev is None:
            changes.append({"stock": name, "field": "added",
                            "previous": None,
                            "current": "مخزون جديد"})
            continue
        for field in ("ready", "published", "remaining",
                      "coverage_days", "exhaustion_date", "alert"):
            if stock.get(field) != prev.get(field):
                changes.append({"stock": name, "field": field,
                                "previous": prev.get(field),
                                "current": stock.get(field)})
    for name in prev_by_name:
        if name not in seen:
            changes.append({"stock": name, "field": "removed",
                            "previous": "كان موجودًا",
                            "current": None})
    return changes


def build_dashboard(sources, today=None, previous=None,
                    generated_at=None, providers=None):
    """ابنِ لوحة المخزون كاملة من المصادر (قراءة فقط).

    `sources`: قاموس بالمفاتيح الاختيارية:
      novels_root: مجلد يحوي `novel-*/` (تُمسح كلها مرتبة)؛
      novels: قائمة مجلدات روايات صريحة (تغلب على الجذر)؛
      videos_dir: مجلد الريلز؛ blogger_dir: مجلد المقالات؛
      queue_path: ملف طابور القصص (أو queue_text نصه).
    `previous`: لقطة JSON السابقة (لإبراز التغييرات فقط).
    `providers`: قاموس فيه قائمتا `scan_model_usage` و
    `scan_provider_health` (`usage`/`health`) أو إحدى
    القائمتين مفردة — يُوحَّد إلى {usage, health} ويُضاف
    مفتاح "providers" إلى اللوحة؛ وبلاه (None) لا يظهر
    المفتاح إطلاقًا (غائب = بلا بيانات مزودين، مخطط v2).
    يرجع قاموسًا بالمخطط المجمّد في docstring الوحدة.
    """
    today = _today_cairo(today)
    sources = sources or {}
    stocks = []
    coverage = []
    notes = []

    novel_dirs = list(sources.get("novels") or [])
    novels_root = sources.get("novels_root")
    if not novel_dirs and novels_root and os.path.isdir(novels_root):
        novel_dirs = sorted(
            os.path.join(novels_root, name)
            for name in os.listdir(novels_root)
            if name.startswith("novel-")
            and os.path.isdir(os.path.join(novels_root, name))
            and _has_chapters(os.path.join(novels_root, name)))
    for novel_dir in novel_dirs:
        entry, assets = scan_novel(novel_dir, today)
        stocks.append(entry)
        coverage.extend(assets)
    if novel_dirs:
        notes.append(
            "الروايات: فصل واحد/يوم 21:00 بتوقيت القاهرة؛ "
            "تاريخ النفاد = تاريخ نشر آخر فصل متبقٍ.")

    videos_dir = sources.get("videos_dir")
    if videos_dir is not None:
        entry, assets = scan_reels(videos_dir)
        stocks.append(entry)
        coverage.extend(assets)
        notes.append(
            "الريلز: بلا وتيرة يومية ثابتة فلا تاريخ نفاد؛ "
            "وحالة النشر غير معروفة من الملفات وحدها فتُعدّ "
            "كلها جاهزة حتى يربطها متتبع نشر.")

    blogger_dir = sources.get("blogger_dir")
    if blogger_dir is not None:
        entry, assets = scan_blogger(blogger_dir, today)
        stocks.append(entry)
        coverage.extend(assets)
        notes.append(
            "المقالات: مقال واحد/يوم؛ والمنشور منها يُعرف "
            "فقط من published.json في مجلد المقالات — وبلاه "
            "تُعدّ كلها جاهزة غير منشورة.")

    queue_text = sources.get("queue_text")
    queue_path = sources.get("queue_path")
    if queue_text is not None or queue_path is not None:
        if queue_text is not None:
            entry, assets, issues = scan_story_queue_text(
                queue_text, sources.get("queue_statuses"))
        else:
            entry, assets, issues = scan_story_queue(queue_path)
        stocks.append(entry)
        coverage.extend(assets)
        for issue in issues:
            notes.append("طابور القصص: %s" % issue)
        notes.append(
            "القصص: بلا وتيرة يومية ثابتة فلا تاريخ نفاد؛ "
            "والمنشور هو ما نُشر على المنصات الأربع كلها.")

    validate_coverage(coverage)

    alerts = [{"stock": s["name"],
               "message": s["alert_message"],
               "coverage_days": s["coverage_days"]}
              for s in stocks if s["alert"]]
    changes = diff_snapshots({"stocks": stocks}, previous)
    generated = _now_cairo_iso(generated_at)
    normalized_providers = _normalize_providers(providers)
    if normalized_providers is not None:
        notes.append(
            "المزودون: الرموز التقديرية (طول النص ÷ 4) لا عدّ "
            "فعلي من المزوّد؛ وزمن الاستجابة زمن فحص الصحة "
            "الخفيف لا زمن توليد.")
    result = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated,
        "date": today.isoformat(),
        "stocks": stocks,
        "coverage": coverage,
        "alerts": alerts,
        "changes": changes,
        "notes": notes,
    }
    if normalized_providers is not None:
        result["providers"] = normalized_providers
    return result


def render_html(dashboard):
    """صفحة HTML واحدة للوحة (عربية RTL، كل النصوص مهرّبة)."""
    dashboard = dashboard or {}
    title = "لوحة مخزون المحتوى — qisas-studio"
    generated = dashboard.get("generated_at", "")
    date = dashboard.get("date", "")
    stocks = dashboard.get("stocks", []) or []
    alerts = dashboard.get("alerts", []) or []
    changes = dashboard.get("changes", []) or []
    coverage = dashboard.get("coverage", []) or []
    notes = dashboard.get("notes", []) or []

    def esc(value):
        return html.escape("" if value is None else str(value))

    stock_rows = []
    for stock in stocks:
        exhaustion = stock.get("exhaustion_date") or "—"
        coverage_days = stock.get("coverage_days")
        coverage_text = "—" if coverage_days is None \
            else str(coverage_days)
        alert_text = "⚠ تنبيه" if stock.get("alert") else "—"
        stock_rows.append(
            "<tr><td>%s</td><td>%s</td><td>%d</td><td>%d</td>"
            "<td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (esc(stock.get("name")), esc(stock.get("kind")),
               stock.get("ready", 0), stock.get("published", 0),
               stock.get("remaining", 0), esc(exhaustion),
               esc(coverage_text), esc(alert_text)))
    if not stock_rows:
        stock_rows.append(
            "<tr><td colspan=\"8\">لا مخزون — بلا مصادر.</td></tr>")

    if alerts:
        alert_items = "".join(
            "<li>%s</li>" % esc(a.get("message")) for a in alerts)
        alerts_html = "<ul>%s</ul>" % alert_items
    else:
        alerts_html = "<p>لا تنبيهات — كل المخزونات فوق 7 أيام.</p>"

    if changes:
        change_rows = "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (esc(c.get("stock")), esc(c.get("field")),
               esc(c.get("previous")), esc(c.get("current")))
            for c in changes)
        changes_html = (
            "<table>\n<tr><th>المخزون</th><th>الحقل</th>"
            "<th>السابق</th><th>الحالي</th></tr>\n%s\n</table>"
            % change_rows)
    else:
        changes_html = "<p>لا تغييرات مقابل اللقطة السابقة.</p>"

    coverage_rows = []
    for asset in coverage:
        status = asset.get("status")
        label = "منشور" if status == "published" else "جاهز"
        where = asset.get("published_where") or "—"
        coverage_rows.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
            "<td>%s</td></tr>"
            % (esc(asset.get("id")), esc(asset.get("stock")),
               esc(label), esc(where), esc(asset.get("title"))))
    if not coverage_rows:
        coverage_rows.append(
            "<tr><td colspan=\"5\">دفتر التغطية فارغ.</td></tr>")

    notes_html = "".join(
        "<li>%s</li>" % esc(note) for note in notes) if notes \
        else "<li>بلا ملاحظات.</li>"

    provider_rows = _merge_provider_rows(
        dashboard.get("providers"))
    if provider_rows:
        rows_html = []
        for row in provider_rows:
            available = row.get("available")
            if available is True:
                available_text = "نعم"
            elif available is False:
                available_text = "لا"
            else:
                available_text = "—"
            latency = row.get("latency_ms")
            latency_text = "—" if latency is None \
                else ("%.1f" % latency)
            calls = row.get("calls_today")
            calls_text = "—" if calls is None else str(calls)
            tokens = row.get("tokens_estimated_today")
            tokens_text = "—" if tokens is None else str(tokens)
            remaining = row.get("remaining")
            if remaining is None and calls is None:
                remaining_text = "—"  # بلا سطر استخدام أصلًا
            elif remaining is None:
                remaining_text = "غير محدود"  # ميزانية 0 = بلا حدّ
            else:
                remaining_text = str(remaining)
            rows_html.append(
                "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                "<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                % (esc(row.get("provider")), esc(row.get("model")),
                   esc(available_text), esc(latency_text),
                   esc(calls_text), esc(tokens_text),
                   esc(remaining_text), esc(row.get("reset_at"))))
        providers_html = (
            "<table>\n<tr><th>المزود</th><th>النموذج</th>"
            "<th>متاح؟</th><th>زمن الاستجابة (م.ث)</th>"
            "<th>مكالمات اليوم</th><th>الرموز التقديرية</th>"
            "<th>المتبقي</th><th>إعادة الضبط</th></tr>\n%s\n</table>"
            % "\n".join(rows_html))
    else:
        providers_html = "<p>بلا بيانات مزودين.</p>"

    return (
        "<!DOCTYPE html>\n<html lang=\"ar\" dir=\"rtl\">\n<head>\n"
        "<meta charset=\"utf-8\">\n<title>%s</title>\n"
        "<style>body{font-family:sans-serif;margin:2em}"
        "table{border-collapse:collapse;width:100%%}"
        "th,td{border:1px solid #999;padding:.4em;text-align:right}"
        ".alert{color:red;font-weight:bold}"
        "</style>\n</head>\n<body>\n<h1>%s</h1>\n"
        "<p>أُنشئ: %s — تاريخ اللقطة: %s</p>\n"
        "<h2>التنبيهات</h2>\n%s\n"
        "<h2>المخزونات</h2>\n<table>\n"
        "<tr><th>المخزون</th><th>النوع</th><th>الجاهز</th>"
        "<th>المنشور</th><th>المتبقي</th><th>تاريخ النفاد</th>"
        "<th>أيام التغطية</th><th>التنبيه</th></tr>\n%s\n</table>\n"
        "<h2>المزودون</h2>\n%s\n"
        "<h2>التغييرات مقابل اللقطة السابقة</h2>\n%s\n"
        "<h2>دفتر التغطية</h2>\n<table>\n"
        "<tr><th>الأصل</th><th>المخزون</th><th>الحالة</th>"
        "<th>أين نُشر</th><th>العنوان</th></tr>\n%s\n</table>\n"
        "<h2>ملاحظات</h2>\n<ul>%s</ul>\n"
        "</body>\n</html>\n"
        % (esc(title), esc(title), esc(generated), esc(date),
           alerts_html, "\n".join(stock_rows), providers_html,
           changes_html, "\n".join(coverage_rows), notes_html))


def _timestamp_from(generated_at):
    """طابع زمني YYYYMMDD-HHMMSS من ISO أو الآن (القاهرة)."""
    try:
        moment = datetime.fromisoformat(
            str(generated_at).replace("Z", "+00:00"))
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=CAIRO)
        moment = moment.astimezone(CAIRO)
        return moment.strftime("%Y%m%d-%H%M%S")
    except (TypeError, ValueError):
        return datetime.now(tz=CAIRO).strftime("%Y%m%d-%H%M%S")


def write_dashboard(dashboard, runs_dir):
    """اكتب JSON + HTML في `runs_dir`؛ يرجع (json, html).

    الأسمان: `stock-dashboard-YYYYMMDD-HHMMSS.json/.html`
    (طابع اللقطة نفسها، لا وقت الكتابة) — والـJSON هو لقطة
    اليوم السابق للتشغيل التالي (يقرأها load_previous_snapshot).
    """
    os.makedirs(runs_dir, exist_ok=True)
    stamp = _timestamp_from(dashboard.get("generated_at"))
    json_path = os.path.join(
        runs_dir, "stock-dashboard-%s.json" % stamp)
    html_path = os.path.join(
        runs_dir, "stock-dashboard-%s.html" % stamp)
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(dashboard, fh, ensure_ascii=False, indent=2, allow_nan=False)
        fh.write("\n")
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(render_html(dashboard))
    return json_path, html_path


def load_previous_snapshot(runs_dir, exclude=None):
    """اقرأ أحدث لقطة JSON سابقة في `runs_dir` (أو None).

    ملف تالف أو غائب ← None (لا يُسقط التشغيل — اللقطة
    أساس مقارن لا بوابة). لقطة بمخطط أقدم (v1 بعد رفع
    المخطط إلى v2) تُتخطى كذلك — فجوة diff ليوم واحد
    (انظر docstring الوحدة). `exclude`: مسار يُستثنى (لقطة
    التشغيل الحالي نفسه).
    """
    if not runs_dir or not os.path.isdir(runs_dir):
        return None
    exclude_abs = os.path.abspath(exclude) if exclude else None
    candidates = []
    for name in os.listdir(runs_dir):
        if not (name.startswith("stock-dashboard-")
                and name.endswith(".json")):
            continue
        full = os.path.join(runs_dir, name)
        if exclude_abs and os.path.abspath(full) == exclude_abs:
            continue
        candidates.append(full)
    for path in sorted(candidates, reverse=True):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict) and \
                    data.get("schema_version") == SCHEMA_VERSION:
                return data
        except (ValueError, OSError):
            continue
    return None
