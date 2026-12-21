#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
r"""فرز التعليقات — جولة Ibrahim (v0.1.67، المرحلة 4).

يجلب التعليقات الجديدة من المنصتين المتاحتين للقراءة، ويزيل
تكرارها، ويصنّفها بالمصنّف القائم ``lib.inbox_triage``، ويكتب
ملف مراجعة صباحي واحدًا (أهم 10 تعليقات مع مسودة رد لكل منها +
قائمة سبام منفصلة).

قواعد حوكمة ثابتة (AgntX #5 — مراجعة بشرية محمية):
- بلا رد تلقائي وبلا حذف تلقائي أبدًا — الرد والحذف بضغطة بشرية
  دائمًا. هذه الوحدة **قراءة وتصنيف فقط**: لا تستورد أي دالة
  إرسال أو حذف ولا تستدعي أي أداة كتابة في أي منصة.
- TikTok خارج نطاق الجلب: بلا مسار قراءة متحقق له (تقرير البوابة
  §3) — فلا يجلب منه شيئًا، ويُوثَّق ذلك هنا لا أن يُدَّعى.
- يوتيوب: الجلب عبر عميل ``youtube-mcp-server`` القائم
  (``~/workspace/custom-connectors/custom.youtube-mcp/bin/client.py``)
  بأداة القراءة ``youtube_list_comments``. ملاحظة موثقة: قائمة
  الأدوات المسموحة في ذلك العميل لا تشمل أداة قراءة التعليقات
  بعد (تحقق حي 29 نوفمبر: الخادم يعرّفها ضمن أدواته الـ43،
  لكن العميل يرفضها) — فإن رفضها العميل يرجع الجالب خطأً عربيًا
  صريحًا يسمّي الإضافة المطلوبة في قائمة العميل، ولا يخترع
  تعليقات. إضافة الأداة إلى قائمة العميل عمل خارج هذه الوحدة
  (ملف الموصّل لا وحدة الاستوديو).
- فيسبوك: الجلب عبر ``facebook-cli`` القائم بأمر
  ``post comments read`` (تقرير البوابة §3: متاح حيًا).

الجالبان يقبلان دالة تشغيل قابلة للحقن (نفس نمط ``lib.analyze``)
فيعملان في الاختبارات ببيانات وهمية بلا شبكة أبدًا.

الفئات الأربع (من تقرير المسح — فكرة 2):
``سؤال يستحق ردًا``، ``مدح``، ``سبام/رابط مشبوه``،
``رسالة تجارية/راعٍ محتمل``. التصنيف يعيد استخدام
``inbox_triage.triage()`` (قراءة فقط) ثم يطبّق قاعدة تحويل
حتمية من نوع المصنّف وقراره إلى هذه الفئات الأربع.

قائمة المشاهدات: ``runs/comment-triage-seen.json`` (نفس نمط
قوائم المشاهدات في المسوحات) — التشغيل الثاني على نفس البيانات
يجد صفرًا جديدًا.
"""
import json
import os
import re
import subprocess
import tempfile
from datetime import date

from lib import inbox_triage

# الفئات الأربع من تقرير المسح (فكرة 2).
CATEGORY_QUESTION = "سؤال يستحق ردًا"
CATEGORY_PRAISE = "مدح"
CATEGORY_SPAM = "سبام/رابط مشبوه"
CATEGORY_COMMERCIAL = "رسالة تجارية/راعٍ محتمل"
CATEGORIES = (CATEGORY_QUESTION, CATEGORY_PRAISE, CATEGORY_SPAM,
              CATEGORY_COMMERCIAL)

# ترتيب الأولوية في ملف المراجعة: السؤال أولًا، ثم التجاري، ثم المدح.
_CATEGORY_RANK = {CATEGORY_QUESTION: 0, CATEGORY_COMMERCIAL: 1,
                  CATEGORY_PRAISE: 2, CATEGORY_SPAM: 3}

TOP_N = 10
SEEN_FILENAME = "comment-triage-seen.json"
REVIEW_FILENAME_TEMPLATE = "comment-triage-%s.md"

FB_BIN_CANDIDATES = ("facebook-cli", "/opt/hatch/bin/facebook-cli")
YT_CLIENT_CANDIDATES = (
    os.path.expanduser(
        "~/workspace/custom-connectors/custom.youtube-mcp/bin/client.py"),
)
YT_LIST_COMMENTS_TOOL = "youtube_list_comments"

_COMMERCIAL_RE = re.compile(
    r"رعاي|إعلان مدفوع|اعلان مدفوع|تعاون تجاري|سبونسر|sponsor|"
    r"إعلان ممول|اعلان ممول|شراكة تجارية",
    re.IGNORECASE)


class CommentTriageError(Exception):
    """خطأ في فرز التعليقات (رسالته عربية)."""


def _studio_root():
    """جذر شجرة الاستوديو (مجلد ``lib`` أبوه)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _default_run(cmd, **kwargs):
    """دالة التشغيل الافتراضية (subprocess) — تُحقن في الاختبارات."""
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                          timeout=120, **kwargs)


# ---------------------------------------------------------------- جلب فيسبوك

def _normalize_facebook_comment(entry, post_id):
    """وحّد تعليق فيسبوك خام إلى قاموس التعليق الموحّد."""
    comment_id = str(entry.get("id") or "")
    return {
        "id": "facebook:%s" % comment_id,
        "platform": "facebook",
        "post_id": post_id,
        "text": entry.get("text") or "",
        "sender": entry.get("author_name"),
        "created_time": entry.get("created_time"),
        "url": entry.get("comment_url") or "",
        "reply_count": entry.get("reply_count") or 0,
    }


def fetch_facebook_comments(post_ids, facebook_bin=None, run=None,
                           limit=20):
    """اجلب تعليقات منشورات فيسبوك عبر ``facebook-cli`` (قراءة فقط).

    ``post_ids`` قائمة معرّفات منشورات. ``run`` دالة تشغيل قابلة
    للحقن تعيد كائنًا فيه ``returncode`` و``stdout`` و``stderr``
    (افتراضيًا subprocess). يرجع ``(comments, errors)``: قائمة
    التعليقات الموحّدة، وقائمة أخطاء عربية (واحد لكل منشور فشل).
    """
    runner = run or _default_run
    binary = facebook_bin
    if binary is None:
        binary = next((b for b in FB_BIN_CANDIDATES
                       if os.path.exists(b) or b == "facebook-cli"),
                      "facebook-cli")
    comments = []
    errors = []
    for post_id in post_ids:
        try:
            proc = runner([binary, "post", "comments", "read",
                           "--post-id", str(post_id),
                           "--limit", str(limit)])
        except FileNotFoundError:
            errors.append("facebook-cli غير متاح — لا يمكن قراءة "
                          "تعليقات المنشور %s" % post_id)
            continue
        except subprocess.TimeoutExpired:
            errors.append("انتهت مهلة قراءة تعليقات المنشور %s "
                          "على فيسبوك" % post_id)
            continue
        if proc.returncode != 0:
            errors.append("فشل قراءة تعليقات المنشور %s على فيسبوك "
                          "(رمز الخروج %d): %s"
                          % (post_id, proc.returncode,
                             (proc.stderr or proc.stdout or "")[-300:]))
            continue
        try:
            data = json.loads(proc.stdout or "")
        except ValueError:
            errors.append("مخرجات facebook-cli ليست JSON صالحًا "
                          "للمنشور %s" % post_id)
            continue
        for entry in data.get("data") or []:
            if isinstance(entry, dict) and entry.get("id"):
                comments.append(_normalize_facebook_comment(entry,
                                                            post_id))
    return comments, errors


# ---------------------------------------------------------------- جلب يوتيوب

def _normalize_youtube_comment(entry, video_id):
    """وحّد تعليق يوتيوب خام إلى قاموس التعليق الموحّد.

    يقبل عدة أشكال لحقول الخادم (قائمة مسطحة أو ``snippet`` متداخل)
    — لأن شكل الاستجابة الدقيق يأتي من الخادم لا من هذه الوحدة.
    """
    if not isinstance(entry, dict):
        return None
    snippet = entry.get("snippet") or {}
    if isinstance(snippet, dict) and snippet.get("topLevelComment"):
        top = snippet.get("topLevelComment") or {}
        snippet = top.get("snippet") or snippet
        entry_id = top.get("id") or entry.get("id")
    else:
        entry_id = entry.get("id")
    text = (entry.get("text") or entry.get("textDisplay")
            or snippet.get("textDisplay") or snippet.get("text") or "")
    sender = (entry.get("author") or entry.get("authorDisplayName")
              or snippet.get("authorDisplayName"))
    created = (entry.get("publishedAt") or entry.get("created_time")
               or snippet.get("publishedAt"))
    comment_id = str(entry_id or "")
    if not comment_id and not text:
        return None
    return {
        "id": "youtube:%s" % (comment_id or "بدون-معرف"),
        "platform": "youtube",
        "post_id": video_id,
        "text": text,
        "sender": sender,
        "created_time": created,
        "url": entry.get("url") or snippet.get("url") or "",
        "reply_count": entry.get("reply_count")
                       or snippet.get("totalReplyCount") or 0,
    }


def _extract_youtube_comments(payload):
    """استخرج قائمة التعليقات الخام من استجابة أداة يوتيوب."""
    if isinstance(payload, list):
        return [e for e in payload if isinstance(e, dict)]
    if isinstance(payload, dict):
        for key in ("comments", "items", "threads", "data", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return [e for e in value if isinstance(e, dict)]
    return []


def fetch_youtube_comments(video_ids, client_path=None, run=None,
                          max_results=20):
    """اجلب تعليقات فيديوهات يوتيوب عبر عميل ``youtube-mcp`` (قراءة).

    يستدعي ``client.py call-tool --name youtube_list_comments``
    بملف وسائط JSON مؤقت. ``run`` دالة تشغيل قابلة للحقن (نفس
    عقد جالب فيسبوك). يرجع ``(comments, errors)``.
    """
    runner = run or _default_run
    client = client_path or YT_CLIENT_CANDIDATES[0]
    comments = []
    errors = []
    for video_id in video_ids:
        args = {"video_id": str(video_id),
                "max_results": int(max_results), "order": "time"}
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".json", delete=False,
                    encoding="utf-8") as tmp:
                json.dump(args, tmp, ensure_ascii=False, allow_nan=False)
                tmp_path = tmp.name
            proc = runner([client, "call-tool",
                           "--name", YT_LIST_COMMENTS_TOOL,
                           "--arguments-file", tmp_path])
        except FileNotFoundError:
            errors.append("عميل youtube-mcp غير متاح — لا يمكن قراءة "
                          "تعليقات الفيديو %s" % video_id)
            continue
        except subprocess.TimeoutExpired:
            errors.append("انتهت مهلة قراءة تعليقات الفيديو %s "
                          "على يوتيوب" % video_id)
            continue
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)
        if proc.returncode != 0:
            stderr = proc.stderr or proc.stdout or ""
            if "not in ALLOWED_TOOLS" in stderr:
                errors.append(
                    "أداة youtube_list_comments غير مسموح بها في عميل "
                    "youtube-mcp بعد — أضفها إلى ALLOWED_TOOLS في "
                    "bin/client.py ثم أعد التشغيل (تعليقات الفيديو %s "
                    "لم تُجلب)" % video_id)
            else:
                errors.append("فشل قراءة تعليقات الفيديو %s على يوتيوب "
                              "(رمز الخروج %d): %s"
                              % (video_id, proc.returncode,
                                 stderr[-300:]))
            continue
        try:
            envelope = json.loads(proc.stdout or "")
        except ValueError:
            errors.append("مخرجات عميل youtube-mcp ليست JSON صالحًا "
                          "للفيديو %s" % video_id)
            continue
        if envelope.get("isError"):
            errors.append("أداة youtube_list_comments أعادت خطأً "
                          "للفيديو %s" % video_id)
            continue
        payload = None
        for part in envelope.get("content") or []:
            text = (part or {}).get("text")
            if text:
                try:
                    payload = json.loads(text)
                except ValueError:
                    payload = None
                break
        if payload is None:
            errors.append("استجابة youtube_list_comments بلا نص JSON "
                          "للفيديو %s" % video_id)
            continue
        for entry in _extract_youtube_comments(payload):
            normalized = _normalize_youtube_comment(entry, video_id)
            if normalized is not None:
                comments.append(normalized)
    return comments, errors


# ---------------------------------------------------------------- إزالة التكرار

def load_seen(path):
    """اقرأ قائمة المشاهدات JSON؛ ارجع مجموعة معرّفات (فارغة إن غابت)."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return set()
    if isinstance(data, dict):
        ids = data.get("seen_ids") or []
    elif isinstance(data, list):
        ids = data
    else:
        ids = []
    return {str(item) for item in ids}


def save_seen(path, seen_ids):
    """اكتب قائمة المشاهدات JSON (معرّفات مرتبة — حتمية)."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"seen_ids": sorted(str(i) for i in seen_ids)},
                  handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def filter_new(comments, seen_ids):
    """قسّم التعليقات إلى (جديدة، قائمة مشاهدات محدَّثة).

    التشغيل الثاني على نفس البيانات يجد صفرًا جديدًا.
    """
    seen = set(seen_ids)
    new = [c for c in comments if c.get("id") not in seen]
    updated = seen | {c.get("id") for c in comments if c.get("id")}
    return new, updated


# ---------------------------------------------------------------- التصنيف

def _categorize(result, comment):
    """حوّل نتيجة ``inbox_triage`` إلى إحدى الفئات الأربع.

    قاعدة حتمية موثقة:
    - نوع المصنّف ``سبام``، أو رابط في نص تعليق مصنّف سبامًا →
      سبام/رابط مشبوه.
    - مبلغ مذكور، أو عبارات رعاية/تعاون تجاري في النص →
      رسالة تجارية/راعٍ محتمل.
    - نوع المصنّف ``مدح`` → مدح.
    - نوع ``سؤال`` أو قرار ``يحتاج ردًا``/``مهم`` →
      سؤال يستحق ردًا.
    - ما عداه (مؤجل أو غير مصنّف) → سؤال يستحق ردًا، لأن الأصل
      في المراجعة الصباحية ألا يسقط تعليق بلا نظر بشري.
    """
    reading = (result or {}).get("reading") or {}
    kind = reading.get("kind")
    decision = (result or {}).get("decision")
    text = comment.get("text") or ""
    if kind == "سبام":
        return CATEGORY_SPAM
    if reading.get("amount") is not None or _COMMERCIAL_RE.search(text):
        return CATEGORY_COMMERCIAL
    if kind == "مدح":
        return CATEGORY_PRAISE
    if kind == "سؤال" or decision in ("يحتاج ردًا", "مهم"):
        return CATEGORY_QUESTION
    if decision == "تخطٍّ":
        return CATEGORY_PRAISE if kind == "مدح" else CATEGORY_QUESTION
    return CATEGORY_QUESTION


def classify_comments(comments, client=None, triage_fn=None):
    """صنّف التعليقات بالمصنّف القائم ``inbox_triage.triage``.

    ``triage_fn`` قابلة للحقن في الاختبارات (افتراضيًا
    ``inbox_triage.triage``). ترجع قائمة قواميس فيها التعليق
    الأصلي + ``category`` + ``status`` + ``reason``.
    """
    triage = triage_fn or inbox_triage.triage
    items = [{"id": c.get("id"), "text": c.get("text") or "",
              "sender": c.get("sender")} for c in comments]
    results = triage(items, client=client)
    classified = []
    for comment, result in zip(comments, results):
        result = result or {}
        status = result.get("status") or "deferred"
        category = _categorize(result, comment)
        classified.append({
            "comment": comment,
            "category": category,
            "status": status,
            "reason": result.get("reason") or "",
            "reading": result.get("reading"),
        })
    return classified


# ---------------------------------------------------------------- مسودات الردود

def draft_reply(classified):
    """مسودة رد مقترحة لتعليق مصنّف — قالب عربي عام بلا حقائق مخترعة.

    المسودة لا تعد بأي شيء (لا موعد ولا رابط ولا سعر) — الحقائق
    يملؤها المراجع البشري قبل الإرسال. السبام بلا مسودة رد.
    """
    comment = classified["comment"]
    sender = comment.get("sender") or "صديق الصفحة"
    category = classified["category"]
    if category == CATEGORY_SPAM:
        return ""
    if category == CATEGORY_QUESTION:
        return ("أهلًا %s، شكرًا لسؤالك! سأرد عليك بالتفصيل في أقرب "
                "وقت — وإن كان سؤالك عن قصة معينة فأخبرني باسمها."
                % sender)
    if category == CATEGORY_COMMERCIAL:
        return ("أهلًا %s، شكرًا لتواصلك! أخبرنا بتفاصيل التعاون "
                "المقترح (نوعه والمدة والمقابل) وسنرد عليك بعد "
                "مراجعتها." % sender)
    return ("أهلًا %s، شكرًا لكلماتك الطيبة! يسعدنا أن القصة "
            "أعجبتك — تابعنا فالقادم أجمل." % sender)


# ---------------------------------------------------------------- ملف المراجعة

def _rank_key(classified):
    """مفتاح ترتيب الأولوية: الفئة أولًا، ثم الأحدث أولًا."""
    comment = classified["comment"]
    created = comment.get("created_time")
    try:
        created_value = int(created)
    except (TypeError, ValueError):
        created_value = 0
    return (_CATEGORY_RANK.get(classified["category"], 9),
            -created_value)


def build_review(classified, review_date=None):
    """ابنِ نص ملف المراجعة الصباحي (Markdown).

    أهم 10 تعليقات (غير السبام) مع مسودة رد لكل منها، ثم قائمة
    السبام منفصلة للحذف اليدوي، ثم المؤجلة للفحص التالي إن وجدت.
    """
    today = review_date or date.today().isoformat()
    spam = [c for c in classified
            if c["category"] == CATEGORY_SPAM]
    deferred = [c for c in classified if c["status"] == "deferred"]
    actionable = [c for c in classified
                  if c["category"] != CATEGORY_SPAM
                  and c["status"] != "deferred"]
    actionable.sort(key=_rank_key)
    top = actionable[:TOP_N]
    lines = []
    lines.append("# مراجعة تعليقات الصباح — %s" % today)
    lines.append("")
    lines.append("هذا الملف للمراجعة البشرية فقط — لا رد تلقائي "
                 "ولا حذف تلقائي. الرد والحذف بضغطة بشرية دائمًا.")
    lines.append("")
    lines.append("## أهم %d تعليقات" % len(top))
    lines.append("")
    if not top:
        lines.append("لا تعليقات جديدة تحتاج ردًا اليوم.")
        lines.append("")
    for index, item in enumerate(top, start=1):
        comment = item["comment"]
        sender = comment.get("sender") or "بلا اسم"
        lines.append("### %d. %s (%s — %s)"
                     % (index, sender, comment.get("platform") or "",
                        item["category"]))
        if comment.get("url"):
            lines.append("الرابط: %s" % comment["url"])
        lines.append("")
        lines.append("> %s" % (comment.get("text") or ""))
        lines.append("")
        lines.append("**مسودة الرد المقترحة:**")
        lines.append("")
        lines.append(draft_reply(item))
        lines.append("")
    lines.append("## سبام — للحذف اليدوي")
    lines.append("")
    if not spam:
        lines.append("لا سبام جديد اليوم.")
        lines.append("")
    for item in spam:
        comment = item["comment"]
        sender = comment.get("sender") or "بلا اسم"
        lines.append("- %s (%s): %s"
                     % (sender, comment.get("platform") or "",
                        comment.get("text") or ""))
        if comment.get("url"):
            lines.append("  الرابط: %s" % comment["url"])
    lines.append("")
    if deferred:
        lines.append("## مؤجلة للفحص التالي")
        lines.append("")
        for item in deferred:
            comment = item["comment"]
            lines.append("- %s: %s"
                         % (comment.get("id") or "",
                            item.get("reason") or "تعذّر الفرز"))
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- التشغيل الكامل

def run_triage(post_ids=None, video_ids=None, runs_dir=None,
               review_date=None, client=None, triage_fn=None,
               facebook_run=None, youtube_run=None):
    """شغّل دورة فرز كاملة: جلب → إزالة تكرار → تصنيف → ملف مراجعة.

    ``post_ids`` منشورات فيسبوك، و``video_ids`` فيديوهات يوتيوب
    (يمرّرهما المستدعي — الأمر في T9 — من آخر المنشورات).
    يكتب قائمة المشاهدات وملف المراجعة في ``runs_dir``
    (افتراضيًا ``runs/`` تحت جذر الاستوديو) ويرجع ملخصًا.
    يرفع ``CommentTriageError`` إن لم تُمرَّر أي أهداف.
    """
    post_ids = list(post_ids or [])
    video_ids = list(video_ids or [])
    if not post_ids and not video_ids:
        raise CommentTriageError(
            "لا توجد منشورات أو فيديوهات لفحص تعليقاتها — "
            "مرّر post_ids أو video_ids")
    runs = runs_dir or os.path.join(_studio_root(), "runs")
    os.makedirs(runs, exist_ok=True)
    seen_path = os.path.join(runs, SEEN_FILENAME)
    seen = load_seen(seen_path)

    comments = []
    errors = []
    if post_ids:
        fb_comments, fb_errors = fetch_facebook_comments(
            post_ids, run=facebook_run)
        comments.extend(fb_comments)
        errors.extend(fb_errors)
    if video_ids:
        yt_comments, yt_errors = fetch_youtube_comments(
            video_ids, run=youtube_run)
        comments.extend(yt_comments)
        errors.extend(yt_errors)

    new, updated = filter_new(comments, seen)
    # حفظ «شوهد» بعد نجاح التصنيف وكتابة المراجعة (تدقيق
    # 2026-12-20): الحفظ قبلهما كان يفقد التعليق نهائيًا
    # عند أي فشل تصنيف.
    classified = classify_comments(new, client=client,
                                   triage_fn=triage_fn)
    review_text = build_review(classified, review_date=review_date)
    review_path = os.path.join(
        runs, REVIEW_FILENAME_TEMPLATE % (review_date
                                          or date.today().isoformat()))
    with open(review_path, "w", encoding="utf-8") as handle:
        handle.write(review_text)
    save_seen(seen_path, updated)

    by_category = {name: 0 for name in CATEGORIES}
    for item in classified:
        by_category[item["category"]] += 1
    return {
        "fetched": len(comments),
        "new": len(new),
        "classified": len(classified),
        "by_category": by_category,
        "spam": by_category[CATEGORY_SPAM],
        "errors": errors,
        "seen_path": seen_path,
        "review_path": review_path,
    }
