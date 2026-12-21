# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""منصة تنسيق وكلاء داخل الاستوديو (2026-12-21).

بأمر المستخدم «نفذ هذه المنصة داخل الاستوديو» بعد تثبيت
BotArk v0.23.0 وفحصه: المنصة منسق إنتاج (غرف وكلاء،
تسليم بالأدوار، موافقات، ملفات) لا محرك فيديو. هنا
تُنفَّذ فكرتها العامة من الصفر داخل خطنا اليومي، بلا
نسخ كود وبلا تشغيل كودها وبلا حسابات مربوطة:

1. غرفة إنتاج بأدوار ثابتة لخط القصة اليومي: هوك،
   احتفاظ/إيقاع، مشاهد، صوت وكابشن، مراجعة، نشر —
   لكل دور مدخلات ومخرجات معلنة وبوابة موافقة.
2. جدولة مهام بتبعيات: دفعات متوازية بلا دورات،
   وسقف توازٍ، وتسليم بعقد (handoff) لا رسائل حرة:
   المخرج يطابق عقد الدور التالي وإلا يُرفض التسليم.
3. سجل حسابات المنصات الثماني في النسخة المثبتة
   بحالة صريحة: غير مربوطة، والربط الآمن الوحيد
   تسجيل دخول المستخدم بنفسه في نافذة المنصة
   الرسمية — الكوكيز والتوكنات والاستيراد الجماعي
   وauto-OTP مرفوضة بالاسم، ومفتاح Gemini في
   الخزنة لا يُستخرج ولا يُنسخ لأي منصة.
4. بوابات موافقة fail-closed: نشر/إنفاق/ربط حساب/
   حذف لا تمر بلا موافقة صريحة is True، و429 توقف
   صلب بلا تبديل مزوّد، وإعادة محاولة بسقف.
5. بيان حتمي بلا أسرار لحالة الغرفة.

المرفوض بالاسم في REJECTED.
"""
import json

from lib import strict as _strict

CHECKED = "2026-12-21"
SOURCE = "BotArk v0.23.0 installed and inspected locally"

# أدوار غرفة إنتاج القصة اليومية: عقد كل دور مدخلات
# ومخرجات، وبوابته إن كان فعله لا يمر بلا موافقة.
ROLES = {
    "hook": {
        "label_ar": "الهوك",
        "inputs": ["story_brief"],
        "outputs": ["hook_text", "second_beat"],
        "gate": None},
    "retention": {
        "label_ar": "الاحتفاظ والإيقاع",
        "inputs": ["hook_text", "script"],
        "outputs": ["pacing_plan", "first_10s_facts"],
        "gate": None},
    "scenes": {
        "label_ar": "المشاهد",
        "inputs": ["script", "pacing_plan"],
        "outputs": ["scene_plan", "motion_prompts"],
        "gate": None},
    "voice_caption": {
        "label_ar": "الصوت والكابشن",
        "inputs": ["script"],
        "outputs": ["narration_audio", "caption_timing"],
        "gate": None},
    "review": {
        "label_ar": "المراجعة قبل النشر",
        "inputs": ["scene_plan", "caption_timing",
                   "hook_text"],
        "outputs": ["review_verdict"],
        "gate": None},
    "publish": {
        "label_ar": "النشر",
        "inputs": ["review_verdict", "final_video"],
        "outputs": ["publish_receipt"],
        "gate": "publish_approval"},
}

# مهام الغرفة الافتراضية وتبعياتها (أسماء مهام لا أدوار).
DEFAULT_TASKS = (
    {"task": "hook", "role": "hook", "needs": []},
    {"task": "script", "role": "retention",
     "needs": ["hook"]},
    {"task": "scenes", "role": "scenes",
     "needs": ["script"]},
    {"task": "voice", "role": "voice_caption",
     "needs": ["script"]},
    {"task": "assemble", "role": "scenes",
     "needs": ["scenes", "voice"]},
    {"task": "review", "role": "review",
     "needs": ["assemble"]},
    {"task": "publish", "role": "publish",
     "needs": ["review"]},
)

# منصات النسخة المثبتة v0.23.0 كما فُحصت محليًا.
# الحالة الافتراضية غير مربوطة؛ لا ربط إلا بدخول
# المستخدم نفسه في نافذة المنصة الرسمية.
PLATFORMS = {
    "meta_muse": {"label": "Meta Muse",
                  "note_ar": "دخول رسمي بيده فقط"},
    "gemini_web": {"label": "Gemini Web",
                   "note_ar": "دخول رسمي بيده فقط"},
    "google_antigravity": {"label": "Google Antigravity",
                           "note_ar": "دخول رسمي بيده فقط"},
    "gemini_api_key": {
        "label": "Gemini API Key",
        "note_ar": "مربوط أصلًا بـMuse عبر الخزنة؛ "
                   "المفتاح لا يُستخرج ولا يُنسخ، وإن "
                   "أراده هنا يدخله بنفسه"},
    "chatgpt_dot": {"label": "ChatGPT Dot",
                    "note_ar": "دخول رسمي بيده فقط"},
    "grok_bot": {"label": "Grok Bot",
                 "note_ar": "يتطلب Ultra أو Premium؛ "
                            "لا اشتراك بلا قرار مبلغ صريح"},
    "hark": {"label": "Hark",
             "note_ar": "دخول رسمي بيده فقط"},
    "hermes": {"label": "Hermes",
               "note_ar": "غير مثبت محليًا ولا خادم مكتشف"},
}

CONNECT_METHODS_OK = ("official_login_by_user",)
CONNECT_METHODS_REJECTED = (
    "session_cookies", "pasted_tokens", "bulk_import",
    "auto_otp", "extract_vault_key", "agent_created_account",
)

GATED_ACTIONS = {
    "publish": "publish_approval",
    "spend": "amount_approval",
    "connect_account": "user_login_step",
    "delete": "delete_approval",
    "send_message_as_user": "send_approval",
}

REJECTED = [
    "session_cookies", "pasted_tokens", "bulk_import",
    "auto_otp", "extract_vault_key",
    "agent_created_account", "provider_switch_on_429",
    "unbounded_retry", "free_form_handoff_without_contract",
    "publish_without_approval", "spend_without_amount",
    "copying_platform_code",
]

MAX_PARALLEL = 3
MAX_RETRIES = 2


def role_contract(role):
    """عقد دور؛ المجهول مرفوض fail-closed."""
    key = _strict.require_choice(role, list(ROLES), "role")
    entry = dict(ROLES[key])
    entry["role"] = key
    entry["inputs"] = list(entry["inputs"])
    entry["outputs"] = list(entry["outputs"])
    return entry


def schedule_tasks(tasks=None, max_parallel=MAX_PARALLEL):
    """دفعات متوازية بتبعيات، بلا دورات وبلا مهمة مجهولة.

    يرجع دفعات مرتبة: كل دفعة مهام تبعياتها في دفعات
    سابقة، بسقف توازٍ؛ الدورة أو التبعية المجهولة خطأ.
    """
    raw = list(DEFAULT_TASKS if tasks is None else tasks)
    if not raw:
        raise ValueError("tasks_empty")
    cap = _strict.require_int(max_parallel, "max_parallel",
                              min=1)
    by_name = {}
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("task_not_dict")
        name = item.get("task")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("task_name_missing")
        if name in by_name:
            raise ValueError("task_duplicate:%s" % name)
        role_contract(item.get("role"))
        needs = item.get("needs") or []
        if not isinstance(needs, (list, tuple)):
            raise ValueError("task_needs_not_list")
        by_name[name] = {"task": name, "role": item["role"],
                         "needs": list(needs)}
    for item in by_name.values():
        for need in item["needs"]:
            if need not in by_name:
                raise ValueError("task_need_unknown:%s" % need)
    batches = []
    done = set()
    remaining = dict(by_name)
    while remaining:
        ready = sorted(
            name for name, item in remaining.items()
            if all(n in done for n in item["needs"]))
        if not ready:
            raise ValueError("task_cycle")
        batch = ready[:cap]
        batches.append([dict(by_name[n]) for n in batch])
        done.update(batch)
        for name in batch:
            del remaining[name]
    return {"batches": batches,
            "task_count": len(by_name),
            "max_parallel": cap}


def handoff(from_role, to_role, payload_keys):
    """تسليم بعقد: مفاتيح الحمولة يجب أن تغطي مدخلات
    الدور التالي من مخرجات الدور السابق، بلا مفاتيح
    سرية الشكل."""
    src = role_contract(from_role)
    dst = role_contract(to_role)
    if not isinstance(payload_keys, (list, tuple)):
        raise ValueError("payload_keys_not_list")
    keys = [str(k) for k in payload_keys]
    secret_like = [k for k in keys if any(
        s in k.lower() for s in
        ("token", "cookie", "password", "secret", "otp"))]
    missing = [k for k in dst["inputs"]
               if k in src["outputs"] and k not in keys]
    return {
        "from": src["role"], "to": dst["role"],
        "accepted": not missing and not secret_like,
        "missing": missing,
        "secret_like_keys": secret_like,
        "gate": dst["gate"],
    }


def account_gate(platform, method, user_logged_in=None):
    """بوابة ربط حساب: رسمي وبيده فقط، وإلا مرفوض."""
    key = _strict.require_choice(
        platform, list(PLATFORMS), "platform")
    reasons = []
    if method in CONNECT_METHODS_REJECTED:
        reasons.append("method_rejected:%s" % method)
    elif method not in CONNECT_METHODS_OK:
        reasons.append("method_unknown")
    if user_logged_in is not True:
        reasons.append("user_login_step_required")
    return {
        "platform": key,
        "label": PLATFORMS[key]["label"],
        "connected": not reasons,
        "method": method if isinstance(method, str) else "",
        "blocked_reasons": reasons,
        "note_ar": PLATFORMS[key]["note_ar"],
    }


def action_gate(action, approved=None, amount_usd=None):
    """بوابة فعل حساس fail-closed بموافقة is True فقط."""
    key = _strict.require_choice(
        action, list(GATED_ACTIONS), "action")
    reasons = []
    if approved is not True:
        reasons.append(GATED_ACTIONS[key] + "_required")
    amount = None
    if key == "spend":
        if amount_usd is None:
            reasons.append("amount_required")
        else:
            amount = _strict.require_number(
                amount_usd, "amount_usd", min=0)
    return {
        "action": key,
        "allowed": not reasons,
        "blocked_reasons": reasons,
        "approved_amount_usd": amount,
    }


def retry_policy(status_code, attempt):
    """إعادة محاولة بسقف؛ 429 توقف صلب بلا تبديل مزوّد."""
    code = _strict.require_int(status_code, "status_code",
                               min=100)
    tries = _strict.require_int(attempt, "attempt", min=0)
    if code == 429:
        return {"retry": False, "reason": "rate_limit_hard_stop",
                "switch_provider": False}
    if code in (500, 502, 503, 504) and tries < MAX_RETRIES:
        return {"retry": True,
                "backoff_s": 2 ** tries,
                "switch_provider": False}
    return {"retry": False, "reason": "not_retryable_or_cap",
            "switch_provider": False}


def room_plan(title=""):
    """غرفة إنتاج اليوم: أدوار وجدولة وبوابات وحسابات."""
    schedule = schedule_tasks()
    return {
        "title": str(title or "").strip(),
        "roles": {name: role_contract(name) for name in ROLES},
        "schedule": schedule,
        "accounts": {
            name: account_gate(name, "official_login_by_user")
            for name in PLATFORMS},
        "gates": {name: action_gate(name)
                  for name in GATED_ACTIONS},
        "handoff_example": handoff(
            "hook", "retention", ["hook_text"]),
        "max_parallel": MAX_PARALLEL,
        "max_retries": MAX_RETRIES,
    }


def plan_botark_patterns(cfg=None, title=""):
    """خطة يومية: غرفة وكلاء داخلية، فشلها لا يعطّل النشر."""
    room = room_plan(title)
    return {
        "paid": False,
        "network": False,
        "reason": "botark_patterns_plan",
        "detail_ar": (
            "منصة تنسيق داخل الاستوديو: غرفة إنتاج "
            "بستة أدوار وجدولة بتبعيات وتسليم بعقود "
            "وبوابات موافقة؛ حسابات المنصات الثماني غير "
            "مربوطة والربط بدخول المستخدم الرسمي فقط، "
            "بلا كوكيز أو توكنات أو auto-OTP"),
        "checked": CHECKED,
        "source": SOURCE,
        "room": room,
        "accounts_connected": sum(
            1 for a in room["accounts"].values()
            if a["connected"]),
        "fallback": "single_agent_daily_line",
        "rejected": list(REJECTED),
    }


def manifest_json(plan):
    """بيان حتمي بلا أسرار، allow_nan=False دائمًا."""
    return json.dumps(plan, ensure_ascii=False, sort_keys=True,
                      allow_nan=False)
