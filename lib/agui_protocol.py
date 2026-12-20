# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط بروتوكول AG-UI الرسمي 1.0 مكيفة من مسح docs.ag-ui.com
(2026-12-13) — بناء من الصفر بلا نسخ كود وبلا تثبيت حزمهم.

فوق مسح CopilotKit (lib/agent_ui.py بأنواعنا المختصرة): هنا
الأنواع الرسمية الـ31 بمعرفاتها، دورة حياة التشغيل ونتائجه
(success/interrupt/cancelled)، نموذج المعالجة (المجهول يُحذف/
يُجرَّد بتحذير والمعروف المشوّه قاتل)، دلتا RFC 6902 ذرية،
مصالحة لقطة الرسائل، تغطية المقاطعات الإلزامية، إعلان قدرات
(المحذوف غير مصرّح لا غير مدعوم)، تفاوض إصدار وتخفيض بلا
اختراع معنى، محاسبة رموز (الأجزاء لا تُضاف للإجمالي)،
وإطارات SSE. كلها محلية قراءة/تحقق — لا خادم ولا شبكة.
"""
import copy
import json
import re

EVENT_FAMILIES = {
    "lifecycle": ("RUN_STARTED", "RUN_FINISHED", "RUN_ERROR",
                  "STEP_STARTED", "STEP_FINISHED"),
    "text": ("TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT",
             "TEXT_MESSAGE_END", "TEXT_MESSAGE_CHUNK"),
    "tool": ("TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END",
             "TOOL_CALL_CHUNK", "TOOL_CALL_RESULT"),
    "reasoning": ("REASONING_START", "REASONING_END",
                  "REASONING_MESSAGE_START",
                  "REASONING_MESSAGE_CONTENT",
                  "REASONING_MESSAGE_END",
                  "REASONING_MESSAGE_CHUNK",
                  "REASONING_ENCRYPTED_VALUE"),
    "state": ("STATE_SNAPSHOT", "STATE_DELTA", "MESSAGES_SNAPSHOT"),
    "activity": ("ACTIVITY_SNAPSHOT", "ACTIVITY_DELTA"),
    "subagent": ("SUBAGENT_STARTED", "SUBAGENT_FINISHED",
                 "SUBAGENT_ERROR"),
    "passthrough": ("RAW", "CUSTOM"),
}
EVENT_TYPES = tuple(t for fam in EVENT_FAMILIES.values() for t in fam)
# حقول معروفة لكل نوع (لتجريد المجهول) — الغلاف المشترك + الخاصة
_ENVELOPE = {"type", "timestamp", "rawEvent", "metadata",
             "subagentRunId"}
_KNOWN_FIELDS = {
    "RUN_STARTED": {"threadId", "runId", "parentRunId",
                    "protocolVersion", "input"},
    "RUN_FINISHED": {"threadId", "runId", "outcome", "result",
                     "usage"},
    "RUN_ERROR": {"message", "code", "usage"},
    "STEP_STARTED": {"stepName"}, "STEP_FINISHED": {"stepName"},
    "TEXT_MESSAGE_START": {"messageId", "role"},
    "TEXT_MESSAGE_CONTENT": {"messageId", "delta"},
    "TEXT_MESSAGE_END": {"messageId"},
    "TEXT_MESSAGE_CHUNK": {"messageId", "role", "delta"},
    "TOOL_CALL_START": {"toolCallId", "toolCallName",
                        "parentMessageId"},
    "TOOL_CALL_ARGS": {"toolCallId", "delta"},
    "TOOL_CALL_END": {"toolCallId"},
    "TOOL_CALL_CHUNK": {"toolCallId", "toolCallName",
                        "parentMessageId", "delta"},
    "TOOL_CALL_RESULT": {"messageId", "toolCallId", "content",
                         "role"},
    "REASONING_START": {"messageId"}, "REASONING_END": {"messageId"},
    "REASONING_MESSAGE_START": {"messageId", "role"},
    "REASONING_MESSAGE_CONTENT": {"messageId", "delta"},
    "REASONING_MESSAGE_END": {"messageId"},
    "REASONING_MESSAGE_CHUNK": {"messageId", "role", "delta"},
    "REASONING_ENCRYPTED_VALUE": {"messageId", "encryptedValue",
                                  "subtype"},
    "STATE_SNAPSHOT": {"snapshot"}, "STATE_DELTA": {"delta"},
    "MESSAGES_SNAPSHOT": {"messages"},
    "ACTIVITY_SNAPSHOT": {"messageId", "activityType", "content",
                          "replace"},
    "ACTIVITY_DELTA": {"messageId", "activityType", "patch"},
    "SUBAGENT_STARTED": {"subagentRunId", "name"},
    "SUBAGENT_FINISHED": {"subagentRunId", "result"},
    "SUBAGENT_ERROR": {"subagentRunId", "message", "code"},
    "RAW": {"event", "source"}, "CUSTOM": {"name", "value"},
}
_STRING_FIELDS = {"threadId", "runId", "parentRunId", "messageId",
                  "toolCallId", "toolCallName", "parentMessageId",
                  "stepName", "delta", "message", "code", "name",
                  "role", "protocolVersion", "activityType",
                  "subagentRunId", "encryptedValue"}
_OUTCOMES = ("success", "interrupt", "cancelled")


class AGUIError(ValueError):
    pass


def expand_chunks(events):
    """اختصار chunk يتمدد لثلاثية فتح/محتوى/إغلاق بمعرف واحد."""
    out = []
    for ev in events:
        t = ev.get("type") if isinstance(ev, dict) else None
        if t in ("TEXT_MESSAGE_CHUNK", "REASONING_MESSAGE_CHUNK"):
            base = t.replace("_CHUNK", "")
            mid = ev.get("messageId")
            out.append({"type": base + "_START", "messageId": mid,
                        **({"role": ev["role"]} if "role" in ev
                           else {})})
            if ev.get("delta"):
                out.append({"type": base + "_CONTENT",
                            "messageId": mid, "delta": ev["delta"]})
            out.append({"type": base + "_END", "messageId": mid})
        elif t == "TOOL_CALL_CHUNK":
            tid = ev.get("toolCallId")
            out.append({"type": "TOOL_CALL_START", "toolCallId": tid,
                        "toolCallName": ev.get("toolCallName")})
            if ev.get("delta"):
                out.append({"type": "TOOL_CALL_ARGS",
                            "toolCallId": tid, "delta": ev["delta"]})
            out.append({"type": "TOOL_CALL_END", "toolCallId": tid})
        else:
            out.append(ev)
    return out


def enforce(events):
    """نموذج المعالجة: حدث مجهول يُحذف بتحذير، خاصية مجهولة
    تُجرَّد بتحذير، قيمة معروفة مشوّهة قاتلة، وnull اختياري
    يُحذف (الغائب غائب). metadata/rawEvent محفوظان كما هما."""
    kept, warnings, fatal = [], [], []
    for i, ev in enumerate(events):
        if not isinstance(ev, dict) or "type" not in ev:
            fatal.append({"index": i, "error": "حدث بلا type"})
            continue
        t = ev["type"]
        if t not in EVENT_TYPES:
            warnings.append({"index": i,
                             "warning": "حُذف نوع مجهول: %s" % t})
            continue
        known = _ENVELOPE | _KNOWN_FIELDS.get(t, set())
        clean = {}
        bad = False
        for k, v in ev.items():
            if k not in known:
                warnings.append({"index": i, "warning":
                                 "جُرّدت خاصية مجهولة %s.%s" % (t, k)})
                continue
            if v is None and k not in ("snapshot", "value"):
                warnings.append({"index": i, "warning":
                                 "حُذف null اختياري %s.%s" % (t, k)})
                continue
            if k in _STRING_FIELDS and not isinstance(v, str):
                fatal.append({"index": i, "error":
                              "%s.%s يجب نصًا" % (t, k)})
                bad = True
            clean[k] = copy.deepcopy(v)
        if t == "RUN_FINISHED" and isinstance(
                clean.get("outcome"), dict):
            kind = clean["outcome"].get("type")
            if kind is not None and kind not in _OUTCOMES:
                warnings.append({"index": i, "warning":
                                 "جُرّدت نتيجة مجهولة: %s" % kind})
                del clean["outcome"]  # الغائب = success
        if not bad:
            kept.append(clean)
    return {"ok": not fatal, "events": kept, "warnings": warnings,
            "fatal": fatal}


def validate_protocol(events):
    """دورة حياة صارمة بالمعرفات: يبدأ التشغيل بـRUN_STARTED أو
    RUN_ERROR، إقران بالمعرف لا بالنوع، نتائج معروفة، مقاطعة
    بلا مقاطعات مرفوضة، خطأ متأخر بعد إغلاق يجعل التشغيل
    فاشلًا، وغياب الحدث الطرفي = مقطوع لا نجاح مُختلق."""
    errors, runs = [], []
    evs = expand_chunks(events)
    if evs and evs[0].get("type") not in ("RUN_STARTED",
                                          "RUN_ERROR"):
        errors.append({"index": 0, "error":
                       "التدفق يجب أن يبدأ بـRUN_STARTED/RUN_ERROR"})
    open_run = None
    closed = False
    late_error = False
    for i, ev in enumerate(evs):
        t = ev.get("type")
        if t == "RUN_STARTED":
            if open_run:
                errors.append({"index": i,
                               "error": "RUN_STARTED داخل تشغيل"})
            open_run = {"runId": ev.get("runId"),
                        "threadId": ev.get("threadId"),
                        "messages": set(), "tools": set(),
                        "steps": set(), "subagents": set(),
                        "outcome": None}
            closed, late_error = False, False
        elif t == "RUN_ERROR" and not open_run:
            if closed:
                late_error = True  # فشل سطح بعد الإغلاق
                if runs:
                    runs[-1]["outcome"] = "error"
            else:
                runs.append({"runId": None, "outcome": "error"})
                closed = True
        elif t in ("RUN_FINISHED", "RUN_ERROR"):
            if not open_run:
                errors.append({"index": i,
                               "error": "%s بلا تشغيل" % t})
                continue
            if t == "RUN_FINISHED":
                for kind in ("messages", "tools", "steps",
                             "subagents"):
                    if open_run[kind]:
                        errors.append({"index": i, "error":
                                       "إغلاق و%s مفتوحة: %s" % (
                                           kind, sorted(
                                               open_run[kind]))})
                outcome = (ev.get("outcome") or {}).get(
                    "type", "success")
                if outcome == "interrupt" and not (
                        ev.get("outcome") or {}).get("interrupts"):
                    errors.append({"index": i, "error":
                                   "مقاطعة بلا interrupts"})
                if outcome == "cancelled" and "result" in ev:
                    errors.append({"index": i, "error":
                                   "تشغيل ملغي بلا result"})
                open_run["outcome"] = outcome
            else:
                open_run["outcome"] = "error"
            runs.append({k: open_run[k] for k in
                         ("runId", "threadId", "outcome")})
            open_run, closed = None, True
        elif not open_run:
            errors.append({"index": i, "error":
                           "حدث بعد إغلاق التشغيل: %s" % t})
        elif t in ("TEXT_MESSAGE_START",
                   "REASONING_MESSAGE_START",
                   "ACTIVITY_SNAPSHOT"):
            open_run["messages"].add(ev.get("messageId"))
        elif t in ("TEXT_MESSAGE_END", "REASONING_MESSAGE_END"):
            if ev.get("messageId") not in open_run["messages"]:
                errors.append({"index": i, "error":
                               "إغلاق رسالة غير مفتوحة %s"
                               % ev.get("messageId")})
            open_run["messages"].discard(ev.get("messageId"))
        elif t in ("TEXT_MESSAGE_CONTENT",
                   "REASONING_MESSAGE_CONTENT"):
            if ev.get("messageId") not in open_run["messages"]:
                errors.append({"index": i, "error":
                               "محتوى خارج رسالة مفتوحة"})
        elif t == "TOOL_CALL_START":
            open_run["tools"].add(ev.get("toolCallId"))
        elif t == "TOOL_CALL_END":
            if ev.get("toolCallId") not in open_run["tools"]:
                errors.append({"index": i, "error":
                               "إغلاق أداة غير مفتوحة"})
            open_run["tools"].discard(ev.get("toolCallId"))
        elif t == "TOOL_CALL_RESULT":
            if ev.get("toolCallId") in open_run["tools"]:
                errors.append({"index": i, "error":
                               "نتيجة أداة قبل إغلاق حججها"})
        elif t == "STEP_STARTED":
            if ev.get("stepName") in open_run["steps"]:
                errors.append({"index": i, "error":
                               "خطوة مفتوحة أصلًا: %s"
                               % ev.get("stepName")})
            open_run["steps"].add(ev.get("stepName"))
        elif t == "STEP_FINISHED":
            if ev.get("stepName") not in open_run["steps"]:
                errors.append({"index": i, "error":
                               "إنهاء خطوة لم تُفتح"})
            open_run["steps"].discard(ev.get("stepName"))
        elif t == "SUBAGENT_STARTED":
            open_run["subagents"].add(ev.get("subagentRunId"))
        elif t in ("SUBAGENT_FINISHED", "SUBAGENT_ERROR"):
            open_run["subagents"].discard(ev.get("subagentRunId"))
    truncated = bool(open_run)
    if truncated:
        runs.append({"runId": open_run["runId"],
                     "threadId": open_run["threadId"],
                     "outcome": "truncated"})
    return {"ok": not errors, "runs": runs, "errors": errors,
            "truncated": truncated, "late_error": late_error}


# --- RFC 6902 JSON Patch (ذرية، عمليات مفتوحة) ---
def _ptr_parts(path):
    if path == "":
        return []
    if not isinstance(path, str) or not path.startswith("/"):
        raise AGUIError("مسار patch مشوّه: %r" % (path,))
    return [p.replace("~1", "/").replace("~0", "~")
            for p in path.split("/")[1:]]


def _get(doc, parts):
    node = doc
    for p in parts:
        if isinstance(node, list):
            node = node[int(p)]
        elif isinstance(node, dict):
            node = node[p]
        else:
            raise KeyError(p)
    return node


def _set(doc, parts, value, insert=False):
    if not parts:
        return copy.deepcopy(value)
    parent = _get(doc, parts[:-1])
    last = parts[-1]
    if isinstance(parent, list):
        if last == "-":
            parent.append(copy.deepcopy(value))
        elif insert:
            parent.insert(int(last), copy.deepcopy(value))
        else:
            parent[int(last)] = copy.deepcopy(value)
    elif isinstance(parent, dict):
        parent[last] = copy.deepcopy(value)
    else:
        raise AGUIError("مسار يعبر قيمة غير حاوية")
    return doc


def _remove(doc, parts):
    parent = _get(doc, parts[:-1])
    last = parts[-1]
    if isinstance(parent, list):
        return parent.pop(int(last))
    return parent.pop(last)


def apply_json_patch(state, patch):
    """تطبيق ذري: أي فشل يترك الأصل كما هو. عملية مشوّهة
    بنيويًا قاتلة، وفشل تطبيق سليم البنية يُبلَّغ لا يُبتلع."""
    if not isinstance(patch, list):
        raise AGUIError("patch يجب قائمة عمليات")
    doc = copy.deepcopy(state)
    try:
        for op in patch:
            if not isinstance(op, dict) or "op" not in op \
                    or "path" not in op:
                raise AGUIError("عملية patch مشوّهة: %r" % (op,))
            kind, parts = op["op"], _ptr_parts(op["path"])
            if kind == "add":
                doc = _set(doc, parts, op.get("value"), insert=True)
            elif kind == "replace":
                _get(doc, parts)
                doc = _set(doc, parts, op.get("value"))
            elif kind == "remove":
                _remove(doc, parts)
            elif kind == "move":
                val = _remove(doc, _ptr_parts(op["from"]))
                doc = _set(doc, parts, val, insert=True)
            elif kind == "copy":
                doc = _set(doc, parts,
                           _get(doc, _ptr_parts(op["from"])),
                           insert=True)
            elif kind == "test":
                if _get(doc, parts) != op.get("value"):
                    raise AGUIError("test فشل عند %s" % op["path"])
            else:
                raise AGUIError("عملية patch مجهولة: %s" % kind)
    except AGUIError:
        raise
    except (KeyError, IndexError, ValueError, TypeError) as e:
        raise AGUIError("patch لا ينطبق: %s" % e)
    return doc


def reconcile_messages(current, snapshot):
    """مصالحة MESSAGES_SNAPSHOT: استبدال بالمعرف في الموضع،
    جديد يُلحق بترتيب اللقطة، غائب يُحذف عدا activity/reasoning
    ما لم تحمل اللقطة نفسها من جنسهما."""
    snap_roles = {m.get("role") for m in snapshot}
    snap = {m.get("id"): m for m in snapshot}
    out, seen = [], set()
    for m in current:
        if m.get("id") in snap:
            out.append(copy.deepcopy(snap[m["id"]]))
            seen.add(m["id"])
        elif m.get("role") in ("activity", "reasoning") and \
                m.get("role") not in snap_roles:
            out.append(copy.deepcopy(m))
    for m in snapshot:
        if m.get("id") not in seen:
            out.append(copy.deepcopy(m))
    return out


def validate_run_input(data):
    """مدخل التشغيل: threadId/runId/messages مطلوبة، مجهول
    يُجرَّد بتحذير، معروف مشوّه قاتل، activity تُنزع قبل
    الإرسال، tools/context الغائبة = فارغة، forwardedProps
    لا تُمس."""
    if not isinstance(data, dict):
        raise AGUIError("مدخل التشغيل يجب قاموسًا")
    warnings, fatal = [], []
    known = {"threadId", "runId", "parentRunId",
             "protocolVersion", "messages", "tools", "context",
             "state", "forwardedProps", "resume"}
    clean = {}
    for k, v in data.items():
        if k not in known:
            warnings.append("جُرّد عضو مجهول: %s" % k)
        elif v is None and k == "forwardedProps":
            warnings.append("forwardedProps null = محذوفة")
        else:
            clean[k] = copy.deepcopy(v)
    for req in ("threadId", "runId", "messages"):
        if req not in clean:
            fatal.append("حقل مطلوب غائب: %s" % req)
    for k in ("threadId", "runId"):
        if k in clean and not isinstance(clean[k], str):
            fatal.append("%s يجب نصًا" % k)
    msgs = clean.get("messages")
    if msgs is not None and not isinstance(msgs, list):
        fatal.append("messages يجب قائمة")
    elif isinstance(msgs, list):
        kept = [m for m in msgs
                if not (isinstance(m, dict)
                        and m.get("role") == "activity")]
        if len(kept) != len(msgs):
            warnings.append("نُزعت رسائل activity قبل الإرسال")
        clean["messages"] = kept
    clean.setdefault("tools", [])
    clean.setdefault("context", [])
    clean.setdefault("state", {})
    return {"ok": not fatal, "input": clean,
            "warnings": warnings, "fatal": fatal}


def validate_resume(interrupts, entries, now_iso=None):
    """تغطية المقاطعات إلزامية: الحذف ليس تخليًا، المنتهية لا
    تُجاب بل تُترك صراحة، والمجهولة تحذير لا فشل."""
    warnings, errors = [], []
    by_id = {i.get("id"): i for i in interrupts}
    covered = set()
    for e in entries:
        iid = e.get("interruptId")
        if iid not in by_id:
            warnings.append("مدخل مجهول يُتخطى: %s" % iid)
            continue
        covered.add(iid)
        exp = by_id[iid].get("expiresAt")
        if exp and now_iso and str(exp) <= str(now_iso) and \
                e.get("status") != "abandoned":
            errors.append("مقاطعة منتهية لا تُجاب: %s" % iid)
    uncovered = sorted(set(by_id) - covered)
    if uncovered:
        errors.append("مقاطعات بلا تغطية: %s" % ",".join(uncovered))
    return {"ok": not errors, "warnings": warnings,
            "errors": errors, "uncovered": uncovered}


_CAP_GROUPS = {"identity", "transport", "tools", "output",
               "state", "multiAgent", "reasoning", "multimodal",
               "execution", "humanInTheLoop", "custom"}


def check_capabilities(decl, events=None):
    """إعلان القدرات: المحذوف غير مصرّح لا غير مدعوم، مجهول
    لا يُرفض، معروف مشوّه يجعل الإعلان غير صالح للاستعمال
    (ولا يمنع تشغيلًا)، والتصريح إرشادي لا ملزم — حدث يخالفه
    تحذير لا رفض تدفق."""
    warnings, fatal = [], []
    if not isinstance(decl, dict):
        return {"ok": False, "fatal": ["الإعلان يجب قاموسًا"],
                "warnings": [], "declared": []}
    for group, val in decl.items():
        if group not in _CAP_GROUPS:
            warnings.append("مجموعة مجهولة محفوظة: %s" % group)
        elif not isinstance(val, dict):
            fatal.append("%s يجب قاموسًا" % group)
        else:
            for k, v in val.items():
                if k == "supported" and not isinstance(v, bool):
                    fatal.append("%s.supported يجب منطقيًا" % group)
    if events:
        types = {e.get("type") for e in events
                 if isinstance(e, dict)}
        if decl.get("reasoning", {}).get("supported") is False \
                and any(str(t).startswith("REASONING")
                        for t in types):
            warnings.append("أحداث reasoning رغم supported=false"
                            " — شكوى منتج لا رفض تدفق")
    return {"ok": not fatal, "fatal": fatal, "warnings": warnings,
            "declared": sorted(decl)}


def _ver(v):
    m = re.match(r"^(\d+)\.(\d+)$", str(v or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def negotiate_version(consumer, producer):
    """تفاوض إصدار رقمي المكونات: غياب = قبل الإصدارات، أحدث
    فرعي من نفس الخط يُخدم بتحذير، خط رئيسي غير منفذ وحده
    يجوز رفضه قبل البدء."""
    c, p = _ver(consumer), _ver(producer)
    if consumer and c is None:
        return {"serve": True, "warnings":
                ["إصدار مستهلك غير مفهوم يُعامل كأحدث"]}
    if c and p and c[0] != p[0]:
        return {"serve": False, "warnings":
                ["خط رئيسي مختلف: %s مقابل %s"
                 % (consumer, producer)]}
    warnings = []
    if c and p and c > p:
        warnings.append("مستهلك أحدث فرعيًا — يُخدم بتحذير")
    if not consumer or not producer:
        warnings.append("طرف قبل الإصدارات (غياب الإعلان)")
    return {"serve": True, "warnings": warnings}


def downgrade(events, drop_families=()):
    """تخفيض لطرف أقدم: تجريد subagentRunId بلا فقد صامت،
    حذف عائلات محتوى فقدٌ يُحذَّر منه بالاسم، ولا اختراع
    معنى ولا إصلاح مشوّه في الطريق."""
    drop = set()
    for fam in drop_families:
        drop |= set(EVENT_FAMILIES.get(fam, ()))
    out, warnings = [], []
    for ev in events:
        if ev.get("type") in drop:
            warnings.append("فُقد حدث %s في التخفيض"
                            % ev.get("type"))
            continue
        clean = {k: copy.deepcopy(v) for k, v in ev.items()
                 if k != "subagentRunId"}
        out.append(clean)
    return {"events": out, "warnings": warnings,
            "lossy": bool(warnings)}


def usage_totals(entries):
    """محاسبة رموز: cached/reasoning أجزاء من الإجمالي لا
    إضافات، الغائب غير المُبلَّغ لا صفر، والإجمالي مدخل+مخرج."""
    totals, errors = {}, []
    for e in entries:
        inp, outp = e.get("inputTokens"), e.get("outputTokens")
        for part in ("cachedInputTokens", "cacheWriteInputTokens"):
            if e.get(part) is not None and inp is not None \
                    and e[part] > inp:
                errors.append("%s أكبر من inputTokens" % part)
        if e.get("reasoningTokens") is not None \
                and outp is not None \
                and e["reasoningTokens"] > outp:
            errors.append("reasoningTokens أكبر من outputTokens")
        key = "%s/%s" % (e.get("provider", "?"),
                         e.get("model", "?"))
        t = totals.setdefault(key, {"inputTokens": 0,
                                    "outputTokens": 0,
                                    "totalTokens": 0})
        t["inputTokens"] += inp or 0
        t["outputTokens"] += outp or 0
        t["totalTokens"] += (inp or 0) + (outp or 0)
    return {"ok": not errors, "totals": totals, "errors": errors}


def merge_metadata(*metas):
    """دمج metadata مفتاحًا بمفتاح، الأخير يفوز، بلا تعشيش."""
    out = {}
    for m in metas:
        if isinstance(m, dict):
            out.update(copy.deepcopy(m))
    return out


def sse_encode(events):
    """إطارات SSE: حدث JSON واحد لكل إطار."""
    return "".join("data: %s\n\n" % json.dumps(
        ev, ensure_ascii=False, allow_nan=False) for ev in events)


def sse_decode(text):
    """فك إطارات SSE؛ إطار مشوّه خطأ صريح لا تخطٍّ صامت."""
    events = []
    for frame in re.split(r"\n\n+", text.strip()):
        if not frame.strip():
            continue
        data = [ln[5:].strip() for ln in frame.splitlines()
                if ln.startswith("data:")]
        if not data:
            continue
        try:
            events.append(json.loads("\n".join(data)))
        except json.JSONDecodeError as e:
            raise AGUIError("إطار SSE مشوّه: %s" % e)
    return events
