#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط لغة Blood — 2026-12-25، من الصفر.

المنشور عن لغة أنظمة من Anomaly (مطوري OpenCode): فحص تزايدي يتخطى
اختبارات لم تتغير تبعياتها، خدمات معلنة في توقيع الدالة تُستبدل في
الاختبار، اختبار خصائص يصغّر المثال الفاشل، فحص نموذج لكل حالة قابلة
للوصول، وتزامن منظّم ينتظر نطاقه كل مهامه. اللغة نفسها pre-alpha
بتحذير رسمي: لا إنتاج ولا تشفير غير مدقق. هنا الأنماط فقط، بلا شبكة
وبلا تثبيت وبلا نسخ كود، وفشلها لا يعطّل النشر.
"""

from collections import deque


def incremental_test_plan(changed, test_deps, always=()):
    """خطة اختبار تزايدية فشل مغلق.

    اختبار يُتخطى فقط إن عُرفت تبعياته كلها ولم يتغير منها شيء؛
    تبعية مجهولة أو اختبار في always يعني التشغيل دائمًا.
    """
    changed = set(changed or ())
    always = set(always or ())
    run, skip = [], []
    for name in sorted((test_deps or {}).keys()):
        deps = (test_deps or {}).get(name)
        if name in always:
            run.append({"test": name, "reason": "always"})
        elif not deps:
            run.append({"test": name, "reason": "unknown-deps"})
        elif changed.intersection(deps):
            run.append({"test": name, "reason": "dep-changed"})
        else:
            skip.append({"test": name, "reason": "deps-unchanged"})
    for name in sorted(always.difference((test_deps or {}).keys())):
        run.append({"test": name, "reason": "always"})
    return {"run": run, "skip": skip, "run_count": len(run),
            "skip_count": len(skip)}


def effects_declaration(name, needs, used, fails=()):
    """خدمات معلنة في التوقيع: استخدام غير معلن مرفوض."""
    needs = set(needs or ())
    used = set(used or ())
    undeclared = sorted(used - needs)
    return {"function": name, "needs": sorted(needs),
            "fails": sorted(set(fails or ())),
            "undeclared": undeclared, "ok": not undeclared}


def property_shrink(failing_value, still_fails):
    """تصغير مثال فاشل عددي نحو الصفر مع بقاء الفشل، حتميًا."""
    if not still_fails(failing_value):
        return {"ok": False, "reason": "not-failing",
                "value": failing_value}
    value = int(failing_value)
    steps = 0
    while value != 0:
        candidate = value // 2 if abs(value) > 1 else 0
        if candidate == value:
            break
        if still_fails(candidate):
            value = candidate
            steps += 1
        else:
            # جرّب خطوة واحدة نحو الصفر قبل التوقف
            step = value - 1 if value > 0 else value + 1
            if step != value and still_fails(step):
                value = step
                steps += 1
            else:
                break
    return {"ok": True, "value": value, "steps": steps,
            "replay": "seed-value=%d" % value}


def model_check(start, transitions, invariant):
    """فحص كل حالة قابلة للوصول؛ أول مخالفة ترجع بمسارها."""
    transitions = transitions or {}
    seen = {start}
    queue = deque([(start, [start])])
    while queue:
        state, path = queue.popleft()
        if not invariant(state):
            return {"ok": False, "counterexample": state, "path": path,
                    "checked": len(seen)}
        for nxt in transitions.get(state, ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, path + [nxt]))
    return {"ok": True, "checked": len(seen)}


def structured_scope(tasks):
    """نطاق تزامن: ينتظر كل مهامه، والسباق يلغي الباقي وينتظر توقفه."""
    problems = []
    names = []
    for task in tasks or ():
        name = task.get("name")
        names.append(name)
        if not name:
            problems.append("unnamed-task")
        if task.get("orphan"):
            problems.append("orphan:%s" % name)
        if task.get("mode") == "race" and not task.get("cancels_others"):
            problems.append("race-without-cancel:%s" % name)
        if task.get("timeout_s") is not None and task["timeout_s"] <= 0:
            problems.append("bad-timeout:%s" % name)
    if len(names) != len(set(names)):
        problems.append("duplicate-names")
    return {"ok": not problems, "problems": problems,
            "waits_for_all": True, "tasks": names}


def service_substitution(needs, substitutes):
    """كل خدمة معلنة لها بديل حتمي في الاختبار؛ الحي لا يدخل اختبارًا."""
    needs = set(needs or ())
    substitutes = substitutes or {}
    missing = sorted(n for n in needs if n not in substitutes)
    live = sorted(n for n in needs
                  if str(substitutes.get(n, "")).endswith(".Live"))
    return {"ok": not missing and not live, "missing": missing,
            "live_in_test": live}


def adoption_gate(maturity, production, crypto_use, crypto_audited,
                  backward_compat):
    """بوابة تبنّي أداة/لغة: pre-alpha لا إنتاج، وتشفير غير مدقق مرفوض."""
    problems = []
    if production and maturity in ("pre-alpha", "alpha"):
        problems.append("pre-alpha-in-production")
    if crypto_use and not crypto_audited:
        problems.append("unaudited-crypto")
    if production and not backward_compat:
        problems.append("no-backward-compat")
    return {"ok": not problems, "problems": problems,
            "trial_only": bool(problems)}


def benchmark_claim_audit(claim, own_benchmark, independent):
    """رقم سرعة من صاحب الأداة وحده ادعاء، لا نتيجة مقاسة عندنا."""
    if independent:
        label = "independent"
    elif own_benchmark:
        label = "vendor-claim"
    else:
        label = "unverified"
    return {"claim": claim, "label": label,
            "usable_as_fact": label == "independent"}


def agent_guide(signatures, max_lines=60):
    """دليل وكيل في شاشة واحدة: توقيعات مقروءة آليًا بسقف أسطر."""
    lines = [str(s).strip() for s in (signatures or ()) if str(s).strip()]
    return {"lines": lines[:max_lines], "total": len(lines),
            "truncated": len(lines) > max_lines}


def plan_blood_patterns(cfg=None):
    return {
        "paid": False,
        "network": False,
        "gates": ["incremental_test_plan",
                  "effects_declaration", "property_shrink",
                  "model_check", "structured_scope",
                  "service_substitution", "adoption_gate",
                  "benchmark_claim_audit", "agent_guide"],
        "detail_ar": "أنماط Blood: اختبار تزايدي بتبعيات "
                     "معروفة، خدمات معلنة، تصغير مثال "
                     "فاشل، فحص نموذج وتزامن منظّم، "
                     "بلا تثبيت لغة pre-alpha",
    }
