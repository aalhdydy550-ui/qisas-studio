# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط واجهة وكيلة مكيفة من مسح CopilotKit (2026-12-13).

بناء من الصفر بلا نسخ كود: بروتوكول أحداث وكيل-مستخدم مكتوب
الأنواع (فكرة AG-UI)، حالة مشتركة بلقطة ودلتا، واجهة توليدية
مضبوطة بكتالوج مكونات مسجلة (لا كود حر من النموذج)، سياق
قابل للقراءة بصلاحية زمنية، ومسارات تشغيل تتحول لاقتراحات
مهارات بأدلة لمراجعة بشرية (لا نشر تلقائي أبدًا).
"""
import copy
import hashlib
import json
import time

EVENT_TYPES = (
    "run_started", "run_finished", "run_error",
    "step_started", "step_finished",
    "text_start", "text_delta", "text_end",
    "tool_start", "tool_args", "tool_end", "tool_result",
    "state_snapshot", "state_delta",
    "interrupt", "resume", "custom",
)
_OPENERS = {"text_start": "text_end", "tool_start": "tool_end",
            "step_started": "step_finished",
            "run_started": None}


class AgentUIError(ValueError):
    pass


def validate_event_stream(events):
    """فحص سلامة تدفق أحداث: أنواع معروفة، إقران فتح/إغلاق،
    ترتيب تشغيل واحد، دلتا حالة لا تسبق لقطة."""
    errors, open_stack, seen_snapshot = [], [], False
    run_open = False
    for i, ev in enumerate(events):
        if not isinstance(ev, dict) or "type" not in ev:
            errors.append({"index": i, "error": "حدث بلا type"})
            continue
        t = ev["type"]
        if t not in EVENT_TYPES:
            errors.append({"index": i, "error": "نوع غير معروف: %s" % t})
            continue
        if t == "run_started":
            if run_open:
                errors.append({"index": i,
                               "error": "run_started داخل تشغيل مفتوح"})
            run_open, seen_snapshot = True, False
        elif t in ("run_finished", "run_error"):
            if not run_open:
                errors.append({"index": i, "error": "%s بلا تشغيل" % t})
            if open_stack:
                errors.append({"index": i,
                               "error": "إغلاق تشغيل وعناصر مفتوحة: %s"
                               % ",".join(open_stack)})
            run_open = False
        elif t in ("text_start", "tool_start", "step_started"):
            open_stack.append(t)
        elif t in ("text_end", "tool_end", "step_finished"):
            want = {"text_end": "text_start", "tool_end": "tool_start",
                    "step_finished": "step_started"}[t]
            if want not in open_stack:
                errors.append({"index": i, "error": "%s بلا %s" % (t, want)})
            else:
                open_stack.remove(want)
        elif t == "state_snapshot":
            seen_snapshot = True
        elif t == "state_delta" and not seen_snapshot:
            errors.append({"index": i,
                           "error": "state_delta قبل أي state_snapshot"})
        elif t == "tool_result" and "tool_start" in open_stack:
            errors.append({"index": i,
                           "error": "tool_result قبل tool_end"})
    if run_open:
        errors.append({"index": len(events), "error": "تشغيل لم يُغلق"})
    return {"ok": not errors, "events": len(events), "errors": errors}


def replay_state(events):
    """إعادة بناء الحالة المشتركة من لقطات ودلتات التدفق."""
    state = {}
    for ev in events:
        if ev.get("type") == "state_snapshot":
            state = copy.deepcopy(ev.get("state") or {})
        elif ev.get("type") == "state_delta":
            state = apply_delta(state, ev.get("delta") or [])
    return state


def diff_state(old, new, _path=""):
    """دلتا مسارات (set/delete) بين حالتين — صيغتنا الخاصة."""
    ops = []
    if isinstance(old, dict) and isinstance(new, dict):
        for k in sorted(set(old) | set(new)):
            p = "%s/%s" % (_path, k)
            if k not in new:
                ops.append({"op": "delete", "path": p})
            elif k not in old:
                ops.append({"op": "set", "path": p,
                            "value": copy.deepcopy(new[k])})
            else:
                ops.extend(diff_state(old[k], new[k], p))
    elif old != new:
        ops.append({"op": "set", "path": _path or "/",
                    "value": copy.deepcopy(new)})
    return ops


def apply_delta(state, delta):
    out = copy.deepcopy(state)
    for op in delta:
        parts = [p for p in str(op.get("path", "")).split("/") if p]
        if not parts:
            if op.get("op") == "set":
                out = copy.deepcopy(op.get("value"))
            continue
        node = out
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):
                raise AgentUIError("مسار دلتا يعبر قيمة غير قاموس: %s"
                                   % op["path"])
        if op.get("op") == "delete":
            node.pop(parts[-1], None)
        elif op.get("op") == "set":
            node[parts[-1]] = copy.deepcopy(op.get("value"))
        else:
            raise AgentUIError("عملية دلتا غير معروفة: %s" % op.get("op"))
    return out


# كتالوج مكونات الواجهة التوليدية المضبوطة: النموذج يختار من
# المسجل فقط وبخصائص معلنة — أي مكون/خاصية خارج الكتالوج رفض.
DEFAULT_CATALOG = {
    "card": {"title": "str", "body": "str"},
    "table": {"columns": "list", "rows": "list"},
    "chart": {"kind": "str", "series": "list"},
    "choice": {"question": "str", "options": "list"},
    "progress": {"label": "str", "percent": "number"},
    "media": {"path": "str", "caption": "str"},
}
_TYPES = {"str": str, "list": list, "dict": dict, "bool": bool,
          "number": (int, float)}


def validate_ui_spec(spec, catalog=None):
    """تحقق مواصفة واجهة توليدية تصريحية ضد الكتالوج."""
    catalog = catalog or DEFAULT_CATALOG
    errors = []
    nodes = spec if isinstance(spec, list) else [spec]
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append({"index": i, "error": "عقدة ليست قاموسًا"})
            continue
        comp = node.get("component")
        if comp not in catalog:
            errors.append({"index": i,
                           "error": "مكون غير مسجل: %s" % comp})
            continue
        props = node.get("props") or {}
        for name, value in props.items():
            want = catalog[comp].get(name)
            if want is None:
                errors.append({"index": i,
                               "error": "خاصية غير معلنة %s.%s"
                               % (comp, name)})
            elif not isinstance(value, _TYPES[want]) or (
                    want == "number" and isinstance(value, bool)):
                errors.append({"index": i,
                               "error": "%s.%s يجب %s" % (comp, name, want)})
        for name in catalog[comp]:
            if name not in props:
                errors.append({"index": i,
                               "error": "خاصية ناقصة %s.%s" % (comp, name)})
        if comp == "choice" and isinstance(props.get("options"), list) \
                and not 2 <= len(props["options"]) <= 4:
            errors.append({"index": i,
                           "error": "choice يحتاج 2-4 خيارات"})
        if comp == "progress" and isinstance(props.get("percent"),
                                             (int, float)) \
                and not 0 <= props["percent"] <= 100:
            errors.append({"index": i, "error": "percent خارج 0-100"})
    return {"ok": not errors, "nodes": len(nodes), "errors": errors}


class ReadableContext:
    """سياق تقرأه الواجهة/الوكيل: مداخل مسماة بصلاحية زمنية؛
    المنتهي يُستبعد ويُعلَّم لا يُقدَّم كحالي."""

    def __init__(self):
        self._entries = {}

    def set(self, name, value, ttl_seconds=3600, now=None):
        self._entries[name] = {
            "value": copy.deepcopy(value),
            "expires_at": (now or time.time()) + ttl_seconds}
        return {"name": name, "ttl_seconds": ttl_seconds}

    def snapshot(self, now=None):
        now = now or time.time()
        live, stale = {}, []
        for name, entry in self._entries.items():
            if entry["expires_at"] > now:
                live[name] = copy.deepcopy(entry["value"])
            else:
                stale.append(name)
        return {"context": live, "stale": sorted(stale)}


def trajectory_skill_proposals(trajectories, min_support=3):
    """تعلم مستمر آمن: مسارات تشغيل ناجحة متكررة تتحول
    لاقتراحات مهارات بأدلة (بصمات المسارات) لمراجعة بشرية —
    لا نشر ولا تفعيل تلقائي أبدًا."""
    groups = {}
    for traj in trajectories:
        if traj.get("outcome") != "success":
            continue
        seq = tuple(traj.get("tools") or [])
        if not seq:
            continue
        key = hashlib.sha256(json.dumps(seq).encode()).hexdigest()[:12]
        g = groups.setdefault(key, {"tools": list(seq), "support": 0,
                                    "evidence": []})
        g["support"] += 1
        if traj.get("id"):
            g["evidence"].append(traj["id"])
    proposals = [dict(g, fingerprint=k, status="needs_human_review")
                 for k, g in groups.items() if g["support"] >= min_support]
    proposals.sort(key=lambda p: -p["support"])
    return {"proposals": proposals,
            "note": "اقتراحات فقط — النشر قرار بشري"}


def suggestions(state, actions, limit=4):
    """رقائق اقتراح من الحالة والإجراءات المتاحة فعلًا فقط."""
    out = []
    for action in actions:
        needs = action.get("requires") or []
        if all(state.get(k) not in (None, "", []) for k in needs):
            out.append({"id": action.get("id"),
                        "label": action.get("label", action.get("id"))})
        if len(out) >= limit:
            break
    return {"suggestions": out}
