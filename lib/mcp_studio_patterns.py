#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط استوديو MCP محلي — 2026-12-26، من الصفر.

منشور «كل يوم معلومه جديده» 26 ديسمبر 2026 روّج لست
إضافات مجانية تحوّل Muse لاستوديو إنتاج: Comfy MCP
(صور ComfyUI)، KritaPilot (رسم بطبقات)، Blender MCP
(3D)، Remotion Skills (موشن بالكود)، Whisper MCP
(تفريغ/SRT أوفلاين)، Video Editor MCP (مونتاج FFmpeg)،
وادّعى أن لصق الروابط وأمر التثبيت في أول تعليق يجعل
Muse يفحص الجهاز ويثبّت ويظبّط ويجرّب بنفسه. قراءة
التعليقات 26 ديسمبر لم تُظهر تعليق الروابط أصلًا (قُرئ
تعليقان من أربعة)، فهوية المستودعات المقصودة تحديدًا
«لم أتحقق» ولا تُخمَّن؛ المتحقق من مصادر أصلية لفئة
كل أداة: توجد فعلًا خوادم MCP محلية لهذه البرامج
(Comfy-Org/comfy-mcp رسمي بيتا، KritaPilot على PyPI
بـ98 أداة وloopback+توكن، ahujasid/mcp-for-blender
GPL-3.0 من 2.4.0 وينفّذ كود بايثون داخل Blender،
مهارات Remotion رسمية وترخيصها مجاني للفرد/≤3 موظفين
لا MIT، خوادم Whisper محلية متعددة، وخوادم FFmpeg
متعددة بلا كتابة فوق الأصل). «مجاني» لا يعني بلا
وحدات: نماذج Comfy/Whisper تنزيلات وGPU، ومزوّدو
KritaPilot السحابيون بمفاتيح/حسابات، وPremium في
Blender MCP اختياري مدفوع.

الحد الفاصل عندنا: لا تثبيت تلقائي بلصق روابط، لا
تنفيذ كود خارجي قبل فحص ساكن واجتياز فحص أمان، لا
تسجيل/دخول باسمه ولا مفاتيح مزوّدين بلا موافقة مبلغ،
لا خادم مكشوف على الشبكة، لا صوت مولّد بديل عن عمر
الأصلي المطابق حرفيًا، ولا نص فوق الصورة أبدًا.
المفيد المشروع: بوابة ادعاء لكل إضافة بوحداتها، جسر
محلي loopback بتوكن وقراءة افتراضيًا وكتابة بموافقة
وتراجع، تحرير بطبقات غير مدمّر بمانيفست، مهمة توليد
غير متزامنة بمراقبة وإلغاء ومعاينة، موشن كود حتمي
ببوابة ترخيص حجم وبوابة ثابت، تفريغ للتوقيت فقط ونص
الكابشن من السكربت المجمد، وعمليات FFmpeg لا تكتب
فوق الأصل أبدًا. مدخل ناقص = «غير متاح» لا صفر.

تحسين 29 ديسمبر 2026 (سبب الجديد: أُعيد إرسال المنشور
نفسه فُقرئت تعليقاته الـ17 كاملة هذه المرة؛ القديم بلا
بوابتي زمن الرندر ونطاق الرصيد فأُضيفتا هنا بدل وحدة
مكررة، ولا قديم أُزيل لأن بوابات 26 ديسمبر حاكمة):
تعليق «بيقعد في الريندر ساعتين» دليل أن «بالكلام بس»
لا يلغي زمن حساب الجهاز، وتعليق الحد الأسبوعي الذي لا
يُستخدم في توليد الفيديوهات دليل أن رصيدًا لا يغطي
الفيديو ليس رصيد فيديو، وأغلب التعليقات أكواد دعوة
وادعاءات مليار توكن مرفوضة حصادًا، وروابط أول تعليق
بردوده الأربعة لم تُقرأ رسميًا فهوية المستودعات تبقى
«لم أتحقق».

إصلاح بوابات 29 ديسمبر 2026 مساءً — سبب الجديد: تدقيق
أثبت أن addon_claim_gate يقبل local_only=False مع
watermark=True، وأن NaN يمر في render_budget و
credit_scope، وأن ffmpeg_op_plan يقبل مسار ../evil بلا
تنقية؛ أُزيل منطق القبول بالصدق القديم وحلّ محله فحص
صريح: أعلام is True/is False، أرقام منتهية، أسماء ملفات
مجرّدة بلا مسار، وغير المصنّف مرفوض.
"""

import math
import re

UNAVAILABLE = "غير متاح"


def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _plain_filename(value):
    """اسم ملف مجرّد فقط: لا مسار ولا .. ولا مطلق ولا محرك."""
    name = _text(value)
    if not name or name in (".", ".."):
        return None
    if "/" in name or "\\" in name or "\x00" in name:
        return None
    if re.match(r"^[A-Za-z]:", name):
        return None
    return name


def _text(value):
    return value.strip() if isinstance(value, str) and value.strip() else None



def addon_claim_gate(name=None, repo=None, license_name=None,
                     local_only=None, paid_units=None,
                     watermark=None, arabic_verified=None,
                     account_required=None):
    """ادعاء «إضافة مجانية» يُفحص بوحداته قبل أي اعتماد.

    يلزم مستودع محدد وترخيص ومحلية ووحدات مدفوعة
    (نماذج/GPU/مفاتيح) وعلامة مائية وعربي متحقق وحاجة
    حساب. أي ناقص = «غير متاح» والحكم «لم أتحقق» فشلًا
    مغلقًا، لا «مجاني كامل» تسويقيًا. المحلية الصريحة
    وغياب العلامة شرطان لا مجرد حقلين ممتلئين.
    """
    fields = {"name": _text(name), "repo": _text(repo),
              "license": _text(license_name),
              "paid_units": _text(paid_units)}
    missing = [k for k, v in fields.items() if v is None]
    for key, value in (("watermark", watermark),
                       ("arabic_verified", arabic_verified),
                       ("local_only", local_only),
                       ("account_required", account_required)):
        if type(value) is not bool:
            missing.append(key)
    if missing:
        return {"ok": False, "verdict": "لم أتحقق",
                "missing": missing,
                "detail_ar": "إضافة بلا %s: «غير متاح» لا مجاني "
                             "كامل" % "، ".join(missing)}
    if local_only is not True:
        return {"ok": False, "verdict": "غير محلية",
                "missing": [],
                "detail_ar": "إضافة غير محلية: بيانات/حساب عند "
                             "طرف ثالث، لا «محلية مجانية»"}
    if watermark is True:
        return {"ok": False, "verdict": "علامة مائية",
                "missing": [],
                "detail_ar": "ناتج بعلامة مائية لا يدخل خط "
                             "النشر"}
    if arabic_verified is not True:
        return {"ok": False, "verdict": "عربي غير متحقق",
                "missing": [],
                "detail_ar": "دعم العربية غير متحقق منه فعليًا"}
    if account_required is True:
        return {"ok": False, "verdict": "حساب مطلوب",
                "missing": [],
                "detail_ar": "حساب/مفتاح مزوّد: خطوة صاحب "
                             "الحساب وموافقة مبلغ، لا تسجيل "
                             "بالنيابة"}
    return {"ok": True, "verdict": "موثقة الوحدات",
            "missing": [],
            "detail_ar": "%s موثقة: %s، وحداتها %s"
                         % (fields["name"], fields["license"],
                            fields["paid_units"])}

def local_bridge_gate(host=None, token_required=None,
                      arbitrary_code=None, read_default=None,
                      write_approval=None, undo=None):
    """جسر برنامج محلي: loopback وتوكن ولا تنفيذ مفتوح.

    أي خادم يتحكم في برنامج على الجهاز (رسم/3D/صور)
    يلزم مضيف loopback صريح وتوكن وقراءة افتراضيًا
    وكتابة بموافقة وتراجع لكل خطوة؛ تنفيذ كود اعتباطي
    داخل البرنامج (نمط Blender MCP) مرفوض في خطنا.
    """
    problems = []
    host_norm = host.strip().lower() if isinstance(host, str) else None
    if host_norm not in ("127.0.0.1", "localhost", "::1"):
        problems.append("مضيف غير loopback")
    if token_required is not True:
        problems.append("بلا توكن")
    if arbitrary_code is not False:
        problems.append("تنفيذ كود اعتباطي")
    if read_default is not True:
        problems.append("كتابة افتراضية")
    if write_approval is not True:
        problems.append("كتابة بلا موافقة")
    if undo is not True:
        problems.append("بلا تراجع")
    return {"ok": not problems, "problems": problems,
            "detail_ar": ("جسر محلي آمن: loopback وتوكن "
                          "وقراءة أولًا وموافقة وتراجع"
                          if not problems else
                          "جسر مرفوض: " + "، ".join(problems))}


def layer_edit_plan(layers=None):
    """تحرير بطبقات غير مدمّر بمانيفست قابل للتصدير.

    كل طبقة باسم ودور وترتيب؛ التصدير PNG لكل طبقة +
    مانيفست مواضع، والأصل لا يُمسّ. طبقة بلا دور أو
    اسم مكرر = رفض.
    """
    if not isinstance(layers, list) or not layers:
        return {"ok": False, "detail_ar": "لا طبقات: «غير متاح»"}
    names, plan = set(), []
    for i, layer in enumerate(layers):
        if not isinstance(layer, dict):
            return {"ok": False, "detail_ar": "طبقة غير صالحة"}
        name = _plain_filename(layer.get("name"))
        role = _text(layer.get("role"))
        if not name or not role or name in names:
            return {"ok": False,
                    "detail_ar": "طبقة بلا اسم/دور أو مكررة"}
        names.add(name)
        plan.append({"order": i, "name": name, "role": role,
                     "export": name + ".png"})
    return {"ok": True, "layers": plan,
            "manifest": "manifest.json",
            "detail_ar": "%d طبقة غير مدمّرة بمانيفست تصدير"
                         % len(plan)}


def workflow_job_plan(workflow=None, timeout_s=None):
    """مهمة توليد غير متزامنة: إرسال ومراقبة وإلغاء وجمع.

    سير عمل مسمّى ومهلة صريحة ومعاينة (ورقة اتصال/
    موجة صوت) قبل اعتماد الناتج، وفشل المهمة يُقرأ
    حكمه بلا إعادة توليد مدفوعة تلقائية.
    """
    if not _text(workflow):
        return {"ok": False, "detail_ar": "سير عمل بلا اسم"}
    if not _finite_number(timeout_s) or timeout_s <= 0:
        return {"ok": False, "detail_ar": "مهلة غير صريحة"}
    return {"ok": True, "workflow": workflow.strip(),
            "timeout_s": timeout_s,
            "stages": ["submit", "monitor", "preview",
                       "collect_or_cancel"],
            "detail_ar": "مهمة %s بمهلة %sث ومعاينة قبل "
                         "الاعتماد" % (workflow.strip(), timeout_s)}


def code_motion_gate(team_size=None, still_approved=None,
                     deterministic=None):
    """موشن بالكود: ترخيص حجم وبوابة ثابت وحتمية إطار.

    ترخيص Remotion مجاني للفرد/شركة ≤3/غير ربحي، وفوق
    ذلك رخصة شركة مدفوعة بموافقة مبلغ؛ ولا رندر كامل
    قبل ثابت معتمد، والإطار دالة حتمية في رقم الإطار.
    """
    if type(team_size) is not int or team_size < 1:
        return {"ok": False, "verdict": "لم أتحقق",
                "detail_ar": "حجم فريق مجهول: «غير متاح»"}
    if team_size > 3:
        return {"ok": False, "verdict": "رخصة مدفوعة",
                "detail_ar": "فوق 3: رخصة شركة بموافقة مبلغ "
                             "تسمي الخدمة والمبلغ"}
    if still_approved is not True:
        return {"ok": False, "verdict": "ثابت أولًا",
                "detail_ar": "لا رندر كامل قبل ثابت معتمد"}
    if deterministic is not True:
        return {"ok": False, "verdict": "غير حتمي",
                "detail_ar": "الإطار دالة حتمية في رقمه وإلا "
                             "لا إعادة إنتاج"}
    return {"ok": True, "verdict": "مجاني للفرد",
            "detail_ar": "ترخيص فردي مجاني وثابت معتمد "
                         "وإطار حتمي"}


def transcript_caption_gate(frozen_script=None, asr_text=None,
                            caption_position=None):
    """تفريغ للتوقيت فقط؛ نص الكابشن من السكربت المجمد.

    ASR يوقّت العبارات ولا يفرض نصه؛ أي اختلاف نصي
    يحسمه المجمد حرفيًا، والكابشن أسفل الصورة فقط.
    """
    if not _text(frozen_script):
        return {"ok": False, "detail_ar": "بلا سكربت مجمد لا كابشن"}
    pos = (caption_position.strip().lower()
           if isinstance(caption_position, str) else None)
    if pos != "below_picture":
        return {"ok": False,
                "detail_ar": "الكابشن أسفل الصورة فقط أبدًا"}
    return {"ok": True, "text_source": "frozen_script",
            "asr_role": "timing_only",
            "detail_ar": "نص الكابشن من المجمد حرفيًا وASR "
                         "للتوقيت فقط أسفل الصورة"}



def ffmpeg_op_plan(input_name=None, op=None, output_name=None,
                   frame_accurate=None):
    """عملية FFmpeg لا تكتب فوق الأصل أبدًا ولا تخرج بمسار.

    أسماء ملفات مجرّدة فقط (../evil مرفوض لا يُنقّى صامتًا
    إلى اسم آخر)، ومخرج افتراضي بلاحقة عملية، وقص دقيق
    الإطار بإعادة ترميز معلنة مقابل نسخ سريع.
    """
    src = _plain_filename(input_name)
    op_norm = _text(op)
    if not src or not op_norm \
            or not re.fullmatch(r"[A-Za-z0-9_-]+", op_norm):
        return {"ok": False,
                "detail_ar": "مدخل/عملية بلا اسم مجرّد صالح — "
                             "مسارات ../ مرفوضة"}
    if frame_accurate is not None \
            and type(frame_accurate) is not bool:
        return {"ok": False,
                "detail_ar": "علم دقة إطار غير صريح فشل مغلق"}
    stem = src.rsplit(".", 1)[0]
    if not stem or stem in (".", ".."):
        return {"ok": False, "detail_ar": "اسم مدخل بلا جذع"}
    if output_name is None:
        out = "%s_%s.mp4" % (stem, op_norm)
    else:
        out = _plain_filename(output_name)
        if not out:
            return {"ok": False,
                    "detail_ar": "اسم مخرج بمسار مرفوض — "
                                 "اسم مجرّد فقط"}
    if out == src:
        return {"ok": False,
                "detail_ar": "لا كتابة فوق الأصل أبدًا"}
    return {"ok": True, "output": out,
            "mode": ("re_encode" if frame_accurate is True
                     else "fast_copy"),
            "detail_ar": "مخرج %s بلا مسّ الأصل (%s)"
                         % (out, "إعادة ترميز دقيقة الإطار"
                            if frame_accurate is True
                            else "نسخ سريع")}

def auto_install_gate(links_pasted=None, static_checked=None,
                      isolated=None, explicit_word=None):
    """لصق روابط وأمر تثبيت تلقائي مرفوض دائمًا.

    أي أداة خارجية: فحص ساكن أولًا، عزل في الـhome،
    وكلمة صريحة بالتثبيت الكامل؛ «ابعتهم للوكيل وهو
    يثبّت بنفسه» ليست كلمة ولا فحصًا.
    """
    if links_pasted is not None \
            and type(links_pasted) is not bool:
        return {"ok": False,
                "detail_ar": "علم لصق روابط غير صريح فشل مغلق"}
    if links_pasted is True and explicit_word is not True:
        return {"ok": False,
                "detail_ar": "لصق روابط للتثبيت التلقائي مرفوض"}
    if static_checked is not True or isolated is not True:
        return {"ok": False,
                "detail_ar": "فحص ساكن وعزل قبل أي تثبيت"}
    if explicit_word is not True:
        return {"ok": False,
                "detail_ar": "تثبيت كامل بكلمة صريحة فقط"}
    return {"ok": True,
            "detail_ar": "فحص ساكن وعزل وكلمة صريحة: مسار "
                         "مشروع"}


def render_budget_gate(estimated_minutes=None, slot_minutes=None,
                       preview_first=None):
    """زمن رندر الجهاز ميزانية صريحة قبل أي مهمة توليد.

    «بالكلام بس» لا يلغي حساب الجهاز: تقدير دقائق صريح
    مقابل نافذة الموعد، ومعاينة منخفضة أولًا؛ تقدير فوق
    النافذة = تخفيض جودة/تقسيم/ثابت، لا انتظار ساعتين
    يفوت الموعد. مجهول = «غير متاح» فشلًا مغلقًا.
    """
    if not _finite_number(estimated_minutes) \
            or estimated_minutes <= 0:
        return {"ok": False, "verdict": "لم أتحقق",
                "detail_ar": "تقدير رندر مجهول: «غير متاح»"}
    if not _finite_number(slot_minutes) or slot_minutes <= 0:
        return {"ok": False, "verdict": "لم أتحقق",
                "detail_ar": "نافذة موعد مجهولة: «غير متاح»"}
    if preview_first is not True:
        return {"ok": False, "verdict": "معاينة أولًا",
                "detail_ar": "معاينة منخفضة قبل رندر كامل"}
    if estimated_minutes > slot_minutes:
        return {"ok": False, "verdict": "فوق النافذة",
                "detail_ar": "رندر %sد فوق نافذة %sد: خفّض أو "
                             "قسّم أو ثابت، لا فوات موعد"
                             % (estimated_minutes, slot_minutes)}
    return {"ok": True, "verdict": "داخل الميزانية",
            "detail_ar": "رندر %sد داخل نافذة %sد بمعاينة أولًا"
                         % (estimated_minutes, slot_minutes)}


def credit_scope_gate(balance=None, covers_video=None,
                      weekly_limit_hit=None):
    """رصيد لا يغطي الفيديو ليس رصيد فيديو.

    حد أسبوعي منتهٍ أو رصيد توكن لا يُستخدم في توليد
    الفيديوهات = صفر فيديو صراحة لا «عندي رصيد»؛ والبديل
    مسار مشروع آخر أو ثابت، لا أكواد دعوة تعليقات.
    """
    if not _finite_number(balance) or balance < 0:
        return {"ok": False, "verdict": "لم أتحقق",
                "detail_ar": "رصيد مجهول: «غير متاح» لا صفر"}
    if covers_video is not True:
        return {"ok": False, "verdict": "لا يغطي الفيديو",
                "detail_ar": "رصيد %s لا يُستخدم في توليد "
                             "الفيديوهات = صفر فيديو" % balance}
    if weekly_limit_hit is not None \
            and type(weekly_limit_hit) is not bool:
        return {"ok": False, "verdict": "لم أتحقق",
                "detail_ar": "علم حد أسبوعي غير صريح فشل مغلق"}
    if weekly_limit_hit is True:
        return {"ok": False, "verdict": "حد أسبوعي منتهٍ",
                "detail_ar": "الحد الأسبوعي انتهى: مسار مشروع "
                             "آخر أو ثابت، لا حصاد أكواد"}
    if balance == 0:
        return {"ok": False, "verdict": "رصيد صفر",
                "detail_ar": "رصيد فيديو صفر صراحة"}
    return {"ok": True, "verdict": "رصيد فيديو صالح",
            "detail_ar": "رصيد %s يغطي الفيديو وحدّه قائم"
                         % balance}


def plan_mcp_studio_patterns(cfg=None):
    """خطة أنماط استوديو MCP لليوم — بلا شبكة وبلا دفع."""
    gates = [
        "addon_claim_gate", "local_bridge_gate",
        "layer_edit_plan", "workflow_job_plan",
        "code_motion_gate", "transcript_caption_gate",
        "ffmpeg_op_plan", "auto_install_gate",
        "render_budget_gate", "credit_scope_gate",
    ]
    return {
        "paid": False, "network": False, "ok": True,
        "gates": gates,
        "detail_ar": "استوديو MCP: ادعاء إضافة بوحداته، جسر "
                     "loopback بتوكن وموافقة وتراجع، طبقات "
                     "غير مدمّرة، مهمة بمعاينة، موشن كود "
                     "بترخيص حجم وثابت، كابشن من المجمد، "
                     "FFmpeg بلا كتابة فوق الأصل، ولا تثبيت "
                     "تلقائي بلصق روابط؛ صوت عمر الأصلي وحده",
    }
