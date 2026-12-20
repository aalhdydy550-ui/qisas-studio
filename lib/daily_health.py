# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص يومي وإصلاح آمن للاستوديو — أنماط مشروعة من الصفر.

طلب المستخدم 2026-12-20: «شوف مشروع يفحص الاستوديو كل
يوم ويحل اي مشكلة أو عيب». المشاريع المدروسة من مصادر
عامة (20 ديسمبر 2026): Renovate وDependabot (فحص مجدول،
تجميع تحديثات، حد لطلبات مفتوحة، ثبات قبل الدمج)،
Semgrep Autofix (إصلاح مقترح كمسودة للمراجعة لا دمج
صامت)، Ruff/pre-commit (إصلاحات ميكانيكية محددة قابلة
لإعادة التشغيل). لم يُثبَّت أي مشروع ولم يُنسخ كود ولم
يُتصل بأي خدمة؛ الأنماط أُعيد بناؤها هنا محليًا.

الحد الصريح: لا أداة تحل «أي عيب» وحدها. الميكانيكي
الآمن (أرقام وثائق، روابط بيئة، كاش قديم) يُصلَح تلقائيًا
بنسخة احتياطية وتحقق؛ عيب الكود يصير خطة إصلاح مسودة
باختبار انحدار وحاجز دائم وCI أخضر قبل أي دفع؛ والأمني/
المدفوع/الحذف/المفاتيح لا يُلمس بلا قرار صريح. لا دمج
تلقائي ولا دفع مباشر ولا تجاوز CI أبدًا.
"""
import hashlib

from lib import strict as _strict

CHECKED = "2026-12-20"

REJECTED = (
    "auto_merge_without_ci",
    "direct_push_to_main",
    "skip_ci_or_tests",
    "raise_ratchet_ceiling",
    "delete_files_or_history",
    "change_secrets_or_keys",
    "paid_service_without_amount_approval",
    "install_external_bot_with_write_token",
    "send_code_or_secrets_to_third_party",
)

# إصلاحات ميكانيكية آمنة: قابلة للعكس، بلا منطق جديد.
AUTO_FIXABLE = (
    "doc_numbers_sync",
    "env_links_restore",
    "stale_cache_clear",
    "generated_index_regen",
)

# عيوب كود: خطة مسودة + اختبار + حاجز + CI، لا إصلاح صامت.
DRAFT_FIX = (
    "code_defect",
    "test_failure",
    "dependency_patch",
    "dependency_minor",
    "lint_fixable",
)

# لا يُلمس تلقائيًا أبدًا.
BLOCKED = (
    "security_secret",
    "dependency_major",
    "paid_upgrade",
    "data_deletion",
    "account_or_key_change",
)

_SEVERITY_SLA_DAYS = {
    "critical": 0, "high": 1, "medium": 7, "low": 30,
}

MAX_FIXES_PER_DAY = 5
STABILITY_DAYS = 3


def reject_banned(method):
    """حكم صريح fail-closed: المجهول لا يُوصف بالمشروع."""
    norm = method.strip().lower() if isinstance(method, str) else ""
    if norm in REJECTED:
        return {"allowed": False, "method": norm,
                "detail_ar": "مرفوض صريحًا: %s — لا يُنفَّذ" % norm}
    if norm in ("scheduled_scan", "grouped_fixes",
                "draft_patch_plan", "mechanical_autofix",
                "ci_green_gate"):
        return {"allowed": True, "method": norm,
                "detail_ar": "نمط مشروع معروف"}
    return {"allowed": False, "method": norm,
            "detail_ar": "طريقة غير مصنّفة — لا اعتماد بلا قائمة سماح"}


def fingerprint(finding):
    """بصمة ثابتة لعيب: نفس العيب غدًا لا يُفتح مرتين."""
    f = finding if isinstance(finding, dict) else {}
    raw = "|".join(str(f.get(k) or "") for k in
                   ("kind", "path", "rule", "title"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def classify(finding):
    """تصنيف عيب واحد: تلقائي آمن / مسودة / محجوب + SLA."""
    f = finding if isinstance(finding, dict) else {}
    kind = str(f.get("kind") or "").strip().lower()
    severity = str(f.get("severity") or "medium").strip().lower()
    try:
        severity = _strict.require_choice(
            severity, tuple(_SEVERITY_SLA_DAYS), "severity")
    except ValueError:
        severity = "medium"
    if kind in AUTO_FIXABLE:
        lane = "auto_fix"
    elif kind in DRAFT_FIX:
        lane = "draft_patch"
    else:
        # المجهول والمحجوب معًا: fail-closed، قرار بشري.
        lane = "blocked"
    return {
        "fingerprint": fingerprint(f),
        "kind": kind or "unknown",
        "severity": severity,
        "lane": lane,
        "sla_days": _SEVERITY_SLA_DAYS[severity],
        "path": str(f.get("path") or ""),
        "title": str(f.get("title") or ""),
    }


def group_findings(findings, known_fingerprints=()):
    """تجميع عيوب اليوم (نمط Renovate): تكرار يُحذف،
    المعروف من أمس لا يُعاد فتحه، وسقف إصلاحات يومي."""
    known = set(known_fingerprints or ())
    seen, fresh, duplicates, already_known = set(), [], 0, 0
    for finding in findings or []:
        item = classify(finding)
        fp = item["fingerprint"]
        if fp in seen:
            duplicates += 1
            continue
        seen.add(fp)
        if fp in known:
            already_known += 1
            continue
        fresh.append(item)
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    fresh.sort(key=lambda i: (order[i["severity"]], i["kind"]))
    actionable = [i for i in fresh if i["lane"] != "blocked"]
    return {
        "fresh": fresh,
        "duplicates": duplicates,
        "already_known": already_known,
        "today": actionable[:MAX_FIXES_PER_DAY],
        "deferred": actionable[MAX_FIXES_PER_DAY:],
        "blocked": [i for i in fresh if i["lane"] == "blocked"],
    }


def remediation_plan(finding):
    """خطة إصلاح عيب واحد ببواباتها — لا تنفيذ هنا."""
    item = classify(finding)
    if item["lane"] == "auto_fix":
        steps = ["نسخة احتياطية قبل اللمس",
                 "إصلاح ميكانيكي محدد قابل لإعادة التشغيل",
                 "تحقق فوري أن العيب اختفى",
                 "تراجع تلقائي إن فشل التحقق"]
    elif item["lane"] == "draft_patch":
        steps = ["إعادة إنتاج العيب بتشغيل فعلي",
                 "إصلاح جذري + اختبار انحدار + حاجز دائم",
                 "بوابة ما قبل الدفع خضراء",
                 "دفع ببطاقة موافقة وCI أخضر قبل الإكمال"]
        if item["kind"].startswith("dependency_"):
            steps.insert(1, "ثبات %d أيام قبل الاعتماد"
                         % STABILITY_DAYS)
    else:
        steps = ["لا لمس تلقائي — قرار صريح من المستخدم"]
    return dict(item, steps_ar=steps,
                auto_merge=False, direct_push=False)


def schedule_policy():
    """سياسة الفحص اليومي: مجدول، مجمّع، صامت روتينيًا."""
    return {
        "cadence": "daily",
        "max_fixes_per_day": MAX_FIXES_PER_DAY,
        "stability_days_dependency": STABILITY_DAYS,
        "group_related": True,
        "dedupe_by_fingerprint": True,
        "auto_merge": False,
        "ci_green_required": True,
        "routine_silence": True,
        "report_exceptions_ar": (
            "فشل مؤثر أو عيب محجوب يحتاج قراره أو إصلاح "
            "اكتمل بCI أخضر — غير ذلك ملخص يومي واحد"),
    }


def plan_daily_health(cfg=None, findings=(), known_fingerprints=()):
    """خطة صحة اليوم لخط النشر: فحص وتصنيف، بلا شبكة
    وبلا تنفيذ، وفشلها لا يعطّل النشر."""
    grouped = group_findings(findings, known_fingerprints)
    plans = [remediation_plan(
        {"kind": i["kind"], "severity": i["severity"],
         "path": i["path"], "title": i["title"]})
        for i in grouped["today"]]
    return {
        "paid": False,
        "network": False,
        "checked": CHECKED,
        "policy": schedule_policy(),
        "fresh_count": len(grouped["fresh"]),
        "today_count": len(grouped["today"]),
        "deferred_count": len(grouped["deferred"]),
        "blocked_count": len(grouped["blocked"]),
        "duplicates": grouped["duplicates"],
        "already_known": grouped["already_known"],
        "plans": plans,
        "rejected": list(REJECTED),
        "detail_ar": (
            "فحص يومي مجمّع: %d عيبًا جديدًا، %d في خطة "
            "اليوم، %d مؤجل، %d محجوب لقرار — بلا دمج "
            "تلقائي وCI أخضر بوابة الإكمال"
            % (len(grouped["fresh"]), len(grouped["today"]),
               len(grouped["deferred"]), len(grouped["blocked"]))),
    }
