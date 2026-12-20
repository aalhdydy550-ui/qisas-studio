#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""الطابور — `studio.py queue add`: إضافة قصة إلى ملف الطابور بسطر واحد.

صيغة ملف الطابور (~/workspace/goals/goal/hidden_files/
story-queue-2026-11-20.md): قسم «في الانتظار» (أو «دفعة ثانية»)
فيه أسطر مرقّمة `N. **العنوان** — ملاحظة`. أمر الإضافة:

- يرفض العنوان المكرر (نفس العنوان بعد تجريد المسافات) في أي
  موضع من الملف — بلا تكرار أبدًا.
- يرقّم القصة الجديدة برقم أعلى رقم انتظار + 1، ويُلحقها بعد
  آخر سطر انتظار مرقّم (فتبقى في قسم الانتظار، لا في آخر الملف).
- يحفظ نص القصة الكامل في مجلد `queue/` داخل studio
  (`<رقم>-<slug>.txt`) ويشير إليه في الملاحظة؛ فملف الطابور
  يبقى قائمة موجزة كما هو، والنص الكامل محفوظ بجانبه.
- `parts`: عدد الأجزاء (1 = منشور واحد، 2+ = «يحتاج N أجزاء»).

لا يُمسّ أي قسم آخر من الملف، ولا يُعاد ترقيم شيء.
"""
import fcntl
import json
import os
import re
import tempfile
import threading

from lib import protect as protect_lib

QUEUE_WAITING_MARKERS = ("في الانتظار", "دفعة ثانية")

# --- حالات النشر متعدد المنصات — جولة v0.1.39 (أ2-8) ---
# مرجع تصميم من AutoContent.Live (المقارنة §4.11): قائمة
# انتظار نشر موحّدة — عنصر القائمة يحمل حالة نشر لكل منصة
# (facebook/youtube/tiktok/instagram: ‏pending/published/
# failed/skipped). المنصات الأربع هي نفسها منصات النشر في
# lib/publish.py (فيسبوك/يوتيوب) وlib/social_publish.py
# (TikTok/Instagram).
#
# التخزين: ملف جانبي JSON بجانب ملف الطابور
# (<طابور>.publish.json) — صيغة أسطر الطابور المرقّمة لا
# تُمسّ إطلاقًا، والعنصر القديم بلا حالات يُقرأ pending
# لكل المنصات. الملف الجانبي 600 مثل ملف الطابور نفسه.

PUBLISH_PLATFORMS = ("facebook", "youtube", "tiktok", "instagram")
PUBLISH_STATUSES = ("pending", "published", "failed", "skipped")
DEFAULT_PUBLISH_STATUS = "pending"

# قفل خيوط داخل العملية (يكمل قفل الملف بين العمليات).
_QUEUE_THREAD_LOCK = threading.Lock()


class QueueError(Exception):
    """خطأ في إضافة قصة للطابور (رسالته عربية)."""


# سطر انتظار مرقّم: `N. **العنوان** — ملاحظة` (الملاحظة اختيارية).
ENTRY_RE = re.compile(r"^\s*(\d+)\.\s+\*\*(.+?)\*\*\s*(?:—\s*(.*))?$")


def _norm_title(title):
    """طيّ العنوان للمقارنة: تجريد مسافات ومسافات داخلية زائدة."""
    return re.sub(r"\s+", " ", (title or "").strip())


def _slug(title):
    """slug عربي آمن لاسم الملف: حروف وأرقام وشرطات فقط."""
    text = re.sub(r"\s+", "-", _norm_title(title))
    text = re.sub(r"[^0-9A-Za-z\u0600-\u06FF\-_]+", "", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text or "qissa"


def parse_waiting_entries(text, publish_statuses=None):
    """اقرأ كل أسطر الانتظار المرقّمة من نص ملف الطابور.

    يرجع قائمة (رقم، عنوان، ملاحظة، رقم السطر) — لأسطر الأقسام
    «في الانتظار» و«دفعة ثانية» فقط. كل عنصر يحمل مفتاح
    "publish" (حالة نشر لكل منصة) — من publish_statuses
    (قاموس {رقم: {منصة: حالة}}) إن مُرّر، وإلا pending لكل
    المنصات (توافق رجعي: عنصر قديم بلا حالات).
    """
    entries = []
    waiting = False
    for i, line in enumerate(text.splitlines()):
        if line.startswith("## "):
            waiting = any(m in line for m in QUEUE_WAITING_MARKERS)
            continue
        if not waiting:
            continue
        m = ENTRY_RE.match(line.strip())
        if m:
            number = int(m.group(1))
            entries.append({"number": number,
                            "title": m.group(2).strip(),
                            "note": (m.group(3) or "").strip(),
                            "line": i,
                            "publish": _entry_publish(
                                publish_statuses, number)})
    return entries


def default_publish_statuses():
    """حالات نشر افتراضية: pending لكل المنصات الأربع."""
    return {p: DEFAULT_PUBLISH_STATUS for p in PUBLISH_PLATFORMS}


def _entry_publish(publish_statuses, number):
    """حالات عنصر واحد من خريطة الحالات — pending عند الغياب."""
    if not isinstance(publish_statuses, dict):
        return default_publish_statuses()
    raw = publish_statuses.get(number)
    if raw is None:
        raw = publish_statuses.get(str(number))
    if raw is None:
        return default_publish_statuses()
    try:
        return normalize_publish_statuses(raw)
    except QueueError:
        # خريطة تالفة جزئيًا لا تكسر قراءة الطابور كله.
        return default_publish_statuses()


def normalize_publish_statuses(value):
    """طبّع حالات نشر عنصر: {منصة: حالة} كاملة لكل المنصات.

    المنصات الغائبة pending؛ والمنصة أو الحالة غير المعروفة
    ترفع QueueError برسالة عربية. None/قاموس فارغ = الكل pending.
    """
    if value is None:
        return default_publish_statuses()
    if not isinstance(value, dict):
        raise QueueError(
            "حالات النشر يجب أن تكون قاموسًا {منصة: حالة} "
            "(وصل: %s)" % (value,))
    out = default_publish_statuses()
    for platform, status in value.items():
        if platform not in PUBLISH_PLATFORMS:
            raise QueueError(
                "منصة نشر غير معروفة: %s (المنصات: %s)"
                % (platform, "، ".join(PUBLISH_PLATFORMS)))
        if status not in PUBLISH_STATUSES:
            raise QueueError(
                "حالة نشر غير صالحة للمنصة %s: %s (الحالات: %s)"
                % (platform, status, "، ".join(PUBLISH_STATUSES)))
        out[platform] = status
    return out


def _normalize_statuses_map(statuses):
    """طبّع خريطة حالات كاملة {رقم: {منصة: حالة}} — مفاتيح int."""
    if statuses is None:
        return {}
    if not isinstance(statuses, dict):
        raise QueueError("خريطة حالات النشر يجب أن تكون قاموسًا")
    out = {}
    for number, value in statuses.items():
        try:
            key = int(number)
        except (TypeError, ValueError):
            raise QueueError(
                "رقم قصة غير صالح في حالات النشر: %s" % (number,))
        out[key] = normalize_publish_statuses(value)
    return out


def publish_statuses_path(queue_path):
    """مسار الملف الجانبي لحالات النشر بجانب ملف الطابور."""
    return queue_path + ".publish.json"


def load_publish_statuses(queue_path):
    """اقرأ حالات النشر من الملف الجانبي ({} إن غاب أو تلف).

    المدخلات التالفة تُتخطى مدخلًا مدخلًا — ملف جانبي تالف
    جزئيًا لا يكسر قراءة الطابور.
    """
    path = publish_statuses_path(queue_path)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError):
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for number, value in data.items():
        try:
            out[int(number)] = normalize_publish_statuses(value)
        except (QueueError, TypeError, ValueError):
            continue
    return out


def save_publish_statuses(queue_path, statuses):
    """احفظ خريطة حالات النشر في الملف الجانبي (كتابة ذرية 600).

    يرجع الخريطة المطبّعة. يرفع QueueError عند خريطة غير صالحة.
    """
    statuses = _normalize_statuses_map(statuses)
    payload = {str(n): v for n, v in sorted(statuses.items())}
    _write_atomic(publish_statuses_path(queue_path),
                  json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
                  + "\n")
    return statuses


def get_platform_status(statuses, number, platform):
    """حالة منصة واحدة لعنصر — pending عند غياب أي سجل."""
    if platform not in PUBLISH_PLATFORMS:
        raise QueueError(
            "منصة نشر غير معروفة: %s (المنصات: %s)"
            % (platform, "، ".join(PUBLISH_PLATFORMS)))
    try:
        entry = (statuses or {}).get(int(number))
    except (TypeError, ValueError):
        raise QueueError(
            "رقم قصة غير صالح: %s" % (number,))
    if entry is None:
        entry = (statuses or {}).get(str(number))
    if not isinstance(entry, dict):
        return DEFAULT_PUBLISH_STATUS
    return entry.get(platform, DEFAULT_PUBLISH_STATUS)


def update_platform_status(statuses, number, platform, status):
    """حدّث حالة منصة لعنصر في خريطة ذاكرة (دالة نقية).

    يرجع حالات العنصر المطبّعة كاملة بعد التحديث. يرفع
    QueueError عند منصة/حالة/رقم غير صالح. لا يكتب أي ملف —
    للحفظ الدائم استخدم set_platform_status. يحدّث القاموس
    الممرَّر في مكانه (فيُرى التحديث عبر get_platform_status
    على القاموس نفسه).
    """
    if platform not in PUBLISH_PLATFORMS:
        raise QueueError(
            "منصة نشر غير معروفة: %s (المنصات: %s)"
            % (platform, "، ".join(PUBLISH_PLATFORMS)))
    if status not in PUBLISH_STATUSES:
        raise QueueError(
            "حالة نشر غير صالحة: %s (الحالات: %s)"
            % (status, "، ".join(PUBLISH_STATUSES)))
    try:
        key = int(number)
    except (TypeError, ValueError):
        raise QueueError("رقم قصة غير صالح: %s" % (number,))
    if not isinstance(statuses, dict):
        raise QueueError("خريطة حالات النشر يجب أن تكون قاموسًا")
    # طبّع المدخلات الموجودة في مكانها (مفاتيح str ← int).
    for old_key in list(statuses.keys()):
        try:
            int_key = int(old_key)
        except (TypeError, ValueError):
            raise QueueError(
                "رقم قصة غير صالح في حالات النشر: %s" % (old_key,))
        value = statuses.pop(old_key)
        statuses[int_key] = normalize_publish_statuses(value)
    entry = statuses.get(key, default_publish_statuses())
    entry[platform] = status
    statuses[key] = entry
    return dict(entry)


def set_platform_status(queue_path, number, platform, status):
    """حدّث حالة منصة لعنصر واحفظها في الملف الجانبي.

    تحت القفل نفسه المستخدَم في add_story (خيط + ملف) فلا
    تضيع تحديثات متوازية. يرجع حالات العنصر المطبّعة كاملة.
    يرفع QueueError عند منصة/حالة/رقم غير صالح.
    """
    if platform not in PUBLISH_PLATFORMS:
        raise QueueError(
            "منصة نشر غير معروفة: %s (المنصات: %s)"
            % (platform, "، ".join(PUBLISH_PLATFORMS)))
    if status not in PUBLISH_STATUSES:
        raise QueueError(
            "حالة نشر غير صالحة: %s (الحالات: %s)"
            % (status, "، ".join(PUBLISH_STATUSES)))
    os.makedirs(os.path.dirname(os.path.abspath(queue_path)),
                exist_ok=True)
    with _QUEUE_THREAD_LOCK:
        lock_path = queue_path + ".lock"
        with open(lock_path, "a+", encoding="utf-8") as lock_f:
            fcntl.flock(lock_f, fcntl.LOCK_EX)
            try:
                # رقم غير موجود في الانتظار = QueueError (كما يعد
                # docstring) — وإلا كان الملف الجانبي يحمل حالة
                # لقصة وهمية لا تظهر في أي قائمة. ملف طابور
                # غائب = سلوك قديم (بلا تحقق) للتوافق.
                if os.path.isfile(queue_path):
                    with open(queue_path, encoding="utf-8") as qf:
                        waiting = parse_waiting_entries(qf.read())
                    try:
                        num = int(number)
                    except (TypeError, ValueError):
                        raise QueueError(
                            "رقم قصة غير صالح: %s" % (number,))
                    if num not in {e.get("number") for e in waiting}:
                        raise QueueError(
                            "لا توجد قصة بهذا الرقم في الانتظار: %s"
                            % (number,))
                statuses = load_publish_statuses(queue_path)
                entry = update_platform_status(statuses, number,
                                               platform, status)
                statuses[int(number)] = entry
                save_publish_statuses(queue_path, statuses)
                return dict(entry)
            finally:
                fcntl.flock(lock_f, fcntl.LOCK_UN)


def entries_with_publish(text, queue_path=None):
    """اقرأ عناصر الانتظار مع حالات نشرها.

    بلا queue_path: الكل pending (توافق رجعي). معه: تُقرأ
    الحالات من الملف الجانبي بجانب ملف الطابور.
    """
    statuses = (load_publish_statuses(queue_path)
                if queue_path else None)
    return parse_waiting_entries(text, statuses)


def pending_for_platform(entries, platform):
    """قائمة العناصر المعلّقة (pending) على منصة واحدة.

    يرجع قائمة العناصر نفسها (قواميس parse_waiting_entries)
    — لا أرقامًا فقط، ليظهر العنوان مع الرقم في أي واجهة.
    """
    if platform not in PUBLISH_PLATFORMS:
        raise QueueError(
            "منصة نشر غير معروفة: %s (المنصات: %s)"
            % (platform, "، ".join(PUBLISH_PLATFORMS)))
    out = []
    for entry in entries or []:
        publish = entry.get("publish") or default_publish_statuses()
        if publish.get(platform, DEFAULT_PUBLISH_STATUS) \
                == DEFAULT_PUBLISH_STATUS:
            out.append(entry)
    return out


def publish_summary(entries):
    """ملخص موحّد: عدد المعلق/المنشور/الفاشل/المتخطى لكل منصة.

    يرجع {"entries": N, <منصة>: {pending, published, failed,
    skipped, total}} — total لكل منصة يساوي عدد العناصر.
    """
    entries = list(entries or [])
    summary = {"entries": len(entries)}
    for platform in PUBLISH_PLATFORMS:
        counts = {s: 0 for s in PUBLISH_STATUSES}
        for entry in entries:
            publish = entry.get("publish") or default_publish_statuses()
            status = publish.get(platform, DEFAULT_PUBLISH_STATUS)
            if status not in counts:
                status = DEFAULT_PUBLISH_STATUS
            counts[status] += 1
        counts["total"] = len(entries)
        summary[platform] = counts
    return summary


# --- عرض الطابور بحد افتراضي (تحسينات UX 2026-12-14) ---
# `queue list` كان يطبع الطابور كله (67 قصة حيًا) بلا علامة
# على التالية وبلا حالة منصات. الآن: افتراضي 10، و0 = الكل،
# وأول عنصر «التالي»، وحالة كل منصة بالعربية إن توفرت.

DEFAULT_LIST_LIMIT = 10
PLATFORM_LABELS_AR = {"facebook": "فيسبوك", "youtube": "يوتيوب",
                      "tiktok": "تيك توك", "instagram": "إنستغرام"}
STATUS_LABELS_AR = {"pending": "معلق", "published": "منشور",
                    "failed": "فاشل", "skipped": "متخطى"}


def list_entries(entries, limit=DEFAULT_LIST_LIMIT):
    """اقطع قائمة الانتظار لحد العرض — دالة نقية قراءة فقط.

    limit: عدد معروض (الافتراضي 10)؛ 0 أو None = الكل؛
    سالب أو غير عددي يرفع QueueError. يرجع {entries (المعروضة،
    أولها يحمل is_next=True), total, shown, hidden, limit}.
    """
    entries = list(entries or [])
    if limit is None:
        limit = 0
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise QueueError("حد العرض يجب أن يكون عددًا صحيحًا "
                         "(0 = الكل) — وصل: %s" % (limit,))
    if limit < 0:
        raise QueueError("حد العرض لا يكون سالبًا (0 = الكل) — "
                         "وصل: %d" % limit)
    shown = entries if limit == 0 else entries[:limit]
    shown = [dict(e, is_next=(i == 0))
             for i, e in enumerate(shown)]
    return {"entries": shown, "total": len(entries),
            "shown": len(shown),
            "hidden": len(entries) - len(shown), "limit": limit}


def _publish_label(entry):
    """حالة منصات عنصر بالعربية — أو '' إن لا حالات متوفرة.

    الكل معلق يُختصر «لم يُنشر على أي منصة بعد» بدل أربعة
    «معلق»؛ وأي حالة أخرى تُسمّى لكل منصة.
    """
    publish = entry.get("publish")
    if not isinstance(publish, dict) or not publish:
        return ""
    statuses = {p: publish.get(p, DEFAULT_PUBLISH_STATUS)
                for p in PUBLISH_PLATFORMS}
    if all(s == DEFAULT_PUBLISH_STATUS for s in statuses.values()):
        return "لم يُنشر على أي منصة بعد"
    return "، ".join(
        "%s: %s" % (PLATFORM_LABELS_AR[p],
                    STATUS_LABELS_AR.get(statuses[p], statuses[p]))
        for p in PUBLISH_PLATFORMS)


def format_queue_list(entries, limit=DEFAULT_LIST_LIMIT,
                      queue_path=None):
    """نص `queue list`: حد افتراضي 10، «التالي» أولًا، حالة
    كل منصة، وسطر بما خُفي وكيف يُعرض الكل (--limit 0)."""
    page = list_entries(entries, limit=limit)
    if not page["total"]:
        return "الطابور فارغ — لا قصص في الانتظار."
    where = " — %s" % queue_path if queue_path else ""
    if page["hidden"]:
        lines = ["قصص في الانتظار (عرض %d من %d)%s:"
                 % (page["shown"], page["total"], where)]
    else:
        lines = ["قصص في الانتظار (%d)%s:" % (page["total"], where)]
    for entry in page["entries"]:
        mark = "▶ التالي: " if entry.get("is_next") else "  "
        label = _publish_label(entry)
        lines.append("%s%d. %s%s"
                     % (mark, entry.get("number"),
                        entry.get("title", ""),
                        " [%s]" % label if label else ""))
    if page["hidden"]:
        lines.append("… و%d قصة أخرى مخفية — اعرض الكل بـ "
                     "`queue list --limit 0`" % page["hidden"])
    return "\n".join(lines)


def _resolve_story_index(story_index, embed_fn):
    """حلّ فهرس التشابه لخطاف add_story — أو None إن لم يوجد.

    التفعيل صريح: يُفحص فقط عند تمرير story_index (كائن
    StoryIndex أو مسار مجلد) — وبلا تمرير يُرجع None فلا
    فحص ولا تكلفة ولا إنشاء مجلدات، ويعمل add_story كما كان
    تمامًا. استيراد كسول: lib.queue تبقى قابلة للاستيراد
    حتى لو تعذّر استيراد طبقة الفهرس.
    """
    try:
        from lib import story_index as story_index_lib
    except Exception:
        return None
    try:
        return story_index_lib.resolve_index(story_index, embed_fn)
    except Exception:
        return None


def _check_similar_story(title, text, index):
    """فحص شبه التكرار قبل الإضافة — يرجع (نتيجة، ملاحظة).

    index: كائن StoryIndex محلول مسبقًا (أو None = تخطَّ
    الفحص بصمت). نتيجة: {"checked": True, "best_score":
    float|None, "best_title": str|None} عند نجاح الفحص، أو
    None عند التخطي/التعذّر. ملاحظة: سطر عربي واحد عند
    fail-open (الفهرس/التضمين غير متاح) — تُعرض في نتيجة
    الإضافة ولا تمنعها. أي استثناء من الفهرس/التضمين يُبتلع
    هنا عمدًا (fail-open) — الفحص مساعِد لا بوابة.
    """
    if index is None:
        return None, None
    if not getattr(index, "available", False):
        return None, ("تعذّر فحص التشابه (مكتبة qdrant_client غير "
                      "مثبّتة) — أُضيفت القصة دون فحص")
    try:
        from lib import story_index as story_index_lib
        hits = index.find_similar(
            title + "\n" + text,
            threshold=story_index_lib.SIMILARITY_THRESHOLD)
    except Exception:
        return None, ("تعذّر فحص التشابه (الفهرس أو التضمينات "
                      "غير متاحة) — أُضيفت القصة دون فحص")
    if hits:
        best = hits[0]
        return ({"checked": True,
                 "best_score": best.get("score"),
                 "best_title": best.get("title")},
                None)
    return {"checked": True, "best_score": None,
            "best_title": None}, None


def add_story(queue_path, title, text, parts=1, note=None,
              stories_dir=None, story_index=None, embed_fn=None):
    """أضف قصة إلى ملف الطابور. يرجع {"number", "title", "text_file"}.

    يرفع QueueError عند: عنوان فارغ، نص فارغ، عنوان مكرر، عدد
    أجزاء غير صالح، أو مجلد نصوص غير قابل للكتابة. ملف طابور
    غائب يُنشأ بالهيكل المعتاد بدل الرفض.

    خطاف شبه التكرار (جولة v0.1.48 — فهرس Qdrant المحلي):
    بعد فحص التكرار الحرفي، إن مُرِّر فهرس (story_index:
    كائن StoryIndex أو مسار مجلد، مع embed_fn اختياريًا)
    يُضمَّن النص الجديد ويُبحث عن شبيه؛ وأفضل تشابه فوق
    عتبة 0.70 يرفع QueueError يسمّي القصة الموجودة والدرجة —
    والرفض قبل أي كتابة فلا يبقى أثر. وإن تعذّر الفهرس/
    التضمين تُتابع الإضافة (fail-open) مع سطر ملاحظة واحد
    في النتيجة ("index_note"). والقصة المضافة تُفهرس
    (best-effort) بعد نجاح الكتابة. بلا story_index ممرَّر
    يُتخطى الفحص بصمت بلا أي تكلفة — فالمسار القديم (بلا
    فهرس) يعمل كما كان تمامًا، والتوصيل في studio.py
    (مالك المنسّق) بتمرير الفهرس الافتراضي صراحةً.

    سلوك المستدعين عند رفض شبه مكرر (QueueError — مُتحقق
    بالقراءة، لا تعديل عليهم في هذه الجولة):
    - cmd_queue_add (studio.py): يمسك QueueError → يطبع
      «رفضت الإضافة: …» ويرجع 1 — رفض نظيف بلا أي كتابة.
    - request_flow._default_queue_add: يغلّف QueueError في
      RequestFlowError («تعذّر حفظ القصة في الطابور: …») —
      طلب العميل يفشل قبل أي تشغيل إنتاج، بلا قصة نصف
      محفوظة وبلا فيديو.
    - ideas.add_idea: يمرّر QueueError كما هو إلى أمر ideas
      في studio.py الذي يمسكه → «رفضت الإضافة: …» ويرجع 1.
    - queue_import.import_story: يمرّر QueueError إلى أمر
      queue import الذي يمسكه → «فشل الاستيراد: …» ويرجع 1؛
      تنبيه: الأجزاء السابقة للجزء المرفوض تبقى مضافة
      (استيراد جزئي) لأن الإضافة تتم جزءًا جزءًا — فحص
      الاستيراد الكامل قبل أي إضافة عمل مستقبلي لا هذه الجولة.

    إصلاح اختراق 2026-11-22: الإضافة كانت قراءة-تعديل-كتابة
    بلا قفل وبلا ذرية — إضافتان متوازيتان فقدتا إحداهما (أُثبت
    حيًا: 10 إضافات متوازية بقي منها 8 فقط). الآن قفل ملف
    حصري يغطي القراءة والحساب والكتابة كلها، والكتابة ذرية
    (ملف مؤقت + os.replace) فلا يتلف الطابور بانقطاع منتصف
    الكتابة.
    """
    title = _norm_title(title)
    if not title:
        raise QueueError("عنوان القصة فارغ")
    # إصلاح اختبار اختراق 2026-11-22 (M3): `*` في العنوان كان
    # يكسر تحليل `**...**` (عنوان فيه `** — ` يُقرأ عنوانًا
    # مقطوعًا فيتجاوز منع التكرار) — يُرفض صراحةً.
    if "*" in title:
        raise QueueError("عنوان القصة لا يجوز أن يحوي `*`: %s" % title)
    # إصلاح اختبار اختراق 2026-11-22 (L12): `parts=True` كان
    # يُقبل كـ1 لأن bool صنف فرعي من int — يُرفض صراحةً.
    if isinstance(parts, bool):
        raise QueueError("عدد الأجزاء يجب أن يكون عددًا صحيحًا (وصل: %s)"
                         % parts)
    if not text or not text.strip():
        raise QueueError("نص القصة فارغ")
    if not isinstance(parts, int) or parts < 1:
        raise QueueError("عدد الأجزاء يجب أن يكون 1 أو أكثر (وصل: %s)"
                         % parts)
    os.makedirs(os.path.dirname(os.path.abspath(queue_path)),
                exist_ok=True)
    with _QUEUE_THREAD_LOCK:
        lock_path = queue_path + ".lock"
        with open(lock_path, "a+", encoding="utf-8") as lock_f:
            fcntl.flock(lock_f, fcntl.LOCK_EX)
            try:
                return _add_story_locked(queue_path, title, text,
                                         parts, note, stories_dir,
                                         story_index, embed_fn)
            finally:
                fcntl.flock(lock_f, fcntl.LOCK_UN)


def _add_story_locked(queue_path, title, text, parts, note,
                      stories_dir, story_index=None, embed_fn=None):
    """جسم الإضافة — يُستدعى والقفل ممسوك."""
    if not os.path.isfile(queue_path):
        content = "# طابور قصص\n\n## في الانتظار\n\n"
    else:
        with open(queue_path, encoding="utf-8") as f:
            content = f.read()
    entries = parse_waiting_entries(content)
    for e in entries:
        if _norm_title(e["title"]) == title:
            raise QueueError("القصة موجودة أصلًا في الطابور (رقم %d): %s"
                             % (e["number"], title))
    # خطاف شبه التكرار (قبل أي كتابة): شبه مكرر فوق العتبة
    # يرفض هنا فلا يُكتب نص ولا سطر — انظر _check_similar_story.
    # الفهرس يُحلّ مرة واحدة ويُعاد استخدامه للفهرسة بعد الكتابة
    # (عميل Qdrant محلي واحد لنفس المسار).
    index = _resolve_story_index(story_index, embed_fn)
    similarity, index_note = _check_similar_story(title, text, index)
    if similarity and similarity.get("best_score") is not None:
        from lib import story_index as story_index_lib
        if similarity["best_score"] >= \
                story_index_lib.SIMILARITY_THRESHOLD:
            raise QueueError(
                "قصة شبه مكررة (تشابه %.2f) مع القصة الموجودة "
                "«%s» — راجعها قبل الإضافة"
                % (similarity["best_score"],
                   similarity.get("best_title") or "؟"))
    number = max((e["number"] for e in entries), default=0) + 1
    # حفظ نص القصة الكامل بجانب studio (لا داخل ملف الطابور).
    text_file = None
    if stories_dir:
        os.makedirs(stories_dir, exist_ok=True)
        name = "%d-%s.txt" % (number, _slug(title))
        text_file = os.path.join(stories_dir, name)
        with open(text_file, "w", encoding="utf-8") as f:
            f.write(text.strip() + "\n")
        # إصلاح اختبار اختراق 2026-11-22 (L7): نص القصة حساس —
        # 600 صراحةً بدل الاعتماد على umask.
        os.chmod(text_file, 0o600)
    if parts == 1:
        parts_note = "منشور واحد"
    else:
        parts_note = "يحتاج %d أجزاء" % parts
    if note:
        # إصلاح اختبار اختراق 2026-11-22 (M2): سطر جديد في
        # الملاحظة كان يحقن سطر انتظار وهميًا ويختطف الترقيم —
        # تُطوى كل المسافات البيضاء (سطور/تبويبات) إلى مسافة واحدة
        # فيبقى الإدخال سطرًا واحدًا دائمًا.
        note = re.sub(r"\s+", " ", note.strip())
        parts_note = "%s — %s" % (parts_note, note)
    if text_file:
        parts_note += " (النص: queue/%s)" % os.path.basename(text_file)
    new_line = "%d. **%s** — %s" % (number, title, parts_note)
    lines = content.splitlines()
    if entries:
        insert_at = entries[-1]["line"] + 1
    else:
        # لا انتظار بعد — ألحق في نهاية قسم الانتظار إن وُجد،
        # وإلا في نهاية الملف.
        insert_at = len(lines)
        for i, line in enumerate(lines):
            if line.startswith("## ") and any(
                    m in line for m in QUEUE_WAITING_MARKERS):
                insert_at = i + 1
                break
    lines.insert(insert_at, new_line)
    _write_atomic(queue_path, "\n".join(lines) + "\n")
    result = {"number": number, "title": title,
              "text_file": text_file}
    if similarity is not None:
        result["similarity"] = similarity
    if index_note:
        result["index_note"] = index_note
    # فهرسة القصة المضافة (best-effort بعد نجاح الكتابة):
    # فشل الفهرسة لا يتراجع عن إضافة ناجحة — سطر ملاحظة فقط.
    if index is not None and getattr(index, "available", False):
        try:
            if index.index_story(title, text) is None \
                    and not index_note:
                result["index_note"] = (
                    "تعذّرت فهرسة القصة الجديدة — أُضيفت دون فهرسة")
        except Exception:
            if not index_note:
                result["index_note"] = (
                    "تعذّرت فهرسة القصة الجديدة — أُضيفت دون فهرسة")
    return result


def _write_atomic(path, text):
    """اكتب نصًا في ملف ذريًا: ملف مؤقت بنفس المجلد ثم
    os.replace — فلا يبقى الملف نصف مكتوب أبدًا."""
    dir_name = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(dir_name, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dir_name, prefix=".queue-",
                               suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        # إصلاح اختبار اختراق 2026-11-22 (L7): ملف الطابور
        # حساس — 600 صراحةً بدل الاعتماد على umask.
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        try:
            protect_lib.safe_delete(tmp)
        except (OSError, protect_lib.ProtectDeniedError):
            pass
        raise


# ============================================================
# طابور توليدات Veo/Flow — جولة أنماط ديسمبر 2026
# (flow-agent §9.4.5 + google-flow-mcp §9.3.4)
#
# نمط «طلب واحد قيد التنفيذ + التالي عند اكتماله» بحد تزامن
# قابل للتعديل (MAX_CONCURRENT_GENERATIONS = 1 افتراضيًا) —
# يمنع صرفًا متزامنًا يفاجئ الميزانية. الطابور هنا فوق مخزن
# التوليد الموحّد (lib/job_registry: حالة queued) لا ملف
# طابور القصص أعلاه — فلا يمسّ صيغة أسطر الانتظار إطلاقًا.
# ============================================================

# حد التزامن الافتراضي لتوليدات الفيديو/الصور المدفوعة.
MAX_CONCURRENT_GENERATIONS = 1


def generation_queue(runs_dir):
    """طلبات التوليد المعلّقة (queued) — الأقدم أولًا (FIFO).

    يرجع قائمة سجلات التوليد من المخزن الموحّد.
    """
    from lib import job_registry as _jr
    queued = _jr.list_generations(runs_dir, status="queued")
    queued.reverse()
    return queued


def generation_queue_status(runs_dir):
    """حالة طابور التوليد: {queued, running, max_concurrent}."""
    from lib import job_registry as _jr
    queued = _jr.list_generations(runs_dir, status="queued")
    running = _jr.list_generations(runs_dir, status="running")
    return {"queued": len(queued),
            "running": len(running),
            "max_concurrent": MAX_CONCURRENT_GENERATIONS}


def claim_next_generation(runs_dir):
    """ادّعِ أقدم طلب معلّق وحوّله إلى running — أو None.

    يرجع None إن كان هناك طلب قيد التنفيذ فعلًا (حد التزامن
    1) أو إن كان الطابور فارغًا. الانتقال ذرّي عبر
    job_registry.update_generation.
    """
    from lib import job_registry as _jr
    status = generation_queue_status(runs_dir)
    if status["running"] >= MAX_CONCURRENT_GENERATIONS:
        return None
    queued = generation_queue(runs_dir)
    if not queued:
        return None
    job_id = queued[0].get("job_id")
    return _jr.update_generation(runs_dir, job_id,
                                 status="running")


def enqueue_generation(runs_dir, job_id):
    """أعد طلب توليد إلى حالة queued (إعادة جدولة).

    يرفع QueueError إن غابت المهمة أو كانت قيد التنفيذ
    فعلًا (لا تُزاحم طلبًا جاريًا). يرجع السجل المحدَّث.
    """
    from lib import job_registry as _jr
    record = _jr.get_generation(runs_dir, job_id)
    if record is None:
        raise QueueError("لا توجد مهمة توليد بهذا المعرّف: %s"
                         % job_id)
    if record.get("status") == "running":
        raise QueueError("المهمة قيد التنفيذ فعلًا: %s" % job_id)
    return _jr.update_generation(runs_dir, job_id,
                                 status="queued")
