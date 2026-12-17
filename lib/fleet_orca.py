# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط أسطول وكلاء متوازيين (مسح Orca 2026-12-13) — من الصفر.

محلي قراءة فقط بلا شبكة وبلا تنفيذ: خطة مساحات عمل معزولة
بملكية ملفات صارمة وطبقات توازٍ، ملاحظات مراجعة مربوطة بسطور
diff فعلية، حدود استخدام حسابات ومواعيد إعادة تعيين، فحص
جداول/محفزات، بحث قفز ضبابي، ونقل سياق بين محادثة وطرفية.
لا يُنشئ مساحات ولا يشغّل وكلاء ولا يبدّل حسابات.
"""
import json
import math
import os
import re
from datetime import datetime, timedelta


def load_json_file(path):
    if not path:
        raise ValueError("لم يُمرَّر ملف — هذا الفعل يحتاج --file")
    if not os.path.isfile(path):
        raise ValueError("الملف غير موجود: %s" % path)
    with open(path, encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError as exc:
            raise ValueError("JSON غير صالح في %s (سطر %d، عمود %d)"
                             % (path, exc.lineno, exc.colno))


def _slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return s or "task"


def plan_workspaces(tasks):
    """خطة مساحات معزولة: تعارض ملكية ملفات + طبقات توازٍ بالاعتماد.

    tasks: [{name, files:[...], depends_on:[names]}]
    ملف يملكه عاملان = تعارض صريح (القاعدة الذهبية). الطبقة =
    مهام اعتمادياتها في طبقات سابقة، فتتوازى بأمان.
    """
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("المهام قائمة غير فارغة [{name, files, depends_on}]")
    names = []
    owners = {}
    conflicts = []
    for t in tasks:
        if not isinstance(t, dict) or not t.get("name"):
            raise ValueError("كل مهمة تحتاج name")
        name = str(t["name"])
        if name in names:
            raise ValueError("اسم مهمة مكرر: %s" % name)
        names.append(name)
        for f in t.get("files") or []:
            f = str(f)
            if f in owners and owners[f] != name:
                conflicts.append({"file": f,
                                  "owners": sorted([owners[f], name])})
            else:
                owners[f] = name
    deps = {}
    for t in tasks:
        ds = [str(d) for d in (t.get("depends_on") or [])]
        unknown = [d for d in ds if d not in names]
        if unknown:
            raise ValueError("اعتماد مجهول في %s: %s"
                             % (t["name"], ", ".join(unknown)))
        deps[str(t["name"])] = ds
    layers, placed, remaining = [], set(), list(names)
    while remaining:
        layer = [n for n in remaining
                 if all(d in placed for d in deps[n])]
        if not layer:
            raise ValueError("دورة اعتماد بين: %s" % ", ".join(remaining))
        layers.append(layer)
        placed.update(layer)
        remaining = [n for n in remaining if n not in placed]
    workspaces = [{"task": n, "workspace": "ws-" + _slug(n),
                   "files": [str(f) for f in
                             next(t for t in tasks
                                  if str(t["name"]) == n).get("files")
                             or []]}
                  for n in names]
    return {"workspaces": workspaces, "layers": layers,
            "conflicts": conflicts,
            "parallel_safe": not conflicts,
            "note": ("آمن للتوازي داخل كل طبقة" if not conflicts
                     else "تعارض ملكية — ادمج المهام المتعارضة أو "
                          "نفّذها متتابعة")}


_DIFF_FILE = re.compile(r"^\+\+\+ b/(.+)$")
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def parse_diff_lines(diff_text):
    """خريطة ملف -> مجموعة أرقام سطور الجانب الجديد الظاهرة في diff."""
    files, current, lineno = {}, None, None
    for raw in str(diff_text).splitlines():
        m = _DIFF_FILE.match(raw)
        if m:
            current = m.group(1).strip()
            files.setdefault(current, set())
            lineno = None
            continue
        m = _HUNK.match(raw)
        if m and current:
            lineno = int(m.group(1))
            continue
        if current is None or lineno is None:
            continue
        if raw.startswith("-") and not raw.startswith("---"):
            continue
        files[current].add(lineno)
        lineno += 1
    return files


def check_review_notes(diff_text, notes):
    """ملاحظات مراجعة على سطور محددة: مربوطة فعلًا أم يتيمة؟

    notes: [{file, line, text}] — ملاحظة على سطر غير ظاهر في diff
    يتيمة (تاهت بعد تعديل) وتُعلَّم لا تُرسل للوكيل كأنها دقيقة.
    """
    if not isinstance(notes, list):
        raise ValueError("الملاحظات قائمة [{file, line, text}]")
    visible = parse_diff_lines(diff_text)
    anchored, orphaned = [], []
    for n in notes:
        if not isinstance(n, dict) or not n.get("file") \
                or not isinstance(n.get("line"), int) \
                or not str(n.get("text") or "").strip():
            raise ValueError("كل ملاحظة تحتاج file وline رقمي وtext")
        item = {"file": str(n["file"]), "line": n["line"],
                "text": str(n["text"]).strip()}
        if item["line"] in visible.get(item["file"], set()):
            anchored.append(item)
        else:
            orphaned.append(item)
    by_file = {}
    for item in anchored:
        by_file.setdefault(item["file"], []).append(item)
    return {"anchored": anchored, "orphaned": orphaned,
            "by_file": {k: len(v) for k, v in by_file.items()},
            "feedback": "\n".join(
                "%s:%d — %s" % (i["file"], i["line"], i["text"])
                for i in anchored),
            "note": ("كل الملاحظات مربوطة بسطور ظاهرة" if not orphaned
                     else "%d ملاحظة يتيمة — راجعها قبل الإرسال"
                          % len(orphaned))}


def usage_report(accounts, now=None):
    """حدود استخدام حسابات وكلاء: المتبقي وأقرب إعادة تعيين.

    accounts: [{name, used, limit, resets_at ISO}] — اقتراح تبديل
    لأقل استخدامًا فقط، بلا تسجيل خروج ولا تبديل فعلي.
    """
    if not isinstance(accounts, list) or not accounts:
        raise ValueError("الحسابات قائمة [{name, used, limit, resets_at}]")
    now = now or datetime.now()
    rows = []
    for a in accounts:
        if not isinstance(a, dict) or not a.get("name"):
            raise ValueError("كل حساب يحتاج name")
        used, limit = a.get("used"), a.get("limit")
        if isinstance(used, bool) or isinstance(limit, bool) \
                or not isinstance(used, (int, float)) \
                or not isinstance(limit, (int, float)) \
                or not math.isfinite(used) \
                or not math.isfinite(limit) or limit <= 0:
            raise ValueError("used/limit رقميان وlimit موجب في %s"
                             % a["name"])
        reset = None
        if a.get("resets_at"):
            try:
                reset = datetime.fromisoformat(
                    str(a["resets_at"]).replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("resets_at غير صالح في %s" % a["name"])
            # وحّد الإطار الزمني قبل الطرح: تجريد المنطقة دون
            # تحويل كان يزيح النتيجة بمقدار الإزاحة كاملة.
            if reset.tzinfo is not None and now.tzinfo is None:
                reset = reset.astimezone().replace(tzinfo=None)
            elif reset.tzinfo is None and now.tzinfo is not None:
                reset = reset.replace(tzinfo=now.tzinfo)
        pct = round(100.0 * used / limit, 1)
        rows.append({"name": str(a["name"]), "used": used,
                     "limit": limit, "used_pct": pct,
                     "remaining_pct": round(100.0 - pct, 1),
                     "exhausted": used >= limit,
                     "resets_at": a.get("resets_at"),
                     "reset_in_hours": (round(
                         (reset - now).total_seconds() / 3600, 1)
                         if reset else None)})
    available = [r for r in rows if not r["exhausted"]]
    best = min(available, key=lambda r: r["used_pct"]) if available \
        else None
    soonest = min((r for r in rows if r["reset_in_hours"] is not None),
                  key=lambda r: r["reset_in_hours"], default=None)
    return {"accounts": rows,
            "suggested": best["name"] if best else None,
            "soonest_reset": ({"name": soonest["name"],
                               "in_hours": soonest["reset_in_hours"]}
                              if soonest else None),
            "note": ("كل الحسابات مستنفدة — انتظر أقرب إعادة تعيين"
                     if not available else
                     "الأخف استخدامًا: %s" % best["name"])}


_TRIGGERS = ("pr-opened", "check-failed", "webhook", "manual")


def check_trigger(spec, now=None):
    """فحص جدول/محفز بوت قبل اعتماده + موعد الإطلاق التالي للجدول.

    spec: {kind: schedule|event, weekdays:[0-6], time:"HH:MM"} أو
    {kind: event, event: pr-opened|check-failed|webhook|manual}
    """
    if not isinstance(spec, dict):
        raise ValueError("المواصفة قاموس {kind, ...}")
    kind = spec.get("kind")
    now = now or datetime.now()
    if kind == "event":
        event = spec.get("event")
        if event not in _TRIGGERS:
            raise ValueError("حدث غير معروف: %s (المتاح: %s)"
                             % (event, ", ".join(_TRIGGERS)))
        return {"ok": True, "kind": "event", "event": event,
                "next_fire": None,
                "note": "يُطلق عند الحدث — بلا موعد ثابت"}
    if kind != "schedule":
        raise ValueError("kind يجب schedule أو event")
    weekdays = spec.get("weekdays")
    if not isinstance(weekdays, list) or not weekdays or \
            any(not isinstance(d, int) or d < 0 or d > 6
                for d in weekdays):
        raise ValueError("weekdays قائمة أرقام 0-6 (الاثنين=0)")
    m = re.match(r"^([01]\d|2[0-3]):([0-5]\d)$",
                 str(spec.get("time") or ""))
    if not m:
        raise ValueError("time بصيغة HH:MM")
    hour, minute = int(m.group(1)), int(m.group(2))
    for add in range(8):
        cand = (now + timedelta(days=add)).replace(
            hour=hour, minute=minute, second=0, microsecond=0)
        if cand.weekday() in weekdays and cand > now:
            return {"ok": True, "kind": "schedule",
                    "weekdays": sorted(set(weekdays)),
                    "time": spec["time"],
                    "next_fire": cand.isoformat(timespec="minutes"),
                    "note": "الإطلاق التالي %s"
                            % cand.isoformat(timespec="minutes")}
    raise ValueError("تعذر حساب الإطلاق التالي")  # pragma: no cover


def jump_search(items, query, limit=10):
    """بحث قفز ضبابي في مساحات/تبويبات: تطابق تتابعي بدرجة.

    items: [{name, kind?, repo?, host?}] أو أسماء نصية.
    """
    if not isinstance(items, list):
        raise ValueError("العناصر قائمة")
    q = str(query or "").lower().replace(" ", "")
    if not q:
        raise ValueError("استعلام فارغ")
    scored = []
    for it in items:
        name = str(it.get("name") if isinstance(it, dict) else it)
        hay = name.lower().replace(" ", "")
        pos, score, last = 0, 0, -2
        for ch in q:
            idx = hay.find(ch, pos)
            if idx < 0:
                score = None
                break
            score += 3 if idx == last + 1 else 1
            if idx == 0:
                score += 2
            last, pos = idx, idx + 1
        if score is not None:
            scored.append({"name": name, "score": score,
                           "kind": (it.get("kind")
                                    if isinstance(it, dict) else None)})
    scored.sort(key=lambda r: (-r["score"], len(r["name"])))
    return {"query": query, "matches": scored[:limit],
            "total": len(scored)}


def move_context(messages, to):
    """نقل سياق بين محادثة وطرفية بلا فقد: هيكل موحد قابل للعكس.

    messages: [{role, text}] — إلى terminal: أسطر $/ناتج؛ إلى chat:
    أدوار. الرحلة ذهابًا وعودة تحفظ النصوص والأدوار.
    """
    if to not in ("chat", "terminal"):
        raise ValueError("to يجب chat أو terminal")
    if not isinstance(messages, list) or not messages:
        raise ValueError("الرسائل قائمة [{role, text}]")
    clean = []
    for m in messages:
        if not isinstance(m, dict) or m.get("role") not in (
                "user", "assistant", "system") \
                or not str(m.get("text") or "").strip():
            raise ValueError("كل رسالة role صالح وtext غير فارغ")
        clean.append({"role": m["role"],
                      "text": str(m["text"]).strip()})
    if to == "terminal":
        lines = []
        for m in clean:
            prefix = {"user": "$ ", "assistant": "", "system": "# "}[
                m["role"]]
            lines.extend(prefix + ln if i == 0 else "  " + ln
                         for i, ln in enumerate(m["text"].splitlines()))
        return {"format": "terminal", "text": "\n".join(lines),
                "messages": clean, "count": len(clean)}
    return {"format": "chat", "messages": clean, "count": len(clean),
            "text": "\n\n".join("%s: %s" % (m["role"], m["text"])
                                 for m in clean)}
