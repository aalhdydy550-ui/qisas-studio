# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حوكمة وكلاء محلية (مسح open.bot 2026-12-13 — أنماط معاد بناؤها من الصفر).

OpenBot مساحة وكلاء مؤسسية: منح أدوات لكل بوت/دور/شخص بسياسات
allow/ask/block، طلبات وصول تُراجع بشريًا، تدقيق تكلفة لكل
بوت/دور/فريق/شخص بحدود يوم/أسبوع/شهر، تصدير سجل تدقيق SIEM،
احتفاظ وحذف بيانات، وسم محتوى AI، وتعلّم مهارات من العمل اليومي.
هنا نسخ محلية حتمية بلا خدمة ولا حساب ولا شبكة:

- ``policy_decide``: مصفوفة منح متعددة المستويات — الأشد تقييدًا يفوز
  (block > ask > allow)، والافتراضي ask عند غياب أي قاعدة.
- ``AccessRequests``: طلب وصول معلّق لا يمنح شيئًا حتى قرار بشري
  صريح، وبانتهاء اختياري للمنح.
- ``spend_report``: تجميع إنفاق من قيود JSONL لكل بُعد وفحص حدود
  يوم/أسبوع/شهر (UTC) — تقرير فقط، لا يفعّل أي خدمة مدفوعة.
- ``audit_export``: أحداث تدقيق JSONL إلى صيغة CEF مبسطة للـSIEM
  مع حجب قيم تشبه الأسرار.
- ``retention_plan``: خطة حذف جافة (dry-run) بملفات أقدم من حد أو
  لشخص بعينه — لا تحذف أبدًا؛ التنفيذ قرار بشري منفصل.
- ``ai_label``/``verify_ai_label``: بيان جانبي يوسم محتوى مولّدًا
  بالذكاء (شفافية) مربوط ببصمة الملف.
- ``skill_proposals``: تعدين أنماط نجاح متكررة من سجل تشغيلات
  واقتراح مهارة — اقتراح فقط، التفعيل بشري.
"""
import hashlib
import json
import os
import re
import time

DECISIONS = ("allow", "ask", "block")
_RANK = {"allow": 0, "ask": 1, "block": 2}
SUBJECT_KINDS = ("bot", "role", "person", "team")
_SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|passwd|authorization)"
    r"(\s*[:=]\s*|\s+)(\S+)")


class GovernanceError(ValueError):
    pass


def _check_decision(value):
    if value not in DECISIONS:
        raise GovernanceError("قرار غير معروف: %r (allow|ask|block)"
                              % (value,))
    return value


def policy_decide(rules, tool, subjects):
    """قرار أداة لفاعل بمستويات متعددة — الأشد يفوز، الافتراضي ask.

    rules: [{"subject_kind","subject","tool","decision"}] وtool قد
    تكون "*" أو بادئة "prefix:*". subjects: {"bot":..,"role":..}.
    """
    if not tool:
        raise GovernanceError("الأداة مطلوبة")
    matched = []
    for rule in rules or []:
        kind = rule.get("subject_kind")
        if kind not in SUBJECT_KINDS:
            raise GovernanceError("نوع فاعل غير معروف: %r" % (kind,))
        if subjects.get(kind) != rule.get("subject"):
            continue
        rtool = rule.get("tool", "")
        if rtool == "*" or rtool == tool or (
                rtool.endswith(":*")
                and tool.startswith(rtool[:-1])):
            matched.append({"subject_kind": kind,
                            "subject": rule.get("subject"),
                            "tool": rtool,
                            "decision": _check_decision(
                                rule.get("decision"))})
    if not matched:
        return {"tool": tool, "decision": "ask", "matched": [],
                "reason": "لا قاعدة مطابقة — الافتراضي سؤال إنسان"}
    worst = max(matched, key=lambda m: _RANK[m["decision"]])
    return {"tool": tool, "decision": worst["decision"],
            "matched": matched,
            "reason": "الأشد تقييدًا: %s/%s=%s" % (
                worst["subject_kind"], worst["subject"],
                worst["decision"])}


class AccessRequests:
    """طلبات وصول: لا منح بلا قرار بشري، والمنح قد ينتهي."""

    def __init__(self, path):
        self.path = path

    def _load(self):
        if not os.path.isfile(self.path):
            return {"requests": []}
        with open(self.path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data.get("requests"), list):
            raise GovernanceError("ملف طلبات تالف")
        return data

    def _save(self, data):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def request(self, subject_kind, subject, tool, reason="",
                now=None):
        if subject_kind not in SUBJECT_KINDS:
            raise GovernanceError("نوع فاعل غير معروف: %r"
                                  % (subject_kind,))
        if not subject or not tool:
            raise GovernanceError("الفاعل والأداة مطلوبان")
        data = self._load()
        req = {"id": len(data["requests"]) + 1,
               "subject_kind": subject_kind, "subject": subject,
               "tool": tool, "reason": reason, "status": "pending",
               "created_at": int(now if now is not None
                                 else time.time()),
               "decided_by": None, "expires_at": None}
        data["requests"].append(req)
        self._save(data)
        return req

    def decide(self, req_id, approve, decided_by, ttl_seconds=None,
               now=None):
        if not decided_by:
            raise GovernanceError("القرار يحتاج إنسانًا مسمّى")
        data = self._load()
        for req in data["requests"]:
            if req["id"] == req_id:
                if req["status"] != "pending":
                    from lib import state_unify as _su
                    raise GovernanceError(
                        "الطلب %s محسوم أصلًا (حالته: %s)"
                        % (req_id, _su.status_label(req["status"])))
                stamp = int(now if now is not None else time.time())
                req["status"] = "approved" if approve else "denied"
                req["decided_by"] = decided_by
                req["decided_at"] = stamp
                if approve and ttl_seconds:
                    req["expires_at"] = stamp + int(ttl_seconds)
                self._save(data)
                return req
        raise GovernanceError("لا طلب برقم %s" % (req_id,))

    def list(self, status=None):
        reqs = self._load()["requests"]
        if status:
            reqs = [r for r in reqs if r["status"] == status]
        return reqs

    def granted(self, subject_kind, subject, tool, now=None):
        stamp = int(now if now is not None else time.time())
        for req in self._load()["requests"]:
            if (req["status"] == "approved"
                    and req["subject_kind"] == subject_kind
                    and req["subject"] == subject
                    and req["tool"] in (tool, "*")
                    and (req["expires_at"] is None
                         or req["expires_at"] > stamp)):
                return True
        return False


def spend_report(entries, caps=None, now=None):
    """تجميع إنفاق لكل بُعد وفحص حدود يوم/أسبوع/شهر UTC.

    entries: [{"ts","amount","bot","role","team","person"}]
    caps: {"day":x,"week":y,"month":z} — تجاوز يُعلَّم لا يُخفى.
    """
    stamp = int(now if now is not None else time.time())
    windows = {"day": 86400, "week": 7 * 86400, "month": 30 * 86400}
    totals = {k: {} for k in SUBJECT_KINDS}
    window_totals = {w: 0.0 for w in windows}
    for entry in entries or []:
        amount = float(entry.get("amount", 0))
        ts = int(entry.get("ts", 0))
        for kind in SUBJECT_KINDS:
            name = entry.get(kind)
            if name:
                totals[kind][name] = totals[kind].get(name, 0.0) \
                    + amount
        for window, span in windows.items():
            if stamp - span < ts <= stamp:
                window_totals[window] += amount
    breaches = []
    for window, cap in (caps or {}).items():
        if window not in windows:
            raise GovernanceError("نافذة حد غير معروفة: %r"
                                  % (window,))
        if window_totals[window] > float(cap):
            breaches.append({"window": window,
                             "spent": window_totals[window],
                             "cap": float(cap)})
    return {"totals": totals, "windows": window_totals,
            "breaches": breaches, "entries": len(entries or [])}


def _redact(text):
    return _SECRET_RE.sub(r"\1\2[محجوب]", str(text))


def audit_export(events):
    """أحداث تدقيق إلى أسطر CEF مبسطة، الأسرار محجوبة."""
    lines = []
    for event in events or []:
        actor = _redact(event.get("actor", "?"))
        action = _redact(event.get("action", "?"))
        decision = event.get("decision", "")
        ts = int(event.get("ts", 0))
        lines.append(
            "CEF:0|qisas-studio|governance|1|%s|%s|5|"
            "rt=%d suser=%s outcome=%s" % (
                action.replace("|", "/"),
                action.replace("|", "/"), ts * 1000,
                actor.replace(" ", "_"), decision))
    return lines


def retention_plan(files, max_age_days=None, person=None, now=None):
    """خطة احتفاظ جافة: ما سيُحذف لو قرر الإنسان — بلا حذف فعلي.

    files: [{"path","mtime","person"}]
    """
    stamp = int(now if now is not None else time.time())
    plan = []
    for item in files or []:
        reasons = []
        if max_age_days is not None and \
                stamp - int(item.get("mtime", stamp)) \
                > int(max_age_days) * 86400:
            reasons.append("أقدم من %s يوم" % (max_age_days,))
        if person and item.get("person") == person:
            reasons.append("طلب حذف بيانات %s" % (person,))
        if reasons:
            plan.append({"path": item.get("path"),
                         "reasons": reasons, "action": "delete",
                         "dry_run": True})
    return {"plan": plan, "count": len(plan), "dry_run": True,
            "note": "خطة فقط — الحذف قرار بشري منفصل"}


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ai_label(path, generator, now=None):
    """بيان شفافية جانبي لمحتوى مولّد بالذكاء مربوط ببصمة الملف."""
    if not os.path.isfile(path):
        raise GovernanceError("لا ملف لوسمه: %s" % (path,))
    label = {"ai_generated": True, "generator": generator,
             "file": os.path.basename(path),
             "sha256": _sha256_file(path),
             "labeled_at": int(now if now is not None
                               else time.time()),
             "disclosure": "محتوى مولّد بالذكاء الاصطناعي"}
    sidecar = path + ".ai-label.json"
    with open(sidecar, "w", encoding="utf-8") as fh:
        json.dump(label, fh, ensure_ascii=False, indent=1)
    label["sidecar"] = sidecar
    return label


def verify_ai_label(path):
    sidecar = path + ".ai-label.json"
    if not os.path.isfile(sidecar):
        return {"file": path, "labeled": False,
                "reason": "لا بيان وسم جانبي"}
    with open(sidecar, encoding="utf-8") as fh:
        label = json.load(fh)
    matches = os.path.isfile(path) \
        and label.get("sha256") == _sha256_file(path)
    return {"file": path, "labeled": True, "matches_file": matches,
            "generator": label.get("generator"),
            "disclosure": label.get("disclosure")}


def skill_proposals(runs, min_repeats=3):
    """اقتراح مهارات من أنماط نجاح متكررة — اقتراح لا تفعيل.

    runs: [{"task","steps":[...],"ok":bool}]
    """
    patterns = {}
    for run in runs or []:
        if not run.get("ok"):
            continue
        key = (run.get("task", ""),
               tuple(run.get("steps") or ()))
        if not key[0] or not key[1]:
            continue
        patterns[key] = patterns.get(key, 0) + 1
    proposals = []
    for (task, steps), count in sorted(
            patterns.items(), key=lambda kv: -kv[1]):
        if count >= int(min_repeats):
            proposals.append({
                "task": task, "steps": list(steps),
                "successes": count, "status": "proposed",
                "note": "يحتاج اعتمادًا بشريًا قبل أن يصير مهارة"})
    return proposals
