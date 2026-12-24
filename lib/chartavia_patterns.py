# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط منصة شارتات مجانية (ريل 23 ديسمبر 2026) — من الصفر.

المنشور: صانع غير مبرمج يقول إنه صرف مبلغًا كبيرًا وكمية
توكن ضخمة لبناء منصة تحليل أسواق مجانية، ورفضتها آبل،
ويدعو لتجربتها خمس دقائق والحكم إن كان المال في مكانه.
الموقع الرسمي (فحص 24 ديسمبر 2026) يعلن مئات الميزات
الحية، وباقة مجانية دائمة وكل المزايا مجانية في السنة
الأولى، وحدًّا يوميًا للتحليلات، ومساعدًا تجريبيًا مقيدًا
بدعوات، ومتجر مؤشرات بعضه مدفوع. أرقام الصرف والتوكن
ورفض آبل ادعاءات صاحبها بلا مصدر مستقل: لم أتحقق منها.

المرفوض صريحًا: تسجيل/دخول باسمه، روابط/أكواد إحالة
وحصد دعوات لفتح مزايا، توصيات تداول أو إشارات شراء/بيع،
نسخ كود/نص/لغة سكربت المنصة، ادعاء «مجاني بلا حدود» في
منشوراتنا مع حدود مخفية، وأرقام تضحية مخترعة بلا مصدر.

المأخوذ أنماط مشروعة لقنواتنا والاستوديو، مبنية من الصفر:
تدقيق ادعاء «مجاني» مقابل حدوده المعلنة فشلًا مغلقًا،
بوابة منشور كواليس/إطلاق (رقم موثق + هوية + انتكاسة +
منفعة + سؤال حكم)، جرد ميزات يُعدّ الحي فقط ويكشف انجراف
العدد المعلن، وضع بسيط للهاتف بخمسة أفعال أولية كحد
أقصى، اختبار رجعي لنمط هوك على فيديوهاتنا السابقة
بحكم عينة، حاسبة حصص كريدت باحتياطي لا يُكسر، وخريطة
حرارة طابور لمحة واحدة. لا شبكة هنا: حساب محلي فقط.
"""
import re
import statistics

CHECKED = "2026-12-24"

REJECTED = (
    "register_or_login_on_behalf",
    "referral_invite_farming",
    "trading_signals_or_advice",
    "copy_platform_code_or_script_language",
    "unbounded_free_claim_with_hidden_limits",
    "invented_sacrifice_numbers",
    "comment_or_follow_for_file_bait",
)

_UNBOUNDED = ("مجاني تمامًا", "مجاني تماما", "ببلاش خالص",
              "بلا حدود", "بدون حدود", "completely free",
              "free forever", "مجانية دائمًا", "مجاني دائمًا",
              "كل حاجة ببلاش", "everything free")
_LIMIT_WORDS = ("يوميًا", "يوميا", "في اليوم", "السنة الأولى",
                "أول سنة", "دعوة", "دعوات", "مدفوع", "اشتراك",
                "per day", "first year", "invite", "paid",
                "حد أقصى", "يتوقف بعد")


def reject_banned(method):
    """رفض صريح للطرق المحظورة؛ غيرها مسموح مبدئيًا."""
    m = str(method or "").strip().lower()
    if m in REJECTED:
        return {"allowed": False, "method": m,
                "reason_ar": "طريقة محظورة في هذه الجولة"}
    return {"allowed": True, "method": m, "reason_ar": ""}


def free_claim_audit(text, known_limits=None):
    """ادعاء «مجاني» مقابل حدوده: المعلن في النص نفسه أو
    المعروف من المصدر الرسمي. ادعاء مطلق + حدود غير معلنة
    في النص = مضلّل فشلًا مغلقًا؛ حدود معلنة = مجاني بحدود
    صريحة؛ بلا ادعاء مطلق وبلا حدود = مجاني نظيف."""
    t = str(text or "")
    low = t.lower()
    unbounded = [w for w in _UNBOUNDED if w in low]
    disclosed = [w for w in _LIMIT_WORDS if w in low]
    limits = [str(x) for x in (known_limits or []) if str(x).strip()]
    if unbounded and limits and not disclosed:
        verdict = "misleading_unbounded"
    elif limits or disclosed:
        verdict = "free_with_limits"
    else:
        verdict = "free_clean"
    return {"verdict": verdict,
            "ok": verdict != "misleading_unbounded",
            "unbounded_claims": unbounded,
            "limits_disclosed_in_text": disclosed,
            "known_limits": limits,
            "fix_ar": ("اذكر الحدود في المنشور نفسه أو احذف "
                       "الإطلاق" if verdict ==
                       "misleading_unbounded" else "")}


def sacrifice_hook_gate(text, numbers_verified=False):
    """بوابة منشور كواليس/إطلاق على نمط «صرفت كذا علشان
    أعمل كذا ببلاش»: رقم ملموس، هوية/خبرة، انتكاسة، منفعة
    مجانية، سؤال حكم للجمهور. أرقام بلا توثيق = فشل مغلق
    (لا أرقام تضحية مخترعة في منشوراتنا)."""
    t = str(text or "")
    has_number = bool(re.search(r"\d", t))
    checks = {
        "concrete_number": has_number,
        "identity_or_experience": bool(re.search(
            r"سنة|سنين|خبرة|مش مبرمج|أنا راجل|أنا واحد", t)),
        "setback": bool(re.search(
            r"رفض|خسر|فشل|اترفض|وقف|مشكلة", t)),
        "free_benefit": bool(re.search(
            r"ببلاش|مجاني|مجانية|free", t, re.I)),
        "verdict_question": ("؟" in t or "?" in t),
        "numbers_verified": (numbers_verified or not has_number),
    }
    missing = [k for k, v in checks.items() if not v]
    return {"ok": not missing, "checks": checks,
            "missing": missing}


def feature_inventory(features, claimed_count=None):
    """جرد ميزات: يُعدّ الحي فقط، التجريبي المقيد بدعوة
    يُوسم، وانجراف العدد المعلن عن الحي يُكشف لا يُخفى."""
    feats = [f for f in (features or []) if isinstance(f, dict)]
    live = [f for f in feats if f.get("status") == "live"]
    beta = [f for f in feats if f.get("status") == "beta"]
    planned = [f for f in feats
               if f.get("status") not in ("live", "beta")]
    invite_gated = [str(f.get("name", "")) for f in feats
                    if f.get("invite_gated")]
    drift = None
    if claimed_count is not None:
        drift = int(claimed_count) - len(live)
    return {"live": len(live), "beta": len(beta),
            "planned": len(planned),
            "invite_gated": invite_gated,
            "claimed_count": claimed_count,
            "count_drift": drift,
            "ok": drift in (None, 0) and not invite_gated}


def simple_mode_plan(actions, max_primary=5):
    """وضع بسيط للهاتف: أفعال أولية ≤5 والباقي في «المزيد»؛
    أكثر من ذلك على الشاشة الأولى = فشل (ازدحام يقتل
    التجربة الأولى)."""
    acts = [str(a) for a in (actions or []) if str(a).strip()]
    primary = acts[:max_primary]
    overflow = acts[max_primary:]
    return {"primary": primary, "overflow": overflow,
            "ok": bool(primary),
            "note_ar": ("الباقي خلف زر «المزيد»" if overflow
                        else "كل الأفعال على الشاشة الأولى")}


def replay_backtest(records, pattern, min_sample=5):
    """اختبار رجعي على فيديوهاتنا: كم مرة نجح نمط هوك
    تاريخيًا (استمرار% فوق عتبة كل سجل) بحكم وسيط وعينة؛
    عينة صغيرة = «غير كافية» لا حكم."""
    rows = [r for r in (records or [])
            if isinstance(r, dict)
            and r.get("pattern") == pattern
            and type(r.get("retention_pct")) in (int, float)]
    if len(rows) < min_sample:
        return {"pattern": pattern, "sample": len(rows),
                "verdict": "insufficient_sample", "ok": False}
    threshold = float(rows[0].get("threshold_pct", 35.0))
    wins = sum(1 for r in rows
               if float(r["retention_pct"]) >= threshold)
    median = statistics.median(
        float(r["retention_pct"]) for r in rows)
    return {"pattern": pattern, "sample": len(rows),
            "wins": wins, "win_rate": round(wins / len(rows), 3),
            "median_retention_pct": median,
            "threshold_pct": threshold,
            "verdict": ("keep" if median >= threshold
                        else "change_first_two_seconds"),
            "ok": True}


def quota_risk_plan(total_credits, slots, reserve_pct=20.0):
    """حاسبة حصص: كريدت لكل موعد نشر مع احتياطي لا يُكسر؛
    موعد بلا حصة كافية يُسمّى قبل أن يبدأ اليوم لا بعده."""
    total = float(total_credits or 0)
    names = [str(s) for s in (slots or []) if str(s).strip()]
    if total <= 0 or not names:
        return {"ok": False, "per_slot": 0.0, "reserve": 0.0,
                "slots": names,
                "reason_ar": "لا كريدت أو لا مواعيد"}
    reserve = total * float(reserve_pct) / 100.0
    per_slot = (total - reserve) / len(names)
    return {"ok": per_slot >= 1.0, "per_slot": round(per_slot, 2),
            "reserve": round(reserve, 2), "slots": names,
            "reason_ar": ("" if per_slot >= 1.0 else
                          "الحصة أقل من مقطع واحد للموعد")}


def queue_heatmap(items):
    """خريطة حرارة طابور لمحة واحدة: تجميع بعائلة العبرة
    ووسم العائلات المزدحمة (>2) قبل أن تتكرر في أسبوع."""
    rows = [i for i in (items or []) if isinstance(i, dict)]
    by_family = {}
    for r in rows:
        fam = str(r.get("family") or "غير مصنفة")
        by_family[fam] = by_family.get(fam, 0) + 1
    crowded = sorted(f for f, n in by_family.items() if n > 2)
    return {"total": len(rows), "by_family": by_family,
            "crowded_families": crowded,
            "ok": not crowded}


def plan_chartavia_patterns(cfg=None):
    """خطة الجولة: المسموح والمرفوض والبوابات الموصولة."""
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("تدقيق ادعاء مجاني بحدوده وبوابة هوك "
                          "كواليس برقم موثق وجرد ميزات حي وحكم "
                          "وسيط؛ لا إحالات ولا توصيات تداول"),
            "rejected": list(REJECTED),
            "gates": ["free_claim_audit", "sacrifice_hook_gate",
                      "feature_inventory", "simple_mode_plan",
                      "replay_backtest", "quota_risk_plan",
                      "queue_heatmap"],
            "voice_rule_ar": "صوت عمر محسن الأصلي فقط، "
                             "لا بديل ولا استنساخ"}
