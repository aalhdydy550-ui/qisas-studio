#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""قائمة أصوات الاستوديو (voice roster) — نموذج البيانات وراء قاعدة
«قصص الحوار: صوت واحد لكل شخصية».

الصوت = {id, name, provider, model أو reference_clip, scope, notes}:
- provider واحد من piper أو gtts أو supertonic-M1 فقط — أي مزود
  آخر خطأ تحقق (لا يُثبَّت Mimvox هنا أبدًا، ولا يُنسخ كوده).
- scope إما "narrator" (الراوي — صوت واحد فقط، ويجب أن يكون
  piper بموديل ar_JO-kareem-medium افتراضيًا) أو اسم شخصية.
- reference_clip مقطع مرجعي WAV من 15 إلى 30 ثانية (نمطا
  الاستنساخ من مقطع قصير والحوار متعدد الأصوات، معاد بناؤهما
  من الصفر — المقطع هنا مرجع بيانات فقط، لا استنساخ فعلي:
  التوليف نفسه يبقى عبر المزودات الثلاثة المسموحة).

التصنيف قواعدي فقط من علامات الحوار العربية (بلا نموذج جديد):
«قال فلان:» / «قالت …:» / «فلان:» / أسطر الشرطة «—» المتناوبة،
والباقي سرد للراوي. الراوي الافتراضي يبقى Piper دائمًا، ولا
يصبح أي صوت جديد افتراضيًا.
"""
import os
import re
import wave

#: المزودات المسموحة فقط — piper/gtts/supertonic-M1 (كما في
#: studio.py ‏_default_voice/_resolve_voice وlib/long_narration).
PROVIDERS = ("piper", "gtts", "supertonic-M1")

#: موديل الراوي الافتراضي (Piper العربي الرجالي).
DEFAULT_NARRATOR_MODEL = "ar_JO-kareem-medium"

#: حدود المقطع المرجعي بالثواني (نمط الاستنساخ من مقطع 15–30ث).
REF_CLIP_MIN_SECONDS = 15.0
REF_CLIP_MAX_SECONDS = 30.0

#: نطاق الراوي في حقل scope.
NARRATOR_SCOPE = "narrator"


class RosterError(ValueError):
    """خطأ في قائمة الأصوات (رسالته عربية)."""


# ------------------------------------------------------------- التحقق

def _clip_duration_seconds(path):
    """مدة ملف WAV بالثواني عبر مكتبة wave القياسية.

    يرفع RosterError إن لم يكن الملف WAV صالحًا.
    """
    try:
        with wave.open(path, "rb") as wav:
            frames = wav.getnframes()
            rate = wav.getframerate()
    except (wave.Error, EOFError, OSError) as e:
        raise RosterError(
            "المقطع المرجعي ليس ملف WAV صالحًا: %s (%s)"
            % (path, e))
    if not rate:
        raise RosterError(
            "المقطع المرجعي بلا معدل عينة: %s" % path)
    return frames / float(rate)


def _check_reference_clip(entry, base_dir):
    """تحقق من المقطع المرجعي لصوت واحد (إن وُجد).

    المسار النسبي يُحلّ بالنسبة لمجلد ملف القائمة. يرجع
    المسار المطلق أو None. يرفع RosterError عند: ملف مفقود،
    WAV غير صالح، مدة أقصر من 15ث أو أطول من 30ث.
    """
    clip = entry.get("reference_clip")
    if clip is None:
        return None
    if not isinstance(clip, str) or not clip.strip():
        raise RosterError(
            "الصوت %s: reference_clip يجب أن يكون مسارًا نصيًا "
            "غير فارغ" % (entry.get("id") or "؟"))
    path = os.path.expanduser(clip.strip())
    if not os.path.isabs(path):
        path = os.path.join(base_dir, path)
    path = os.path.normpath(path)
    if not os.path.isfile(path):
        raise RosterError(
            "الصوت %s: المقطع المرجعي غير موجود: %s"
            % (entry.get("id"), path))
    duration = _clip_duration_seconds(path)
    if duration < REF_CLIP_MIN_SECONDS:
        raise RosterError(
            "الصوت %s: المقطع المرجعي قصير جدًا (%.1f ثانية — "
            "الحد الأدنى %d ثانية): %s"
            % (entry.get("id"), duration,
               int(REF_CLIP_MIN_SECONDS), path))
    if duration > REF_CLIP_MAX_SECONDS:
        raise RosterError(
            "الصوت %s: المقطع المرجعي طويل جدًا (%.1f ثانية — "
            "الحد الأقصى %d ثانية): %s"
            % (entry.get("id"), duration,
               int(REF_CLIP_MAX_SECONDS), path))
    return path


def _normalize_voice(entry, base_dir):
    """طبّع مدخل صوت واحد بعد التحقق منه. يرفع RosterError."""
    if not isinstance(entry, dict):
        raise RosterError(
            "مدخل الصوت يجب أن يكون قاموسًا (وصل: %r)" % (entry,))
    voice_id = entry.get("id")
    if not isinstance(voice_id, str) or not voice_id.strip():
        raise RosterError(
            "الصوت بلا id صالح (يجب أن يكون نصًا غير فارغ): %r"
            % (entry,))
    voice_id = voice_id.strip()
    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        raise RosterError(
            "الصوت %s: بلا name صالح (يجب أن يكون نصًا غير فارغ)"
            % voice_id)
    provider = entry.get("provider")
    if provider not in PROVIDERS:
        raise RosterError(
            "الصوت %s: مزود غير معروف: %s (المسموح: %s)"
            % (voice_id, provider, " أو ".join(PROVIDERS)))
    scope = entry.get("scope")
    if not isinstance(scope, str) or not scope.strip():
        raise RosterError(
            "الصوت %s: بلا scope صالح (narrator أو اسم شخصية)"
            % voice_id)
    scope = scope.strip()
    model = entry.get("model")
    if model is not None:
        if not isinstance(model, str) or not model.strip():
            raise RosterError(
                "الصوت %s: model يجب أن يكون نصًا غير فارغ"
                % voice_id)
        model = model.strip()
        if provider == "supertonic-M1" and model != "M1":
            raise RosterError(
                "الصوت %s: موديل supertonic-M1 يجب أن يكون M1 "
                "(وصل: %s)" % (voice_id, model))
    if provider == "piper" and model is None:
        model = DEFAULT_NARRATOR_MODEL if scope == NARRATOR_SCOPE \
            else None
    notes = entry.get("notes")
    if notes is not None and not isinstance(notes, str):
        raise RosterError(
            "الصوت %s: notes يجب أن يكون نصًا" % voice_id)
    return {
        "id": voice_id,
        "name": name.strip(),
        "provider": provider,
        "model": model,
        "reference_clip": _check_reference_clip(entry, base_dir),
        "scope": scope,
        "notes": (notes or "").strip(),
    }


def validate_roster(roster):
    """تحقق من قائمة أصوات مطبّعة (كما يرجعها load_roster).

    يرفع RosterError عند أول خطأ: بلا صوت راوٍ، أو الراوي ليس
    piper، أو راويان، أو شخصية بصوتين. يرجع قائمة تحذيرات
    (فارغة اليوم — محجوزة لفحوص لاحقة لا تُفشل التحميل).
    """
    if not isinstance(roster, dict):
        raise RosterError("القائمة يجب أن تكون قاموسًا")
    voices = roster.get("voices")
    if not isinstance(voices, list) or not voices:
        raise RosterError("القائمة بلا أصوات (voices فارغة)")
    seen_ids = set()
    seen_scopes = set()
    narrators = []
    for voice in voices:
        if not isinstance(voice, dict):
            raise RosterError("مدخل الصوت يجب أن يكون قاموسًا")
        voice_id = voice.get("id")
        if voice_id in seen_ids:
            raise RosterError("معرّف صوت مكرر: %s" % voice_id)
        seen_ids.add(voice_id)
        if voice.get("provider") not in PROVIDERS:
            raise RosterError(
                "الصوت %s: مزود غير معروف: %s (المسموح: %s)"
                % (voice_id, voice.get("provider"),
                   " أو ".join(PROVIDERS)))
        scope = voice.get("scope")
        if scope in seen_scopes:
            if scope == NARRATOR_SCOPE:
                raise RosterError(
                    "صوتا راوٍ في القائمة — الراوي صوت واحد فقط")
            raise RosterError(
                "الشخصية %s لها صوتان في القائمة — صوت واحد "
                "لكل شخصية" % scope)
        seen_scopes.add(scope)
        if scope == NARRATOR_SCOPE:
            narrators.append(voice)
    if not narrators:
        raise RosterError(
            "القائمة بلا صوت راوٍ (scope: narrator)")
    if narrators[0].get("provider") != "piper":
        raise RosterError(
            "صوت الراوي يجب أن يكون piper (وصل: %s)"
            % narrators[0].get("provider"))
    return []


def load_roster(path):
    """حمّل قائمة أصوات من ملف YAML مع تحقق صارم.

    يرفع RosterError برسالة عربية عند: ملف مفقود، YAML غير
    صالح، بنية غير قاموس، voices مفقودة/فارغة، id مكرر، مزود
    غير معروف، مقطع مرجعي مفقود/غير صالح/أقصر من 15ث/أطول
    من 30ث، غياب الراوي، الراوي ليس piper. يرجع
    {"voices": [صوت مطبّع، ...]}.
    """
    if not os.path.isfile(path):
        raise RosterError(
            "ملف قائمة الأصوات غير موجود: %s" % path)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    try:
        import yaml
    except ImportError:
        raise RosterError(
            "مكتبة YAML (PyYAML) غير مثبّتة — لا يمكن قراءة "
            "قائمة الأصوات")
    try:
        data = yaml.safe_load(text)
    except Exception as e:  # yaml.YAMLError وأخواتها
        raise RosterError(
            "ملف قائمة الأصوات ليس YAML صالحًا (%s): %s"
            % (path, e))
    if data is None:
        raise RosterError(
            "ملف قائمة الأصوات فارغ: %s" % path)
    if not isinstance(data, dict):
        raise RosterError(
            "ملف قائمة الأصوات يجب أن يكون قاموسًا (وصل: %s)"
            % type(data).__name__)
    entries = data.get("voices")
    if not isinstance(entries, list) or not entries:
        raise RosterError(
            "ملف قائمة الأصوات بلا أصوات (voices مفقودة أو فارغة): "
            "%s" % path)
    base_dir = os.path.dirname(os.path.abspath(path))
    voices = [_normalize_voice(entry, base_dir)
              for entry in entries]
    roster = {"voices": voices}
    validate_roster(roster)
    return roster


def narrator_voice(roster):
    """صوت الراوي من القائمة (أول scope == narrator)."""
    for voice in roster.get("voices", []):
        if voice.get("scope") == NARRATOR_SCOPE:
            return voice
    return None


def voice_by_scope(roster, scope):
    """صوت شخصية (أو الراوي) حسب scope، أو None إن غاب."""
    for voice in roster.get("voices", []):
        if voice.get("scope") == scope:
            return voice
    return None


# ------------------------------------------------------- تصنيف المتحدثين

#: أفعال قول/سؤال/إجابة تُفتتح بها جملة حوار («قال فلان:»).
_SAY_VERBS = (
    "قال", "قالت", "يقول", "تقول",
    "سأل", "سألت", "يسأل", "تسأل",
    "أجاب", "أجابت", "يجيب", "تجيب",
    "صرخ", "صرخت", "يصرخ", "تصرخ",
    "همس", "همست", "يهمس", "تهمس",
    "رد", "ردت", "يرد", "ترد",
    "نادى", "نادت", "ينادي", "تنادي",
    "صاح", "صاحت", "يصيح", "تصيح",
)

#: كلمات تُنهي اسم المتحدث المكوّن من كلمتين (حال/ظرف بعد الاسم).
_NAME_STOP_WORDS = frozenset((
    "وهو", "وهي", "ثم", "فجأة", "بصوت", "بغضب", "باكيًا", "باكية",
    "ضاحكًا", "ضاحكة", "مندهشًا", "مندهشة", "بهدوء", "بسرعة",
    "بعد", "قبل", "حين", "عندما", "بينما",
))

#: كلمات افتتاحية للسرد — تمنع قراءة «في الصباح:» كاسم متحدث.
_NARRATION_OPENERS = frozenset((
    "في", "كان", "كانت", "عندما", "ذات", "بعد", "قبل", "بينما",
    "وفي", "ثم", "حين", "حينما", "ذات", "فيما", "منذ", "حتى",
))

_ARABIC_WORD = r"[^\s:،؛«»\"“”\-—]+"
_SAY_RE = re.compile(
    r"^[\s«\"“”]*(" + "|".join(_SAY_VERBS) + r")\s+"
    r"(" + _ARABIC_WORD + r"(?:\s+" + _ARABIC_WORD + r")?)"
    r"\s*[:：]")
_NAME_COLON_RE = re.compile(
    r"^[\s«\"“”]*(" + _ARABIC_WORD + r"(?:\s+" + _ARABIC_WORD + r")?)"
    r"\s*[:：]\s*\S")
_BARE_SAY_RE = re.compile(
    r"^[\s«\"“”]*(" + "|".join(_SAY_VERBS) + r")\s*[:：]")
_DASH_RE = re.compile(r"^[\s«\"“”]*[—\-]\s*\S")


def _clean_name(raw):
    """نظّف اسمًا ملتقطًا: أسقط كلمة ثانية من كلمات الإيقاف."""
    parts = raw.strip().split()
    if len(parts) == 2 and parts[1] in _NAME_STOP_WORDS:
        parts = parts[:1]
    return " ".join(parts)


def classify_speakers(lines):
    """صنّف أسطر نص عربي إلى متحدثين بقواعد علامات الحوار فقط.

    يرجع قائمة {line, speaker} بنفس ترتيب الأسطر؛ speaker اسم
    الشخصية أو None للسرد (الراوي). القواعد بالترتيب:
    1. «قال/قالت/سأل/… فلان:» في أول السطر → المتحدث فلان.
    2. «فلان:» في أول السطر (اسم من كلمة أو كلمتين ثم نقطتان
       ونص) → المتحدث فلان — ما لم يبدأ السطر بكلمة سرد.
    3. «قال:» بلا اسم → آخر متحدث مسمّى، وإلا الراوي.
    4. سطر يبدأ بشرطة «—» (دور حوار): يتناوب بين آخر متحدثين
       مسمّيين مختلفين؛ وإن عُرف متحدث واحد فقط نُسب إليه؛
       وبلا متحدث مسمّى فهو سرد للراوي.
    5. أي سطر آخر → سرد (الراوي).
    الأسطر الفارغة تُحفظ كما هي كسرد.
    """
    results = []
    last_speaker = None       # آخر متحدث مسمّى
    previous_speaker = None   # المتحدث المسمّى قبله (للتناوب)
    for raw in lines:
        line = raw if isinstance(raw, str) else str(raw)
        text = line.strip()
        speaker = None
        if text:
            m = _SAY_RE.match(text)
            if m:
                speaker = _clean_name(m.group(2))
            elif _BARE_SAY_RE.match(text):
                speaker = last_speaker
            else:
                m = _NAME_COLON_RE.match(text)
                if m:
                    name = _clean_name(m.group(1))
                    first = name.split()[0]
                    if first not in _NARRATION_OPENERS:
                        speaker = name
                if speaker is None and _DASH_RE.match(text):
                    if previous_speaker is not None:
                        speaker = previous_speaker
                    elif last_speaker is not None:
                        speaker = last_speaker
        if speaker is not None:
            if speaker != last_speaker:
                previous_speaker, last_speaker = last_speaker, speaker
        results.append({"line": line, "speaker": speaker})
    return results


def assign_voices(lines, roster):
    """وزّع أسطرًا على أصوات القائمة حسب المتحدث.

    يرجع (assignments, warnings): assignments قائمة
    {line, speaker, voice_id}؛ والراوي (speaker ‏None) يُسند
    دائمًا إلى صوت الراوي (piper)، وكل شخصية مسماة إلى صوتها
    في القائمة، والمتحدث غير المعروف يُسند إلى الراوي مع
    تحذير عربي في warnings.
    """
    narrator = narrator_voice(roster)
    if narrator is None:
        raise RosterError(
            "القائمة بلا صوت راوٍ (scope: narrator)")
    narrator_id = narrator["id"]
    assignments = []
    warnings = []
    warned = set()
    for item in classify_speakers(lines):
        speaker = item["speaker"]
        if speaker is None:
            voice_id = narrator_id
        else:
            voice = voice_by_scope(roster, speaker)
            if voice is None:
                voice_id = narrator_id
                if speaker not in warned:
                    warned.add(speaker)
                    warnings.append(
                        "المتحدث «%s» ليس في قائمة الأصوات — "
                        "استُخدم صوت الراوي بدلًا منه" % speaker)
            else:
                voice_id = voice["id"]
        assignments.append({"line": item["line"],
                            "speaker": speaker,
                            "voice_id": voice_id})
    return assignments, warnings
