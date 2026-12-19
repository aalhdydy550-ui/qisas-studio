# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط Hermes Agent المشروعة المبنية من الصفر (2026-12-19).

المصدر: منشور إبراهيم خليل 19 ديسمبر 2026 عن Hermes Agent
من Nous Research (MIT حسب المنشور ومصادر عامة)، وتحقق ويب
عام في اليوم نفسه. لم يُنزَّل المشروع ولم يُشغَّل ولم تُنسخ
شيفرته، وبلا كوكيز حساب وبلا اتصال بخوادمه.

الحقيقة المقاسة للادعاء: «التحسين الذاتي» هنا تحسين للحزام
المحيط بالنموذج (ذاكرة Markdown + SQLite/FTS5 + ملفات
مهارات إجرائية)، لا إعادة كتابة أوزان النموذج. النموذج ثابت؛
الذي يتحسن هو الذاكرة والإجراءات.

المبني هنا من الصفر وموصول بخطة اليوم بلا أمر جديد:
حلقة تعلّم مغلقة (مهمة معقدة/تصحيح → مسودة مهارة للمراجعة
لا كتابة صامتة)، ذاكرة لقطة مجمدة بسقوف حروف، بحث جلسات
FTS5 محلي فعلي، منسّق مهارات (stale/archive بلا حذف)،
اختيار خلفية تنفيذ آمن، بوابات قنوات/نماذج، خطة RPC
لخطوات متعددة في دور واحد، معاينة ترحيل بلا أسرار، وخطة
مسارات تدريب بموافقة وتنقيح.

المرفوض بالاسم: تثبيت/تشغيل وكيل خارجي بحسابات المستخدم أو
كوكيزها، إرسال رسائل باسمه بلا موافقة، خلفيات سحابية مدفوعة
بلا موافقة مبلغ، استيراد إعدادات/ذاكرة تحمل أسرارًا أو
كوكيز، رفع مسارات تدريب لجهة خارجية، تعديل ذاتي صامت
للمهارات/الذاكرة بلا مراجعة، وادعاء تعلّم أوزان.
"""

import hashlib
import math
import re
import sqlite3

CHECKED = "2026-12-19"
MEMORY_CAP = 2200
USER_CAP = 1375
SKILL_MIN_CALLS = 5
STALE_DAYS = 14
ARCHIVE_DAYS = 30

REJECTED = (
    "external_agent_with_user_accounts_or_cookies",
    "send_messages_as_user_without_approval",
    "paid_cloud_backend_without_amount_approval",
    "import_settings_or_memory_with_secrets_or_cookies",
    "upload_training_trajectories_externally",
    "silent_self_edit_of_skills_or_memory",
    "claim_weight_learning",
)

_SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|cookie)\s*[:=]"
    r"|(?i:\bbearer\s+\S+)"
    r"|\b(?:sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{8,}"
    r"|github_pat_[A-Za-z0-9_]{8,}|xox[baprs]-[A-Za-z0-9-]{8,})"
    r"|(?i:(?:password|كلمة السر|كلمه السر)\s+(?:is|هي)\s+\S+)")


def _slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")
    return s[:48] or "learned-skill"


def learning_loop_plan(title, tool_calls=0, outcome="success",
                       correction=False, steps=None):
    """مهمة معقدة (5+ نداءات) أو تصحيح → مسودة مهارة للمراجعة."""
    if isinstance(tool_calls, bool) or not isinstance(
            tool_calls, (int, float)) or not math.isfinite(tool_calls):
        calls = 0
    else:
        calls = int(tool_calls)
    worthy = outcome == "success" and (calls >= SKILL_MIN_CALLS
                                       or correction is True)
    draft = None
    if worthy:
        draft = {
            "name": _slug(title),
            "sections": ["متى تُستخدم", "الخطوات المثبتة",
                         "أخطاء وقعت وإصلاحها", "التحقق"],
            "steps": [str(s) for s in (steps or [])][:20],
            "write_mode": "draft_for_review",
        }
    return {"create_skill": worthy, "draft": draft,
            "auto_write": False, "weight_learning": False,
            "reason_ar": ("مسودة مهارة للمراجعة" if worthy else
                          "مهمة بسيطة/غير ناجحة — لا مهارة")}


def memory_budget(memory_text="", user_text=""):
    """لقطة مجمدة بسقوف: ذاكرة 2200 حرف ومستخدم 1375."""
    mem, usr = str(memory_text or ""), str(user_text or "")
    snap = hashlib.sha256(
        (mem + "\0" + usr).encode("utf-8")).hexdigest()[:16]
    return {
        "memory_chars": len(mem), "memory_cap": MEMORY_CAP,
        "memory_over": max(0, len(mem) - MEMORY_CAP),
        "user_chars": len(usr), "user_cap": USER_CAP,
        "user_over": max(0, len(usr) - USER_CAP),
        "snapshot": snap, "frozen_at_session_start": True,
        "action_ar": ("قصّ الأقدم/الأقل أولوية قبل الإضافة"
                      if len(mem) > MEMORY_CAP
                      or len(usr) > USER_CAP else "ضمن السقف"),
    }


class SessionIndex:
    """بحث جلسات محلي فعلي بـSQLite FTS5 مع سلسلة أب/ابن."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        try:
            self.db.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS sessions "
                "USING fts5(session_id, parent_id, body)")
            self.fts5 = True
        except sqlite3.Error:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS sessions "
                "(session_id TEXT, parent_id TEXT, body TEXT)")
            self.fts5 = False

    def add(self, session_id, body, parent_id=""):
        text = str(body or "")
        if _SECRET_RE.search(text):
            return {"added": False, "reason": "secret_like_content"}
        self.db.execute("INSERT INTO sessions VALUES (?,?,?)",
                        (str(session_id), str(parent_id or ""), text))
        self.db.commit()
        return {"added": True, "fts5": self.fts5}

    def search(self, query, limit=5):
        if isinstance(limit, bool) or not isinstance(limit, (int, float)) or not math.isfinite(limit):
            limit = 5
        limit = max(1, min(50, int(limit)))
        q = " ".join(re.findall(r"\w+", str(query or ""), re.UNICODE))
        if not q:
            return []
        try:
            if self.fts5:
                rows = self.db.execute(
                    "SELECT session_id, parent_id, body FROM sessions "
                    "WHERE sessions MATCH ? LIMIT ?",
                    (q, int(limit))).fetchall()
            else:
                rows = self.db.execute(
                    "SELECT session_id, parent_id, body FROM sessions "
                    "WHERE body LIKE ? LIMIT ?",
                    ("%" + q + "%", int(limit))).fetchall()
        except sqlite3.Error:
            return []
        return [{"session_id": r[0], "parent_id": r[1],
                 "snippet": r[2][:160]} for r in rows]


def skill_curator(skills):
    """stale بعد 14 يومًا وarchive بعد 30 — بلا حذف أبدًا."""
    out = []
    for s in skills or []:
        if not isinstance(s, dict):
            continue
        days = s.get("unused_days")
        days = days if isinstance(days, (int, float)) \
            and not isinstance(days, bool) \
            and math.isfinite(days) and days >= 0 else 0
        protected = any(s.get(k) is True for k in ("pinned", "cron_linked", "hub_installed"))
        if protected:
            action = "keep_protected"
        elif days >= ARCHIVE_DAYS:
            action = "archive"
        elif days >= STALE_DAYS:
            action = "mark_stale"
        else:
            action = "keep"
        out.append({"name": str(s.get("name") or ""),
                    "action": action, "delete": False})
    return out


def terminal_backend_plan(untrusted=False, needs_gpu=False,
                          own_ssh_host=False, paid_approved=False):
    """محلي افتراضيًا؛ غير الموثوق معزول؛ المدفوع بموافقة مبلغ."""
    if needs_gpu is True and paid_approved is not True:
        return {"backend": "local", "paid": False,
                "blocked_ar": "GPU سحابي يحتاج موافقة مبلغ؛ "
                              "البديل المجاني المشروع أولًا"}
    if needs_gpu is True:
        return {"backend": "local", "paid": False,
                "blocked_ar": "لا خلفية GPU مهيأة هنا؛ البديل المجاني المشروع أولًا"}
    if untrusted is True:
        return {"backend": "docker_isolated", "paid": False,
                "network": "off_by_default"}
    if own_ssh_host is True:
        return {"backend": "ssh_own_host", "paid": False,
                "requires": "explicit_host_approval"}
    return {"backend": "local", "paid": False}


def gateway_plan(channel, own_account=False, send_approved=False):
    """قنوات مراسلة: حسابه فقط، والإرسال بموافقة صريحة."""
    allowed = own_account is True
    return {"channel": str(channel or ""), "read_plan": allowed,
            "send": bool(allowed and send_approved is True),
            "cookies": False,
            "reason_ar": ("حسابه وبموافقة إرسال" if allowed
                          and send_approved is True else
                          "لا إرسال باسمه بلا حسابه وموافقته")}


def model_router_plan(providers):
    """نموذج-محايد: محلي/مجاني مشروع أولًا، المدفوع بموافقة."""
    ranked = []
    for p in providers or []:
        if not isinstance(p, dict) or not p.get("name"):
            continue
        paid = p.get("paid") is True
        ranked.append({
            "name": str(p["name"]), "paid": paid,
            "usable": p.get("available") is True
            and (not paid or p.get("amount_approved") is True),
            "local": p.get("local") is True})
    ranked.sort(key=lambda r: (not r["usable"], r["paid"],
                               not r["local"]))
    return {"ranked": ranked,
            "chosen": next((r["name"] for r in ranked
                            if r["usable"]), None),
            "switch_on_429": False}


def rpc_workflow_plan(steps):
    """خطوات أدوات متعددة في دور واحد بقائمة سماح وبوابة خطر."""
    safe, gated = [], []
    for s in steps or []:
        if not isinstance(s, dict) or not s.get("tool"):
            continue
        (gated if s.get("dangerous") is True or s.get("external_send") is True
         else safe).append(str(s["tool"]))
    return {"one_turn_safe": safe, "needs_approval": gated,
            "context_saved_steps": len(safe),
            "allowlist_only": True}


def migration_preview(items):
    """معاينة ترحيل قبل التنفيذ؛ الأسرار/الكوكيز مستبعدة."""
    keep, drop = [], []
    for it in items or []:
        name = str(it.get("name") or "") if isinstance(it, dict) \
            else str(it or "")
        if not name:
            continue
        norm = name.strip().lower()
        base = norm.rsplit("/", 1)[-1]
        if _SECRET_RE.search(name) or re.search(
                r"(?i)(cookie|token|secret|password|api[_-]?key"
                r"|credential|id_rsa|id_ed25519|\.env\b)",
                norm) or base in ("id_rsa", "id_ed25519",
                "credentials.json", ".env", ".netrc") or \
                re.search(r"\.(?:env|key|pem)(?:\.|$)", norm):
            drop.append(name)
        else:
            keep.append(name)
    return {"preview": True, "import": keep, "excluded": drop,
            "executed": False}


def trajectory_plan(consent=False, upload=False):
    """مسارات تدريب: محلي وبموافقة ومنقّحة فقط؛ لا رفع."""
    return {"enabled": consent is True and upload is not True,
            "local_only": True, "redact_secrets": True,
            "upload": False,
            "reason_ar": ("محلي منقّح بموافقة" if consent is True
                          and upload is not True else
                          "لا مسارات بلا موافقة أو مع رفع خارجي")}


def plan_hermes_patterns(cfg=None, title="", tool_calls=0):
    loop = learning_loop_plan(title or "daily-video", tool_calls)
    budget = memory_budget()
    return {
        "paid": False, "network": False, "checked": CHECKED,
        "learning_loop": loop, "memory_budget": budget,
        "curator": {"stale_days": STALE_DAYS,
                    "archive_days": ARCHIVE_DAYS, "delete": False},
        "backend": terminal_backend_plan(),
        "rejected": list(REJECTED),
        "detail_ar": (
            "حلقة تعلّم Hermes من الصفر: ذاكرة لقطة بسقوف "
            "2200/1375، بحث جلسات FTS5 محلي، مسودة مهارة بعد "
            "مهمة معقدة للمراجعة لا كتابة صامتة، ومنسّق "
            "stale/archive بلا حذف — بلا وكيل خارجي بحساباته "
            "وبلا ادعاء تعلّم أوزان، وفشلها لا يعطّل النشر"),
    }
