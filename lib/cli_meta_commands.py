#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""معالجات CLI لقدرات «لا أمر CLI» (جولة CLI-Anything، المرحلة 5).

غلاف رقيق فوق ثلاث مكتبات قائمة بلا إعادة تنفيذ لمنطقها:

- `lib/publish_meta.py`: توليد عنوان/وسوم/وصف النشر.
- `lib/story_templates.py`: قوالب القصص ومخططات المشاهد منها.
- `lib/scene_plan.py`: خطط مشاهد Veo (بناءً وتنسيقًا).

كل معالج يأخذ وسائط صريحة + كائن `Output` من
`lib/cli_output.py`، ويصدر وثيقة واحدة بالضبط عبره (نجاح
`{"ok": true, ...}` أو خطأ `{"ok": false, "error", "hint",
"exitCode"}`) — بلا اعتماد على argparse وبلا أي إخراج مباشر
من هذه الوحدة. رموز الخروج من جدول العقد الموحّد: قالب أو
قصة مجهولة ← 7، ومدخلات غير صالحة ← 8، وغيرها ← 1.

الموافقة على الإنفاق غير تفاعلية هنا أبدًا: المعالجات تبني
الخطط فقط ولا تستدعي مسار الموافقة التفاعلي؛ وسيط
`auto_approve` يُسجَّل في النتيجة فقط (`approved: true`)
ليتصرّف المنسّق (studio.py) وفقه عند التوصيل. وبلا `cfg`
ممرَّر يُبنى بلا سقف وبلا رصيد مسجَّل (يفحص `check_cap`
حينها لا شيء — والمنسّق يمرّر `cfg` الحقيقي عند التوصيل).
"""
from lib import publish_meta
from lib import scene_plan as scene_plan_lib
from lib import story_templates
from lib.cli_output import (
    EXIT_DATA_ERROR,
    EXIT_FAILURE,
    EXIT_NOT_FOUND,
    EXIT_OK,
    Output,
)

_UNKNOWN_TEMPLATE_AR = "قالب قصة غير معروف"
_UNKNOWN_TEMPLATE_EN = "Unknown story template"


def _is_unknown_template(exc):
    """هل ValueError سببه قالب مجهول (رمز 7 لا 8)؟"""
    text = str(exc)
    return (_UNKNOWN_TEMPLATE_AR in text
            or _UNKNOWN_TEMPLATE_EN in text)


def _fail(out, message, hint, code):
    """وثيقة خطأ واحدة عبر `out`، وارجع رمزها."""
    return out.error(message, hint=hint, code=code)


def _done(out, value, human_lines=None):
    """وثيقة نجاح واحدة عبر `out`، وارجع 0."""
    out.result(value, human_lines=human_lines)
    return EXIT_OK


def _blank(value):
    """نص فارغ أو غير نص؟"""
    return not isinstance(value, str) or not value.strip()


def _story_has_text(story):
    """هل في القصة (سلسلة أو قاموس) نص يُولَّد منه ميتا؟"""
    if isinstance(story, str):
        return bool(story.strip())
    if isinstance(story, dict):
        for key in ("title", "text", "story"):
            value = story.get(key)
            if isinstance(value, str) and value.strip():
                return True
    return False


def _out_or_default(out):
    """`Output` الممرَّر، أو JSON افتراضي إن لم يُمرَّر."""
    return out if isinstance(out, Output) else Output(json_mode=True)


def cmd_publish_meta(story, part=1, parts=1, out=None, chat_fn=None):
    """ولّد بيانات نشر قصة (عنوان/وصف/وسوم).

    story سلسلة أو قاموس كما يقبله
    `generate_publish_meta`؛ وpart/parts الصريحان يغلّبان
    القاموس. chat_fn(prompt) -> نص النموذج (مرة واحدة)؛
    None أو فشل = البديل المحلي. النتيجة قاموس الميتا نفسه
    (title/description/tags/hashtags/source)، وسطور
    `format_for_publish` هي السطور البشرية.
    """
    out = _out_or_default(out)
    if not _story_has_text(story):
        return _fail(out, "القصة فارغة — لا يمكن توليد بيانات نشر",
                     "مرّر نص قصة أو قاموسًا فيه title/text",
                     EXIT_DATA_ERROR)
    try:
        meta = publish_meta.generate_publish_meta(
            story, part=part, parts=parts, chat_fn=chat_fn)
    except ValueError as exc:
        return _fail(out, str(exc),
                     "أرقام الأجزاء: part بين 1 وparts، وparts ≥ 1",
                     EXIT_DATA_ERROR)
    except Exception as exc:
        return _fail(out, "فشل توليد بيانات النشر: %s" % exc,
                     "أعد المحاولة؛ وبلا chat_fn يُستخدم البديل المحلي",
                     EXIT_FAILURE)
    publish = publish_meta.format_for_publish(meta)
    human_lines = ["العنوان: %s" % publish["title"],
                   "الكابشن: %s" % publish["caption"],
                   "الوسوم: %s" % publish["tags"]]
    return _done(out, meta, human_lines=human_lines)


def cmd_templates(action, name=None, lang="ar", out=None,
                  title=None, hero=None, situation=None,
                  moral=None, clips=6):
    """قوالب القصص: list / show / outline.

    - `list`: كل القوالب باللغة المطلوبة.
    - `show`: قالب واحد (name) مع أطواره.
    - `outline`: مخطط مشاهد من القالب (name) + title/hero/
      situation (وmoral/clips اختياريان)، مع نص القصة
      المجمَّع من المخطط في حقل `story_text`.

    القالب المجهول ← خطأ برمز 7؛ واللغة أو الفعل أو المدخلات
    غير الصالحة ← رمز 8.
    """
    out = _out_or_default(out)
    action = (action or "").strip().lower() \
        if isinstance(action, str) else ""
    if action == "list":
        try:
            templates = story_templates.list_templates(lang)
        except ValueError as exc:
            return _fail(out, str(exc),
                         "لغة القالب المتاحة: ar أو en",
                         EXIT_DATA_ERROR)
        value = {"templates": [{"name": item[0], "label": item[1]}
                               for item in templates],
                 "lang": (lang or "ar"),
                 "count": len(templates)}
        human_lines = ["القوالب (%s):" % value["lang"]]
        human_lines += ["  %s — %s" % (item[0], item[1])
                        for item in templates]
        return _done(out, value, human_lines=human_lines)
    if action == "show":
        if _blank(name):
            return _fail(out, "اسم القالب مفقود",
                         "مرّر name لأمر show (مثال: parents)",
                         EXIT_DATA_ERROR)
        try:
            template = story_templates.get_template(name, lang=lang)
        except ValueError as exc:
            code = EXIT_NOT_FOUND if _is_unknown_template(exc) \
                else EXIT_DATA_ERROR
            hint = ("القوالب المتاحة: relatives_injustice، parents، "
                    "honesty_charity") \
                if code == EXIT_NOT_FOUND \
                else "لغة القالب المتاحة: ar أو en"
            return _fail(out, str(exc), hint, code)
        human_lines = ["القالب: %s (%s)"
                       % (template["label"], template["name"]),
                       "الوصف: %s" % template["description"],
                       "العبرة الافتراضية: %s"
                       % template["default_moral"],
                       "سؤال الختام: %s"
                       % template["closing_question"]]
        human_lines += ["  %s: %s" % (beat, text)
                        for beat, text in template["beats"].items()]
        return _done(out, template, human_lines=human_lines)
    if action == "outline":
        if _blank(name):
            return _fail(out, "اسم القالب مفقود",
                         "مرّر name لأمر outline (مثال: parents)",
                         EXIT_DATA_ERROR)
        try:
            outline = story_templates.build_scene_outline(
                name, title, hero, situation,
                moral=moral, clips=clips, lang=lang)
            story_text = story_templates.render_story_text(outline)
        except ValueError as exc:
            code = EXIT_NOT_FOUND if _is_unknown_template(exc) \
                else EXIT_DATA_ERROR
            hint = ("القوالب المتاحة: relatives_injustice، parents، "
                    "honesty_charity") \
                if code == EXIT_NOT_FOUND \
                else ("مرّر title وhero وsituation غير فارغة، "
                      "وclips بين 1 و12، ولغة ar أو en")
            return _fail(out, str(exc), hint, code)
        value = dict(outline)
        value["story_text"] = story_text
        human_lines = story_templates.format_outline(outline) \
            .rstrip("\n").split("\n")
        return _done(out, value, human_lines=human_lines)
    return _fail(out, "فعل غير معروف لقوالب القصص: %s" % (action,),
                 "الأفعال المتاحة: list، show، outline",
                 EXIT_DATA_ERROR)


def cmd_scene_plan(action, story=None, template=None, title=None,
                   hero=None, situation=None, out=None,
                   auto_approve=False, cfg=None, clips=6,
                   moral=None, plan=None):
    """خطط مشاهد Veo: build / from-template / format.

    - `build`: خطة لقصة طابور (story قاموس أو عنوان سلسلة)،
      مع قالب اختياري (template/hero/situation/moral).
    - `from-template`: خطة من قالب مباشرة بلا قصة طابور
      (template/title/hero/situation كلها مطلوبة).
    - `format`: نص الخطة المبنية (plan، أو story إن كان
      قاموس خطة فيه scenes) عبر `format_plan`.

    بلا `cfg` يُبنى بلا سقف/رصيد (المنسّق يمرّر `cfg`
    الحقيقي عند التوصيل). تجاوز السقف/الرصيد (CapError)
    ← رمز 1؛ والقالب المجهول ← 7؛ والقصة المفقودة ← 7؛
    والمدخلات غير الصالحة ← 8. لا يُستدعى مسار الموافقة
    التفاعلي هنا أبدًا؛ و`auto_approve` يُسجَّل فقط في
    حقل `approved` بالنتيجة.
    """
    out = _out_or_default(out)
    action = (action or "").strip().lower() \
        if isinstance(action, str) else ""
    cfg = cfg if isinstance(cfg, dict) else {}
    if action == "build":
        if story is None:
            return _fail(out, "القصة غير موجودة",
                         "مرّر قصة طابور (قاموس) أو عنوانها",
                         EXIT_NOT_FOUND)
        story_dict = {"title": story} \
            if isinstance(story, str) else story
        if not isinstance(story_dict, dict):
            return _fail(out, "القصة يجب أن تكون قاموسًا أو عنوانًا",
                         "مرّر قاموس قصة طابور أو عنوانها سلسلة",
                         EXIT_DATA_ERROR)
        try:
            built = scene_plan_lib.build_scene_plan(
                cfg, story_dict, clips=clips, template=template,
                template_hero=hero, template_situation=situation,
                template_moral=moral)
        except scene_plan_lib.CapError as exc:
            return _fail(out, str(exc),
                         "ارفع السقف بـ balance --cap N أو قلّل المقاطع",
                         EXIT_FAILURE)
        except ValueError as exc:
            code = EXIT_NOT_FOUND if _is_unknown_template(exc) \
                else EXIT_DATA_ERROR
            hint = ("القوالب المتاحة: relatives_injustice، parents، "
                    "honesty_charity") \
                if code == EXIT_NOT_FOUND \
                else ("مرّر عنوان قصة غير فارغ، وclips بين 1 و12")
            return _fail(out, str(exc), hint, code)
        value = dict(built)
        value["approved"] = bool(auto_approve)
        human_lines = scene_plan_lib.format_plan(built) \
            .rstrip("\n").split("\n")
        human_lines.append("الموافقة: %s"
                           % ("تلقائية" if auto_approve
                              else "معلّقة — بانتظار موافقتك"))
        return _done(out, value, human_lines=human_lines)
    if action == "from-template":
        missing = [field for field, val in
                   (("template", template), ("title", title),
                    ("hero", hero), ("situation", situation))
                   if _blank(val)]
        if missing:
            return _fail(out,
                         "حقول مفقودة لأمر from-template: %s"
                         % "، ".join(missing),
                         "مرّر template وtitle وhero وsituation",
                         EXIT_DATA_ERROR)
        try:
            built = scene_plan_lib.build_scene_plan_from_template(
                cfg, template, title, hero, situation,
                moral=moral, clips=clips)
        except scene_plan_lib.CapError as exc:
            return _fail(out, str(exc),
                         "ارفع السقف بـ balance --cap N أو قلّل المقاطع",
                         EXIT_FAILURE)
        except ValueError as exc:
            code = EXIT_NOT_FOUND if _is_unknown_template(exc) \
                else EXIT_DATA_ERROR
            hint = ("القوالب المتاحة: relatives_injustice، parents، "
                    "honesty_charity") \
                if code == EXIT_NOT_FOUND \
                else "مرّر clips بين 1 و12 ولغة قالب صالحة"
            return _fail(out, str(exc), hint, code)
        value = dict(built)
        value["approved"] = bool(auto_approve)
        human_lines = scene_plan_lib.format_plan(built) \
            .rstrip("\n").split("\n")
        human_lines.append("الموافقة: %s"
                           % ("تلقائية" if auto_approve
                              else "معلّقة — بانتظار موافقتك"))
        return _done(out, value, human_lines=human_lines)
    if action == "format":
        target = plan
        if target is None and isinstance(story, dict) \
                and "scenes" in story:
            target = story
        if not isinstance(target, dict) or "scenes" not in target:
            return _fail(out, "لا توجد خطة مبنية لتنسيقها",
                         "مرّر plan قاموس خطة فيه scenes",
                         EXIT_DATA_ERROR)
        try:
            text = scene_plan_lib.format_plan(target)
        except (KeyError, TypeError, ValueError) as exc:
            return _fail(out, "خطة غير صالحة للتنسيق: %s" % exc,
                         "مرّر قاموس خطة كاملًا كما يرجعه build",
                         EXIT_DATA_ERROR)
        value = dict(target)
        value["plan_text"] = text
        human_lines = text.rstrip("\n").split("\n")
        return _done(out, value, human_lines=human_lines)
    return _fail(out, "فعل غير معروف لخطط المشاهد: %s" % (action,),
                 "الأفعال المتاحة: build، from-template، format",
                 EXIT_DATA_ERROR)
