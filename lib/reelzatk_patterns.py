#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط منشور Reelzatk — 2026-12-24، من الصفر.

المنشور: مشروع صناعة محتوى قيل إنه مفتوح المصدر (صور،
تعليق صوتي ElevenLabs، مونتاج، موشن، توليد Seedance 2.5)،
يُشغَّل محليًا بمفاتيح المستخدم (BYOK) ويُتحكم فيه عبر MCP،
مع ادعاء أن مفتاح ByteDance المباشر ينتج «حتى الضعف» بنفس
ميزانية Higgsfield. المستودع نفسه خلف تعليق «ابعت» فلم
يُتحقق من ترخيصه ولا كوده، ولا يُنسخ منه شيء.

المفيد القابل للتكييف، بأرقام متحقق منها 24 ديسمبر 2026:
المسار المباشر للمزوّد قد يكون أرخص من وسيط الكريدت، لكن
النسبة ليست ثابتة: Seedance 2.5 عند BytePlus ‏720p بسعر
10.70$/مليون توكن (مقطع 5ث = 108,000 توكن ≈ 1.156$) مقابل
Higgsfield Plus الشهري 59$/1,200 كريدت والمقطع 35 كريدت
(≈1.72$، نسبة 1.49 لا الضعف)، بينما Plus السنوي قد يقلب
المقارنة لصالح الوسيط. وفيديو مرجعي يخفض سعر التوكن
(6.40$) لكنه يضيف ثواني إدخال للفاتورة فيرفع الإجمالي.

هذه الوحدة حساب وبوابات فقط — لا شبكة، لا مفاتيح، لا دفع:
- ``token_estimate``: معادلة توكن الفيديو المعلنة رسميًا
  (إدخال+إخراج) × العرض × الارتفاع × fps ÷ 1024.
- ``route_cost``/``compare_routes``: تكلفة مسار توكن/كريدت/
  ثانية لنفس المقطع ونفس عدد المحاولات، مع كشف سعر قديم.
- ``claim_audit``: ادعاء «الضعف/أرخص X مرة» يُحكم عليه
  بالنسبة المقاسة لنفس المقطع، لا بعنوان منشور.
- ``draft_first_plan``: مسودة رخيصة أولًا ثم نهائي عند
  القبول فقط — التكلفة المتوقعة مقابل النهائي مباشرة.
- ``byok_gate``: فشل مغلق — لا سر داخل بيان، لا مسار
  مدفوع بلا موافقة صريحة على الخدمة والمبلغ، لا خط ربح
  بشروط غير تجارية/علامة مائية، والصوت عمر الأصلي فقط
  (ElevenLabs وأي TTS/استنساخ مرفوضان لخطنا).
"""
import datetime
import math

CHECKED = "2026-12-24"
STALE_AFTER_DAYS = 45

REJECTED = (
    "elevenlabs_voiceover", "tts_voiceover", "voice_clone",
    "claude_login_as_user", "register_account_as_user",
    "api_key_in_manifest", "paid_without_approval",
    "cookie_session_bridge", "region_bypass",
    "copy_repo_code", "watermark_removal",
    "noncommercial_on_monetized_line",
    "comment_keyword_file_gate",
)

# لقطة أسعار عامة بتاريخها — للعرض والحساب التوضيحي فقط،
# وأي قرار شراء يعيد قراءة المصدر الرسمي في يومه.
PRICE_SNAPSHOT = (
    {"name": "byteplus-seedance-2.5-720p", "kind": "token",
     "usd_per_million": 10.70,
     "usd_per_million_with_video": 6.40,
     "checked": CHECKED,
     "source": "BytePlus ModelArk / ByteDance Seed pricing"},
    {"name": "higgsfield-plus-monthly-seedance-2.5-720p",
     "kind": "credits", "credits_per_clip": 35,
     "plan_usd": 59, "plan_credits": 1200,
     "checked": CHECKED,
     "source": "Higgsfield pricing explainer (Plus monthly)"},
)


def _num(value, what, positive=True):
    if isinstance(value, bool) or type(value) not in (int, float) \
            or not math.isfinite(value):
        raise ValueError("%s رقم منتهٍ مطلوب: %r" % (what, value))
    value = float(value)
    if positive and value <= 0:
        raise ValueError("%s يجب أن يكون أكبر من صفر: %r"
                         % (what, value))
    if not positive and value < 0:
        raise ValueError("%s لا يكون سالبًا: %r" % (what, value))
    return value


def reject_banned(method):
    """رفض صريح للطرق المحظورة في هذا السياق."""
    m = str(method or "").strip().lower()
    if m in REJECTED:
        return {"allowed": False, "method": m,
                "reason_ar": "طريقة محظورة: صوت عمر الأصلي "
                             "فقط، لا تسجيل/دخول بالنيابة، "
                             "لا مبلغ بلا موافقة صريحة، "
                             "لا نسخ كود ولا كوكيز/منطقة"}
    return {"allowed": True, "method": m, "reason_ar": ""}


def token_estimate(output_seconds, width, height,
                   input_seconds=0, fps=24):
    """توكن فيديو بالمعادلة المعلنة: (إدخال+إخراج) ×
    العرض × الارتفاع × fps ÷ 1024. العمودي 720×1280 يساوي
    الأفقي 1280×720 توكنًا — الاتجاه لا يغيّر الفاتورة،
    الدقة والمدة وفيديو مرجعي هي ما يغيّرها."""
    out_s = _num(output_seconds, "مدة الإخراج")
    in_s = _num(input_seconds, "مدة الإدخال", positive=False)
    w = _num(width, "العرض")
    h = _num(height, "الارتفاع")
    rate = _num(fps, "معدل الإطارات")
    if out_s > 120 or in_s > 120 or w > 7680 or h > 4320:
        raise ValueError("مقطع خارج نطاق الحساب الآمن")
    return (in_s + out_s) * w * h * rate / 1024.0


def _parse_date(value):
    parts = str(value).split("-")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return None
    try:
        return datetime.date(int(parts[0]), int(parts[1]),
                             int(parts[2]))
    except ValueError:
        return None


def _stale(checked, today):
    checked_d = _parse_date(checked)
    today_d = _parse_date(today)
    if checked_d is None or today_d is None:
        return True
    return (today_d - checked_d).days > STALE_AFTER_DAYS \
        or checked_d > today_d


def route_cost(route, output_seconds=5, width=1280, height=720,
               input_seconds=0, fps=24, tries=1, today=CHECKED):
    """تكلفة مسار واحد لنفس المقطع. الأنواع: token
    (usd_per_million واختياريًا _with_video)، credits
    (credits_per_clip + plan_usd/plan_credits)، per_second.
    المحاولات الفاشلة المدفوعة تُضرب في الإجمالي صراحة —
    «سعر المقطع» بلا محاولات رقم تسويقي لا تكلفة إنتاج."""
    if not isinstance(route, dict) or not route.get("name"):
        raise ValueError("مسار باسم مطلوب")
    tries_n = _num(tries, "عدد المحاولات")
    if tries_n != int(tries_n):
        raise ValueError("عدد المحاولات عدد صحيح")
    kind = route.get("kind")
    if kind == "token":
        tokens = token_estimate(output_seconds, width, height,
                                input_seconds, fps)
        field = ("usd_per_million_with_video"
                 if input_seconds else "usd_per_million")
        if field not in route:
            raise ValueError("مسار التوكن ينقصه %s" % field)
        rate = _num(route[field], "سعر مليون التوكن")
        per_clip = tokens / 1_000_000.0 * rate
        detail = {"tokens": round(tokens)}
    elif kind == "credits":
        credits = _num(route.get("credits_per_clip"),
                       "كريدت المقطع")
        plan_usd = _num(route.get("plan_usd"), "سعر الخطة")
        plan_credits = _num(route.get("plan_credits"),
                            "كريدت الخطة")
        per_clip = credits * plan_usd / plan_credits
        detail = {"usd_per_credit": round(
            plan_usd / plan_credits, 6)}
    elif kind == "per_second":
        rate = _num(route.get("usd_per_second"), "سعر الثانية")
        per_clip = rate * _num(output_seconds, "مدة الإخراج")
        detail = {}
    else:
        raise ValueError("نوع مسار غير معروف: %r" % (kind,))
    return {"name": route["name"], "kind": kind,
            "usd_per_clip": round(per_clip, 4),
            "usd_per_second": round(
                per_clip / _num(output_seconds, "مدة الإخراج"), 4),
            "tries": int(tries_n),
            "usd_total": round(per_clip * tries_n, 4),
            "checked": route.get("checked", ""),
            "stale": _stale(route.get("checked", ""), today),
            **detail}


def compare_routes(routes, today=CHECKED, **clip):
    """مقارنة مسارات لنفس المقطع والمحاولات: الأرخص أولًا،
    ونسبة كل مسار إليه، وعلامة سعر قديم لا تُخفى."""
    costs = [route_cost(r, today=today, **clip) for r in routes]
    if not costs:
        raise ValueError("مسار واحد على الأقل للمقارنة")
    costs.sort(key=lambda c: c["usd_total"])
    cheapest = costs[0]["usd_total"]
    for cost in costs:
        cost["ratio_vs_cheapest"] = round(
            cost["usd_total"] / cheapest, 3) if cheapest else None
    return {"routes": costs, "cheapest": costs[0]["name"],
            "spread_ratio": costs[-1]["ratio_vs_cheapest"],
            "any_stale": any(c["stale"] for c in costs)}


def claim_audit(claimed_ratio, routes, today=CHECKED, **clip):
    """حكم ادعاء «أنتج X مرة بنفس الميزانية»: مدعوم فقط إن
    بلغت النسبة المقاسة بين أغلى وأرخص مسار لنفس المقطع
    والمحاولات الادعاءَ نفسه؛ وإلا فهو مبالغة مشروطة
    بالخطة (شهري/سنوي) والدقة والمحاولات."""
    claimed = _num(claimed_ratio, "النسبة المدعاة")
    compared = compare_routes(routes, today=today, **clip)
    measured = compared["spread_ratio"]
    return {"claimed_ratio": claimed,
            "measured_ratio": measured,
            "supported": measured >= claimed,
            "cheapest": compared["cheapest"],
            "any_stale": compared["any_stale"],
            "verdict_ar": (
                "مدعوم بالأرقام لنفس المقطع" if measured >= claimed
                else "غير مدعوم كما هو: النسبة المقاسة %.2f لا "
                     "%.2f — تتغير بالخطة والدقة والمحاولات"
                     % (measured, claimed)),
            "routes": compared["routes"]}


def draft_first_plan(draft_usd, final_usd, approval_rate,
                     final_tries=1):
    """مسودة رخيصة أولًا: متوقع = مسودة + احتمال قبول ×
    نهائي، مقابل نهائي مباشرة بمحاولاته. لا ادعاء توفير
    إن كان المتوقع أعلى — يُقال كما هو."""
    draft = _num(draft_usd, "تكلفة المسودة", positive=False)
    final = _num(final_usd, "تكلفة النهائي")
    rate = _num(approval_rate, "احتمال القبول", positive=False)
    if rate > 1:
        raise ValueError("احتمال القبول بين 0 و1")
    tries_n = _num(final_tries, "محاولات النهائي")
    expected = draft + rate * final
    direct = final * tries_n
    return {"expected_usd": round(expected, 4),
            "direct_usd": round(direct, 4),
            "saves_usd": round(direct - expected, 4),
            "worth_it": expected < direct}


_SECRET_HINTS = ("sk-", "api_key", "apikey", "secret",
                 "password", "token_value", "bearer ")


def byok_gate(manifest):
    """بوابة مفتاح-المستخدم فشلًا مغلقًا قبل أي مسار مدفوع.

    manifest مفاتيح معلنة: service, approved_amount_usd,
    commercial_use_confirmed, watermark (none/present/
    unknown), voice, monetized_line. أي قيمة تبدو سرًا في
    أي حقل = رفض بلا إعادة عرض القيمة. الموافقة على مبلغ
    بلا خدمة مسماة (أو العكس) لا تكفي."""
    if not isinstance(manifest, dict):
        return {"ok": False, "problems": ["بيان غير صالح"]}
    problems = []
    for key, value in manifest.items():
        text = str(value or "").lower()
        if any(hint in text for hint in _SECRET_HINTS) \
                and key not in ("service",):
            problems.append("قيمة تبدو سرًا في حقل %s — "
                            "الأسرار لا تدخل البيانات" % key)
    service = str(manifest.get("service") or "").strip()
    amount = manifest.get("approved_amount_usd")
    if not service:
        problems.append("خدمة غير مسماة — الموافقة تسمي "
                        "الخدمة والمبلغ معًا")
    try:
        amount_n = _num(amount, "المبلغ المعتمد")
    except ValueError:
        amount_n = None
        problems.append("مبلغ معتمد صريح أكبر من صفر مطلوب "
                        "قبل أي مسار مدفوع")
    if manifest.get("commercial_use_confirmed") is not True:
        problems.append("حق الاستخدام التجاري غير مؤكد من "
                        "شروط الخدمة")
    watermark = str(manifest.get("watermark") or "unknown")
    if watermark != "none":
        problems.append("علامة مائية: %s — خط الربح يحتاج "
                        "مخرجًا نظيفًا مؤكدًا" % watermark)
    if manifest.get("voice") != "omar_original":
        problems.append("الصوت ليس تسجيل عمر الأصلي المطابق "
                        "— لا TTS ولا استنساخ في الخط")
    return {"ok": not problems, "problems": problems,
            "service": service,
            "approved_amount_usd": amount_n}


def plan_reelzatk_patterns(cfg=None):
    """خطة الجولة: حساب وبوابات فقط، بلا شبكة ولا دفع."""
    example = claim_audit(2.0, list(PRICE_SNAPSHOT))
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("مقارنة مسار مباشر مقابل وسيط "
                          "بمعادلة التوكن وتدقيق ادعاء الضعف "
                          "(المقاس %.2f لا 2) ومسودة أولًا "
                          "وبوابة BYOK؛ لا ElevenLabs ولا "
                          "مبلغ بلا موافقة"
                          % example["measured_ratio"]),
            "rejected": list(REJECTED),
            "gates": ["token_estimate", "compare_routes",
                      "claim_audit", "draft_first_plan",
                      "byok_gate"],
            "example_measured_ratio": example["measured_ratio"],
            "voice_rule_ar": "صوت عمر محسن الأصلي فقط، "
                             "لا بديل ولا استنساخ"}
