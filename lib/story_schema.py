#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مخطط قصة صارم — جولة الأنماط (v0.1.68)، ai-shorts §6.1.

قرار المنسق: توسيع المخطط الحالي لا صيغة JSON جديدة — هذا
المخطط يطابق مخرجات `lib.story_templates.build_scene_outline`
حرفيًا (نفس الحقول والأنواع) ويضيف حقل `overlays` الاختياري
(التراكبات المربوطة بالكلمات من `lib.caption_templates`).

- `additionalProperties: false` في كل مستوى: أي حقل مجهول
  (خطأ إملائي عادةً) يفشل مبكرًا باسم الحقل بدل فيديو
  معطوب صامت.
- `validate_story(data)` تفشل عند أول مخالفة وتسمّي الحقل
  بمساره الكامل (مثل `scenes[1].beat`) — لا تجمع الأخطاء.
- بايثون خالص بلا اعتماديات (لا `jsonschema`): التحقق
  منفَّذ يدويًا على بنية المخطط نفسها، والمخطط نفسه بصيغة
  JSON Schema قياسية فيمكن قراءته والتحقق منه بأي أداة.
"""
import json
import os

__all__ = ["STORY_SCHEMA", "StorySchemaError", "validate_story",
           "validate_story_file"]

_BEATS = ("hook", "escalation", "twist", "moral")
_OVERLAY_KINDS = ("hook", "reveal", "list", "counter", "cta")

_SCENE_SCHEMA = {
    "type": "object",
    "required": ["scene", "beat", "prompt"],
    "additionalProperties": False,
    "properties": {
        "scene": {"type": "integer", "minimum": 1},
        "beat": {"type": "string", "enum": list(_BEATS)},
        "beat_label": {"type": "string"},
        "prompt": {"type": "string", "minLength": 1},
        "duration_seconds": {"type": "integer", "minimum": 1},
        # حقول مزامنة اختيارية — يتحقق منها
        # `lib.caption_check.check_sync_fields` بعد الصوت.
        "atWord": {"type": "string"},
        "impactWord": {"type": "string"},
        "list": {"type": "array",
                 "items": {"type": "string", "minLength": 1}},
    },
}

_OVERLAY_SCHEMA = {
    "type": "object",
    "required": ["kind", "text"],
    "additionalProperties": False,
    "properties": {
        "kind": {"type": "string", "enum": list(_OVERLAY_KINDS)},
        "text": {"type": "string", "minLength": 1},
        "atWord": {"type": "string"},
        "startMs": {"type": "integer", "minimum": 0},
        "endMs": {"type": "integer", "minimum": 0},
        "position": {"type": "string"},
        # موضع CTA الرقمي فوق منطقة الواجهة (top ‏1280 من 1920).
        "top": {"type": "integer", "minimum": 0},
    },
}

STORY_SCHEMA = {
    "type": "object",
    "required": ["title", "hero", "situation", "scenes"],
    "additionalProperties": False,
    "properties": {
        "template": {"type": "string"},
        "template_label": {"type": "string"},
        "lang": {"type": "string", "enum": ["ar", "en"]},
        "title": {"type": "string", "minLength": 1},
        "hero": {"type": "string", "minLength": 1},
        "situation": {"type": "string", "minLength": 1},
        "moral": {"type": "string"},
        "hook": {"type": "string"},
        "closing_question": {"type": "string"},
        "clips": {"type": "integer", "minimum": 1, "maximum": 12},
        "clip_seconds": {"type": "integer", "minimum": 1},
        "total_duration_seconds": {"type": "integer", "minimum": 1},
        "scenes": {"type": "array", "minItems": 1,
                   "items": _SCENE_SCHEMA},
        "overlays": {"type": "array", "items": _OVERLAY_SCHEMA},
        "voice": {"type": "string"},
    },
}


class StorySchemaError(Exception):
    """مخالفة مخطط قصة (رسالتها عربية وتسمّي الحقل)."""


def _fail(path, detail):
    raise StorySchemaError("مخطط القصة مرفوض — الحقل «%s»: %s"
                           % (path, detail))


def _check_type(value, schema, path):
    """افحص نوع قيمة واحدة (bool ليست integer أبدًا)."""
    kind = schema.get("type")
    if kind == "string":
        if not isinstance(value, str):
            _fail(path, "يجب أن يكون نصًا")
    elif kind == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            _fail(path, "يجب أن يكون عددًا صحيحًا")
    elif kind == "array":
        if not isinstance(value, list):
            _fail(path, "يجب أن يكون قائمة")
    elif kind == "object":
        if not isinstance(value, dict):
            _fail(path, "يجب أن يكون كائنًا")
    if isinstance(value, str) and "minLength" in schema:
        if len(value) < schema["minLength"]:
            _fail(path, "النص فارغ (الحد الأدنى %d أحرف)"
                  % schema["minLength"])
    if isinstance(value, int) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            _fail(path, "القيمة %d تحت الحد الأدنى %d"
                  % (value, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            _fail(path, "القيمة %d فوق الحد الأقصى %d"
                  % (value, schema["maximum"]))
    if "enum" in schema and value not in schema["enum"]:
        _fail(path, "القيمة «%s» غير مسموحة (المتاح: %s)"
              % (value, "، ".join(str(x) for x in schema["enum"])))


def _validate(value, schema, path):
    """تحقق تعاودي من قيمة ضد مخطط فرعي — يفشل عند أول مخالفة."""
    _check_type(value, schema, path)
    if schema.get("type") == "object" and isinstance(value, dict):
        for field in schema.get("required", []):
            if field not in value:
                _fail("%s.%s" % (path, field) if path else field,
                      "حقل مطلوب مفقود")
        allowed = set(schema.get("properties", {}))
        if schema.get("additionalProperties") is False:
            for field in value:
                if field not in allowed:
                    _fail("%s.%s" % (path, field) if path else field,
                          "حقل مجهول — تحقق من الإملاء")
        for field, sub in schema.get("properties", {}).items():
            if field in value:
                _validate(value[field], sub,
                          "%s.%s" % (path, field) if path else field)
    if schema.get("type") == "array" and isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            _fail(path, "القائمة فارغة (الحد الأدنى %d عناصر)"
                  % schema["minItems"])
        for i, item in enumerate(value):
            _validate(item, schema["items"], "%s[%d]" % (path, i))


def validate_story(data):
    """تحقق من قاموس قصة ضد STORY_SCHEMA.

    يرجع True إن سليم؛ ويرفع StorySchemaError عند أول مخالفة
    يسمّي الحقل بمساره (مثل «scenes[1].beat» أو «titel»
    المجهول). غير القاموس أصلًا يرفع بالرسالة نفسها.
    """
    if not isinstance(data, dict):
        raise StorySchemaError(
            "مخطط القصة مرفوض — القصة يجب أن تكون كائنًا "
            "(وصل: %s)" % type(data).__name__)
    _validate(data, STORY_SCHEMA, "")
    return True


def validate_story_file(path):
    """اقرأ ملف JSON وتحقق منه — يرجع True إن سليم.

    ملف غير موجود أو JSON تالف يرفع StorySchemaError عربيًا
    (لا FileNotFoundError/ValueError خامًا) حتى يصلح مسار
    التحقق رسالة واحدة موحدة.
    """
    if not os.path.isfile(path):
        raise StorySchemaError("ملف القصة غير موجود: %s" % path)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError) as exc:
        raise StorySchemaError("ملف القصة ليس JSON صالحًا (%s): %s"
                               % (path, exc))
    return validate_story(data)
