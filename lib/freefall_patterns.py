# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط Freefall المشروعة المبنية من الصفر (2026-12-19).

المصدر: منشور فيسبوك عن وكيل صوت وشاشة مفتوح المصدر لـmacOS
(بديل Skydive): تحكم صوتي/نصي، نقر وكتابة وتنقل، بث الشاشة
والصوت، تنفيذ متعدد الخطوات، نماذج متعددة
(Claude/GPT/Gemini/محلي)، تكامل Claude Code/Codex/Cursor،
أنماط تحكم، بدء التنفيذ أثناء الكلام، نموذج سريع للأحكام
السريعة ونموذج كبير للتخطيط فقط.

المبني هنا أنماط قرار/تخطيط فقط داخل الاستوديو، بلا أمر جديد
(تجميد 212 أمرًا) وبلا شبكة وبلا تنفيذ فعلي على أي جهاز:
موجّه نموذج سريع/كبير، خطة تنفيذ متدفق أثناء الإدخال، أنماط
تحكم ببوابة موافقة fail-closed، اختيار نموذج حسب
المهمة/التكلفة/الخصوصية (محلي أولًا للأسرار)، ومانيفست جلسة
شاشة/صوت بلا حفظ محتوى حساس. تكامل أدوات التطوير يبقى
«هدف تخطيط» مسمّى في الخطة، لا تشغيلًا ولا جلسة خارجية.

المرفوض بالاسم في الكود (REJECTED):
- التحكم الفعلي في جهاز المستخدم/النقر التلقائي خارج المتصفح
  المعتمد (device_control / auto_click_outside_approved_browser)
- كوكيز/جلسات (cookies_sessions)
- إرسال شاشة/صوت لخدمة خارجية بلا موافقة صريحة
  (screen_audio_external_without_consent)
- تجاوز موافقات (approval_bypass)
"""
import hashlib
import math

CHECKED = "2026-12-19"

REJECTED = (
    "device_control",
    "auto_click_outside_approved_browser",
    "cookies_sessions",
    "screen_audio_external_without_consent",
    "approval_bypass",
)

# أنماط التحكم: مراقبة (قراءة/اقتراح فقط)، مساعدة (مسودات
# وخطوات آمنة قابلة للتراجع)، تنفيذ بموافقة (لا خطوة مؤثرة
# بلا موافقة صريحة على هذه الخطوة بعينها).
CONTROL_MODES = {
    "monitor": {
        "name_ar": "مراقبة",
        "may_execute": False,
        "may_start_safe_steps": False,
        "requires_approval_for": "كل شيء؛ لا تنفيذ أصلًا",
    },
    "assist": {
        "name_ar": "مساعدة",
        "may_execute": False,
        "may_start_safe_steps": True,  # مسودات/قراءة/تحضير فقط
        "requires_approval_for": "أي خطوة مؤثرة أو غير قابلة للتراجع",
    },
    "execute_with_approval": {
        "name_ar": "تنفيذ بموافقة",
        "may_execute": True,
        "may_start_safe_steps": True,
        "requires_approval_for": "كل خطوة خطرة/مؤثرة، موافقة لكل خطوة",
    },
}

# طبقات نماذج نسبية بلا أسعار مخترعة: التكلفة مرتبة لا أرقام.
MODEL_TIERS = {
    "fast_local": {
        "name_ar": "نموذج سريع محلي",
        "role": "quick_judgment",
        "cost_tier": 0,
        "privacy": "local",
        "use_ar": "أحكام سريعة: تصنيف، بوابات، فرز، تحقق شكلي",
    },
    "fast_cloud": {
        "name_ar": "نموذج سريع سحابي",
        "role": "quick_judgment",
        "cost_tier": 1,
        "privacy": "external",
        "use_ar": "أحكام سريعة غير حساسة عند غياب المحلي",
    },
    "big_planner": {
        "name_ar": "نموذج كبير للتخطيط",
        "role": "planning_only",
        "cost_tier": 3,
        "privacy": "external",
        "use_ar": "تخطيط متعدد الخطوات فقط؛ لا أحكام سريعة متكررة",
    },
    "big_local": {
        "name_ar": "نموذج كبير محلي",
        "role": "planning_only",
        "cost_tier": 0,
        "privacy": "local",
        "use_ar": "تخطيط حساس بلا خروج من الجهاز إن توفر",
    },
}

# أهداف تكامل مسمّاة كوجهات خطة فقط — لا تشغيل ولا جلسات.
PLAN_TARGETS = ("claude_code", "codex", "cursor", "studio_daily")

_SAFE_KINDS = ("read", "classify", "draft", "summarize", "prepare",
               "check", "plan")
_DANGEROUS_KINDS = ("send", "publish", "delete", "pay", "click",
                    "type_into_app", "navigate_device", "share_screen",
                    "share_audio", "execute_code", "change_settings")
_SECRET_MARKERS = ("password", "token", "secret", "api_key", "apikey",
                   "كلمة السر", "كلمة سر", "توكن", "مفتاح")


def _norm(value):
    return str(value or "").strip().lower()


def contains_secret_marker(text=""):
    """كشف شكلي لوجود سر في الإدخال — بلا إعادة النص نفسه."""
    t = _norm(text)
    return any(m in t for m in _SECRET_MARKERS)


def route_judgment(task_kind="classify", complexity=1, stakes="low",
                   steps=1):
    """موجّه سريع/كبير: الحكم السريع محلي، والكبير للتخطيط فقط.

    النموذج الكبير لا يُستدعى لحكم سريع متكرر؛ يُستدعى حين
    المهمة تخطيطًا متعدد الخطوات أو معقدًا عالي الرهان.
    """
    kind = _norm(task_kind) or "classify"
    for _v in (complexity, steps):
        if isinstance(_v, bool) or not isinstance(_v, (int, float)) or not math.isfinite(_v):
            raise ValueError("complexity/steps must be finite numbers")
    complexity = max(1, int(complexity)); steps = max(1, int(steps))
    stakes = _norm(stakes) or "low"
    planning = (kind in ("plan", "planning", "multi_step")
                or steps >= 3 or complexity >= 4
                or (stakes == "high" and complexity >= 3))
    if planning:
        return {
            "tier": "big_planner", "role": "planning_only",
            "reason_ar": "مهمة تخطيط/متعددة الخطوات: النموذج الكبير للتخطيط فقط، ثم أحكام التنفيذ للسريع",
            "fast_for_execution_checks": True,
        }
    return {
        "tier": "fast_local", "role": "quick_judgment",
        "reason_ar": "حكم سريع بسيط: نموذج سريع محلي، بلا استدعاء الكبير",
        "fast_for_execution_checks": True,
    }


def select_model(task_kind="classify", sensitivity="normal",
                 budget_tier=1, local_available=True,
                 big_local_available=False, complexity=1, steps=1,
                 stakes="low"):
    """اختيار نموذج حسب المهمة/التكلفة/الخصوصية.

    الأسرار محلي أولًا دائمًا: إن غاب المحلي فالنتيجة إيقاف
    fail-closed لا خروج لخدمة خارجية. التكلفة سقف طبقة: لا
    ترقية لطبقة أغلى من الميزانية بلا قرار صريح خارج هذه الدالة.
    """
    sensitivity = _norm(sensitivity) or "normal"
    route = route_judgment(task_kind, complexity, stakes, steps)
    want_big = route["tier"] == "big_planner"
    secret = sensitivity in ("secret", "high", "sensitive")
    if secret:
        if want_big and big_local_available is True:
            tier = "big_local"
        elif local_available is True:
            # تخطيط حساس بلا كبير محلي: سريع محلي للفرز،
            # والتخطيط الكبير ينتظر — لا يخرج السر.
            tier = "fast_local"
        else:
            return {
                "ok": False, "tier": None, "route": route,
                "reason_ar": "محتوى حساس وبلا نموذج محلي: إيقاف fail-closed، لا إرسال خارجي",
                "rejected": list(REJECTED),
            }
        return {
            "ok": True, "tier": tier, "route": route,
            "privacy": "local",
            "planning_deferred": bool(want_big and tier == "fast_local"),
            "reason_ar": "حساس: محلي أولًا، ولا خروج من الجهاز",
            "rejected": list(REJECTED),
        }
    tier = route["tier"]
    if tier == "fast_local" and local_available is not True:
        tier = "fast_cloud"
    if isinstance(budget_tier, bool) or not isinstance(budget_tier, (int, float)) or not math.isfinite(budget_tier):
        raise ValueError("budget_tier must be a finite number")
    if MODEL_TIERS[tier]["cost_tier"] > max(0, int(budget_tier)):
        # فوق الميزانية: نزول للسريع المحلي/السحابي وتصغير
        # المهمة، لا تجاوز صامت للسقف.
        tier = "fast_local" if local_available is True else "fast_cloud"
        return {
            "ok": True, "tier": tier, "route": route,
            "privacy": MODEL_TIERS[tier]["privacy"],
            "downgraded_for_budget": True,
            "reason_ar": "الطبقة المطلوبة فوق سقف التكلفة: نزول للسريع وتصغير المهمة، لا تجاوز صامت",
            "rejected": list(REJECTED),
        }
    return {
        "ok": True, "tier": tier, "route": route,
        "privacy": MODEL_TIERS[tier]["privacy"],
        "downgraded_for_budget": False,
        "reason_ar": MODEL_TIERS[tier]["use_ar"],
        "rejected": list(REJECTED),
    }


def classify_step(step):
    """تصنيف خطوة: آمنة (قراءة/مسودة) أم خطرة (مؤثرة/خارجية).

    المجهول خطر افتراضيًا — fail-closed لا متفائل.
    """
    if isinstance(step, dict):
        kind = _norm(step.get("kind") or step.get("action"))
        label = str(step.get("label") or step.get("name") or kind)
    else:
        kind = _norm(step)
        label = str(step)
    if kind in _SAFE_KINDS:
        risk = "safe"
    elif kind in _DANGEROUS_KINDS:
        risk = "dangerous"
    else:
        risk = "dangerous"  # مجهول = خطر حتى يُصنّف صراحة
    return {"kind": kind or "unknown", "label": label, "risk": risk}


def approval_gate(mode="assist", step=None, approved=False,
                  input_complete=False, external_consent=False):
    """بوابة موافقة fail-closed حسب نمط التحكم وخطورة الخطوة.

    - مراقبة: لا تنفيذ لأي خطوة.
    - مساعدة: آمنة فقط (مسودة/قراءة)؛ الخطرة تنتظر موافقة
      واكتمال الإدخال معًا.
    - تنفيذ بموافقة: الخطرة تحتاج موافقة صريحة لهذه الخطوة
      واكتمال الإدخال؛ مشاركة شاشة/صوت تحتاج أيضًا موافقة
      خارجية صريحة منفصلة. لا موافقة عامة تُورَّث.
    """
    mode = _norm(mode) or "assist"
    if mode not in CONTROL_MODES:
        return {"ok": False, "decision": "blocked_unknown_mode",
                "reason_ar": "نمط تحكم مجهول: إيقاف fail-closed",
                "rejected": list(REJECTED)}
    info = classify_step(step if step is not None else "unknown")
    base = {"mode": mode, "step": info, "rejected": list(REJECTED)}
    if mode == "monitor":
        return dict(base, ok=False, decision="observe_only",
                    reason_ar="نمط مراقبة: اقتراح فقط، لا تنفيذ")
    if info["risk"] == "safe":
        return dict(base, ok=True, decision="may_start_early",
                    reason_ar="خطوة آمنة قابلة للتراجع: تبدأ مبكرًا حتى أثناء الكلام")
    # خطرة من هنا
    if info["kind"] in ("share_screen", "share_audio") \
            and external_consent is not True:
        return dict(base, ok=False, decision="needs_external_consent",
                    reason_ar="مشاركة شاشة/صوت لخدمة خارجية بلا موافقة صريحة: مرفوضة")
    if input_complete is not True:
        return dict(base, ok=False, decision="wait_input_complete",
                    reason_ar="خطوة خطرة أثناء إدخال غير مكتمل: تنتظر اكتمال الكلام/النص")
    if mode == "assist":
        return dict(base, ok=False, decision="needs_approval",
                    reason_ar="نمط مساعدة لا ينفّذ خطرة: تحتاج موافقة ونمط تنفيذ بموافقة")
    if approved is not True:
        return dict(base, ok=False, decision="needs_approval",
                    reason_ar="خطوة خطرة بلا موافقة صريحة لهذه الخطوة: إيقاف fail-closed")
    return dict(base, ok=True, decision="approved_to_execute",
                reason_ar="موافقة صريحة + إدخال مكتمل: مسموحة ضمن المتصفح/المسار المعتمد فقط")


def streaming_execution_plan(steps, mode="assist", input_complete=False,
                             approved_steps=(), external_consent=False):
    """خطة تنفيذ متدفق أثناء الإدخال (يبدأ أثناء الكلام).

    الآمن يبدأ مبكرًا (تحضير/مسودة/فحص)، والخطر ينتظر اكتمال
    الإدخال ثم موافقته الخاصة. approved_steps أسماء/أنواع
    خطوات وافق عليها المستخدم بعينها — لا موافقة شاملة.
    """
    approved = {_norm(s) for s in (approved_steps or ())}
    early, waiting, blocked = [], [], []
    for raw in (steps or ()):
        info = classify_step(raw)
        gate = approval_gate(
            mode=mode, step=raw, input_complete=input_complete,
            external_consent=external_consent,
            approved=(info["kind"] in approved
                      or _norm(info["label"]) in approved))
        entry = dict(info, decision=gate["decision"],
                     reason_ar=gate["reason_ar"])
        if gate["decision"] == "may_start_early":
            early.append(entry)
        elif gate["decision"] == "approved_to_execute":
            waiting.append(dict(entry, ready=True))
        elif gate["decision"] in ("wait_input_complete",
                                  "needs_approval"):
            waiting.append(dict(entry, ready=False))
        else:
            blocked.append(entry)
    return {
        "mode": _norm(mode) or "assist",
        "input_complete": input_complete is True,
        "start_early": early,
        "wait_for_complete_or_approval": waiting,
        "blocked": blocked,
        "rejected": list(REJECTED),
        "detail_ar": (
            "يبدأ مبكرًا %d خطوة آمنة، وينتظر %d خطرة اكتمال "
            "الإدخال/الموافقة، ومحظور %d"
            % (len(early), len(waiting), len(blocked))),
    }


def session_manifest(session_label="daily", mode="assist",
                     screen=False, audio=False,
                     external_consent=False, sensitivity="normal",
                     transcript_text=""):
    """مانيفست جلسة شاشة/صوت بلا حفظ محتوى حساس.

    يُحفظ وصف الجلسة فقط: بصمة قصيرة للعنوان، النمط، هل
    الشاشة/الصوت مفعّلان، والموافقة الخارجية. لا نص مفرّغ،
    لا إطارات، لا صوت خام، ولا أي محتوى حساس في المانيفست.
    تفعيل شاشة/صوت نحو خدمة خارجية بلا موافقة صريحة مرفوض.
    """
    mode = _norm(mode) or "assist"
    if mode not in CONTROL_MODES:
        raise ValueError("unknown control mode: %s" % mode)
    label = str(session_label or "daily").strip() or "daily"
    secret = (_norm(sensitivity) in ("secret", "high", "sensitive")
              or contains_secret_marker(transcript_text))
    external = screen is True or audio is True
    allowed_external = bool(external and external_consent is True
                            and not secret)
    return {
        "session_fingerprint": hashlib.sha256(
            label.encode("utf-8")).hexdigest()[:12],
        "mode": mode,
        "screen_enabled": screen is True,
        "audio_enabled": audio is True,
        "external_send_allowed": allowed_external,
        "external_blocked_reason_ar": (
            None if not external or allowed_external else
            "شاشة/صوت نحو الخارج بلا موافقة صريحة أو بمحتوى حساس: مرفوض"),
        "sensitive_detected": bool(secret),
        "content_stored": False,
        "retention_ar": "لا حفظ: لا نص مفرّغ ولا إطارات ولا صوت خام؛ وصف جلسة فقط",
        "checked": CHECKED,
        "rejected": list(REJECTED),
    }


def plan_freefall_patterns(cfg=None, mode="assist",
                           task_kind="multi_step", sensitivity="normal",
                           partial_input="", input_complete=False,
                           steps=("classify", "draft", "publish"),
                           approved_steps=(), external_consent=False,
                           screen=False, audio=False,
                           local_available=True,
                           big_local_available=False, budget_tier=3,
                           plan_target="studio_daily"):
    """خطة اليوم الجاهزة للوصل في daily (بلا أمر جديد، بلا شبكة).

    تجمع: موجّه سريع/كبير + اختيار نموذج (محلي أولًا للأسرار)
    + خطة متدفقة أثناء الإدخال + مانيفست جلسة بلا محتوى.
    الإدخال الجزئي لا يُعاد في الخرج إن حمل علامة سر؛ يُكتفى
    بعلم الحساسية. التنفيذ الفعلي على الجهاز خارج النطاق.
    """
    cfg = cfg or {}
    mode = _norm(cfg.get("freefall_mode", mode)) or "assist"
    if mode not in CONTROL_MODES:
        mode = "assist"  # إعداد مجهول يرجع لمساعدة، لا تنفيذ
    target = _norm(plan_target) or "studio_daily"
    if target not in PLAN_TARGETS:
        target = "studio_daily"
    secret = (_norm(sensitivity) in ("secret", "high", "sensitive")
              or contains_secret_marker(partial_input))
    effective_sensitivity = "secret" if secret else _norm(sensitivity)
    model = select_model(
        task_kind=task_kind, sensitivity=effective_sensitivity,
        budget_tier=budget_tier, local_available=local_available,
        big_local_available=big_local_available,
        steps=max(1, len(list(steps or ()))) )
    stream = streaming_execution_plan(
        steps, mode=mode, input_complete=input_complete,
        approved_steps=approved_steps,
        external_consent=external_consent)
    manifest = session_manifest(
        session_label="studio-daily", mode=mode, screen=screen,
        audio=audio, external_consent=external_consent,
        sensitivity=effective_sensitivity,
        transcript_text=partial_input)
    return {
        "paid": False, "network": False, "device_control": False,
        "mode": mode, "plan_target": target,
        "model": model, "stream": stream, "manifest": manifest,
        "sensitive_detected": bool(secret),
        "input_complete": input_complete is True,
        "rejected": list(REJECTED),
        "detail_ar": (
            "أنماط Freefall (%s): نموذج %s، %s؛ "
            "الكبير للتخطيط فقط والسريع المحلي للأحكام، "
            "وبلا تحكم جهاز ولا إرسال شاشة/صوت بلا موافقة صريحة"
            % (CONTROL_MODES[mode]["name_ar"],
               model.get("tier") or "موقوف fail-closed",
               stream["detail_ar"])),
    }
