#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""الأمر اليومي الواحد — `studio.py daily`.

دورة اليوم كاملة في أمر واحد: إنتاج فيديو اليوم من القصة
التالية في الطابور + فحص `check` عليه + مصغرة + نشر
المنصتين + تجهيز نص أول تعليق (العبرة + سؤال مفتوح خاص
بالقصة دائمًا + موعد الجزء التالي — بلا صيغة «اكتب 1 أو 2»
المحذوفة نهائيًا 2026-12-17 من كل المنصات بصفر إجابات
مقاسة؛ بديلها سؤال مفتوح يُحترم صريحًا صالحًا أو يُولَّد من
عنوان/عبرة/ملاحظة القصة، lib.schedule_watch).

- الافتراضي `--dry-run`: يطبع الخطة والحمولات بلا ريندر
  وبلا نشر وبلا كتابة أي ملف.
- النشر الحقيقي فقط مع `--execute` صريح.
- مسار الصباح Veo Lite مع فحص رصيد ≥50 كريدت (سقف اليوم
  المعتمد 2026-12-13، وبديل مجاني Wan/LTX/OpenMontage عند
  النقص)؛ ومسار المساء OpenMontage دائمًا.
- قرارات صيغة 2026-12-13 («كلها»): موسيقى مولّدة محليًا
  بمستوى منخفض على المدة كلها، وبوابة موافقة مبلغ قبل أي توليد
  (بطاقة نهاية المعضلة حُذفت نهائيًا 2026-12-17 — ذيل القصة
  كامل بلا بطاقة فارغة مكانها)،
  مدفوع (lib.format_decisions) — Veo Lite داخل سقف 50/يوم
  معتمد قائمًا، وما تجاوزه يُحجب بلا تأكيد مبلغ صريح.
- إنتاج Veo نفسه يتم في Google Flow يدويًا (خارج studio) —
  فإن كان مسار الصباح Veo وبلا فيديو جاهز (`--video`)، يطبع
  الأمر خطة الإنتاج في Flow ويتوقف بلا ادعاء إنتاج.
- بطاقات الاقتباس لا تُلحق بأي فيديو أبدًا (القاعدة الدائمة).
- نص أول تعليق يُجهَّز ويُطبع ويُحفظ فقط — نشره يحتاج
  المتصفح (بطاقة موافقة)، فالأمر لا يدّعي نشره.
- هوك وكابشن اليوم عبر ``studio-ai`` (2026-12-14): مهمتا
  ``hook`` و``caption`` بسياق القناة وكاش ردود وحد جودة
  (``min_score`` — إعادة إصلاح عند نفس المزود داخل
  ``studio_ai.ask``). كل قطعة مستقلة بfallback آمن: فشل
  النموذج/الحصة/الرفض أو درجة دون الحد ← الهوك يرجع لعنوان
  القصة والكابشن للعبرة اليدوية، والخطة تمضي بلا كسر وبلا
  ادعاء توليد. عند خطأ حصة (429/ميزانية) لا تُرسَل القطعة
  الثانية أصلًا (قاعدة 429 الملزمة). التفعيل: ``use_ai``
  صريح، أو ``cfg["daily_ai"]["enabled"]`` (افتراضي
  ``studio.DEFAULTS`` مفعَّل فيصل خط الإنتاج اليومي؛
  إعداد يدوي بلا القسم = مطفأ فلا شبكة في الاختبارات).
  الوضع التجريبي في CLI لا ينفق افتراضيًا — ``--ai``
  للمعاينة الحية و``--no-ai`` للإيقاف الصريح.
- بوابات الخصوصية (JellyKit 2026-12-23، موصولة
  2026-12-24): ``privacy_gate_daily`` يحكم في كل خطة على
  studio-ai وVeo/Flow وأي موقع خارجي مقترح في
  ``cfg["privacy"]`` والفيديو الجاهز — محلي بلا رفع أصل،
  وفحص شبكة + نطاق رسمي قبل ثقة أي موقع، وغموض = رفض
  مغلق ببديل يدوي/محلي. الحكم في ``plan["privacy"]``.
- إعلان نتيجة المعضلة أُوقف 2026-12-17 مع حذف الصيغة: ملف
  معلَّق قديم لا يُقرأ ولا يُحقن في كابشن/أول تعليق جديد
  (أداة القياس التاريخية lib.dilemma_votes تبقى للماضي فقط).
"""
import json
import math
import os
import shutil
import re
import time

from lib import idempotency as idempotency_lib
from lib import publish
from lib import scene_plan as scene_plan_lib
from lib import wiring_guard as wiring_guard_lib


def next_step_text(state):
    """الخطوة التالية لحالة منشور — تُسمَّى دائمًا (جولة أنماط
    v0.1.68، shorts-studio §6.8). يفوّض آلة الحالات في
    lib.story_index (بلا استيراد ثقيل هنا)."""
    from lib import story_index as story_index_lib
    return story_index_lib.next_step_text(state)


def post_status_line(slug, state):
    """سطر عربي: المنشور + حالته + خطوته التالية."""
    from lib import story_index as story_index_lib
    return story_index_lib.format_post_status(slug, state)


def require_post_spendable(slug, post_store):
    """ارفض الإنفاق على منشور مؤرشف قبل أي خطوة تنفق.

    post_store: PostStateStore أو None (بلا مخزن = بلا فحص).
    يرجع حالة المنشور الحالية (أو "audio" بلا مخزن)."""
    if post_store is None:
        return "audio"
    state = post_store.get_state(slug)
    post_store.require_spendable(slug)
    return state

VEO_MIN_BALANCE = 50  # سقف Veo Lite اليومي المعتمد (كريدت/يوم)

# صيغة «اكتب 1 أو 2» محذوفة نهائيًا 2026-12-17 (lib.hook_gate):
# صفر إجابات مقاسة فيسبوك/يوتيوب — لا سؤال افتراضي بالصيغة.
DEFAULT_QUESTION = ""
NEXT_PART_LINE = ("الجزء الثاني بكرة 8:30 مساءً — لو حابب "
                  "يوصلك أول ما ينزل، تابع الصفحة")
FINAL_PART_LINE = ("عندك قصة حصلتلك؟ ابعتها في رسائل الصفحة "
                   "وهنحكيها باسمك أو بدون اسم.")

# كاشف صيغة المعضلة المحذوفة — مستقل تمامًا عن أنماط النمو:
# فشل أي فحص مساعِد لا يجوز أن يُسقط بوابة الحذف (fail-open
# كان يضبط dilemma_absent=True عند أي استثناء). يطوي الأرقام
# العربية المشرقية/الفارسية والتشكيل والتطويل، ويعرف صيغ
# «اكتب/اختر/صوّت/علّق 1 أو 2» و«1 ولا 2» والسؤال المستقل
# «1 أو 2؟» — بلا حظر أرقام بريئة مثل «عمره 1 أو 2 سنة».
_DILEMMA_DIGITS = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_DILEMMA_RE = re.compile(
    r"(?:اكتب(?:وا)?|اختر|اختار(?:وا)?|صوّ?ت(?:وا)?|علّ?ق(?:وا)?)"
    r"[^\d\n]{0,24}?(?<!\d)1(?!\d)[^\d\n]{0,24}?"
    r"(?:أو|او|ولا|أم|ام)[^\d\n]{0,12}?(?<!\d)2(?!\d)"
    r"|\b1\s+ولا\s+2\b"
    r"|(?:^|\n)\s*1\s*(?:أو|او)\s*2\s*[؟?]"
    r"|اكتب\s*رقمك")


def dilemma_present(text):
    """هل يحمل النص صيغة «اكتب 1 أو 2» المحذوفة بأي صيغة؟"""
    body = str(text or "").translate(_DILEMMA_DIGITS)
    body = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", body)
    return bool(_DILEMMA_RE.search(body))


class DailyError(Exception):
    """خطأ في الأمر اليومي (رسالته عربية)."""


def story_parts(note):
    """عدد الأجزاء من ملاحظة الطابور: «تحتاج/يحتاج N أجزاء»
    أو «تحتاج جزأين» (صيغة المثنى بالكلمات لا بالأرقام) أو
    «منشور واحد» (1).

    إصلاح اختبار اختراق 2026-11-22 (L4): عدد بأكثر من 4300 رقم
    كان يرفع ValueError خامًا من int() — الأرقام تُحدّ بـ6 خانات
    وأي تحويل فاشل يرفع DailyError برسالة عربية.
    """
    note = str(note or "")
    m = re.search(r"[تي]حتاج\s+(\d+)\s+[أا]جزاء", note)
    if m:
        digits = m.group(1)
        if len(digits) > 6:
            raise DailyError("عدد الأجزاء في الملاحظة غير صالح "
                             "(أكثر من 6 أرقام)")
        try:
            return max(1, int(digits))
        except ValueError:
            raise DailyError("عدد الأجزاء في الملاحظة غير صالح: %s"
                             % digits)
    # «جزئين» بالهمزة على نبرة صيغة شائعة كانت تفلت (1 بدل 2).
    if re.search(r"[تي]حتاج\s+جز[أءئ](?:ين|ان)", note):
        return 2
    word = re.search(
        r"[تي]حتاج\s+(ثلاثة|ثلاث|أربعة|اربعة|خمسة|خمس)\s+[أا]جزاء",
        note)
    if word:
        return {"ثلاثة": 3, "ثلاث": 3, "أربعة": 4, "اربعة": 4,
                "خمسة": 5, "خمس": 5}[word.group(1)]
    return 1


def decide_path(slot, balance_units):
    """مسار الإنتاج للموعد: الصباح Veo Lite إن كان الرصيد ≥50
    كريدت (سقف اليوم المعتمد) وإلا البديل المجاني؛ والمساء
    OpenMontage دائمًا. يرجع (المسار، السبب)."""
    if slot == "evening":
        return "openmontage", "موعد المساء OpenMontage بلا رصيد دائمًا"
    if balance_units is None:
        return "openmontage", "الرصيد غير مسجَّل — البديل OpenMontage"
    # إصلاح اختبار اختراق 2026-11-22 (L3): رصيد نصي أو لانهائي
    # كان يتعطل (TypeError/OverflowError خام) — يُعاد استخدام
    # balance._as_int، والقيمة غير الصالحة تعني مسار OpenMontage
    # مع سبب واضح بدل التعطل.
    from lib.balance import _as_int
    try:
        balance_units = _as_int(balance_units, "الرصيد")
    except ValueError:
        return "openmontage", ("الرصيد غير صالح (%s) — البديل OpenMontage"
                               % (balance_units,))
    if balance_units >= VEO_MIN_BALANCE:
        return "veo", ("الرصيد %d وحدة (≥%d) — مسار Veo"
                       % (balance_units, VEO_MIN_BALANCE))
    return "openmontage", ("الرصيد %d وحدة (<%d) — بديل OpenMontage"
                           % (balance_units, VEO_MIN_BALANCE))


_FILLER_PROMPT_RE = re.compile(r"^مشهد \d+ من قصة «.+»$")
_NOTE_META_RE = re.compile(
    r"(النص:\s*queue/\S+|[تي]حتاج\s+(?:\d+\s+أجزاء|جز[أء](?:ين|ان))"
    r"|منشور واحد|https?://\S+)")


def _story_sentences(story):
    """جمل حقيقية من القصة: نصها إن حُمل في story["text"]،
    وإلا ملاحظة الطابور بعد نزع بياناتها الوصفية (مسار النص،
    عدد الأجزاء، الروابط). جملة قصيرة/بلا عربية لا تُحسب."""
    raw = (story or {}).get("text") or (story or {}).get("note") or ""
    raw = _NOTE_META_RE.sub(" ", raw)
    sentences = []
    for part in re.split(r"[.!؟\n]+", raw):
        part = part.strip(" -—–،,()")
        if len(part) >= 15 and re.search(r"[\u0600-\u06FF]", part):
            sentences.append(part)
    return sentences


def real_scene_prompts(scene_plan, story):
    """اجعل موجّهات مشاهد Veo حقيقية من القصة أو صريحة النقص.

    lib.scene_plan يملأ المشاهد بلا جمل نص بحشو «مشهد N من
    قصة «العنوان»» — موجّه لا يصلح للتوليد ويبدو جاهزًا.
    هنا: الحشو يُستبدل بجمل قصة غير مستخدمة بعد (من نص
    القصة/ملاحظتها)، وما لم يجد جملة يصبح علامة نقص صريحة
    «لا يوجد نص… اكتب موجّهه قبل أي إنفاق» مع
    scene["prompt_missing"]=True وعدّاد plan["missing_prompts"]
    — فلا يمر حشو إلى Flow متنكرًا في صورة موجّه جاهز.
    يعدّل الخطة في مكانها ويرجعها.
    """
    if not scene_plan:
        return scene_plan
    title = ((story or {}).get("title")
             or scene_plan.get("story_title") or "").strip()
    used = {s.get("prompt") for s in scene_plan.get("scenes") or []}
    spare = [s for s in _story_sentences(story) if s not in used]
    missing = 0
    for scene in scene_plan.get("scenes") or []:
        if not _FILLER_PROMPT_RE.match(scene.get("prompt") or ""):
            continue
        if spare:
            scene["prompt"] = spare.pop(0)[:200]
            scene.pop("prompt_missing", None)
        else:
            missing += 1
            scene["prompt_missing"] = True
            scene["prompt"] = (
                "⚠️ لا يوجد نص قصة لهذا المشهد بعد — اكتب موجّهه "
                "من نص «%s» قبل أي إنفاق في Flow (أضف ملف النص "
                "إلى الطابور: النص: queue/<file>.txt)" % title)
    scene_plan["missing_prompts"] = missing
    if missing:
        scene_plan["draft_prompts"] = True
    return scene_plan


def dilemma_line(question=""):
    """محذوفة نهائيًا 2026-12-17 — فارغ دائمًا (lib.hook_gate)."""
    from lib import hook_gate as _hg
    return _hg.dilemma_line(question)


def announcement_path(cfg):
    """مسار ملف إعلان نتيجة المعضلة المعلَّق أو None.

    ``paths.dilemma_announcement_file`` صريح يغلب، وبلاه
    ``<runs_dir>/dilemma-announcement.json``؛ بلا أيٍّ منهما
    لا آلية إعلان (إعدادات قديمة/اختبارات بلا runs_dir)."""
    paths = cfg.get("paths") if isinstance(cfg, dict) else None
    paths = paths if isinstance(paths, dict) else {}
    explicit = str(paths.get("dilemma_announcement_file")
                   or "").strip()
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    runs_dir = str(paths.get("runs_dir") or "").strip()
    if runs_dir:
        from lib import dilemma_votes as _dv
        return os.path.join(
            os.path.abspath(os.path.expanduser(runs_dir)),
            _dv.ANNOUNCEMENT_FILENAME)
    return None


def _pending_announcement(cfg):
    """أُوقف 2026-12-17 مع حذف الصيغة: لا إعلان نتيجة معضلة
    يُحقن في إنتاج جديد أبدًا، ولو وُجد ملف معلَّق قديم.
    يرجع (None, None) دائمًا؛ القياس التاريخي في
    lib.dilemma_votes وحده."""
    return None, None


# ─── هوك وكابشن اليوم عبر studio-ai ───
# حد الجودة الافتراضي: «جيد» في سلم studio_ai.score_output
# (≥65) — دونه تُرفض القطعة ويرجع fallbackها اليدوي.
AI_MIN_SCORE = 65
AI_CACHE_TTL = 86400  # يوم — إعادة تشغيل اليوم نفسه من الكاش


def ai_config(cfg):
    """إعداد daily_ai من cfg بقيم آمنة مهما كان شكله.

    enabled لا تُفعَّل إلا بـTrue صريح (قسم غائب/نوع خاطئ =
    مطفأ)؛ min_score يُحصر 0–100؛ use_cache/use_context
    مفعّلان إلا بـFalse صريح؛ context قاموس أو None (حينها
    سياق القناة المحلي في studio_ai)."""
    raw = cfg.get("daily_ai") if isinstance(cfg, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    def _int_or(value, default):
        # bool ليس عددًا (True كان min_score=1) وinf كان
        # يرفع OverflowError خامًا خارج (TypeError, ValueError).
        if isinstance(value, bool):
            return default
        try:
            return int(value)
        except (TypeError, ValueError, OverflowError):
            return default

    min_score = _int_or(raw.get("min_score", AI_MIN_SCORE),
                        AI_MIN_SCORE)
    cache_ttl = _int_or(raw.get("cache_ttl", AI_CACHE_TTL),
                        AI_CACHE_TTL)
    return {
        "enabled": raw.get("enabled") is True,
        "min_score": max(0, min(100, min_score)),
        "use_cache": raw.get("use_cache") is not False,
        "cache_ttl": max(0, cache_ttl),
        "use_context": raw.get("use_context") is not False,
        "context": (raw.get("context")
                    if isinstance(raw.get("context"), dict)
                    else None),
    }


# ─── بوابات الخصوصية في الخطة اليومية (أنماط JellyKit
# 2026-12-23 موصولة بالمستهلك الإنتاجي 2026-12-24) ───
# المعالجة المحلية بلا رفع هي الأصل (lib.fetch_public.
# processing_route)، وادعاء موقع «محلي/بلا رفع» لا يُصدَّق
# إلا بفحص شبكة (verify_no_upload_claim) ونطاق رسمي واحد
# ضد الانتحال (official_domain_gate)، والملف الجاهز يُوجَّه
# لأداة محلية واحدة ببصمة محتوى (lib.capabilities.
# drop_route). الغموض رفض مغلق: حساسية معلنة بقيمة غير
# مفهومة = حساسة، وموقع خارجي بلا دليل شبكة/نطاق = محجوب
# من الخطة (لا يُقترح ولا يُوثق به) مع بقاء البديل المحلي.
# غياب قسم cfg["privacy"] كليًا ليس غموضًا: مادة اليوم
# (عنوان/عبرة/ملاحظة قصة في طابور النشر) معدة للنشر
# العام، فمسارها الخارجي القائم المعتمد (studio-ai/Flow)
# يبقى كما هو مسجلًا external_conditional في الخطة؛ وأي
# تصنيف داخلي/حساس معلن يقلب المسار محليًا أو يحجبه.


def _privacy_sensitivity(cfg):
    """(الحساسية، مصدرها) من cfg["privacy"] برفض مغلق.

    قسم غائب = public معدة للنشر؛ قيمة معلنة صالحة تُحترم؛
    قسم/قيمة مشوهة = sensitive (غموض لا يُخمَّن له إذن)."""
    if not isinstance(cfg, dict) or "privacy" not in cfg:
        return "public", "default_public_intended"
    raw = cfg.get("privacy")
    if not isinstance(raw, dict):
        return "sensitive", "ambiguous_fail_closed"
    if "sensitivity" not in raw:
        return "public", "default_public_intended"
    value = raw.get("sensitivity")
    if value in ("public", "internal", "sensitive"):
        return value, "declared"
    return "sensitive", "ambiguous_fail_closed"


def _external_site_verdict(site, sensitivity, local_default):
    """حكم موقع خارجي مقترح في خطة اليوم — ثقة بدليل فقط."""
    from lib import fetch_public as _fp
    if not isinstance(site, dict):
        return {"name": "موقع بلا وصف", "approved": False,
                "route": None, "trusted_site": False,
                "detail": "وصف موقع غير صالح — رفض مغلق"}
    name = str(site.get("name") or "").strip() or "موقع بلا اسم"
    site_sens = site.get("sensitivity", sensitivity)
    if site_sens not in ("public", "internal", "sensitive"):
        site_sens = "sensitive"
    local_available = site.get("local_available", local_default)
    route = _fp.processing_route(site_sens,
                                 local_available is True)
    if not route["ok"]:
        return {"name": name, "approved": False, "route": None,
                "trusted_site": False,
                "detail": route["detail"]}
    if route["route"] == "local":
        # المحلي متاح فلا حاجة لثقة موقع أصلًا — لا رفع.
        return {"name": name, "approved": True,
                "route": "local", "trusted_site": False,
                "detail": route["detail"] +
                " — الموقع غير مطلوب ولا موثوق به"}
    # خارجي مشروط: نطاق رسمي + فحص شبكة قبل أي ثقة.
    domain = _fp.official_domain_gate(
        site.get("url"), site.get("official_domains"))
    if not domain["ok"]:
        return {"name": name, "approved": False, "route": None,
                "trusted_site": False, "domain": domain,
                "detail": domain["detail"]}
    claims_local = site.get("claims_local")
    if claims_local is True:
        network = _fp.verify_no_upload_claim(
            site.get("network_requests"),
            site.get("page_host") or domain.get("host"))
        if not network["ok"]:
            return {"name": name, "approved": False,
                    "route": None, "trusted_site": False,
                    "domain": domain, "network": network,
                    "detail": network["detail"]}
        return {"name": name, "approved": True,
                "route": "external_verified_local",
                "trusted_site": True, "domain": domain,
                "network": network,
                "detail": "نطاق رسمي وفحص شبكة نظيف — "
                          "ادعاء بلا رفع متحقق"}
    if claims_local is False:
        if site.get("upload_acknowledged") is not True:
            return {"name": name, "approved": False,
                    "route": None, "trusted_site": False,
                    "domain": domain,
                    "detail": "موقع يرفع الملف بلا إقرار رفع "
                              "صريح — رفض مغلق"}
        return {"name": name, "approved": True,
                "route": "external_conditional",
                "trusted_site": True, "domain": domain,
                "detail": "نطاق رسمي ورفع مُقَرّ صراحة لمادة "
                          "عامة"}
    return {"name": name, "approved": False, "route": None,
            "trusted_site": False, "domain": domain,
            "detail": "ادعاء المحلية غامض (claims_local غير "
                      "مسمى) — رفض مغلق قبل أي ثقة"}


def privacy_gate_daily(cfg, ai_enabled=False, path="openmontage"):
    """بوابة خصوصية خطة اليوم: حكم كل خطوة خارجية/محلية.

    يرجع قاموسًا يُحفظ في plan["privacy"]: حساسية المادة
    ومصدرها، حكم studio-ai (مسموح/محلي خاص/محجوب)، حكم
    Veo/Flow، وأحكام أي مواقع خارجية مقترحة في
    cfg["privacy"]["external_sites"] مع قائمة المحجوب.
    لا شبكة هنا: الفحص يحكم على رصد مُدخل، لا يرصد بنفسه."""
    from lib import fetch_public as _fp
    raw = cfg.get("privacy") if isinstance(cfg, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    sensitivity, source = _privacy_sensitivity(cfg)
    local_ai = raw.get("local_ai_available") is True
    local_processing = raw.get("local_processing_available") is True
    if ai_enabled:
        route = _fp.processing_route(sensitivity, local_ai)
        ai = {"allowed": bool(route["ok"]),
              "route": route["route"],
              "private": route["route"] == "local",
              "detail": route["detail"]}
    else:
        ai = {"allowed": False, "route": None, "private": False,
              "detail": "studio-ai مطفأ — لا إرسال خارجي"}
    if path == "veo":
        # Flow خارجي بلا بديل محلي مكافئ للمسار نفسه؛
        # البديل عند الحجب OpenMontage المحلي في plan_daily.
        route = _fp.processing_route(sensitivity, False)
        veo = {"allowed": bool(route["ok"]),
               "route": route["route"],
               "detail": route["detail"]}
    else:
        veo = None
    sites = []
    blocked = []
    declared = raw.get("external_sites")
    if declared is not None and not isinstance(declared, list):
        blocked.append("external_sites")
        sites.append({
            "name": "external_sites", "approved": False,
            "route": None, "trusted_site": False,
            "detail": "قائمة مواقع خارجية مشوهة — رفض مغلق"})
    else:
        for site in declared or []:
            verdict = _external_site_verdict(
                site, sensitivity, local_processing)
            sites.append(verdict)
            if not verdict["approved"]:
                blocked.append(verdict["name"])
    return {
        "sensitivity": sensitivity,
        "sensitivity_source": source,
        "ai": ai,
        "veo": veo,
        "video_local_route": None,
        "external_sites": sites,
        "blocked_sites": blocked,
        "ok": not blocked and (not ai_enabled or ai["allowed"])
        and (veo is None or veo["allowed"]),
    }


def video_local_route(video_path):
    """توجيه الفيديو الجاهز لأداة محلية واحدة ببصمة محتوى.

    امتداد مجهول/متنكر = رفض مغلق: لا يُقترح موقع خارجي
    لمعالجته أبدًا. ملف غائب/غير مقروء = None (لا حكم)."""
    if not video_path or not os.path.isfile(video_path):
        return None
    from lib import capabilities as _cap
    try:
        with open(video_path, "rb") as f:
            header = f.read(16)
    except OSError:
        return None
    return _cap.drop_route(os.path.basename(video_path), header)


def _ai_prompt(task, story, slot, moral, question, parts):
    """برومبت حتمي لقصة اليوم — نفس المدخلات = نفس مفتاح
    الكاش، فإعادة تشغيل اليوم لا تنفق ثانية."""
    title = (story or {}).get("title") or ""
    note = ((story or {}).get("note") or "").strip()
    lines = ["قصة اليوم (%s) لقناة «قصص وعبر»: «%s»."
             % ("صباح" if slot == "morning" else "مساء", title)]
    if note:
        lines.append("ملاحظة الطابور: %s" % note[:400])
    if moral:
        lines.append("العبرة: %s" % moral)
    # question لا يُمرَّر للنموذج: كان سؤال معضلة بالصيغة
    # المحذوفة 2026-12-17 فلا يُطلب ولا يُكافأ.
    if parts and parts > 1:
        lines.append("القصة %d أجزاء — هذا الجزء الأول." % parts)
    if task == "hook":
        lines.append(
            "اكتب هوكًا واحدًا فقط في سطر أو سطرين (90 حرفًا "
            "كحد أقصى) يوقف التمرير من أول ثانية ويصلح نصًا "
            "على المصغرة، بسؤال مشوّق، بلا مبالغة كاذبة وبلا "
            "هاشتاجات وبلا علامات اقتباس حوله. أعطِ نص الهوك "
            "فقط بلا أي مقدمة مثل «إليك الهوك المقترح».")
    else:
        lines.append(
            "اكتب كابشن منشور فيسبوك: ابدأ بالعنوان أو "
            "العبرة في أول سطر، ثم سطرين أو ثلاثة تشويق "
            "للقصة دون حرق نهايتها، بلا خيارات مرقمة "
            "للمتابعين وبلا بوابة متابعة قسرية وبلا "
            "هاشتاجات (تُضاف آليًا).")
    return "\n".join(lines)


def _clean_ai_hook(text):
    """هوك صالح للمصغرة: بلا أسوار/اقتباس، سطران كحد أقصى
    مدموجين، وسقف 140 حرفًا يقطع عند مسافة."""
    body = str(text or "").strip().strip("`").strip()
    body = body.strip("«»\"'").strip()
    # مقدمة نموذج شائعة («إليك الهوك المقترح: …») لا تصلح
    # نص مصغرة — تُنزع حتى أول نقطتين إن ذكرت الهوك/إليك.
    body = re.sub(r"^(?:إليك|هذا|هاك)[^:\n]{0,40}هوك[^:\n]*:\s*",
                  "", body)
    body = re.sub(r"^(?:الهوك(?:\s+المقترح)?|هوك)\s*:\s*",
                  "", body)
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    hook = " ".join(lines[:2]).strip().strip("«»\"'").strip()
    if len(hook) > 140:
        cut = hook[:140]
        hook = (cut[:cut.rfind(" ")] if " " in cut else cut) + "…"
    return hook


def _clean_ai_caption(text):
    """جسم كابشن صالح للإلحاق بقالب فيسبوك: أي سطر بصيغة
    المعضلة المحذوفة (2026-12-17) يُنزع أينما ظهر، وأسطر
    الهاشتاجات وحدها ودعوة الرسائل المكررة تُنزع
    (القالب يضيفهما)."""
    body = str(text or "").strip().strip("`").strip()
    kept = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if dilemma_present(stripped):
            continue
        if all(tok.startswith("#") for tok in stripped.split()):
            continue
        if "ابعتها في رسائل الصفحة" in stripped:
            continue
        kept.append(stripped)
    return "\n".join(kept).strip()


def _is_quota_error(exc):
    msg = str(exc)
    return ("429" in msg or "حصة" in msg or "ميزانية" in msg
            or "quota" in msg.lower() or "budget" in msg.lower())


def daily_ai_pieces(cfg, story, slot, moral="", question="",
                    parts=1, ai_fn=None, private=False):
    """ولّد هوك وكابشن اليوم عبر studio-ai بfallback مستقل.

    يرجع (hook أو None، جسم كابشن أو None، قاموس حالة لكل
    قطعة). لا يرفع أبدًا بسبب النموذج: أي استثناء/درجة دون
    الحد/نص فارغ بعد التنظيف = fallback تلك القطعة وحدها
    مع سبب مسجَّل. خطأ حصة في القطعة الأولى يوقف الثانية
    (skipped_quota) التزامًا بقاعدة 429. ai_fn قابل للحقن
    بتوقيع studio_ai.ask(task, prompt, **kw)."""
    conf = ai_config(cfg)
    if ai_fn is None:
        from lib import studio_ai
        ai_fn = studio_ai.ask
    pieces = {}
    texts = {}
    quota_stopped = False
    for task in ("hook", "caption"):
        if quota_stopped:
            pieces[task] = {
                "status": "skipped_quota", "provider": None,
                "score": None, "cached": False,
                "error": "توقفت بعد خطأ حصة في القطعة الأولى "
                         "— بلا إرسال ثانٍ (قاعدة 429)"}
            texts[task] = None
            continue
        prompt = _ai_prompt(task, story, slot, moral, question,
                            parts)
        try:
            outcome = ai_fn(
                task, prompt,
                # private من بوابة الخصوصية: محلي وحده بلا
                # أي رجوع سحابي (studio_ai.route_plan).
                private=private is True,
                use_context=conf["use_context"],
                context=conf["context"],
                use_cache=conf["use_cache"],
                cache_ttl=conf["cache_ttl"],
                min_score=conf["min_score"])
        except Exception as exc:  # فشل نموذج لا يكسر اليوم
            pieces[task] = {
                "status": "fallback", "provider": None,
                "score": None, "cached": False,
                "error": str(exc)[:300]}
            texts[task] = None
            if _is_quota_error(exc):
                quota_stopped = True
            continue
        outcome = outcome if isinstance(outcome, dict) else {}
        score = outcome.get("score")
        raw_score = (score.get("score")
                     if isinstance(score, dict) else score)
        # درجة صالحة فقط: عدد محدود لا bool. NaN كان يتجاوز
        # مقارنة الحد، والنصية/الغائبة كانتا تمرّان بلا فحص
        # جودة أصلًا — كلها الآن مرفوضة عند حد موجب.
        score_value = (float(raw_score)
                       if type(raw_score) in (int, float)
                       and math.isfinite(raw_score) else None)
        clean = (_clean_ai_hook(outcome.get("text"))
                 if task == "hook"
                 else _clean_ai_caption(outcome.get("text")))
        base = {"provider": outcome.get("provider"),
                "score": score_value,
                "cached": bool(outcome.get("cached")),
                "quality_retries": outcome.get(
                    "quality_retries") or 0}
        if not clean:
            pieces[task] = dict(
                base, status="fallback",
                error="نص فارغ بعد التنظيف — fallback يدوي")
            texts[task] = None
        elif conf["min_score"] > 0 and (
                score_value is None
                or score_value < conf["min_score"]):
            pieces[task] = dict(
                base, status="rejected_low_score",
                error="درجة %s دون حد الجودة %d أو غير صالحة "
                      "— fallback يدوي"
                      % (raw_score, conf["min_score"]))
            texts[task] = None
        else:
            pieces[task] = dict(base, status="ok", error=None)
            texts[task] = clean
    return texts["hook"], texts["caption"], pieces


def default_slot(now=None):
    """الموعد الافتراضي حسب وقت اليوم: قبل الظهر صباح،
    وبعده مساء — فلا يخطط تشغيل مسائي لموعد الصباح صامتًا."""
    import datetime
    from zoneinfo import ZoneInfo
    cairo = ZoneInfo("Africa/Cairo")
    moment = now or datetime.datetime.now(tz=cairo)
    if moment.tzinfo is not None:
        moment = moment.astimezone(cairo)
    # الساذج يُقرأ وقت قاهرة جداريًا كما هو.
    return "morning" if moment.hour < 12 else "evening"


def resolve_open_question(question="", title="", moral="",
                          note=""):
    """السؤال المفتوح النهائي لأول تعليق — دائمًا موجود.

    يفوّض lib.schedule_watch (مصدر واحد لصيغة السؤال):
    صريح صالح يُحترم، وبصيغة «اكتب 1 أو 2» المحذوفة
    نهائيًا 2026-12-17 أو بوابة متابعة/طلب تعليق بكلمة أو
    غائب يُستبدل بسؤال مولَّد من عنوان/عبرة/ملاحظة القصة.
    """
    from lib import schedule_watch as _sw
    return _sw.resolve_open_question(
        question=question or "", title=title or "",
        moral=moral or "", note=note or "")


def build_first_comment(title, moral, question, parts,
                        announcement="", note=""):
    """نص أول تعليق المثبّت: العبرة أول سطر (أو العنوان بلا
    عبرة) + سؤال مفتوح خاص بالقصة دائمًا + موعد الجزء
    التالي (أو سطر «ابعت قصتك» للقصة الكاملة).
    announcement مهمل عمدًا (إعلان نتيجة المعضلة أُوقف مع
    حذف الصيغة). بلا بوابة متابعة — دعوة لطيفة فقط، وبلا
    طلب تعليق بكلمة. note ملاحظة الطابور سياقًا لتوليد
    السؤال عند غياب سؤال صريح صالح."""
    lines = []
    if (moral or "").strip():
        lines.append("«%s»" % moral.strip())
    elif (title or "").strip():
        lines.append(title.strip())
    lines.append(resolve_open_question(
        question=question, title=title, moral=moral, note=note))
    try:
        parts_count = (1 if isinstance(parts, bool)
                       else int(parts))
    except (TypeError, ValueError, OverflowError):
        parts_count = 1
    lines.append(NEXT_PART_LINE if parts_count > 1
                 else FINAL_PART_LINE)
    return "\n".join(lines)

def plan_daily(cfg, slot, video=None, moral="", question="",
               ready_fn=None, use_ai=None, ai_fn=None):
    """خطط ليوم واحد بلا أي تنفيذ: القصة التالية + المسار +
    الكابشن + نص أول تعليق + الحمولات (إن وُجد فيديو جاهز).
    يرجع قاموس الخطة. يرفع DailyError إن لم توجد قصة انتظار،
    أو إن تجاوز الإنفاق المتوقع لمسار Veo السقفَ أو الرصيد
    (فحص `scene_plan` — بلا أي إنفاق في التخطيط).

    هوك/كابشن studio-ai: use_ai صريح يغلب، وبلاه يقرر
    cfg["daily_ai"]["enabled"]، وحقن ai_fn يفعّل وحده.
    فشل النموذج لا يرفع — fallback يدوي مسجَّل في
    plan["ai"] وتحذير في plan["warnings"]."""
    if slot not in ("morning", "evening"):
        raise DailyError("الموعد غير صالح: %s (المسموح: morning/evening)"
                         % slot)
    if not isinstance(cfg, dict):
        raise DailyError("إعدادات اليوم غير صالحة: ليست قاموسًا")
    _paths = cfg.get("paths") if isinstance(cfg.get("paths"), dict) else {}
    queue_path = os.path.expanduser(
        str(_paths.get("queue_file") or ""))
    stories = []
    if os.path.isfile(queue_path):
        from lib import queue as queue_lib
        with open(queue_path, encoding="utf-8") as f:
            text = f.read()
        stories = queue_lib.parse_waiting_entries(text)
    if not stories:
        raise DailyError("لا توجد قصص في الانتظار في ملف الطابور")
    story = stories[0]
    ready, slug, project, reason = (True, None, None, "")
    if ready_fn is not None:
        ready, slug, project, reason = ready_fn(story)
    parts = story_parts(story.get("note") or "")
    balance = ((cfg.get("veo") or {}).get("balance_units")
               if isinstance(cfg.get("veo"), dict) else None)
    path, path_reason = decide_path(slot, balance)
    # الجولة 7: مسار Veo يبني خطة مشاهد مكتوبة قبل أي إنفاق —
    # تجاوز السقف أو الرصيد يرفض التخطيط كله برسالة عربية.
    scene_plan = None
    if path == "veo":
        try:
            scene_plan = scene_plan_lib.build_scene_plan(cfg, story)
        except scene_plan_lib.CapError as e:
            raise DailyError(str(e))
        # موجّهات حقيقية من القصة أو علامة نقص صريحة — لا حشو
        # «مشهد N من قصة…» يصل إلى Flow كأنه جاهز.
        scene_plan = real_scene_prompts(scene_plan, story)
    title = story["title"]
    caption_text = (moral or "").strip()
    dilemma = dilemma_line(question)
    warnings = []
    # هوك وكابشن اليوم عبر studio-ai (سياق قناة + كاش + حد
    # جودة) — fallback مستقل لكل قطعة، فلا يكسر فشلُ
    # النموذج خطةَ اليوم ولا يُدّعى توليد لم يحدث.
    conf = ai_config(cfg)
    ai_enabled = (use_ai if use_ai is not None
                  else (True if ai_fn is not None
                        else conf["enabled"]))
    hook = title
    hook_source = "title"
    caption_source = "manual"
    ai_state = {"enabled": bool(ai_enabled),
                "min_score": conf["min_score"],
                "use_cache": conf["use_cache"],
                "use_context": conf["use_context"],
                "hook": {"status": "disabled"},
                "caption": {"status": "disabled"}}
    # بوابة الخصوصية قبل أي إرسال/ثقة موقع (JellyKit
    # 2026-12-23): حساس/داخلي بلا محلي يحجب studio-ai
    # وVeo معًا برفض مغلق وبديل يدوي/محلي، وموقع خارجي
    # مقترح بلا نطاق رسمي وفحص شبكة يُحجب بالاسم.
    privacy = privacy_gate_daily(cfg, ai_enabled=bool(ai_enabled),
                                 path=path)
    for site in privacy["external_sites"]:
        if not site["approved"]:
            warnings.append(
                "موقع خارجي محجوب بالخصوصية: %s — %s"
                % (site["name"], site["detail"]))
    if path == "veo" and privacy["veo"] and \
            not privacy["veo"]["allowed"]:
        path = "openmontage"
        scene_plan = None
        path_reason += (" — بوابة الخصوصية حجبت Veo/Flow "
                        "(%s) فالبديل المحلي OpenMontage"
                        % privacy["veo"]["detail"])
        warnings.append(
            "Veo/Flow محجوب بالخصوصية: %s — المسار محلي "
            "OpenMontage بلا رفع" % privacy["veo"]["detail"])
    if ai_enabled and not privacy["ai"]["allowed"]:
        ai_state["privacy_blocked"] = True
        for task in ("hook", "caption"):
            ai_state[task] = {
                "status": "blocked_privacy", "provider": None,
                "score": None, "cached": False,
                "error": privacy["ai"]["detail"]}
        hook_source = "title-fallback"
        caption_source = "manual-fallback"
        warnings.append(
            "studio-ai محجوب بالخصوصية: %s — هوك العنوان "
            "والعبرة اليدوية بلا أي إرسال"
            % privacy["ai"]["detail"])
    elif ai_enabled:
        ai_hook, ai_caption, pieces = daily_ai_pieces(
            cfg, story, slot, moral=caption_text,
            question=question, parts=parts, ai_fn=ai_fn,
            private=privacy["ai"]["private"])
        ai_state.update(pieces)
        if ai_hook:
            hook, hook_source = ai_hook, "studio-ai"
        else:
            hook_source = "title-fallback"
            warnings.append(
                "هوك studio-ai لم يُستخدم (%s) — الهوك هو "
                "عنوان القصة" % (pieces["hook"].get("error")
                                  or pieces["hook"]["status"]))
        if ai_caption:
            # جسم AI يدخل قالب فيسبوك نفسه (عنوان أول سطر +
            # دعوة + هاشتاجات + حد 1024) — تجاوز الحد يرجع
            # للعبرة اليدوية بدل كسر الخطة.
            try:
                publish.build_caption(title, ai_caption,
                                      dilemma=dilemma)
            except publish.PublishError as e:
                ai_state["caption"] = dict(
                    pieces["caption"], status="fallback",
                    error="كابشن AI تجاوز حد المنصة (%s) — "
                          "fallback للعبرة اليدوية" % e)
                caption_source = "manual-fallback"
                warnings.append(
                    "كابشن studio-ai تجاوز حد فيسبوك — "
                    "استُخدمت العبرة اليدوية")
            else:
                caption_text = ai_caption
                caption_source = "studio-ai"
        else:
            caption_source = "manual-fallback"
            warnings.append(
                "كابشن studio-ai لم يُستخدم (%s) — الكابشن "
                "من العبرة اليدوية"
                % (pieces["caption"].get("error")
                   or pieces["caption"]["status"]))
    # إعلان نتيجة المعضلة أُوقف 2026-12-17: _pending_announcement
    # يرجع None دائمًا فلا يُحقن شيء في الكابشن/أول تعليق.
    announcement, ann_warning = _pending_announcement(cfg)
    if ann_warning:
        warnings.append(ann_warning)
    ann_line = announcement["line"] if announcement else ""
    if ann_line:
        warnings.append(
            "إعلان نتيجة معضلة معلَّق في كابشن وأول تعليق "
            "النهارده — يُستهلك مرة واحدة عند نجاح النشر "
            "فقط (التخطيط/التجريبي لا يستهلكه)")
    caption_body = ((ann_line + "\n" + caption_text).strip()
                    if ann_line else caption_text)
    try:
        fb_caption = publish.build_caption(
            title, caption_body, dilemma=dilemma)
    except publish.PublishError:
        # الإعلان لا يُحذف بصمت لتجاوز حد المنصة: جسم AI
        # الطويل يرجع للعبرة اليدوية والإعلان باقٍ؛ وإن فشل
        # حتى ذلك فالخطأ يظهر كما هو.
        if not ann_line or caption_text == (moral or "").strip():
            raise
        caption_body = (ann_line + "\n"
                        + (moral or "").strip()).strip()
        fb_caption = publish.build_caption(
            title, caption_body, dilemma=dilemma)
        caption_source = "manual-fallback"
        warnings.append(
            "كابشن اليوم تجاوز حد فيسبوك مع سطر إعلان "
            "النتيجة — استُخدمت العبرة اليدوية والإعلان باقٍ")
    yt_desc = publish.build_youtube_description(
        title, caption_text,
        moral=(moral or "").strip(), dilemma=dilemma)
    if slot == "morning":
        warnings.append(
            "سقف Veo Lite المعتمد: 50 كريدت/يوم (10/كليب، "
            "5 كليبات) — وما تجاوزه يحتاج موافقة مبلغ صريحة")
        veo_cfg = cfg.get("veo") if isinstance(cfg.get("veo"), dict) else {}
        from lib import balance as balance_lib
        warnings.extend(balance_lib.balance_age_warnings(
            veo_cfg.get("updated_at")))
    # أول تعليق يحمل العبرة اليدوية دائمًا — لا جسم كابشن AI.
    # سياق القصة كاملًا (عنوان/عبرة/ملاحظة الطابور) حتى
    # يُولَّد سؤال مفتوح خاص بها عند غياب سؤال صريح صالح.
    open_question = resolve_open_question(
        question=question, title=title,
        moral=(moral or "").strip(), note=story.get("note") or "")
    first_comment = build_first_comment(
        title, (moral or "").strip(), question, parts,
        announcement=ann_line, note=story.get("note") or "")
    videos_dir = os.path.expanduser(
        str(_paths.get("videos_dir") or "~/workspace/videos"))
    # تحذير مبكر قبل أي إنفاق إنتاج: صيغة المعضلة في أي سطح
    # نشر (عنوان/هوك/كابشن/أول تعليق/وصف يوتيوب) ستحجب
    # النشر في التنفيذ — تُسمّى هنا في الخطة لا بعد الإنتاج.
    if any(dilemma_present(t) for t in
           (title, hook, fb_caption, first_comment, yt_desc)):
        warnings.append(
            "صيغة المعضلة المحذوفة «اكتب 1 أو 2» حاضرة في "
            "أحد أسطح النشر — التنفيذ سيحجب النشر؛ أزلها من "
            "العنوان/العبرة قبل أي إنتاج")
    # تدقيق عنوان يوتيوب بدليل القناة (1 يناير 2027):
    # تحذير في الخطة قبل الإنتاج، لا حجب نشر — الارتباط
    # لا يثبت سببية والاحتفاظ/مصادر الزيارات غير متاحة.
    for _yt_issue in publish.youtube_title_audit(title):
        warnings.append(
            "عنوان يوتيوب: %s — أعد صياغته ضربتين بثمن/زمن "
            "ملموس منفصلًا عن الهوك المنطوق (بوابة الاسمين "
            "≤7 كلمات كما هي)" % _yt_issue)
    planned_video = None
    if video:
        planned_video = os.path.abspath(os.path.expanduser(video))
    elif slug:
        planned_video = os.path.join(videos_dir, "%s-daily.mp4" % slug)
    # الفيديو الجاهز: توجيه محلي واحد ببصمة محتوى؛ متنكر/
    # مجهول الامتداد يُسمّى في الخطة ولا يُقترح له موقع
    # خارجي لمعالجته (النشر المقصود نفسه ليس معالجة).
    privacy["video_local_route"] = video_local_route(planned_video)
    if privacy["video_local_route"] and \
            not privacy["video_local_route"]["ok"]:
        warnings.append(
            "الفيديو الجاهز بلا توجيه محلي آمن: %s"
            % privacy["video_local_route"]["detail"])
    from lib import hook_gate as _hg
    # فيلم متحرك زي الأفلام داخل خط الإنتاج اليومي
    # (2026-12-21): سيناريو لقطات واتساق وبيان تجميع
    # قبل الإنتاج، ومقاطع Flow الخمسة محجوزة للمسائي.
    try:
        from lib import cinematic_animation as _ca
        cinematic_animation = _ca.plan_cinematic_animation(
            cfg=cfg, title=title, slot=slot,
            scene_plan=scene_plan)
    except Exception as e:
        cinematic_animation = {
            "paid": False, "network": False,
            "mode": "still", "fallback": True,
            "reason": "cinematic_animation_plan_error",
            "detail_ar": "تعذّرت خطة الفيلم المتحرك (%s) "
                         "والرجوع ثابت لا يعطّل الإنتاج" % e}
        warnings.append(cinematic_animation["detail_ar"])
    plan = {
        "slot": slot,
        "story": {"number": story["number"], "title": title,
                  "note": story.get("note") or "", "parts": parts},
        "ready": ready, "slug": slug, "project": project,
        "reason": reason,
        "path": path, "path_reason": path_reason,
        "balance_units": balance,
        "scene_plan": scene_plan,
        "cinematic_animation": cinematic_animation,
        "privacy": privacy,
        "video": planned_video,
        "video_ready": bool(planned_video
                            and os.path.isfile(planned_video)),
        "title": title,
        "hook": hook,
        "hook_source": hook_source,
        "caption_source": caption_source,
        "ai": ai_state,
        "question": question or "",
        # السؤال المفتوح الفعلي في أول تعليق (صريح صالح أو
        # مولَّد من سياق القصة) — للقياس والتقارير.
        "open_question": open_question,
        "caption": fb_caption,
        "dilemma": dilemma,
        # أسطح المعضلة فارغة كلها لكل المنصات (حذف نهائي
        # 2026-12-17) + بوابة الهوك المقاسة كما هي.
        "dilemma_surfaces": _hg.dilemma_surfaces(question),
        # نسخة تيك توك منفصلة بلا معضلة أيضًا — الأسطح فارغة
        # للجميع الآن فلا فرق صيغة بين النسختين.
        "tiktok_dilemma_surfaces": _hg.dilemma_surfaces(
            question, platform="tiktok"),
        "tiktok_video": (os.path.splitext(planned_video)[0]
                         + "-tiktok.mp4" if planned_video else None),
        "hook_gate_formula": _hg.HOOK_FORMULA,
        "dilemma_announcement": announcement,
        "warnings": warnings,
        "youtube_description": yt_desc,
        "first_comment": first_comment,
        "fb_argv": None,
        "yt_payload": None,
    }
    if planned_video and os.path.isfile(planned_video):
        _pub = cfg.get("publish") if isinstance(
            cfg.get("publish"), dict) else {}
        page_id = str(_pub.get("page_id") or "")
        try:
            plan["fb_argv"] = publish.facebook_argv(
                page_id, planned_video, fb_caption)
        except publish.PublishError as e:
            plan["fb_argv"] = None
            plan["fb_argv_error"] = str(e)
        plan["yt_payload"] = publish.youtube_payload(
            publish.build_youtube_title(title), yt_desc,
            ["قصص وعبر", "قصص واقعية", "قصص مؤثرة", "حكايات"],
            "public")
    return plan


def format_plan(plan):
    """نص عربي للخطة اليومية (وضع تجريبي)."""
    s = plan["story"]
    lines = ["== خطة اليوم — موعد %s =="
             % ("الصباح 09:00" if plan["slot"] == "morning"
                else "المساء 20:30"),
             "القصة: %d. %s%s" % (
                 s["number"], s["title"],
                 (" (%d أجزاء)" % s["parts"]) if s["parts"] > 1 else ""),
             "المسار: %s — %s" % (
                 "Veo (في Google Flow)" if plan["path"] == "veo"
                 else "OpenMontage (بلا رصيد)",
                 plan["path_reason"]),
             "الجاهزية: %s" % (
                 "جاهزة (مشروع %s)" % plan["project"] if plan["ready"]
                 else "غير جاهزة: %s" % plan["reason"]),
             "الفيديو: %s%s" % (
                 plan["video"] or "—",
                 " (جاهز)" if plan["video_ready"] else " (سيُنتَج)")]
    for warning in plan.get("warnings") or []:
        lines.append("تنبيه: %s" % warning)
    announcement = plan.get("dilemma_announcement")
    if announcement:
        lines.append("إعلان نتيجة المعضلة (مرة واحدة، "
                     "يُستهلك عند نجاح النشر): %s"
                     % announcement["line"])
    ai_state = plan.get("ai") or {}
    if plan.get("hook"):
        lines.append("الهوك (%s): %s" % (
            plan.get("hook_source") or "title", plan["hook"]))
    if ai_state.get("enabled"):
        for task, label in (("hook", "هوك"), ("caption", "كابشن")):
            piece = ai_state.get(task) or {}
            detail = piece.get("status") or "?"
            if piece.get("provider"):
                detail += " عبر %s" % piece["provider"]
            if piece.get("score") is not None:
                detail += " — درجة %s/100 (حد %s)" % (
                    piece["score"], ai_state.get("min_score"))
            if piece.get("cached"):
                detail += " — من الكاش"
            lines.append("studio-ai %s: %s" % (label, detail))
    privacy = plan.get("privacy") or {}
    if privacy:
        ai_priv = privacy.get("ai") or {}
        lines.append(
            "الخصوصية: مادة %s (%s) — studio-ai %s؛ مواقع "
            "خارجية محجوبة: %s"
            % (privacy.get("sensitivity"),
               privacy.get("sensitivity_source"),
               ai_priv.get("route") or ai_priv.get("detail")
               or "—",
               "، ".join(privacy.get("blocked_sites") or [])
               or "لا شيء"))
        for site in privacy.get("external_sites") or []:
            lines.append(
                "موقع مقترح %s: %s — %s"
                % (site.get("name"),
                   "معتمد (%s)" % site.get("route")
                   if site.get("approved") is True else "محجوب",
                   site.get("detail")))
    surfaces = plan.get("dilemma_surfaces") or {}
    if surfaces:
        lines.append(
            "المعضلة (%s): محذوفة نهائيًا — لا تراكب افتتاح "
            "ولا بطاقة نهاية ولا سطر كابشن/أول تعليق، "
            "والكابشن يبدأ بالعنوان/العبرة"
            % surfaces.get("formula"))
        lines.append(
            "بوابة الهوك (%s): ≤7 كلمات ينتهي ≤2ث، ضربة ثانية "
            "≤5ث، لا تمهيد قبل 10ث — تُقاس من timing.json قبل "
            "النشر والفشل المقاس يحجب النشر"
            % plan.get("hook_gate_formula"))
        lines.append(
            "تيك توك: نسخة منفصلة بلا معضلة كالباقي "
            "(حذف نهائي 2026-12-17 لكل المنصات) — ملفها %s"
            % (plan.get("tiktok_video") or "—"))
    lines += ["",
             "-- الكابشن (فيسبوك) --",
             plan["caption"],
             "",
             "-- نص أول تعليق (يُنسخ ويُنشر من المتصفح) --",
             plan["first_comment"],
             ""]
    if plan["fb_argv"]:
        import shlex
        lines.append("-- أمر فيسبوك الدقيق --")
        lines.append(" ".join(shlex.quote(a) for a in plan["fb_argv"]))
        lines.append("")
    if plan["yt_payload"]:
        lines.append("-- حمولة يوتيوب --")
        lines.append(json.dumps(plan["yt_payload"], ensure_ascii=False,
                                indent=2, allow_nan=False))
        lines.append("")
    if plan["path"] == "veo" and not plan["video_ready"]:
        lines.append("تنبيه: مسار Veo — أنتج المشاهد في Google Flow "
                     "أولًا ثم أعد الأمر مع --video <الملف>.")
    cinematic = plan.get("cinematic_animation") or {}
    if cinematic:
        lines.append("-- فيلم متحرك داخل الخط اليومي --")
        lines.append(cinematic.get("detail_ar") or "")
        for item in cinematic.get("prompt_pack") or []:
            lines.append(
                "%s [%s] -> %s: %s"
                % (item.get("shot_id"), item.get("beat"),
                   item.get("required_clip"),
                   item.get("prompt_en")))
    if plan.get("scene_plan"):
        lines.append("-- خطة مشاهد Veo (قبل أي إنفاق) --")
        lines.append(scene_plan_lib.format_plan(plan["scene_plan"]))
        missing = plan["scene_plan"].get("missing_prompts") or 0
        if missing:
            lines.append(
                "تنبيه: %d مشهد بلا موجّه حقيقي من نص القصة — "
                "اكتب موجّهاته قبل أي إنفاق في Flow، فالخطة "
                "ليست جاهزة للتوليد كما هي." % missing)
    return "\n".join(lines)


def _advance_post_state(post_store, slug, target):
    """قدّم حالة منشور خطوة بخطوة حتى الهدف (عبر الانتقالات
    المسموحة فقط — بلا قفز). بلا مخزن أو عند بلوغ الهدف = لا
    شيء. يرجع None عند النجاح/البلوغ، أو نص الخطأ عند
    الفشل: الحالة تتبّع لا بوابة تنفيذ فلا تحجب نشرًا تم،
    لكن فشلها (مخزن تالف/حالة مجهولة) لا يُبتلع بصمت —
    المستدعي يسجّله في نتيجة اليوم ويطبعه."""
    if post_store is None:
        return None
    try:
        from lib import story_index as story_index_lib
        order = story_index_lib.POST_STATES
        current = post_store.get_state(slug)
        if order.index(current) >= order.index(target):
            return None
        while post_store.get_state(slug) != target:
            nxt = story_index_lib.next_post_state(
                post_store.get_state(slug))
            if nxt is None:
                return ("لا انتقال تالٍ من حالة %s نحو %s"
                        % (post_store.get_state(slug), target))
            post_store.set_state(slug, nxt)
            if order.index(nxt) >= order.index(target):
                return None
    except Exception as e:
        return str(e)
    return None


def _record_post_state(result, post_store, slug, target):
    error = _advance_post_state(post_store, slug, target)
    if error:
        result["steps"].setdefault("post_state_warnings", []).append(
            {"target": target, "error": error})
        print("⚠️ تعذّر تقديم حالة المنشور إلى %s: %s"
              % (target, error))
    return error


def _save_daily_result(result, runs_dir, slot, story_number):
    """حفظ ذري لنتيجة اليوم باسم فريد (ميكروثانية+موعد+قصة).

    الاسم بالثانية وحدها كان يجعل تشغيلين في نفس الثانية
    يطمس أحدهما سجل الآخر. يرجع المسار أو None مع تحذير
    مطبوع — فشل الحفظ لا يخفي نتيجة التنفيذ نفسها."""
    import datetime
    import tempfile
    try:
        os.makedirs(runs_dir, exist_ok=True)
        stamp = datetime.datetime.now().strftime(
            "%Y%m%d-%H%M%S-%f")
        out_path = os.path.join(
            runs_dir, "daily-%s-%s-%s.json"
            % (stamp, slot, story_number))
        fd, tmp = tempfile.mkstemp(
            prefix=".daily-", suffix=".json", dir=runs_dir)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2,
                          allow_nan=False)
            os.replace(tmp, out_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except (OSError, TypeError, ValueError) as e:
        print("⚠️ تعذّر حفظ سجل نتيجة اليوم في %s: %s"
              % (runs_dir, e))
        return None
    print("سُجّلت نتائج اليوم في: %s" % out_path)
    return out_path


def _note_veo_spend_in_cfg(cfg, spent):
    """راكِم إنفاق Veo الفعلي في cfg الذاكرة أيضًا.

    الكتابة الدائمة في config.yaml عبر record_spend_fn
    (lib/balance.record_veo_spend يراكم spent_today_units
    بتاريخ القاهرة تحت قفل وكتابة ذرية)؛ وهذا التحديث
    يجعل بوابة سقف لاحقة في العملية نفسها ترى التراكم
    بدل قيمة cfg المحمّلة قبل الإنفاق. قيمة مخزنة غير
    صالحة لا تُصفَّر هنا — تُترك كما هي فترفضها البوابة.
    """
    if not isinstance(cfg, dict):
        return
    veo_cfg = cfg.get("veo")
    if not isinstance(veo_cfg, dict):
        veo_cfg = {}
        cfg["veo"] = veo_cfg
    from lib import balance as _balance
    try:
        base = _balance.spent_today_units(veo_cfg)
        spent_int = _balance._as_int(spent, "إنفاق Veo")
    except ValueError:
        return
    if spent_int <= 0:
        return
    veo_cfg["spent_today_units"] = base + spent_int
    veo_cfg["spent_today_date"] = _balance.now_iso_cairo()[:10]


# ─── توصيل قياس التحسين الذاتي وحارس المكرر (تدقيق
# 29 ديسمبر 2026) ───
# العيب المثبت: plan_self_improvement كانت تُستدعى بلا
# metrics/candidates/publish_slots فلا تقيس أبدًا، وحارس
# المكرر/readiness_for_slot بلا مستدعي إنتاجي في daily
# فيمكن نشر مكرر رغم وجود الحارس (درس «الحلاق»
# 27 ديسمبر). الجديد يزيل الاستدعاء الأعمى القديم:
# صفوف المواعيد من سجل الجاهزية/النشر المتاح فعلًا
# (قائمة في cfg أو ملف JSONL مضبوط/موجود في runs_dir)
# ومقاييس/مرشحون من cfg إن وُجدوا — بلا أي رقم مخترع؛
# وقائمة منشورات اليوم من cfg إن وُجدت وإلا «غير متاح»
# مسجل بعدّاد None لا صفر، والنشر يمضي (لا كسر لمسار
# بلا إعداد) إلا duplicate_blocked فيحجب قبل publish_fn.
_READINESS_LOG_NAME = "publish-readiness.jsonl"
_SLOT_DEFAULT_TIMES = {"morning": "09:00", "evening": "20:30"}


def _cfg_section(cfg, name):
    raw = cfg.get(name) if isinstance(cfg, dict) else None
    return raw if isinstance(raw, dict) else {}


def _readiness_log_path(cfg, runs_dir):
    """مسار سجل الجاهزية: مضبوط صراحةً أو الافتراضي في
    runs_dir. الإعداد: publish_readiness.log_file أو
    paths.readiness_log_file (نسبي = نسبي لـruns_dir)."""
    explicit = (_cfg_section(cfg, "publish_readiness")
                .get("log_file")
                or _cfg_section(cfg, "paths")
                .get("readiness_log_file"))
    if explicit:
        path = os.path.expanduser(str(explicit))
        if not os.path.isabs(path):
            path = os.path.join(runs_dir or ".", path)
        return os.path.abspath(path)
    return os.path.join(
        os.path.abspath(runs_dir or "."),
        _READINESS_LOG_NAME)


def _read_slot_rows(log_path, limit=200):
    """صفوف مواعيد من سجل JSONL موجود؛ الغائب/التالف
    سطرًا يُتخطى ولا يُخترع بديله. آخر limit صفًا فقط."""
    rows = []
    if not log_path or not os.path.isfile(log_path):
        return rows
    with open(log_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and (
                    row.get("slot") or row.get("planned")):
                rows.append(row)
    return rows[-limit:]


def _self_improvement_inputs(cfg, runs_dir):
    """مدخلات plan_self_improvement من المتاح فعلًا.

    cfg["self_improvement"]: metrics/candidates/
    critical_domain/known_fingerprints/publish_slots إن
    وُجدت بأنواعها الصحيحة؛ وصفوف المواعيد من
    publish_slots في cfg وإلا سجل الجاهزية JSONL.
    يرجع (وسائط، وصف مصادر للسجل خارج steps)."""
    section = _cfg_section(cfg, "self_improvement")
    readiness = _cfg_section(cfg, "publish_readiness")
    slots = section.get("publish_slots")
    slots_source = None
    if isinstance(slots, list) and slots:
        slots = [r for r in slots if isinstance(r, dict)]
        slots_source = "cfg.self_improvement.publish_slots"
    else:
        log_path = _readiness_log_path(cfg, runs_dir)
        slots = _read_slot_rows(log_path)
        if slots:
            slots_source = log_path
    metrics = section.get("metrics")
    candidates = section.get("candidates")
    known = section.get("known_fingerprints")
    kwargs = {
        "metrics": metrics if isinstance(metrics, dict)
        and metrics else None,
        "candidates": candidates
        if isinstance(candidates, list) else (),
        "critical_domain": section.get("critical_domain"),
        "known_fingerprints": known
        if isinstance(known, (list, tuple, set)) else (),
        "publish_slots": slots or None,
    }
    sources = {
        "publish_slots_source": slots_source,
        "publish_slots_count": len(slots),
        "metrics_source": (
            "cfg.self_improvement.metrics"
            if kwargs["metrics"] else None),
        "candidates_count": len(kwargs["candidates"]),
        "readiness_log_file": _readiness_log_path(
            cfg, runs_dir),
    }
    return kwargs, sources


def _todays_posts_from_cfg(cfg):
    """(قائمة اليوم أو None، مصدرها). الغياب None =
    «غير متاح» لا قائمة فارغة؛ [] الصريحة في cfg تعني
    صفحة قُرئت وكانت فارغة فعلًا (مسؤولية من ضبطها)."""
    for section_name in ("publish_readiness", "publish"):
        section = _cfg_section(cfg, section_name)
        for key in ("todays_posts", "published_today",
                    "today_posts"):
            if section.get(key) is not None:
                return section[key], "cfg.%s.%s" % (
                    section_name, key)
    if isinstance(cfg, dict) \
            and cfg.get("todays_posts") is not None:
        return cfg["todays_posts"], "cfg.todays_posts"
    return None, None


def _slot_planned_time(cfg, slot):
    schedule = _cfg_section(cfg, "schedule")
    value = str(schedule.get(slot) or "").strip()
    if re.fullmatch(r"\d{1,2}:\d{2}", value):
        return value
    return _SLOT_DEFAULT_TIMES.get(slot, "20:30")


def _duplicate_guard_before_publish(cfg, plan, video, thumb,
                                    runs_dir):
    """حارس المكرر قبل publish_fn عبر readiness_for_slot.

    يرجع نتيجة الجاهزية كاملة (تُسجَّل خارج steps لعقد
    شكلها)؛ duplicate_blocked وحده يحجب عند المستدعي.
    بقية عوائق الجاهزية (جلسة/حزمة) استشارية هنا لأن
    daily أنتج وفحص فعلًا — لا حجب بها. تعذّر الحارس
    نفسه «غير متاح» مسجل بعدّاد None لا صفر ولا حجب،
    كغياب قائمة اليوم تمامًا."""
    from lib import prepublish_reminder as _reminder
    todays_posts, source = _todays_posts_from_cfg(cfg)
    planned = _slot_planned_time(cfg, plan.get("slot"))
    spec = {
        "platform": "facebook",
        "title": plan.get("title"),
        "hook": plan.get("hook"),
        "caption": plan.get("caption"),
        "required_files": [p for p in (video, thumb) if p],
    }
    if todays_posts is not None:
        spec["todays_posts"] = todays_posts
    try:
        result = _reminder.readiness_for_slot(
            {"time": planned,
             "label": "facebook %s %s" % (
                 plan.get("slot"), plan.get("title") or "")},
            spec)
    except Exception as exc:  # تعذر الحارس ≠ خلوّ مكرر
        return {
            "ready": False, "status": "unavailable",
            "slot": plan.get("slot"), "planned": planned,
            "duplicate_guard": {
                "status": "unavailable", "blocked": False,
                "checked_count": None, "matched": None,
                "reason_code": None,
                "detail_ar": "فحص المكرر غير متاح: تعذّر "
                             "الحارس (%s) — العدّاد غير "
                             "متاح لا صفرًا ولا حظر" % exc},
            "todays_posts_source": source,
            "detail_ar": "حارس المكرر غير متاح: %s" % exc}
    result["todays_posts_source"] = source
    if (result.get("duplicate_guard") or {}).get("blocked"):
        # الحظر يُسجَّل بنيويًا في سجل الجاهزية فيقرأه
        # قياس التحسين الذاتي لاحقًا؛ فشل التسجيل لا
        # يلغي الحجب.
        try:
            from lib import publish_readiness as _pr
            _pr.log_readiness(
                result, _readiness_log_path(cfg, runs_dir))
        except Exception as exc:
            print("⚠️ تعذّر تسجيل حظر المكرر في سجل الجاهزية: %s" % exc)
    return result


def execute_daily(cfg, plan, produce_fn, check_fn, thumbnail_fn,
                  publish_fn, runs_dir, **kwargs):
    """نفّذ الخطة واحفظ سجل النتيجة دائمًا — نجاحًا أو فشلًا.

    الفشل كان يرجع بلا ملف في runs/ رغم إرشاد CLI لمراجعته،
    فيضيع سبب توقف اليوم. الاستثناءات تُحفظ بسجل خطأ ثم
    تُعاد كما هي."""
    try:
        rc, result = _execute_daily_inner(
            cfg, plan, produce_fn, check_fn, thumbnail_fn,
            publish_fn, runs_dir, **kwargs)
    except Exception as e:
        _save_daily_result(
            {"date": time.strftime("%Y-%m-%d %H:%M:%S"),
             "slot": (plan or {}).get("slot"),
             "story": (plan or {}).get("story"),
             "error": "%s: %s" % (type(e).__name__, e)},
            runs_dir, (plan or {}).get("slot") or "unknown",
            ((plan or {}).get("story") or {}).get("number")
            or "unknown")
        raise
    # عقد شكل قيم steps (حادثة SFX): انتهاك الشكل يُسجَّل في
    # النتيجة خارج steps ويُطبع تحذيرًا قبل الحفظ، ولا يوقف
    # النشر أبدًا — حتى فشل المدقق نفسه تحذير مسجّل لا حجب.
    try:
        _violations = wiring_guard_lib.validate_steps_shape(
            result.get("steps"))
    except Exception as e:
        _violations = ["تعذّر فحص شكل steps: %s" % e]
    if _violations:
        result["steps_shape_violations"] = _violations
        for _violation in _violations:
            print("⚠️ شكل steps مخالف للمخطط: %s" % _violation)
    result["exit_code"] = rc
    saved = _save_daily_result(
        result, runs_dir, plan.get("slot") or "unknown",
        (plan.get("story") or {}).get("number") or "unknown")
    if saved:
        result["result_path"] = saved
    return rc, result


def _execute_daily_inner(cfg, plan, produce_fn, check_fn, thumbnail_fn,
                  publish_fn, runs_dir, auto_approve=False,
                  record_spend_fn=None, idempotency_store=None,
                  post_store=None):
    """نفّذ الخطة اليومية (بعد --execute الصريح).

    الدوال المحقونة (قابلة للاختبار بلا تنفيذ حقيقي):
      produce_fn(cfg, slug, project, out_path) -> 0/1
      check_fn(video) -> قاموس run_checks (فيه "passed")
      thumbnail_fn(video, hook, out_path) -> مسار المصغرة
      publish_fn(cfg, video, title, caption, thumbnail) -> 0/1
      record_spend_fn(units) -> الرصيد الجديد أو None: تُستدعى
        عند الإنفاق الفعلي فقط (الجولة 8) — بعد الموافقة على
        خطة المشاهد، أو عند نشر فيديو Veo جاهز بنجاح؛ ولا
        تُستدعى أبدًا في وضع تجريبي (التخطيط وحده لا يخصم).
    الجولة 7: مسار Veo بلا فيديو جاهز يحفظ خطة المشاهد أولًا
    ثم يطلب الموافقة على الإنفاق (تفاعليًا إلا مع auto_approve
    أو في تشغيل غير تفاعلي كالكرون) قبل أي إشارة لتوليد Flow.
    جولة الأنماط v0.1.68:
    - idempotency_store: مخزن lib.idempotency (الافتراضي:
      يُبنى من runs_dir) — خطوات الإنفاق (الإنتاج، النشر،
      خصم Veo) تُتخطَّى إن كانت علامتها موجودة (إعادة تشغيل
      آمنة بلا دفع ثانٍ)؛ وFalse يلغي العلامات (لاختبار
      الإنتاج المتكرر عمدًا).
    - post_store: مخزن حالات lib.story_index.PostStateStore
      (اختياري) — منشور مؤرشف يرفض التنفيذ كله قبل أي إنفاق
      (DailyError)، ونجاح الإنتاج يقدّم الحالة إلى "final"
      ونجاح النشر إلى "published".
    يرجع (رمز الخروج، قاموس النتائج المحفوظ)."""
    result = {"date": time.strftime("%Y-%m-%d %H:%M:%S"),
              "slot": plan["slot"],
              "story": plan["story"],
              "path": plan["path"],
              "hook": plan.get("hook") or plan.get("title"),
              "hook_source": plan.get("hook_source"),
              "caption_source": plan.get("caption_source"),
              "ai": plan.get("ai"),
              # حكم الخصوصية خارج steps (عقد شكلها في
              # wiring_guard) ويُحفظ مع نتيجة اليوم.
              "privacy": plan.get("privacy"),
              "steps": {}}
    video = plan["video"]
    # أمان إعادة التشغيل (جولة الأنماط v0.1.68): مفتاح مستقر
    # لليوم والموعد والقصة — إعادة التشغيل نفسه تتخطى
    # خطوات الإنفاق المكتملة بلا دفع ثانٍ.
    store = None
    if idempotency_store is not False:
        store = (idempotency_store
                 or idempotency_lib.IdempotencyStore(runs_dir))
    run_key = idempotency_lib.daily_run_key(
        plan["slot"], plan["story"]["number"])
    # المنشور كحالة: المؤرشف يرفض التنفيذ كله قبل أي إنفاق.
    post_slug = plan.get("slug") or str(plan["story"]["number"])
    if post_store is not None:
        try:
            require_post_spendable(post_slug, post_store)
        except Exception as e:
            raise DailyError(str(e))
    if plan["path"] == "veo" and not plan["video_ready"]:
        if plan.get("scene_plan"):
            plan_path = scene_plan_lib.save_plan(plan["scene_plan"],
                                                 runs_dir)
            result["steps"]["scene_plan"] = {
                "path": plan_path,
                "total_units": plan["scene_plan"]["total_units"],
            }
            print("خطة مشاهد Veo محفوظة في: %s" % plan_path)
            # بوابة موافقة المبلغ (قرار 2026-12-13): Veo Lite
            # داخل سقف 50 كريدت/يوم معتمد قائمًا؛ ما تجاوزه
            # يُحجب هنا قبل الموافقة وقبل أي خصم، بلا تأكيد
            # مبلغ صريح في cfg["paid_gate"]["veo_approved_units"].
            from lib import balance as _balance
            from lib import format_decisions as _fmt
            _veo_cfg = cfg.get("veo") if isinstance(cfg, dict) \
                else None
            _gate_cfg = cfg.get("paid_gate") \
                if isinstance(cfg, dict) else None
            try:
                # إنفاق اليوم المتراكم بتاريخه (القاهرة):
                # قيمة أمس لا تحجب اليوم، وقيمة بلا تاريخ
                # تُحتسب لليوم، وbool/NaN/سالب يرفض
                # fail-closed بدل صفر يعيد فتح السقف.
                gate = _fmt.veo_lite_gate(
                    plan["scene_plan"]["total_units"],
                    daily_cap=(_veo_cfg or {}).get(
                        "daily_cap_units",
                        _fmt.VEO_LITE_DAILY_CAP),
                    approved_units=(_gate_cfg or {}).get(
                        "veo_approved_units"),
                    spent_today=_balance.spent_today_units(
                        _veo_cfg))
            except (_fmt.FormatDecisionError, ValueError) as e:
                result["steps"]["paid_gate"] = {
                    "approved": False, "reason": str(e)}
                print(str(e))
                return 1, result
            result["steps"]["paid_gate"] = gate
            approved = scene_plan_lib.request_approval(
                plan["scene_plan"], auto_approve=auto_approve)
            result["steps"]["scene_plan"]["approved"] = approved
            if not approved:
                return 1, result
            # الجولة 8: الموافقة على الخطة = إنفاق فعلي قادم في
            # Flow — يُخصم الآن من الرصيد المسجَّل ويُختم الوقت
            # (لا خصم قبل الموافقة، ولا خصم في وضع تجريبي).
            # جولة الأنماط: علامة إنجاز تمنع الخصم الثاني عند
            # إعادة التشغيل بعد الموافقة.
            if record_spend_fn is not None:
                spent = plan["scene_plan"]["total_units"]
                result["steps"]["scene_plan"]["spent_units"] = spent
                done = (store.is_done(run_key, "veo_spend_plan")
                        if store is not None else None)
                if done is not None:
                    result["steps"]["scene_plan"]["new_balance"] = \
                        (done.get("result") or {}).get("new_balance")
                    result["steps"]["scene_plan"]["reused"] = True
                else:
                    new_balance = record_spend_fn(spent)
                    _note_veo_spend_in_cfg(cfg, spent)
                    result["steps"]["scene_plan"]["new_balance"] = \
                        new_balance
                    if store is not None:
                        store.mark_done(
                            run_key, "veo_spend_plan",
                            result={"spent_units": spent,
                                    "new_balance": new_balance})
        print("مسار Veo بلا فيديو جاهز — أنتج المشاهد في Google Flow "
              "أولًا ثم أعد الأمر مع --video <الملف>.")
        result["steps"]["produce"] = {"status": "needs-flow",
                                      "reason": plan["path_reason"]}
        return 1, result
    if not plan["video_ready"]:
        if not plan["ready"]:
            print("القصة غير جاهزة: %s" % plan["reason"])
            result["steps"]["produce"] = {"status": "skipped",
                                          "reason": plan["reason"]}
            return 1, result
        # أمان إعادة التشغيل: إنتاج مكتمل سابقًا (علامة +
        # ملف موجود) يُتخطَّى بلا إعادة إنفاق.
        done_produce = (store.is_done(run_key, "produce")
                        if store is not None else None)
        if done_produce is not None and os.path.isfile(video):
            print("1) الإنتاج (%s)… أُعيد استخدام إنتاج سابق (علامة "
                  "إنجاز) بلا إعادة إنفاق" % plan["path"])
            result["steps"]["produce"] = {"status": "reused",
                                          "video": video}
        else:
            print("1) الإنتاج (%s)…" % plan["path"])
            rc = produce_fn(cfg, plan["slug"], plan["project"], video)
            result["steps"]["produce"] = {"status": "done" if rc == 0
                                          else "failed"}
            if rc != 0:
                print("فشل الإنتاج — توقف اليوم")
                return 1, result
            if store is not None:
                store.mark_done(run_key, "produce",
                                result={"video": video})
    else:
        result["steps"]["produce"] = {"status": "ready-video",
                                      "video": video}
    # قرارات صيغة: موسيقى مولّدة محليًا على المدة كلها فقط
    # (بطاقة نهاية المعضلة محذوفة 2026-12-17) قبل فحص الجودة،
    # بعلامة إنجاز
    # تمنع التطبيق المزدوج عند إعادة التشغيل. فشل زينة لا
    # يعطّل النشر: يُسجَّل تحذيرًا ويستمر بأفضل ملف متاح.
    _fmt_cfg = cfg.get("format") if isinstance(cfg, dict) else None
    _source_video = video
    if not (isinstance(_fmt_cfg, dict)
            and _fmt_cfg.get("enabled") is False):
        done_fmt = (store.is_done(run_key, "format_decisions")
                    if store is not None else None)
        fmt_out = os.path.splitext(video)[0] + "-final.mp4"
        if done_fmt is not None and os.path.isfile(fmt_out):
            video = fmt_out
            result["steps"]["format_decisions"] = {
                "output": fmt_out, "reused": True}
        else:
            from lib import format_decisions as _fmt
            fmt_result = _fmt.apply_format_decisions(
                video, fmt_out,
                question=plan.get("question") or "", cfg=cfg)
            result["steps"]["format_decisions"] = fmt_result
            video = fmt_result["output"]
            if store is not None:
                store.mark_done(run_key, "format_decisions",
                                result={"output": video})
    # نسخة تيك توك منفصلة: تُبنى من ملف المصدر بموسيقى فقط
    # وبلا معضلة كالنسخة الأساسية (حذف نهائي لكل المنصات).
    # فشلها تحذير مسجَّل لا يعطّل
    # نشر فيسبوك/يوتيوب، لكنه يظهر صراحة في النتيجة.
    _tiktok_out = os.path.splitext(_source_video)[0] + "-tiktok.mp4"
    try:
        from lib import format_decisions as _fmt2
        _tt_cfg = {"format": dict(_fmt_cfg or {}, end_card=False)}
        _tt = _fmt2.apply_format_decisions(
            _source_video, _tiktok_out, question="", cfg=_tt_cfg)
        if _tt.get("output") != _tiktok_out:
            shutil.copyfile(_tt.get("output") or _source_video,
                            _tiktok_out)
        result["steps"]["tiktok_variant"] = {
            "output": _tiktok_out, "end_card": None,
            "opening_overlay": "",
            "warnings": _tt.get("warnings") or []}
        result["tiktok_video"] = _tiktok_out
        print("   نسخة تيك توك بلا معضلة: %s" % _tiktok_out)
    except Exception as e:  # نسخة جانبية لا تعطّل النشر الأساسي
        result["steps"]["tiktok_variant"] = {
            "output": None, "error": str(e)}
        result["tiktok_video"] = None
        print("⚠️ تعذّرت نسخة تيك توك بلا معضلة: %s" % e)
    print("2) فحص الجودة…")
    check = check_fn(video)
    if not isinstance(check, dict):
        check = {"passed": False, "checks": None,
                 "error": "نتيجة فحص الجودة ليست قاموسًا: %r"
                          % (check,)}
    result["steps"]["check"] = {
        "passed": check.get("passed") is True,
        "checks": check.get("checks"),
    }
    if check.get("error"):
        result["steps"]["check"]["error"] = check["error"]
    print("   %s" % ("كل الفحوصات ناجحة"
                     if check.get("passed") is True
                     else "فشل فحص الجودة"))
    if check.get("passed") is not True:
        return 1, result
    # بوابة هوك مقاسة قبل النشر (2026-12-16، lib.hook_gate):
    # هوك ≤7 كلمات ينتهي ≤2ث، ضربة ثانية تبدأ ≤5ث، لا تمهيد
    # قبل 10ث — من timing.json بجوار الفيديو/المشروع. فشل
    # مقاس يحجب النشر (يُعاد مقطع الافتتاح وحده). غياب
    # timing.json = «غير مقاس» مسجَّل ومطبوع، ويحجب فقط إن
    # ضُبط hook_gate.require_timing صراحةً في الإعداد.
    from lib import hook_gate as _hg
    _hg_cfg = cfg.get("hook_gate") if isinstance(cfg, dict) else None
    _hg_cfg = _hg_cfg if isinstance(_hg_cfg, dict) else {}
    _timing = _hg.find_timing_file(
        video, project=plan.get("project"),
        explicit=_hg_cfg.get("timing_file"))
    gate = _hg.evaluate_file(_timing)
    gate["line"] = _hg.format_report(gate)
    result["steps"]["hook_gate"] = gate
    if _hg_cfg.get("timing_file") and not _timing:
        # مسار صريح في الإعداد لا يشير لملف: غياب مقصود
        # التهيئة لا غياب عابر — يُسجَّل ويُطبع صراحة.
        result["steps"]["timing_file_missing"] = str(
            _hg_cfg.get("timing_file"))
        print("⚠️ timing_file المضبوط في الإعداد غير موجود: %s"
              % _hg_cfg.get("timing_file"))
    result["dilemma_formula"] = _hg.DILEMMA_FORMULA
    print("   %s" % gate["line"])
    if gate["measured"] and not gate["passed"]:
        print("بوابة الهوك لم تُجتز — لا نشر؛ أعد كتابة/تسجيل "
              "مقطع الافتتاح وحده ثم أعد اليوم")
        return 1, result
    if not gate["measured"] and _hg_cfg.get("require_timing") is True:
        print("بوابة الهوك غير مقاسة وrequire_timing مضبوط — "
              "لا نشر بلا timing.json")
        return 1, result
    # فحص بصري يومي (مهارات الفيديو العشر 2026-12-17):
    # مشاهد مربوطة بالسرد + interrupts + أسماء سفلية +
    # readcheck أسفل الصورة + QC — من timing نفسه. أخطاء
    # spec/قراءة تحجب النشر، والفجوات تحذير مسجّل.
    from lib import visual_plan as _vp
    _segs = []
    if _timing and os.path.isfile(_timing):
        try:
            with open(_timing, encoding="utf-8") as _fh:
                _segs = _hg.normalize_segments(json.load(_fh))
        except Exception as e:
            # ملف timing موجود لكنه تالف ≠ غائب: الغياب
            # «غير مقاس» مسجَّل، أما التالف فيُسقط الفحص
            # البصري ومزامنة الكابشن بصمت إن مرّ — حجب صريح.
            result["steps"]["timing_error"] = {
                "path": _timing, "error": str(e)}
            print("ملف timing موجود لكنه غير قابل للقياس "
                  "(%s) — لا نشر بفحص بصري/كابشن غير مقاس: %s"
                  % (_timing, e))
            return 1, result
    _vqc = _vp.daily_visual_qc(
        _segs, note=(plan.get("story") or {}).get("note"),
        title=plan.get("title"))
    result["steps"]["visual_qc"] = _vqc
    print("   %s" % _vqc["detail_ar"])
    for _w in _vqc.get("warnings") or []:
        print("   ⚠️ %s" % _w)
    if _vqc.get("measured") and not _vqc.get("ok"):
        print("الفحص البصري لم يُجتز — لا نشر: %s"
              % "؛ ".join(_vqc.get("errors") or []))
        return 1, result
    # تطبيق أنماط Fouda في الفيديو اليومي (2026-12-17):
    # قص على الإيقاع (bpm/beats من cfg.fouda إن وُجدا،
    # وإلا غير مقاس صريح) + مؤثر كتالوج لكل مشهد +
    # سلسلة صوت محلية ‎-26dB + مطابقة إعداد التصدير
    # بأبعاد الفيديو الفعلية (ffprobe). أخطاء تحجب النشر.
    _fouda_cfg = cfg.get("fouda") if isinstance(cfg, dict) else None
    _fouda_cfg = _fouda_cfg if isinstance(_fouda_cfg, dict) else {}
    try:
        from lib import check as _chk
        _probe = _chk.probe(video)
        if not isinstance(_probe, dict):
            raise ValueError("نتيجة probe ليست قاموسًا: %r"
                             % (_probe,))
    except Exception as e:
        # لا حجب وحده (فحص الجودة قبله هو البوابة)، لكن
        # أبعاد/مدة غير مقاسة تُسجَّل وتُطبع لا تُبتلع.
        _probe = {}
        result["steps"]["probe_error"] = str(e)
        print("⚠️ تعذّر قياس أبعاد/مدة الفيديو (probe): %s" % e)
    _fouda = _vp.daily_fouda_plan(
        _segs, duration=_probe.get("duration"),
        bpm=_fouda_cfg.get("bpm"),
        beats=_fouda_cfg.get("beats"),
        width=_probe.get("width") or None,
        height=_probe.get("height") or None,
        music_db=_fouda_cfg.get("music_db", -26))
    result["steps"]["fouda_plan"] = _fouda
    print("   %s" % _fouda["detail_ar"])
    for _w in _fouda.get("warnings") or []:
        print("   ⚠️ %s" % _w)
    if _fouda.get("measured") and not _fouda.get("ok"):
        print("خطة Fouda لم تُجتز — لا نشر: %s"
              % "؛ ".join(_fouda.get("errors") or []))
        return 1, result
    # حركة Seedance معتمدة (قرار المستخدم 2026-12-18
    # «الحركة حلوة» واعتمادها في الخط اليومي، ينسخ إلغاء
    # 2026-12-17): داخل الكريدت المجاني المشروع فقط
    # (~120/يوم)، ورجوع تلقائي للصور الثابتة عند نفاد
    # الكريدت أو فشل التوليد أو غياب المقطع — النشر لا
    # يتوقف. kenburns/بارالاكس المحلي يبقى ممنوعًا.
    try:
        from lib import seedance_motion as _sm
        _paths = cfg.get("paths") if isinstance(cfg, dict) else None
        _ledger = (_paths.get("motion_ledger")
                   if isinstance(_paths, dict) else None)
        result["steps"]["scene_motion"] = _sm.plan_daily_motion(
            cfg=cfg, clip_path=plan.get("motion_clip"),
            generation_error=plan.get("motion_error"),
            ledger_path=(os.path.expanduser(_ledger)
                         if _ledger else None))
    except Exception as e:  # الحركة لا تعطّل النشر أبدًا
        result["steps"]["scene_motion"] = {
            "mode": "still", "fallback": True,
            "reason": "motion_plan_error",
            "detail_ar": "صور ثابتة — تعذّرت خطة الحركة (%s) "
                         "والرجوع تلقائي" % e}
    print("   %s" % result["steps"]["scene_motion"]["detail_ar"])
    # نظام الحركة المجاني المشروع (2026-12-18): Flow أولًا
    # لخط الربح، Dreamina تجربة لشروطه غير التجارية، HF Wan
    # احتياطي، محلي عند GPU — الملتوي مرفوض بالاسم، والرجوع
    # ثابت عند أي فشل فلا يتعطل النشر.
    try:
        from lib import free_motion as _fm
        result["steps"]["free_motion"] = _fm.plan_free_motion(
            cfg=cfg, clips_needed=3)
    except Exception as e:
        result["steps"]["free_motion"] = {
            "mode": "still", "fallback": True, "paid": False,
            "reason": "free_motion_plan_error",
            "detail_ar": "صور ثابتة — تعذّرت خطة الحركة "
                         "المجانية (%s) والرجوع تلقائي" % e}
    print("   %s" % result["steps"]["free_motion"]["detail_ar"])
    # أنماط Google Vids/Gemini المشروعة (2026-12-19): Flow
    # الأساسي اليومي، Vids احتياطي شهري مؤكد التصدير فعليًا
    # (توليد وتنزيل MP4 بحسابه)، Gemini بلا فيديو مجاني،
    # SynthID لا تُزال، والملتوي مرفوض — فشلها لا يعطّل النشر.
    try:
        from lib import google_vids_patterns as _gv
        result["steps"]["google_vids"] = _gv.plan_google_vids(
            cfg=cfg, clips_needed=3)
    except Exception as e:
        result["steps"]["google_vids"] = {
            "paid": False, "network": False,
            "reason": "google_vids_plan_error",
            "detail_ar": "تعذّرت خطة Google Vids (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]["google_vids"]["detail_ar"])
    # منشورات 19 ديسمبر الثلاثة — أنماط مشروعة من الصفر:
    # Freefall (سريع/كبير، تنفيذ متدفق آمن، أنماط تحكم
    # بموافقة)، SFX Kit (مؤثرات أصلية CC0 بكتالوج بيانات
    # وتزامن فريم تحت الراوي)، AlphaCode الدفاعي (worklist
    # وتغطية وثقة أدلة وبوابة تحقق). المرفوض بالاسم في
    # كل وحدة، وفشل أيٍّ منها لا يعطّل النشر.
    try:
        from lib import freefall_patterns as _ff
        result["steps"]["freefall_patterns"] = (
            _ff.plan_freefall_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["freefall_patterns"] = {
            "paid": False, "network": False,
            "reason": "freefall_patterns_error",
            "detail_ar": "تعذّرت أنماط Freefall (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["freefall_patterns"]["detail_ar"])
    try:
        from lib import sfx_kit as _sfx
        _sfx_events = []
        if _segs:
            _sfx_events.append({
                "event": "hook_hit",
                "time_s": float(_segs[0].get("start") or 0)})
        if len(_segs) > 1:
            _sfx_events.append({
                "event": "scene_transition",
                "time_s": float(_segs[1].get("start") or 0)})
        _sfx_plan = _sfx.plan_for_daily(cfg, _sfx_events)
        _sfx_plan["detail_ar"] = (
            "مؤثرات أصلية CC0: %d إشارة مخططة تحت الراوي "
            "بتزامن فريم، وبوابة رخصة fail-closed، "
            "وغيابها لا يعطّل النشر"
            % len(_sfx_plan.get("cues") or []))
        result["steps"]["sfx_kit"] = _sfx_plan
    except Exception as e:
        result["steps"]["sfx_kit"] = {
            "paid": False, "network": False,
            "reason": "sfx_kit_error",
            "detail_ar": "تعذّرت خطة المؤثرات (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]["sfx_kit"]["detail_ar"])
    try:
        from lib import alphacode_patterns as _ac
        _audit = _ac.daily_audit_plan(
            slot=str(plan.get("slot") or ""),
            title=str(plan.get("title") or ""))
        _audit.pop("session", None)  # كائن حي لا يُحفظ JSON
        _audit["detail_ar"] = (
            "تدقيق دفاعي: %d مهمة مرتبة بالأولوية/الأثر "
            "ومصفوفة تغطية 8 فئات وبوابة تحقق قبل تأكيد "
            "أي عيب، وتقرير ناقص مرفوض"
            % len(_audit.get("worklist") or []))
        result["steps"]["alphacode_audit"] = _audit
    except Exception as e:
        result["steps"]["alphacode_audit"] = {
            "paid": False, "network": False,
            "reason": "alphacode_audit_error",
            "detail_ar": "تعذّرت خطة التدقيق الدفاعي (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["alphacode_audit"]["detail_ar"])
    # أنماط بوت زكا المشروعة من الصفر (2026-12-18): ذاكرة
    # أسلوب محلية من نص اليوم، بحث عميق باستشهاد، إدارة
    # مجموعة بتأكيد، نقاط ضد الإساءة — «بلا قيود» وحصد
    # نقاط الإحالة/الاشتراك والتسجيل بالنيابة مرفوضة،
    # وفشلها لا يعطّل النشر.
    try:
        from lib import zaka_patterns as _zp
        result["steps"]["zaka_patterns"] = _zp.plan_zaka_patterns(
            cfg=cfg, texts=[plan.get("caption"),
                            plan.get("hook"),
                            plan.get("first_comment")])
    except Exception as e:
        result["steps"]["zaka_patterns"] = {
            "paid": False, "network": False,
            "reason": "zaka_patterns_error",
            "detail_ar": "تعذّرت أنماط زكا (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["zaka_patterns"]["detail_ar"])
    # أنماط مصلّح الفيديو من APK خارجي من الصفر (2026-12-29):
    # كشف عطل وخطة حسبه وقبول بعينات لا بمدة، وفشلها لا يعطّل النشر.
    try:
        from lib import videofix_patterns as _vf
        result["steps"]["videofix_patterns"] = (
            _vf.plan_videofix_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["videofix_patterns"] = {
            "paid": False, "network": False,
            "reason": "videofix_patterns_error",
            "detail_ar": "تعذّرت أنماط مصلّح الفيديو (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["videofix_patterns"]["detail_ar"])
    # أنماط ذكاء محلي من منشور Locally Uncensored (2026-12-29):
    # إعداد مرتب وتنزيل مكوّن معلن ونموذج صغير للاختبار ومثبّت
    # ببصمة وسحابة بموافقة مبلغ — بلا تثبيت ولا تنزيل، وفشلها
    # لا يعطّل النشر.
    try:
        from lib import local_ai as _la
        result["steps"]["local_ai_patterns"] = (
            _la.plan_local_ai_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["local_ai_patterns"] = {
            "paid": False, "network": False,
            "reason": "local_ai_patterns_error",
            "detail_ar": "تعذّرت أنماط الذكاء المحلي (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["local_ai_patterns"]["detail_ar"])
    # أنماط Hermes Agent المشروعة من الصفر (2026-12-19):
    # حلقة تعلّم بمسودة مهارة للمراجعة، ذاكرة لقطة بسقوف،
    # بحث جلسات FTS5 محلي، منسّق مهارات بلا حذف — بلا وكيل
    # خارجي بحساباته/كوكيز وبلا تعديل ذاتي صامت، وفشلها
    # لا يعطّل النشر.
    try:
        from lib import hermes_patterns as _hp
        result["steps"]["hermes_patterns"] = (
            _hp.plan_hermes_patterns(
                cfg=cfg, title=str(plan.get("title") or "")))
    except Exception as e:
        result["steps"]["hermes_patterns"] = {
            "paid": False, "network": False,
            "reason": "hermes_patterns_error",
            "detail_ar": "تعذّرت أنماط Hermes (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["hermes_patterns"]["detail_ar"])
    # حارس ادعاءات التوكن والحسابات (2026-12-19): تدقيق
    # ادعاءات «حسابات لا محدودة/مليارات توكنز»، فرز سبام
    # أكواد التعليقات، ميزانية رصيد شرعي — الحصد والتسجيل
    # التلقائي وأكواد الدعوة مرفوضة، وفشله لا يعطّل النشر.
    try:
        from lib import token_claim_guard as _tg
        result["steps"]["token_claim_guard"] = (
            _tg.plan_token_claim_guard(cfg=cfg))
    except Exception as e:
        result["steps"]["token_claim_guard"] = {
            "paid": False, "network": False,
            "reason": "token_claim_guard_error",
            "detail_ar": "تعذّر حارس ادعاءات التوكن (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["token_claim_guard"]["detail_ar"])
    # فحص يومي وإصلاح آمن (2026-12-20): أنماط Renovate/
    # Dependabot/Semgrep/Ruff من الصفر — فحص مجدول مجمّع،
    # ميكانيكي آمن تلقائيًا، عيب كود مسودة بCI أخضر،
    # ومحجوب لقراره. بلا بوت خارجي وبلا دمج تلقائي،
    # وفشله لا يعطّل النشر.
    try:
        from lib import daily_health as _dh
        result["steps"]["daily_health"] = (
            _dh.plan_daily_health(cfg=cfg))
    except Exception as e:
        result["steps"]["daily_health"] = {
            "paid": False, "network": False,
            "reason": "daily_health_error",
            "detail_ar": "تعذّر الفحص اليومي (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["daily_health"]["detail_ar"])
    # تحسين ذاتي يومي (2026-12-21): تركيز واحد من أضعف
    # بُعد مقاس، مرشح واحد كحد أقصى بتحسن صارم على مهام
    # محتجزة، اعتماد محلي فقط وبلا دفع تلقائي. التنفيذ
    # في تشغيل 06:30 اليومي، وفشل الخطة لا يعطّل النشر.
    # تدقيق 29 ديسمبر 2026: الاستدعاء الأعمى القديم بلا
    # مدخلات أُزيل — صفوف المواعيد من سجل الجاهزية/النشر
    # المتاح ومقاييس/مرشحون cfg إن وُجدوا، بلا اختراع؛
    # ومصادرها تُسجَّل خارج steps لعقد شكلها.
    try:
        from lib import self_improvement as _si
        _si_kwargs, _si_sources = _self_improvement_inputs(
            cfg, runs_dir)
        result["self_improvement_inputs"] = _si_sources
        result["steps"]["self_improvement"] = (
            _si.plan_self_improvement(cfg=cfg, **_si_kwargs))
    except Exception as e:
        result["steps"]["self_improvement"] = {
            "paid": False, "network": False,
            "reason": "self_improvement_error",
            "detail_ar": "تعذّرت خطة التحسين الذاتي (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["self_improvement"]["detail_ar"])
    # إنذار مخزون تسجيل عمر (2026-12-23): في 22 ديسمبر
    # فاتت مواعيد القصص الثلاثة لمخزون فارغ (0/6) واكتشف
    # كل موعد الفراغ عند وقته؛ الإنذار في خطة اليوم قبل
    # أول موعد ويسمّي أصغر خطوة تالية، وفشله لا يعطّل
    # النشر ولا يغيّر قاعدة عمر الأصلي فقط.
    try:
        from lib import omar_voice as _ov
        _stock = _ov.latest_batch_status()
        if _stock is None:
            result["steps"]["omar_stock"] = {
                "paid": False, "network": False,
                "level": "unknown",
                "detail_ar": "لا حزمة تسجيل عمر بعد — "
                             "المخزون غير مقاس"}
        else:
            result["steps"]["omar_stock"] = {
                "paid": False, "network": False,
                "level": _stock["alert"]["level"],
                "ready_count": _stock["alert"]["ready_count"],
                "days_cover": _stock["alert"]["days_cover"],
                "next_missing": _stock["alert"]["next_missing"],
                "detail_ar": _stock["detail_ar"]}
    except Exception as e:
        result["steps"]["omar_stock"] = {
            "paid": False, "network": False,
            "level": "unknown",
            "detail_ar": "تعذّر فحص مخزون تسجيل عمر (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]["omar_stock"]["detail_ar"])
    # جسر مشاريع صناعة الفيديو (2026-12-20): سجل شامل
    # بكل فئات المشاريع، كل مشروع بمسار مشروع ومستهلك
    # فعلي، واختيار أساسي/احتياطي لكل احتياج يومي —
    # بلا كوكيز وبلا مدفوع بلا موافقة، وفشله لا يعطّل
    # النشر.
    try:
        from lib import video_projects_bridge as _vpb
        result["steps"]["video_projects_bridge"] = (
            _vpb.plan_video_projects_bridge(cfg=cfg))
    except Exception as e:
        result["steps"]["video_projects_bridge"] = {
            "paid": False, "network": False,
            "reason": "video_projects_bridge_error",
            "detail_ar": "تعذّر جسر مشاريع الفيديو (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["video_projects_bridge"]["detail_ar"])
    # ربط Gemini بـMuse (2026-12-20): موصّل رسمي بمفتاح
    # خزنة أصلًا، 7 قدرات بموجّه وبوابة مبلغ — بلا لصق
    # مفتاح وبلا أكواد إحالة، وفشله لا يعطّل النشر.
    try:
        from lib import gemini_bridge_patterns as _gb
        result["steps"]["gemini_bridge"] = (
            _gb.plan_gemini_bridge(cfg=cfg))
    except Exception as e:
        result["steps"]["gemini_bridge"] = {
            "paid": False, "network": False,
            "reason": "gemini_bridge_error",
            "detail_ar": "تعذّر ربط Gemini (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["gemini_bridge"]["detail_ar"])
    # قمع ربح يوتيوب (2026-12-20): عتبة فبراير 2027
    # المضاعفة متحقق منها رسميًا؛ شورت للمشتركين مربوط
    # بطويل للساعات وفيديو بحث بسؤال واحد — فشله لا
    # يعطّل النشر.
    try:
        from lib import ypp_funnel_patterns as _yf
        result["steps"]["ypp_funnel"] = (
            _yf.plan_ypp_funnel(cfg=cfg))
    except Exception as e:
        result["steps"]["ypp_funnel"] = {
            "paid": False, "network": False,
            "reason": "ypp_funnel_error",
            "detail_ar": "تعذّر قمع يوتيوب (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["ypp_funnel"]["detail_ar"])
    # أنماط الحواس المحلية (2026-12-24): جرد YOLO/OCR/
    # Whisper/VAD/CosyVoice/Piper وبوابات ترخيص وخصوصية
    # ونص صورة وVAD طاقة من الصفر — فشلها لا يعطّل النشر.
    try:
        from lib import senses_patterns as _sp
        result["steps"]["senses_patterns"] = _sp.plan_senses(cfg=cfg)
    except Exception as e:
        result["steps"]["senses_patterns"] = {
            "paid": False, "network": False,
            "reason": "senses_patterns_error",
            "detail_ar": "تعذّرت خطة الحواس (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["senses_patterns"]["detail_ar"])
    # أنماط روابط 24 ديسمبر (موشن/MoneyPrinter/Chartavia):
    # بوابات من الصفر، فشلها لا يعطّل النشر.
    try:
        from lib import motion_direction as _md
        result["steps"]["motion_direction"] = (
            _md.motion_direction_plan(cfg=cfg))
    except Exception as e:
        result["steps"]["motion_direction"] = {
            "paid": False, "network": False,
            "reason": "motion_direction_error",
            "detail_ar": "تعذّرت خطة إخراج الحركة (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["motion_direction"]["detail_ar"])
    try:
        from lib import moneyprinter_patterns as _mp
        result["steps"]["moneyprinter_patterns"] = (
            _mp.plan_moneyprinter_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["moneyprinter_patterns"] = {
            "paid": False, "network": False,
            "reason": "moneyprinter_patterns_error",
            "detail_ar": "تعذّرت خطة خط الكلمة (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s"
          % result["steps"]["moneyprinter_patterns"]["detail_ar"])
    try:
        from lib import chartavia_patterns as _ch
        result["steps"]["chartavia_patterns"] = (
            _ch.plan_chartavia_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["chartavia_patterns"] = {
            "paid": False, "network": False,
            "reason": "chartavia_patterns_error",
            "detail_ar": "تعذّرت خطة تدقيق المجاني (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s"
          % result["steps"]["chartavia_patterns"]["detail_ar"])
    # أنماط Reelzatk (منشور 24 ديسمبر 2026): مقارنة مسار
    # مباشر مقابل وسيط بمعادلة التوكن وبوابة BYOK من
    # الصفر، بلا شبكة ولا دفع، وفشلها لا يعطّل النشر.
    try:
        from lib import reelzatk_patterns as _rz
        result["steps"]["reelzatk_patterns"] = (
            _rz.plan_reelzatk_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["reelzatk_patterns"] = {
            "paid": False, "network": False,
            "reason": "reelzatk_patterns_error",
            "detail_ar": "تعذّرت خطة مقارنة المسارات (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["reelzatk_patterns"]["detail_ar"])
    # أنماط بوابة نماذج بمفتاح واحد (منشور Arena API
    # 24 ديسمبر 2026): بوابات انضباط من الصفر، لا حساب
    # ولا استدعاء تلقائي، وفشلها لا يعطّل النشر.
    try:
        from lib import model_gateway_patterns as _mg
        result["steps"]["model_gateway_patterns"] = (
            _mg.plan_model_gateway_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["model_gateway_patterns"] = {
            "paid": False, "network": False,
            "reason": "model_gateway_patterns_error",
            "detail_ar": "تعذّرت خطة بوابة النماذج (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s"
          % result["steps"]["model_gateway_patterns"]["detail_ar"])
    # أنماط ضغط السياق (منشور RTK/Headroom 25 ديسمبر
    # 2026): توجيه بلا ضغط مزدوج وJSON يبقي الحرج ومكسب
    # صادق بالتخفيف، بلا تثبيت ولا خطاف، وفشلها لا
    # يعطّل النشر.
    try:
        from lib import context_compress_patterns as _cc
        result["steps"]["context_compress_patterns"] = (
            _cc.plan_context_compress_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["context_compress_patterns"] = {
            "paid": False, "network": False,
            "reason": "context_compress_patterns_error",
            "detail_ar": "تعذّرت خطة ضغط السياق (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["context_compress_patterns"]["detail_ar"])
    # أنماط Open Ultron (منشور 24 ديسمبر 2026): بوابة
    # أتمتة واجهة فشل مغلق وإدراك بالأسماء وأوامر فورية
    # ومستمع واحد وذاكرة بلا أسرار من الصفر، بلا تثبيت
    # APK ولا وصولية على حساباته، وفشلها لا يعطّل النشر.
    try:
        from lib import ultron_patterns as _ul
        result["steps"]["ultron_patterns"] = (
            _ul.plan_ultron_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["ultron_patterns"] = {
            "paid": False, "network": False,
            "reason": "ultron_patterns_error",
            "detail_ar": "تعذّرت خطة بوابة الأتمتة (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["ultron_patterns"]["detail_ar"])
    # أنماط توجيه الصوت (ريل Gemini بالعامية 25 ديسمبر
    # 2026): ورقة توجيه منفصلة ومساعدة نطق وبوابة تمنع
    # استبدال عمر، بلا توليد ولا شبكة، وفشلها لا يعطّل
    # النشر.
    try:
        from lib import tts_direction_patterns as _td
        result["steps"]["tts_direction_patterns"] = (
            _td.plan_tts_direction_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["tts_direction_patterns"] = {
            "paid": False, "network": False,
            "reason": "tts_direction_patterns_error",
            "detail_ar": "تعذّرت خطة توجيه الصوت (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["tts_direction_patterns"]["detail_ar"])
    # أنماط سلسلة ترحيل الوكلاء (منشور Link 25 ديسمبر
    # 2026): جرد قفزات وموافقة محفوظة للمستخدم وحده
    # وحلقة اختبار مضبوط، بلا تحكم في جهاز ولا تجاوز
    # بطاقة موافقة، وفشلها لا يعطّل النشر.
    try:
        from lib import link_relay_patterns as _lr
        result["steps"]["link_relay_patterns"] = (
            _lr.plan_link_relay_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["link_relay_patterns"] = {
            "paid": False, "network": False,
            "reason": "link_relay_patterns_error",
            "detail_ar": "تعذّرت خطة سلسلة الترحيل (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["link_relay_patterns"]["detail_ar"])
    # أنماط نموذج هاتف محلي (منشور DeepSeek 4B
    # 25 ديسمبر 2026): نسب واسم صادق واختيار تكميم
    # بجهاز وبوابة إزالة رقابة، بلا تنزيل نموذج،
    # وفشلها لا يعطّل النشر.
    try:
        from lib import phone_model_patterns as _pm
        result["steps"]["phone_model_patterns"] = (
            _pm.plan_phone_model_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["phone_model_patterns"] = {
            "paid": False, "network": False,
            "reason": "phone_model_patterns_error",
            "detail_ar": "تعذّرت خطة نموذج الهاتف (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["phone_model_patterns"]["detail_ar"])
    # أنماط وكيل بهوية خاصة (منشور Cue 25 ديسمبر
    # 2026): هوية منفصلة محدودة وتدقيق مجاني
    # بمكوّناته وعمل خلفي بموافقة، بلا تسجيل باسمه
    # ولا كود إحالة، وفشلها لا يعطّل النشر.
    try:
        from lib import cue_agent_patterns as _ca
        result["steps"]["cue_agent_patterns"] = (
            _ca.plan_cue_agent_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["cue_agent_patterns"] = {
            "paid": False, "network": False,
            "reason": "cue_agent_patterns_error",
            "detail_ar": "تعذّرت خطة وكيل الهوية (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["cue_agent_patterns"]["detail_ar"])
    # أنماط توليد فيديو Vivix (منشور 25 ديسمبر
    # 2026): رصيد بثوانيه وانتهائه وعملتان منفصلتان
    # وتكلفة شاملة المراجع، بلا تسجيل باسمه ولا صوت
    # مولّد بديل عن عمر، وفشلها لا يعطّل النشر.
    try:
        from lib import vivix_patterns as _vv
        result["steps"]["vivix_patterns"] = (
            _vv.plan_vivix_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["vivix_patterns"] = {
            "paid": False, "network": False,
            "reason": "vivix_patterns_error",
            "detail_ar": "تعذّرت خطة Vivix (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["vivix_patterns"]["detail_ar"])
    # أنماط وكلاء ADK ولغة Blood (منشوران 25 ديسمبر
    # 2026): بوابات وكلاء واختبار تزايدي، بلا تسجيل
    # باسمه ولا تثبيت، وفشلهما لا يعطّل النشر.
    try:
        from lib import adk_agent_patterns as _adk
        result["steps"]["adk_agent_patterns"] = (
            _adk.plan_adk_agent_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["adk_agent_patterns"] = {
            "paid": False, "network": False,
            "reason": "adk_agent_patterns_error",
            "detail_ar": "تعذّرت خطة وكلاء ADK (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["adk_agent_patterns"]["detail_ar"])
    try:
        from lib import blood_patterns as _bl
        result["steps"]["blood_patterns"] = (
            _bl.plan_blood_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["blood_patterns"] = {
            "paid": False, "network": False,
            "reason": "blood_patterns_error",
            "detail_ar": "تعذّرت خطة Blood (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["blood_patterns"]["detail_ar"])
    # أنماط تصميم واجهة (منشور 25 ديسمبر 2026): موجز
    # ونظام واحد وتباين مقاس وRTL، بلا تثبيت مهارة
    # خارجية، وفشلها لا يعطّل النشر.
    try:
        from lib import ui_design_patterns as _ud
        result["steps"]["ui_design_patterns"] = (
            _ud.plan_ui_design_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["ui_design_patterns"] = {
            "paid": False, "network": False,
            "reason": "ui_design_patterns_error",
            "detail_ar": "تعذّرت خطة تصميم الواجهة (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["ui_design_patterns"]["detail_ar"])
    # أنماط تفكيك فيديو مرجعي rea-video (منشور 25 ديسمبر
    # 2026): مشاهَد منفصل عن مستنتَج وملخص طبقي وإعادة
    # بأصولنا، بلا تثبيت ولا تقليد مواد، وفشلها لا يعطّل.
    try:
        from lib import rea_video_patterns as _rv
        result["steps"]["rea_video_patterns"] = (
            _rv.plan_rea_video_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["rea_video_patterns"] = {
            "paid": False, "network": False,
            "reason": "rea_video_patterns_error",
            "detail_ar": "تعذّرت خطة تفكيك المرجع (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["rea_video_patterns"]["detail_ar"])
    # أنماط كتالوج فيديو كود opus (رابط 25 ديسمبر 2026):
    # نسب وحقوق منفصلة وحقائق مقفلة وثابت قبل الرندر،
    # بلا نسخ برومبتات/وسائط، وفشلها لا يعطّل النشر.
    try:
        from lib import opus_video_patterns as _ov
        result["steps"]["opus_video_patterns"] = (
            _ov.plan_opus_video_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["opus_video_patterns"] = {
            "paid": False, "network": False,
            "reason": "opus_video_patterns_error",
            "detail_ar": "تعذّرت خطة كتالوج فيديو الكود "
                         "(%s) والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["opus_video_patterns"]["detail_ar"])
    # أنماط دليل برومبتات Google الرسمي (منشور 24 ديسمبر
    # 2026): مصدر مؤرخ وقالب بمكوّنات وفحص مصدر وسائط،
    # بلا أكواد تعليقات، وفشلها لا يعطّل النشر.
    try:
        from lib import google_guide_patterns as _gg
        result["steps"]["google_guide_patterns"] = (
            _gg.plan_google_guide_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["google_guide_patterns"] = {
            "paid": False, "network": False,
            "reason": "google_guide_patterns_error",
            "detail_ar": "تعذّرت خطة دليل البرومبتات (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["google_guide_patterns"]["detail_ar"])
    # أنماط مسلسل AI متسلسل (منشور 24 ديسمبر 2026):
    # ادعاء «100 حلقة ببلاش» بوحدات كريدت/صلاحية/علامة/
    # ترخيص أو «لم أتحقق»، إفصاح وأصالة قبل نشر مولّد،
    # بلا تعليق طُعم ولا صوت بديل عن عمر، وفشلها لا
    # يعطّل النشر.
    try:
        from lib import ai_series_patterns as _ais
        result["steps"]["ai_series_patterns"] = (
            _ais.plan_ai_series_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["ai_series_patterns"] = {
            "paid": False, "network": False,
            "reason": "ai_series_patterns_error",
            "detail_ar": "تعذّرت خطة مسلسل AI (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["ai_series_patterns"]["detail_ar"])
    # أنماط فرصة كلمة يوتيوب (منشور 25 ديسمبر 2026):
    # درجة شفافة بمدخلات مسمّاة، بلا تثبيت إضافة وبلا
    # كشط، وفشلها لا يعطّل النشر.
    try:
        from lib import yt_opportunity_patterns as _yo
        result["steps"]["yt_opportunity_patterns"] = (
            _yo.plan_yt_opportunity_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["yt_opportunity_patterns"] = {
            "paid": False, "network": False,
            "reason": "yt_opportunity_patterns_error",
            "detail_ar": "تعذّرت خطة فرصة الكلمة (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["yt_opportunity_patterns"]["detail_ar"])
    # أنماط رابط وكيل آمن PCP (منشور 26 ديسمبر 2026):
    # قراءة افتراضيًا وكتابة معلّقة بموافقة داخل التطبيق
    # وتوكن قابل للإلغاء ومحلي فقط، وفشلها لا يعطّل النشر.
    try:
        from lib import pcp_link_patterns as _pcp
        result["steps"]["pcp_link_patterns"] = (
            _pcp.plan_pcp_link_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["pcp_link_patterns"] = {
            "paid": False, "network": False,
            "reason": "pcp_link_patterns_error",
            "detail_ar": "تعذّرت خطة رابط الوكيل (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["pcp_link_patterns"]["detail_ar"])
    # أنماط تطبيق كسب/استطلاعات (26 ديسمبر 2026، بند 89):
    # بوابة ادعاء فشلًا مغلقًا قبل أي توصية، وإجابة صاحب
    # الحساب وحده، وفشلها لا يعطّل النشر.
    try:
        from lib import earn_app_patterns as _earn
        result["steps"]["earn_app_patterns"] = (
            _earn.plan_earn_app_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["earn_app_patterns"] = {
            "paid": False, "network": False,
            "reason": "earn_app_patterns_error",
            "detail_ar": "تعذّرت خطة تطبيق الكسب (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["earn_app_patterns"]["detail_ar"])
    # أنماط استوديو 13 مشروعًا (منشور 26 ديسمبر 2026،
    # بند 94): رقم كتالوج بنسبته وترخيص بفئته ومهارة وكيل
    # بصلاحياتها ومؤثر أصلي أسفل الصورة، وفشلها لا يعطّل.
    try:
        from lib import video_studio13_patterns as _vs13
        result["steps"]["video_studio13_patterns"] = (
            _vs13.plan_video_studio13_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["video_studio13_patterns"] = {
            "paid": False, "network": False,
            "reason": "video_studio13_patterns_error",
            "detail_ar": "تعذّرت خطة استوديو الـ13 (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["video_studio13_patterns"]
          ["detail_ar"])
    # أنماط استوديو MCP (26 ديسمبر 2026، بند 92):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import mcp_studio_patterns as _mcp
        result["steps"]["mcp_studio_patterns"] = (
            _mcp.plan_mcp_studio_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["mcp_studio_patterns"] = {
            "paid": False, "network": False,
            "reason": "mcp_studio_patterns_error",
            "detail_ar": "تعذّرت خطة استوديو MCP (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["mcp_studio_patterns"]["detail_ar"])
    # أنماط انحدار القناة (26 ديسمبر 2026، بند 93):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import channel_decline_patterns as _decline
        result["steps"]["channel_decline_patterns"] = (
            _decline.plan_channel_decline_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["channel_decline_patterns"] = {
            "paid": False, "network": False,
            "reason": "channel_decline_patterns_error",
            "detail_ar": "تعذّرت خطة انحدار القناة (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["channel_decline_patterns"]["detail_ar"])
    # أنماط النموذج المفتوح (26 ديسمبر 2026، بند 95):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import open_model_patterns as _om
        result["steps"]["open_model_patterns"] = (
            _om.plan_open_model_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["open_model_patterns"] = {
            "paid": False, "network": False,
            "reason": "open_model_patterns_error",
            "detail_ar": "تعذّرت خطة النموذج المفتوح (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["open_model_patterns"]["detail_ar"])
    # أنماط مونتاج الريلز (26 ديسمبر 2026، بند 96):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import claude_reel_patterns as _reel
        result["steps"]["claude_reel_patterns"] = (
            _reel.plan_claude_reel_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["claude_reel_patterns"] = {
            "paid": False, "network": False,
            "reason": "claude_reel_patterns_error",
            "detail_ar": "تعذّرت خطة مونتاج الريلز (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["claude_reel_patterns"]["detail_ar"])
    # أنماط موجة مهارات الوكيل (26 ديسمبر 2026، بند 97):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import agent_skills_wave_patterns as _wave
        result["steps"]["agent_skills_wave_patterns"] = (
            _wave.plan_agent_skills_wave_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["agent_skills_wave_patterns"] = {
            "paid": False, "network": False,
            "reason": "agent_skills_wave_patterns_error",
            "detail_ar": "تعذّرت خطة موجة مهارات الوكيل (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["agent_skills_wave_patterns"]
          ["detail_ar"])
    # أنماط منصة فيديو باللهجة (27 ديسمبر 2026، بند 98):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import dialect_video_platform_patterns as _dialect
        result["steps"]["dialect_video_platform_patterns"] = (
            _dialect.plan_dialect_video_platform_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["dialect_video_platform_patterns"] = {
            "paid": False, "network": False,
            "reason": "dialect_video_platform_patterns_error",
            "detail_ar": "تعذّرت خطة منصة فيديو باللهجة (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["dialect_video_platform_patterns"]
          ["detail_ar"])
    # أنماط فيديو واي (1 يناير 2027، بند 113):
    # موصولة بلا أمر جديد، وفشلها لا يعطّل النشر.
    try:
        from lib import video_way_patterns as _vway
        result["steps"]["video_way_patterns"] = (
            _vway.plan_video_way_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["video_way_patterns"] = {
            "paid": False, "network": False,
            "reason": "video_way_patterns_error",
            "detail_ar": "تعذّرت خطة فيديو واي (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s"
          % result["steps"]["video_way_patterns"]
          ["detail_ar"])
    # اختيار تلقائي للمهارات/المشروعات + بوابة تقييم قبل
    # النشر (2026-12-24، أمر المستخدم): يختار بنفسه من الجرد
    # الحقيقي ويقيّم فشلًا مغلقًا — فشله لا يعطّل النشر.
    try:
        from lib import auto_select as _as
        result["steps"]["auto_select"] = _as.plan_auto_select(cfg=cfg)
    except Exception as e:
        result["steps"]["auto_select"] = {
            "paid": False, "network": False,
            "reason": "auto_select_error",
            "detail_ar": "تعذّر الاختيار التلقائي (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]["auto_select"]["detail_ar"])
    # أنماط RustXNG المشروعة (2026-12-20): بحث تجميعي
    # بأهم 5 نتائج وشرح درجة، قراءة روابط الجلسة فقط،
    # Markdown بسقف حمولة، وأدلة مستقلة — AGPL أنماط
    # فقط بلا نسخ كود، وفشلها لا يعطّل النشر.
    try:
        from lib import rustxng_patterns as _rx
        result["steps"]["rustxng_patterns"] = (
            _rx.plan_rustxng_patterns(
                cfg=cfg, title=str(plan.get("title") or "")))
    except Exception as e:
        result["steps"]["rustxng_patterns"] = {
            "paid": False, "network": False,
            "reason": "rustxng_patterns_error",
            "detail_ar": "تعذّرت أنماط RustXNG (%s) والنشر "
                         "لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["rustxng_patterns"]["detail_ar"])
    # أنماط Muse-Glimmer (2026-12-21): سلم تكميم بجودة
    # مقاسة ومخطط ملاءمة جهاز ومكونات منفصلة وبوابتا
    # عربية غير مقاسة واستخدام مشروع — أوزان لا تُنزَّل
    # تلقائيًا، وفشلها لا يعطّل النشر.
    try:
        from lib import muse_glimmer_patterns as _mg
        result["steps"]["muse_glimmer_patterns"] = (
            _mg.plan_muse_glimmer_patterns(cfg=cfg))
    except Exception as e:
        result["steps"]["muse_glimmer_patterns"] = {
            "paid": False, "network": False,
            "reason": "muse_glimmer_patterns_error",
            "detail_ar": "تعذّرت أنماط Muse-Glimmer (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["muse_glimmer_patterns"]["detail_ar"])
    # أنماط Higgsfield (2026-12-21): مكتبة حركات كاميرا
    # كوسوم برومبت ومخرج نبضات واتساق ستة محاور بأصول
    # مجمّدة — الأداة مدفوعة والمجاني بعلامة وغير تجاري
    # فلا تدخل خط الربح، وفشلها لا يعطّل النشر.
    try:
        from lib import higgsfield_patterns as _hf
        result["steps"]["higgsfield_patterns"] = (
            _hf.plan_higgsfield_patterns(
                cfg=cfg,
                title=str(plan.get("title") or "")))
    except Exception as e:
        result["steps"]["higgsfield_patterns"] = {
            "paid": False, "network": False,
            "reason": "higgsfield_patterns_error",
            "detail_ar": "تعذّرت أنماط Higgsfield (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["higgsfield_patterns"]["detail_ar"])
    # منصة تنسيق الوكلاء داخل الاستوديو (2026-12-21،
    # بأمر «نفذ هذه المنصة داخل الاستوديو»): غرفة إنتاج
    # بستة أدوار وجدولة بتبعيات وتسليم بعقود وبوابات
    # موافقة — حسابات المنصات غير مربوطة والربط بدخول
    # المستخدم الرسمي فقط، وفشلها لا يعطّل النشر.
    try:
        from lib import botark_patterns as _ba
        result["steps"]["botark_patterns"] = (
            _ba.plan_botark_patterns(
                cfg=cfg,
                title=str(plan.get("title") or "")))
    except Exception as e:
        result["steps"]["botark_patterns"] = {
            "paid": False, "network": False,
            "reason": "botark_patterns_error",
            "detail_ar": "تعذّرت منصة التنسيق (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["botark_patterns"]["detail_ar"])
    # فيلم متحرك زي الأفلام (2026-12-21): يعاد بناء
    # سيناريو اللقطات من عبارات السرد المقاسة نفسها،
    # وتُفحص المقاطع المستلمة وتغطية الحركة؛ الغائب
    # رجوع ثابت صريح وفشل الخطة لا يعطّل النشر.
    try:
        from lib import cinematic_animation as _ca
        _cinematic_clips = plan.get("cinematic_clips")
        if not _cinematic_clips and plan.get("motion_clip"):
            _cinematic_clips = [plan.get("motion_clip")]
        result["steps"]["cinematic_animation"] = (
            _ca.plan_cinematic_animation(
                cfg=cfg,
                title=str(plan.get("title") or ""),
                slot=str(plan.get("slot") or "evening"),
                segments=_segs,
                scene_plan=plan.get("scene_plan"),
                duration=_probe.get("duration"),
                clip_paths=_cinematic_clips))
    except Exception as e:
        result["steps"]["cinematic_animation"] = {
            "paid": False, "network": False,
            "mode": "still", "fallback": True,
            "reason": "cinematic_animation_plan_error",
            "detail_ar": "تعذّرت خطة الفيلم المتحرك (%s) "
                         "والنشر لا يتوقف" % e}
    print("   %s" % result["steps"]
          ["cinematic_animation"]["detail_ar"])
    # أنماط النمو في الفيديو اليومي (2026-12-17): قاموس
    # نطق على نص السرد، وسم قمع كتب/مدونة، سجل أنواع
    # جمل الافتتاح لربط الاحتفاظ لاحقًا، وبنك أسئلة فارغ
    # صريح حتى تعليقات حقيقية — تحذيرات مسجلة لا حجب،
    # عدا حضور صيغة المعضلة المحذوفة في الكابشن.
    # فحص المعضلة مستقل قبل أي نمط مساعِد (fail-closed):
    # فشل growth_kit لا يجوز أن يمرّر فيديو بلا فحص معضلة —
    # كان الاستثناء يضبط dilemma_absent=True صامتًا.
    _caption_all = " ".join(t for t in (
        plan.get("title"), plan.get("hook"),
        plan.get("caption"), plan.get("first_comment"),
        plan.get("youtube_description")) if t)
    # المنطوق نفسه سطح نشر: معضلة في نص السرد المقاس تحجب
    # كالكابشن تمامًا.
    _spoken_all = " ".join(
        s.get("text") or "" for s in _segs)
    _dilemma_present = (dilemma_present(_caption_all)
                        or dilemma_present(_spoken_all))
    result["steps"]["dilemma_check"] = {
        "absent": not _dilemma_present,
        "surfaces": ["title", "hook", "caption",
                     "first_comment", "youtube_description",
                     "spoken_timing"]}
    try:
        from lib import growth_kit as _gk
        _script_text = " ".join(
            s.get("text") or "" for s in _segs) or (
            (plan.get("story") or {}).get("note") or "")
        _pron = (_gk.pronounce_check(_script_text)
                 if _script_text.strip() else
                 {"applied": [], "suspects": [],
                  "note": "لا نص سرد لفحص النطق"})
        _kinds = []
        for _i, _s in enumerate(_segs[:4]):
            _txt = _s.get("text") or ""
            _kinds.append({
                "kind": ("hook" if _i == 0 else
                         "second_beat" if _i == 1 else
                         "escalation" if "؟" in _txt
                         else "other"),
                "start_s": _s.get("start")})
        _narr_cfg = cfg.get("narration") if isinstance(cfg, dict) else None
        _voice = (_narr_cfg.get("voice")
                  if isinstance(_narr_cfg, dict) else "piper")
        _growth = {
            "pronounce": {"applied": _pron["applied"],
                          "suspects": _pron["suspects"]},
            "funnel_tag": _gk.funnel_tag(
                plan.get("title") or "قصة", "facebook",
                time.strftime("%Y-%m-%d")),
            "retention_record": {
                "video": video, "retention_pct": None,
                "sentences": _kinds,
                "note": "يُستكمل الاحتفاظ بعد النشر ثم "
                        "retention-link"},
            "question_bank": _gk.question_bank([]),
            "viral_alert": {"measured": False,
                            "note": "يُقاس بعد النشر من "
                                    "سرعة المشاهدات"},
            "dilemma_absent": not _dilemma_present,
            # عبارات السرد المقاسة هي عبارات الكابشن، وخانات
            # المشاهد تبدأ مع عباراتها (صور ثابتة) — فيُقاس
            # الكابشن والثبات ومزامنة المشهد مع الصوت فعلًا
            # بدل بقائها «غير مقاسة» في الخط اليومي.
            "video_improvement_audit": _gk.video_improvement_audit(
                _segs, captions=_segs,
                scenes=[{"start": s.get("start"),
                         "end": s.get("end"),
                         "motion": (result["steps"]["scene_motion"]
                                    .get("mode") or "still")}
                         for s in _segs],
                probe=_probe,
                voice=_voice,
                caption_text=_caption_all)}
    except Exception as e:  # أنماط مساعِدة لا تعطّل النشر
        # dilemma_absent من الفحص المستقل أعلاه — لا True
        # افتراضية عند الفشل (fail-closed).
        _growth = {"error": str(e),
                   "dilemma_absent": not _dilemma_present}
        print("⚠️ تعذّرت أنماط النمو المساعِدة: %s" % e)
    result["steps"]["growth_patterns"] = _growth
    _audit = _growth.get("video_improvement_audit") or {}
    if _audit.get("detail_ar"):
        print("   %s" % _audit["detail_ar"])
        for _w in _audit.get("warnings") or []:
            print("   ⚠️ %s — %s" % (_w.get("detail_ar"),
                                      _w.get("action_ar")))
    print("   أنماط نمو: نطق %d مطبق/%d مشكوك، وسم قمع %s"
          % (len((_growth.get("pronounce") or {})
                 .get("applied") or []),
             len((_growth.get("pronounce") or {})
                 .get("suspects") or []),
             _growth.get("funnel_tag", "—")))
    # أنماط Flow من التحليل الساكن (2026-12-17): برومبتات
    # مفحوصة وبناء مشاهد وميزانية أرصدة وبوابة تأكيد —
    # محليًا بصور ثابتة فالأرصدة صفر ولا إنفاق بلا تأكيد.
    try:
        from lib import flow_look as _fl
        _flow = _fl.daily_flow_plan(_segs, title=plan.get("title"))
    except Exception as e:  # خطة مساعِدة لا تعطّل النشر
        _flow = {"measured": False, "ok": None, "error": str(e),
                 "detail_ar": "خطة Flow غير مقاسة: %s" % e}
    result["steps"]["flow_plan"] = _flow
    print("   %s" % _flow["detail_ar"])
    if _dilemma_present:
        print("صيغة المعضلة المحذوفة حاضرة في أحد أسطح "
              "النشر — لا نشر")
        return 1, result
    # فحص تشابه/حقوق قبل النشر (2026-12-13): عنوان+كابشن+
    # ملاحظة القصة ضد مدونة منشوراتنا (ملف الطابور من cfg
    # أو الافتراضي) مع استبعاد القصة نفسها — تحذير مسجّل
    # ومطبوع عند تطابق عالٍ، لا بوابة (إعادة مقصودة ممكنة
    # بقرار)، ولا ادعاء فحص محتوى الغير.
    try:
        from lib import similarity_guard as _sim
        _queue = (cfg["paths"].get("queue_file")
                  if isinstance(cfg, dict)
                  and isinstance(cfg.get("paths"), dict) else None)
        _candidate = "\n".join(t for t in (
            plan.get("title"),
            (plan.get("story") or {}).get("note"),
            plan.get("caption")) if t)
        similarity = _sim.check_against_file(
            _candidate,
            corpus_path=(os.path.expanduser(_queue)
                         if _queue else None),
            exclude_title=plan.get("title"))
    except Exception as e:  # فحص مساعِد لا يعطّل النشر
        similarity = {"ok": None, "level": "unmeasured",
                      "detail": "تعذّر فحص التشابه: %s" % e}
    result["steps"]["similarity"] = similarity
    if similarity.get("level") in ("high", "medium"):
        print("   ⚠️ %s" % similarity.get("detail"))
    _record_post_state(result, post_store, post_slug, "final")
    print("3) الصورة المصغرة…")
    # المصغرة تحمل هوك اليوم (studio-ai أو fallback العنوان).
    thumb = thumbnail_fn(
        video, plan.get("hook") or plan["title"],
        os.path.splitext(video)[0] + "-thumbnail.jpg")
    result["steps"]["thumbnail"] = {
        "path": thumb,
        "hook": plan.get("hook") or plan["title"],
        "hook_source": plan.get("hook_source")}
    print("   %s" % thumb)
    print("4) النشر على المنصتين…")
    done_publish = (store.is_done(run_key, "publish")
                    if store is not None else None)
    if done_publish is not None:
        print("   النشر مكتمل سابقًا (علامة إنجاز) — يُتخطَّى بلا "
              "إعادة نشر")
        result["steps"]["publish"] = {"status": "done",
                                      "reused": True}
        rc = 0
    else:
        # حارس منع المكرر قبل publish_fn (تدقيق 29 ديسمبر
        # 2026: كان بلا مستدعي إنتاجي هنا). قائمة اليوم من
        # cfg إن وُجدت؛ غيابها «غير متاح» مسجل بعدّاد None
        # لا صفر والنشر يمضي، وduplicate_blocked وحده يحجب
        # فلا تُفتح بطاقة/نشر ثانٍ لنفس العنوان/الهوك اليوم.
        _readiness = _duplicate_guard_before_publish(
            cfg, plan, video, thumb, runs_dir)
        result["publish_readiness"] = _readiness
        _guard = _readiness.get("duplicate_guard") or {}
        print("   %s" % _guard.get("detail_ar"))
        if _guard.get("blocked"):
            result["steps"]["publish"] = {
                "status": "duplicate_blocked"}
            print("النشر محظور duplicate_blocked — نفس "
                  "العنوان/الهوك موجود اليوم، لا نشر ثانٍ")
            return 1, result
        rc = publish_fn(cfg, video, plan["title"], plan["caption"], thumb)
        result["steps"]["publish"] = {"status": "done" if rc == 0
                                      else "failed"}
        if rc == 0 and store is not None:
            store.mark_done(run_key, "publish",
                            result={"video": video})
    if rc != 0:
        print("فشل النشر — راجع الخطوات أعلاه")
        return 1, result
    # إعلان نتيجة المعضلة: النشر نجح والكابشن المنشور حمل
    # السطر — يُستهلك الآن مرة واحدة فلا يتكرر غدًا. فشل
    # النشر أعلاه يبقيه معلَّقًا للفيديو التالي، والتخطيط
    # وحده لا يستهلك أبدًا. نشر مُعاد استخدامه (علامة
    # إنجاز) يُستهلك أيضًا: كابشنه المنشور حمل السطر.
    announcement = plan.get("dilemma_announcement")
    if announcement and announcement.get("path"):
        from lib import dilemma_votes as _dv
        try:
            consumed = _dv.consume_announcement(
                announcement["path"],
                consumed_for="daily %s story %s %s" % (
                    plan["slot"], plan["story"]["number"],
                    plan["title"]))
        except _dv.DilemmaVotesError as e:
            consumed = None
            result["steps"]["dilemma_announcement"] = {
                "line": announcement["line"],
                "status": "consume-failed", "error": str(e)}
            print("⚠️ تعذّر استهلاك إعلان نتيجة المعضلة: %s" % e)
        else:
            result["steps"]["dilemma_announcement"] = {
                "line": announcement["line"],
                "status": ("consumed" if consumed
                           else "already-consumed"),
                "path": announcement["path"]}
            print("إعلان نتيجة المعضلة نُشر مع الكابشن "
                  "واستُهلك مرة واحدة — لن يتكرر غدًا")
    _record_post_state(result, post_store, post_slug, "published")
    result["steps"]["first_comment"] = {
        "text": plan["first_comment"],
        "note": "يُنسخ ويُنشر من المتصفح (بطاقة موافقة) — "
                "الأمر يجهّز النص فقط",
    }
    # الجولة 8: فيديو Veo جاهز نُشر بنجاح — إنفاقه حدث في Flow
    # قبل هذا التشغيل (بلا موافقة خطة هنا)، فيُخصم الآن مرة
    # واحدة من الرصيد المسجَّل. (فرع الموافقة أعلاه يرجع مبكرًا،
    # فلا خصم مزدوج.)
    if plan["path"] == "veo" and plan.get("scene_plan") \
            and record_spend_fn is not None:
        spent = plan["scene_plan"]["total_units"]
        done_spend = (store.is_done(run_key, "veo_spend")
                      if store is not None else None)
        if done_spend is not None:
            result["steps"]["veo_spend"] = {
                "spent_units": spent,
                "new_balance": (done_spend.get("result") or {}).get(
                    "new_balance"),
                "reused": True,
            }
        else:
            new_balance = record_spend_fn(spent)
            _note_veo_spend_in_cfg(cfg, spent)
            result["steps"]["veo_spend"] = {
                "spent_units": spent,
                "new_balance": new_balance,
            }
            if store is not None:
                store.mark_done(run_key, "veo_spend",
                                result={"spent_units": spent,
                                        "new_balance": new_balance})
    print("5) نص أول تعليق (انسخه من المتصفح):")
    print(plan["first_comment"])
    # الحفظ في execute_daily الخارجي دائمًا (نجاح/فشل).
    return 0, result
