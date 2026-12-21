#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سياسات تشغيل غير مراقب — جولة OpenWorker الثانية (2026-12-13).

أنماط مكيفة من الصفر من وصف OpenWorker العلني (``docs/headless.md``
وREADME): فصل «الموافقة» عن «الإجابة» بمفتاحي mode/attendance،
إجابة تلقائية بقاعدة ثابتة مسجلة لا بحكم نموذج، عقد رموز خروج
مستقر، حدّ بايتات لنتيجة الأداة مع سكب النص الكامل لملف، إعادة
محاولة متباعدة للعابر فقط، سلّم استقلالية مكتسبة (موافقات متكررة
تقترح قاعدة دائمة قابلة للإلغاء وتنتهي، والرفض يُنزل)، جذور
مساحة عمل موثوقة (غير الموثوق قراءة فقط)، قائمة سماح مضيفين
بأسماء دقيقة بلا wildcards، واستبدال مجلد آمن بقفل ونسخة
احتياطية خارج المجلد النشط واسترجاع عند فشل التفعيل (نمط مثبّت
المهارات عندهم)، وملخص دور يعدّ التغييرات والقراءات والفشل.
لا كود منقول ولا حكم LLM كضمان أمان.
"""
import hashlib
import json
import os
import shutil
import tempfile
import time

AUTO_ANSWER = ("لا أحد متاح. اختر الخيار الأقل تدميرًا الذي يحقق "
               "المهمة كما كُتبت.")
RETRY_WAITS = (2, 5, 10, 30, 60, 120, 240, 300, 300)
PERMANENT_MARKERS = ("invalid api key", "unauthorized", "401",
                     "403", "context_length", "context overflow",
                     "model not found", "invalid model")
EXIT_CODES = {"finished": 0, "crashed_no_record": 1,
              "bad_command_line": 2, "stopped_early": 3,
              "interrupted": 130}


def attendance_decide(kind, attendance="inbox", terminal=False,
                      mode="ask"):
    """ماذا يحدث لطلب يحتاج إنسانًا بلا إنسان؟

    kind: question|folder|install|approval.
    attendance: attended|inbox|auto. لا تعليق أبدًا (nothing hangs).
    """
    if attendance == "attended" or terminal:
        return {"action": "ask_human", "recorded": True}
    if attendance == "inbox":
        return {"action": "park_inbox", "recorded": True}
    if attendance != "auto":
        raise ValueError("attendance غير معروف: %s" % attendance)
    if kind == "question":
        return {"action": "auto_answer", "answer": AUTO_ANSWER,
                "recorded": True}
    if kind == "folder":
        return {"action": "decline_by_rule",
                "guidance": "اعمل داخل مساحة العمل واذكر الناقص",
                "recorded": True}
    if kind == "install":
        return {"action": "install_pinned_verified", "recorded": True}
    if kind == "approval":
        if mode in ("bypass-approvals",):
            return {"action": "cleared_by_mode", "recorded": True}
        return {"action": "refuse_recorded", "recorded": True}
    raise ValueError("kind غير معروف: %s" % kind)


def exit_code(outcome):
    if outcome not in EXIT_CODES:
        raise ValueError("outcome غير معروف: %s" % outcome)
    return EXIT_CODES[outcome]


def spill_tool_result(text, max_bytes=10000, out_dir=None,
                      name="tool-output"):
    """حدّ نتيجة أداة: الملخص محدود والكامل مسكوب لملف مرجعي."""
    raw = text.encode("utf-8")
    if max_bytes and len(raw) > max_bytes:
        head = raw[:max_bytes].decode("utf-8", "ignore")
        ref = None
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            digest = hashlib.sha256(raw).hexdigest()[:12]
            ref = os.path.join(out_dir, "%s-%s.txt" % (name, digest))
            with open(ref, "w", encoding="utf-8") as fh:
                fh.write(text)
        return {"text": head + "\n[مقتطع: %d بايت كاملة في %s]"
                % (len(raw), ref or "لا ملف"),
                "truncated": True, "full_ref": ref,
                "bytes": len(raw)}
    return {"text": text, "truncated": False, "full_ref": None,
            "bytes": len(raw)}


def classify_provider_error(message):
    low = str(message).lower()
    if any(m in low for m in PERMANENT_MARKERS):
        return {"kind": "permanent", "retry": False, "waits": []}
    return {"kind": "transient", "retry": True,
            "waits": list(RETRY_WAITS)}


class EarnedAutonomy:
    """سلّم مكتسب: موافقات متكررة بلا رفض تقترح قاعدة دائمة.

    القاعدة المقترحة لا تُفعَّل ذاتيًا — الإنسان يفعّلها، ولها
    انتهاء، وأي رفض لاحق يُنزلها فورًا (demote). الأرضية الصلبة
    خارج هذا السلّم أصلًا (lib/approval.py).
    """

    def __init__(self, path, threshold=5, ttl_days=30):
        self.path = path
        self.threshold = threshold
        self.ttl_days = ttl_days
        self.data = {"events": [], "rules": []}
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                self.data = loaded

    def _save(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)),
                    exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    def record(self, action, scope, approved, now=None):
        now = now or time.time()
        self.data["events"].append(
            {"action": action, "scope": scope,
             "approved": bool(approved), "at": now})
        demoted = []
        if not approved:
            for rule in self.data["rules"]:
                if rule["action"] == action and \
                        rule["scope"] == scope and rule["active"]:
                    rule["active"] = False
                    rule["demoted_at"] = now
                    demoted.append(rule["id"])
        self._save()
        return {"demoted": demoted,
                "proposal": self.propose(action, scope)}

    def propose(self, action, scope):
        ev = [e for e in self.data["events"]
              if e["action"] == action and e["scope"] == scope]
        approvals = sum(1 for e in ev if e["approved"])
        denials = sum(1 for e in ev if not e["approved"])
        # سلسلة أخيرة بلا رفض
        streak = 0
        for e in reversed(ev):
            if not e["approved"]:
                break
            streak += 1
        if streak >= self.threshold:
            return {"action": action, "scope": scope,
                    "streak": streak, "approvals": approvals,
                    "denials": denials,
                    "suggestion": "قاعدة دائمة قابلة للإلغاء "
                                  "بانتهاء %d يومًا — تفعيلها بشري"
                                  % self.ttl_days}
        return None

    def activate(self, action, scope, human=True, now=None):
        if not human:
            raise ValueError("تفعيل القاعدة الدائمة بشري فقط")
        if not self.propose(action, scope):
            raise ValueError("لا اقتراح مكتسب لهذا الفعل بعد")
        now = now or time.time()
        rule = {"id": "rule-%d" % (len(self.data["rules"]) + 1),
                "action": action, "scope": scope, "active": True,
                "created_at": now,
                "expires_at": now + self.ttl_days * 86400}
        self.data["rules"].append(rule)
        self._save()
        return dict(rule)

    def allowed(self, action, scope, now=None):
        now = now or time.time()
        return any(r["active"] and r["action"] == action
                   and r["scope"] == scope
                   and r["expires_at"] > now
                   for r in self.data["rules"])

    def revoke(self, rule_id):
        for rule in self.data["rules"]:
            if rule["id"] == rule_id:
                rule["active"] = False
                self._save()
                return {"revoked": rule_id}
        raise ValueError("قاعدة غير موجودة: %s" % rule_id)


def workspace_access(path, roots):
    """جذور موثوقة: داخل جذر كتابة = write، قراءة = read،
    وخارجها كلها = untrusted-readonly (لا كتابة أبدًا)."""
    real = os.path.realpath(path)
    best = "untrusted-readonly"
    for root in roots:
        r = os.path.realpath(root["path"])
        if real == r or real.startswith(r + os.sep):
            if root.get("mode") == "write":
                return {"access": "write", "root": r}
            best = "read"
    return {"access": best, "root": None}


def url_allowed(url, allowlist):
    """قائمة سماح مضيفين دقيقة HOST[:PORT] بلا wildcards."""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return {"allowed": False, "reason": "رابط غير صالح"}
    hostport = parsed.hostname + (
        ":%d" % parsed.port if parsed.port else "")
    for entry in allowlist:
        e = entry.strip().lower()
        if "*" in e:
            continue  # wildcard لا يُقبل أصلًا
        if e == hostport.lower() or e == parsed.hostname.lower():
            return {"allowed": True, "matched": e}
    return {"allowed": False, "reason": "المضيف خارج قائمة السماح",
            "host": hostport}


def safe_dir_replace(src, dst, replace=False):
    """استبدال مجلد آمن (نمط مثبّت المهارات): قفل + نسخة احتياطية
    خارج المجلد النشط + لا دمج ملفات قديمة + استرجاع عند الفشل.
    غير تفاعلي بلا replace يرفض ولا يلمس شيئًا."""
    parent = os.path.dirname(os.path.abspath(dst))
    os.makedirs(parent, exist_ok=True)
    lock = os.path.join(parent, ".install.lock")
    if os.path.exists(lock):
        raise ValueError("قفل تثبيت موجود: تأكد ألا مثبّت يعمل "
                         "ثم احذفه يدويًا: %s" % lock)
    if os.path.exists(dst) and not replace:
        raise ValueError("الوجهة موجودة: يلزم replace صريح")
    os.makedirs(lock)
    backup = None
    staging = None
    try:
        # النسخ لمجلد تجهيز أولًا (تدقيق 2026-12-20): فشل
        # copytree منتصفًا كان يترك dst جزئيًا موجودًا فلا
        # يُسترجع الأصل رغم وعد الاسترجاع عند الفشل.
        staging = tempfile.mkdtemp(
            dir=parent, prefix=".install-staging-")
        staged = os.path.join(staging, "tree")
        shutil.copytree(src, staged)
        if os.path.exists(dst):
            backup_root = os.path.join(parent, "skill-backups")
            os.makedirs(backup_root, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            backup = os.path.join(
                backup_root, "%s-%s" % (os.path.basename(dst), stamp))
            suffix = 2
            while os.path.exists(backup):
                backup = os.path.join(
                    backup_root,
                    "%s-%s-%d" % (os.path.basename(dst), stamp,
                                  suffix))
                suffix += 1
            shutil.move(dst, backup)
        try:
            shutil.move(staged, dst)
        except Exception:
            if backup and not os.path.exists(dst):
                shutil.move(backup, dst)
                backup = None
            raise
        return {"installed": dst, "backup": backup}
    finally:
        if staging:
            shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(lock, ignore_errors=True)


def turn_summary(events):
    """ملخص دور: تغييرات نجحت/فشلت/قراءات — بأسماء أدواتها."""
    changes = [e for e in events if e.get("effect") == "change"
               and e.get("status") == "ok"]
    failed = [e for e in events if e.get("status") != "ok"]
    reads = [e for e in events if e.get("effect") == "read"
             and e.get("status") == "ok"]
    return {"count": len(changes), "failed": len(failed),
            "reads": len(reads),
            "actions": [{"tool": e.get("tool"),
                         "effect": e.get("effect"),
                         "status": e.get("status"),
                         "tier": e.get("tier")} for e in events]}
