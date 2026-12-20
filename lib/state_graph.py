# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""محرك رسم حالة تصريحي محلي (مسح LangGraph 2026-12-13، من الصفر).

أنماط مكيفة: حالة مشتركة بقنوات ومخفّضات دمج، عقد وحواف شرطية،
خطوات فائقة (super-steps)، نقاط حفظ لكل خطوة مع استئناف وسفر زمني
(تفرّع من نقطة حفظ)، مقاطعة بشرية بقيمة استئناف، وتفريع Send
(map-reduce فوق قائمة)، وحدّ تكرار، وأحداث بث. بلا شبكة وبلا تنفيذ
أوامر: العقد عمليات تصريحية على حالة JSON فقط، فالتشغيل حتمي وآمن
لإعادة التنفيذ (idempotent بطبيعته).
"""
import copy
import json
import os
import time

REDUCERS = ("replace", "append", "merge", "sum", "max", "min")
END = "END"


def _merge(reducer, old, new):
    if reducer == "replace" or old is None:
        return copy.deepcopy(new)
    if reducer == "append":
        base = list(old) if isinstance(old, list) else [old]
        return base + (list(new) if isinstance(new, list) else [new])
    if reducer == "merge":
        if not isinstance(old, dict) or not isinstance(new, dict):
            raise ValueError("merge reducer needs dict values")
        out = dict(old)
        out.update(copy.deepcopy(new))
        return out
    if reducer == "sum":
        return old + new
    if reducer == "max":
        return max(old, new)
    if reducer == "min":
        return min(old, new)
    raise ValueError("unknown reducer: %s" % reducer)


def validate_spec(spec):
    """فحص تجميع: مدخل، أهداف حواف موجودة، مخفّضات معروفة."""
    errors, warnings = [], []
    if not isinstance(spec, dict):
        return {"ok": False, "errors": ["spec must be an object"],
                "warnings": []}
    nodes = spec.get("nodes") or {}
    edges = spec.get("edges") or {}
    channels = spec.get("channels") or {}
    entry = spec.get("entry")
    if not nodes:
        errors.append("no nodes")
    if entry not in nodes:
        errors.append("entry %r is not a node" % entry)
    for name, ch in channels.items():
        if (ch or {}).get("reducer", "replace") not in REDUCERS:
            errors.append("channel %s: unknown reducer" % name)
    targets = set()
    for src, edge in edges.items():
        if src not in nodes:
            errors.append("edge source %r is not a node" % src)
        for dst in _edge_targets(edge):
            targets.add(dst)
            if dst != END and dst not in nodes:
                errors.append("edge %s -> %r: unknown node" % (src, dst))
    for name, node in nodes.items():
        send = (node or {}).get("send")
        if send:
            targets.add(send.get("node"))
            if send.get("node") not in nodes:
                errors.append("node %s sends to unknown %r"
                              % (name, send.get("node")))
        if name != entry and name not in targets:
            warnings.append("node %s unreachable by edges "
                            "(runs only via send)" % name)
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "nodes": sorted(nodes), "entry": entry}


def _edge_targets(edge):
    if isinstance(edge, str):
        return [edge]
    if isinstance(edge, list):
        return list(edge)
    if isinstance(edge, dict):
        out = []
        for key in ("then", "else"):
            if edge.get(key):
                out.append(edge[key])
        for dst in (edge.get("cases") or {}).values():
            out.append(dst)
        if edge.get("default"):
            out.append(edge["default"])
        return out
    return []


def _pred(pred, state):
    if not isinstance(pred, dict):
        return bool(pred)
    if "all" in pred:
        return all(_pred(p, state) for p in pred["all"])
    if "any" in pred:
        return any(_pred(p, state) for p in pred["any"])
    if "not" in pred:
        return not _pred(pred["not"], state)
    val = state.get(pred.get("key"))
    if "exists" in pred:
        return (pred["key"] in state) == bool(pred["exists"])
    if "truthy" in pred:
        return bool(val) == bool(pred["truthy"])
    for op, fn in (("eq", lambda a, b: a == b),
                   ("ne", lambda a, b: a != b),
                   ("gt", lambda a, b: a is not None and a > b),
                   ("gte", lambda a, b: a is not None and a >= b),
                   ("lt", lambda a, b: a is not None and a < b),
                   ("lte", lambda a, b: a is not None and a <= b),
                   ("in", lambda a, b: a in b)):
        if op in pred:
            return fn(val, pred[op])
    raise ValueError("unknown predicate: %r" % pred)


def _resolve(edge, state):
    if edge is None:
        return [END]
    if isinstance(edge, str):
        return [edge]
    if isinstance(edge, list):
        return list(edge)
    if "cases" in edge:
        key = str(state.get(edge.get("key")))
        return [(edge.get("cases") or {}).get(
            key, edge.get("default", END))]
    return [edge["then"] if _pred(edge.get("when"), state)
            else edge.get("else", END)]


def _apply_ops(ops, state, channels):
    updates = {}
    for op in ops or []:
        if "set" in op:
            updates[op["set"]] = (copy.deepcopy(state.get(op["from"]))
                                  if "from" in op
                                  else copy.deepcopy(op.get("value")))
        elif "inc" in op:
            updates[op["inc"]] = op.get("by", 1)
            ch = channels.setdefault(op["inc"], {"reducer": "sum"})
            ch.setdefault("reducer", "sum")
        elif "append" in op:
            updates[op["append"]] = [copy.deepcopy(op.get("value"))]
            channels.setdefault(op["append"], {"reducer": "append"})
        elif "merge" in op:
            updates[op["merge"]] = copy.deepcopy(op.get("value") or {})
            channels.setdefault(op["merge"], {"reducer": "merge"})
        elif "delete" in op:
            state.pop(op["delete"], None)
        else:
            raise ValueError("unknown op: %r" % op)
    for key, new in updates.items():
        reducer = (channels.get(key) or {}).get("reducer", "replace")
        state[key] = _merge(reducer, state.get(key), new)
    return updates


class CheckpointStore:
    """نقاط حفظ JSONL لكل خيط: سطر لكل خطوة فائقة."""

    def __init__(self, root="runs/flow-graph"):
        self.root = root

    def _path(self, thread):
        safe = "".join(c if c.isalnum() or c in "-_" else "_"
                       for c in str(thread))[:120]
        if not safe:
            raise ValueError("empty thread id")
        return os.path.join(self.root, safe + ".jsonl")

    def append(self, thread, record):
        os.makedirs(self.root, exist_ok=True)
        with open(self._path(thread), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")

    def history(self, thread):
        path = self._path(thread)
        if not os.path.isfile(path):
            return []
        out = []
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    out.append(json.loads(line))
        return out

    def fork(self, thread, from_step, to_thread):
        """سفر زمني: نسخ النقاط حتى خطوة إلى خيط جديد."""
        hist = [r for r in self.history(thread)
                if r.get("step", 0) <= from_step]
        if not hist:
            raise ValueError("no checkpoint at or before step %s"
                             % from_step)
        if self.history(to_thread):
            raise ValueError("target thread %r already exists"
                             % to_thread)
        for rec in hist:
            self.append(to_thread, rec)
        return {"thread": to_thread, "copied": len(hist),
                "state": hist[-1].get("state")}


def run_graph(spec, initial=None, thread=None, store=None,
              max_steps=100, resume_value=None, _resuming=False):
    """تشغيل/استئناف. يعيد الحالة والأحداث وحالة المقاطعة إن وجدت."""
    check = validate_spec(spec)
    if not check["ok"]:
        raise ValueError("invalid spec: " + "; ".join(check["errors"]))
    channels = copy.deepcopy(spec.get("channels") or {})
    nodes, edges = spec["nodes"], spec.get("edges") or {}
    events, step = [], 0
    if _resuming:
        hist = store.history(thread)
        if not hist or not hist[-1].get("interrupt"):
            raise ValueError("thread %r is not interrupted" % thread)
        last = hist[-1]
        state = copy.deepcopy(last["state"])
        step = last["step"]
        into = last["interrupt"].get("into")
        if into:
            state[into] = copy.deepcopy(resume_value)
        frontier = [last["interrupt"]["node"]]
        # عقدة المقاطعة لا تُعاد: نتابع من حافتها مباشرة
        frontier = _resolve(edges.get(frontier[0]), state)
        events.append({"type": "resumed", "step": step,
                       "value_into": into})
    else:
        state = copy.deepcopy(initial or {})
        frontier = [spec["entry"]]
    while frontier and frontier != [END]:
        step += 1
        if step > max_steps:
            raise ValueError("recursion limit %d super-steps" % max_steps)
        ran, nxt = [], []
        for name in frontier:
            if name == END:
                continue
            node = nodes[name] or {}
            if node.get("interrupt"):
                payload = {"node": name,
                           "prompt": node["interrupt"].get("prompt", ""),
                           "into": node["interrupt"].get("into")}
                rec = {"step": step, "nodes": ran + [name],
                       "state": copy.deepcopy(state), "next": [],
                       "interrupt": payload, "ts": time.time()}
                if store and thread:
                    store.append(thread, rec)
                events.append({"type": "interrupt", "step": step,
                               **payload})
                return {"status": "interrupted", "state": state,
                        "step": step, "interrupt": payload,
                        "events": events, "thread": thread}
            send = node.get("send")
            if send:
                items = state.get(send.get("over")) or []
                if not isinstance(items, list):
                    raise ValueError("send.over %r is not a list"
                                     % send.get("over"))
                for item in items:
                    before = copy.deepcopy(state)
                    sub = copy.deepcopy(state)
                    sub[send.get("as", "item")] = copy.deepcopy(item)
                    _apply_ops((nodes[send["node"]] or {}).get("ops"),
                               sub, channels)
                    for key, val in sub.items():
                        if key == send.get("as", "item"):
                            continue
                        if val == before.get(key):
                            continue
                        reducer = (channels.get(key) or {}).get(
                            "reducer", "replace")
                        if reducer == "append" and isinstance(val, list):
                            delta = val[len(before.get(key) or []):]
                            state[key] = _merge(reducer,
                                                state.get(key), delta)
                        elif reducer == "sum":
                            state[key] = _merge(
                                reducer, state.get(key),
                                val - (before.get(key) or 0))
                        elif reducer == "merge":
                            delta = {k: v for k, v in val.items()
                                     if (before.get(key) or {}).get(k)
                                     != v}
                            state[key] = _merge(reducer,
                                                state.get(key), delta)
                        else:
                            state[key] = _merge(reducer,
                                                state.get(key), val)
                events.append({"type": "send", "step": step,
                               "node": name, "items": len(items),
                               "worker": send["node"]})
            else:
                updates = _apply_ops(node.get("ops"), state, channels)
                events.append({"type": "node", "step": step,
                               "node": name,
                               "updated": sorted(updates)})
            ran.append(name)
            nxt.extend(_resolve(edges.get(name), state))
        frontier = [n for n in dict.fromkeys(nxt) if n != END]
        if store and thread:
            store.append(thread, {
                "step": step, "nodes": ran,
                "state": copy.deepcopy(state), "next": frontier,
                "ts": time.time()})
    return {"status": "done", "state": state, "step": step,
            "events": events, "thread": thread}
