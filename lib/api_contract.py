#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عقد APIs الخارجية — جولة تطبيق الأنماط (W3، فكرة Newman §2.3).

جدول Python واحد (مزود × نموذج × توقع) تقرأه اختبارات
الدخان الحي (`tests/test_api_smoke_live.py`) عبر `subTest`
— بلا ملف JSON ثانٍ وبلا مزامنة يدوية مع كود Python
(فكرة `--iteration-data` في Newman بلا CSV خارجي).

كل مدخل يصف توقعًا واحدًا قابلًا للتحقق الحي:
- provider: اسم المزود كما في `lib/llm_state.py`
  (مفتاح التهدئة) أو اسم المنصة الاجتماعية.
- model: معرّف النموذج، أو "-" للمنصات بلا نموذج.
- via: دالة الاستوديو نفسها التي يستدعيها الدخان
  (`lib/omniroute_client.py` أو `lib/social_publish.py`)
  — الدخان يختبر السلوك لا HTTP خامًا.
- method / path: الطريقة والمسار المتوقعان.
- expected_status: حالة HTTP المتوقعة (200 دائمًا هنا).
- required_fields: حقول يجب وجودها في الرد (مسار بنقاط
  داخل القاموس، مثل "data.user.open_id").
- time_budget_ms: ميزانية الزمن بالمللي ثانية — تجاوزها
  فشل في العقد حتى مع نجاح الرد.
- key: ما الذي يجب تهيئته قبل أن يُجرَّب المدخل حيًا
  (مفتاح/ملف توكن/مساعد/خادم محلي) — غيابه يعني التخطي
  لا الفشل.
- smoke: هل هذا هو الاختيار الواحد للدخان الحي من هذا
  المزود (مكالمة واحدة صغيرة لكل مزود كحد أقصى)؟

ملاحظات على المدخلات:
- Gemini: الاختيار الحي هو Flash-Lite (حدّه المجاني 500
  طلب/يوم مقابل ~20 لـ Flash) — Flash الرئيسي في العقد
  كبديل موثّق لا يُستدعى في الدخان.
- OmniRoute: المسار CLI أولًا (بلا مفتاح) ثم HTTP بالمفتاح
  — الدخان يستدعي مسارًا واحدًا فقط منهما.
- OpenRouter: الكتالوج العام GET /v1/models بلا مفتاح —
  قراءة فقط، والدخان يجلب مرة واحدة ثم يحلّل محليًا
  بـ `free_model_ids` (بلا جلب ثانٍ).
- Instagram: قراءة فقط GET /me?fields=id عبر مساعد
  `social_publish._http_json` نفسه — بلا أي نشر.
- TikTok: قراءة فقط GET /v2/user/info/ عبر المساعد نفسه.
  توكن النشر قد لا يحمل نطاق user.info.basic أصلًا،
  فـ 401/403 هنا تعني «تخطَّ» لا «فشل» (انظر note).
"""
import os

# مدخل العقد: قاموس واحد لكل (مزود × نموذج × توقع).
API_CONTRACT = [
    {
        "provider": "gemini",
        "model": "gemini-3.1-flash-lite",
        "via": "chat_gemini",
        "method": "POST",
        "path": "/v1beta/models/gemini-3.1-flash-lite:generateContent",
        "expected_status": 200,
        "required_fields": ["text"],
        "time_budget_ms": 120000,
        "key": "مساعد Gemini الآمن (lib/omniroute_client.GEMINI_HELPER)",
        "smoke": True,
        "note": "الاختيار الحي — Flash-Lite قبل Flash الرئيسي "
                "(الحد المجاني 500/يوم). المساعد يرجع نصًا لا JSON، "
                "فالحقل المطلوب هو نص غير فارغ.",
    },
    {
        "provider": "gemini",
        "model": "gemini-3-flash-preview",
        "via": "chat_gemini",
        "method": "POST",
        "path": "/v1beta/models/gemini-3-flash-preview:generateContent",
        "expected_status": 200,
        "required_fields": ["text"],
        "time_budget_ms": 120000,
        "key": "مساعد Gemini الآمن (lib/omniroute_client.GEMINI_HELPER)",
        "smoke": False,
        "note": "بديل موثّق في العقد فقط — لا يُستدعى في الدخان "
                "(مكالمة واحدة لكل مزود).",
    },
    {
        "provider": "omniroute",
        "model": "ddgw/gpt-5.4-mini",
        "via": "chat_cli",
        "method": "POST",
        "path": "/v1/chat/completions",
        "expected_status": 200,
        "required_fields": ["choices", "message", "content"],
        "time_budget_ms": 180000,
        "key": "أمر omniroute في PATH (بلا مفتاح) أو "
               "OMNIROUTE_API_KEY لمسار HTTP",
        "smoke": True,
        "note": "الدخان يستدعي chat_cli إن وُجد الأمر، وإلا "
                "chat_http بالمفتاح — مسار واحد فقط في كل تشغيل.",
    },
    {
        "provider": "ollama",
        "model": "qwen2.5:7b",
        "via": "chat_ollama",
        "method": "POST",
        "path": "/api/chat",
        "expected_status": 200,
        "required_fields": ["message", "content"],
        "time_budget_ms": 120000,
        "key": "خادم Ollama المحلي (ollama serve) + الموديل مثبّت",
        "smoke": True,
        "note": "خادم متوقف أو موديل غير مثبّت = «تخطَّ» لا فشل "
                "(خطأ network/not_found بلا تهدئة).",
    },
    {
        "provider": "openrouter",
        "model": "openrouter/free",
        "via": "_default_models_fetcher",
        "method": "GET",
        "path": "/v1/models",
        "expected_status": 200,
        "required_fields": ["data"],
        "time_budget_ms": 20000,
        "key": "بلا مفتاح — الكتالوج العام لا يحتاج مصادقة",
        "smoke": True,
        "note": "قراءة فقط. جلب واحد للكتالوج ثم تحليل محلي "
                "بـ free_model_ids — بلا جلب ثانٍ وبلا توليد.",
    },
    {
        "provider": "instagram",
        "model": "-",
        "via": "_http_json",
        "method": "GET",
        "path": "/v21.0/me?fields=id",
        "expected_status": 200,
        "required_fields": ["id"],
        "time_budget_ms": 30000,
        "key": "ملف instagram-token.json (توكن محفوظ)",
        "smoke": True,
        "note": "قراءة فقط عبر مساعد social_publish نفسه — "
                "قراءة معرّف الحساب، بلا أي نشر أو كتابة.",
    },
    {
        "provider": "tiktok",
        "model": "-",
        "via": "_http_json",
        "method": "GET",
        "path": "/v2/user/info/?fields=open_id,display_name",
        "expected_status": 200,
        "required_fields": ["data", "user", "open_id"],
        "time_budget_ms": 30000,
        "key": "ملف tiktok-token.json (توكن محفوظ)",
        "smoke": True,
        "note": "قراءة فقط عبر مساعد social_publish نفسه. "
                "401/403 تعني «تخطَّ» لا فشل: توكن النشر "
                "(video.upload) قد لا يحمل نطاق user.info.basic.",
    },
]

# حقول كل مدخل — يتحقق منها اختبار شكل العقد.
REQUIRED_KEYS = ("provider", "model", "via", "method", "path",
                 "expected_status", "required_fields",
                 "time_budget_ms", "key", "smoke", "note")


def providers():
    """أسماء المزودين بالترتيب، بلا تكرار."""
    seen = []
    for entry in API_CONTRACT:
        if entry["provider"] not in seen:
            seen.append(entry["provider"])
    return seen


def entries_for_provider(provider):
    """كل مدخلات مزود واحد بالترتيب."""
    return [e for e in API_CONTRACT if e["provider"] == provider]


def smoke_entries():
    """الاختيار الواحد للدخان الحي من كل مزود (smoke=True).

    مكالمة واحدة صغيرة لكل مزود كحد أقصى — أول مدخل
    smoke=True من كل مزود بالترتيب الثابت للعقد.
    """
    picks = []
    for provider in providers():
        for entry in entries_for_provider(provider):
            if entry.get("smoke"):
                picks.append(entry)
                break
    return picks


def has_nested_field(data, dotted):
    """هل يوجد حقل منقّط (مثل "data.user.open_id") في قاموس؟

    يرجع False عند غياب أي مستوى أو عند قيمة None —
    يستخدمه الدخان للتحقق من required_fields بلا افتراض
    شكل الرد كاملًا.
    """
    current = data
    for part in (dotted or "").split("."):
        if not isinstance(current, dict) or part not in current:
            return False
        current = current[part]
        if current is None:
            return False
    return True


def contract_path_for(provider, model=None):
    """مسار العقد لمزود (ونموذج إن أُعطي) — لرسائل الخطأ."""
    for entry in API_CONTRACT:
        if entry["provider"] != provider:
            continue
        if model is not None and entry["model"] != model:
            continue
        return "%s %s" % (entry["method"], entry["path"])
    return None


# مسار تقرير نتائج الدخان الحي (JSON) — يضبطه المشغّل
# بـ STUDIO_SMOKE_REPORT_JSON ليقرأه مولّد التقرير؛
# بلا قيمة لا يُكتب أي ملف.
RESULTS_JSON_ENV = "STUDIO_SMOKE_REPORT_JSON"


def results_json_path():
    """مسار ملف نتائج JSON من البيئة، أو None."""
    value = os.environ.get(RESULTS_JSON_ENV, "").strip()
    return value or None


# ============================================================
# عقد طلب توليد موحَّد — جولة أنماط ديسمبر 2026
# (flow-agent §6.3/§9.4.1 + google-flow-mcp §9.5.5)
#
# الفكرة فقط من flow-agent: فصل «ما يُطلَب» عن «كيف
# يُنفَّذ» — عقد طلب داخلي واحد (نوع، برومبت، نسبة، مدة،
# جودة، عدد التنويعات، إطار بداية، ميزانية قصوى) يترجم إلى
# أي مزوّد رسمي (Flow اليدوي اليوم، Gemini API لاحقًا).
# لا يُقلَّد بروتوكول OpenAI حرفيًا (مرفوض في §7 من تقرير
# flow-agent) — هذا عقد بايثون داخلي، لا محاكاة
# /v1/chat/completions. جدول API_CONTRACT أعلاه (عقد
# الدخان الحي للمزودين) باقٍ كما هو بلا مساس.
#
# تحقق صارم قبل أي صرف (fail-fast): مدة غير مدعومة (مثل
# 5s) أو جودة غير مدعومة (مثل 1080p) أو نسبة غير مدعومة
# تُرفض برسالة صريحة — بلا تحويل صامت.
# ============================================================

GENERATION_KINDS = ("image", "video")
GENERATION_ASPECTS = ("1:1", "16:9", "9:16", "4:3", "3:4")
GENERATION_DURATIONS = (4, 6, 8, 10)
GENERATION_QUALITIES = ("360p", "720p")
GENERATION_COUNT_MIN = 1
GENERATION_COUNT_MAX = 4

# خريطة مقاسات مركزية واحدة (9:16 هو الافتراضي للاستوديو).
ASPECT_SIZES = {
    "9:16": (1024, 1792),
    "16:9": (1792, 1024),
    "1:1": (1024, 1024),
    "4:3": (1365, 1024),
    "3:4": (1024, 1365),
}

# مرادفات صريحة موثقة للنسبة (لا تحويل صامت لقيم رقمية).
_ASPECT_ALIASES = {
    "portrait": "9:16",
    "vertical": "9:16",
    "landscape": "16:9",
    "horizontal": "16:9",
}

GENERATION_REQUEST_FIELDS = (
    "kind", "prompt", "aspect", "duration_seconds", "quality",
    "count", "start_frame", "max_budget_credits", "model",
    "size",
)

# مسار Veo عبر Gemini API مغلق منذ 22 أكتوبر 2026 (تقرير
# google-flow-mcp §3) — الترجمة إليه تحمل هذا التحذير
# دائمًا للفيديو ولا تُستخدم حتى قرار رسمي.
GEMINI_VEO_CLOSED_WARNING = (
    "مسار Veo عبر Gemini API مغلق منذ 22 أكتوبر 2026 — "
    "لا يُستخدم حتى قرار رسمي؛ والطريق الرسمي للفيديو "
    "اليوم Flow اليدوي")


def size_for_aspect(aspect):
    """مقاس (عرض، ارتفاع) لنسبة أبعاد — ValueError عند مجهولة."""
    normalized = _normalize_aspect(aspect)
    return ASPECT_SIZES[normalized]


def _normalize_aspect(aspect):
    """طبّع نسبة أبعاد (مع المرادفات الصريحة)؛ ValueError
    عند غير مدعومة."""
    if not isinstance(aspect, str) or not aspect.strip():
        raise ValueError("نسبة الأبعاد مطلوبة")
    key = aspect.strip().lower()
    if key in _ASPECT_ALIASES:
        return _ASPECT_ALIASES[key]
    if key in ASPECT_SIZES:
        return key
    raise ValueError("نسبة أبعاد غير مدعومة: %s (المدعوم: %s)"
                     % (aspect, "/".join(GENERATION_ASPECTS)))


def validate_generation_request(request):
    """تحقق من عقد طلب توليد؛ يرجع (صحيح؟، [أخطاء عربية]).

    دالة نقية لا ترفع — تُستخدم حيث يُراد جمع كل الأخطاء
    دفعة واحدة (رسائل CLI). القواعد نفسها في
    build_generation_request (وهي ترفع عند أول خطأ).
    """
    errors = []
    if not isinstance(request, dict):
        return False, ["طلب التوليد يجب أن يكون قاموسًا"]
    kind = request.get("kind")
    if kind not in GENERATION_KINDS:
        errors.append("نوع غير صالح: %s (المسموح: %s)"
                      % (kind, "/".join(GENERATION_KINDS)))
    prompt = request.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        errors.append("برومبت التوليد مطلوب (غير فارغ)")
    try:
        _normalize_aspect(request.get("aspect", "9:16"))
    except ValueError as exc:
        errors.append(str(exc))
    duration = request.get("duration_seconds")
    if kind == "video":
        if duration is None:
            errors.append("مدة الكليب مطلوبة للفيديو")
        elif duration not in GENERATION_DURATIONS:
            errors.append("مدة الكليب غير مدعومة: %s (المدعوم: %s)"
                          % (duration, "/".join(
                              str(d) for d in GENERATION_DURATIONS)))
    elif duration is not None:
        errors.append("الصور بلا مدة (duration_seconds للفيديو فقط)")
    if request.get("quality", "720p") not in GENERATION_QUALITIES:
        errors.append("جودة غير مدعومة: %s (المدعوم: %s)"
                      % (request.get("quality"),
                         "/".join(GENERATION_QUALITIES)))
    count = request.get("count", 1)
    if (not isinstance(count, int) or isinstance(count, bool)
            or not GENERATION_COUNT_MIN <= count
            <= GENERATION_COUNT_MAX):
        errors.append("عدد التنويعات غير صالح: %s (المسموح %d–%d)"
                      % (count, GENERATION_COUNT_MIN,
                         GENERATION_COUNT_MAX))
    start_frame = request.get("start_frame")
    if start_frame is not None and (
            not isinstance(start_frame, str)
            or not start_frame.strip()):
        errors.append("إطار البداية يجب أن يكون مسارًا غير فارغ")
    max_budget = request.get("max_budget_credits")
    if max_budget is not None and (
            not isinstance(max_budget, int)
            or isinstance(max_budget, bool) or max_budget <= 0):
        errors.append("الميزانية القصوى غير صالحة: %s (يجب أن "
                      "تكون عددًا موجبًا)" % (max_budget,))
    model = request.get("model")
    if model is not None:
        if not isinstance(model, str) or not model.strip():
            errors.append("اسم النموذج غير صالح")
        else:
            try:
                from lib import cost_ledger as _ledger
                _ledger.normalize_model_name(model)
            except ValueError as exc:
                errors.append(str(exc))
    return (not errors), errors


def build_generation_request(kind, prompt, aspect="9:16",
                             duration_seconds=8, quality="720p",
                             count=1, start_frame=None,
                             max_budget_credits=None, model=None):
    """ابنِ عقد طلب توليد موحَّد ومُتحقَّقًا منه.

    kind: "image" أو "video". prompt: نص الطلب (إلزامي).
    aspect: نسبة الأبعاد (الافتراضي 9:16 — العمودي أولًا).
    duration_seconds: مدة الكليب (4/6/8/10 للفيديو فقط؛
    والصور بلا مدة — مرّر None للصور). quality: "720p"
    أو "360p". count: عدد التنويعات (1–4). start_frame:
    مسار/معرّف إطار البداية (لتحريك صورة). max_budget_credits:
    ميزانية قصوى لهذا الطلب بالكريدت. model: اسم النموذج
    (يُتحقق منه مقابل جدول الأسعار).
    يرجع قاموسًا فيه الحقول الموحدة + size (مقاس النسبة).
    يرفع ValueError عند أول قيمة غير مدعومة — رفض صريح
    قبل أي صرف، بلا تحويل صامت.
    """
    request = {"kind": kind, "prompt": prompt, "aspect": aspect,
               "duration_seconds": duration_seconds,
               "quality": quality, "count": count,
               "start_frame": start_frame,
               "max_budget_credits": max_budget_credits,
               "model": model}
    ok, errors = validate_generation_request(request)
    if not ok:
        raise ValueError(errors[0])
    normalized = {
        "kind": kind,
        "prompt": prompt.strip(),
        "aspect": _normalize_aspect(aspect),
        "duration_seconds": duration_seconds,
        "quality": quality,
        "count": count,
        "start_frame": (start_frame.strip()
                        if isinstance(start_frame, str) else None),
        "max_budget_credits": max_budget_credits,
        "model": (model.strip()
                  if isinstance(model, str) else None),
    }
    normalized["size"] = ASPECT_SIZES[normalized["aspect"]]
    return normalized


def translate_generation_request(request, provider):
    """ترجم عقد طلب موحَّد إلى مزوّد رسمي (قاموس جاهز).

    provider: "flow_manual" (Flow اليدوي — اليوم) أو
    "gemini_api" (لاحقًا). الترجمة لا تنفّذ شيئًا ولا تتصل
    بأي خدمة — قاموس حقول فقط يستخدمه عامل آخر لربط أوامر
    CLI. مزوّد مجهول أو طلب غير صالح يرفع ValueError.
    ترجمة فيديو إلى gemini_api تحمل تحذير إغلاق مسار Veo
    (انظر GEMINI_VEO_CLOSED_WARNING) — لا يُستخدم حتى
    قرار رسمي.
    """
    ok, errors = validate_generation_request(request)
    if not ok:
        raise ValueError(errors[0])
    if provider not in ("flow_manual", "gemini_api"):
        raise ValueError("مزوّد غير معروف: %s (المسموح: "
                         "flow_manual/gemini_api)" % provider)
    aspect = _normalize_aspect(request.get("aspect", "9:16"))
    translated = {
        "provider": provider,
        "kind": request["kind"],
        "prompt": request["prompt"],
        "aspect": aspect,
        "size": ASPECT_SIZES[aspect],
        "duration_seconds": request.get("duration_seconds"),
        "quality": request.get("quality", "720p"),
        "count": request.get("count", 1),
        "start_frame": request.get("start_frame"),
        "max_budget_credits": request.get("max_budget_credits"),
        "model": request.get("model"),
    }
    if provider == "flow_manual":
        translated["mode"] = "manual"
        translated["note"] = ("توليد يدوي في Flow — بلا أتمتة "
                              "وبلا API؛ يُنفَّذ باليد ويُسجَّل "
                              "رصيده قبل/بعد في دفتر الكريدت")
    else:
        translated["mode"] = "api"
        if request["kind"] == "video":
            translated["warning"] = GEMINI_VEO_CLOSED_WARNING
    return translated
