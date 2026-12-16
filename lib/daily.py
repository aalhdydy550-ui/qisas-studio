#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""الأمر اليومي الواحد — `studio.py daily`.

دورة اليوم كاملة في أمر واحد: إنتاج فيديو اليوم من القصة
التالية في الطابور + فحص `check` عليه + مصغرة + نشر
المنصتين + تجهيز نص أول تعليق (العبرة + سؤال المعضلة +
موعد الجزء التالي).

- الافتراضي `--dry-run`: يطبع الخطة والحمولات بلا ريندر
  وبلا نشر وبلا كتابة أي ملف.
- النشر الحقيقي فقط مع `--execute` صريح.
- مسار الصباح Veo Lite مع فحص رصيد ≥50 كريدت (سقف اليوم
  المعتمد 2026-12-13، وبديل مجاني Wan/LTX/OpenMontage عند
  النقص)؛ ومسار المساء OpenMontage دائمًا.
- قرارات صيغة 2026-12-13 («كلها»): بطاقة نهاية بخيارين
  «اكتب 1 أو 2» في آخر ثانيتين داخل المدة، موسيقى مولّدة
  محليًا بمستوى منخفض، وبوابة موافقة مبلغ قبل أي توليد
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
- إعلان نتيجة المعضلة (2026-12-14): سطر نتيجة معلَّق في
  ``runs/dilemma-announcement.json`` (أو
  ``paths.dilemma_announcement_file``) يظهر مرة واحدة في
  كابشن وأول تعليق الفيديو اليومي التالي — التخطيط
  والتجريبي يقرآنه بلا استهلاك، والاستهلاك عند نجاح
  النشر في ``execute_daily`` فقط، فلا يتكرر كل يوم ولا
  يضيع إن فشل النشر (lib.dilemma_votes).
"""
import json
import os
import re
import time

from lib import idempotency as idempotency_lib
from lib import publish
from lib import scene_plan as scene_plan_lib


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

# صيغة المعضلة القصيرة v2 (2026-12-16، lib.hook_gate):
# خط الأساس صفر إجابات جمهور — السطر أقصر وخياراه قصيران.
DEFAULT_QUESTION = "اكتب 1 أو 2 👇 1: زيّه — 2: غيره"
NEXT_PART_LINE = ("الجزء الثاني بكرة 8:30 مساءً — لو حابب "
                  "يوصلك أول ما ينزل، تابع الصفحة")
FINAL_PART_LINE = ("عندك قصة حصلتلك؟ ابعتها في رسائل الصفحة "
                   "وهنحكيها باسمك أو بدون اسم.")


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
    note = note or ""
    m = re.search(r"[تي]حتاج\s+(\d+)\s+أجزاء", note)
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
    if re.search(r"[تي]حتاج\s+جز[أء](ين|ان)", note):
        return 2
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
    """سطر المعضلة القصير v2 (2026-12-16) — أول سطر الكابشن
    وأول تعليق حرفيًا. خيارا سؤال مخصص بصيغة «1 = …، 2 = …»
    يُقصّان لثلاث كلمات، وبلا خيارين الافتراضيان القصيران —
    لا السؤال الطويل الذي جاء بصفر إجابات (lib.hook_gate)."""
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
    """(سجل الإعلان المعلَّق أو None، تحذير أو None) — قراءة
    فقط بلا استهلاك؛ ملف تالف يحذّر ويمضي اليوم بلا إعلان
    بدل كسر النشر أو اختراع نتيجة."""
    path = announcement_path(cfg)
    if not path:
        return None, None
    from lib import dilemma_votes as _dv
    try:
        return _dv.peek_announcement(path), None
    except _dv.DilemmaVotesError as e:
        return None, ("إعلان نتيجة المعضلة لم يُقرأ (%s) — "
                      "يمضي اليوم بدونه والملف كما هو" % e)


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
    try:
        min_score = int(raw.get("min_score", AI_MIN_SCORE))
    except (TypeError, ValueError):
        min_score = AI_MIN_SCORE
    try:
        cache_ttl = int(raw.get("cache_ttl", AI_CACHE_TTL))
    except (TypeError, ValueError):
        cache_ttl = AI_CACHE_TTL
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
    if question:
        lines.append("سؤال المعضلة: %s" % question)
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
            "اكتب كابشن منشور فيسبوك: ابدأ بسؤال معضلة "
            "ثنائي «اكتب 1 أو 2» في أول سطر، ثم سطرين أو "
            "ثلاثة تشويق للقصة دون حرق نهايتها، بلا بوابة "
            "متابعة قسرية وبلا هاشتاجات (تُضاف آليًا).")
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
    """جسم كابشن صالح للإلحاق بقالب فيسبوك: سطر المعضلة
    الأول يُنزع (القالب يضيف صيغته المعتمدة أول سطر فلا
    تكرار)، وأسطر الهاشتاجات وحدها ودعوة الرسائل المكررة
    تُنزع (القالب يضيفهما)."""
    body = str(text or "").strip().strip("`").strip()
    kept = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if not kept and re.search(r"اكتب\s*1\b.*\b2\b", stripped):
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
                    parts=1, ai_fn=None):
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
        score_value = (score.get("score")
                       if isinstance(score, dict) else score)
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
        elif (isinstance(score_value, (int, float))
              and score_value < conf["min_score"]):
            pieces[task] = dict(
                base, status="rejected_low_score",
                error="درجة %s دون حد الجودة %d — fallback يدوي"
                      % (score_value, conf["min_score"]))
            texts[task] = None
        else:
            pieces[task] = dict(base, status="ok", error=None)
            texts[task] = clean
    return texts["hook"], texts["caption"], pieces


def default_slot(now=None):
    """الموعد الافتراضي حسب وقت اليوم: قبل الظهر صباح،
    وبعده مساء — فلا يخطط تشغيل مسائي لموعد الصباح صامتًا."""
    import datetime
    hour = (now or datetime.datetime.now()).hour
    return "morning" if hour < 12 else "evening"


def build_first_comment(title, moral, question, parts,
                        announcement=""):
    """نص أول تعليق المثبّت: سؤال المعضلة أول سطر + إعلان
    نتيجة المعضلة السابقة إن عُلّق (مرة واحدة) + العبرة +
    موعد الجزء التالي (أو سطر «ابعت قصتك» للقصة الكاملة).
    بلا بوابة متابعة — دعوة لطيفة فقط."""
    lines = [dilemma_line(question)]
    if (announcement or "").strip():
        lines.append(announcement.strip())
    if moral:
        lines.append("«%s»" % moral.strip())
    lines.append(NEXT_PART_LINE if parts > 1 else FINAL_PART_LINE)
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
    queue_path = os.path.expanduser(
        (cfg.get("paths") or {}).get("queue_file") or "")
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
    if ai_enabled:
        ai_hook, ai_caption, pieces = daily_ai_pieces(
            cfg, story, slot, moral=caption_text,
            question=question, parts=parts, ai_fn=ai_fn)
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
            # جسم AI يدخل قالب فيسبوك نفسه (معضلة أول سطر +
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
    # إعلان نتيجة المعضلة المعلَّق (مرة واحدة): أول سطر جسم
    # الكابشن بعد سطر معضلة اليوم والعنوان، وسطر ثانٍ في أول
    # تعليق — لا يدخل وصف يوتيوب. التخطيط يقرأ بلا استهلاك؛
    # الاستهلاك عند نجاح النشر في execute_daily فقط.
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
    first_comment = build_first_comment(
        title, (moral or "").strip(), question, parts,
        announcement=ann_line)
    videos_dir = os.path.expanduser(
        (cfg.get("paths") or {}).get("videos_dir") or "~/workspace/videos")
    planned_video = None
    if video:
        planned_video = os.path.abspath(os.path.expanduser(video))
    elif slug:
        planned_video = os.path.join(videos_dir, "%s-daily.mp4" % slug)
    from lib import hook_gate as _hg
    plan = {
        "slot": slot,
        "story": {"number": story["number"], "title": title,
                  "note": story.get("note") or "", "parts": parts},
        "ready": ready, "slug": slug, "project": project,
        "reason": reason,
        "path": path, "path_reason": path_reason,
        "balance_units": balance,
        "scene_plan": scene_plan,
        "video": planned_video,
        "video_ready": bool(planned_video
                            and os.path.isfile(planned_video)),
        "title": title,
        "hook": hook,
        "hook_source": hook_source,
        "caption_source": caption_source,
        "ai": ai_state,
        "question": question or "",
        "caption": fb_caption,
        "dilemma": dilemma,
        # أسطح المعضلة الأربعة v2 + بوابة الهوك المقاسة
        # (2026-12-16): تراكب «1 ولا 2؟» أول ثانيتين أسفل
        # الصورة، وبطاقة النهاية، والكابشن، وأول تعليق.
        "dilemma_surfaces": _hg.dilemma_surfaces(question),
        "hook_gate_formula": _hg.HOOK_FORMULA,
        "dilemma_announcement": announcement,
        "warnings": warnings,
        "youtube_description": yt_desc,
        "first_comment": first_comment,
        "fb_argv": None,
        "yt_payload": None,
    }
    if planned_video and os.path.isfile(planned_video):
        page_id = ((cfg.get("publish") or {}).get("page_id") or "")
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
    surfaces = plan.get("dilemma_surfaces") or {}
    if surfaces:
        lines.append(
            "المعضلة (%s): أول ثانيتين «%s» أسفل الصورة / "
            "آخر الفيديو «%s» / الكابشن وأول تعليق «%s»"
            % (surfaces.get("formula"),
               surfaces.get("opening_overlay_first_2s"),
               surfaces.get("end_card_last_2s"),
               surfaces.get("caption_first_line")))
        lines.append(
            "بوابة الهوك (%s): ≤7 كلمات ينتهي ≤2ث، ضربة ثانية "
            "≤5ث، لا تمهيد قبل 10ث — تُقاس من timing.json قبل "
            "النشر والفشل المقاس يحجب النشر"
            % plan.get("hook_gate_formula"))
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
                                indent=2))
        lines.append("")
    if plan["path"] == "veo" and not plan["video_ready"]:
        lines.append("تنبيه: مسار Veo — أنتج المشاهد في Google Flow "
                     "أولًا ثم أعد الأمر مع --video <الملف>.")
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
    شيء. أي رفض انتقال يُبتلع بصمت (الحالة أبعد من الهدف
    أصلًا) — فالحالة تتبّع لا بوابة تنفيذ."""
    if post_store is None:
        return
    try:
        from lib import story_index as story_index_lib
        order = story_index_lib.POST_STATES
        current = post_store.get_state(slug)
        if order.index(current) >= order.index(target):
            return
        while post_store.get_state(slug) != target:
            nxt = story_index_lib.next_post_state(
                post_store.get_state(slug))
            if nxt is None:
                return
            post_store.set_state(slug, nxt)
            if order.index(nxt) >= order.index(target):
                return
    except Exception:
        return


def execute_daily(cfg, plan, produce_fn, check_fn, thumbnail_fn,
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
            from lib import format_decisions as _fmt
            _veo_cfg = cfg.get("veo") if isinstance(cfg, dict) \
                else None
            _gate_cfg = cfg.get("paid_gate") \
                if isinstance(cfg, dict) else None
            try:
                gate = _fmt.veo_lite_gate(
                    plan["scene_plan"]["total_units"],
                    daily_cap=(_veo_cfg or {}).get(
                        "daily_cap_units",
                        _fmt.VEO_LITE_DAILY_CAP),
                    approved_units=(_gate_cfg or {}).get(
                        "veo_approved_units"),
                    spent_today=(_veo_cfg or {}).get(
                        "spent_today_units", 0))
            except _fmt.FormatDecisionError as e:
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
    # قرارات صيغة 2026-12-13: موسيقى مولّدة محليًا + بطاقة
    # نهاية بخيارين (داخل المدة) قبل فحص الجودة، بعلامة إنجاز
    # تمنع التطبيق المزدوج عند إعادة التشغيل. فشل زينة لا
    # يعطّل النشر: يُسجَّل تحذيرًا ويستمر بأفضل ملف متاح.
    _fmt_cfg = cfg.get("format") if isinstance(cfg, dict) else None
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
    print("2) فحص الجودة…")
    check = check_fn(video)
    result["steps"]["check"] = {
        "passed": bool(check.get("passed")),
        "checks": check.get("checks"),
    }
    print("   %s" % ("كل الفحوصات ناجحة"
                     if check.get("passed") else "فشل فحص الجودة"))
    if not check.get("passed"):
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
    # فحص تشابه/حقوق قبل النشر (2026-12-13): عنوان+كابشن+
    # ملاحظة القصة ضد مدونة منشوراتنا (ملف الطابور من cfg
    # أو الافتراضي) مع استبعاد القصة نفسها — تحذير مسجّل
    # ومطبوع عند تطابق عالٍ، لا بوابة (إعادة مقصودة ممكنة
    # بقرار)، ولا ادعاء فحص محتوى الغير.
    try:
        from lib import similarity_guard as _sim
        _queue = ((cfg.get("paths") or {}).get("queue_file")
                  if isinstance(cfg, dict) else None)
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
    _advance_post_state(post_store, post_slug, "final")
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
    _advance_post_state(post_store, post_slug, "published")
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
    os.makedirs(runs_dir, exist_ok=True)
    out_path = os.path.join(
        runs_dir, "daily-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("سُجّلت نتائج اليوم في: %s" % out_path)
    return 0, result
