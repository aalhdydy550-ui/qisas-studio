#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة وكيل برمجة محلي — أنماط OpenCode من الصفر.

المصدر (2026-12-17): OpenCode (opencode.ai)، وكيل برمجة
مفتوح المصدر يعمل في الطرفية/سطح المكتب، نماذج مجانية بلا
حساب أو مزوّدون بمفاتيح المستخدم، جلسات ومهارات وMCP
وإضافات وSDK. ثُبّت فعليًا في الـhome بعد فحص سكربت
التثبيت ساكنًا (ينزّل حزمة npm الرسمية إلى ~/.opencode/bin
ويعدّل ملف الشل ما لم يُطلب --no-modify-path).

البديل أنماط عامة معاد بناؤها من الصفر لاستوديونا:
- ``free_models``: كتالوج النماذج المجانية المرصودة حيًا
  بلا حساب، موسومة بتاريخ الرصد لا وعدًا دائمًا.
- ``pick_model``: اختيار نموذج لمهمة برمجة بلا مفتاح مدفوع.
- ``session_plan``: خطة جلسة وكيل (هدف/نطاق ملفات/تحقق).
- ``permission_gate``: بوابة أذونات ترفض الكوكيز والمفاتيح
  المدفوعة والموافقة التلقائية خارج مجلد عمل معزول.
- ``install_audit``: قائمة فحص سكربت تثبيت خارجي قبل تشغيله.
- ``task_spec``: مواصفة مهمة وكيل قابلة للتحقق بنتيجة واحدة.
"""
from __future__ import annotations

# رُصدت حيًا بأمر `opencode models` في 2026-12-17 (v2.5.1)
# بلا تسجيل دخول. القائمة تتغير من المزوّد؛ لا تُعامل كوعد.
FREE_MODELS = (
    "opencode/big-pickle",
    "opencode/deepseek-v4.1-flash-free",
    "opencode/flint-40b-free",
    "opencode/hy4-flash-free",
    "opencode/iceman-free",
    "opencode/mimo-v2.6-flash-free",
    "opencode/muse-ember-1.1-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/nemotron-3.5-super-vl-free",
    "opencode/seaglass-alpha-free",
    "opencode/subq-savant-1.4-free",
    "opencode/tidepool-alpha-free",
    "opencode/tinsel-alpha-free",
)
DEFAULT_FREE_MODEL = "opencode/deepseek-v4.1-flash-free"


def free_models():
    """النماذج المجانية المرصودة بلا حساب، مع تاريخ الرصد."""
    return {"observed": "2026-12-17", "version": "2.5.1",
            "models": list(FREE_MODELS),
            "note": "قائمة المزوّد تتغير؛ تحقق بـ opencode models"}


def pick_model(prefer="", allow_paid=False, paid_approved=False):
    """اختر نموذجًا: مجاني افتراضيًا، والمدفوع بموافقة مبلغ فقط."""
    if prefer and prefer in FREE_MODELS:
        return {"model": prefer, "free": True, "needs_account": False}
    if prefer and not allow_paid:
        raise ValueError("نموذج غير مجاني مرصود؛ المدفوع يحتاج موافقة مبلغ")
    if allow_paid and not paid_approved:
        raise ValueError("لا نموذج مدفوع بلا موافقة صريحة على الخدمة والمبلغ")
    if prefer:
        return {"model": prefer, "free": False, "needs_account": True}
    return {"model": DEFAULT_FREE_MODEL, "free": True,
            "needs_account": False}


def session_plan(goal, workdir, verify=""):
    """خطة جلسة وكيل واحدة: هدف ونطاق وتحقق قبل الإبلاغ."""
    if not goal.strip():
        raise ValueError("هدف الجلسة فارغ")
    if not workdir.strip():
        raise ValueError("مجلد العمل فارغ")
    return {"goal": goal, "workdir": workdir,
            "verify": verify or "اختبارات/فحص فعلي قبل إبلاغ الإكمال",
            "steps": ["اقرأ السياق", "نفّذ أصغر تغيير كامل",
                      "تحقق فعليًا", "أبلغ بنتيجة واحدة"]}


def permission_gate(*, needs_cookies=False, needs_paid_key=False,
                    auto_approve=False, sandboxed=False,
                    touches_accounts=False):
    """أسباب الرفض؛ قائمة فارغة تعني مسموحًا."""
    reasons = []
    if needs_cookies:
        reasons.append("كوكيز/جلسات حسابات مرفوضة")
    if needs_paid_key:
        reasons.append("مفتاح مدفوع يحتاج موافقة مبلغ صريحة")
    if auto_approve and not sandboxed:
        reasons.append("موافقة تلقائية خارج مجلد معزول مرفوضة")
    if touches_accounts:
        reasons.append("لمس حسابات المستخدم خطوة بيده فقط")
    return reasons


def install_audit(script_text):
    """فحص ساكن لسكربت تثبيت: وجهات وآثار جانبية ظاهرة."""
    text = script_text or ""
    return {
        "downloads": "curl" in text or "wget" in text,
        "modifies_shell": any(s in text for s in
                              (".bashrc", ".zshrc", ".profile")),
        "uses_sudo": "sudo" in text,
        "home_install": "$HOME" in text or "~/" in text,
        "asks_secrets": any(s in text.lower() for s in
                            ("api_key", "password", "cookie")),
    }


def task_spec(title, outcome, files=(), verify=""):
    """مواصفة مهمة وكيل: نتيجة واحدة وملفات وتحقق."""
    if not title.strip() or not outcome.strip():
        raise ValueError("عنوان المهمة ونتيجتها مطلوبان")
    return {"title": title, "outcome": outcome,
            "files": list(files),
            "verify": verify or "نتيجة قابلة للفحص لا وعد"}


import json as _json


def dispatch(args):
    action = args.action
    if action == "models":
        return free_models()
    if action == "pick":
        return pick_model(args.prefer, allow_paid=args.allow_paid,
                          paid_approved=args.paid_approved)
    if action == "session":
        return session_plan(args.goal, args.workdir, args.verify)
    if action == "gate":
        reasons = permission_gate(
            needs_cookies=args.needs_cookies,
            needs_paid_key=args.needs_paid_key,
            auto_approve=args.auto_approve,
            sandboxed=args.sandboxed,
            touches_accounts=args.touches_accounts)
        return {"approved": not reasons, "reasons": reasons}
    if action == "audit":
        with open(args.file, encoding="utf-8") as fh:
            return install_audit(fh.read())
    if action == "task":
        return task_spec(args.title, args.outcome, args.file_list,
                         args.verify)
    raise ValueError("إجراء غير معروف: %s" % action)


def _human(result):
    if "models" in result:
        return ("نماذج مجانية مرصودة %s (v%s): %d — %s"
                % (result["observed"], result["version"],
                   len(result["models"]), result["note"]))
    if "model" in result:
        return ("النموذج: %s (%s، %s)"
                % (result["model"],
                   "مجاني" if result["free"] else "مدفوع",
                   "يحتاج حسابًا" if result["needs_account"]
                   else "بلا حساب"))
    if "steps" in result:
        return ("جلسة «%s» في %s: %s — تحقق: %s"
                % (result["goal"], result["workdir"],
                   " ← ".join(result["steps"]), result["verify"]))
    if "approved" in result:
        return ("الأذونات مسموحة" if result["approved"]
                else "مرفوض: " + "؛ ".join(result["reasons"]))
    if "downloads" in result:
        flags = [k for k, v in result.items() if v]
        return "فحص سكربت التثبيت: " + (", ".join(flags) or "لا أعلام")
    if "outcome" in result:
        return ("مهمة «%s»: %s — تحقق: %s"
                % (result["title"], result["outcome"],
                   result["verify"]))
    return _json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "opencode-kit",
        help="عدّة وكيل برمجة محلي أصلية (أنماط OpenCode من "
             "الصفر بلا مفاتيح مدفوعة ولا كوكيز): models "
             "النماذج المجانية المرصودة بلا حساب، pick اختيار "
             "نموذج (المدفوع بموافقة مبلغ فقط)، session خطة "
             "جلسة وكيل بهدف ونطاق وتحقق، gate بوابة أذونات، "
             "audit فحص ساكن لسكربت تثبيت، task مواصفة مهمة "
             "قابلة للتحقق")
    p.add_argument("action", choices=["models", "pick", "session",
                                      "gate", "audit", "task"])
    p.add_argument("--prefer", default="", help="نموذج مفضل (pick)")
    p.add_argument("--allow-paid", action="store_true",
                   help="السماح بمدفوع (pick)")
    p.add_argument("--paid-approved", action="store_true",
                   help="موافقة مبلغ صريحة (pick)")
    p.add_argument("--goal", default="", help="هدف الجلسة (session)")
    p.add_argument("--workdir", default="", help="مجلد العمل (session)")
    p.add_argument("--verify", default="",
                   help="طريقة التحقق (session/task)")
    p.add_argument("--needs-cookies", action="store_true",
                   help="يطلب كوكيز/جلسات (gate)")
    p.add_argument("--needs-paid-key", action="store_true",
                   help="يطلب مفتاحًا مدفوعًا (gate)")
    p.add_argument("--auto-approve", action="store_true",
                   help="موافقة تلقائية (gate)")
    p.add_argument("--sandboxed", action="store_true",
                   help="داخل مجلد معزول (gate)")
    p.add_argument("--touches-accounts", action="store_true",
                   help="يلمس حسابات المستخدم (gate)")
    p.add_argument("--file", default="",
                   help="ملف سكربت التثبيت (audit)")
    p.add_argument("--title", default="", help="عنوان المهمة (task)")
    p.add_argument("--outcome", default="", help="نتيجة المهمة (task)")
    p.add_argument("--file-list", action="append", default=[],
                   help="ملف في نطاق المهمة — يكرر (task)")
    return p


__all__ = ["FREE_MODELS", "DEFAULT_FREE_MODEL", "free_models",
           "pick_model", "session_plan", "permission_gate",
           "install_audit", "task_spec", "dispatch", "register"]
