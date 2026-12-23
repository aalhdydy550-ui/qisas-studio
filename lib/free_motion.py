# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""نظام فيديوهات حركة مجاني — طرق مشروعة فقط (2026-12-18).

طلب المستخدم نظام حركة مجانيًا و«الطرق الملتوية»؛ الملتوي مرفوض
صريحًا ولا يُنفَّذ هنا ولا في أي مكان: لا حسابات متعددة لحصد
الكريدت، لا كوكيز/جلسات، لا واجهات داخلية غير رسمية، لا إزالة
علامة مائية، لا تغيير منطقة/VPN للالتفاف، لا مواقع «مجاني بلا
تسجيل» مجهولة. المشروع فقط:

1. Google Flow (Veo 3.1 Lite): 50 كريدت/يوم بلا اشتراك، مقطع
   720p ‏4/6/8ث بـ10 كريدت = 5 مقاطع/يوم. جوجل لا تدّعي ملكية
   المخرجات؛ علامة SynthID غير مرئية دائمًا، والمرئية اختيارية
   عدا دول محددة. ذروة 14:00–17:00 UTC قد تحجب المجاني.
2. Dreamina (Seedance 2.0 Mini): ~120 كريدت/يوم (يختلف بالمنطقة)،
   5 كريدت/ثانية = 4 مقاطع 6ث. تحذير صريح: شروطها «استخدام
   خاص غير تجاري» عمومًا وتنزيل المجاني بعلامة مرئية — فهي
   للتجربة/المسودة، لا أساس خط الربح وحده.
3. Hugging Face Spaces (Wan/LTX مفتوحة الأوزان): حصة GPU مجانية
   صغيرة وطابور؛ Wan ‏Apache-2.0 نظيف تجاريًا لكن غير مضمون
   التوقيت، فاحتياطي لا أساسي.
4. محلي مفتوح (Wan 2.2 ‏Apache-2.0 / CogVideoX-2B ‏Apache-2.0 /
   FramePack): صفر كريدت للأبد لكن يحتاج GPU ‏(Wan 5B من ~8GB
   VRAM مع offload؛ FramePack من 6GB RTX). بيئتنا الحالية
   CPU فقط فغير عملي يوميًا — يُفعَّل تلقائيًا إن توفر GPU.

المجموع المشروع اليومي المضمون نسبيًا: 5 Flow + 4 Dreamina =
9 مقاطع، وحاجة الخط 3 فيديوهات/يوم — فائض لإعادة المحاولة.
الرجوع للصور الثابتة عند أي نفاد/فشل: النشر لا يتوقف أبدًا.
لا شبكة هنا: التوليد بحساب المستخدم في واجهة الخدمة الرسمية،
وهذه الوحدة تخطط وتحسب وتجهّز البرومبت وتفحص المقطع المستلم.
"""
import json
import math
import os

CHECKED = "2026-12-18"

PROVIDERS = {
    "flow_veo_lite": {
        "name_ar": "Google Flow — Veo 3.1 Lite",
        "kind": "official_free_tier",
        "daily_credits": 50,
        "credit_per_clip": 10,
        "clip_seconds": 8,
        "resolution": "720p",
        "commercial": "ok_no_ownership_claim",
        "watermark": "synthid_invisible",
        "monetized_line": True,
        "avoid_utc": "14:00-17:00",
        "note_ar": "الأساسي لخط الربح: 5 مقاطع/يوم مجانًا بلا اشتراك",
    },
    "dreamina_seedance_mini": {
        "name_ar": "Dreamina — Seedance 2.0 Mini",
        "kind": "official_free_tier",
        "daily_credits": 120,
        "credit_per_clip": 30,
        "clip_seconds": 6,
        "resolution": "720p",
        "commercial": "noncommercial_default_terms",
        "watermark": "visible_on_free",
        "monetized_line": False,
        "note_ar": "تجربة/مسودة: شروط غير تجارية عمومًا وعلامة مرئية",
    },
    "hf_spaces_wan": {
        "name_ar": "Hugging Face Spaces — Wan (Apache-2.0)",
        "kind": "open_weights_hosted_demo",
        "daily_credits": None,
        "credit_per_clip": None,
        "clip_seconds": 5,
        "resolution": "720p",
        "commercial": "apache_2_0",
        "watermark": "none",
        "monetized_line": True,
        "note_ar": "احتياطي: حصة GPU صغيرة وطابور، التوقيت غير مضمون",
    },
    "local_wan22": {
        "name_ar": "محلي — Wan 2.2 (Apache-2.0)",
        "kind": "open_weights_local",
        "daily_credits": None,
        "credit_per_clip": 0,
        "clip_seconds": 5,
        "resolution": "720p",
        "commercial": "apache_2_0",
        "watermark": "none",
        "monetized_line": True,
        "min_vram_gb": 8,
        "note_ar": "صفر كريدت للأبد إن توفر GPU ‏8GB+؛ CPU الحالي لا يكفي",
    },
}

# طرق ملتوية مرفوضة بالاسم — أي طلب لها يُرفض ولا يُنفَّذ.
BANNED_METHODS = (
    "multi_account_credit_farming", "cookie_session_abuse",
    "unofficial_internal_api", "watermark_removal",
    "region_evasion_vpn", "fake_no_signup_sites",
    "credit_generator", "account_creation_on_behalf",
)


# برومبت سلبي ثابت حرفيًا في كل برومبت حركة (مسح 2026-12-23):
# تشوه وجه/يد، أصابع زائدة، تغيير ملابس، نص/ترجمة/شعار/علامة.
NEGATIVE_PROMPT = (
    "Negative prompt: no deformed face, no deformed hands, "
    "no extra fingers, no costume change, no changing clothes, "
    "no text, no subtitles, no logo, no watermark.")

# حدود مرجع معلنة من عندنا (سياسة قبول، لا ادعاء عن مزود):
# تجاوزها أو غياب قياسها رفض مغلق قبل أي توليد.
REFERENCE_LIMITS = {
    "video": {"max_seconds": 10.0, "max_bytes": 50 * 1024 * 1024},
    "audio": {"max_seconds": 15.0, "max_bytes": 10 * 1024 * 1024},
}

# حالات تجارية مقبولة لخط الربح؛ أي غموض غيرها رفض مغلق.
COMMERCIAL_OK = ("ok_no_ownership_claim", "apache_2_0")


def negative_prompt_present(prompt):
    """فحص حرفي: البرومبت السلبي الثابت موجود كما هو؟"""
    return isinstance(prompt, str) and NEGATIVE_PROMPT in prompt


def with_negative_prompt(prompt):
    """ألحق البرومبت السلبي الثابت إن غاب؛ لا تكرار إن حضر."""
    text = str(prompt or "").strip()
    if negative_prompt_present(text):
        return text
    return (text + " " + NEGATIVE_PROMPT).strip()


def _valid_number(value, name, minimum=0):
    if isinstance(value, bool) \
            or type(value) not in (int, float) \
            or not math.isfinite(value) or value < minimum:
        raise ValueError("%s: رقم منتهٍ لا يقل عن %s"
                         % (name, minimum))
    return float(value)


def commercial_terms_gate(provider_id, monetized=True,
                          terms_verified=None,
                          commercial_status=None):
    """بوابة شروط تجارية رفضها مغلق قبل أي مسار توليد.

    خط الربح لا يقبل إلا حالة تجارية معروفة نظيفة وعلامة غير
    مرئية؛ مزود مجهول (مجمّع مثلًا) مرفوض حتى تُثبت شروطه
    كتابة (terms_verified=True مع حالة مقبولة صريحة). المسودة
    غير التجارية تمر موسومة، ولا تدخل خط الربح بهذا المرور.
    """
    provider = PROVIDERS.get(provider_id)
    if not monetized:
        return {"allowed": True, "provider": provider_id,
                "monetized_line": False, "draft_only": True,
                "detail_ar": "مسودة/تجربة فقط — لا خط ربح"}
    if terms_verified is False:
        return {"allowed": False, "provider": provider_id,
                "monetized_line": True,
                "detail_ar": "مرفوض: الشروط التجارية غير مثبتة"}
    if provider is None:
        ok = terms_verified is True \
            and commercial_status in COMMERCIAL_OK
        return {"allowed": bool(ok), "provider": provider_id,
                "monetized_line": True,
                "detail_ar": ("شروط مثبتة كتابة وحالة مقبولة"
                              if ok else
                              "مرفوض مغلقًا: مزود مجهول وشروطه "
                              "التجارية غير مثبتة كتابة")}
    ok = provider["commercial"] in COMMERCIAL_OK \
        and provider["watermark"] != "visible_on_free" \
        and provider["monetized_line"] is True
    return {"allowed": bool(ok), "provider": provider_id,
            "monetized_line": True,
            "commercial": provider["commercial"],
            "watermark": provider["watermark"],
            "detail_ar": ("شروط تجارية نظيفة لخط الربح" if ok
                          else "مرفوض لخط الربح: شروط غير تجارية "
                               "أو علامة مرئية — مسودة فقط")}


def planning_credits(provider_id, observed_daily_credits=None):
    """حصة التخطيط على الأسوأ: أقل حصة محتملة لا المعلنة.

    إن وُجدت قياسات حصة فعلية فالأسوأ أدناها؛ وبلا قياس
    نحتفظ احتياطي مقطع واحد من المعلن سياسةً داخلية معلنة
    (لا ادعاء أن المزود خفّض حصته)، فلا يُبنى الخط على الرقم
    التسويقي كاملًا.
    """
    provider = PROVIDERS[provider_id]
    declared = provider["daily_credits"]
    per_clip = provider["credit_per_clip"]
    if not declared or not per_clip:
        return {"provider": provider_id,
                "declared_daily_credits": declared,
                "planning_daily_credits": None,
                "planning_clips": None,
                "basis": "non_numeric_quota"}
    if observed_daily_credits is not None:
        values = observed_daily_credits \
            if isinstance(observed_daily_credits, (list, tuple)) \
            else [observed_daily_credits]
        if not values:
            raise ValueError("observed_daily_credits: قياس واحد "
                             "على الأقل أو None")
        worst = min(_valid_number(v, "observed_daily_credits")
                    for v in values)
        worst = min(worst, float(declared))
        basis = "lowest_observed_quota"
    else:
        worst = float(max(0, declared - per_clip))
        basis = "declared_minus_one_clip_reserve_policy"
    return {"provider": provider_id,
            "declared_daily_credits": declared,
            "planning_daily_credits": int(worst),
            "planning_clips": int(worst) // per_clip,
            "credit_per_clip": per_clip, "basis": basis}


def generation_quote(provider_id, clips=1, spent_credits=0,
                     observed_daily_credits=None, monetized=True,
                     terms_verified=None):
    """كلفة التوليد ظاهرة قبل تنفيذه، على حصة الأسوأ.

    الفاشل لا يُخصم (charged_on_failure=0 دائمًا)؛ الخصم
    عند النجاح المؤكد فقط عبر settle_generation.
    """
    if isinstance(clips, bool) or type(clips) is not int \
            or clips < 1:
        raise ValueError("clips: عدد صحيح موجب")
    spent = _valid_number(spent_credits, "spent_credits")
    provider = PROVIDERS.get(provider_id) or {}
    per_clip = provider.get("credit_per_clip")
    plan = planning_credits(provider_id, observed_daily_credits) \
        if provider else {"planning_daily_credits": None,
                          "planning_clips": None,
                          "basis": "unknown_provider"}
    gate = commercial_terms_gate(
        provider_id, monetized=monetized,
        terms_verified=terms_verified)
    cost = per_clip * clips if per_clip is not None else None
    planning = plan["planning_daily_credits"]
    remaining = (planning - spent) if planning is not None else None
    affordable = cost is not None and remaining is not None \
        and cost <= remaining
    return {"provider": provider_id, "clips": clips,
            "credit_per_clip": per_clip, "total_cost_credits": cost,
            "show_before_execution": True,
            "charged_on_failure": 0,
            "planning_daily_credits": planning,
            "planning_basis": plan["basis"],
            "spent_credits": spent,
            "remaining_before": remaining,
            "remaining_after_success": (
                remaining - cost if affordable else remaining),
            "commercial_gate": gate,
            "allowed": bool(gate["allowed"] and affordable),
            "detail_ar": ("كلفة %s كريدت ظاهرة قبل التنفيذ؛ "
                          "الفاشل لا يُخصم" % cost
                          if cost is not None else
                          "حصة غير رقمية — لا كلفة كريدت محسوبة")}


def settle_generation(quote, succeeded):
    """سوِّ توليدًا: الخصم عند نجاح مؤكد (True حرفيًا) فقط."""
    if not isinstance(quote, dict) \
            or "total_cost_credits" not in quote:
        raise ValueError("quote: عرض كلفة من generation_quote")
    cost = quote["total_cost_credits"] or 0
    charged = cost if succeeded is True else 0
    remaining = quote.get("remaining_before")
    return {"charged_credits": charged,
            "succeeded": succeeded is True,
            "remaining_after": (remaining - charged
                                if remaining is not None else None),
            "detail_ar": ("خُصم عند النجاح المؤكد" if charged
                          else "لا خصم — فشل أو نجاح غير مؤكد")}


class DailyCreditCounter:
    """عدّاد متبقٍ يومي ظاهر قبل جلسة الإنتاج.

    التخطيط على الأسوأ، والعرض قبل التنفيذ، والتسوية لا
    تخصم الفاشل ولا العرض نفسه مرتين.
    """

    def __init__(self, provider_id, observed_daily_credits=None,
                 monetized=True):
        self.provider_id = provider_id
        self.observed = observed_daily_credits
        self.monetized = monetized
        self.spent_credits = 0
        self._settled = set()

    def remaining(self):
        plan = planning_credits(self.provider_id, self.observed)
        planning = plan["planning_daily_credits"]
        return {"provider": self.provider_id,
                "planning_daily_credits": planning,
                "planning_basis": plan["basis"],
                "spent_credits": self.spent_credits,
                "remaining_credits": (
                    planning - self.spent_credits
                    if planning is not None else None)}

    def quote(self, clips=1):
        return generation_quote(
            self.provider_id, clips=clips,
            spent_credits=self.spent_credits,
            observed_daily_credits=self.observed,
            monetized=self.monetized)

    def settle(self, quote, succeeded):
        if id(quote) in self._settled:
            raise ValueError("quote: سُوّي من قبل — لا خصم مكرر")
        self._settled.add(id(quote))
        result = settle_generation(quote, succeeded)
        self.spent_credits += result["charged_credits"]
        result["spent_credits"] = self.spent_credits
        result["remaining_credits"] = \
            self.remaining()["remaining_credits"]
        return result


def check_reference(kind, seconds=None, size_bytes=None, path=None):
    """مرجع فيديو/صوت بحدود معلنة؛ التجاوز أو الغموض رفض مغلق."""
    limits = REFERENCE_LIMITS.get(kind)
    if limits is None:
        return {"ok": False, "kind": kind, "reason": "unknown_kind",
                "limits": dict(REFERENCE_LIMITS),
                "detail_ar": "مرفوض: نوع مرجع غير معلن الحدود"}
    problems = []
    if seconds is None:
        problems.append("مدة المرجع غير مقاسة")
    else:
        try:
            seconds = _valid_number(seconds, "seconds")
        except ValueError:
            problems.append("مدة مرجع غير صالحة")
            seconds = None
        if seconds is not None and seconds > limits["max_seconds"]:
            problems.append("مدة %.1fث فوق حد %.0fث"
                            % (seconds, limits["max_seconds"]))
    if path is not None:
        full = os.path.expanduser(str(path))
        if not os.path.isfile(full):
            problems.append("ملف المرجع غير موجود")
        elif size_bytes is None:
            size_bytes = os.path.getsize(full)
    if size_bytes is None:
        problems.append("حجم المرجع غير مقاس")
    else:
        try:
            size_bytes = _valid_number(size_bytes, "size_bytes")
        except ValueError:
            problems.append("حجم مرجع غير صالح")
            size_bytes = None
        if size_bytes is not None \
                and size_bytes > limits["max_bytes"]:
            problems.append("حجم %d بايت فوق حد %d"
                            % (size_bytes, limits["max_bytes"]))
    return {"ok": not problems, "kind": kind,
            "seconds": seconds, "size_bytes": size_bytes,
            "limits": dict(limits), "problems": problems,
            "detail_ar": ("مرجع داخل الحدود المعلنة"
                          if not problems else
                          "مرفوض مغلقًا: " + "؛ ".join(problems))}


def asset_location_check(path, install_dirs=(), home=None):
    """أصول خارج مجلد التثبيت: داخل home/workspace فقط.

    أصل داخل مجلد أداة مثبّتة يموت مع ترقيتها/إزالتها فيُرفض؛
    وخارج الـhome أصلًا يُرفض أيضًا — لا مسار اعتباطي.
    """
    if not path or not str(path).strip():
        return {"ok": False, "path": path, "reason": "empty_path"}
    full = os.path.realpath(os.path.expanduser(str(path)))
    home_dir = os.path.realpath(os.path.expanduser(
        home or "~"))
    for install in install_dirs or ():
        root = os.path.realpath(os.path.expanduser(str(install)))
        if full == root or full.startswith(root + os.sep):
            return {"ok": False, "path": full,
                    "reason": "inside_install_dir",
                    "install_dir": root,
                    "detail_ar": "مرفوض: أصل داخل مجلد تثبيت "
                                 "أداة — انقله إلى home/workspace"}
    if full != home_dir \
            and not full.startswith(home_dir + os.sep):
        return {"ok": False, "path": full,
                "reason": "outside_home_workspace",
                "detail_ar": "مرفوض: الأصول في home/workspace فقط"}
    return {"ok": True, "path": full, "reason": "home_workspace",
            "detail_ar": "أصل في home/workspace ينجو من ترقية "
                         "الأدوات"}


def validate_asset_paths(paths, install_dirs=(), home=None):
    checks = [asset_location_check(p, install_dirs, home)
              for p in (paths or [])]
    return {"ok": all(c["ok"] for c in checks), "checks": checks,
            "rejected": [c["path"] for c in checks if not c["ok"]]}


def throughput_report(samples, device, conditions):
    """ذروة مقابل مستدام منفصلين، بجهاز القياس وشروطه.

    التخطيط على المستدام (الوسيط) لا الذروة التسويقية؛
    قياس بلا جهاز/شروط مرفوض فلا رقم بلا سياق.
    """
    if not str(device or "").strip() \
            or not str(conditions or "").strip():
        raise ValueError("device/conditions: جهاز القياس وشروطه "
                         "لازمان — لا رقم بلا سياق")
    values = [_valid_number(s, "sample", minimum=0)
              for s in (samples or [])]
    values = [v for v in values if v > 0]
    if not values:
        raise ValueError("samples: قياسات موجبة لازمة")
    ordered = sorted(values)
    mid = len(ordered) // 2
    sustained = ordered[mid] if len(ordered) % 2 else \
        (ordered[mid - 1] + ordered[mid]) / 2
    peak = max(values)
    return {"device": str(device).strip(),
            "conditions": str(conditions).strip(),
            "samples": len(values), "peak_rate": peak,
            "sustained_rate": sustained,
            "planning_rate": sustained,
            "peak_to_sustained_ratio": round(peak / sustained, 3)}


def resource_accounting(total_size_gb, active_size_gb,
                        actual_memory_gb, throughput_samples,
                        device, conditions,
                        available_memory_gb=None):
    """فصل حجم/نشط/ذاكرة فعلية — ثلاثة أرقام لا رقم واحد.

    الحجم الكلي على القرص، والنشط لكل خطوة، والذاكرة
    الفعلية المقاسة وقت التشغيل؛ الحكم بالفعلية مقابل
    المتاح، والتخطيط بالمستدام لا الذروة.
    """
    total = _valid_number(total_size_gb, "total_size_gb")
    active = _valid_number(active_size_gb, "active_size_gb")
    actual = _valid_number(actual_memory_gb, "actual_memory_gb")
    if active > total:
        raise ValueError("active_size_gb: النشط لا يتجاوز الكلي")
    report = throughput_report(throughput_samples, device,
                               conditions)
    available = None
    if available_memory_gb is not None:
        available = _valid_number(available_memory_gb,
                                  "available_memory_gb")
    return {"total_size_gb": total, "active_size_gb": active,
            "actual_memory_gb": actual,
            "available_memory_gb": available,
            "fits_actual_memory": (
                actual <= available if available is not None
                else None),
            "memory_headroom_gb": (
                round(available - actual, 3)
                if available is not None else None),
            "throughput": report,
            "detail_ar": "حجم ونشط وذاكرة فعلية منفصلة؛ الحكم "
                         "بالفعلية والتخطيط بالمستدام لا الذروة"}


def reject_banned(method):
    """رفض صريح لأي طريقة ملتوية؛ المشروع فقط يمر."""
    if str(method).strip().lower() in BANNED_METHODS:
        return {"allowed": False, "method": method,
                "detail_ar": "مرفوض: طريقة ملتوية لا تُنفَّذ — "
                             "المشروع فقط (طبقة مجانية رسمية أو "
                             "أوزان مفتوحة محلية)"}
    return {"allowed": True, "method": method}


def clips_per_day(provider_id):
    p = PROVIDERS[provider_id]
    if not p["daily_credits"] or not p["credit_per_clip"]:
        return None  # حصة غير رقمية (طابور/GPU محلي)
    return p["daily_credits"] // p["credit_per_clip"]


def daily_capacity(observed_daily_credits=None):
    """السعة المشروعة اليومية بالأرقام مقابل حاجة الخط.

    المعلن وحده لا يُخطط عليه: worst_case_* على أقل حصة
    محتملة (أدنى قياس فعلي أو احتياطي مقطع من المعلن).
    """
    flow = clips_per_day("flow_veo_lite")
    dreamina = clips_per_day("dreamina_seedance_mini")
    observed = observed_daily_credits \
        if isinstance(observed_daily_credits, dict) else {}
    flow_worst = planning_credits(
        "flow_veo_lite", observed.get("flow_veo_lite"))
    dreamina_worst = planning_credits(
        "dreamina_seedance_mini",
        observed.get("dreamina_seedance_mini"))
    return {"flow_clips": flow, "dreamina_clips": dreamina,
            "total_numeric_clips": flow + dreamina,
            "monetized_line_clips": flow,
            "worst_case_flow_clips": flow_worst["planning_clips"],
            "worst_case_dreamina_clips":
                dreamina_worst["planning_clips"],
            "worst_case_total_clips":
                flow_worst["planning_clips"]
                + dreamina_worst["planning_clips"],
            "planning_basis": "worst_case_lowest_quota",
            "line_need_per_day": 3,
            "surplus_for_retries": flow + dreamina - 3,
            "checked": CHECKED, "paid": False}


def route(clips_needed=3, monetized=True, gpu_vram_gb=0,
          spent=None, observed_daily_credits=None):
    """توزيع مقاطع اليوم على المشروع فقط، بترتيب أمان الربح.

    خط الربح: Flow أولًا (لا ادعاء ملكية)، ثم HF Wan، ثم محلي
    إن وُجد GPU، وDreamina أخيرًا وموسومًا غير تجاري. أي نقص
    يُغطّى بصور ثابتة صراحة — لا دفع ولا التفاف. السقوف على
    الأسوأ (أقل حصة محتملة) لا المعلن، وبوابة الشروط
    التجارية مغلقة قبل إدخال أي مزود في خط الربح.
    """
    if isinstance(clips_needed, bool) \
            or type(clips_needed) not in (int, float) \
            or not math.isfinite(clips_needed) or clips_needed < 0:
        raise ValueError("عدد المقاطع رقم غير سالب")
    clips_needed = int(clips_needed)
    spent = spent if isinstance(spent, dict) else {}
    order = ["flow_veo_lite", "hf_spaces_wan"]
    if gpu_vram_gb and gpu_vram_gb >= 8:
        order.insert(0, "local_wan22")
    if not monetized:
        order.append("dreamina_seedance_mini")
    observed = observed_daily_credits \
        if isinstance(observed_daily_credits, dict) else {}
    worst_case_caps = {}
    plan, remaining = [], clips_needed
    for pid in order:
        if remaining <= 0:
            break
        if monetized and not commercial_terms_gate(
                pid, monetized=True)["allowed"]:
            continue  # رفض مغلق: لا يدخل خط الربح أصلًا
        cap = planning_credits(
            pid, observed.get(pid))["planning_clips"]
        worst_case_caps[pid] = cap
        used = spent.get(pid, 0)
        if cap is None:
            take = remaining if pid == "local_wan22" else min(
                remaining, 1)  # HF: مقطع واحد احتياطي واقعي
        else:
            take = min(remaining, max(0, cap - used))
        if take:
            plan.append({"provider": pid, "clips": take,
                         "commercial": PROVIDERS[pid]["commercial"],
                         "watermark": PROVIDERS[pid]["watermark"]})
            remaining -= take
    if monetized and remaining > 0:
        # Dreamina لا يدخل خط الربح افتراضيًا؛ الثابت أأمن
        plan.append({"provider": "still_fallback",
                     "clips": remaining,
                     "detail_ar": "صور ثابتة — Dreamina المجاني "
                                  "غير تجاري الشروط فلا يُفرض "
                                  "على خط الربح"})
        remaining = 0
    return {"plan": plan, "clips_needed": clips_needed,
            "uncovered": remaining, "paid": False,
            "planning_basis": "worst_case_lowest_quota",
            "worst_case_caps": worst_case_caps,
            "banned_methods_rejected": list(BANNED_METHODS)}


def prompt_pack(scene_ar, provider_id="flow_veo_lite",
                seconds=None, monetized=True, spent_credits=0,
                observed_daily_credits=None, start_frame=None,
                end_frame=None):
    """حزمة لصق فورية للواجهة الرسمية: برومبت + إعدادات.

    كل برومبت حركة يحمل البرومبت السلبي الثابت حرفيًا،
    وكلفة التوليد ظاهرة قبل التنفيذ على حصة الأسوأ، وبوابة
    الشروط التجارية مرفقة رفضها مغلق لخط الربح.
    """
    p = PROVIDERS[provider_id]
    seconds = seconds or p["clip_seconds"]
    prompt = with_negative_prompt(
        "Vertical 9:16 cinematic shot, %s. Same characters and "
        "costumes throughout, realistic faces, shallow depth of "
        "field, slow subtle camera push-in, natural character "
        "motion, %d seconds."
        % (str(scene_ar).strip().rstrip("."), seconds))
    return {"provider": provider_id, "prompt": prompt,
            "negative_prompt": NEGATIVE_PROMPT,
            "settings_ar": "9:16 عمودي — %s — %d ثوانٍ — %s"
                           % (p["resolution"], seconds,
                              p["name_ar"]),
            "commercial": p["commercial"],
            "watermark": p["watermark"],
            "commercial_gate": commercial_terms_gate(
                provider_id, monetized=monetized),
            "cost_quote": generation_quote(
                provider_id, clips=1,
                spent_credits=spent_credits,
                observed_daily_credits=observed_daily_credits,
                monetized=monetized),
            "reference_limits": {
                k: dict(v) for k, v in REFERENCE_LIMITS.items()},
            "start_frame": start_frame, "end_frame": end_frame}


def check_clip(path, min_seconds=3.0, expect_vertical=True):
    """فحص مقطع مستلم قبل تركيبه: وجود/مدة/اتجاه (ffprobe)."""
    if not path or not os.path.isfile(os.path.expanduser(str(path))):
        return {"ok": False, "reason": "missing_file",
                "detail_ar": "صور ثابتة — لا ملف مقطع بعد"}
    import subprocess
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, text=True, errors="replace", timeout=30)
        data = json.loads(out.stdout or "{}")
    except Exception as e:
        return {"ok": False, "reason": "probe_failed",
                "detail_ar": "صور ثابتة — تعذر فحص المقطع (%s)" % e}
    streams = data.get("streams") or []
    video = next((s for s in streams
                  if s.get("codec_type") == "video"), {})
    duration = float((data.get("format") or {}).get("duration")
                     or video.get("duration") or 0)
    width, height = video.get("width") or 0, video.get("height") or 0
    problems = []
    if duration < min_seconds:
        problems.append("مدة %.1fث أقل من %.0fث" % (duration,
                                                     min_seconds))
    if expect_vertical and height <= width:
        problems.append("ليس عموديًا %dx%d" % (width, height))
    return {"ok": not problems, "duration": round(duration, 2),
            "width": width, "height": height,
            "problems": problems,
            "detail_ar": "مقطع حركة صالح للتركيب" if not problems
                         else "صور ثابتة — " + "؛ ".join(problems)}


def plan_free_motion(cfg=None, clips_needed=3, gpu_vram_gb=0):
    """خطة اليوم الكاملة لخط daily: سعة + توزيع + رجوع صريح."""
    motion_cfg = {}
    if isinstance(cfg, dict) and isinstance(cfg.get("motion"), dict):
        motion_cfg = cfg["motion"]
    if motion_cfg.get("enabled", True) is False:
        return {"mode": "still", "fallback": True,
                "reason": "motion_disabled", "paid": False,
                "detail_ar": "صور ثابتة — الحركة معطّلة"}
    monetized = motion_cfg.get("monetized_line", True)
    r = route(clips_needed=clips_needed, monetized=bool(monetized),
              gpu_vram_gb=gpu_vram_gb)
    cap = daily_capacity()
    return {"mode": "free_motion", "fallback": False, "paid": False,
            "capacity": cap, "route": r,
            "detail_ar": "حركة مجانية مشروعة: Flow ‏%d + Dreamina "
                         "‏%d = %d مقطعًا/يوم معلنًا مقابل حاجة "
                         "%d، والتخطيط على الأسوأ %d؛ خط الربح "
                         "على Flow أولًا، وDreamina تجربة لشروطه "
                         "غير التجارية، والرجوع ثابت عند أي فشل"
                         % (cap["flow_clips"], cap["dreamina_clips"],
                            cap["total_numeric_clips"],
                            cap["line_need_per_day"],
                            cap["worst_case_total_clips"])}


# --- مسح GitHub المشروع (2026-12-18): نماذج مفتوحة فقط ---
# قراءة ساكنة للصفحات العامة؛ لا تنزيل أوزان ولا تشغيل كود خارجي
# ولا نسخ. مشاريع تجاوز الكريدت/الكوكيز مرفوضة بالاسم في
# BANNED_METHODS أعلاه ولا تدخل هذا الكتالوج أصلًا.
GITHUB_PROJECTS = {
    "wan22": {"repo": "Wan-Video/Wan2.2", "code_license": "Apache-2.0",
              "weights_license": "Apache-2.0", "min_vram_gb": 24,
              "gguf_vram_gb": 4, "mode": "t2v_i2v",
              "verdict": "adopt_first_when_gpu"},
    "cogvideox_2b": {"repo": "THUDM/CogVideo", "code_license": "Apache-2.0",
                     "weights_license": "Apache-2.0", "min_vram_gb": 4,
                     "mode": "t2v", "verdict": "lightest_apache"},
    "mochi1": {"repo": "genmoai/models", "code_license": "Apache-2.0",
               "weights_license": "Apache-2.0", "min_vram_gb": 20,
               "mode": "t2v_480p", "verdict": "permissive_heavy"},
    "framepack": {"repo": "lllyasviel/FramePack",
                  "code_license": "Apache-2.0",
                  "weights_license": "check_upstream_hunyuan",
                  "min_vram_gb": 6, "mode": "i2v_long_sections",
                  "verdict": "best_low_vram_i2v_verify_weights"},
    "ltx": {"repo": "Lightricks/LTX-Video", "code_license": "Apache-2.0",
            "weights_license": "community_free_under_10m_revenue",
            "min_vram_gb": 8, "mode": "t2v_i2v_audio",
            "verdict": "fast_conditional_license"},
    "hunyuan15": {"repo": "Tencent-Hunyuan/HunyuanVideo-1.5",
                  "code_license": "tencent_community",
                  "weights_license": "tencent_community_territory_limits",
                  "min_vram_gb": 14, "mode": "t2v_i2v_1080p",
                  "verdict": "quality_conditional_license"},
    "skyreels_v2": {"repo": "SkyworkAI/SkyReels-V2",
                    "code_license": "skywork_community",
                    "weights_license": "skywork_community",
                    "min_vram_gb": 15, "mode": "i2v_diffusion_forcing",
                    "verdict": "extension_pattern_conditional"},
    "open_sora2": {"repo": "hpcaitech/Open-Sora",
                   "code_license": "Apache-2.0",
                   "weights_license": "Apache-2.0", "min_vram_gb": 53,
                   "mode": "t2v_i2v", "verdict": "datacenter_only"},
    "animatediff": {"repo": "guoyww/AnimateDiff",
                    "code_license": "Apache-2.0",
                    "weights_license": "depends_on_base_checkpoint",
                    "min_vram_gb": 8, "mode": "motion_module",
                    "verdict": "pattern_only_check_base"},
    "comfyui_workflows": {"repo": "Thefrizzy1/The_frizzy1-Workflows",
                          "code_license": "MIT",
                          "weights_license": "per_model",
                          "min_vram_gb": 4, "mode": "gguf_workflows",
                          "verdict": "manifest_audit_pattern"},
}


def github_fit(gpu_vram_gb=0, monetized=True):
    """أي مشروع GitHub يناسب عتادنا وخط الربح — بلا تشغيل خارجي.

    بيئتنا CPU فقط (0GB): لا شيء محلي يعمل يوميًا بصدق، فيبقى
    Flow الرسمي أساسيًا. عند توفر GPU تُرتَّب المشاريع بترخيص
    الأوزان أولًا (Apache نظيف قبل المشروط) ثم VRAM.
    """
    clean = {"Apache-2.0"}
    rows = []
    for pid, p in GITHUB_PROJECTS.items():
        fits = gpu_vram_gb >= min(p["min_vram_gb"],
                                   p.get("gguf_vram_gb",
                                         p["min_vram_gb"]))
        license_clean = p["weights_license"] in clean
        rows.append({"project": pid, "repo": p["repo"],
                     "fits_hardware": bool(fits),
                     "weights_license": p["weights_license"],
                     "license_clean_for_monetized": license_clean,
                     "usable_now": bool(fits and (
                         license_clean or not monetized)),
                     "verdict": p["verdict"]})
    rows.sort(key=lambda r: (not r["usable_now"],
                             not r["license_clean_for_monetized"]))
    return {"gpu_vram_gb": gpu_vram_gb, "projects": rows,
            "usable_now": [r["project"] for r in rows
                           if r["usable_now"]],
            "detail_ar": ("لا مشروع محلي يعمل على CPU الحالي؛ "
                          "Flow الرسمي يبقى الأساسي"
                          if not gpu_vram_gb else
                          "مشاريع تناسب العتاد مرتبة بنظافة "
                          "الترخيص أولًا"),
            "banned_methods_rejected": list(BANNED_METHODS)}


def workflow_manifest_audit(workflow_models, manifest_models,
                            install_dirs=(), home=None):
    """نمط ComfyUI workflows: كل ملف يحمّله الـworkflow معلن.

    يمنع «workflow يعمل عند صاحبه فقط»: أي نموذج غير معلن في
    المانيفست أو معلن غير مستخدم يظهر صراحة قبل أي تشغيل.
    ومسارات الأصول المعلنة تُفحص موقعًا: داخل مجلد تثبيت
    أداة أو خارج home/workspace رفض صريح (تنجو من الترقية
    الأصول في الـhome فقط).
    """
    wf = {str(m).strip() for m in (workflow_models or []) if str(m).strip()}
    mf = {str(m).strip() for m in (manifest_models or []) if str(m).strip()}
    asset_paths = [m for m in sorted(mf) if "/" in m]
    locations = validate_asset_paths(asset_paths, install_dirs,
                                     home)
    ok = wf == mf and locations["ok"]
    return {"ok": ok, "undeclared": sorted(wf - mf),
            "unused_declared": sorted(mf - wf),
            "rejected_asset_paths": locations["rejected"],
            "asset_location_checks": locations["checks"],
            "detail_ar": ("مانيفست مطابق وأصوله في home/workspace"
                          if ok else
                          "مانيفست ناقص/زائد أو أصل داخل مجلد "
                          "تثبيت — لا تشغيل قبل إعلانه كاملًا "
                          "ونقل الأصول إلى home/workspace")}


def section_plan(total_seconds=6, section_seconds=1.2):
    """نمط FramePack/SkyReels: توليد بمقاطع متتابعة ثابتة السياق.

    يقسم المقطع لأقسام قصيرة بمرساة إطار أخير لكل قسم، فيثبت
    الاستهلاك مهما طال المقطع؛ تنفيذ محلي مستقبلي فقط.
    """
    if total_seconds <= 0 or section_seconds <= 0:
        raise ValueError("مدد موجبة فقط")
    n = math.ceil(total_seconds / section_seconds)
    return {"sections": n, "section_seconds": section_seconds,
            "anchor": "last_frame_of_previous_section",
            "constant_context": True}


# --- العتاد الآخر (2026-12-18): ما ينفع فعلًا بلا تجاوز ---
# قياس بيئتنا: VM ‏4 أنوية CPU و~7.8GB RAM وبلا GPU — لا يمكن
# «إضافة» GPU لها من هنا. هواتف المستخدم (Infinix Smart 5 /
# Vivo V2131 / Oppo realme 5) أضعف بكثير من نماذج فيديو
# diffusion. المشروع القابل للتطبيق: GPU سحابي مجاني رسمي
# بحسابه هو، تفاعليًا وضمن الحصة — لا حسابات متعددة لمضاعفة
# الحصة، لا تجاوز مهلة الخمول بأتمتة، لا تشغيل خلفي مخالف.
BANNED_METHODS = BANNED_METHODS + (
    "idle_timeout_bypass_automation",
    "multi_account_quota_multiplication",
)

HARDWARE_OPTIONS = {
    "current_vm": {
        "name_ar": "بيئتنا الحالية (VM)",
        "gpu": None, "vram_gb": 0, "quota_ar": "دائم",
        "verdict": "cpu_only_no_local_video_model",
        "his_step": False,
        "note_ar": "4 أنوية و~7.8GB RAM مقاسة؛ تركيب/كابشن فقط",
    },
    "user_phones": {
        "name_ar": "هواتف المستخدم الثلاثة",
        "gpu": "mobile_weak", "vram_gb": 0, "quota_ar": "دائم",
        "verdict": "too_weak_for_video_diffusion",
        "his_step": False,
        "note_ar": "ذاكرة مشتركة صغيرة؛ لا نموذج فيديو يعمل بصدق",
    },
    "kaggle_t4x2": {
        "name_ar": "Kaggle Notebooks — ‏2×T4",
        "gpu": "NVIDIA T4 x2", "vram_gb": 16,
        "quota_ar": "~30 ساعة GPU/أسبوع، جلسة حتى 12 ساعة",
        "verdict": "best_free_hardware_his_account",
        "his_step": True,
        "note_ar": "حصة معلنة؛ يحتاج حسابه وتوثيق هاتف؛ "
                   "CogVideoX-2B/Wan GGUF يعملان على T4 واحدة",
    },
    "colab_t4": {
        "name_ar": "Google Colab المجاني — T4",
        "gpu": "NVIDIA T4", "vram_gb": 16,
        "quota_ar": "حصة غير معلنة، جلسة حتى 12 ساعة، "
                    "توقف عند الخمول",
        "verdict": "usable_interactive_only",
        "his_step": True,
        "note_ar": "بحساب جوجل نفسه تفاعليًا؛ أتمتة تجاوز "
                   "الخمول مخالفة ومرفوضة",
    },
    "hf_zerogpu": {
        "name_ar": "Hugging Face ZeroGPU",
        "gpu": "RTX Pro 6000 (نصف بطاقة)", "vram_gb": 48,
        "quota_ar": "5 دقائق GPU/يوم للحساب المجاني",
        "verdict": "strong_but_quota_too_small_daily",
        "his_step": True,
        "note_ar": "عتاد قوي لكن 5 دقائق لا تكفي خطًا يوميًا؛ "
                   "مقطع تجريبي أحيانًا",
    },
}


def detect_hardware():
    """قياس عتادنا الفعلي الآن — لا افتراضات."""
    import shutil
    ram_gb = None
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    ram_gb = round(
                        int(line.split()[1]) / 1048576, 1)
                    break
    except OSError:
        pass
    gpu, vram_gb = None, 0
    smi = shutil.which("nvidia-smi")
    if smi:
        import subprocess
        try:
            out = subprocess.run(
                [smi, "--query-gpu=name,memory.total",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, errors="replace", timeout=10)
            first = (out.stdout or "").strip().splitlines()
            if first:
                name, _, mem = first[0].rpartition(",")
                gpu = name.strip()
                vram_gb = round(int(mem.strip()) / 1024, 1)
        except Exception:
            gpu, vram_gb = None, 0
    return {"cpu_cores": os.cpu_count(), "ram_gb": ram_gb,
            "gpu": gpu, "vram_gb": vram_gb,
            "local_video_model_usable": bool(vram_gb >= 4),
            "detail_ar": ("GPU محلي صالح لنماذج الحركة"
                          if vram_gb >= 4 else
                          "لا GPU محلي — التركيب هنا والتوليد "
                          "على Flow/Kaggle بحسابه")}


def hardware_plan():
    """حكم كل عتاد آخر + أي نموذج نظيف يعمل عليه."""
    rows = []
    for hid, h in HARDWARE_OPTIONS.items():
        fit = github_fit(gpu_vram_gb=h["vram_gb"],
                         monetized=True)
        rows.append({"hardware": hid, "name_ar": h["name_ar"],
                     "gpu": h["gpu"], "vram_gb": h["vram_gb"],
                     "quota_ar": h["quota_ar"],
                     "verdict": h["verdict"],
                     "his_step": h["his_step"],
                     "note_ar": h["note_ar"],
                     "clean_models_fit": fit["usable_now"]})
    return {"options": rows, "detected": detect_hardware(),
            "recommended": "kaggle_t4x2",
            "detail_ar": "الأفضل مشروعًا: Kaggle ‏2×T4 بحصة "
                         "~30 ساعة/أسبوع بحسابه وتوثيق هاتفه؛ "
                         "Colab T4 بديل تفاعلي؛ ZeroGPU حصته "
                         "5 دقائق/يوم لا تكفي يوميًا؛ هواتفه "
                         "وبيئتنا بلا GPU صالح. Flow يبقى "
                         "أساسي الخط اليومي حتى يُجرَّب Kaggle",
            "banned_methods_rejected": list(BANNED_METHODS)}
