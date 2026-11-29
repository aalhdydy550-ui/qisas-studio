#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سجل إضافات داخلي — `lib/plugin_registry.py` (المرحلة 4، جولة CLI-Anything).

يسرد الخلفيات الأربع (`--backend` في `studio.py`) وسلسلة
مزودي LLM وقوالب القصص من ملف بيانات واحد
(`lib/plugin_registry_data.json`) — بلا نشر خارجي وبلا PyPI،
وبلا أي كود منسوخ من مستودع خارجي: كل إدخال مأخوذ من كود
الاستوديو نفسه (خيارات `--backend`، و`providers_from_config`
في `lib/omniroute_client.py`، و`list_templates` في
`lib/story_templates.py`).

الفحوصات ثابتة فقط — بلا شبكة، بلا استدعاء LLM، بلا أسرار:
- الخلفية: الثنائي/المسار المسجَّل موجود (`file`) أو في PATH
  (`which`).
- المزود: الإعداد مسجَّل في ملف البيانات (اسم موديل غير فارغ)
  — وجود الإعداد فقط، لا اتصال حي.
- القالب: الاسم موجود في `list_templates()` (عربي أو إنجليزي).

الاسم/الصنف المجهول لا يرفع استثناءً أبدًا: `list_plugins`
ترجع `[]` للصنف المجهول، و`get_plugin` ترجع `None`، و`health`
ترجع `{"ok": False, "detail": ...}`.
"""
import json
import os
import shutil

KINDS = ("backends", "providers", "templates")

_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "plugin_registry_data.json")
_DATA = None


def _load_data():
    """اقرأ ملف البيانات مرة واحدة (نسخة مخبأة)."""
    global _DATA
    if _DATA is None:
        with open(_DATA_PATH, "r", encoding="utf-8") as fh:
            _DATA = json.load(fh)
    return _DATA


def list_plugins(kind=None):
    """اسرد الإضافات: صنف واحد أو الكل.

    بلا صنف يرجع قاموسًا {الصنف: [الإدخالات]}؛ ومع صنف
    يرجع قائمة إدخالاته (نسخًا — تعديلها لا يغيّر السجل).
    الصنف المجهول يرجع [] بلا استثناء.
    """
    data = _load_data()
    if kind is None:
        return {k: [dict(e) for e in data.get(k, [])] for k in KINDS}
    if kind not in KINDS:
        return []
    return [dict(e) for e in data.get(kind, [])]


def get_plugin(kind, name):
    """ارجع إدخالًا واحدًا بالصنف والاسم، أو None إن لم يوجد.

    القوالب مسجلة بلغتين (ar/en) لنفس الاسم؛ بلا تحديد لغة
    يُرجَّح العربي.
    """
    if kind not in KINDS or not isinstance(name, str):
        return None
    name = name.strip()
    if not name:
        return None
    entries = [e for e in _load_data().get(kind, [])
               if e.get("name") == name]
    if not entries:
        return None
    if kind == "templates":
        for entry in entries:
            if entry.get("lang") == "ar":
                return dict(entry)
    return dict(entries[0])


def health(kind, name):
    """فحص صحي ثابت لإضافة: `{"ok": bool, "detail": str}`.

    بلا شبكة وبلا استدعاء LLM وبلا أسرار. الصنف/الاسم
    المجهول يرجع `ok: False` بلا استثناء.
    """
    if kind not in KINDS:
        return {"ok": False,
                "detail": "صنف إضافات غير معروف: %s (المتاح: %s)"
                          % (kind, ", ".join(KINDS))}
    entry = get_plugin(kind, name)
    if entry is None:
        return {"ok": False,
                "detail": "إضافة غير معروفة: %s/%s" % (kind, name)}
    if kind == "backends":
        return _backend_health(entry)
    if kind == "providers":
        return _provider_health(entry)
    return _template_health(entry)


def _backend_health(entry):
    """الخلفية: الثنائي/المسار المسجَّل موجود؟"""
    check = entry.get("check")
    target = entry.get("target") or ""
    if check == "which":
        found = shutil.which(target) is not None
        return {"ok": found,
                "detail": ("الثنائي %s موجود في PATH" % target)
                          if found else
                          ("الثنائي %s غير موجود في PATH" % target)}
    path = os.path.expanduser(target)
    found = bool(path) and os.path.isfile(path)
    return {"ok": found,
            "detail": ("المسار %s موجود" % path) if found else
                      ("المسار %s غير موجود" % path)}


def _provider_health(entry):
    """المزود: الإعداد مسجَّل فقط (موديل غير فارغ) — بلا اتصال حي."""
    model = (entry.get("model") or "").strip()
    if not model:
        return {"ok": False,
                "detail": "المزود %s بلا موديل مسجَّل في السجل"
                          % entry.get("name")}
    return {"ok": True,
            "detail": "الإعداد موجود في السجل (الموديل %s) — فحص "
                      "ثابت فقط، بلا اتصال حي بالمزود" % model}


def _template_health(entry):
    """القالب: الاسم موجود في list_templates() (عربي أو إنجليزي)."""
    from lib import story_templates
    name = entry.get("name")
    known = ([n for n, _ in story_templates.list_templates()] +
             [n for n, _ in story_templates.list_templates("en")])
    if name in known:
        return {"ok": True,
                "detail": "القالب %s موجود في list_templates()" % name}
    return {"ok": False,
            "detail": "القالب %s غير موجود في list_templates()" % name}
