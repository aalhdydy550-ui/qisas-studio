#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط رابط وكيل آمن (PCP) — 2026-12-26، من الصفر.

منشور The World of Data ‏26 ديسمبر 2026 عن PCP — Pirate
Context Protocol (thom-heinrich/piratecontextprotocol،
MIT، خادم مرجعي 0.5.10، أُنشئ 20 ديسمبر 2026): رابط
HTTPS واحد يفتحه أي LLM متصل فيقرأ حالة تطبيق وينفّذ
إجراءات بصلاحيات يحددها المالك وقابلة للإلغاء، بلا
Plugin/SDK، واتصال MCP بلقطات. المشروع نفسه يحذّر:
الرابط حامل صلاحية (من يملكه يستعملها)، والكتابة بـGET
تخالف دلالة الطرق الآمنة فالمعاينة التلقائية/prefetch قد
تنفّذ أول كتابة رغم حماية الإعادة.

حدّنا الصريح عندنا: قراءة افتراضيًا، أي كتابة طلب معلّق
لا ينفّذ إلا بموافقة صريحة داخل التطبيق (لا GET صامت
يغيّر حالة، لا ضغط موافقات بالنيابة)، توكن قابل للإلغاء
فورًا، شبكة محلية/نفقنا فقط لا رابط عام، وبلا أسرار أو
كوكيز حسابات. هذه الوحدة نموذج الحالة الآمن نفسه الذي
يعمل في تطبيق الهاتف التجريبي، قابلة للاختبار بلا شبكة.
"""
import hmac
import secrets

UNAVAILABLE = "غير متاح"


class PhoneLinkState:
    """حالة تطبيق هاتف خلف رابط وكيل: قراءة + طلبات معلّقة."""

    def __init__(self, app_name="ورشتي", token=None):
        self.app_name = app_name
        self._token = token or secrets.token_urlsafe(24)
        self.notes = []
        self.pending = []
        self._seq = 0

    @property
    def token(self):
        return self._token

    def revoke(self):
        """إلغاء فوري: توكن جديد والقديم ميت، المعلّق يُمسح."""
        self._token = secrets.token_urlsafe(24)
        self.pending = []
        return self._token

    def _authorized(self, token):
        return bool(token) and hmac.compare_digest(
            str(token), self._token)

    def read(self, token):
        """صفحة أولى: حالة + إجراءات متاحة (NEXT/HELP)."""
        if not self._authorized(token):
            return {"ok": False, "reason": "unauthorized"}
        return {
            "ok": True, "app": self.app_name,
            "notes": list(self.notes),
            "pending_count": len(self.pending),
            "actions": ["add_note"],
            "help": "اطلب add_note بنص، والتنفيذ بعد موافقة "
                    "صاحب الهاتف داخل التطبيق",
        }

    def request_write(self, token, action, text=""):
        """GET كتابة = طلب معلّق فقط؛ لا تغيير حالة أبدًا.

        هذا هو خط الدفاع ضد المعاينة التلقائية: فتح الرابط
        (prefetch/معاينة محادثة) ينشئ طلبًا مرئيًا لصاحب
        الهاتف ولا يضيف ملاحظة ولا ينفّذ شيئًا.
        """
        if not self._authorized(token):
            return {"ok": False, "reason": "unauthorized"}
        if action != "add_note" or not str(text).strip():
            return {"ok": False, "reason": "bad_action"}
        self._seq += 1
        req = {"id": self._seq, "action": action,
               "text": str(text).strip()[:500],
               "status": "pending_owner_approval"}
        self.pending.append(req)
        return {"ok": True, "executed": False, **req}

    def approve(self, request_id):
        """موافقة صاحب الهاتف داخل التطبيق وحدها تنفّذ."""
        for req in list(self.pending):
            if req["id"] == request_id:
                self.pending.remove(req)
                self.notes.append(req["text"])
                return {"ok": True, "executed": True,
                        "notes": list(self.notes)}
        return {"ok": False, "reason": "not_found"}

    def reject(self, request_id):
        for req in list(self.pending):
            if req["id"] == request_id:
                self.pending.remove(req)
                return {"ok": True, "executed": False}
        return {"ok": False, "reason": "not_found"}


def link_safety_gate(*, public_url, write_via_get,
                     owner_approval_in_app, revocable,
                     scoped_permissions, secrets_in_link):
    """بوابة أي رابط وكيل قبل مشاركته — فشل مغلق."""
    problems = []
    if public_url:
        problems.append("رابط عام مكشوف للإنترنت مرفوض؛ "
                        "محلي/نفقنا فقط")
    if write_via_get and not owner_approval_in_app:
        problems.append("كتابة بـGET بلا موافقة داخل "
                        "التطبيق: المعاينة تنفّذها")
    if not revocable:
        problems.append("صلاحية غير قابلة للإلغاء فورًا")
    if not scoped_permissions:
        problems.append("صلاحيات غير محصورة بفعل/بيانات")
    if secrets_in_link:
        problems.append("سر/كوكيز داخل الرابط")
    return {"ok": not problems, "problems": problems,
            "detail_ar": "رابط وكيل آمن بحدودنا" if not problems
            else "؛ ".join(problems)}


def plan_pcp_link_patterns(cfg=None):
    return {
        "paid": False, "network": False,
        "detail_ar": "رابط وكيل: قراءة افتراضيًا وكتابة "
                     "معلّقة بموافقة داخل التطبيق وتوكن "
                     "قابل للإلغاء ومحلي فقط (بند 88)",
    }
