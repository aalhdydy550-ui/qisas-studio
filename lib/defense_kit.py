#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة الدفاع — أنماط منشور نموذج اختراق مفتوح، من الصفر ودفاعيًا فقط.

المصدر (2026-12-16): منشور AraGeek عن نموذج DeepSeek مفتوح
تصدّر اختبارات أمن سيبراني (37/100 مهمة، 28 من أول محاولة،
1.08 دولار للمهمة الناجحة، بلا رفض أمني)، وأقوى نتائجه في
التحكم بالصلاحيات وتسجيل الدخول وإدارة الجلسات. التعليقات
منقسمة بين إعجاب وشك في المقارنة ورفض فعلي عند التجربة.

المفيد القابل للتعديل دفاعي لا هجومي: إن صارت أدوات الاختراق
رخيصة وبلا رفض، فالرد العملي تقوية حساباتنا نحن — لا بناء
أداة اختراق ولا إزالة رفض لأغراض هجومية:
- ``audit``: قائمة تدقيق حساب واحد: دخول بخطوتين، جلسات نشطة،
  صلاحيات تطبيقات، كلمة سر فريدة، استرداد — بدرجة ونواقص.
- ``incident``: فرز حادث أمني (محاولة دخول/إلغاء اشتراك/تسجيل
  غريب): أسئلة حاسمة «هل كان منك؟» وخطوات إغلاق مرتبة.
- ``benchmark``: مقارنة نماذج بتكلفة المهمة الناجحة ومعدل
  النجاح من أول محاولة — لمهامنا المشروعة (كتابة/تلخيص)،
  مع تنبيه أن «بلا رفض» ليس ميزة شراء عندنا.
- ``gate``: بوابة قبل اعتماد أي نموذج/أداة خارجية: مصدر رسمي،
  كوكيز/جلسات مرفوضة، تكلفة معلومة، وبديل محلي.
"""
from __future__ import annotations

AUDIT_ITEMS = (
    ("two_factor", "تحقق بخطوتين مفعّل"),
    ("unique_password", "كلمة سر فريدة لا تُستخدم في موقع آخر"),
    ("sessions_reviewed", "الجلسات النشطة مراجعة ولا غريب فيها"),
    ("app_permissions", "صلاحيات التطبيقات المرتبطة مراجعة"),
    ("recovery_current", "وسائل الاسترداد (بريد/هاتف) محدّثة"),
    ("alerts_on", "تنبيهات الدخول الجديد مفعّلة"),
)


def audit(account: str, answers: dict) -> dict:
    """تدقيق حساب: answers مفاتيح AUDIT_ITEMS بقيم bool."""
    missing = [label for key, label in AUDIT_ITEMS if not answers.get(key)]
    done = len(AUDIT_ITEMS) - len(missing)
    return {
        "account": account,
        "score": f"{done}/{len(AUDIT_ITEMS)}",
        "missing": missing,
        "verdict": "محمي" if not missing else "يحتاج إغلاق نواقص قبل أي ربط جديد",
    }


def incident(kind: str, was_user: bool | None) -> dict:
    """فرز حادث: was_user None يعني لم يُحسم بعد — سؤال واحد أولًا."""
    if was_user is None:
        return {"status": "open", "next": "اسأل صاحب الحساب وحده: هل كان هذا منك؟ لا تُغلق قبل إجابته"}
    if was_user:
        return {"status": "closed", "next": "سجّل أنه منه بتاريخه، ولا خطوات إضافية"}
    steps = [
        "غيّر كلمة السر من جهاز موثوق",
        "أنهِ كل الجلسات النشطة عدا جلستك",
        "فعّل التحقق بخطوتين إن لم يكن مفعّلًا",
        "راجع صلاحيات التطبيقات المرتبطة وألغِ الغريب",
        "راجع وسائل الاسترداد والبريد الاحتياطي",
    ]
    return {"status": "open", "kind": kind, "steps": steps,
            "next": "خطوات بيده على هاتفه؛ يُغلق بقوله تمت الحماية"}


def benchmark(rows: list[dict]) -> dict:
    """مقارنة نماذج لمهام مشروعة: نجاح، نجاح أول محاولة، تكلفة الناجحة."""
    scored = []
    for r in rows:
        total = max(int(r.get("total", 0)), 1)
        ok = int(r.get("success", 0))
        first = int(r.get("first_try", 0))
        cost = float(r.get("cost_total", 0.0))
        scored.append({
            "model": r.get("model", "?"),
            "success_rate": round(ok / total, 3),
            "first_try_rate": round(first / total, 3),
            "cost_per_success": round(cost / ok, 4) if ok else None,
        })
    best = min((s for s in scored if s["cost_per_success"] is not None),
               key=lambda s: s["cost_per_success"], default=None)
    return {"rows": scored, "cheapest_effective": best,
            "note": "«بلا رفض» ليس معيار شراء؛ المعيار نجاح مهمتنا المشروعة وتكلفتها"}


def gate(tool: str, official_source: bool, needs_cookies: bool,
         cost_known: bool, local_alt: bool) -> dict:
    """بوابة اعتماد أداة/نموذج خارجي قبل أي تثبيت أو ربط."""
    blockers = []
    if not official_source:
        blockers.append("لا مصدر رسمي موثّق")
    if needs_cookies:
        blockers.append("يطلب كوكيز/جلسات حساباتنا — مرفوض")
    if not cost_known:
        blockers.append("التكلفة غير معلومة — لا اعتماد بلا مبلغ صريح")
    return {"tool": tool, "approved": not blockers, "blockers": blockers,
            "fallback": "البديل المحلي/من الصفر" if local_alt else "ابنِ النمط من الصفر"}
