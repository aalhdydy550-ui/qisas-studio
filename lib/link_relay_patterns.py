#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط سلسلة ترحيل وكلاء «Link» — 2026-12-25، من الصفر.

منشور أحمد شوبكي 22 ديسمبر 2026: مشروع شخصي
«Link» منذ أسبوع، جعل ChatGPT يتكلم معه على خادم
في فرنسا ومنحه التحكم في لابتوب موصول بهاتف
أندرويد بوصلة USB، فتح Muse على الهاتف وتحكم
فيه من ChatGPT (أو أي نموذج موصول بـLink)، صراحة
لأنه لا يريد ضغط «موافق» قبل أن ينزل Muse
منشورات ولا يريد فتحه أصلًا؛ كل شيء مؤتمت
ومنظّم واحد («المفتش كرومبو») يمشّي كل شيء.
السلسلة كما وصفها: آيفون في مصر، GPT في أمريكا،
خادم في فرنسا، لابتوب في مصر، هاتف بالوصلة،
Muse في أمريكا، والرد يرجع في أقل من 3 ثوانٍ.
لقطة الشاشة تظهر حلقة قراءة ثم كتابة ثم إرسال ثم
تحقق عبر ADB برسالة اختبار مضبوطة «Hello» ورد
ظاهر، بلا تغيير إعدادات الجهاز. التعليقات: سؤالا
طريقة، وإعلان أداة آراء مستخدمين، وسبام بوت
«بدون قيود» — لا مادة تقنية إضافية.

التحقق: لا مصدر رسمي/أولي للمشروع نفسه (شخصي
غير منشور)، فأرقام «أقل من 3 ثوانٍ» عبر ست
قفزات «لم أتحقق» منها قياسًا، وهي ادعاء صاحبها
لا قياس منشور. المكوّنات نفسها معروفة: ADB
أداة أندرويد رسمية للتحكم في جهاز موصول،
والتحكم عن بعد في جهازك الخاص مشروع في ذاته.

الحد الفاصل عندنا: الدافع المعلن تجاوز ضغطة
«موافق» — أي أتمتة تضغط الموافقة نيابة عن
المستخدم أو تنشر/ترسل باسمه بلا بوابته مرفوضة
كليًا؛ بطاقة الموافقة عندنا خطوة المستخدم وحده
ولا تُؤتمت ولا تُتجاوز بسلسلة أجهزة. المفيد
المشروع من الفكرة: منظّم واحد مسمّى بسجل أوامر،
جرد قفزات السلسلة وحدود ثقة كل قفزة، حلقة
قراءة/فعل/تحقق برسالة اختبار مضبوطة قبل أي
عمل حقيقي، مفتاح عدم تكرار لكل أمر، مهلة لكل
قفزة ومفتاح إيقاف فيزيائي، وتجميع الموافقات
المعلقة لمراجعة واحدة بدل إلغائها — تقليل
احتكاك بلا إلغاء بوابة. لا تحكم في جهاز باسمه
ولا ADB على هواتفه ولا خادم وسيط بحساباته.
"""

import hashlib
import math

CHECKED = "2026-12-25"

REJECTED = [
    "أتمتة تضغط «موافق» نيابة عن المستخدم أو تتجاوز بطاقته",
    "نشر أو إرسال باسمه عبر سلسلة أجهزة بلا بوابة موافقة بشرية",
    "تحكم ADB أو وصولية في هاتف فيه حساباته من نموذج خارجي",
    "خادم وسيط يمرر جلسات/كوكيز حساباته بين النماذج",
    "ادعاء زمن سلسلة بلا قياس لكل قفزة على حدة",
    "نسخ كود المشروع أو تثبيته أو تسجيل خدمة باسمه",
]

_HOP_KINDS = ("device", "server", "model", "app", "human")
_FORBIDDEN_ACTIONS = ("approve", "confirm_payment", "publish",
                      "send_as_user", "enter_password",
                      "enter_otp")


def _num(value, name):
    if type(value) not in (int, float) \
            or not math.isfinite(value) or value < 0:
        raise ValueError("%s رقم غير سالب مطلوب" % name)
    return float(value)


def hop_chain_audit(hops, kill_switch=False):
    """جرد سلسلة القفزات: كل قفزة باسم ونوع ومالك
    وما يعبرها. فشل مغلق: قفزة بلا مالك معروف، أو
    تعبرها أسرار/جلسات، أو تستطيع الموافقة/النشر
    نيابة عن المستخدم، أو سلسلة بلا مفتاح إيقاف."""
    if not isinstance(hops, (list, tuple)) or not hops:
        raise ValueError("قائمة قفزات مطلوبة")
    if len(hops) > 8:
        raise ValueError("سلسلة أطول من 8 قفزات تُرفض: "
                         "كل قفزة سطح ثقة جديد")
    problems = []
    seen = set()
    for hop in hops:
        if not isinstance(hop, dict):
            raise ValueError("كل قفزة قاموس")
        name = str(hop.get("name") or "").strip()
        kind = str(hop.get("kind") or "").strip().lower()
        owner = str(hop.get("owner") or "").strip().lower()
        if not name or name in seen:
            problems.append("قفزة بلا اسم أو مكررة: %s"
                            % (name or "?"))
        seen.add(name)
        if kind not in _HOP_KINDS:
            problems.append("نوع قفزة مجهول في %s" % name)
        if owner not in ("user", "assistant", "provider"):
            problems.append("مالك قفزة غير معروف في %s" % name)
        if hop.get("carries_secrets") or hop.get("carries_session"):
            problems.append("أسرار/جلسة تعبر %s" % name)
        if hop.get("can_approve") or hop.get("can_publish"):
            problems.append("%s تستطيع الموافقة/النشر نيابة "
                            "عنه — مرفوض" % name)
    if not kill_switch:
        problems.append("لا مفتاح إيقاف يقطع السلسلة كلها")
    return {"allowed": not problems, "hops": len(hops),
            "problems_ar": problems}


def approval_preservation(action, actor="automation",
                          user_present=False):
    """الموافقة خطوة بشرية لا تُؤتمت: الأتمتة تجهّز
    وتجمّع في طابور مراجعة واحدة، والمستخدم وحده
    يضغط موافق/ينشر/يدفع/يدخل كلمة سر أو كودًا."""
    act = str(action or "").strip().lower()
    who = str(actor or "").strip().lower()
    if act in _FORBIDDEN_ACTIONS and who != "user":
        return {"allowed": False, "action": act,
                "reason_ar": "فعل محفوظ للمستخدم وحده؛ "
                             "الأتمتة تجهّز وتجمّع فقط"}
    if act in _FORBIDDEN_ACTIONS and not user_present:
        return {"allowed": False, "action": act,
                "reason_ar": "المستخدم غير حاضر؛ يُجمَّع في "
                             "طابور مراجعة ولا يُنفَّذ"}
    return {"allowed": True, "action": act, "reason_ar": ""}


def approval_queue(items):
    """تجميع الموافقات المعلقة لمراجعة واحدة: تقليل
    الاحتكاك المشروع بدل إلغاء البوابة. كل بند
    بعنوان وما يشمله؛ بند بلا وصف يُرفض من الطابور
    حتى يُوصف — موافقة على مجهول ممنوعة."""
    if not isinstance(items, (list, tuple)):
        raise ValueError("قائمة بنود مطلوبة")
    ready, undescribed = [], []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("كل بند قاموس")
        title = str(item.get("title") or "").strip()
        covers = str(item.get("covers") or "").strip()
        if title and covers:
            ready.append({"title": title, "covers": covers})
        else:
            undescribed.append(title or "?")
    return {"ready": ready, "undescribed": undescribed,
            "one_review": bool(ready) and not undescribed}


def canary_loop(sent, observed, expected_reply=None,
                max_rounds=1):
    """حلقة قراءة/فعل/تحقق برسالة اختبار مضبوطة قبل
    أي عمل حقيقي: ما أُرسل يظهر حرفيًا، والرد
    المتوقع إن حُدد يطابق، وجولة واحدة افتراضيًا —
    عدم التطابق توقف لا إعادة محاولة صامتة."""
    rounds = _num(max_rounds, "عدد الجولات")
    if rounds != int(rounds) or rounds < 1 or rounds > 3:
        raise ValueError("جولات الاختبار 1-3 فقط")
    sent_s = str(sent or "")
    observed_s = str(observed or "")
    if not sent_s.strip():
        raise ValueError("رسالة اختبار مطلوبة")
    visible = sent_s in observed_s
    reply_ok = True
    if expected_reply is not None:
        reply_ok = str(expected_reply) in observed_s
    return {"passed": bool(visible and reply_ok),
            "sent_visible": visible, "reply_ok": reply_ok,
            "action_ar": ("السلسلة تعمل؛ انتقل للعمل "
                          "الحقيقي ببواباته" if visible
                          and reply_ok else
                          "توقف: لا عمل حقيقي على سلسلة "
                          "لم تجتز الاختبار المضبوط")}


def command_envelope(command, target, timeout_s=30):
    """مغلّف أمر المنظّم الواحد: مفتاح عدم تكرار
    حتمي من الأمر والهدف فلا يُرسل مرتين عند إعادة
    المحاولة، ومهلة صريحة لكل أمر."""
    cmd = str(command or "").strip()
    tgt = str(target or "").strip()
    if not cmd or not tgt:
        raise ValueError("أمر وهدف مطلوبان")
    timeout = _num(timeout_s, "المهلة")
    if timeout <= 0 or timeout > 600:
        raise ValueError("مهلة الأمر 1-600 ثانية")
    key = hashlib.sha256(
        (tgt + "\0" + cmd).encode("utf-8")).hexdigest()[:16]
    return {"idempotency_key": key, "target": tgt,
            "timeout_s": timeout,
            "on_timeout_ar": "توقف واسأل؛ لا إعادة إرسال "
                             "بنفس المفتاح إلا بعد تحقق "
                             "أن الأول لم يصل"}


def latency_claim_audit(hop_ms, claimed_total_ms):
    """ادعاء زمن سلسلة يُقاس لكل قفزة: مجموع القفزات
    المقاسة وحده يقارن بالادعاء؛ قفزة بلا قياس تجعل
    الادعاء «لم أتحقق» مهما بدا معقولًا."""
    if not isinstance(hop_ms, (list, tuple)) or not hop_ms:
        raise ValueError("قياسات قفزات مطلوبة")
    claimed = _num(claimed_total_ms, "الزمن المدعى")
    measured = []
    for value in hop_ms:
        if value is None:
            return {"verdict": "unverified",
                    "reason_ar": "قفزة بلا قياس؛ الادعاء "
                                 "لم أتحقق منه"}
        measured.append(_num(value, "زمن قفزة"))
    total = sum(measured)
    return {"verdict": "supported" if total <= claimed
            else "refuted",
            "measured_total_ms": total,
            "claimed_total_ms": claimed,
            "hops": len(measured)}


def device_bridge_gate(own_device=False, screen_lock=False,
                       credential_fields=False,
                       session_minutes=0,
                       physical_disconnect=False):
    """جسر جهاز (USB/ADB/وصولية): جهاز المستخدم
    وحده، قفل شاشة، لا حقول بيانات دخول في متناول
    الأتمتة، جلسة محدودة، وفصل فيزيائي يقطع فورًا."""
    problems = []
    if not own_device:
        problems.append("الجهاز ليس جهاز المستخدم نفسه")
    if not screen_lock:
        problems.append("لا قفل شاشة على الجهاز")
    if credential_fields:
        problems.append("حقول كلمة سر/كود في متناول الأتمتة")
    minutes = _num(session_minutes, "مدة الجلسة")
    if minutes <= 0 or minutes > 120:
        problems.append("جلسة بلا سقف أو أطول من ساعتين")
    if not physical_disconnect:
        problems.append("لا فصل فيزيائي يقطع التحكم فورًا")
    return {"allowed": not problems, "problems_ar": problems}


def plan_link_relay_patterns(cfg=None):
    """خطة الجولة: بوابات وجرد فقط، بلا شبكة ولا
    تحكم في جهاز ولا تجاوز موافقة."""
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("جرد قفزات السلسلة وحدود ثقتها "
                          "وموافقة محفوظة للمستخدم وحده "
                          "تُجمَّع لمراجعة واحدة وحلقة "
                          "اختبار مضبوط قبل العمل ومفتاح "
                          "عدم تكرار ومهلة لكل أمر؛ لا "
                          "أتمتة تضغط موافق نيابة عنه"),
            "rejected": list(REJECTED),
            "gates": ["hop_chain_audit",
                      "approval_preservation",
                      "approval_queue", "canary_loop",
                      "command_envelope",
                      "latency_claim_audit",
                      "device_bridge_gate"],
            "approval_rule_ar": ("بطاقة الموافقة خطوة "
                                 "المستخدم وحده؛ تُجمَّع "
                                 "المعلقات لمراجعة واحدة "
                                 "ولا تُؤتمت ولا تُتجاوز")}
