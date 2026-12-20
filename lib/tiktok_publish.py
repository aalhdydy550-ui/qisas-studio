#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""نشر TikTok عبر مهمة متصفح — وجهة نشر ثالثة (جولة v0.1.57).

التصميم: الرفع هنا عبر مهمة متصفح لا عبر API — لأن حساب
TikTok ‏(@qisaswaebareg) مسجَّل أصلًا في متصفح السحابة،
فتُكتب حزمة رفع (metadata.json + caption.txt + steps.txt)
وينفّذ وكيل متصفح خطواتها حرفيًا. مسار API موجود في
`lib/social_publish.py` (Content Posting API: ‏init ثم رفع
المقاطع ثم فحص الحالة، و`token_path("tiktok")` لمكانه) لكنه
غير مربوط: يحتاج تطبيق مطوّر في TikTok Developers وصلاحية
video.upload وموافقة مراجعة قد تستغرق أيامًا — فليس مسار
هذه الجولة، ولا يُستدعى هنا أي رفع عبر الشبكة إطلاقًا.

صيغة الاستوديو مقدسة ولا تمسّها هذه الوحدة: راوٍ رجالي،
وكتابة أسفل الصورة فقط — هذه الوحدة بناء كابشن وحزمة نشر
فحسب، بلا أي إنتاج فيديو.

القواعد المطبقة:
- الكابشن: عنوان + نص القصة + «العبرة: X» إن وُجدت + الدعوة
  اللطيفة المعتمدة لجزء تالٍ (من `caption_check.approved_invite`)
  + سطر إفصاح Supertonic إن كان الصوت مولّدًا آليًا فقط +
  الوسوم الأربعة من تحليل ترند TikTok ‏2026-11-26.
- حد الكابشن 2200 حرفًا (حد TikTok الموثّق في social_publish).
- بعد البناء يُفحص الكابشن بـ `caption_check.check_caption`؛
  وإن وُجدت مشكلة يُرفع `TikTokPublishError` بسببها — بلا
  إصلاح صامت: الباني لا يُصدر إلا أسطرًا معتمدة أصلًا.
- التحقق من الفيديو مفوَّض كاملًا إلى
  `social_publish.validate_social_video` — بلا تكرار لمنطقه.
- الكاتب لا يمسّ الطابور ولا أي ملف خارج مجلد الحزمة.
"""
import json
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from lib import caption_check
from lib import check as check_lib
from lib import social_publish
from lib import tag_merge
from lib.supertonic_voice import DISCLOSURE_LINE

CAIRO_TZ = ZoneInfo("Africa/Cairo")
CAIRO_TZ_NAME = "Africa/Cairo"

TIKTOK_USERNAME_DEFAULT = "qisaswaebareg"
TIKTOK_PROFILE_URL = "https://www.tiktok.com/@qisaswaebareg"
TIKTOK_UPLOAD_URL = "https://www.tiktok.com/upload"
TIKTOK_HASHTAGS = ["#قصص", "#قصص_حقيقية", "#قصص_واقعية",
                   "#قصة_وعبرة"]
TIKTOK_CAPTION_LIMIT = 2200


class TikTokPublishError(Exception):
    """خطأ في نشر TikTok عبر مهمة المتصفح (رسالته عربية)."""


class ApprovalBlockedError(TikTokPublishError):
    """رفضت بوابة الموافقة نشر TikTok (جولة v0.1.63).

    .exit_code: 5 عند الرفض (deny أو رفض المستخدم تفاعليًا)،
    و3 حين يحتاج النشر إجابة بشرية والتشغيل غير تفاعلي
    (سؤال معلّق مسجَّل في runs/approval-decisions.jsonl).
    """

    def __init__(self, message, exit_code=5):
        self.exit_code = exit_code
        super().__init__(message)


# مرآة محلية لأرضية الأمان وأفعال القراءة في lib/approval.py —
# تُستخدم فقط عند تعذّر استيراد البوابة أو تعطّلها، حتى لا يتحوّل
# الفشل إلى allow (fail-closed). اختبار انحدار يطابقها بالأصل
# حتى لا تنحرف عنه بصمت.
_FALLBACK_SAFETY_FLOOR = frozenset({
    "delete_published", "spend_money", "change_keys",
    "delete_project_files",
})
_FALLBACK_READ_ACTIONS = frozenset({
    "read", "read_file", "read_own_files", "list_files", "list",
    "inspect", "check", "status",
})


def _fallback_approval_decision(action):
    """قرار عند تعذّر بوابة الموافقة، على قواعد approval.py:
    أرضية الأمان deny، والقراءة العادية allow، وما عداهما ask
    (المستوى الافتراضي في approval.py هو ask) — لا allow أبدًا
    لفعل مؤثر، وفعل فارغ/غير نصي deny."""
    if not isinstance(action, str) or not action.strip():
        return "deny"
    action = action.strip()
    if action in _FALLBACK_SAFETY_FLOOR:
        return "deny"
    if action in _FALLBACK_READ_ACTIONS:
        return "allow"
    return "ask"


def _require_approval(action, scope="*"):
    """افحص بوابة الموافقة قبل نشر TikTok — fail-closed.

    - بلا ملف إعداد (~/.qisas-studio/approval.json غائب):
      لا سماح تلقائي؛ البوابة تقرأ الافتراضي في approval.py
      (المستوى ask) فيُسأل عن النشر.
    - أرضية الأمان: deny دائمًا حتى بلا إعداد وحتى عند
      تعذّر استيراد البوابة.
    - allow ← تمضي الحزمة؛ وdeny ← ApprovalBlockedError
      خروج 5؛ وask + stdin طرفية ← سؤال تفاعلي؛ وask + بلا
      طرفية ← السؤال معلّق مسجَّل في
      runs/approval-decisions.jsonl (تسجله gate.check) +
      ApprovalBlockedError خروج 3 — بلا تعليق أبدًا.
    - أي عطل في وحدة الموافقة (استيراد/قراءة/قرار مشوّه) ←
      ask/deny على قواعد approval.py عبر
      _fallback_approval_decision — لا allow أبدًا.
    """
    try:
        from lib import approval as approval_lib
    except Exception:  # noqa: BLE001 — بوابة غائبة = fail-closed
        approval_lib = None
    if approval_lib is None:
        decision = _fallback_approval_decision(action)
    else:
        try:
            # الأرضية المحلية تُدمج دائمًا: غياب SAFETY_FLOOR أو
            # تشوّهه في الوحدة لا يتجاوز أرضية الأمان أبدًا.
            floor = _FALLBACK_SAFETY_FLOOR | frozenset(
                getattr(approval_lib, "SAFETY_FLOOR", None) or ())
            if isinstance(action, str) \
                    and action.strip() in floor:
                raise ApprovalBlockedError(
                    "أرضية الأمان: الفعل «%s» مرفوض دائمًا — لا "
                    "موافقة تسمح به" % action, exit_code=5)
            # غياب ملف الإعداد ليس سماحًا: البوابة تقرأ الافتراضي
            # (ask) فيُسأل/يُرفض حسب approval.py.
            gate = approval_lib.ApprovalGate()
            decision = gate.check(action, scope=scope)
        except ApprovalBlockedError:
            raise
        except Exception:  # noqa: BLE001 — فشل البوابة = fail-closed
            decision = _fallback_approval_decision(action)
    if decision == "allow":
        return "allow"
    if decision == "deny":
        raise ApprovalBlockedError(
            "بوابة الموافقة رفضت النشر «%s» — اضبط مستوى "
            "الموافقة أو امنح النشر صراحةً ثم أعد النشر"
            % action, exit_code=5)
    try:
        interactive = sys.stdin.isatty()
    except Exception:  # noqa: BLE001 — بلا طرفية = غير تفاعلي
        interactive = False
    if interactive:
        try:
            answer = input(
                "النشر يحتاج موافقتك — «%s» (نعم/لا): "
                % action).strip().lower()
        except EOFError:
            raise ApprovalBlockedError(
                "النشر «%s» يحتاج موافقة بشرية — أُغلق الإدخال "
                "قبل الإجابة؛ وسُجّل السؤال المعلّق في "
                "runs/approval-decisions.jsonl" % action,
                exit_code=3)
        except KeyboardInterrupt:
            raise
        if answer in ("نعم", "ن", "yes", "y"):
            return "allow"
        raise ApprovalBlockedError(
            "رفضتَ النشر «%s» — لم يُنشر شيء" % action,
            exit_code=5)
    raise ApprovalBlockedError(
        "النشر «%s» يحتاج موافقة بشرية — التشغيل غير تفاعلي "
        "(كرون/اختبار) فسُجّل السؤال المعلّق في "
        "runs/approval-decisions.jsonl؛ أجب عنه ثم أعد النشر"
        % action, exit_code=3)


# صيغة المعضلة محذوفة نهائيًا 2026-12-17 من كل المنصات
# (تيك توك أولًا ثم فيسبوك/يوتيوب بصفر إجابات مقاسة).
# الكابشن الوارد قد يحمل سطرها من إنتاج قديم، فيُحذف هنا.
_DILEMMA_LINE_RE = re.compile(
    r"اكتب\s*1\b[^؟?\n]{0,60}?(?:أو|او)\s*2\b|1\s*ولا\s*2|اكتب\s*رقمك")


def strip_dilemma_lines(text):
    """احذف صيغة المعضلة («اكتب 1 أو 2»/«1 ولا 2؟») من نص
    كابشن تيك توك: سطر يبدأ بها يُحذف كله، وسطر يحملها في
    ذيله (عنوان + «— اكتب 1 أو 2…») يُقصّ عندها ويبقى صدره،
    وبقية الأسطر كما هي."""
    kept = []
    for line in (text or "").splitlines():
        match = _DILEMMA_LINE_RE.search(line)
        if not match:
            kept.append(line)
            continue
        head = line[:match.start()].rstrip(" —-–:👇")
        if head:
            kept.append(head)
    return "\n".join(kept).strip()


def tiktok_variant_path(video):
    """مسار نسخة تيك توك المنفصلة بلا معضلة لفيديو ما:
    `<الأساس>-tiktok.mp4` (يُجرَّد لاحق `-final` إن وُجد)."""
    base = os.path.splitext(os.path.abspath(video))[0]
    if base.endswith("-final"):
        base = base[:-len("-final")]
    return base + "-tiktok.mp4"


def make_tiktok_variant(video, out_path=None, cfg=None):
    """ابنِ نسخة تيك توك بلا تراكب «1 ولا 2؟» وبلا بطاقة
    نهاية معضلة (قرار 2026-12-17).

    المصدر المفضل ملف المصدر (`<الأساس>.mp4` بجوار
    `<الأساس>-final.mp4`) فيُطبَّق عليه موسيقى فقط. إن لم
    يوجد إلا النهائي نُسخ كما هو بلا قصّ (النهائي الجديد
    بلا بطاقة أصلًا منذ حذفها 2026-12-17) مع تحذير أن
    نهائيًا قديمًا قبل الحذف قد يحمل البطاقة.
    يرجع {"output", "source", "warnings"}."""
    video_abs = os.path.abspath(video)
    out_path = os.path.abspath(out_path or tiktok_variant_path(video))
    base = os.path.splitext(video_abs)[0]
    warnings = []
    source = video_abs
    if base.endswith("-final"):
        pre = base[:-len("-final")] + os.path.splitext(video_abs)[1]
        if os.path.isfile(pre):
            source = pre
    if source != video_abs or not base.endswith("-final"):
        from lib import format_decisions as _fmt
        fmt_cfg = {}
        if isinstance(cfg, dict) and isinstance(cfg.get("format"), dict):
            fmt_cfg = dict(cfg["format"])
        fmt_cfg["end_card"] = False
        result = _fmt.apply_format_decisions(
            source, out_path, question="", cfg={"format": fmt_cfg})
        warnings.extend(result.get("warnings") or [])
        if result.get("output") != out_path:
            import shutil
            shutil.copyfile(result.get("output") or source, out_path)
        return {"output": out_path, "source": source,
                "warnings": warnings}
    # نهائي فقط: نسخ كما هو بلا قصّ — قصّ آخر ثانيتين كان
    # لبطاقة نهاية محذوفة الآن وسيأكل ذيل القصة.
    import shutil as _sh
    _sh.copyfile(video_abs, out_path)
    warnings.append(
        "بُنيت النسخة من النهائي وحده بلا قصّ — إن كان "
        "نهائيًا قديمًا قبل حذف البطاقة 2026-12-17 فقد "
        "يحملها؛ أعد بناءه من المصدر عند الشك")
    return {"output": out_path, "source": source,
            "warnings": warnings}


def resolve_tiktok_video(video, bundle_dir=None):
    """اختر ملف الرفع لتيك توك: النسخة المنفصلة بلا معضلة
    إن وُجدت، وإلا ابنِها داخل مجلد الحزمة من ملف ما قبل
    بطاقة النهاية إن وُجد، وإلا الملف كما هو مع تحذير.
    يرجع (المسار, قاموس وصف النسخة)."""
    video_abs = os.path.abspath(video)
    variant = tiktok_variant_path(video_abs)
    if os.path.isfile(variant):
        return variant, {"variant": variant, "source": video_abs,
                         "dilemma_free": True, "warnings": []}
    base = os.path.splitext(video_abs)[0]
    if base.endswith("-final"):
        pre = base[:-len("-final")] + os.path.splitext(video_abs)[1]
        if os.path.isfile(pre) and bundle_dir:
            out = os.path.join(os.path.abspath(bundle_dir),
                               "video-tiktok.mp4")
            os.makedirs(os.path.abspath(bundle_dir), exist_ok=True)
            built = make_tiktok_variant(video_abs, out_path=out)
            return out, {"variant": out, "source": built["source"],
                         "dilemma_free": True,
                         "warnings": built["warnings"]}
        return video_abs, {
            "variant": None, "source": video_abs,
            "dilemma_free": False,
            "warnings": ["لا نسخة تيك توك بلا معضلة ولا ملف "
                         "ما قبل بطاقة النهاية — رُفع النهائي "
                         "كما هو؛ ابنِ النسخة قبل النشر"]}
    return video_abs, {"variant": None, "source": video_abs,
                       "dilemma_free": True, "warnings": []}


def build_tiktok_caption(title, caption, moral="",
                         extra_hashtags=None,
                         next_part=False,
                         next_part_time="بكرة 8:30 مساءً",
                         ai_voice=False):
    """ابنِ كابشن TikTok: عنوان + نص + عبرة + دعوة لطيفة +
    إفصاح (لصوت Supertonic فقط) + الوسوم الأربعة.

    أسطر صيغة المعضلة تُحذف من العنوان والنص والعبرة قبل
    البناء (حذف نهائي 2026-12-17 لكل المنصات).
    يرفع TikTokPublishError إن كان النص فارغًا أو أطول من
    2200 حرفًا، أو إن وجد `caption_check.check_caption` أي
    مشكلة في الناتج (بلا إصلاح صامت).
    """
    title = strip_dilemma_lines(title)
    caption = strip_dilemma_lines(caption)
    moral = strip_dilemma_lines(moral)
    if not title and not caption:
        raise TikTokPublishError(
            "كابشن TikTok فارغ — اكتب عنوانًا أو نص قصة قبل النشر")
    lines = []
    if title:
        lines.append(title)
    if caption:
        lines.append(caption)
    if (moral or "").strip():
        lines.append("العبرة: %s" % moral.strip())
    if next_part:
        lines.append(caption_check.approved_invite(next_part_time))
    if ai_voice:
        lines.append(DISCLOSURE_LINE)
    # وسوم ثابتة أولًا والمولّدة تملأ الباقي بسقف تيك توك
    # (جولة التكييف الشامل — نمط Y2A-Auto عبر lib.tag_merge).
    _tags = tag_merge.merge_tags(
        [t.lstrip("#") for t in TIKTOK_HASHTAGS],
        list(extra_hashtags or []), "tiktok")
    lines.append(" ".join("#" + t for t in _tags))
    text = "\n".join(lines)
    if len(text) > TIKTOK_CAPTION_LIMIT:
        raise TikTokPublishError(
            "كابشن TikTok أطول من حد المنصة (2200 حرفًا): %d حرفًا — "
            "قصّره %d حرفًا"
            % (len(text), len(text) - TIKTOK_CAPTION_LIMIT))
    checked = caption_check.check_caption(text, next_part_time)
    if not checked["ok"]:
        reasons = "; ".join(
            "%s (%s)" % (issue["reason"], issue["sentence"])
            for issue in checked["issues"])
        raise TikTokPublishError(
            "كابشن TikTok يحوي جملة غير معتمدة — أعد كتابته: %s"
            % reasons)
    return text


def validate_tiktok_video(video, probe_info=None, duration=None):
    """تحقق من الفيديو قبل أي نشر — مفوَّض كاملًا إلى
    `social_publish.validate_social_video` (منصة tiktok).
    يرجع معلومات الفيديو المفحوصة. يرفع TikTokPublishError
    برسالة عربية عند أي نقص (ملف مفقود/فارغ، صيغة غير mp4،
    مدة أو أبعاد أو صوت غير صالحة).

    إن لم يُمرَّر probe_info يُحاوَل قراءته هنا عبر
    `check.probe` (ffprobe) — فإن تعذّر (ملف وهمي في اختبار،
    أو ffprobe غائب) يُترك None ويُفحص الفيديو عند الرفع،
    كما في عقد `validate_social_video` نفسه — بلا فشل صامت
    في بناء الحزمة.
    """
    if probe_info is None:
        try:
            probe_info = check_lib.probe(video)
        except check_lib.CheckError:
            probe_info = None
    try:
        return social_publish.validate_social_video(
            video, "tiktok", duration=duration, probe_info=probe_info)
    except social_publish.SocialPublishError as e:
        raise TikTokPublishError(str(e))


def _browser_task_steps(video_abs):
    """نص مهمة المتصفح الكامل بالعربية لرفع فيديو على TikTok."""
    return (
        "رفع فيديو على TikTok عبر المتصفح (حساب @%s):\n"
        "1) افتح %s مسجَّلًا باسم @%s (الحساب: %s).\n"
        "2) ارفع الملف من المسار:\n"
        "   %s\n"
        "3) الصق الكابشن من ملف caption.txt في مجلد الحزمة حرفيًا "
        "كما هو — بلا إضافة ولا حذف ولا تعديل.\n"
        "4) الرؤية: عامة (Public).\n"
        "5) انشر الفيديو.\n"
        "6) تحقق: افتح رابط الفيديو المنشور وتأكد أنه يعمل ويُشغَّل.\n"
        "قواعد فشل (لا تُتجاوز):\n"
        "- الملف المرفوع نسخة تيك توك المنفصلة بلا تراكب "
        "«1 ولا 2؟» وبلا بطاقة نهاية معضلة.\n"
        "- لا تتابع أحدًا ولا تعلّق على أي فيديو أثناء المهمة، "
        "ولا تنشر أول تعليق بصيغة المعضلة («اكتب 1 أو 2»/"
        "«1 ولا 2؟») — محذوفة نهائيًا من كل المنصات "
        "2026-12-17.\n"
        "- إن نُشر الفيديو فلا تعيد الرفع — الرفع المكرر مرفوض.\n"
        "- إن طلب TikTok تسجيل دخول فأبلغ عن ذلك ولا تسجّل بحساب آخر.\n"
        % (TIKTOK_USERNAME_DEFAULT, TIKTOK_UPLOAD_URL,
           TIKTOK_USERNAME_DEFAULT, TIKTOK_PROFILE_URL, video_abs))


def write_tiktok_bundle(bundle_dir, video, title, caption, moral="",
                        next_part=False,
                        next_part_time="بكرة 8:30 مساءً",
                        ai_voice=False, probe_info=None, duration=None):
    """اكتب حزمة رفع TikTok عبر مهمة متصفح: metadata.json +
    caption.txt + steps.txt.

    لا ينسخ الفيديو (موجود أصلًا في مساره) ولا يمسّ الطابور
    ولا أي ملف خارج مجلد الحزمة. يرجع قاموسًا فيه
    {"bundle_dir", "caption", "metadata_path", "steps_path",
    "video_info"}.
    بوابة الموافقة أولًا (جولة v0.1.63): الحزمة هي خطوة
    النشر الخارجي في هذا المسار (مهمة متصفح) — فبلا ملف
    إعداد موافقة يُسأل (ask الافتراضي)؛ وdeny يرفع
    ApprovalBlockedError خروج 5 قبل كتابة أي ملف؛ وask غير
    التفاعلي يرفع خروج 3 (سؤال معلّق مسجَّل).
    """
    _require_approval("publish_tiktok")
    text = build_tiktok_caption(title, caption, moral=moral,
                                next_part=next_part,
                                next_part_time=next_part_time,
                                ai_voice=ai_voice)
    # نسخة تيك توك المنفصلة بلا معضلة تُفضَّل دائمًا على
    # النهائي (قرار 2026-12-17) وتُبنى داخل الحزمة إن أمكن.
    upload_video, variant_info = resolve_tiktok_video(
        video, bundle_dir=bundle_dir)
    info = validate_tiktok_video(upload_video, probe_info=probe_info,
                                 duration=duration)
    video_abs = info["video"]
    bundle_dir = os.path.abspath(bundle_dir)
    os.makedirs(bundle_dir, exist_ok=True)
    metadata_path = os.path.join(bundle_dir, "metadata.json")
    steps_path = os.path.join(bundle_dir, "steps.txt")
    caption_path = os.path.join(bundle_dir, "caption.txt")
    metadata = {
        "platform": "tiktok",
        "account": TIKTOK_USERNAME_DEFAULT,
        "profile_url": TIKTOK_PROFILE_URL,
        "upload_url": TIKTOK_UPLOAD_URL,
        "video": video_abs,
        "caption": text,
        "hashtags": list(TIKTOK_HASHTAGS),
        "privacy": "public",
        "created_at": datetime.now(CAIRO_TZ).isoformat(),
        "video_info": info,
        "tiktok_variant": variant_info,
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2, allow_nan=False)
    with open(caption_path, "w", encoding="utf-8") as f:
        f.write(text)
    with open(steps_path, "w", encoding="utf-8") as f:
        f.write(_browser_task_steps(video_abs))
    return {"bundle_dir": bundle_dir, "caption": text,
            "metadata_path": metadata_path, "steps_path": steps_path,
            "video_info": info, "tiktok_variant": variant_info}


def browser_task_brief(bundle_dir):
    """نص مهمة المتصفح لحزمة مكتوبة: يقرأ metadata.json
    للتأكد (منصة tiktok وحساب صحيحان) ثم يرجع محتوى steps.txt.
    يرفع TikTokPublishError إن غابت الحزمة أو كانت غير صالحة."""
    bundle_dir = os.path.abspath(bundle_dir)
    metadata_path = os.path.join(bundle_dir, "metadata.json")
    steps_path = os.path.join(bundle_dir, "steps.txt")
    if not os.path.isfile(metadata_path):
        raise TikTokPublishError(
            "حزمة TikTok غير موجودة — لا يوجد metadata.json في %s"
            % bundle_dir)
    if not os.path.isfile(steps_path):
        raise TikTokPublishError(
            "حزمة TikTok ناقصة — لا يوجد steps.txt في %s" % bundle_dir)
    try:
        with open(metadata_path, encoding="utf-8") as f:
            metadata = json.load(f)
    except (ValueError, OSError) as e:
        raise TikTokPublishError(
            "metadata.json في حزمة TikTok تالف: %s" % e)
    if (metadata or {}).get("platform") != "tiktok":
        raise TikTokPublishError(
            "الحزمة في %s ليست حزمة TikTok (platform=%s)"
            % (bundle_dir, (metadata or {}).get("platform")))
    if (metadata or {}).get("account") != TIKTOK_USERNAME_DEFAULT:
        raise TikTokPublishError(
            "الحزمة في %s لحساب غير متوقع (%s) — المطلوب @%s"
            % (bundle_dir, (metadata or {}).get("account"),
               TIKTOK_USERNAME_DEFAULT))
    with open(steps_path, encoding="utf-8") as f:
        return f.read()


def tiktok_status(cfg=None, studio_dir=None):
    """حالة إعداد TikTok — بلا أي شبكة.

    configured صحيحة فقط إن كان في cfg مفتاح
    publish.tiktok_username غير فارغ. api_linked = وجود ملف
    tiktok-token.json (مسار API موجود لكنه غير مربوط عبر
    تطبيق مطوّر — انظر docstring الملف). يرجع
    {"configured", "username", "profile_url",
    "upload_method": "browser-task", "api_linked", "detail"}
    وdetail سطر عربي واحد.
    """
    publish_cfg = ((cfg or {}).get("publish") or {})
    username = (publish_cfg.get("tiktok_username") or "").strip()
    configured = bool(username)
    if not configured:
        username = TIKTOK_USERNAME_DEFAULT
    token_path = social_publish.token_path("tiktok",
                                           studio_dir=studio_dir)
    api_linked = os.path.isfile(token_path)
    if configured:
        detail = ("تيك توك مضبوط — الحساب @%s — الرفع عبر مهمة "
                  "متصفح" % username)
    else:
        detail = ("تيك توك غير مضبوط — اضبط publish.tiktok_username "
                  "في config.yaml (الحساب @%s)"
                  % TIKTOK_USERNAME_DEFAULT)
    if api_linked:
        detail += " — ملف توكن API موجود (المسار غير مربوط بعد)"
    return {"configured": configured,
            "username": username,
            "profile_url": TIKTOK_PROFILE_URL,
            "upload_method": "browser-task",
            "api_linked": api_linked,
            "detail": detail}
