#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط بروتوكول سياق النموذج (MCP) — مسح 2026-12-13.

من وثائق https://modelcontextprotocol.io/ العامة (قراءة ساكنة
فقط — لا تنزيل ولا تثبيت ولا نسخ كود). البروتوكول يعرّف
بدائيات خادم (أدوات يقرر النموذج، موارد يقرر التطبيق،
برومبتات يقرر المستخدم) وبدائيات عميل (استنباط elicitation؛
وsampling/roots مهجورة منذ إصدار 2026-07-28)، فوق JSON-RPC
2.0 بنقل stdio أو Streamable HTTP، مع اكتشاف server/discover
وإشعارات list_changed وترقيم بمؤشر وتقدم وإلغاء.

عندنا أصلًا: mcp[cli] وخادم tts-mcp وcompact_tools — فهذا
الملف يأخذ الأنماط غير المغطاة فقط، محليًا بلا شبكة وبلا
تنفيذ أوامر:

- ``discover_manifest``: بيان اكتشاف بأسلوب server/discover
  من مخطط أوامر الاستوديو: إصدارات مدعومة وقدرات وهوية
  وأدوات بتلميحات annotations (readOnly/destructive/
  idempotent/openWorld) مستنتجة من تصنيف القراءة القائم.
- ``resource_template_match``: قوالب موارد URI بمتغيرات
  ``{name}`` و``{name*}`` — مطابقة واستخراج، بلا قراءة ملفات.
- ``render_prompt``: برومبتات قوالب بوسائط معلنة — وسيط
  ناقص أو زائد رفض صريح.
- ``validate_elicitation``: مخطط استنباط مقيد (أنواع بدائية
  فقط، بلا تداخل) وحارس صارم: لا يُطلب سر/كلمة سر أبدًا.
- ``paginate``: ترقيم بمؤشر معتم قابل للاستئناف.
- ``progress_event``/``cancel_event``: أحداث تقدم رتيبة
  وإلغاء بسبب — تحقق شكلي فقط.
- ``validate_structured``: محتوى مهيكل ضد مخطط خرج بسيط
  (نوع/مطلوب/خصائص) — فشل مغلق برسائل مسماة.
- ``list_changed_diff``: فرق قائمتي أدوات لإشعار التغير.

من الصفر بالكامل — بلا كود منسوخ من أي مصدر.
"""
import base64
import json
import re

__all__ = [
    "MCPError", "PROTOCOL_VERSIONS", "discover_manifest",
    "tool_annotations", "resource_template_match",
    "render_prompt", "validate_elicitation", "paginate",
    "progress_event", "cancel_event", "validate_structured",
    "list_changed_diff",
]

PROTOCOL_VERSIONS = ("2025-11-25", "2026-07-28")
_SECRET_WORDS = ("password", "secret", "token", "api_key",
                 "apikey", "credential", "كلمة السر", "سر")


class MCPError(ValueError):
    pass


def tool_annotations(name, readonly_names=()):
    """تلميحات أداة: قراءة فقط من التصنيف، وحذف/نشر مدمّر."""
    readonly = name in set(readonly_names)
    destructive = any(w in name for w in
                      ("delete", "publish", "reset", "remove"))
    return {"readOnlyHint": readonly,
            "destructiveHint": bool(destructive and not readonly),
            "idempotentHint": readonly,
            "openWorldHint": any(w in name for w in
                                 ("publish", "upload", "fetch",
                                  "search", "webhook"))}


def discover_manifest(schema, server_name="qisas-studio",
                      version="", readonly_names=()):
    """بيان اكتشاف من مخطط أوامر export_schema."""
    commands = (schema or {}).get("commands") or []
    tools = []
    for cmd in commands:
        name = cmd.get("name") or ""
        if not name:
            continue
        tools.append({
            "name": name,
            "description": (cmd.get("help") or "")[:200],
            "annotations": tool_annotations(name, readonly_names),
            "subcommands": [s.get("name") for s in
                            cmd.get("subcommands") or []],
        })
    return {
        "supportedVersions": list(PROTOCOL_VERSIONS),
        "serverInfo": {"name": server_name, "version": version},
        "capabilities": {
            "tools": {"listChanged": True},
            "resources": {"subscribe": False},
            "prompts": {"listChanged": False},
            "elicitation": {},
        },
        "tools": tools,
        "toolCount": len(tools),
    }


def resource_template_match(template, uri):
    """مطابقة قالب مورد URI؛ None عند عدم المطابقة."""
    pattern = ""
    pos = 0
    for m in re.finditer(r"\{([A-Za-z_][A-Za-z0-9_]*)(\*?)\}",
                         template):
        pattern += re.escape(template[pos:m.start()])
        pattern += "(?P<%s>%s)" % (
            m.group(1), ".+" if m.group(2) else "[^/]+")
        pos = m.end()
    pattern += re.escape(template[pos:])
    match = re.fullmatch(pattern, uri)
    return match.groupdict() if match else None


def render_prompt(template, arguments, declared):
    """برومبت قالب بوسائط معلنة فقط — ناقص/زائد رفض."""
    declared = list(declared or [])
    arguments = dict(arguments or {})
    missing = [d for d in declared if d not in arguments]
    extra = [k for k in arguments if k not in declared]
    if missing:
        raise MCPError("وسائط برومبت ناقصة: %s" % ", ".join(missing))
    if extra:
        raise MCPError("وسائط برومبت غير معلنة: %s"
                       % ", ".join(sorted(extra)))
    text = template
    for key in declared:
        text = text.replace("{%s}" % key, str(arguments[key]))
    return {"messages": [{"role": "user",
                          "content": {"type": "text",
                                      "text": text}}]}


def validate_elicitation(schema):
    """مخطط استنباط مقيد: بدائيات مسطحة، ولا أسرار أبدًا."""
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise MCPError("مخطط الاستنباط يجب أن يكون object")
    props = schema.get("properties") or {}
    if not props:
        raise MCPError("مخطط الاستنباط بلا خصائص")
    allowed = ("string", "number", "integer", "boolean")
    for name, spec in props.items():
        low = name.lower()
        if any(w in low for w in _SECRET_WORDS):
            raise MCPError("الاستنباط لا يطلب أسرارًا أبدًا: %s" % name)
        if not isinstance(spec, dict) or spec.get("type") not in allowed:
            raise MCPError("خاصية استنباط غير بدائية: %s" % name)
        if "enum" in spec and spec["type"] != "string":
            raise MCPError("enum للسلاسل فقط: %s" % name)
    required = schema.get("required") or []
    unknown = [r for r in required if r not in props]
    if unknown:
        raise MCPError("مطلوب غير معلن: %s" % ", ".join(unknown))
    return {"ok": True, "fields": sorted(props),
            "required": list(required)}


def paginate(items, cursor=None, page_size=50):
    """ترقيم بمؤشر معتم (base64 لإزاحة) — استئناف حتمي."""
    items = list(items or [])
    if page_size < 1 or page_size > 500:
        raise MCPError("حجم الصفحة 1..500")
    offset = 0
    if cursor:
        try:
            offset = int(base64.urlsafe_b64decode(
                cursor.encode()).decode())
        except Exception:
            raise MCPError("مؤشر ترقيم غير صالح")
        if offset < 0 or offset > len(items):
            raise MCPError("مؤشر ترقيم خارج النطاق")
    page = items[offset:offset + page_size]
    nxt = offset + page_size
    return {"items": page,
            "nextCursor": (base64.urlsafe_b64encode(
                str(nxt).encode()).decode()
                if nxt < len(items) else None),
            "total": len(items)}


def progress_event(token, progress, total=None, message=""):
    if not token:
        raise MCPError("حدث التقدم يحتاج رمز تقدم")
    if progress < 0 or (total is not None
                        and not 0 <= progress <= total):
        raise MCPError("تقدم خارج النطاق")
    return {"method": "notifications/progress",
            "params": {"progressToken": token,
                       "progress": progress, "total": total,
                       "message": message}}


def cancel_event(request_id, reason=""):
    if request_id is None or request_id == "":
        raise MCPError("الإلغاء يحتاج معرّف طلب")
    return {"method": "notifications/cancelled",
            "params": {"requestId": request_id, "reason": reason}}


def _type_ok(value, kind):
    return {"string": isinstance(value, str),
            "number": type(value) in (int, float)
            and not isinstance(value, bool),
            "integer": isinstance(value, int)
            and not isinstance(value, bool),
            "boolean": isinstance(value, bool),
            "array": isinstance(value, list),
            "object": isinstance(value, dict)}.get(kind, False)


def validate_structured(content, output_schema):
    """محتوى مهيكل ضد مخطط خرج — أخطاء مسماة، فشل مغلق."""
    errors = []
    schema = output_schema or {}
    if schema.get("type") and not _type_ok(content, schema["type"]):
        errors.append("النوع الجذري ليس %s" % schema["type"])
    if isinstance(content, dict):
        for req in schema.get("required") or []:
            if req not in content:
                errors.append("حقل مطلوب غائب: %s" % req)
        for name, spec in (schema.get("properties")
                           or {}).items():
            if name in content and spec.get("type") and not _type_ok(
                    content[name], spec["type"]):
                errors.append("حقل %s ليس %s" % (name, spec["type"]))
    return {"ok": not errors, "errors": errors}


def list_changed_diff(old_names, new_names):
    old, new = set(old_names or []), set(new_names or [])
    return {"added": sorted(new - old),
            "removed": sorted(old - new),
            "changed": old != new,
            "notification": ("notifications/tools/list_changed"
                             if old != new else None)}


def _demo():  # pragma: no cover
    print(json.dumps(paginate([1, 2, 3], page_size=2),
                     ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":  # pragma: no cover
    _demo()
