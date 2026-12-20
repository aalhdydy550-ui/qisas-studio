#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مستخرج علاقات الكود (تجربة الرسم المعرفي) — جولة Ibrahim ‏v0.1.67 (T6).

يبني خريطة علاقات لشجرة الاستوديو من الصفر بمكتبة ``ast`` القياسية
فقط — بلا تثبيت Graphify وبلا استنساخ مستودعه وبلا اعتماد جديد
وبلا شبكة وبلا عشوائية:

- العقد: وحدات (``lib/publish.py``) + دوال + أصناف + توابع.
- الحواف: استيراد (وحدة ← وحدة) + استدعاء (دالة ← دالة محلولة).
- المخرج: ``runs/code-graph.json`` حتمي (مرتّب، ومفاتيح مرتّبة).

قواعد الاستخراج:
- تُحلّ الاستدعاءات عبر جدول التعريفات المحلية + أسماء الاستيراد
  (بما فيها الاستيراد الكسول داخل الدوال)؛ فاستدعاء ``x.f()`` حيث
  ``x`` وحدة مستوردة يُحلّ إلى ``وحدة x: الدالة f``، واستدعاء
  ``f()`` حيث ``f`` مستوردة بـ``from`` يُحلّ كذلك. وما لا يُحلّ
  (متغير محلي، ``self`` خارج صنف، دالة مجهولة) لا تُخترع له حافة —
  بل يُحصى في ``stats.unresolved_calls``.
- الاستيراد الخارجي (مكتبة قياسية أو طرف ثالث) لا يصير عقدة؛ بل
  يُسجَّل في ``external_imports`` الخاصة بالوحدة، مرتبًا.
- الملف الذي يفشل تحليله نحويًا يُتخطّى ويُسجَّل في ``errors``
  ولا يوقف الاستخراج — والرسم يصرّح بذلك بدل ادعاء الاكتمال.
- ما لا يراه ``ast`` لا يدّعيه الرسم: الاستدعاء عبر ``subprocess``
  (مثل ``publish.upload_youtube`` ← ``lib/youtube_upload.py``)،
  والاستيراد الديناميكي (``importlib``)، والاستدعاء عبر
  ``getattr``/سلاسل نصية — كلها خارج الرسم وموثّقة كقيود في
  ``docs/code-graph-experiment.md``.

الربط بالأمر ``code-graph [--json]`` في T9 — هذه الوحدة دوال فقط.
"""
import ast
import json
import os

__all__ = [
    "GRAPH_FILENAME",
    "extract_graph",
    "build_graph",
    "save_graph",
    "load_graph",
    "write_graph",
    "callers_of",
    "callers_files_of",
    "dependents_of",
    "importers_of",
    "tests_covering",
    "trace_path",
    "find_publish_path",
    "summarize",
]

GRAPH_FILENAME = "code-graph.json"

# مجلدات تُستثنى من المشي (بيئات افتراضية وذاكرات مؤقتة).
EXCLUDED_DIRS = {"__pycache__", ".git", "runs", "node_modules"}

# أسماء مدمجة لا تُحلّ أبدًا ولا تُحصى كمناداة لدالة في الشجرة.
_BUILTINS = frozenset({
    "print", "len", "str", "int", "float", "bool", "list", "dict",
    "set", "tuple", "range", "enumerate", "zip", "sorted", "reversed",
    "min", "max", "sum", "any", "all", "isinstance", "issubclass",
    "type", "open", "super", "getattr", "setattr", "hasattr",
    "callable", "iter", "next", "abs", "round", "repr", "format",
    "input", "id", "hash", "ord", "chr", "bytes", "bytearray",
})


def _is_excluded_dir(name):
    """مجلد مستثنى: مخفي افتراضي أو ذاكرة مؤقتة أو بيئة افتراضية."""
    return (
        name in EXCLUDED_DIRS
        or name.startswith(".venv")
        or name in ("venv", ".venv")
    )


def _rel_posix(path, root):
    """مسار نسبي بشرطات مائلة أمامية، حتمي عبر المنصات."""
    return os.path.relpath(path, root).replace(os.sep, "/")


def _module_rel_from_name(name):
    """اسم وحدة مستوردة (``lib.publish``) ← مسار نسبي أو None إن خارجي."""
    if name == "lib":
        return "lib/__init__.py"
    if name.startswith("lib."):
        return name.replace(".", "/") + ".py"
    if name == "studio":
        return "studio.py"
    return None


def _normalize_module_arg(module):
    """طبّع وسيط وحدة في الاستعلامات إلى مسار نسبي (``lib/publish.py``)."""
    module = module.strip()
    if module.endswith(".py"):
        return module
    if "/" in module:
        return module + ".py"
    if "." in module:
        return module.replace(".", "/") + ".py"
    return module + ".py"


def _resolve_relative(module_rel, level, name):
    """حلّ استيراد نسبي (``from . import x`` / ``from ..lib import y``).

    ``level`` عدد النقاط؛ و``name`` قد يكون None. يرجع اسم وحدة
    مطلقًا (``lib.publish``) أو None إن تعذّر الحل.
    """
    parts = module_rel.split("/")[:-1]  # مجلد الوحدة الحالية
    if module_rel == "studio.py":
        parts = []
    up = level - 1  # level=1 يعني المجلد الحالي نفسه
    if up > len(parts):
        return None
    base = parts[:len(parts) - up] if up else parts
    if name:
        return ".".join(base + [name]) if base else name
    return ".".join(base) if base else None


class _ModuleInfo:
    """ما جُمع عن وحدة واحدة في التمريرة الأولى."""

    def __init__(self, rel):
        self.rel = rel
        # الاسم القصير ← معرّف العقدة (دوال/أصناف المستوى الأعلى).
        self.defs = {}
        # الاسم المحلي ← (مسار الوحدة الهدف، الاسم الأصلي فيها أو None
        # إن كان الاسم نفسه وحدة كاملة).
        self.imported = {}
        # أسماء الوحدات الخارجية المستوردة (قياسية/طرف ثالث).
        self.external = set()
        # الصنف ← {اسم التابع: معرّف العقدة}.
        self.class_methods = {}


def _node_id(module_rel, qualname):
    return "%s:%s" % (module_rel, qualname)


def _collect_defs(tree, info):
    """تمريرة أولى: عقد الدوال والأصناف والتوابع + أسماء الاستيراد.

    مرور واحد فقط فوق الشجرة (قائمة عقد + خريطة آباء + عقد
    الاستيراد في نفس الحلقة) — ثلاث جولات ``ast.walk`` منفصلة
    كلّفت الاستخراج ~36ث على الشجرة كاملة.
    """
    nodes = [{
        "id": info.rel,
        "kind": "module",
        "module": info.rel,
        "name": os.path.basename(info.rel),
        "file": info.rel,
        "line": 1,
    }]
    # مرور واحد: خريطة كل عقدة ← أبوها، وقائمة العقد بترتيب المرور.
    parent = {}
    order = []
    stack = [(tree, None)]
    while stack:
        node, par = stack.pop()
        parent[node] = par
        order.append(node)
        for child in reversed(list(ast.iter_child_nodes(node))):
            stack.append((child, node))

    def qualname_of(node):
        parts = [node.name]
        cur = parent.get(node)
        while cur is not None and isinstance(
                cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            parts.append(cur.name)
            cur = parent.get(cur)
        return ".".join(reversed(parts))

    for node in order:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qual = qualname_of(node)
            direct = parent.get(node)
            kind = "method" if isinstance(direct, ast.ClassDef) \
                else "function"
            nid = _node_id(info.rel, qual)
            nodes.append({
                "id": nid,
                "kind": kind,
                "module": info.rel,
                "name": qual,
                "file": info.rel,
                "line": node.lineno,
            })
            if kind == "method":
                info.class_methods.setdefault(direct.name, {})[
                    node.name] = nid
            else:
                info.defs[node.name] = nid
        elif isinstance(node, ast.ClassDef):
            qual = qualname_of(node)
            nid = _node_id(info.rel, qual)
            nodes.append({
                "id": nid,
                "kind": "class",
                "module": info.rel,
                "name": qual,
                "file": info.rel,
                "line": node.lineno,
            })
            info.defs[node.name] = nid
        elif isinstance(node, ast.Import):
            for alias in node.names:
                target = _module_rel_from_name(alias.name)
                local = alias.asname or alias.name.split(".")[0]
                if target is not None:
                    info.imported[local] = (target, None)
                else:
                    info.external.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            level = node.level or 0
            base = _resolve_relative(
                info.rel, level, node.module) if level else node.module
            for alias in node.names:
                if alias.name == "*":
                    continue
                if base is None:
                    info.external.add(node.module or "")
                    continue
                target_rel = _module_rel_from_name(base)
                if target_rel is None:
                    info.external.add(base.split(".")[0])
                    continue
                local = alias.asname or alias.name
                if base == "lib":
                    # ``from lib import publish`` — الاسم وحدة كاملة.
                    info.imported[local] = ("lib/%s.py" % alias.name, None)
                else:
                    info.imported[local] = (target_rel, alias.name)
    return nodes


def _resolve_call(func, info, infos, enclosing_class):
    """حلّ عقدة استدعاء إلى معرّف عقدة داخلية أو (None, False)."""
    if isinstance(func, ast.Name):
        name = func.id
        if name in _BUILTINS:
            return None, False
        if name in info.defs:
            return info.defs[name], True
        if name in info.imported:
            target_rel, orig = info.imported[name]
            if orig is None:
                return target_rel, True
            target_info = infos.get(target_rel)
            if target_info is not None and orig in target_info.defs:
                return target_info.defs[orig], True
            return target_rel, True
        return None, False
    if isinstance(func, ast.Attribute):
        base = func.value
        if isinstance(base, ast.Name):
            if base.id in ("self", "cls") and enclosing_class:
                methods = info.class_methods.get(enclosing_class, {})
                if func.attr in methods:
                    return methods[func.attr], True
                return None, False
            if base.id in info.imported:
                target_rel, _orig = info.imported[base.id]
                target_info = infos.get(target_rel)
                if target_info is not None \
                        and func.attr in target_info.defs:
                    return target_info.defs[func.attr], True
                return None, False
            if base.id in info.defs:
                methods = info.class_methods.get(base.id, {})
                if func.attr in methods:
                    return methods[func.attr], True
                return None, False
        return None, False
    return None, False


def _collect_calls(tree, info, infos):
    """تمريرة ثانية: حواف الاستدعاء (المحلول فقط) + عدد غير المحلول."""
    edges = []
    unresolved = 0

    class _Visitor(ast.NodeVisitor):
        def __init__(self):
            self.stack = []  # أسماء الدوال/الأصناف المحيطة
            self.class_stack = []

        def _caller(self):
            if self.stack:
                return _node_id(info.rel, ".".join(self.stack))
            return info.rel

        def visit_FunctionDef(self, node):
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        def visit_AsyncFunctionDef(self, node):
            self.visit_FunctionDef(node)

        def visit_ClassDef(self, node):
            self.class_stack.append(node.name)
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()
            self.class_stack.pop()

        def visit_Call(self, node):
            nonlocal unresolved
            enclosing = self.class_stack[-1] if self.class_stack else None
            target, ok = _resolve_call(node.func, info, infos, enclosing)
            if ok and target is not None:
                edges.append({
                    "from": self._caller(),
                    "to": target,
                    "kind": "calls",
                })
            elif isinstance(node.func, (ast.Name, ast.Attribute)):
                unresolved += 1
            self.generic_visit(node)

    _Visitor().visit(tree)
    return edges, unresolved


def _iter_py_files(root):
    """ملفات ``.py`` في الشجرة مرتبة — بلا بيئات افتراضية ولا مؤقت."""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if not _is_excluded_dir(d))
        for name in sorted(filenames):
            if name.endswith(".py"):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def extract_graph(root):
    """استخرج الرسم من شجرة ``root`` (مجلد). يرجع قاموس الرسم الحتمي."""
    root = os.fspath(root)
    if not os.path.exists(root):
        raise ValueError("جذر الشجرة غير موجود: %s" % root)
    if not os.path.isdir(root):
        raise ValueError("جذر الشجرة ليس مجلدًا: %s" % root)
    root = os.path.abspath(root)

    files = _iter_py_files(root)
    infos = {}
    nodes = []
    errors = []
    trees = {}
    for path in files:
        rel = _rel_posix(path, root)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                source = fh.read()
            tree = ast.parse(source, filename=rel)
        except (OSError, SyntaxError, ValueError) as exc:
            errors.append({
                "file": rel,
                "error": "تعذّر تحليل الملف: %s" % exc,
            })
            continue
        trees[rel] = tree
        info = _ModuleInfo(rel)
        infos[rel] = info
        nodes.extend(_collect_defs(tree, info))

    edges = []
    unresolved = 0
    for rel, tree in trees.items():
        info = infos[rel]
        seen_imports = set()
        for _local, (target_rel, _orig) in sorted(info.imported.items()):
            if target_rel in infos and target_rel != rel:
                key = (rel, target_rel)
                if key not in seen_imports:
                    seen_imports.add(key)
                    edges.append({
                        "from": rel,
                        "to": target_rel,
                        "kind": "imports",
                    })
        call_edges, n_unresolved = _collect_calls(tree, info, infos)
        edges.extend(call_edges)
        unresolved += n_unresolved

    seen = set()
    unique_edges = []
    for edge in sorted(
            edges, key=lambda e: (e["from"], e["to"], e["kind"])):
        key = (edge["from"], edge["to"], edge["kind"])
        if key not in seen:
            seen.add(key)
            unique_edges.append(edge)
    nodes = sorted(nodes, key=lambda n: n["id"])

    graph = {
        "version": 1,
        "root": root,
        "generated_by": "lib/code_graph.py (ast فقط — بلا شبكة)",
        "nodes": nodes,
        "edges": unique_edges,
        "stats": {
            "files": len(trees),
            "files_skipped": len(errors),
            "modules": sum(1 for n in nodes if n["kind"] == "module"),
            "functions": sum(1 for n in nodes
                             if n["kind"] in ("function", "method")),
            "classes": sum(1 for n in nodes if n["kind"] == "class"),
            "nodes": len(nodes),
            "edges": len(unique_edges),
            "import_edges": sum(1 for e in unique_edges
                                if e["kind"] == "imports"),
            "call_edges": sum(1 for e in unique_edges
                              if e["kind"] == "calls"),
            "unresolved_calls": unresolved,
        },
        "errors": sorted(errors, key=lambda e: e["file"]),
    }
    return graph


def build_graph(root):
    """اسم بديل لـ``extract_graph`` (توافق مع تسمية الأمر في T9)."""
    return extract_graph(root)


def save_graph(graph, path):
    """احفظ الرسم JSON حتميًا (مفاتيح مرتبة + سطر أخير)."""
    path = os.fspath(path)
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(graph, fh, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        fh.write("\n")
    return path


def load_graph(path):
    """اقرأ رسمًا محفوظًا — خطأ عربي إن غاب الملف أو فسد."""
    path = os.fspath(path)
    if not os.path.isfile(path):
        raise ValueError("ملف الرسم غير موجود: %s" % path)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            graph = json.load(fh)
    except (OSError, ValueError) as exc:
        raise ValueError("تعذّر قراءة ملف الرسم %s: %s" % (path, exc))
    if not isinstance(graph, dict) or "nodes" not in graph \
            or "edges" not in graph:
        raise ValueError("ملف الرسم ليس رسم كود صالحًا: %s" % path)
    return graph


def write_graph(root, output=None):
    """استخرج الرسم من ``root`` واحفظه (الافتراضي ``runs/code-graph.json``).

    يرجع (المسار، الرسم).
    """
    root = os.path.abspath(os.fspath(root))
    if output is None:
        output = os.path.join(root, "runs", GRAPH_FILENAME)
    graph = extract_graph(root)
    save_graph(graph, output)
    return os.path.abspath(output), graph


def _node_by_id(graph, node_id):
    for node in graph.get("nodes", []):
        if node["id"] == node_id:
            return node
    return None


def _resolve_target(graph, target):
    """حلّ هدف استعلام (``check_caption`` أو ``caption_check.check_caption``
    أو ``lib/caption_check.py:check_caption``) إلى معرّف عقدة أو None."""
    nodes = graph.get("nodes", [])
    if ":" in target:
        if _node_by_id(graph, target) is not None:
            return target
        return None
    if "." in target:
        module_part, _, func = target.rpartition(".")
        for node in nodes:
            if node["kind"] in ("function", "method", "class"):
                mod = node["module"]
                stem = mod[:-3] if mod.endswith(".py") else mod
                stem = stem.replace("/", ".")
                if stem == module_part \
                        or stem.endswith("." + module_part):
                    if node["name"].split(".")[-1] == func:
                        return node["id"]
        return None
    matches = [n["id"] for n in nodes
               if n["kind"] in ("function", "method", "class")
               and n["name"].split(".")[-1] == target]
    if len(matches) == 1:
        return matches[0]
    return None


def callers_of(graph, target):
    """من يستدعي الهدف؟ يرجع قائمة مرتبة {caller, file, function}.

    الهدف اسم دالة (``check_caption``) أو مؤهل
    (``caption_check.check_caption``) أو معرّف عقدة كامل.
    """
    node_id = _resolve_target(graph, target)
    if node_id is None:
        return []
    callers = {}
    for edge in graph.get("edges", []):
        if edge["kind"] == "calls" and edge["to"] == node_id:
            caller = edge["from"]
            if ":" in caller:
                module, func = caller.split(":", 1)
            else:
                module, func = caller, "<module>"
            callers[caller] = {"caller": caller, "file": module,
                               "function": func}
    return [callers[k] for k in sorted(callers)]


def callers_files_of(graph, target):
    """ملفات المستدعين للهدف — مرتبة وبلا تكرار."""
    return sorted({c["file"] for c in callers_of(graph, target)})


def _module_of(node_id):
    return node_id.split(":", 1)[0]


def dependents_of(graph, module):
    """ما الذي يعتمد على الوحدة؟ مستوردوها + مستدعو دوالها — مرتبة.

    ``module`` مثل ``lib/publish.py`` (أو ``lib.publish``).
    """
    module = _normalize_module_arg(module)
    deps = set()
    for edge in graph.get("edges", []):
        if edge["kind"] == "imports" and edge["to"] == module:
            deps.add(edge["from"])
        elif edge["kind"] == "calls" \
                and _module_of(edge["to"]) == module:
            deps.add(_module_of(edge["from"]))
    deps.discard(module)
    return sorted(deps)


def importers_of(graph, module):
    """ما الذي يستورد الوحدة؟ (حواف استيراد فقط) — مرتبة."""
    module = _normalize_module_arg(module)
    return sorted({e["from"] for e in graph.get("edges", [])
                   if e["kind"] == "imports" and e["to"] == module})


def tests_covering(graph, module):
    """أي ملفات اختبار تغطي الوحدة؟ تستوردها أو تستدعي دوالها."""
    module = _normalize_module_arg(module)
    covering = set()
    for edge in graph.get("edges", []):
        src = _module_of(edge["from"])
        if not src.startswith("tests/"):
            continue
        if edge["kind"] == "imports" and edge["to"] == module:
            covering.add(src)
        elif edge["kind"] == "calls" \
                and _module_of(edge["to"]) == module:
            covering.add(src)
    return sorted(covering)


def trace_path(graph, start, end):
    """أقصر مسار حواف (استيراد + استدعاء) من ``start`` إلى ``end``.

    العقدتان معرّفا عقدة أو مسارا وحدة (``studio.py``،
    ``lib/publish.py``). يرجع قائمة معرّفات أو [] إن لم يوجد مسار.
    """
    node_ids = {n["id"] for n in graph.get("nodes", [])}
    if start not in node_ids or end not in node_ids:
        return []
    if start == end:
        return [start]
    adjacency = {}
    for edge in graph.get("edges", []):
        adjacency.setdefault(edge["from"], set()).add(edge["to"])
    # الوحدة تصل إلى دوالها، والدالة تصل إلى وحدتها (للتنقل بين
    # المستويين في البحث).
    for node in graph.get("nodes", []):
        if node["kind"] != "module":
            adjacency.setdefault(node["module"], set()).add(node["id"])
            adjacency.setdefault(node["id"], set()).add(node["module"])
    queue = [[start]]
    seen = {start}
    while queue:
        path = queue.pop(0)
        for nxt in sorted(adjacency.get(path[-1], set())):
            if nxt in seen:
                continue
            if nxt == end:
                return path + [nxt]
            seen.add(nxt)
            queue.append(path + [nxt])
    return []


def find_publish_path(graph):
    """مسار النشر من الأمر إلى المنصة (سؤال التقييم 5).

    يرجع {steps, platforms, missing_legs}: السلسلة من
    ``studio.py:cmd_publish`` إلى دوال النشر في ``lib/publish.py``،
    مع توثيق صريح للساق التي لا يراها ``ast`` (الرفع على يوتيوب
    عبر ``subprocess`` إلى ``lib/youtube_upload.py``).
    """
    steps = trace_path(graph, "studio.py:cmd_publish",
                       "lib/publish.py:upload_youtube")
    if not steps:
        steps = trace_path(graph, "studio.py", "lib/publish.py")
    platforms = []
    for target, platform in (
            ("lib/publish.py:post_facebook", "facebook"),
            ("lib/publish.py:upload_youtube", "youtube"),
            ("lib/social_publish.py:upload_tiktok", "tiktok")):
        path = trace_path(graph, "studio.py:cmd_publish", target)
        if path:
            platforms.append({"platform": platform, "path": path})
    return {
        "steps": steps,
        "platforms": platforms,
        "missing_legs": [
            "lib/publish.py:upload_youtube ← lib/youtube_upload.py "
            "عبر subprocess (لا يراه ast — الرفع يُنفَّذ كعملية خارجية)",
        ],
    }


def summarize(graph):
    """ملخص عددي للرسم (للعرض وJSON)."""
    stats = dict(graph.get("stats", {}))
    stats["files_with_errors"] = len(graph.get("errors", []))
    return stats
