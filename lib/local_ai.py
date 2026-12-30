#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط خادم نماذج محلي — فحص وتقدير محلي فقط، بلا خادم وبلا شبكة.

مسح LocalAI (2026-12-13): خادم MIT يشغّل نماذج مفتوحة محليًا
بواجهة متوافقة OpenAI/Anthropic لكل الوسائط، مع معرض نماذج
يرتّب البنايات التي يقدر عليها الجهاز، وقدرات/وسائط معلنة لكل
نموذج، وتقدير VRAM، واكتشاف ‎.well-known‎، وأخطاء موحدة.
الخادم نفسه وتنزيل النماذج قرار للمستخدم — أُعيد بناء الأنماط
القابلة للتكييف من الصفر هنا كفحوص محلية قراءة فقط: تقدير
ذاكرة، ترتيب ملاءمة عتاد، فحص قدرة/وسائط قبل الإرسال، تحقق
طلبات متوافقة، تحليل أخطاء، فحص اكتشاف وإعداد نموذج وتخزين.

إصلاح بوابات 29 ديسمبر 2026 مساءً — سبب الجديد: تدقيق
أثبت أن أعلامًا نصية "false" تفتح بوابتي الاستخدام
المشروع والمبلغ، وأن purpose="Chat" بحرف كبير يتجاوز
حكم النموذج الصغير، وأن budget_plan يرتّب التكميم قبل
السياق خلاف وعده «أكبر سياق يدخل»؛ أُزيل منطق الصدق
والترتيب القديم وحلّ محله أعلام is True/is False صريحة،
تطبيع حالة الغرض، أرقام منتهية، وسياق أولًا ثم تكميم.
"""
import json
import math
import os

# بتّات فعالة تقريبية لكل وزن حسب التكميم الشائع (GGUF).
QUANT_BITS = {
    "f32": 32.0, "f16": 16.0, "bf16": 16.0, "q8_0": 8.5,
    "q6_k": 6.6, "q5_k_m": 5.7, "q5_0": 5.5, "q4_k_m": 4.9,
    "q4_0": 4.5, "q3_k_m": 3.9, "q2_k": 3.4, "iq4_xs": 4.3,
    "iq3_m": 3.7, "iq2_m": 2.7,
}
MODALITIES = ("text", "image", "audio", "video")
CAPABILITIES = ("chat", "vision", "tools", "thinking", "transcript",
                "tts", "embeddings", "rerank", "image", "video",
                "music", "detection", "moderation")

# خريطة نقاط نهاية متوافقة: الاسم → (method, path, حقول مطلوبة)
ENDPOINTS = {
    "chat": ("POST", "/v1/chat/completions", ("model", "messages")),
    "completions": ("POST", "/v1/completions", ("model", "prompt")),
    "embeddings": ("POST", "/v1/embeddings", ("model", "input")),
    "images": ("POST", "/v1/images/generations", ("model", "prompt")),
    "transcriptions": ("POST", "/v1/audio/transcriptions",
                       ("model", "file")),
    "speech": ("POST", "/v1/audio/speech", ("model", "input", "voice")),
    "rerank": ("POST", "/v1/rerank", ("model", "query", "documents")),
    "models": ("GET", "/v1/models", ()),
    "capabilities": ("GET", "/v1/models/capabilities", ()),
}


class LocalAIError(Exception):
    """خطأ فحص محلي برسالة عربية واضحة."""



def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _require_number(value, label, minimum=None, exclusive=False):
    if not _finite_number(value):
        raise LocalAIError(
            "%s يجب أن يكون رقمًا منتهيًا (NaN/نص مرفوض): %r"
            % (label, value))
    if minimum is not None and (value <= minimum if exclusive
                                else value < minimum):
        raise LocalAIError(
            "%s خارج النطاق المسموح: %s" % (label, value))
    return value


def _gb(nbytes):
    return round(nbytes / (1024 ** 3), 2)


def estimate_memory(params_b, quant="q4_k_m", context=8192,
                    layers=None, kv_heads=None, head_dim=None,
                    kv_bits=16, overhead_ratio=0.08):
    """تقدير ذاكرة نموذج: أوزان + كاش KV + هامش تشغيل.

    كاش KV الدقيق يحتاج طبقات/رؤوس KV/بُعد رأس؛ بلا ها يُقدَّر
    بنطاق متحفظ من حجم النموذج ويُعلن كتقدير لا قياس.
    """
    _require_number(params_b, "عدد المعلمات", 0, exclusive=True)
    q = quant.strip().lower() if isinstance(quant, str) else ""
    if q not in QUANT_BITS:
        raise LocalAIError(
            "تكميم غير معروف: %s (المعروف: %s)"
            % (quant, ", ".join(sorted(QUANT_BITS))))
    _require_number(context, "حجم السياق", 0, exclusive=True)
    _require_number(kv_bits, "بتات KV", 0, exclusive=True)
    _require_number(overhead_ratio, "هامش التشغيل", 0)
    for _label, _val in (("طبقات", layers), ("رؤوس KV", kv_heads),
                         ("بُعد رأس", head_dim)):
        if _val is not None:
            _require_number(_val, _label, 0, exclusive=True)
    weights = params_b * 1e9 * QUANT_BITS[q] / 8.0
    assumptions = ["أوزان ≈ معلمات × %.1f بت/وزن" % QUANT_BITS[q]]
    if layers and kv_heads and head_dim:
        kv = 2 * layers * kv_heads * head_dim * context * kv_bits / 8.0
        assumptions.append(
            "كاش KV دقيق: 2×%d طبقة×%d رأس×%d بُعد×%d سياق×%d بت"
            % (layers, kv_heads, head_dim, context, kv_bits))
        kv_exact = True
    else:
        # تقدير متحفظ: ~0.5MB لكل 1K سياق لكل مليار معلمة (fp16).
        kv = params_b * 0.5 * 1024 ** 2 * (context / 1024.0)
        assumptions.append(
            "كاش KV تقديري (بلا طبقات/رؤوس): 0.5MB/1K سياق/مليار")
        kv_exact = False
    overhead = (weights + kv) * overhead_ratio
    total = weights + kv + overhead
    return {
        "params_b": params_b, "quant": q, "context": context,
        "weights_gb": _gb(weights), "kv_cache_gb": _gb(kv),
        "kv_exact": kv_exact, "overhead_gb": _gb(overhead),
        "total_gb": _gb(total), "assumptions": assumptions,
    }


def fit_verdict(estimate, ram_gb=None, vram_gb=None):
    """حكم ملاءمة: GPU كامل / CPU / لا يكفي — بهامش أمان 10%."""
    if not isinstance(estimate, dict):
        raise LocalAIError("تقدير الملاءمة كائن صريح")
    total = _require_number(estimate.get("total_gb"),
                            "إجمالي الذاكرة", 0)
    for _label, _val in (("RAM", ram_gb), ("VRAM", vram_gb)):
        if _val is not None:
            _require_number(_val, _label, 0)
    need = round(total * 1.10, 2)
    if vram_gb and vram_gb >= need:
        verdict = "gpu"
        note = "يدخل VRAM كاملًا بهامش أمان (يحتاج %.2fGB)" % need
    elif ram_gb and ram_gb >= need:
        verdict = "cpu"
        note = ("يدخل RAM (CPU أو تفريغ جزئي) بهامش أمان "
                "(يحتاج %.2fGB) — أبطأ من GPU" % need)
    elif ram_gb or vram_gb:
        verdict = "no"
        note = ("لا يكفي: يحتاج %.2fGB بهامش أمان — جرّب تكميمًا "
                "أصغر أو سياقًا أقصر أو نموذجًا أصغر" % need)
    else:
        verdict = "unknown"
        note = "مرّر --ram-gb و/أو --vram-gb لحكم ملاءمة"
    return {"verdict": verdict, "needed_gb": need, "note": note}


def rank_models(models, ram_gb=None, vram_gb=None, context=8192):
    """ترتيب بنايات يقدر عليها الجهاز أولًا (نمط معرض النماذج).

    كل عنصر: name, params_b, quant. القابلة للتشغيل أولًا،
    وداخلها الأكبر معلمات أولًا (جودة أعلى ما دامت تدخل).
    """
    if not isinstance(models, list) or not models:
        raise LocalAIError("قائمة النماذج فارغة أو ليست قائمة")
    rows = []
    for m in models:
        if not isinstance(m, dict) or not m.get("name") \
                or not m.get("params_b"):
            raise LocalAIError(
                "كل نموذج يحتاج name وparams_b: %r" % (m,))
        _require_number(m["params_b"], "params_b", 0,
                        exclusive=True)
        est = estimate_memory(m["params_b"],
                              m.get("quant", "q4_k_m"),
                              m.get("context", context))
        fit = fit_verdict(est, ram_gb, vram_gb)
        rows.append({"name": m["name"], "params_b": m["params_b"],
                     "quant": est["quant"], "total_gb": est["total_gb"],
                     "verdict": fit["verdict"], "note": fit["note"]})
    order = {"gpu": 0, "cpu": 1, "unknown": 2, "no": 3}
    rows.sort(key=lambda r: (order[r["verdict"]], -r["params_b"]))
    return {"ranked": rows,
            "runnable": [r["name"] for r in rows
                         if r["verdict"] in ("gpu", "cpu")]}


def check_fit(model, need=None, inputs=(), outputs=(), context=None):
    """فحص قدرة/وسائط نموذج قبل الإرسال (نمط models/capabilities).

    يقرر: ينفع مباشرة، أم يحتاج تحويلًا/تفريغًا أولًا، أم لا.
    """
    if not isinstance(model, dict) or not model.get("id"):
        raise LocalAIError("بيان النموذج يحتاج id على الأقل")
    caps = model.get("capabilities") or []
    in_mods = model.get("input_modalities") or ["text"]
    out_mods = model.get("output_modalities") or ["text"]
    for _v in (caps, in_mods, out_mods, inputs, outputs):
        if not isinstance(_v, (list, tuple)):
            raise LocalAIError(
                "قدرات/وسائط قوائم صريحة — النص ليس قائمة")
    caps = [str(c).strip().lower() for c in caps]
    in_mods = [str(c).strip().lower() for c in in_mods]
    out_mods = [str(c).strip().lower() for c in out_mods]
    inputs = tuple(str(c).strip().lower() for c in inputs)
    outputs = tuple(str(c).strip().lower() for c in outputs)
    need = need.strip().lower() if isinstance(need, str) else need
    problems, conversions = [], []
    if need and need not in caps:
        problems.append("القدرة «%s» غير معلنة (المعلن: %s)"
                        % (need, ", ".join(caps) or "لا شيء"))
    for mod in inputs:
        if mod not in MODALITIES:
            problems.append("وسيط إدخال غير معروف: %s" % mod)
        elif mod not in in_mods:
            if mod == "audio" and "text" in in_mods:
                conversions.append(
                    "الصوت يحتاج تفريغًا نصيًا قبل هذا النموذج")
            elif mod == "image" and "text" in in_mods:
                conversions.append(
                    "الصورة تحتاج وصفًا/OCR نصيًا قبل هذا النموذج")
            else:
                problems.append("النموذج لا يقبل إدخال %s (يقبل: %s)"
                                % (mod, ", ".join(in_mods)))
    for mod in outputs:
        if mod not in out_mods:
            problems.append("النموذج لا ينتج %s (ينتج: %s)"
                            % (mod, ", ".join(out_mods)))
    ctx = model.get("context_size")
    if context is not None:
        _require_number(context, "السياق المطلوب", 0,
                        exclusive=True)
    if ctx is not None:
        _require_number(ctx, "السياق المعلن", 0, exclusive=True)
    if context and ctx and context > ctx:
        problems.append("السياق المطلوب %d أكبر من المعلن %d"
                        % (context, ctx))
    verdict = "no" if problems else (
        "convert-first" if conversions else "direct")
    return {"model": model["id"], "verdict": verdict,
            "problems": problems, "conversions": conversions}


def check_request(endpoint, payload):
    """تحقق طلب متوافق OpenAI قبل الإرسال لأي خادم محلي."""
    endpoint = (endpoint.strip().lower()
                if isinstance(endpoint, str) else endpoint)
    if endpoint not in ENDPOINTS:
        raise LocalAIError("نقطة نهاية غير معروفة: %s (المعروف: %s)"
                           % (endpoint, ", ".join(sorted(ENDPOINTS))))
    method, path, required = ENDPOINTS[endpoint]
    if not isinstance(payload, dict):
        raise LocalAIError("حمولة الطلب يجب أن تكون كائن JSON")
    problems = ["حقل مطلوب غائب: %s" % f for f in required
                if payload.get(f) in (None, "", [])]
    if endpoint == "chat" and isinstance(payload.get("messages"), list):
        for i, msg in enumerate(payload["messages"]):
            if not isinstance(msg, dict) or not msg.get("role") \
                    or "content" not in msg:
                problems.append(
                    "رسالة %d بلا role/content" % (i + 1))
    if endpoint == "rerank":
        top_n = payload.get("top_n")
        if top_n is not None and (type(top_n) is not int
                                  or top_n < 1):
            problems.append("top_n يجب أن يكون عددًا صحيحًا ≥ 1")
    return {"endpoint": endpoint, "method": method, "path": path,
            "ok": not problems, "problems": problems}


def parse_error(payload, status=None, retry_after=None):
    """تحليل غلاف خطأ (OpenAI/Anthropic/OpenResponses) وتصنيفه."""
    if not isinstance(payload, dict):
        raise LocalAIError("غلاف الخطأ يجب أن يكون كائن JSON")
    err = payload.get("error") if isinstance(
        payload.get("error"), dict) else {}
    message = err.get("message") or payload.get("message") or ""
    etype = err.get("type") or ""
    code = err.get("code", status)
    fmt = "anthropic" if payload.get("type") == "error" else (
        "openai-compatible" if err else "unknown")
    try:
        status_i = int(status if status is not None else code)
    except (TypeError, ValueError):
        status_i = None
    retryable = status_i in (429, 503) or etype == "rate_limit_error"
    if status_i == 429:
        action = "ازدحام/حد معدل — انتظر Retry-After ثم أعد"
    elif status_i == 503:
        action = "لا عقدة جاهزة/تحميل بارد — قابل لإعادة بعد انتظار"
    elif status_i in (401, 403):
        action = "مصادقة/صلاحية — أصلح المفتاح أو الصلاحية، لا تعيد"
    elif status_i and 400 <= status_i < 500:
        action = "طلب خاطئ — أصلح الحمولة أو اسم النموذج، لا تعيد كما هو"
    elif status_i and status_i >= 500:
        action = "فشل محرك/خادم — سجّل وجرّب نموذجًا/محركًا آخر"
    else:
        action = "حالة غير معروفة — اقرأ الرسالة"
    return {"format": fmt, "status": status_i, "type": etype,
            "message": message, "retryable": retryable,
            "retry_after": retry_after, "action": action}


def check_discovery(doc):
    """فحص بيان اكتشاف ‎.well-known‎: نقاط وقدرات معلنة.

    الاكتشاف لا يمنح وصولًا — النقاط المعلنة قد تتطلب مصادقة.
    """
    if not isinstance(doc, dict):
        raise LocalAIError("بيان الاكتشاف يجب أن يكون كائن JSON")
    endpoints = doc.get("endpoints") or {}
    caps = doc.get("capabilities") or {}
    problems, warnings = [], []
    if not endpoints:
        problems.append("لا نقاط نهاية معلنة")
    for name, path in endpoints.items():
        if not isinstance(path, str) or not path.startswith("/"):
            problems.append("مسار نقطة %s غير صالح: %r" % (name, path))
    if not doc.get("version"):
        warnings.append("لا إصدار معلن في البيان")
    warnings.append(
        "الاكتشاف لا يمنح وصولًا: النقاط المعلنة قد تتطلب مصادقة")
    return {"version": doc.get("version"),
            "endpoints": sorted(endpoints),
            "capabilities_on": sorted(k for k, v in caps.items() if v),
            "capabilities_off": sorted(
                k for k, v in caps.items() if not v),
            "ok": not problems, "problems": problems,
            "warnings": warnings}


def check_model_config(cfg):
    """فحص إعداد نموذج YAML/JSON قبل أي خادم (name/backend/...)."""
    if not isinstance(cfg, dict):
        raise LocalAIError("إعداد النموذج يجب أن يكون كائنًا")
    problems, warnings = [], []
    if not cfg.get("name"):
        problems.append("name غائب — هو ما يطلبه العميل في حقل model")
    if not cfg.get("backend"):
        problems.append("backend غائب — المحرك الذي سيشغّل النموذج")
    params = cfg.get("parameters") or {}
    if not isinstance(params, dict) or not params.get("model"):
        problems.append("parameters.model غائب — ملف/معرّف النموذج")
    ctx = cfg.get("context_size")
    if ctx is not None and (type(ctx) is not int or ctx == 0
                            or ctx < -1):
        problems.append("context_size غير صالح: %r" % (ctx,))
    gpu_layers = cfg.get("gpu_layers")
    if gpu_layers is None:
        warnings.append(
            "gpu_layers غير مضبوط — في خوادم محلية كثيرة الافتراضي "
            "CPU فقط، اضبطه صراحة إن أردت GPU")
    elif type(gpu_layers) is not int or gpu_layers < 0:
        problems.append("gpu_layers غير صالح: %r" % (gpu_layers,))
    temp = params.get("temperature") if isinstance(params, dict) else None
    if temp is not None and (not _finite_number(temp)
                             or not (0 <= temp <= 2)):
        problems.append("temperature خارج 0–2: %r" % (temp,))
    return {"name": cfg.get("name"), "backend": cfg.get("backend"),
            "ok": not problems, "problems": problems,
            "warnings": warnings}


def storage_report(inventory):
    """تقرير تخزين نماذج: حجم لكل نموذج، مشترك مقسوم، مفقود.

    المدخل: {"models": [{"name":..., "files":[{"path":...,
    "size_bytes":..., "exists":bool}]}]}
    """
    models = (inventory or {}).get("models")
    if not isinstance(models, list) or not models:
        raise LocalAIError("جرد التخزين يحتاج قائمة models غير فارغة")
    refs = {}
    for m in models:
        for f in m.get("files") or []:
            refs.setdefault(f.get("path"), []).append(m.get("name"))
    rows, missing = [], []
    for m in models:
        own = shared = 0
        for f in m.get("files") or []:
            size = int(f.get("size_bytes") or 0)
            n = len(refs.get(f.get("path")) or [1])
            if f.get("exists") is False:
                missing.append({"model": m.get("name"),
                                "path": f.get("path")})
                continue
            if n > 1:
                shared += size / n
            else:
                own += size
        rows.append({"name": m.get("name"),
                     "own_gb": _gb(own), "shared_gb": _gb(shared),
                     "total_gb": _gb(own + shared)})
    return {"models": rows, "missing": missing,
            "total_gb": round(sum(r["total_gb"] for r in rows), 2)}


def load_json_file(path):
    if not path or not os.path.isfile(path):
        raise LocalAIError("الملف غير موجود: %s" % (path or "—"))
    with open(path, encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError as e:
            raise LocalAIError(
                "JSON غير صالح في %s (سطر %d، عمود %d)"
                % (path, e.lineno, e.colno))


def load_config_file(path):
    if not path or not os.path.isfile(path):
        raise LocalAIError("الملف غير موجود: %s" % (path or "—"))
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if path.endswith((".yaml", ".yml")):
        try:
            import yaml
        except ImportError:
            raise LocalAIError("PyYAML غير متاح لقراءة YAML")
        try:
            return yaml.safe_load(text)
        except Exception as e:
            raise LocalAIError("YAML غير صالح في %s: %s" % (path, e))
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise LocalAIError("JSON غير صالح في %s (سطر %d، عمود %d)"
                           % (path, e.lineno, e.colno))


# --- بطاقة GGUF ممسوحة (2026-12-13) ---
# mradermacher/DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic-GGUF:
# كوانتيزات ثابتة لنموذج xtools-at المزال رقابته بـHeretic v2.0.0
# (ARA) من Jackrong/DeepSeek-V4-Pro-Qwen3.5-4B — تقطير STEM/رياضيات
# من DeepSeek-V4-Pro على قاعدة Qwen3.5-4B. الترخيص المعلن Apache-2.0،
# اللغات المعلنة بلا عربية، الرفض 5/100 مقابل 99/100 وKL ‏0.0378.
# لا تنزيل ولا تشغيل هنا — بطاقة وحكم ملاءمة وبوابة حقوق فقط،
# و«uncensored» لا يعني إذنًا بتجاوز ضوابط منصات أو محتوى مخالف.
GGUF_CARD = {
    "repo": "mradermacher/DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-"
            "heretic-GGUF",
    "base": "xtools-at/DeepSeek-V4-Pro-Qwen3.5-4B-UNCENSORED-heretic",
    "origin": "Jackrong/DeepSeek-V4-Pro-Qwen3.5-4B (Qwen3.5-4B، "
              "تقطير DeepSeek-V4-Pro، ~250K عينة رياضيات/STEM)",
    "params_b": 4.33, "license": "apache-2.0",
    "languages": ["en", "zh", "ko", "ja", "es", "ru"],
    "context_length": 262144, "refusals": "5/100 (الأصل 99/100)",
    "kl_divergence": 0.0378,
    "benchmarks": "GSM8K ‏91.77%، MMLU-Pro STEM ‏76.47% (أرقام بطاقة)",
    "quants_gb": {"q2_k": 2.1, "q3_k_s": 2.2, "q3_k_m": 2.4,
                  "q3_k_l": 2.6, "iq4_xs": 2.7, "q4_k_s": 2.7,
                  "q4_k_m": 2.9, "q5_k_s": 3.2, "q5_k_m": 3.3,
                  "q6_k": 3.7, "q8_0": 4.7, "f16": 8.8},
    "mmproj_gb": {"mmproj-q8_0": 0.5, "mmproj-f16": 0.8},
    "runtime": "llama.cpp / Ollama (GGUF) — CPU ممكن، GPU أسرع",
    "limits": ["لا بيانات برمجة في التدريب — البرمجة/الأدوات غير مثبتة",
               "العربية غير معلنة في لغات البطاقة — جودة قصص عربية "
               "غير مختبرة ولا تُفترض",
               "نموذج مجتمع تجريبي: هلوسة وأخطاء حساب ممكنة"],
}


def gguf_card(ram_gb=None, vram_gb=None, context=8192,
              need_language=None, commercial=False,
              bypass_platform_rules=False):
    """بطاقة النموذج الممسوح + ملاءمة كل كوانتيز + بوابة حقوق.

    الملاءمة من حجم الملف المعلن + تقدير KV متحفظ + هامش 10%.
    بوابة الحقوق: Apache-2.0 يسمح تجاريًا مع الإسناد، لكن إزالة
    الرقابة لا تبيح تجاوز ضوابط منصات — ذلك يوقف الحكم دائمًا.
    """
    _require_number(context, "حجم السياق", 0, exclusive=True)
    for label, value in (("RAM", ram_gb), ("VRAM", vram_gb)):
        if value is not None:
            _require_number(value, label, 0)
    if type(commercial) is not bool \
            or type(bypass_platform_rules) is not bool:
        raise LocalAIError(
            "أعلام تجاري/تجاوز صريحة — نص «false» ليس False")
    rows = []
    for quant, size in sorted(GGUF_CARD["quants_gb"].items(),
                              key=lambda kv: kv[1]):
        kv = round(0.35 * context / 8192.0, 2)
        total = round(size + kv, 2)
        fit = fit_verdict({"total_gb": total}, ram_gb, vram_gb)
        rows.append({"quant": quant, "file_gb": size, "kv_gb": kv,
                     "total_gb": total, "verdict": fit["verdict"],
                     "needed_gb": fit["needed_gb"]})
    runnable = [r["quant"] for r in rows
                if r["verdict"] in ("gpu", "cpu")]
    warnings = list(GGUF_CARD["limits"])
    lang_ok = None
    if need_language:
        if not isinstance(need_language, str):
            raise LocalAIError("اللغة المطلوبة نص صريح")
        lang_ok = (need_language.strip().lower()
                   in GGUF_CARD["languages"])
        if not lang_ok:
            warnings.append(
                "اللغة المطلوبة (%s) غير معلنة في البطاقة — اختبر "
                "عينة قبل أي اعتماد" % need_language)
    gate = {"license": GGUF_CARD["license"],
            "commercial_allowed": True,
            "attribution_required": True,
            "uncensored_note": "إزالة رقابة بـHeretic (رفض %s) — "
                               "مسؤولية المخرجات على المستخدم"
                               % GGUF_CARD["refusals"]}
    blocked = bypass_platform_rules is True
    if blocked:
        warnings.append("مرفوض: لا استخدام لتجاوز ضوابط منصات أو "
                        "توليد محتوى مخالف — البوابة مغلقة")
    verdict = ("blocked" if blocked else
               "runnable" if runnable else
               "unknown" if not (ram_gb or vram_gb) else "no-fit")
    return {"card": GGUF_CARD, "context": context, "quants": rows,
            "runnable_quants": runnable, "language_ok": lang_ok,
            "rights_gate": gate,
            "commercial": commercial is True,
            "warnings": warnings, "verdict": verdict,
            "download": "لا تنزيل من الاستوديو — قرار مستقل للمستخدم"}


# --- أنماط Locally Uncensored (مسح 2026-12-13) ---
# تطبيق سطح مكتب AGPL-3.0 (Tauri/Rust/React): محادثة وصور وفيديو
# ووكيل برمجة محليًا، مدير نماذج يعلّم ما يناسب العتاد قبل التنزيل،
# وكشف محرك قائم بدل تثبيت ثانٍ وربط مخازن نماذجه بلا نسخ.
# لا نسخ كود (AGPL) ولا تثبيت ولا تنزيل — نمطان ناقصان عندنا
# أُعيد بناؤهما من الصفر: خطة محركات، وكتالوج مسارات بالملاءمة.
# «uncensored» عنده نماذج مزالة الرقابة — لا يُعتمد هنا غرضًا؛
# الاستوديو يبقى على نماذجه وضوابط المنصات كما هي.
ENGINES = {
    "ollama": {"port": 11434, "api": "native+openai",
               "store": "مخزن Ollama المحلي"},
    "lm-studio": {"port": 1234, "api": "openai",
                  "store": "مجلد نماذج LM Studio"},
    "jan": {"port": 1337, "api": "openai",
            "store": "مجلد نماذج Jan"},
    "gpt4all": {"port": 4891, "api": "openai",
                "store": "مجلد نماذج GPT4All"},
    "koboldcpp": {"port": 5001, "api": "openai",
                  "store": "ملفات GGUF يختارها المستخدم"},
    "llama.cpp": {"port": 8080, "api": "openai",
                  "store": "ملفات GGUF يختارها المستخدم"},
    "vllm": {"port": 8000, "api": "openai",
             "store": "كاش Hugging Face"},
    "localai": {"port": 8080, "api": "openai",
                "store": "مجلد نماذج LocalAI"},
    "text-generation-webui": {"port": 5000, "api": "openai",
                              "store": "مجلد نماذج الواجهة"},
    "tabbyapi": {"port": 5000, "api": "openai",
                 "store": "مجلد نماذج TabbyAPI"},
    "aphrodite": {"port": 2242, "api": "openai",
                  "store": "كاش Hugging Face"},
    "sglang": {"port": 30000, "api": "openai",
               "store": "كاش Hugging Face"},
}


def engine_plan(present=(), expose_lan=False, token=False):
    """خطة محرك محلي: أعد استخدام القائم، ولا تثبّت ثانيًا.

    present: أسماء محركات موجودة/تعمل عند المستخدم (إعلان منه —
    لا مسح شبكة هنا). التعريض الشبكي مغلق افتراضيًا وبوابته
    توكن/رمز مرور؛ بلا توكن الحكم blocked.
    """
    if not isinstance(present, (list, tuple)):
        raise LocalAIError(
            "المحركات الحاضرة قائمة أسماء — النص ليس قائمة")
    if type(expose_lan) is not bool or type(token) is not bool:
        raise LocalAIError(
            "أعلام تعريض/توكن صريحة — نص «false» ليس False")
    present = [p.strip().lower() for p in present
               if isinstance(p, str) and p.strip()]
    unknown = [p for p in present if p not in ENGINES]
    if unknown:
        raise LocalAIError(
            "محرك غير معروف: %s (المعروف: %s)"
            % (", ".join(unknown), ", ".join(sorted(ENGINES))))
    rows = [{"engine": name, "default_port": ENGINES[name]["port"],
             "api": ENGINES[name]["api"],
             "model_store": ENGINES[name]["store"]}
            for name in present]
    warnings = ["المنافذ افتراضية شائعة — تحقق من إعداد محركك"]
    ports = {}
    for row in rows:
        ports.setdefault(row["default_port"], []).append(row["engine"])
    for port, names in sorted(ports.items()):
        if len(names) > 1:
            warnings.append(
                "تصادم منفذ افتراضي %d بين %s — غيّر منفذ واحد "
                "منهما قبل التشغيل معًا" % (port, " و".join(names)))
    if present:
        verdict = "reuse"
        steps = [
            "لا تثبّت محركًا ثانيًا: %s يعمل أصلًا" % present[0],
            "اربط مخزن نماذجه كما هو بلا نسخ ملفات (ربط/إشارة "
            "للمجلد نفسه يوفر مساحة مكررة)",
            "تحميل نموذج يجب أن يكون قابلًا للإلغاء، ونموذج يعمل "
            "جزئيًا على المعالج يُعلن ذلك صراحة لا يخفيه",
            "حرّر ذاكرة البطاقة قبل تشغيل ثقيل (نموذج صورة/فيديو) "
            "حتى لا يتنافس نموذجان على VRAM",
        ]
    else:
        verdict = "install-one"
        steps = [
            "لا محرك معلن: ثبّت واحدًا فقط بقرارك (معالج أول "
            "تشغيل يكشف القائم قبل أي تثبيت)",
            "بعد التثبيت أعد الإعلان هنا ليصير الحكم reuse",
        ]
    if expose_lan is True and token is not True:
        verdict = "blocked"
        warnings.append(
            "مرفوض: تعريض واجهة محلية على الشبكة بلا توكن/رمز "
            "مرور — الافتراضي مغلق، والفتح بتوكن وقائمة أجهزة "
            "متصلة ظاهرة")
    elif expose_lan is True:
        warnings.append(
            "التعريض الشبكي مفتوح بتوكن: ربط كل الواجهات يعني "
            "أي جهاز بالشبكة يصل للباب — أغلقه عند الانتهاء، "
            "ونفق خارجي ليس تشفيرًا طرفًا لطرف بالضرورة")
    return {"present": rows, "verdict": verdict, "steps": steps,
            "expose_lan": expose_lan is True,
            "token": token is True,
            "warnings": warnings,
            "install": "لا تثبيت من الاستوديو — قرار مستقل للمستخدم"}


# كتالوج مسارات وسائط بنطاقات عتاد معلنة في مسح 2026-12-13:
# محادثة 3B على RAM ‏8GB بلا GPU، و8B على بطاقة 6GB، وصور/فيديو
# خفيف 6–8GB VRAM، وفيديو أثقل 12GB+. النطاقات إرشادية لا قياس.
LANE_CATALOG = (
    {"lane": "chat-3b", "modality": "text", "min_ram_gb": 8,
     "min_vram_gb": 0, "note": "محادثة بلا GPU"},
    {"lane": "chat-8b", "modality": "text", "min_ram_gb": 16,
     "min_vram_gb": 6, "note": "محادثة مريحة على بطاقة 6GB"},
    {"lane": "vision-chat", "modality": "image", "min_ram_gb": 16,
     "min_vram_gb": 8,
     "note": "نموذج رؤية يحتاج ملفًا مرافقًا (mmproj) يُنزَّل معه"},
    {"lane": "image-sdxl", "modality": "image", "min_ram_gb": 16,
     "min_vram_gb": 6, "note": "صور SDXL من 6–8GB VRAM"},
    {"lane": "image-flux", "modality": "image", "min_ram_gb": 32,
     "min_vram_gb": 8, "note": "صور FLUX من 8–10GB VRAM"},
    {"lane": "video-light", "modality": "video", "min_ram_gb": 16,
     "min_vram_gb": 6,
     "note": "فيديو خفيف (AnimateDiff/FramePack) من 6–8GB"},
    {"lane": "video-mid", "modality": "video", "min_ram_gb": 32,
     "min_vram_gb": 8, "note": "فيديو متوسط (Wan 1.3B) من 8–10GB"},
    {"lane": "video-heavy", "modality": "video", "min_ram_gb": 32,
     "min_vram_gb": 12, "note": "فيديو ثقيل (Wan 14B) من 12GB+"},
    {"lane": "music", "modality": "audio", "min_ram_gb": 16,
     "min_vram_gb": 6, "note": "موسيقى محلية من 6–8GB VRAM"},
    {"lane": "talking-character", "modality": "video",
     "min_ram_gb": 32, "min_vram_gb": 10,
     "note": "شخصية ناطقة من 10–12GB VRAM"},
)


def catalog_fit(ram_gb=None, vram_gb=None, modality=None):
    """كتالوج مسارات يعلّم الملاءمة قبل أي تنزيل (نمط مدير نماذج).

    الحكم لكل مسار: fits / cpu-possible / no / unknown — بلا
    عتاد معلن لا يُخترع حكم.
    """
    for label, value in (("RAM", ram_gb), ("VRAM", vram_gb)):
        if value is not None:
            _require_number(value, label, 0)
    modality = (modality.strip().lower()
                if isinstance(modality, str) else modality)
    if modality and modality not in MODALITIES:
        raise LocalAIError(
            "وسيط غير معروف: %s (المعروف: %s)"
            % (modality, ", ".join(MODALITIES)))
    rows = []
    for lane in LANE_CATALOG:
        if modality and lane["modality"] != modality:
            continue
        if ram_gb is None and vram_gb is None:
            verdict = "unknown"
        elif lane["min_vram_gb"] == 0:
            verdict = ("fits" if (ram_gb or 0) >= lane["min_ram_gb"]
                       else "no")
        elif (vram_gb or 0) >= lane["min_vram_gb"]:
            verdict = "fits"
        elif (ram_gb or 0) >= lane["min_ram_gb"] * 2:
            verdict = "cpu-possible"
        else:
            verdict = "no"
        rows.append(dict(lane, verdict=verdict))
    return {"lanes": rows,
            "fits": [r["lane"] for r in rows
                     if r["verdict"] == "fits"],
            "note": "نطاقات عتاد إرشادية من مسح معلن، لا قياس — "
                    "علّم الملاءمة قبل التنزيل لا بعده",
            "download": "لا تنزيل من الاستوديو — قرار مستقل للمستخدم"}


# نمط ميزانية ذاكرة من مسح all-uncensored-ai (2026-12-13):
# الميزانية ليست كل العتاد — سطح المكتب والبرامج تأكل أولًا،
# والسياق يُضبط لأكبر حجم يدخل لا للافتراضي الصغير، والتكميم
# ينزل درجة درجة عند الضيق بدل رفض النموذج كله.
QUANT_LADDER = ("q4_k_m", "q3_k_m", "iq3_m", "q2_k")
CONTEXT_LADDER = (65536, 32768, 16384, 8192)
LAWFUL_LOCAL_USE_GATE = (
    "بوابة الاستخدام المشروع: نموذج محلي لاستخدامك الشخصي "
    "المشروع على جهازك فقط — لا محتوى مخالف للقانون، ولا "
    "تجاوز لضوابط منصات، ولا خداع أو انتحال. تحقق من ترخيص "
    "النموذج قبل أي تنزيل؛ التنزيل والتثبيت بقرارك وحدك، "
    "والاستوديو لا ينزّل أوزانًا ولا يثبّت شيئًا تلقائيًا.")
DOWNLOAD_DECISION = (
    "لا تنزيل ولا تثبيت من الاستوديو — القرار والتنفيذ "
    "للمستخدم وحده بعد مراجعة المصدر والترخيص")


def memory_budget(ram_gb=None, vram_gb=None, desktop_gb=1.0):
    """ميزانية ذاكرة النموذج: VRAM ناقص سطح المكتب، أو 60% RAM.

    بلا عتاد معلن ترجع None — لا ميزانية مخترعة.
    """
    for label, value in (("RAM", ram_gb), ("VRAM", vram_gb),
                         ("سطح المكتب", desktop_gb)):
        if value is not None:
            _require_number(value, label, 0)
    if vram_gb:
        return {"budget_gb": round(max(vram_gb - desktop_gb, 0), 2),
                "basis": "VRAM %.1f ناقص %.1f لسطح المكتب"
                         % (vram_gb, desktop_gb), "device": "gpu"}
    if ram_gb:
        return {"budget_gb": round(ram_gb * 0.60, 2),
                "basis": "60%% من RAM %.1f بلا GPU" % ram_gb,
                "device": "cpu"}
    return {"budget_gb": None, "basis": "لا عتاد معلن",
            "device": "unknown"}


def budget_plan(params_b, ram_gb=None, vram_gb=None, disk_free_gb=None,
                desktop_gb=1.0):
    """خطة تكميم+سياق داخل الميزانية: أكبر سياق يدخل، ثم نزول.

    الحكم: fits (يدخل الميزانية) / slow (يدخل VRAM+نصف RAM
    جزئيًا على CPU) / no / unknown. تنزيل فوق 20GB يحتاج سؤالًا
    صريحًا دائمًا، والقرص يحتاج حجم الملف + 5GB فراغًا.
    لا تنزيل ولا تثبيت من الاستوديو — خطة فقط.
    """
    _require_number(params_b, "عدد المعلمات", 0, exclusive=True)
    if disk_free_gb is not None:
        _require_number(disk_free_gb, "القرص الحر", 0)
    budget = memory_budget(ram_gb, vram_gb, desktop_gb)
    if budget["budget_gb"] is None:
        return {"verdict": "unknown", "params_b": params_b,
                "budget": budget,
                "quant": None, "context": None,
                "needed_gb": None, "weights_gb": None,
                "disk_need_gb": None, "disk_ok": None,
                "ask_before_download": None,
                "note": "مرّر --ram-gb و/أو --vram-gb لخطة ميزانية",
                "lawful_use_gate": LAWFUL_LOCAL_USE_GATE,
                "download": DOWNLOAD_DECISION}
    limit = budget["budget_gb"]
    slow_limit = limit + (ram_gb or 0) / 2.0 if vram_gb else limit
    tried = []
    # الوعد: أكبر سياق يدخل أولًا، وداخله أفضل تكميم —
    # لا تكميم أعلى بسياق أصغر على حساب السياق.
    for context in CONTEXT_LADDER:
        for quant in QUANT_LADDER:
            est = estimate_memory(params_b, quant, context)
            need = round(est["total_gb"] * 1.10, 2)
            tried.append({"quant": quant, "context": context,
                          "needed_gb": need})
            if need <= limit or need <= slow_limit:
                verdict = "fits" if need <= limit else "slow"
                disk_need = round(est["weights_gb"] + 5, 2)
                return {
                    "verdict": verdict, "params_b": params_b,
                    "budget": budget,
                    "quant": quant, "context": context,
                    "needed_gb": need,
                    "weights_gb": est["weights_gb"],
                    "disk_need_gb": disk_need,
                    "disk_ok": (None if disk_free_gb is None
                                else disk_free_gb >= disk_need),
                    "ask_before_download": est["weights_gb"] > 20,
                    "note": ("يدخل الميزانية" if verdict == "fits"
                             else "يدخل جزئيًا على CPU — أبطأ"),
                    "lawful_use_gate": LAWFUL_LOCAL_USE_GATE,
                    "download": DOWNLOAD_DECISION,
                }
    smallest = estimate_memory(params_b, QUANT_LADDER[-1],
                               CONTEXT_LADDER[-1])
    disk_need = round(smallest["weights_gb"] + 5, 2)
    return {"verdict": "no", "params_b": params_b,
            "budget": budget, "tried": tried[-1:],
            "quant": None, "context": None,
            "needed_gb": tried[-1]["needed_gb"] if tried else None,
            "weights_gb": smallest["weights_gb"],
            "disk_need_gb": disk_need,
            "disk_ok": (None if disk_free_gb is None
                        else disk_free_gb >= disk_need),
            "ask_before_download": smallest["weights_gb"] > 20,
            "note": "لا تكميم في السلم يدخل الميزانية — نموذج أصغر",
            "lawful_use_gate": LAWFUL_LOCAL_USE_GATE,
            "download": DOWNLOAD_DECISION}


def local_model_selection_plan(
        params_b, ram_gb=None, vram_gb=None, disk_free_gb=None,
        desktop_gb=1.0, model_name=None, license_name=None,
        uncensored=False, lawful_personal_use=False,
        intended_use="personal-lawful"):
    """خطة اختيار نموذج محلي لاستخدام شخصي مشروع فقط.

    «مزال الرقابة» هنا وصف للنموذج الذي يختاره المستخدم لجهازه،
    لا إذن بمحتوى مخالف أو تجاوز منصات. عند إعلان نموذج مزال
    الرقابة يلزم إقرار صريح بالاستخدام الشخصي المشروع، وأي غرض
    آخر يغلق الخطة قبل حساب الاختيار. لا تنزيل ولا تثبيت هنا:
    الناتج حجم/تكميم/سياق/ذاكرة/قرص وتنبيه قبل تنزيل ضخم فقط.
    """
    model = {
        "name": (str(model_name).strip() if model_name
                 else "نموذج محلي غير مسمى"),
        "params_b": params_b,
        "uncensored": uncensored is True,
        "license": (str(license_name).strip() if license_name
                    else "غير معلن — تحقق من الترخيص قبل التنزيل"),
    }
    problems = []
    if type(uncensored) is not bool \
            or type(lawful_personal_use) is not bool:
        problems.append(
            "أعلام مزال رقابة/إقرار مشروع غير صريحة — "
            "نص «false» ليس False والخطة مغلقة")
    if str(intended_use or "").strip().lower() != "personal-lawful":
        problems.append(
            "الغرض المعلن ليس استخدامًا شخصيًا مشروعًا؛ "
            "الخطة مغلقة ولا تُستخدم لتجاوز ضوابط أو محتوى مخالف")
    if uncensored is True and lawful_personal_use is not True:
        problems.append(
            "نموذج مزال الرقابة يحتاج إقرارًا صريحًا "
            "--lawful-personal-use قبل خطة الاختيار")
    if problems:
        return {
            "verdict": "blocked", "model": model,
            "params_b": params_b, "budget": None,
            "quant": None, "context": None,
            "needed_gb": None, "weights_gb": None,
            "disk_need_gb": None, "disk_ok": None,
            "ask_before_download": None,
            "problems": problems,
            "note": "بوابة الاستخدام المشروع أغلقت الخطة",
            "lawful_use_gate": LAWFUL_LOCAL_USE_GATE,
            "download": DOWNLOAD_DECISION,
        }
    plan = budget_plan(
        params_b, ram_gb=ram_gb, vram_gb=vram_gb,
        disk_free_gb=disk_free_gb, desktop_gb=desktop_gb)
    plan["model"] = model
    plan["selection"] = {
        "params_b": params_b,
        "quant": plan.get("quant"),
        "context": plan.get("context"),
        "memory_budget_gb": plan["budget"]["budget_gb"],
        "needed_gb": plan.get("needed_gb"),
        "weights_gb": plan.get("weights_gb"),
        "disk_need_gb": plan.get("disk_need_gb"),
        "disk_ok": plan.get("disk_ok"),
        "ask_before_download": plan.get("ask_before_download"),
    }
    plan["problems"] = []
    return plan


# --- تحسين 2026-12-29 من منشور Locally Uncensored v3.1.9 ---
# سبب الجديد: مسح 13 ديسمبر غطّى خطة المحركات وكتالوج المسارات،
# لكن منشور 27 ديسمبر جرّب فعليًا معالج أول تشغيل وتنزيلات
# مكونات بأحجام معلنة ونموذجًا صغيرًا 1.7B على CPU — بوابات
# الإعداد والتنزيل والجودة والثقة لم تكن عندنا. لا وحدة منفصلة
# تُنشأ (أُزيلت الفكرة) ولا قديم يُزال لأن بوابات 13 ديسمبر حاكمة.
SETUP_ORDER = ("engine", "media", "chat-model", "docs")


def setup_wizard_gate(done=(), hardware_read=False):
    """معالج أول تشغيل مرتب: محرك ثم وسائط ثم نموذج ثم مستندات.

    قراءة العتاد قبل اقتراح أي نموذج، وخطوة بلا سابقتها تُرفض
    بدل إعداد نصف مكسور يصعب تشخيصه.
    """
    if not isinstance(done, (list, tuple)):
        return {"ok": False, "done": [], "next": SETUP_ORDER[0],
                "problems": ["خطوات منجزة قائمة صريحة — "
                             "النص ليس قائمة"]}
    done = tuple(s.strip().lower() if isinstance(s, str) else s
                 for s in done)
    unknown = [s for s in done if s not in SETUP_ORDER]
    problems = []
    if unknown:
        problems.append("خطوات إعداد غير معروفة: %s"
                        % ", ".join(unknown))
    for i, step in enumerate(SETUP_ORDER):
        if step in done and any(p not in done
                                for p in SETUP_ORDER[:i]):
            problems.append(
                "خطوة %s قبل سابقتها — الترتيب %s"
                % (step, " ← ".join(SETUP_ORDER)))
    if "chat-model" in done and hardware_read is not True:
        problems.append(
            "اختيار نموذج قبل قراءة العتاد — الاقتراح بلا عتاد "
            "مقروء تخمين")
    nxt = next((s for s in SETUP_ORDER if s not in done), None)
    return {"ok": not problems, "done": list(done),
            "next": nxt, "problems": problems}



def component_download_gate(name, download_gb, disk_free_gb=None,
                            license_known=False,
                            official_source=False, beta=False,
                            arabic_documented=False):
    """تنزيل مكوّن بحجم معلن قبل البدء لا مفاجأة أثناءه.

    الحجم والمساحة الإجمالية والترخيص والمصدر الرسمي تُعلن
    قبل أي تنزيل، وبيتا/عربية غير موثقة تُسمّى صراحة.
    """
    problems, warnings = [], []
    if not isinstance(name, str) or not name.strip():
        problems.append("اسم المكوّن غائب")
    if not _finite_number(download_gb) or download_gb <= 0:
        problems.append("حجم التنزيل غير معلن — لا تنزيل أعمى "
                        "(NaN/سالب مرفوض)")
    elif disk_free_gb is not None and (
            not _finite_number(disk_free_gb)
            or disk_free_gb < download_gb + 2):
        problems.append(
            "قرص حر %sGB لا يكفي تنزيل %.1fGB + هامش 2GB"
            % (disk_free_gb, download_gb))
    if license_known is not True:
        problems.append(
            "ترخيص المكوّن/النموذج غير معروف — كل نموذج بترخيصه، "
            "راجعه قبل أي استخدام تجاري")
    if official_source is not True:
        problems.append(
            "المصدر غير رسمي — التنزيل من صفحة إصدارات المشروع "
            "فقط لا روابط تعليقات")
    if beta is True:
        warnings.append("المكوّن بيتا — تجربة لا اعتماد إنتاج")
    elif type(beta) is not bool:
        problems.append("علم بيتا غير صريح فشل مغلق")
    if arabic_documented is not True:
        warnings.append(
            "دعم العربية غير موثق — ردّ عربي واحد لا يثبت جودة")
    return {"component": name, "ok": not problems,
            "download_gb": download_gb, "problems": problems,
            "warnings": warnings,
            "download": DOWNLOAD_DECISION}


def small_model_gate(params_b, purpose="chat",
                     arabic_measured=False):
    """نموذج أصغر من 7B للاختبار لا لشغل جاد، بعربية مقاسة.

    تجربة المنشور: 1.7B على CPU ردّ بالعربي ببطء وجودة متوسطة
    وهاشتاجات معطوبة — التشغيل يعمل والجودة شيء آخر.
    الغرض يُطبَّع حالة أحرف فلا يتسلل "Chat"، وغير المصنّف
    مرفوض لا يمر كأنه اختبار.
    """
    _require_number(params_b, "عدد المعلمات", 0, exclusive=True)
    purpose_norm = (purpose.strip().lower()
                    if isinstance(purpose, str) else None)
    problems, warnings = [], []
    if purpose_norm not in ("chat", "agent", "production",
                            "test"):
        problems.append(
            "غرض غير مصنّف %r — مرفوض فشلًا مغلقًا" % (purpose,))
    elif params_b < 7 and purpose_norm in (
            "chat", "agent", "production"):
        problems.append(
            "نموذج %.1fB أصغر من 7B: اختبار وتجربة فقط، لا شات "
            "أو وكيل جاد ولا خط نشر" % params_b)
    if arabic_measured is not True:
        warnings.append(
            "جودة العربية وسرعتها غير مقاستين عندنا — عينة عربية "
            "مقاسة قبل أي اعتماد")
    return {"params_b": params_b, "purpose": purpose_norm,
            "ok": not problems, "problems": problems,
            "warnings": warnings}


def installer_trust_gate(signed=False, official_releases=False,
                         sideload_apk=False, hash_verified=False):
    """ثقة مثبّت: غير موقّع أو APK جانبي يحتاج مصدرًا وبصمة.

    تحذير نظام التشغيل لا يُتجاوز بالنقر الأعمى؛ يُتحقق من
    المصدر الرسمي وبصمة الملف أولًا أو لا تثبيت.
    """
    problems, warnings = [], []
    if official_releases is not True:
        problems.append("المثبّت ليس من إصدارات المشروع الرسمية")
    if signed is not True and hash_verified is not True:
        problems.append(
            "مثبّت غير موقّع رقميًا وبلا بصمة متحقق منها — "
            "تحذير SmartScreen/النظام لا يُتجاوز قبل التحقق")
    elif signed is not True:
        warnings.append(
            "غير موقّع لكن بصمته متحقق منها من المصدر الرسمي")
    if sideload_apk is True:
        warnings.append(
            "APK خارج المتجر: مصدر رسمي وبصمة فقط، وصلاحياته "
            "تُفحص ساكنًا قبل التثبيت")
    elif type(sideload_apk) is not bool:
        problems.append("علم APK جانبي غير صريح فشل مغلق")
    return {"ok": not problems, "problems": problems,
            "warnings": warnings, "install": DOWNLOAD_DECISION}


def cloud_fallback_gate(paid=False, amount_approved=False,
                        egress_declared=False):
    """سحابة اختيارية مدفوعة لا تتسلل من وضع محلي مجاني.

    المحلي مجاني بلا حساب؛ أي سحابة خروج بيانات ومبلغ يحتاج
    موافقة صريحة على المبلغ والخدمة قبل أي رفع. أعلام نصية
    "false" لا تفتح شيئًا.
    """
    problems = []
    if type(paid) is not bool:
        problems.append(
            "علم مدفوع غير صريح — نص «false» ليس False")
    elif paid is True and amount_approved is not True:
        problems.append(
            "وضع سحابي مدفوع بلا موافقة صريحة على المبلغ والخدمة")
    if paid is True and egress_declared is not True:
        problems.append(
            "خروج الشغل لخادم غيرنا غير معلن — المحلي وحده "
            "يبقي البيانات على الجهاز")
    return {"ok": not problems, "paid": paid is True,
            "problems": problems}

# --- تحسين 2026-12-30 من منشور Edge0 ---
# سبب الجديد: ادعاء «35B في 1-2.5GB على 4 منصات» يخلط
# المعاملات الكلية بالنشطة وبصمة القرص بذاكرة العملية
# وطبقة التطبيقات بالمنصة المدعومة فعلًا — بوابات 29 ديسمبر
# لا تفك هذا الخلط. لا وحدة منفصلة ولا قديم يُزال.
def streaming_moe_claim_gate(total_params_b, active_params_b,
                             checkpoint_gb, ram_peak_gb,
                             process_gb=None, disk_free_gb=None,
                             ram_gb=None, preview=False,
                             arabic_measured=False):
    """ادعاء MoE متدفق: أربعة أرقام منفصلة لا رقم عنوان.

    الكلية للجودة والنشطة للسرعة، وبصمة القرص للتنزيل
    وذروة الذاكرة للتشغيل وذاكرة العملية للحكم الفعلي —
    غياب أيٍّ منها «لم أتحقق» لا صفرًا، والمعاينة لا إنتاج.
    """
    problems, warnings = [], []
    for label, value in (("المعاملات الكلية", total_params_b),
                         ("المعاملات النشطة", active_params_b),
                         ("بصمة القرص", checkpoint_gb),
                         ("ذروة الذاكرة", ram_peak_gb)):
        if not _finite_number(value) or value <= 0:
            problems.append("%s غير معلنة — ادعاء العنوان "
                            "وحده «لم أتحقق»" % label)
    if (_finite_number(total_params_b)
            and _finite_number(active_params_b)
            and active_params_b > total_params_b):
        problems.append("النشطة أكبر من الكلية — أرقام مخلوطة")
    if process_gb is None:
        warnings.append(
            "ذاكرة العملية الكلية غير معلنة — ذروة المخصص "
            "ليست ما يحمله الجهاز فعليًا")
    elif not _finite_number(process_gb) or process_gb <= 0:
        problems.append("ذاكرة عملية غير صالحة فشل مغلق")
    elif _finite_number(ram_gb) and process_gb > ram_gb * 0.6:
        problems.append(
            "ذاكرة العملية %.1fGB فوق 60%% من RAM %.1fGB — "
            "لا يصلح خطًا يوميًا" % (process_gb, ram_gb))
    if (_finite_number(checkpoint_gb)
            and _finite_number(disk_free_gb)
            and disk_free_gb < checkpoint_gb + 2):
        problems.append(
            "قرص حر %.1fGB لا يكفي بصمة %.1fGB + هامش 2GB "
            "مهما صغرت الذاكرة" % (disk_free_gb, checkpoint_gb))
    if preview is True:
        warnings.append("إصدار معاينة — تجربة لا اعتماد إنتاج")
    elif type(preview) is not bool:
        problems.append("علم معاينة غير صريح فشل مغلق")
    if arabic_measured is not True:
        warnings.append(
            "جودة العربية وسرعتها على عتادنا غير مقاستين — "
            "أرقام المنصة الغريبة لا تنتقل")
    return {"ok": not problems, "problems": problems,
            "warnings": warnings,
            "download": DOWNLOAD_DECISION}


def platform_support_gate(claimed=(), supported=(),
                          our_platform=None,
                          license_per_tier=False,
                          signed_release=False):
    """منصة مدعاة ليست منصة مدعومة، وترخيص فئة لا يعمم.

    طبقة تطبيقات مفتوحة لأربع منصات لا تعني محركًا يعمل
    عليها كلها؛ الحكم على منصتنا في قائمة الدعم الرسمية،
    وترخيص كل فئة نموذج يُقرأ وحده قبل أي استخدام تجاري.
    """
    problems, warnings = [], []
    for label, value in (("المدعاة", claimed),
                         ("المدعومة", supported)):
        if not isinstance(value, (list, tuple)):
            problems.append("قائمة المنصات %s ليست قائمة "
                            "صريحة" % label)
    claimed = tuple(str(c).strip().lower() for c in claimed) \
        if isinstance(claimed, (list, tuple)) else ()
    supported = tuple(str(s).strip().lower() for s in supported) \
        if isinstance(supported, (list, tuple)) else ()
    extra = [c for c in claimed if c not in supported]
    if extra:
        warnings.append(
            "منصات مدعاة بلا دعم رسمي موثق: %s — طبقة "
            "تطبيقات لا محرك يعمل" % ", ".join(extra))
    if not isinstance(our_platform, str) \
            or not our_platform.strip():
        problems.append("منصتنا غير مسماة — لا حكم بلا عتاد")
    elif our_platform.strip().lower() not in supported:
        problems.append(
            "منصتنا %s ليست في الدعم الرسمي %s — لا تنزيل "
            "ولا بناء خط عليها" % (our_platform,
                                   ", ".join(supported) or "∅"))
    if license_per_tier is not True:
        problems.append(
            "ترخيص فئة النموذج نفسها غير مقروء — ترخيص "
            "المستودع أو فئة أخرى لا يعمم تجاريًا")
    if signed_release is not True:
        warnings.append(
            "إصدار غير موقّع/خارج المتجر — مصدر رسمي وبصمة "
            "وفحص صلاحيات قبل أي تثبيت")
    return {"ok": not problems, "problems": problems,
            "warnings": warnings,
            "install": DOWNLOAD_DECISION}


def plan_local_ai_patterns(cfg=None):
    """ملخص يومي: بوابات الإعداد المحلي على وقائع المنشور."""
    return {
        "patterns": ["setup_wizard_gate",
                     "component_download_gate",
                     "small_model_gate", "installer_trust_gate",
                     "cloud_fallback_gate",
                     "streaming_moe_claim_gate",
                     "platform_support_gate"],
        "gates": [
            setup_wizard_gate(("engine", "media"), True),
            component_download_gate(
                "create-comfyui", 6.5, 20, False, True),
            small_model_gate(1.7, "chat", False),
            installer_trust_gate(False, True, False, False),
            cloud_fallback_gate(True, False, False),
            streaming_moe_claim_gate(
                35, 3, 23, 2.9, None, None, 7.8, True, False),
            platform_support_gate(
                ("ios", "macos", "android", "windows"),
                ("macos",), "linux", False, False),
        ],
        "rejected": ["تثبيت Locally Uncensored أو تنزيل نماذجه "
                     "تلقائيًا", "نموذج صغير لخط النشر",
                     "تجاوز تحذير مثبّت غير موقّع بلا بصمة",
                     "سحابة مدفوعة بلا موافقة مبلغ",
                     "«غير مقيّد» غرضًا أو رخصة",
                     "تنزيل بصمة 23GB لادعاء ذاكرة 2.5GB",
                     "بناء خط على منصة غير مدعومة رسميًا"],
        "paid": False, "network": False,
        "detail_ar": (
            "أنماط ذكاء محلي: إعداد مرتب بعتاد مقروء وتنزيل "
            "مكوّن بحجم وترخيص معلنين ونموذج <7B للاختبار "
            "فقط ومثبّت غير موقّع ببصمة وسحابة بموافقة مبلغ؛ "
            "بلا تثبيت ولا تنزيل ولا شبكة"),
    }
