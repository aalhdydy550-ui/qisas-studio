#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""خطة مشاهد Veo + الموافقة المسبقة — الجولة 7 (v0.1.31).

قبل إنفاق أي رصيد Veo، تُبنى خطة مشاهد مكتوبة (الموجهات + المدة +
الوحدات المتوقعة) وتُطبع وتُحفظ، ويُفحص الإنفاق المتوقع مقابل
سقف الإنفاق (`veo.cap_units` من `balance --cap`) والرصيد المسجَّل:

- `build_scene_plan(cfg, story, clips=5)`: يقرأ نص القصة من ملف
  الطابور (إشارة «النص: queue/<file>.txt») إن وُجد، ويقسّم أول
  جمله إلى `clips` مشهدًا؛ كل مشهد 8 ثوانٍ × 10 وحدات (تكلفة مقطع
  Veo Lite بقرار المستخدم: 5 مقاطع × 10 = 50 كريدت = سقف اليوم
  المعتمد 2026-12-13؛ Fast متقاعد ولا يُستخدم).
  بلا نص: موجِّهات مسودة من العنوان مع تنبيه صريح أنها تحتاج
  صياغة قبل Flow. تجاوز السقف أو الرصيد يرفع CapError برسالة
  عربية — بلا أي إنفاق.
- `save_plan(plan, runs_dir)`: يحفظ الخطة JSON في
  `runs/scene-plan-<slug>-<وقت>.json`.
- `request_approval(plan, auto_approve=False)`: التشغيل التفاعلي
  يتوقف ويسأل «نعم»؛ و`--auto-approve` أو التشغيل غير التفاعلي
  (كرون — stdin ليس tty) يمضي داخل السقف ويسجّل الموافقة بلا توقف.
- حقول الحركة لكل لقطة (جولة «الفيديو ككود» 5 ديسمبر 2026):
  `apply_shot_motion(board, motions)` يضيف لكل لقطة خمسة حقول
  بيانات فقط — `motion_in` و`easing` و`motion_timing` و`motion_hold`
  و`motion_target` — ويتحقق منها بصرامة (`validate_shot_motion`:
  أي حقل حركة غير معروف أو قيمة غير صالحة يرفع ValueError يسمّي
  اللقطة والحقل). وبوابة «الستوريبورد أولًا»: `lock_timings(board)`
  يحسب start/end لكل لقطة من مدّتها، و`build_motion_plan(board)`
  يرفض إصدار أي خطة حركة قبل قفل التوقيتات
  (`timings_locked(board)`).
"""
import json
import os
import re
import sys
import time

from lib import avatar_prompt as avatar_prompt_lib
from lib import balance as balance_lib
from lib import i18n as i18n_lib
from lib import story_templates

VEO_UNITS_PER_CLIP = 10  # Veo Lite — Fast متقاعد
VEO_CLIP_SECONDS = 8
DEFAULT_CLIPS = 5  # 5×10 = سقف اليوم 50 كريدت
MAX_CLIPS = 12
MIN_CLIPS = 1


class CapError(Exception):
    """رفض توليد Veo — تجاوز السقف أو الرصيد (رسالته عربية)."""


def _slug(title):
    """slug عربي آمن لاسم الملف: حروف وأرقام وشرطات فقط."""
    text = re.sub(r"\s+", "-", (title or "").strip())
    text = re.sub(r"[^0-9A-Za-z\u0600-\u06FF\-_]+", "", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text or "qissa"


def _split_sentences(text):
    """قسّم نصًا إلى جمل على حدود (./!/؟/أسطر) — بلا جمل فارغة."""
    parts = re.split(r"[.!؟\n]+", text or "")
    return [p.strip() for p in parts if p.strip()]


def _studio_dir(studio_dir=None):
    """مجلد studio (أب مجلد lib/) — أو الممرَّر صراحةً
    (للاختبار)."""
    if studio_dir:
        return os.path.abspath(os.path.expanduser(studio_dir))
    return os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))


def story_text_path(cfg, story, studio_dir=None):
    """مسار ملف نص القصة من ملاحظة الطابور («النص: queue/<file>.txt»)،
    أو None إن لم تُذكر الإشارة أو لم يوجد الملف. الحصر داخل
    مساحة العمل (lib.paths) — إشارة خارجية تُرفض بلا قراءة.

    إصلاح: كان المسار النسبي «queue/...» يُحلّ مقابل مجلد
    العمل الحالي (CWD) — فمن أي مجلد غير studio كان الملف
    لا يُوجد أبدًا ويسقط الكود بصمت إلى موجِّهات مسودة؛
    والآن يُثبَّت على مجلد studio (حيث يحفظ `queue add` نصوص
    القصص في studio/queue/) مهما كان CWD.
    """
    note = (story or {}).get("note") or ""
    m = re.search(r"النص:\s*queue/([^\s)]+)", note)
    if not m:
        return None
    rel = "queue/" + m.group(1)
    candidate = os.path.join(_studio_dir(studio_dir), rel)
    try:
        from lib.paths import resolve_inside_workspace
        path = resolve_inside_workspace(candidate, "ملف نص القصة")
    except ValueError:
        return None
    return path if os.path.isfile(path) else None


def build_scene_plan(cfg, story, clips=DEFAULT_CLIPS,
                     template=None, template_hero=None,
                     template_situation=None, template_moral=None):
    """ابنِ خطة مشاهد Veo لقصة من الطابور. يرجع قاموس الخطة.

    يرفع CapError إن تجاوز الإنفاق المتوقع السقف أو الرصيد،
    وValueError إن كان عدد المقاطع خارج 1–12 أو كان القالب
    غير معروف. مع template (اسم قالب من lib.story_templates)
    وغياب نص الطابور تُؤخذ الموجهات من القالب بدل المسودة
    (hero افتراضيًا العنوان، وsituation افتراضيًا أول جملة
    نص أو العنوان)؛ ومع وجود نص يبقى النص هو المصدر.
    """
    if isinstance(clips, bool) or not isinstance(clips, int) \
            or clips < MIN_CLIPS or clips > MAX_CLIPS:
        raise ValueError("عدد المقاطع يجب أن يكون بين %d و%d (وصل: %s)"
                         % (MIN_CLIPS, MAX_CLIPS, clips))
    title = (story or {}).get("title") or ""
    if not title.strip():
        raise ValueError("عنوان القصة فارغ — لا يمكن بناء خطة مشاهد")
    slug = _slug(title)
    text = ""
    text_path = story_text_path(cfg, story)
    if text_path:
        with open(text_path, encoding="utf-8") as f:
            text = f.read()
    sentences = _split_sentences(text)
    scenes = []
    draft = False
    template_name = None
    template_beats = None
    if template and not text_path:
        # قالب بنية قصة بدل موجِّهات المسودة (الجولة v0.1.39):
        # النص الغائب لا يعني موجِّهًا فارغًا بعد الآن.
        outline = story_templates.build_scene_outline(
            template, title,
            template_hero or title.strip(),
            template_situation or (sentences[0] if sentences
                                   else title.strip()),
            moral=template_moral, clips=clips)
        template_name = outline["template"]
        template_beats = [s["beat"] for s in outline["scenes"]]
        for s in outline["scenes"]:
            scenes.append({"scene": s["scene"],
                           "prompt": s["prompt"],
                           "duration_seconds": VEO_CLIP_SECONDS,
                           "units": VEO_UNITS_PER_CLIP})
    else:
        for i in range(clips):
            if i < len(sentences):
                prompt = sentences[i]
            else:
                # نص أقصر من عدد المقاطع (أو غائب): موجِّه مسودة من
                # العنوان — مع تنبيه صريح في الخطة أنها تحتاج صياغة.
                prompt = ("مشهد %d من قصة «%s»" % (i + 1, title.strip()))
                draft = True
            if len(prompt) > 200:
                prompt = prompt[:200].rstrip() + "…"
            scenes.append({"scene": i + 1,
                           "prompt": prompt,
                           "duration_seconds": VEO_CLIP_SECONDS,
                           "units": VEO_UNITS_PER_CLIP})
    total_units = clips * VEO_UNITS_PER_CLIP
    veo_cfg = (cfg.get("veo") or {}) if isinstance(cfg, dict) else {}
    ok, reason = balance_lib.check_cap(total_units, veo_cfg)
    if not ok:
        raise CapError(reason)
    plan = {
        "story_number": (story or {}).get("number"),
        "story_title": title.strip(),
        "slug": slug,
        "clips": clips,
        "clip_seconds": VEO_CLIP_SECONDS,
        "units_per_clip": VEO_UNITS_PER_CLIP,
        "engine": "veo-lite",
        "total_units": total_units,
        "balance_units": veo_cfg.get("balance_units"),
        "cap_units": veo_cfg.get("cap_units"),
        "draft_prompts": draft,
        "text_source": text_path,
        "scenes": scenes,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if template_name:
        plan["template"] = template_name
        plan["template_beats"] = template_beats
    return plan


def build_scene_plan_from_template(cfg, template, title, hero,
                                   situation, moral=None,
                                   clips=DEFAULT_CLIPS):
    """ابنِ خطة مشاهد Veo من قالب قصة مباشرة (بلا قصة طابور).

    غلاف رقيق فوق `build_scene_plan`: يبني قصة اصطناعية من
    العنوان ويمرّر القالب وبطله وموقفه وعبرته. يرفع CapError
    عند تجاوز السقف/الرصيد وValueError عند قالب أو مدخلات
    غير صالحة — مثل `build_scene_plan` تمامًا.
    """
    story = {"title": title}
    return build_scene_plan(cfg, story, clips=clips,
                            template=template, template_hero=hero,
                            template_situation=situation,
                            template_moral=moral)


def save_plan(plan, runs_dir):
    """احفظ الخطة JSON في runs/. يرجع مسار الملف."""
    os.makedirs(runs_dir, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(
        runs_dir, "scene-plan-%s-%s.json" % (plan["slug"], ts))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2, allow_nan=False)
    return path


def format_plan(plan):
    """نص عربي للخطة (للطباعة قبل الموافقة)."""
    lines = ["== خطة مشاهد Veo — %s ==" % plan["story_title"],
             "المقاطع: %d × %d ثوانٍ — الوحدات: %d × %d = %d وحدة"
             % (plan["clips"], plan["clip_seconds"],
                plan["clips"], plan["units_per_clip"],
                plan["total_units"]),
             "الرصيد المسجَّل: %s — السقف: %s"
             % (plan["balance_units"] if plan["balance_units"] is not None
                else "غير مسجَّل",
                ("%d وحدة" % plan["cap_units"])
                if plan["cap_units"] is not None else "بلا سقف"),
             ""]
    for s in plan["scenes"]:
        lines.append("  المشهد %d (%d ثوانٍ، %d وحدة): %s"
                     % (s["scene"], s["duration_seconds"], s["units"],
                        s["prompt"]))
    lines.append("")
    if plan.get("template"):
        lines.append("القالب: %s (%s)"
                     % (plan["template"],
                        "، ".join(plan.get("template_beats") or [])))
    if plan["draft_prompts"]:
        lines.append("تنبيه: بعض الموجهات مسودة من العنوان فقط — "
                     "صِغها في Flow قبل التوليد.")
    lines.append("لا يُنفَق أي رصيد قبل موافقتك على هذه الخطة.")
    return "\n".join(lines) + "\n"


def request_approval(plan, auto_approve=False, input_fn=None,
                     is_tty=None):
    """اطلب الموافقة على إنفاق وحدات الخطة.

    يرجع True عند الموافقة. `--auto-approve` أو التشغيل غير
    التفاعلي (كرون) يمضي بلا توقف؛ والتفاعلي يسأل «نعم».
    input_fn/is_tty للحقن في الاختبارات.
    """
    total = plan["total_units"]
    if auto_approve:
        print("موافقة تلقائية (--auto-approve) على إنفاق %d وحدة — "
              "الخطة محفوظة." % total)
        return True
    tty = sys.stdin.isatty() if is_tty is None else is_tty
    if not tty:
        print("تشغيل غير تفاعلي (كرون) — يمضي داخل السقف (%d وحدة) "
              "والخطة مسجَّلة." % total)
        return True
    ask = input_fn or input
    answer = ask("توافق على إنفاق %d وحدة Veo على هذه الخطة؟ "
                 "اكتب «نعم» للموافقة: " % total).strip().lower()
    if answer in ("نعم", "yes", "y"):
        print("تمت الموافقة — الخطة محفوظة.")
        return True
    print("أُلغي التوليد قبل إنفاق أي رصيد.")
    return False


# --- مولّد ستوريبورد (جولة أنماط v0.1.68) ---
# google-flow-mcp §6.4 + §8.2.1: موجز قصة ← لقطات، لكل
# لقطة برومبت إطار + برومبت حركة (إنجليزي للتوليد) + نص
# الراوي العربي. اللقطة الواحدة = مشهد ≤ 8 ثوانٍ؛ وفيديو
# 50–60 ثانية ← 7–8 لقطات (لهدف 50–56 ثانية حرفيًا؛ أما
# هدف 57–60 ثانية فيحتاج 8 لقطات لأن 7 لقطات × 8 ثوانٍ
# = 56 ثانية كحد أقصى — انظر build_storyboard).
# الربط بأمر CLI مهمة عامل آخر — الاسم والتوقيع هنا
# عقد ثابت: build_storyboard(brief, target_seconds=50).
MAX_SHOT_SECONDS = 8
STORYBOARD_MIN_SHOTS = 7
STORYBOARD_MAX_SHOTS = 8
# سقف اللقطات عند هدف يتجاوز 7×8 ثوانٍ (57–60 ثانية).
STORYBOARD_HARD_MAX_SHOTS = 8

# حركات كاميرا دورية للقطات (إنجليزية — جزء من برومبت
# الحركة؛ وتُدوَّر حتميًا بلا عشوائية).
_CAMERA_MOVES = (
    "Slow push-in on the hero",
    "Slow pan right across the scene",
    "Static frame with subtle subject motion",
    "Slow push-out revealing the setting",
    "Gentle tilt up following the action",
    "Slow tracking shot following the hero",
    "Slow push-in on the key detail",
    "Slow pan left across the scene",
)

# جمل إكمال حتمية إن كان الموجز أقصر من عدد اللقطات.
_CONTINUATION_BEATS = (
    "وتستمر الحكاية، ويكشف المشهد التالي المزيد.",
    "وتتواصل الأحداث، والخطر يقترب خطوة أخرى.",
    "ويبقى السؤال معلقًا، والمشهد يمضي إلى ذروته.",
)


def _brief_text(brief):
    """نص الموجز من سلسلة أو قاموس {brief/text/story/title}."""
    if isinstance(brief, str):
        return brief.strip()
    if isinstance(brief, dict):
        for key in ("brief", "text", "story"):
            value = brief.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        title = brief.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()
    raise ValueError("موجز القصة فارغ — اكتب موجزًا نصيًا غير فارغ")


def _brief_title(brief):
    """عنوان الموجز (من القاموس) أو سلسلة فارغة."""
    if isinstance(brief, dict):
        title = brief.get("title")
        if isinstance(title, str):
            return title.strip()
    return ""


def _storyboard_sentences(text, shots):
    """وزّع جمل الموجز على عدد اللقطات.

    جمل أكثر من اللقطات: تُجمَّع في حزم متتالية. جمل أقل:
    تُقسَّم الطويلة على «،»/«؛» أولًا، ثم تُكمل بجمل
    إكمال حتمية. يرجع قائمة بطول shots تمامًا.
    """
    sentences = _split_sentences(text)
    while len(sentences) < shots:
        split_at = None
        for i, sentence in enumerate(sentences):
            if "،" in sentence or "؛" in sentence:
                split_at = i
                break
        if split_at is None:
            break
        sentence = sentences.pop(split_at)
        parts = [p.strip() for p in re.split(r"[،؛]",
                                             sentence) if p.strip()]
        if len(parts) < 2:
            break
        sentences[split_at:split_at] = parts
    if len(sentences) >= shots:
        # تجميع حتمي: وزّع الجمل على حزم متتالية متوازنة.
        groups = [[] for _ in range(shots)]
        for i, sentence in enumerate(sentences):
            groups[min(i * shots // len(sentences),
                       shots - 1)].append(sentence)
        return [" ".join(group) for group in groups]
    padded = list(sentences)
    i = 0
    while len(padded) < shots:
        padded.append(_CONTINUATION_BEATS[
            i % len(_CONTINUATION_BEATS)])
        i += 1
    return padded


def _distribute_seconds(target_seconds, shots):
    """وزّع الهدف على اللقطات بأعشار الثانية (مجموعها
    = الهدف بالضبط، وكل لقطة ≤ 8 ثوانٍ)."""
    total_tenths = int(round(float(target_seconds) * 10))
    base = total_tenths // shots
    extra = total_tenths % shots
    return [round((base + (1 if i < extra else 0)) / 10, 1)
            for i in range(shots)]


def build_storyboard(brief, target_seconds=50):
    """حوّل موجز قصة إلى ستوريبورد لقطات.

    brief: نص الموجز (سلسلة) أو قاموس {brief/text/story,
    title?}. target_seconds: طول الفيديو المستهدف (1–120
    ثانية؛ والمدى اليومي 50–60). يرجع قائمة لقطات، كل
    لقطة قاموس {shot, frame_prompt, motion_prompt,
    narrator_text, duration_seconds, first_frame}:
    - frame_prompt: برومبت إطار إنجليزي بالقالب العمودي
      9:16 الموحد (شخصيات ثابتة، أنمي قصصي، بلا نص مخبوز،
      إضاءة دافئة) — وجملة المشهد فيه بعد تطبيق قاموس
      المصطلحات الثابت (الأسماء والأماكن بالإنجليزي)؛
      والترجمة الكاملة للجملة إلى الإنجليزية قبل التوليد
      مهمة عامل ربط CLI (انظر التقرير).
    - motion_prompt: برومبت حركة إنجليزي (حركة كاميرا
      دورية + مدة اللقطة).
    - narrator_text: نص الراوي العربي للقطة.
    - duration_seconds: مدة اللقطة (≤ 8 ثوانٍ)؛ ومجموع
      اللقطات = target_seconds بالضبط.
    - first_frame: مواصفة إطار البداية (برومبت الإطار +
      مسار None قبل التوليد + مقاس 1024×1792) — تُعاد
      استخدامها عبر lib.first_scene بدل إعادة التوليد.
    - pulse_phase: مرحلة النبض (عقد س2 — انظر آخر الملف):
      hook/break/secret/truth/question؛ الأولى hook
      والأخيرة question.
    - change_points: أزمنة تغيير محسوس داخل اللقطة
      (بالثواني من بداية اللقطة) — وصفة الكثافة: فجوة
      ≤ 3 ثوانٍ بين تغييرين متتاليين.
    - continuity_in/continuity_out: واجهتا الاستمرارية
      (وضعية/غرض متحرك/اتجاه سفر/حركة كاميرا)؛ خروج كل
      لقطة = دخول اللقطة التالية حرفيًا.
    ملاحظة عربية: تقدير «120–150 كلمة/دقيقة» الإنجليزي
    لا ينطبق على العربية — التوقيت يُقاس من الصوت الفعلي
    (lib/caption_timing)؛ فلا تقديرات كلمات/دقيقة هنا.
    عدد اللقطات = ceil(الهدف/8): هدف 50–56 ثانية ← 7
    لقطات؛ وهدف 57–60 ثانية ← 8 لقطات (7×8=56 لا تكفي).
    يرفع ValueError برسالة عربية عند موجز فارغ أو هدف
    خارج 1–120 ثانية. دالة نقية — بلا قراءة ملفات وبلا
    إنفاق وبلا فحص سقف.
    """
    text = _brief_text(brief)
    if not text:
        raise ValueError("موجز القصة فارغ — اكتب موجزًا نصيًا غير فارغ")
    if isinstance(target_seconds, bool) \
            or type(target_seconds) not in (int, float) \
            or target_seconds < 1 or target_seconds > 120:
        raise ValueError(
            "طول الفيديو المستهدف يجب أن يكون بين 1 و120 ثانية "
            "(وصل: %s)" % (target_seconds,))
    from lib import first_scene as first_scene_lib
    shots = -(-int(target_seconds) // MAX_SHOT_SECONDS) \
        if float(target_seconds) == int(target_seconds) \
        else int(target_seconds // MAX_SHOT_SECONDS) + 1
    shots = max(1, min(shots, STORYBOARD_HARD_MAX_SHOTS))
    durations = _distribute_seconds(target_seconds, shots)
    beats = _storyboard_sentences(text, shots)
    phases = _pulse_phase_list(shots)
    board = []
    for i in range(shots):
        narrator_text = beats[i]
        # جملة المشهد للبرومبتات الإنجليزية: قاموس المصطلحات
        # الثابت يثبّت الأسماء والأماكن بالإنجليزية.
        beat_en = i18n_lib.apply_glossary(narrator_text)
        frame_prompt = avatar_prompt_lib.build_frame_prompt(beat_en)
        move = _CAMERA_MOVES[i % len(_CAMERA_MOVES)]
        motion_prompt = avatar_prompt_lib.build_motion_prompt(
            "%s: %s" % (move, beat_en),
            duration_seconds=durations[i])
        board.append({
            "shot": i + 1,
            "frame_prompt": frame_prompt,
            "motion_prompt": motion_prompt,
            "narrator_text": narrator_text,
            "duration_seconds": durations[i],
            "first_frame": first_scene_lib.build_first_frame_spec(
                frame_prompt),
            "pulse_phase": phases[i],
            "change_points": _default_change_points(durations[i]),
            "continuity_in": _default_continuity_in(i),
            "continuity_out": _default_continuity_out(i, shots),
        })
    return board


def first_frame_specs(board):
    """مواصفات إطارات البداية للقطات ستوريبورد (قائمة
    مواصفات lib.first_scene — الخطوة الأولى قبل التحريك)."""
    if not isinstance(board, list):
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات")
    return [dict(shot.get("first_frame") or {})
            for shot in board if isinstance(shot, dict)]


def shot_transition(board, index):
    """مواصفة انتقال إطار أول/أخير (8 ثوانٍ) بين اللقطة
    index واللقطة التالية في الستوريبورد.

    index: رقم اللقطة الأولى (0-based). يرفع ValueError
    عند ستوريبورد أقصر من لقطتين أو فهرس خارج النطاق.
    """
    if not isinstance(board, list) or len(board) < 2:
        raise ValueError(
            "الانتقال يحتاج ستوريبوردًا بلقطتين على الأقل")
    if isinstance(index, bool) or not isinstance(index, int) \
            or index < 0 or index >= len(board) - 1:
        raise ValueError(
            "فهرس الانتقال خارج النطاق (0–%d)" % (len(board) - 2))
    from lib import first_scene as first_scene_lib
    return first_scene_lib.build_first_last_frame_spec(
        board[index]["frame_prompt"],
        board[index + 1]["frame_prompt"])


# --- حقول حركة اللقطات + بوابة «الستوريبورد أولًا» ---
# (جولة «الفيديو ككود» 5 ديسمبر 2026 — نمط #3 تشريح
# البرومبت + نمط #2 مواصفة مشهد منظمة + نمط #7 بوابة
# الستوريبورد أولًا: التوقيتات تُقفل قبل أي كود تحريك.)
# حقول بيانات فقط — بلا اعتماد جديد وبلا توليد: تُضاف
# على نسخ من اللقطات (لا تُعدَّل لقطات build_storyboard
# نفسها، فاختبار الانحدار يثبّت مجموعة مفاتيحها بالضبط).
# motion_in: دخول الحركة داخل اللقطة.
# easing: منحنى التسارع.
# motion_timing: {start, end} بالثواني داخل اللقطة.
# motion_hold: ثواني ثبات بعد انتهاء الحركة.
# motion_target: ما الذي يتحرك (title/caption/image).
MOTION_IN_VALUES = ("none", "slide_up", "slide_down", "zoom_in",
                    "zoom_out", "pan_left", "pan_right")
EASING_VALUES = ("linear", "ease_in", "ease_out", "ease_in_out")
MOTION_TARGET_VALUES = ("title", "caption", "image")
MOTION_FIELDS = ("motion_in", "easing", "motion_timing",
                 "motion_hold", "motion_target")
# «motion_prompt» حقل قائم في اللقطة (برومبت الحركة
# الإنجليزي) وليس حقل حركة من هذه الحقول الخمسة — يُستثنى
# من رفض الحقول المجهولة.
_MOTION_PROMPT_FIELD = "motion_prompt"
_TIMING_TOLERANCE = 0.05


def _shot_label(shot, index=None):
    """رقم اللقطة لرسائل الخطأ (من حقل shot أو الفهرس)."""
    if isinstance(shot, dict):
        number = shot.get("shot")
        if isinstance(number, int) and not isinstance(number, bool):
            return number
    if index is not None:
        return index + 1
    return "؟"


def _is_number(value):
    """عدد حقيقي (int/float) — بلا bool."""
    return type(value) in (int, float) \
        and not isinstance(value, bool)


def _shot_duration(shot):
    """مدة اللقطة الرقمية أو None إن غابت/غير صالحة."""
    value = shot.get("duration_seconds") if isinstance(shot, dict) \
        else None
    return value if _is_number(value) and value > 0 else None


def validate_shot_motion(shot, index=None):
    """تحقّق صارم من حقول حركة لقطة واحدة.

    الحقول الغائبة مقبولة (تُملأ افتراضيًا عند التطبيق)؛
    وأي حقل حركة غير معروف (أي مفتاح يبدأ بـ«motion_»
    خارج الحقول الخمسة — عدا `motion_prompt` القائم) أو
    أي قيمة غير صالحة يرفع ValueError يسمّي اللقطة
    والحقل. motion_timing يجب أن يكون {start, end}
    رقميين و0 ≤ start < end ≤ مدة اللقطة (إن عُرفت)،
    وmotion_hold ≥ 0 وend + hold ≤ مدة اللقطة.
    """
    if not isinstance(shot, dict):
        raise ValueError("اللقطة يجب أن تكون قاموسًا")
    label = _shot_label(shot, index)
    duration = _shot_duration(shot)
    for key in shot:
        if isinstance(key, str) and key.startswith("motion_") \
                and key not in MOTION_FIELDS \
                and key != _MOTION_PROMPT_FIELD:
            raise ValueError(
                "اللقطة %s: حقل حركة غير معروف «%s» — "
                "الحقول المسموح بها: %s"
                % (label, key, ", ".join(MOTION_FIELDS)))
    motion_in = shot.get("motion_in")
    if motion_in is not None and motion_in not in MOTION_IN_VALUES:
        raise ValueError(
            "اللقطة %s: حقل الحركة «motion_in» غير صالح: %r — "
            "القيم المسموح بها: %s"
            % (label, motion_in, ", ".join(MOTION_IN_VALUES)))
    easing = shot.get("easing")
    if easing is not None and easing not in EASING_VALUES:
        raise ValueError(
            "اللقطة %s: حقل الحركة «easing» غير صالح: %r — "
            "القيم المسموح بها: %s"
            % (label, easing, ", ".join(EASING_VALUES)))
    target = shot.get("motion_target")
    if target is not None and target not in MOTION_TARGET_VALUES:
        raise ValueError(
            "اللقطة %s: حقل الحركة «motion_target» غير صالح: %r — "
            "القيم المسموح بها: %s"
            % (label, target, ", ".join(MOTION_TARGET_VALUES)))
    timing = shot.get("motion_timing")
    timing_end = None
    if timing is not None:
        if not isinstance(timing, dict) \
                or set(timing) != {"start", "end"} \
                or not _is_number(timing.get("start")) \
                or not _is_number(timing.get("end")):
            raise ValueError(
                "اللقطة %s: حقل الحركة «motion_timing» يجب أن يكون "
                "{start, end} رقميين (وصل: %r)" % (label, timing))
        timing_end = timing["end"]
        if timing["start"] < 0 or timing["end"] <= timing["start"]:
            raise ValueError(
                "اللقطة %s: حقل الحركة «motion_timing» غير صالح: "
                "يجب أن يكون 0 ≤ start < end (وصل: %r)"
                % (label, timing))
        if duration is not None and timing["end"] > duration + 1e-9:
            raise ValueError(
                "اللقطة %s: حقل الحركة «motion_timing» يتجاوز مدة "
                "اللقطة (%s ثانية): end=%s"
                % (label, duration, timing["end"]))
    hold = shot.get("motion_hold")
    if hold is not None:
        if not _is_number(hold) or hold < 0:
            raise ValueError(
                "اللقطة %s: حقل الحركة «motion_hold» يجب أن يكون "
                "عددًا ≥ 0 (وصل: %r)" % (label, hold))
        if duration is not None and timing_end is not None \
                and timing_end + hold > duration + 1e-9:
            raise ValueError(
                "اللقطة %s: حقل الحركة «motion_hold» يتجاوز مدة "
                "اللقطة: end + hold = %s > %s ثانية"
                % (label, timing_end + hold, duration))
    return True


def _default_motion(shot):
    """حقول الحركة الافتراضية للقطة (توقيتها = كامل مدتها
    إن عُرفت، وإلا يُترك motion_timing غائبًا حتى يُقفل
    التوقيت)."""
    motion = {"motion_in": "none",
              "easing": "ease_out",
              "motion_hold": 0.0,
              "motion_target": "image"}
    duration = _shot_duration(shot)
    if duration is not None:
        motion["motion_timing"] = {"start": 0.0,
                                   "end": float(duration)}
    return motion


def apply_shot_motion(board, motions=None):
    """أضف حقول الحركة الخمسة لكل لقطة في الستوريبورد.

    board: قائمة لقطات (من build_storyboard). motions:
    None (افتراضيات لكل اللقطات) أو قائمة موازية للقطات
    أو قاموس برقم اللقطة — كل عنصر قاموس حقول حركة
    جزئي (الغائب يُملأ افتراضيًا). يرجع قائمة جديدة
    بنسخ من اللقطات (لا يعدّل board)؛ ويرفع ValueError
    يسمّي اللقطة والحقل عند حقل مجهول أو قيمة غير صالحة
    أو motions بطول/مفاتيح لا تطابق اللقطات.
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    if motions is None:
        motions = [{} for _ in board]
    elif isinstance(motions, dict):
        numbers = [s.get("shot") for s in board
                   if isinstance(s, dict)]
        unknown = sorted(set(motions) - set(numbers))
        if unknown:
            raise ValueError(
                "حقول حركة للقطات غير موجودة: %s" % (unknown,))
        motions = [motions.get(number, {}) for number in numbers]
    elif isinstance(motions, list):
        if len(motions) != len(board):
            raise ValueError(
                "عدد مواصفات الحركة (%d) لا يطابق عدد اللقطات (%d)"
                % (len(motions), len(board)))
    else:
        raise ValueError("motions يجب أن تكون None أو قائمة أو "
                         "قاموسًا برقم اللقطة")
    result = []
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        spec = motions[i]
        if not isinstance(spec, dict):
            raise ValueError(
                "اللقطة %s: مواصفة الحركة يجب أن تكون قاموسًا"
                % _shot_label(shot, i))
        for key in spec:
            if key not in MOTION_FIELDS:
                raise ValueError(
                    "اللقطة %s: حقل حركة غير معروف «%s» — "
                    "الحقول المسموح بها: %s"
                    % (_shot_label(shot, i), key,
                       ", ".join(MOTION_FIELDS)))
        merged = dict(shot)
        defaults = _default_motion(shot)
        for field in MOTION_FIELDS:
            if field in spec:
                merged[field] = spec[field]
            elif field not in merged:
                if field in defaults:
                    merged[field] = defaults[field]
        validate_shot_motion(merged, i)
        result.append(merged)
    return result


def lock_timings(board):
    """اقفل توقيتات الستوريبورد: أضف لكل لقطة
    start_seconds/end_seconds تراكميين من مدّتها
    (start اللقطة الأولى 0، وend كل لقطة = start التالية).

    يرجع قائمة جديدة بنسخ من اللقطات (لا يعدّل board)؛
    ويرفع ValueError عند لقطة بلا مدة رقمية موجبة.
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    result = []
    cursor = 0.0
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        duration = _shot_duration(shot)
        if duration is None:
            raise ValueError(
                "اللقطة %s: لا يمكن قفل التوقيت بلا "
                "duration_seconds رقمية موجبة"
                % _shot_label(shot, i))
        locked = dict(shot)
        locked["start_seconds"] = round(cursor, 1)
        locked["end_seconds"] = round(cursor + duration, 1)
        result.append(locked)
        cursor += duration
    return result


def timings_locked(board):
    """هل توقيتات الستوريبورد مقفلة؟ كل لقطة لها
    start/end/duration أرقامًا، وend − start = duration،
    وأول start = 0، وكل start = end اللقطة السابقة."""
    if not isinstance(board, list) or not board:
        return False
    previous_end = 0.0
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            return False
        duration = _shot_duration(shot)
        start = shot.get("start_seconds")
        end = shot.get("end_seconds")
        if duration is None or not _is_number(start) \
                or not _is_number(end):
            return False
        if start < 0 or end <= start:
            return False
        if abs((end - start) - duration) > _TIMING_TOLERANCE:
            return False
        if abs(start - previous_end) > _TIMING_TOLERANCE:
            return False
        previous_end = end
    return True


def build_motion_plan(board):
    """بوابة «الستوريبورد أولًا»: ابنِ خطة الحركة
    (لقطة واحدة لكل مدخل) فقط بعد قفل التوقيتات.

    يرفع ValueError يسمّي أول لقطة غير مقفلة إن كانت
    التوقيتات غير مقفلة — فلا تُصدر أي خطة حركة قبل
    `lock_timings`. عند القفل يرجع لكل لقطة قاموس
    {shot, start_seconds, end_seconds, duration_seconds,
    motion_in, easing, motion_timing, motion_hold,
    motion_target} (حقول غائبة تُملأ افتراضيًا، وكلها
    متحقق منها بصرامة).
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    if not timings_locked(board):
        for i, shot in enumerate(board):
            if not isinstance(shot, dict):
                raise ValueError(
                    "بوابة الستوريبورد أولًا: اللقطة %d ليست "
                    "قاموسًا — اقفل التوقيتات بـ lock_timings "
                    "قبل أي خطة حركة" % (i + 1))
            single = [shot]
            if not timings_locked(single):
                raise ValueError(
                    "بوابة الستوريبورد أولًا: توقيتات اللقطة %s "
                    "غير مقفلة (يلزم start/end/duration "
                    "متسقة) — اقفل التوقيتات بـ lock_timings "
                    "قبل أي خطة حركة" % _shot_label(shot, i))
    plan = []
    for i, shot in enumerate(board):
        merged = dict(shot)
        defaults = _default_motion(shot)
        for field in MOTION_FIELDS:
            if field not in merged and field in defaults:
                merged[field] = defaults[field]
        validate_shot_motion(merged, i)
        plan.append({
            "shot": merged.get("shot", i + 1),
            "start_seconds": merged["start_seconds"],
            "end_seconds": merged["end_seconds"],
            "duration_seconds": merged["duration_seconds"],
            "motion_in": merged["motion_in"],
            "easing": merged["easing"],
            "motion_timing": merged["motion_timing"],
            "motion_hold": merged["motion_hold"],
            "motion_target": merged["motion_target"],
        })
    return plan


# --- عقد الستوريبورد س2: محرك نبض 5 مراحل + وصفة كثافة
# بصرية + جدول لقطات بأزمنة نهائية + واجهات استمرارية ---
# (جولة أنماط stickman-video-director، 7 ديسمبر 2026 —
# النمط س2 من تقرير المسح §3 بند 2: عقد اقتراح Phase A +
# محرك نبض + وصفة كثافة + استمرارية. أُعيد بناؤه من الصفر
# من وصف التقرير فقط — بلا سطر منقول من أي مستودع.)
# ملاحظة عربية موثقة: تقدير «120–150 كلمة/دقيقة»
# للإنجليزية لا ينطبق على العربية (الراوي العربي أبطأ
# نسبيًا) — فلا تقديرات كلمات/دقيقة في هذا الملف إطلاقًا؛
# التوقيت يُقاس من الصوت الفعلي كما يفعل الاستوديو أصلًا
# (lib/caption_timing: faster-whisper)، وكل المدد هنا
# أرقام ثوانٍ صريحة من build_storyboard أو من الصوت.
# حقول بيانات فقط — إضافة مفاتيح على لقطات
# build_storyboard، بلا تغيير في عدد اللقطات أو مددها
# أو مجموعها (انظر اختبار الانحدار في test_scene_plan).

# محرك النبض: 5 مراحل بالترتيب (المعاني عربية في
# PULSE_PHASE_MEANINGS). المرحلة 5 «question» هي حرفيًا
# سؤال نقاش مفتوح/عبرة ختامية — صيغة الخيارات المرقمة
# محذوفة نهائيًا 2026-12-17 بصفر إجابات مقاسة.
PULSE_PHASES = ("hook", "break", "secret", "truth", "question")
PULSE_PHASE_MEANINGS = {
    "hook": "خطاف ذهبي — أول 3–5 ثوانٍ تجذب المشاهد وتطرح السؤال",
    "break": "كسر الافتراض — قلب توقّع المشاهد رأسًا على عقب",
    "secret": "كشف سر داخلي — معلومة خفية ترفع الفضول",
    "truth": "كشف الحقيقة — العبرة والحقيقة المركزية للقصة",
    "question": "سؤال نقاش مفتوح أو عبرة ختامية تدفع "
                "التعليقات بلا خيارات مرقمة",
}

# وصفة الكثافة البصرية: تغيير مرئي محسوس كل 2–3 ثوانٍ
# (علاج عيب «الوصول بلا حوار») — فجوة قصوى افتراضية 3 ثوانٍ.
MAX_DENSITY_GAP_SECONDS = 3.0

# واجهة الاستمرارية: كل لقطة تنتهي بواجهة مرئية ترثها
# التالية — وتُسمَّى من الطرفين (خروج السابقة = دخول
# اللاحقة حرفيًا). الحقول الأربع (قيم نصية إنجليزية قصيرة
# — جزء من لغة برومبتات التوليد مثل _CAMERA_MOVES):
# pose: وضعية الشخصية/البطل عند حدود اللقطة.
# moving_subject: الغرض المتحرك العابر للحد (بطل/رسالة/باب).
# travel_direction: اتجاه سفر الحركة عبر الحد.
# camera_motion: حركة الكاميرا عند الحد.
CONTINUITY_FIELDS = ("pose", "moving_subject",
                     "travel_direction", "camera_motion")
_OPENING_CONTINUITY = {
    "pose": "standing facing the camera",
    "moving_subject": "none",
    "travel_direction": "none",
    "camera_motion": "static frame",
}
_CONTINUITY_POSES = (
    "standing facing the camera",
    "mid-stride walking right",
    "reaching toward the object",
    "turned toward the door",
)
_CONTINUITY_SUBJECTS = ("hero", "letter", "door")
_CONTINUITY_DIRECTIONS = ("right", "left", "toward camera", "none")
_CONTINUITY_CAMERAS = (
    "slow push-in",
    "slow pan right",
    "static frame",
    "slow push-out",
    "gentle tilt up",
    "slow tracking",
    "slow push-in on the detail",
    "slow pan left",
)


def _pulse_phase_list(count):
    """قائمة مراحل النبض لعدد لقطات count — حتمية.

    اللقطة الأولى hook والأخيرة question دائمًا؛ والوسط
    موزَّع بالترتيب على المراحل الثلاث الوسطى (break ثم
    secret ثم truth) بنسبة عدد اللقطات الوسطى — فتظهر
    المراحل الخمس كلها عند 5 لقطات فأكثر، وتتكرر الوسطى
    عند الحاجة بلا كسر للترتيب. لقطة واحدة لا تحمل
    مرساتين معًا فتأخذ hook (والفاحص يرفضها لغياب
    question — انظر validate_pulse_phases)."""
    if isinstance(count, bool) or not isinstance(count, int) \
            or count < 1:
        raise ValueError(
            "عدد اللقطات يجب أن يكون عددًا صحيحًا ≥ 1 (وصل: %r)"
            % (count,))
    if count == 1:
        return ["hook"]
    phases = []
    for i in range(count):
        if i == 0:
            phases.append("hook")
        elif i == count - 1:
            phases.append("question")
        else:
            middle = 1 + ((i - 1) * 3) // (count - 2)
            phases.append(PULSE_PHASES[middle])
    return phases


def assign_pulse_phases(board):
    """وزّع مراحل النبض الخمس على لقطات الستوريبورد.

    يرجع قائمة جديدة بنسخ من اللقطات (لا يعدّل board)
    كل منها بمفتاح pulse_phase — الأولى hook والأخيرة
    question والوسط موزع بالترتيب (انظر _pulse_phase_list).
    يعيد التوزيع حتميًا حتى لو حملت اللقطات مرحلة سابقة.
    يرفع ValueError عند ستوريبورد فارغ أو لقطة ليست قاموسًا.
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    phases = _pulse_phase_list(len(board))
    result = []
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        assigned = dict(shot)
        assigned["pulse_phase"] = phases[i]
        result.append(assigned)
    return result


def validate_pulse_phases(board):
    """تحقّق صارم من مراحل نبض الستوريبورد.

    يرفع ValueError يسمّي اللقطة عند: مرحلة مجهولة (خارج
    PULSE_PHASES) أو غائبة، أو ترتيب مخالف (مرحلة تتراجع
    عن سابقتها)، أو غياب hook أو question، أو أول لقطة
    ليست hook أو آخر لقطة ليست question. يرجع True عند
    النجاح. لقطة واحدة مرفوضة حتمًا (لا تحمل المرساتين).
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    phases = []
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        label = _shot_label(shot, i)
        phase = shot.get("pulse_phase")
        if not isinstance(phase, str) \
                or phase not in PULSE_PHASES:
            raise ValueError(
                "اللقطة %s: مرحلة نبض مجهولة أو غائبة «%r» — "
                "المراحل المسموح بها: %s"
                % (label, phase, ", ".join(PULSE_PHASES)))
        phases.append(phase)
    if "hook" not in phases:
        raise ValueError(
            "مرحلة النبض «hook» (الخطاف) غائبة — اللقطة الأولى "
            "يجب أن تكون hook")
    if "question" not in phases:
        raise ValueError(
            "مرحلة النبض «question» (سؤال النقاش) غائبة — اللقطة "
            "الأخيرة يجب أن تكون question")
    previous = -1
    for i, phase in enumerate(phases):
        index = PULSE_PHASES.index(phase)
        if index < previous:
            raise ValueError(
                "ترتيب مراحل النبض مخالف عند اللقطة %s: «%s» "
                "بعد «%s» — المراحل تسير hook ← break ← secret "
                "← truth ← question بلا تراجع"
                % (_shot_label(board[i], i), phase, phases[i - 1]))
        previous = index
    if phases[0] != "hook":
        raise ValueError(
            "اللقطة الأولى يجب أن تكون hook (وصلت: «%s»)"
            % phases[0])
    if phases[-1] != "question":
        raise ValueError(
            "اللقطة الأخيرة يجب أن تكون question (وصلت: «%s»)"
            % phases[-1])
    return True


def _default_change_points(duration):
    """نقاط تغيير افتراضية حتمية داخل لقطة بمدة duration.

    تغيير في بداية اللقطة (0.0) دائمًا؛ واللقطات الطويلة
    (> 3ث) تأخذ وسطها، وفوق 6 ثوانٍ تأخذ ثلثيها — فلا
    تتجاوز أي فجوة داخلية (بما فيها إلى نهاية اللقطة)
    3 ثوانٍ أبدًا (الحد الأقصى الفعلي 2.7ث عند 8 ثوانٍ).
    """
    if duration <= 3.0:
        return [0.0]
    if duration <= 6.0:
        return [0.0, round(duration / 2, 1)]
    return [0.0, round(duration / 3, 1),
            round(2 * duration / 3, 1)]


def _density_change_times(board):
    """أزمنة التغيير المطلقة للستوريبورد (ثوانٍ من بداية
    الفيديو) — مرتبة بلا تكرار: بداية كل لقطة + نقاط
    change_points داخلها (إزاحات من بداية اللقطة) +
    نهاية كل لقطة (= بداية التالية). يرفع ValueError عند
    لقطة بلا مدة رقمية موجبة أو change_points غير قائمة
    أو نقطة خارج [0، مدة اللقطة]."""
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    times = []
    cursor = 0.0
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        label = _shot_label(shot, i)
        duration = _shot_duration(shot)
        if duration is None:
            raise ValueError(
                "اللقطة %s: لا يمكن فحص الكثافة بلا "
                "duration_seconds رقمية موجبة" % label)
        points = shot.get("change_points")
        if points is None:
            points = [0.0]
        if not isinstance(points, list):
            raise ValueError(
                "اللقطة %s: change_points يجب أن تكون قائمة "
                "أزمنة (وصل: %r)" % (label, points))
        for point in points:
            if not _is_number(point) or point < 0 \
                    or point > duration + 1e-9:
                raise ValueError(
                    "اللقطة %s: نقطة تغيير خارج اللقطة: %r "
                    "(المدة %s ثانية)" % (label, point, duration))
            times.append(round(cursor + point, 1))
        cursor += duration
        times.append(round(cursor, 1))
    return sorted(set(times))


def density_gaps(board):
    """فجوات الكثافة البصرية الفعلية (ثوانٍ) بين كل تغييرين
    متتاليين في الستوريبورد — بما فيها بدايات/نهايات
    اللقطات. قائمة أعداد عشرية مرتبة زمنيًا؛ تُستخدم
    للفحص قبل الرفض في validate_density."""
    times = _density_change_times(board)
    return [round(b - a, 1)
            for a, b in zip(times, times[1:])]


def validate_density(board, max_gap=MAX_DENSITY_GAP_SECONDS):
    """ارفض ستوريبورد تتجاوز فيه فجوة بصرية 3 ثوانٍ.

    الفجوة: الفرق بين تغييرين محسوسين متتاليين (حركة/
    كاميرا/كابشن) بما فيها بدايات اللقطات ونهاياتها —
    فأي صورة ثابتة بلا تغيير > max_gap ثانية مرفوضة
    (علاج عيب «الوصول بلا حوار»). max_gap الافتراضي
    3.0 ثوانٍ (وصفة التقرير: تغيير كل 2–3 ثوانٍ).
    يرفع ValueError يسمّي أكبر فجوة عند التجاوز، وValueError
    عند max_gap غير رقمي أو ≤ 0. يرجع True عند النجاح.
    """
    if not _is_number(max_gap) or max_gap <= 0:
        raise ValueError(
            "الفجوة القصوى max_gap يجب أن تكون عددًا > 0 "
            "(وصل: %r)" % (max_gap,))
    gaps = density_gaps(board)
    worst = max(gaps) if gaps else 0.0
    if worst > max_gap + 1e-9:
        raise ValueError(
            "فجوة بصرية %.1f ثانية تتجاوز الحد %.1f ثانية — "
            "أضف تغييرًا محسوسًا (حركة/كاميرا/كابشن) كل "
            "2–3 ثوانٍ" % (worst, max_gap))
    return True


def _continuity_interface(boundary):
    """واجهة استمرارية الحد boundary (0-based: بين اللقطة
    boundary+1 واللقطة boundary+2) — حتمية بالدوران على
    قوائم الوضعيات والأغراض والاتجاهات؛ وحركة الكاميرا
    فيها هي حركة اللقطة الداخلة (التالية)."""
    return {
        "pose": _CONTINUITY_POSES[
            boundary % len(_CONTINUITY_POSES)],
        "moving_subject": _CONTINUITY_SUBJECTS[
            boundary % len(_CONTINUITY_SUBJECTS)],
        "travel_direction": _CONTINUITY_DIRECTIONS[
            boundary % len(_CONTINUITY_DIRECTIONS)],
        "camera_motion": _CONTINUITY_CAMERAS[
            (boundary + 1) % len(_CONTINUITY_CAMERAS)],
    }


def _default_continuity_in(index):
    """واجهة دخول اللقطة index (0-based): الأولى واجهة
    افتتاحية ثابتة، والباقيات واجهة الحد السابق."""
    if index == 0:
        return dict(_OPENING_CONTINUITY)
    return _continuity_interface(index - 1)


def _default_continuity_out(index, total):
    """واجهة خروج اللقطة index (0-based): واجهة الحد
    التالي؛ والأخيرة واجهة إغلاق (الحد total-1) بلا مقابل
    — فخروج كل لقطة = دخول التالية حرفيًا."""
    if index < total - 1:
        return _continuity_interface(index)
    return _continuity_interface(total - 1)


def validate_continuity(board):
    """تحقّق صارم من واجهات استمرارية الستوريبورد.

    يرفع ValueError يسمّي اللقطة عند: واجهة غائبة أو ليست
    قاموسًا، أو حقل من الحقول الأربعة غائب أو ليس نصًا
    غير فارغ، أو اختلاف واجهة خروج لقطة عن واجهة دخول
    اللقطة التالية. واجهة دخول الأولى وواجهة خروج الأخيرة
    بلا مقابل فلا تُقارنان — لكن وجودهما وحقولهما مطلوب.
    يرجع True عند النجاح.
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        label = _shot_label(shot, i)
        for side in ("continuity_in", "continuity_out"):
            interface = shot.get(side)
            if not isinstance(interface, dict):
                raise ValueError(
                    "اللقطة %s: واجهة الاستمرارية «%s» غائبة أو "
                    "ليست قاموسًا" % (label, side))
            for field in CONTINUITY_FIELDS:
                value = interface.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        "اللقطة %s: واجهة الاستمرارية «%s» تفتقد "
                        "حقل «%s» نصًا غير فارغ (وصل: %r)"
                        % (label, side, field, value))
    for i in range(len(board) - 1):
        out = board[i]["continuity_out"]
        following = board[i + 1]["continuity_in"]
        if out != following:
            raise ValueError(
                "انقطاع استمرارية بين اللقطتين %s و%s: واجهة "
                "الخروج %r لا تطابق واجهة الدخول %r"
                % (_shot_label(board[i], i),
                   _shot_label(board[i + 1], i + 1),
                   out, following))
    return True


def shot_table(board):
    """جدول لقطات الستوريبورد بأزمنة نهائية.

    يرجع قائمة قواميس — واحد لكل لقطة — {shot,
    start_seconds, end_seconds, duration_seconds,
    pulse_phase (الغرض السردي), narrator_text (نص الراوي)}:
    الأزمنة تراكمية من مدد اللقطات (أول بداية 0، وكل بداية
    = نهاية السابقة)، ومجموع المدد = مدة الفيديو. يرفع
    ValueError عند لقطة بلا مدة رقمية موجبة أو بلا مرحلة
    نبض صالحة أو نص راوٍ غير نصي.
    """
    if not isinstance(board, list) or not board:
        raise ValueError("الستوريبورد يجب أن يكون قائمة لقطات "
                         "غير فارغة")
    rows = []
    cursor = 0.0
    for i, shot in enumerate(board):
        if not isinstance(shot, dict):
            raise ValueError("اللقطة %d ليست قاموسًا" % (i + 1))
        label = _shot_label(shot, i)
        duration = _shot_duration(shot)
        if duration is None:
            raise ValueError(
                "اللقطة %s: لا يمكن بناء جدول اللقطات بلا "
                "duration_seconds رقمية موجبة" % label)
        phase = shot.get("pulse_phase")
        if not isinstance(phase, str) or phase not in PULSE_PHASES:
            raise ValueError(
                "اللقطة %s: جدول اللقطات يحتاج مرحلة نبض صالحة "
                "(وصل: %r) — وزّعها بـ assign_pulse_phases أولًا"
                % (label, phase))
        text = shot.get("narrator_text", "")
        if not isinstance(text, str):
            raise ValueError(
                "اللقطة %s: نص الراوي يجب أن يكون نصًا (وصل: %r)"
                % (label, text))
        rows.append({
            "shot": shot.get("shot", i + 1),
            "start_seconds": round(cursor, 1),
            "end_seconds": round(cursor + duration, 1),
            "duration_seconds": duration,
            "pulse_phase": phase,
            "narrator_text": text,
        })
        cursor += duration
    return rows

