#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ملف قدرات آلي — `lib/capabilities.py` (المرحلة 6، جولة CLI-Anything).

يلخّص شروط التشغيل الهشّة من قسم «الحدود» في ``README-AR.md``
في ملف بيانات واحد (``lib/capabilities.json``) — إدخال
واحد لكل نقطة في القسم، لا قدرات مخترعة خارجه:

``{"id", "description", "status", "command"}`` حيث ``status``
واحد من ``supported``/``partial``/``not-supported``، و``command``
أمر CLI المرتبط أو ``null`` إن لم يكن للنقطة أمر واحد.

النمط نفسه في ``lib/plugin_registry.py``: تحميل مخبأ مرة
واحدة، ونسخ عند الإرجاع، والمعرّف المجهول يرجع ``None``
بلا استثناء.

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""
import json
import os

STATUSES = ("supported", "partial", "not-supported")

_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "capabilities.json")
_DATA = None


def _load_data():
    """اقرأ ملف البيانات مرة واحدة (نسخة مخبأة)."""
    global _DATA
    if _DATA is None:
        with open(_DATA_PATH, "r", encoding="utf-8") as fh:
            _DATA = json.load(fh)
    return _DATA


def list_capabilities():
    """اسرد كل القدرات (نسخًا — تعديلها لا يغيّر الملف)."""
    return [dict(entry)
            for entry in _load_data().get("capabilities", [])]


def get_capability(cap_id):
    """ارجع قدرة بمعرّفها، أو None إن لم توجد.

    المعرّف غير النصي أو الفارغ أو المجهول يرجع ``None``
    بلا استثناء.
    """
    if not isinstance(cap_id, str):
        return None
    cap_id = cap_id.strip()
    if not cap_id:
        return None
    for entry in _load_data().get("capabilities", []):
        if entry.get("id") == cap_id:
            return dict(entry)
    return None


def check_commands(schema):
    """تحقق أن كل ``command`` غير فارغ في الملف موجود في المخطط.

    يرجع ``{"ok", "missing", "detail"}`` حيث ``missing``
    قائمة ``{"id", "command"}`` للقدرات التي يشير أمرها
    لأمر غير موجود في المخطط (``command: null`` يُتخطى —
    لا أمر واحد لتلك النقطة). مخطط ليس قاموسًا يُعامل
    كمخطط بلا أوامر (``ok: False``) بلا استثناء.
    """
    if not isinstance(schema, dict):
        names = set()
    else:
        names = {entry.get("name")
                 for entry in schema.get("commands") or []
                 if isinstance(entry, dict)}
    missing = [{"id": entry.get("id"), "command": entry.get("command")}
               for entry in _load_data().get("capabilities", [])
               if entry.get("command") and entry["command"] not in names]
    if not missing:
        return {"ok": True, "missing": [],
                "detail": "كل أوامر القدرات موجودة في المخطط"}
    return {"ok": False, "missing": missing,
            "detail": "أوامر قدرات غير موجودة في المخطط: %s"
                      % ", ".join("%s (%s)" % (m["id"], m["command"])
                                  for m in missing)}
