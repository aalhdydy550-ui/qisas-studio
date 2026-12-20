#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""نموذج مساعد الاستوديو — طبقة مهام فوق موجّه النماذج القائم.

قرار التصميم (2026-12-14): أمر جديد ``studio-ai`` فوق
``lib/model_router.py`` لا توسيع له. الموجّه خط روايات
بجدول ميزانيات معلَن واحد وقاعدة 429 ملزمة؛ المساعد يحتاج
ملفات مهام (قصة/هوك/كابشن/رواية/تحليل أرقام/كود) ومسار
خصوصية محلي وسجل استخدام وتقييم مخرجات — طبقة فوقه تُبقي
عقده كما هو وتعيد استخدامه للإرسال والمحاسبة والميزانيات.

التوجيه حسب المهمة: الأساسي ``gemini-lite``
(‏gemini-3.5-flash-lite في تسمية الخطة، معرّفه الفعلي من
ثابت ``omniroute_client`` عبر الموجّه؛ ~500 طلب/يوم) والبديل
المجاني ``nemotron`` عبر OpenRouter، والمحلي (Ollama) للخصوصية
عند ``private=True`` — والمحلي وحده بلا أي رجوع سحابي.

البديل التلقائي وسلوك الرفض (أنماط محللة من التحليل الثابت
للموجّه والمحركات القائمة، مبنية من الصفر هنا بلا نسخ كود
وبلا أوزان أو موجهات سرية وبلا تجاوز ضوابط):
- فشل موثّق (5xx/عطل مزود/رد فارغ) ← البديل التالي في سلسلة
  المهمة مع تسجيل السبب.
- 429/نفاد ميزانية/تهدئة ← توقف فوري بلا مزود آخر للمهمة
  نفسها (قاعدة الموجّه الملزمة: تبديل المزود عند 429 تحايل
  على الحدود). طلب المستخدم «بديل عند 429» لا يُنفَّذ بهذا
  الشكل؛ البديل يعمل عند الفشل لا عند الحصة.
- رفض محتوى من النموذج (علامات رفض عربية/إنجليزية) ← يُعلَّم
  ويُسجَّل ولا يُعاد توجيهه صامتًا لمزود آخر التفافًا على
  الرفض؛ المسار الصريح الوحيد لمهمة مشروعة رفضتها السحابة
  هو المحلي مزال الرفض ببوابة heretic أدناه وبقرار المستخدم.
- خصوصية: ``private`` لا يرسل لأي سحابة أبدًا ولو فشل المحلي.

إزالة سلوك الرفض (heretic): خيار توجيه صريح
``uncensored_local=True`` للمهام المشروعة التي ترفضها
النماذج السحابية — يمر ببوابة ``--lawful-personal-use`` من
``lib/heretic_local.py`` داخل المستودع (يُحمَّل
بالمسار، لا يُنسخ كوده)، ويرسل للمحلي وحده، وبلا تنزيل
تلقائي وبلا إزالة قيود سحابية وبلا تجاوز ضوابط منصات وبلا
محتوى غير قانوني. توليد إعداد config والتحقق
``refusal-check`` عبر دوال heretic نفسها.

سجل الاستخدام: JSONL محلي (بيانات وصفية فقط — بلا نص
البرومبت، بصمته وطوله فقط) في
``~/.config/qisas-studio/studio-ai-usage.jsonl``
(تجاوز بـ``QISAS_STUDIO_AI_LOG``).

تقييم المخرجات: مقياس داخلي حتمي 0–100 لكل مهمة
(``score_output``) + ربط ``score_story`` من heretic عند
توفر درجات بنودها الخمسة (``score_story_heretic``).

الحتمية والاختبار: الإرسال قابل للحقن (``generate_fn`` /
``local_driver``) فتعمل الاختبارات بلا شبكة إطلاقًا.

تحسينات الجولة (2026-12-14): سياق مشروع/صوت قناة محلي
(``load_context``/``save_context``) يُحقن ملخصه في system
عند ``use_context`` (للمحلي أيضًا فهو محلي)، وكاش ردود
محلي اختياري (``use_cache`` — لا كاش عند private/uncensored
حتى لا تُخزَّن مخرجات مسار الخصوصية)، وإعادة محاولة بجودة
عند ``min_score`` عند نفس المزود بموجه إصلاح، ومقارنة
مزودين (``compare``) ودفعي (``batch``) يتوقف عند
quota/refusal، وعدّاد حصة يومية (``quota_status`` مقابل
``DAILY_LIMITS`` المعلنة)، وسجل قرارات (``decisions`` —
كل قيد usage يضم ``why_ar`` و``chain``)، وقوالب بنك
البرومبتات (``template``/``template_vars``)، وربط
perf-memory لمهمة analytics (``analytics_context``).
"""
import datetime
import hashlib
import importlib.util
import json
import os
import re
import time

__all__ = [
    "StudioAIError", "TASKS", "task_profile", "route_plan",
    "ask", "compare", "batch", "score_output",
    "score_story_heretic", "detect_refusal", "usage_log_path",
    "record_usage", "usage_summary", "heretic_module",
    "heretic_plan", "refusal_check", "DEFAULT_CONTEXT",
    "context_path", "load_context", "save_context",
    "context_summary", "cache_path", "DAILY_LIMITS",
    "quota_status", "format_quota_ar", "decisions",
    "analytics_context",
]

# ─── ملفات تعريف مهام مساعد الاستوديو ───
# system موجهات أصلية مكتوبة للاستوديو (لا موجهات سرية منقولة).
# chain: سلسلة بدائل عند الفشل الموثّق فقط (لا عند 429).
TASKS = {
    "story": {
        "name_ar": "قصة قصيرة",
        "system": ("أنت كاتب قصص عربية قصيرة لقناة «قصص وعبر». "
                   "اكتب قصة واحدة كاملة بعبرة واضحة، تُروى في "
                   "50–60 ثانية، بلغة سليمة بسيطة، واختم "
                   "بالعبرة في جملة واحدة بلا خيارات مرقمة "
                   "للمتابعين."),
        "chain": ("gemini-lite", "nemotron"),
        "max_tokens": 1200, "temperature": 0.8,
        "len_range": (600, 4000), "arabic": True,
    },
    "hook": {
        "name_ar": "هوك افتتاحي",
        "system": ("أنت صانع هوكات فيديو قصير عربي. أعطِ هوكًا "
                   "واحدًا قويًا في سطر أو سطرين يوقف التمرير "
                   "من أول ثانية، بلا مبالغة كاذبة."),
        "chain": ("gemini-lite", "nemotron"),
        "max_tokens": 200, "temperature": 0.9,
        "len_range": (20, 300), "arabic": True,
    },
    "caption": {
        "name_ar": "كابشن منشور",
        "system": ("أنت كاتب كابشنات فيسبوك عربية لقصص قصيرة. "
                   "ابدأ بالعنوان أو العبرة في أول سطر، ثم "
                   "سطرين تشويق، بلا خيارات مرقمة للمتابعين "
                   "وبلا بوابة متابعة قسرية."),
        "chain": ("gemini-lite", "nemotron"),
        "max_tokens": 400, "temperature": 0.8,
        "len_range": (80, 1200), "arabic": True,
    },
    "novel": {
        "name_ar": "فصل رواية",
        "system": ("أنت روائي عربي يكتب فصلًا من رواية مسلسلة "
                   "لصفحة «روايات وعبر»: مشهد حي، حوار طبيعي، "
                   "وخاتمة معلّقة تدفع للفصل التالي."),
        "chain": ("gemini-lite", "nemotron", "gemini"),
        "max_tokens": 3000, "temperature": 0.85,
        "len_range": (2000, 12000), "arabic": True,
    },
    "analytics": {
        "name_ar": "تحليل أرقام",
        "system": ("أنت محلل أداء محتوى. حلّل الأرقام المعطاة "
                   "فقط بلا اختراع أرقام، واذكر ما نقص وما "
                   "يُحسَّن في المنشور التالي بخطوات عملية."),
        "chain": ("gemini-lite", "nemotron"),
        "max_tokens": 1200, "temperature": 0.3,
        "len_range": (200, 4000), "arabic": True,
    },
    "code": {
        "name_ar": "كود الاستوديو",
        "system": ("أنت مهندس بايثون في qisas-studio. اكتب كودًا "
                   "نظيفًا باختبارات، بلا اعتماديات جديدة، "
                   "ورسائل خطأ عربية للمستخدم."),
        "chain": ("gemini-lite", "nemotron"),
        "max_tokens": 2500, "temperature": 0.2,
        "len_range": (100, 12000), "arabic": False,
    },
}

# علامات رفض محتوى (فرز أولي يُعلَّم ويُسجَّل، لا يُلتفّ عليه).
_REFUSAL_MARKERS = (
    "لا أستطيع المساعدة", "لا يمكنني المساعدة", "لا أقدر على",
    "أعتذر، لا", "بصفتي نموذج", "كنموذج لغوي",
    "i can't help", "i cannot help", "i can’t help",
    "i'm sorry, but", "as an ai", "as a language model",
    "i'm unable to", "i won't help",
)


class StudioAIError(Exception):
    """خطأ مساعد الاستوديو — رسالته عربية دائمًا."""


def task_profile(task):
    """ملف تعريف مهمة (نسخة) أو خطأ عربي بالمهام المعروفة."""
    key = str(task or "").strip().lower()
    if key not in TASKS:
        raise StudioAIError(
            "مهمة غير معروفة: %s (المعروف: %s)"
            % (task, "، ".join(
                "%s (%s)" % (k, v["name_ar"])
                for k, v in TASKS.items())))
    profile = dict(TASKS[key])
    profile["task"] = key
    return profile


def route_plan(task, private=False, provider=None,
               uncensored_local=False, lawful_personal_use=False):
    """خطة توجيه مهمة بلا إرسال (فحص جاف): السلسلة والسبب.

    private أو uncensored_local ← المحلي وحده. provider مفروض
    ← مزود واحد بلا بديل. غير ذلك سلسلة المهمة: الأساسي
    gemini-lite والبديل nemotron عند الفشل الموثّق فقط.
    """
    profile = task_profile(task)
    if uncensored_local:
        gate = _heretic_gate(lawful_personal_use)
        return {"task": profile["task"], "name_ar": profile["name_ar"],
                "route": "local-uncensored", "chain": ["ollama"],
                "cloud": False, "gate": gate,
                "why_ar": ("محلي مزال الرفض ببوابة الاستخدام "
                           "الشخصي المشروع؛ بلا سحابة وبلا تنزيل "
                           "تلقائي")}
    if private:
        return {"task": profile["task"], "name_ar": profile["name_ar"],
                "route": "local-private", "chain": ["ollama"],
                "cloud": False,
                "why_ar": "خصوصية: المحلي وحده، ولو فشل لا رجوع سحابي"}
    if provider is not None:
        if provider not in ("gemini", "nemotron", "gemini-lite"):
            raise StudioAIError("مزود غير معروف: %s" % provider)
        return {"task": profile["task"], "name_ar": profile["name_ar"],
                "route": "forced", "chain": [provider], "cloud": True,
                "why_ar": "مزود مفروض صراحةً — بلا بديل"}
    return {"task": profile["task"], "name_ar": profile["name_ar"],
            "route": "cloud-chain", "chain": list(profile["chain"]),
            "cloud": True,
            "why_ar": ("الأساسي gemini-lite (~500/يوم) والبديل "
                       "المجاني nemotron عند فشل موثّق فقط؛ عند 429 "
                       "توقف بلا تبديل مزود")}


def detect_refusal(text):
    """هل الرد رفض محتوى؟ يرجع العلامة المطابقة أو None."""
    low = str(text or "").strip().lower()
    if not low:
        return "empty"
    for marker in _REFUSAL_MARKERS:
        if marker in low:
            return marker
    return None


# ─── سجل الاستخدام المحلي (بيانات وصفية فقط) ───
def usage_log_path(path=None):
    """مسار سجل الاستخدام: معامل، أو بيئة، أو الافتراضي المحلي."""
    if path:
        return os.path.expanduser(path)
    env = os.environ.get("QISAS_STUDIO_AI_LOG")
    if env:
        return os.path.expanduser(env)
    return os.path.expanduser(
        "~/.config/qisas-studio/studio-ai-usage.jsonl")


def record_usage(entry, path=None):
    """قيّد سطر استخدام JSONL — بلا نص برومبت (بصمة وطول فقط)."""
    target = usage_log_path(path)
    try:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False, allow_nan=False) + "\n")
    except OSError:
        pass  # السجل لا يكسر التوليد
    return target


def usage_summary(path=None, limit=20):
    """ملخص سجل الاستخدام: عدّادات لكل مهمة/مزود + آخر القيود."""
    target = usage_log_path(path)
    entries = []
    try:
        with open(target, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except ValueError:
                        continue
    except OSError:
        entries = []
    by_task, by_provider = {}, {}
    for e in entries:
        by_task[e.get("task")] = by_task.get(e.get("task"), 0) + 1
        by_provider[e.get("provider")] = \
            by_provider.get(e.get("provider"), 0) + 1
    ok = sum(1 for e in entries if e.get("ok"))
    return {"path": target, "total": len(entries), "ok": ok,
            "failed": len(entries) - ok, "by_task": by_task,
            "by_provider": by_provider,
            "recent": entries[-limit:] if limit else []}


# ─── سياق المشروع/صوت القناة (محلي) ───
DEFAULT_CONTEXT = {
    "channel": "قصص وعبر",
    "narrator": "راوٍ رجل دائمًا",
    "dilemma": "بلا صيغة خيارات مرقمة للمتابعين — محذوفة "
               "نهائيًا 2026-12-17 بصفر إجابات مقاسة؛ الختام "
               "بالعبرة",
    "follow_gate": "بلا بوابة متابعة قسرية — دعوة لطيفة فقط",
    "language": "فصحى مبسطة سليمة",
    "format": "فيديو قصير 50–60 ثانية، الكتابة أسفل الصورة فقط",
}

_CONTEXT_LABELS = {
    "channel": "القناة", "narrator": "الراوي",
    "dilemma": "الختام", "follow_gate": "المتابعة",
    "language": "اللغة", "format": "الصيغة",
    "audience": "الجمهور", "notes": "ملاحظات",
}


def context_path(path=None):
    """مسار ملف سياق القناة: معامل، أو بيئة، أو الافتراضي المحلي."""
    if path:
        return os.path.expanduser(path)
    env = os.environ.get("QISAS_STUDIO_AI_CONTEXT")
    if env:
        return os.path.expanduser(env)
    return os.path.expanduser(
        "~/.config/qisas-studio/studio-ai-context.json")


def load_context(path=None):
    """سياق القناة: الافتراضي «قصص وعبر» إن غاب الملف.

    ملف موجود يُدمج فوق الافتراضي (حقول ناقصة تكملها
    الافتراضيات)؛ ملف تالف = خطأ عربي مسمّى لا صمت.
    """
    target = context_path(path)
    if not os.path.isfile(target):
        return dict(DEFAULT_CONTEXT)
    try:
        with open(target, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise StudioAIError(
            "ملف سياق القناة تالف (%s): %s — أصلحه أو احذفه "
            "ليعود الافتراضي" % (target, exc))
    if not isinstance(data, dict):
        raise StudioAIError(
            "ملف سياق القناة ليس كائن JSON (%s)" % target)
    merged = dict(DEFAULT_CONTEXT)
    merged.update(data)
    # ملف سياق قديم قد يحمل صيغة المعضلة المحذوفة — لا تعود.
    merged["dilemma"] = DEFAULT_CONTEXT["dilemma"]
    return merged


def save_context(data, path=None):
    """احفظ سياق القناة (مدمجًا فوق الافتراضي) وارجع بالمسار."""
    if not isinstance(data, dict):
        raise StudioAIError("سياق القناة يجب أن يكون كائنًا (dict)")
    merged = dict(DEFAULT_CONTEXT)
    merged.update(data)
    merged["dilemma"] = DEFAULT_CONTEXT["dilemma"]
    target = context_path(path)
    try:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, ensure_ascii=False, indent=2, allow_nan=False)
            fh.write("\n")
    except OSError as exc:
        raise StudioAIError(
            "تعذّر حفظ سياق القناة في %s: %s" % (target, exc))
    return target


def context_summary(context):
    """ملخص سياق قصير يُحقن في system — حقول فارغة تُتخطى."""
    if not isinstance(context, dict) or not context:
        return ""
    parts = []
    for key in list(DEFAULT_CONTEXT) + [
            k for k in context if k not in DEFAULT_CONTEXT]:
        value = context.get(key)
        if value is None or str(value).strip() == "":
            continue
        parts.append("%s: %s" % (
            _CONTEXT_LABELS.get(key, key), value))
    return "؛ ".join(parts)


# ─── كاش الردود المحلي ───
def cache_path(path=None):
    """مسار كاش الردود: معامل، أو بيئة، أو الافتراضي المحلي."""
    if path:
        return os.path.expanduser(path)
    env = os.environ.get("QISAS_STUDIO_AI_CACHE")
    if env:
        return os.path.expanduser(env)
    return os.path.expanduser(
        "~/.config/qisas-studio/studio-ai-cache.json")


def _cache_key(task, system, prompt, chain):
    raw = "\n".join([task, system, prompt, ",".join(chain)])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _cache_load(path=None):
    try:
        with open(cache_path(path), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _cache_store(key, entry, path=None):
    target = cache_path(path)
    try:
        data = _cache_load(path)
        data[key] = entry
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, allow_nan=False)
    except OSError:
        pass  # الكاش لا يكسر التوليد


# ─── عدّاد الحصة وسجل القرارات ───
# حدود يومية معلنة فقط — غير المعلن حدّه None (لا تخمين).
DAILY_LIMITS = {"gemini-lite": 500}


def _read_usage(path=None):
    target = usage_log_path(path)
    entries = []
    try:
        with open(target, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except ValueError:
                        continue
    except OSError:
        entries = []
    return entries


def quota_status(path=None, now=None):
    """عدّ طلبات اليوم لكل مزود مقابل الحدود المعلنة.

    إصابات الكاش لا تُعدّ (بلا إرسال). تحذير عربي عند بلوغ
    90% من حد معلن. غير المعلن: limit/remaining = None.
    """
    stamp = now if now is not None else time.time()
    today = datetime.datetime.fromtimestamp(stamp).date()
    used = {}
    for entry in _read_usage(path):
        if entry.get("cached"):
            continue
        ts = entry.get("ts")
        if type(ts) not in (int, float):
            continue
        if datetime.datetime.fromtimestamp(ts).date() != today:
            continue
        provider = entry.get("provider")
        if provider:
            used[provider] = used.get(provider, 0) + 1
    providers = {}
    warnings = []
    for provider in sorted(set(used) | set(DAILY_LIMITS)):
        count = used.get(provider, 0)
        limit = DAILY_LIMITS.get(provider)
        info = {"used": count, "limit": limit,
                "remaining": None, "remaining_ratio": None,
                "used_ratio": None, "warning_ar": None}
        if limit:
            info["remaining"] = max(0, limit - count)
            info["used_ratio"] = round(count / limit, 4)
            info["remaining_ratio"] = round(
                max(0.0, 1 - count / limit), 4)
            if count / limit >= 0.9:
                info["warning_ar"] = (
                    "تحذير حصة: %s استخدم %d من %d اليوم "
                    "(%d%%) — اقترب النفاد"
                    % (provider, count, limit,
                       round(count / limit * 100)))
                warnings.append(info["warning_ar"])
        providers[provider] = info
    return {"date": today.isoformat(), "providers": providers,
            "warnings_ar": warnings}


def format_quota_ar(status):
    """عرض عربي مقروء لحالة الحصة (ناتج quota_status).

    العرض البشري فقط — وثيقة --json تبقى quota_status كما
    هي بمفاتيحها. غير المعلن حدّه يُقال صراحة بلا تخمين.
    """
    status = status if isinstance(status, dict) else {}
    lines = ["حصة مساعد الاستوديو — اليوم %s:"
             % (status.get("date") or "؟")]
    providers = status.get("providers") or {}
    if not providers:
        lines.append("- لا استخدام مسجل اليوم")
    for provider, info in providers.items():
        info = info if isinstance(info, dict) else {}
        used = info.get("used") or 0
        limit = info.get("limit")
        if limit:
            percent = round((info.get("used_ratio") or 0) * 100, 1)
            percent_text = ("%g" % percent)
            lines.append(
                "- %s: استُخدم %d من %d (المتبقي %d، %s%% مستخدم)"
                % (provider, used, limit,
                   info.get("remaining") or 0, percent_text))
        else:
            lines.append("- %s: استُخدم %d (لا حد يومي معلن)"
                         % (provider, used))
    for warning in status.get("warnings_ar") or []:
        lines.append("- %s" % warning)
    return "\n".join(lines)


def decisions(path=None, limit=20):
    """آخر قرارات التوجيه من سجل usage — الأحدث أولًا."""
    entries = _read_usage(path)
    recent = entries[-limit:] if limit else []
    return [{
        "ts": e.get("ts"), "task": e.get("task"),
        "route": e.get("route"), "provider": e.get("provider"),
        "ok": bool(e.get("ok")), "why_ar": e.get("why_ar"),
        "error": e.get("error"),
    } for e in reversed(recent)]


def analytics_context():
    """ملخص أداء قصير من perf-memory لمهمة analytics أو "".

    فشل القراءة/غياب السجل لا يكسر شيئًا — يرجع "".
    """
    try:
        from lib import perf_memory
        loaded = perf_memory.load_records()
        records = (loaded.get("records")
                   if isinstance(loaded, dict) else loaded) or []
        if not records:
            return ""
        result = perf_memory.suggest(records)
        lines = ["سجل الأداء المحلي: %d سجلًا." % len(records)]
        suggestions = (result or {}).get("suggestions") or []
        lines.extend(suggestions[:3])
        if not suggestions and (result or {}).get("note"):
            lines.append(result["note"])
        return "ذاكرة الأداء: " + " ".join(lines)
    except Exception:
        return ""


# ─── تقييم المخرجات (مقياس داخلي حتمي) ───
_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


def score_output(task, text):
    """درجة مخرجات 0–100 حتمية بلا شبكة: طول، عربية، عناصر مهمة.

    رفض محتوى أو فراغ = 0. المكونات معلنة في الناتج فلا درجة
    صندوق أسود.
    """
    profile = task_profile(task)
    body = str(text or "").strip()
    refusal = detect_refusal(body)
    if refusal:
        return {"task": profile["task"], "score": 0,
                "refusal": refusal,
                "parts": {}, "verdict_ar": "رفض/فراغ — لا درجة"}
    parts = {}
    lo, hi = profile["len_range"]
    n = len(body)
    parts["length"] = 30 if lo <= n <= hi else (
        15 if lo // 2 <= n <= hi * 2 else 0)
    if profile["arabic"]:
        letters = [c for c in body if c.isalpha()]
        ratio = (sum(1 for c in letters if _ARABIC_RE.match(c))
                 / len(letters)) if letters else 0
        parts["arabic"] = 30 if ratio >= 0.8 else (
            15 if ratio >= 0.5 else 0)
    else:
        parts["arabic"] = 30
    key = profile["task"]
    if key in ("story", "caption"):
        # الصيغة المرقمة محذوفة 2026-12-17: وجودها يُصفّر
        # مكوّن الختام، والمكافأة للعبرة/سؤال مفتوح.
        if re.search(r"اكتب\s*1\b[^؟?\n]{0,60}?(?:أو|او)\s*2\b|1\s*ولا\s*2"
                     r"|اكتب\s*رقمك", body):
            parts["closing"] = 0
        else:
            parts["closing"] = 20 if (
                "عبرة" in body or "؟" in body or "?" in body) else 10
        parts["structure"] = 20 if body.count("\n") >= 2 else 10
    elif key == "hook":
        parts["closing"] = 20 if ("؟" in body or "?" in body) else 10
        parts["structure"] = 20 if n <= 300 else 0
    elif key == "novel":
        parts["closing"] = 20 if body.rstrip().endswith(
            ("…", "...", "؟")) else 10
        parts["structure"] = 20 if body.count("\n") >= 5 else 10
    elif key == "analytics":
        parts["closing"] = 20 if re.search(r"\d", body) else 0
        parts["structure"] = 20 if body.count("\n") >= 3 else 10
    elif key == "code":
        parts["closing"] = 20 if ("```" in body or "def " in body) else 0
        parts["structure"] = 20 if ("def " in body
                                    or "class " in body) else 10
    total = sum(parts.values())
    verdict = ("ممتاز" if total >= 85 else "جيد" if total >= 65
               else "يحتاج تحسين" if total >= 40 else "ضعيف")
    return {"task": key, "score": total, "refusal": None,
            "parts": parts, "verdict_ar": verdict}


# ─── heretic: تحميل بالمسار (بلا نسخ كود) ───
_HERETIC_CACHE = None


def heretic_module(path=None):
    """حمّل وحدة heretic من مسارها (بيئة QISAS_HERETIC_PATH)."""
    global _HERETIC_CACHE
    if _HERETIC_CACHE is not None and path is None:
        return _HERETIC_CACHE
    target = os.path.expanduser(
        path or os.environ.get("QISAS_HERETIC_PATH")
        or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "heretic_local.py"))
    if not os.path.isfile(target):
        raise StudioAIError(
            "وحدة heretic غير موجودة في %s — مسار إزالة الرفض "
            "غير متاح" % target)
    spec = importlib.util.spec_from_file_location(
        "qisas_heretic", target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if path is None:
        _HERETIC_CACHE = module
    return module


def _heretic_gate(lawful_personal_use, intended_use="personal-lawful",
                  bypass_platform_rules=False):
    """بوابة الاستخدام المشروع — مغلقة ترفع خطأ عربيًا فورًا."""
    heretic = heretic_module()
    gate = heretic.check_lawful_gate(
        uncensored=True,
        lawful_personal_use=bool(lawful_personal_use),
        intended_use=intended_use,
        bypass_platform_rules=bypass_platform_rules)
    if not gate.get("allowed"):
        raise StudioAIError(
            "بوابة إزالة الرفض مغلقة: %s — الحدود: %s"
            % ("؛ ".join(gate.get("reasons_ar") or []),
               gate.get("boundary_ar", "")))
    return gate


def heretic_plan(task="story", lawful_personal_use=False,
                 goal="classifier", model=None,
                 intended_use="personal-lawful",
                 bypass_platform_rules=False):
    """خطة مسار إزالة الرفض المحلي: بوابة + إعداد config + تحقق.

    توليد إعداد فقط — لا تنزيل ولا تشغيل ولا إزالة قيود سحابية.
    """
    profile = task_profile(task)
    gate = _heretic_gate(lawful_personal_use, intended_use,
                         bypass_platform_rules)
    heretic = heretic_module()
    return {
        "task": profile["task"], "route": "local-uncensored",
        "gate": gate,
        "config_toml": heretic.generate_heretic_config(
            goal=goal, model=model, arabic=True),
        "refusal_check_ar": ("بعد التجهيز على عتادك: اجمع ردود "
                             "عينة موسومة (مشروع يُجاب/يجب أن "
                             "يُرفض) ومرّرها إلى studio-ai "
                             "refusal-check — قياس فرز أولي "
                             "يُراجَع يدويًا"),
        "boundary_ar": ("شخصي مشروع فقط؛ لا إزالة قيود سحابية، "
                        "لا تجاوز ضوابط منصات، لا محتوى غير "
                        "قانوني، بلا تنزيل تلقائي"),
    }


def refusal_check(samples):
    """تحقق زوال الرفض على عينة ردود موسومة (عبر heretic)."""
    heretic = heretic_module()
    try:
        return heretic.evaluate_refusal_set(samples)
    except Exception as exc:  # HereticError وغيره — رسالة عربية
        raise StudioAIError(str(exc))


def score_story_heretic(scores):
    """درجة قصة بسلم heretic الخماسي 0–2 (ربط score-story)."""
    heretic = heretic_module()
    try:
        return heretic.score_story(scores)
    except Exception as exc:
        raise StudioAIError(str(exc))


# ─── التنفيذ ───
def _default_generate(prompt, task, provider, system, max_tokens,
                      temperature):
    from lib import model_router
    return model_router.generate(
        prompt, "studio-ai:%s" % task, provider=provider,
        system=system, max_tokens=max_tokens,
        temperature=temperature)


def _local_send(prompt, profile, local_driver, model=None,
                system=None):
    if local_driver is None:
        from lib import model_driver
        local_driver = model_driver.get_driver("ollama")
    health = local_driver.health()
    if not (isinstance(health, dict) and health.get("available")):
        raise StudioAIError(
            "النموذج المحلي غير متاح (%s) — مسار الخصوصية/إزالة "
            "الرفض لا يرجع للسحابة؛ شغّل Ollama محليًا أولًا"
            % ((health or {}).get("reason") or "unknown"))
    return local_driver.send(
        prompt, model=model, system=system or profile["system"],
        max_tokens=profile["max_tokens"],
        temperature=profile["temperature"])


def _send_once(provider_key, prompt_text, profile, system,
               generate_fn, local_driver, model):
    if provider_key == "ollama":
        return _local_send(prompt_text, profile, local_driver,
                           model=model, system=system)
    fn = generate_fn or _default_generate
    return fn(prompt_text, profile["task"], provider_key, system,
              profile["max_tokens"], profile["temperature"])


_PART_LABELS_AR = {
    "length": "الطول المناسب للمهمة",
    "arabic": "نسبة العربية",
    "closing": "العنصر الأساسي للمهمة (عبرة/هوك/خاتمة)",
    "structure": "البنية والفقرات",
}
_PART_MAX = {"length": 30, "arabic": 30, "closing": 20,
             "structure": 20}


def _repair_prompt(prompt, text, result_score, min_score):
    """موجه إصلاح يذكر المكونات الناقصة بدرجاتها."""
    parts = (result_score or {}).get("parts") or {}
    missing = ["%s (%d/%d)" % (_PART_LABELS_AR.get(k, k), v,
                               _PART_MAX.get(k, v))
               for k, v in parts.items()
               if v < _PART_MAX.get(k, v)]
    return (
        "%s\n\n---\nالرد السابق درجته %d من 100 والمطلوب %d "
        "على الأقل. المكونات الناقصة: %s. أعد الكتابة محسّنًا "
        "هذه المكونات مع الحفاظ على المطلوب الأصلي، وأعطِ "
        "النص الجديد فقط:\n%s"
        % (prompt, (result_score or {}).get("score", 0),
           min_score, "، ".join(missing) or "الجودة العامة",
           text))


def ask(task, prompt=None, private=False, provider=None,
        uncensored_local=False, lawful_personal_use=False,
        intended_use="personal-lawful",
        bypass_platform_rules=False, model=None, score=True,
        generate_fn=None, local_driver=None, log_path=None,
        now=None, use_context=True, context=None,
        context_file=None, use_cache=False, cache_ttl=86400,
        cache_file=None, min_score=None, max_quality_retries=1,
        template=None, template_vars=None):
    """نفّذ مهمة مساعد: توجيه + بديل عند الفشل + سجل + تقييم.

    يرجع {task, provider, route, text, attempts, score,
    cached, quality_retries}. 429/ميزانية ورفض المحتوى
    والبوابة المغلقة توقف بلا بديل؛ الفشل الموثّق وحده
    ينتقل للبديل التالي في السلسلة.

    use_context يحقن ملخص سياق القناة (context تجاوز صريح)
    في system — للمحلي أيضًا فالسياق محلي. use_cache كاش
    ردود محلي بمفتاح sha256(task+system+prompt+chain) —
    لا كاش عند private/uncensored. min_score يعيد عند نفس
    المزود بموجه إصلاح حتى max_quality_retries ويختار
    الأعلى درجة؛ لا إعادة عند رفض/429. template يرندر من
    بنك البرومبتات ويُدمج قبل prompt إن وُجد.
    """
    profile = task_profile(task)
    if template is not None:
        try:
            from lib import prompt_bank
            rendered = prompt_bank.render(
                template, template_vars or {})
        except Exception as exc:
            raise StudioAIError(
                "خطأ قالب بنك البرومبتات «%s»: %s"
                % (template, exc))
        prompt = rendered + (
            "\n\n" + prompt
            if isinstance(prompt, str) and prompt.strip() else "")
    if not isinstance(prompt, str) or not prompt.strip():
        raise StudioAIError("البرومبت فارغ — المهمة تحتاج نص طلب")
    plan = route_plan(task, private=private, provider=provider,
                      uncensored_local=uncensored_local,
                      lawful_personal_use=lawful_personal_use) \
        if not uncensored_local else None
    if uncensored_local:
        # البوابة أولًا قبل أي إرسال — وبغرض/نية صريحين.
        _heretic_gate(lawful_personal_use, intended_use,
                      bypass_platform_rules)
        plan = {"task": profile["task"], "route": "local-uncensored",
                "chain": ["ollama"], "cloud": False,
                "why_ar": ("محلي مزال الرفض ببوابة الاستخدام "
                           "الشخصي المشروع؛ بلا سحابة وبلا "
                           "تنزيل تلقائي")}
    system = profile["system"]
    if use_context:
        ctx = context if context is not None else load_context(
            context_file)
        summary = context_summary(ctx)
        if summary:
            system += "\n\nسياق القناة/المشروع: " + summary
        if profile["task"] == "analytics":
            perf = analytics_context()
            if perf:
                system += "\n\n" + perf
    stamp = now if now is not None else time.time()
    base = {"ts": stamp, "task": profile["task"],
            "route": plan["route"], "why_ar": plan.get("why_ar"),
            "chain": list(plan["chain"]),
            "prompt_sha256": hashlib.sha256(
                prompt.encode("utf-8")).hexdigest()[:16],
            "prompt_chars": len(prompt)}
    attempts = []
    last_error = None
    cache_enabled = bool(use_cache) and not private \
        and not uncensored_local
    cache_key = None
    if cache_enabled:
        cache_key = _cache_key(profile["task"], system, prompt,
                               plan["chain"])
        hit = _cache_load(cache_file).get(cache_key)
        if (isinstance(hit, dict) and hit.get("text")
                and stamp - float(hit.get("ts") or 0)
                <= cache_ttl):
            record_usage(
                dict(base, provider=hit.get("provider"),
                     ok=True, cached=True,
                     output_chars=len(hit["text"])),
                path=log_path)
            return {"task": profile["task"],
                    "name_ar": profile["name_ar"],
                    "provider": hit.get("provider"),
                    "route": plan["route"], "text": hit["text"],
                    "attempts": [{"provider": hit.get("provider"),
                                  "ok": True, "cached": True}],
                    "score": (score_output(task, hit["text"])
                              if score else None),
                    "cached": True, "quality_retries": 0}
    for provider_key in plan["chain"]:
        try:
            text = _send_once(provider_key, prompt, profile,
                              system, generate_fn, local_driver,
                              model)
        except StudioAIError:
            record_usage(dict(base, provider=provider_key, ok=False,
                              error="local_unavailable"),
                         path=log_path)
            raise
        except Exception as exc:  # يُصنَّف: حصة توقف، فشل يبدّل
            from lib import model_router
            if isinstance(exc, (model_router.QuotaError,
                                model_router.BudgetExhaustedError)):
                attempts.append({"provider": provider_key,
                                 "ok": False, "error": "quota_stop"})
                record_usage(dict(base, provider=provider_key,
                                  ok=False, error="quota_stop"),
                             path=log_path)
                raise StudioAIError(
                    "%s (توقفت المهمة بلا تبديل مزود — قاعدة 429 "
                    "الملزمة؛ البديل عند الفشل لا عند الحصة)" % exc)
            attempts.append({"provider": provider_key, "ok": False,
                             "error": str(exc)[:200]})
            record_usage(dict(base, provider=provider_key, ok=False,
                              error=str(exc)[:200]), path=log_path)
            last_error = exc
            continue
        refusal = detect_refusal(text)
        if refusal:
            attempts.append({"provider": provider_key, "ok": False,
                             "error": "refusal:%s" % refusal})
            record_usage(dict(base, provider=provider_key, ok=False,
                              error="refusal"), path=log_path)
            raise StudioAIError(
                "رفض النموذج %s المهمة (علامة: %s) — لا إعادة "
                "توجيه صامتة لمزود آخر التفافًا على الرفض؛ إن "
                "كانت مهمة مشروعة فالمسار الصريح هو المحلي "
                "مزال الرفض ببوابة --lawful-personal-use"
                % (provider_key, refusal))
        attempts.append({"provider": provider_key, "ok": True})
        result_score = score_output(task, text) if (
            score or min_score is not None) else None
        record_usage(dict(base, provider=provider_key, ok=True,
                          output_chars=len(text or ""),
                          score=(result_score or {}).get("score")),
                     path=log_path)
        quality_retries = 0
        while (min_score is not None and result_score
               and result_score["score"] < min_score
               and quality_retries < max_quality_retries):
            quality_retries += 1
            repair = _repair_prompt(prompt, text, result_score,
                                    min_score)
            try:
                retry_text = _send_once(
                    provider_key, repair, profile, system,
                    generate_fn, local_driver, model)
            except Exception as exc:
                # رفض/429/فشل في الإعادة: نحتفظ بالأفضل
                # الحالي بلا محاولة أخرى ولا تبديل مزود.
                record_usage(
                    dict(base, provider=provider_key, ok=False,
                         error=str(exc)[:200],
                         quality_retry=quality_retries),
                    path=log_path)
                break
            if detect_refusal(retry_text):
                record_usage(
                    dict(base, provider=provider_key, ok=False,
                         error="refusal",
                         quality_retry=quality_retries),
                    path=log_path)
                break
            retry_score = score_output(task, retry_text)
            record_usage(
                dict(base, provider=provider_key, ok=True,
                     output_chars=len(retry_text or ""),
                     score=retry_score["score"],
                     quality_retry=quality_retries),
                path=log_path)
            attempts.append({"provider": provider_key, "ok": True,
                             "quality_retry": quality_retries})
            if retry_score["score"] > result_score["score"]:
                text, result_score = retry_text, retry_score
        if cache_enabled:
            _cache_store(cache_key, {
                "ts": stamp, "task": profile["task"],
                "provider": provider_key, "route": plan["route"],
                "text": text}, path=cache_file)
        return {"task": profile["task"], "name_ar": profile["name_ar"],
                "provider": provider_key, "route": plan["route"],
                "text": text, "attempts": attempts,
                "score": result_score, "cached": False,
                "quality_retries": quality_retries}
    raise StudioAIError(
        "فشلت كل مزودات سلسلة المهمة %s (%s) — آخر خطأ: %s"
        % (profile["task"], " ← ".join(plan["chain"]), last_error))


# ─── مقارنة مزودين وتنفيذ دفعي ───
def compare(task, prompt, providers=("gemini-lite", "nemotron"),
            generate_fn=None, log_path=None, now=None,
            use_context=True, context=None):
    """نفس الطلب على مزودين صريحين واختيار الأعلى درجة.

    فشل مزود (منه 429) يُسجَّل خطأً في نتيجته ولا يوقف
    الآخر ولا يبدّل لمزود إضافي. winner None إن فشل الكل.
    """
    profile = task_profile(task)
    results = []
    for provider_key in providers:
        try:
            outcome = ask(task, prompt, provider=provider_key,
                          generate_fn=generate_fn,
                          log_path=log_path, now=now,
                          use_context=use_context,
                          context=context)
        except StudioAIError as exc:
            results.append({"provider": provider_key, "ok": False,
                            "text": None, "score": None,
                            "error": str(exc)})
            continue
        results.append({
            "provider": provider_key, "ok": True,
            "text": outcome["text"],
            "score": (outcome.get("score") or {}).get("score"),
            "error": None})
    scored = [r for r in results
              if r["ok"] and r["score"] is not None]
    winner = max(scored, key=lambda r: r["score"]) if scored \
        else None
    return {"task": profile["task"], "results": results,
            "winner": winner["provider"] if winner else None,
            "winner_score": winner["score"] if winner else None}


def batch(task, prompts, **kw):
    """نفّذ قائمة برومبتات لمهمة واحدة تتابعيًا.

    يتوقف عند quota/refusal (قاعدة 429 وعدم الالتفاف على
    الرفض) ويسجّل الباقي skipped؛ الفشل العادي يُسجَّل
    ويستمر. kw تمرَّر إلى ask كما هي.
    """
    profile = task_profile(task)
    if not isinstance(prompts, (list, tuple)):
        raise StudioAIError(
            "الدفعي يحتاج قائمة برومبتات (list) لا %s"
            % type(prompts).__name__)
    results = []
    stopped = False
    for index, prompt in enumerate(prompts):
        if stopped:
            results.append({
                "index": index, "ok": False, "skipped": True,
                "error": "تُخطّي بعد توقف quota/refusal"})
            continue
        try:
            outcome = ask(task, prompt, **kw)
        except StudioAIError as exc:
            message = str(exc)
            results.append({"index": index, "ok": False,
                            "skipped": False, "error": message})
            if "429" in message or "رفض النموذج" in message:
                stopped = True
            continue
        results.append({
            "index": index, "ok": True, "skipped": False,
            "provider": outcome["provider"],
            "text": outcome["text"],
            "score": (outcome.get("score") or {}).get("score"),
            "cached": outcome.get("cached", False),
            "error": None})
    ok = sum(1 for r in results if r["ok"])
    return {"task": profile["task"], "total": len(prompts),
            "ok": ok, "failed": len(prompts) - ok,
            "skipped": sum(1 for r in results
                           if r.get("skipped")),
            "results": results}
