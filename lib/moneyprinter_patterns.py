#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط «موضوع إلى فيديو» من الصفر — ريل MoneyPrinterTurbo
(24 ديسمبر 2026).

الريل يروّج أداة مفتوحة المصدر تحوّل فكرة/كلمة مفتاحية إلى
فيديو جاهز: سيناريو ثم تعليق صوتي وترجمة وتجميع مشاهد.
التحقق المستقل: المشروع حقيقي وMIT، لكن تشغيله الكامل يحتاج
عادة مفاتيح نموذج لغة ومصدر لقطات (تعليقات الريل نفسها:
«API not for free» و«غالية مش مجانية»)، وصوته الافتراضي TTS
لا يحل محل عمر محسن أبدًا، وحقوق اللقطات والموسيقى مسؤولية
المستخدم لا رخصة الكود. لا تثبيت ولا نسخ كود هنا؛ الأنماط
المفيدة أعيد بناؤها بحدودنا:

1. ``topic_to_brief`` — الكلمة المفتاحية وحدها ليست فيديو:
   تتحول إلى موجز فشل مغلق (معارض/ثمن/عبارة بحث/عائلة عبرة)
   ولا جاهزية إنتاج بلا سكربت مجمّد وتسجيل عمر الأصلي.
2. ``stage_plan`` — توقف مرحلي دقيق (``stop_at``) واستئناف
   ببصمات: تغيّر بصمة مرحلة يُبطلها وكل ما بعدها، فلا يُعاد
   استخدام ترجمة/مواد بُنيت على سكربت أو صوت قديم. يكمل
   ``run_resume`` الخشن (script/produce) بمراحل أدق.
3. ``zero_key_route`` — إفصاح قبل التشغيل: أي مرحلة تحتاج
   مفتاحًا/حسابًا/كوكيز أو مبلغًا تُرفض في المسار المجاني،
   والصوت عمر الأصلي فقط (أي TTS رفض)، والمواد بحقوق موثقة.
4. ``material_terms`` + ``rights_gate`` — مصطلحات بصرية لكل
   عبارة سرد حتميًا بلا نموذج، ولا مادة بلا ترخيص مسجل.
5. ``subtitle_source`` + ``align_frozen_phrases`` — نص
   الكابشن عبارات السكربت المجمّد حرفيًا دائمًا، والتوقيت
   وحده من الصوت الفعلي: محاذاة كلمات العبارات المجمّدة
   على طوابع ASR المحلي (whisper) دون أخذ أي كلمة من نص
   ASR؛ نص ASR وحده مسودة لا نشر (تجربة 24 ديسمبر 2026:
   «يخد/سكة» بدل «خد/سكت» لأن تصحيح الأداة الداخلي نفدت
   إشاراته فحفظ نص ASR)، وتقدير تناسبي مسودة، وتوقيت TTS
   مرفوض لأنه لا يطابق صوت عمر.
6. ``batch_manifest`` — بيان دفعة JSON/JSONL بسقف صغير ضد
   الإغراق، بلا أسرار داخل البيان، بلا تكرار موضوع/موعد،
   وبلا تكرار عائلة عبرة في اليوم نفسه (بندا 45 و62)،
   والمهمة بلا تسجيل عمر «تنتظر الصوت» لا جاهزة.

كل الدوال نقية بلا شبكة ولا كتابة ملفات ولا تشغيل أدوات.
"""
import json
import re

STAGES = ("script", "terms", "voice", "subtitles", "materials",
          "compose", "package")
REQUIRED_ROUTE_STAGES = ("script", "voice", "subtitles",
                         "materials", "compose")
SLOTS = ("09:00", "15:00", "20:30", "friday-long")
MAX_BATCH_TASKS = 20
MAX_MANIFEST_BYTES = 65536
_SECRET_KEYS = ("api_key", "apikey", "password", "cookie",
                "cookies", "token", "secret", "authorization")
_ALLOWED_RIGHTS = ("local_original", "cc0", "licensed",
                   "public_domain")
_AR_STOP = frozenset(
    "في من إلى على عن أن إن ما لا لم لن هو هي كان كانت يكون "
    "هذا هذه ذلك تلك مع عند بعد قبل ثم أو و يا له لها به بها "
    "فيه فيها منه منها عليه عليها الذي التي ما زال قد لقد كل "
    "أيضا غير بين لدى نحو دون خلف أمام فوق تحت".split())
_WORD_RE = re.compile(r"[^\w\u0600-\u06FF]+", re.UNICODE)
_DIACRITICS_RE = re.compile(r"[\u064B-\u0652\u0640]")


def _norm(text):
    text = _DIACRITICS_RE.sub("", str(text or ""))
    return " ".join(text.strip().lower().split())


def topic_to_brief(topic, antagonist=None, stakes=None,
                   search_phrase=None, moral_family=None,
                   script_frozen=False, omar_recording_ref=None):
    """كلمة مفتاحية -> موجز؛ لا إنتاج تلقائي من موضوع وحده."""
    problems = []
    if not _norm(topic):
        problems.append("الموضوع فارغ")
    if not _norm(antagonist):
        problems.append("لا معارض مسمّى (بند 45)")
    if not _norm(stakes):
        problems.append("لا ثمن/مهلة مسماة (بند 45)")
    if not _norm(search_phrase):
        problems.append("لا عبارة بحث واحدة (بند 40)")
    if not _norm(moral_family):
        problems.append("لا عائلة عبرة مسجلة (بندا 45 و62)")
    ready_script = not problems
    if not script_frozen:
        problems.append("السكربت غير مجمّد بعد بوابة الناقد (بند 48)")
    if not _norm(omar_recording_ref):
        problems.append("لا تسجيل عمر أصلي مطابق — الإنتاج متوقف")
    return {
        "topic": _norm(topic),
        "antagonist": _norm(antagonist) or None,
        "stakes": _norm(stakes) or None,
        "search_phrase": _norm(search_phrase) or None,
        "moral_family": _norm(moral_family) or None,
        "ready_for_script": ready_script,
        "ready_for_production": not problems,
        "problems": problems,
        "detail_ar": ("جاهز للإنتاج بصوت عمر" if not problems
                      else "موجز فقط — لا فيديو من كلمة مفتاحية وحدها"),
    }


def stage_plan(completed=None, current_fingerprints=None,
               stop_at=None):
    """خطة مراحل: إعادة استخدام الصالح، وإبطال ما بعد المتغير.

    ``completed``: {stage: bool | {"valid": bool,
    "fingerprint": str}}. بصمة حالية مختلفة عن المحفوظة تعني
    أن مدخلات المرحلة تغيرت فتُعاد هي وكل ما بعدها.
    """
    completed = completed or {}
    current = current_fingerprints or {}
    problems = []
    unknown = sorted(set(completed) - set(STAGES))
    if unknown:
        problems.append("مراحل مجهولة: %s" % ", ".join(unknown))
    if stop_at is not None and stop_at not in STAGES:
        problems.append("stop_at مجهولة: %s" % stop_at)
    if problems:
        return {"ok": False, "problems": problems, "reuse": [],
                "redo": [], "invalidated": [], "next_stage": None,
                "stop_at": stop_at}
    reuse, redo, invalidated = [], [], []
    broken = False
    for stage in STAGES:
        entry = completed.get(stage)
        valid = entry is True or (
            isinstance(entry, dict) and entry.get("valid") is True)
        saved_fp = entry.get("fingerprint") if isinstance(
            entry, dict) else None
        cur_fp = current.get(stage)
        if valid and saved_fp is not None and cur_fp is not None \
                and saved_fp != cur_fp:
            valid = False
        if valid and not broken:
            reuse.append(stage)
        else:
            if entry:
                invalidated.append(stage)
            broken = True
            redo.append(stage)
    if stop_at is not None:
        limit = STAGES.index(stop_at)
        redo = [s for s in redo if STAGES.index(s) <= limit]
    return {"ok": True, "problems": [], "reuse": reuse,
            "redo": redo, "invalidated": invalidated,
            "next_stage": redo[0] if redo else None,
            "stop_at": stop_at,
            "detail_ar": ("كل المراحل صالحة" if not redo else
                          "يبدأ من %s" % redo[0])}


def zero_key_route(providers):
    """بوابة المسار المجاني المحلي قبل أي تشغيل.

    كل عنصر: {stage, name, needs_key, paid, needs_account,
    uses_cookies, voice_kind, rights}. أي مفتاح/مبلغ/حساب/
    كوكيز رفض في هذا المسار؛ الصوت عمر الأصلي فقط.
    """
    problems = []
    seen = set()
    for p in providers or []:
        if not isinstance(p, dict):
            problems.append("عنصر مزود غير صالح")
            continue
        stage = p.get("stage")
        name = p.get("name") or stage or "؟"
        if stage not in STAGES:
            problems.append("مرحلة مجهولة عند %s" % name)
            continue
        seen.add(stage)
        if p.get("paid"):
            problems.append("%s مدفوع — لا مبلغ بلا موافقة صريحة" % name)
        if p.get("needs_key"):
            problems.append("%s يحتاج مفتاح API — ليس صفر-مفتاح" % name)
        if p.get("needs_account"):
            problems.append("%s يحتاج حسابًا — خطوة المستخدم وحده" % name)
        if p.get("uses_cookies"):
            problems.append("%s يستخدم كوكيز جلسة — مرفوض (بند 66)" % name)
        voice = p.get("voice_kind")
        if voice == "tts" or (stage == "voice"
                              and voice != "omar_original"):
            problems.append(
                "%s صوت بديل عن عمر محسن — مرفوض دائمًا" % name)
        if stage == "materials" and p.get("rights") not in _ALLOWED_RIGHTS:
            problems.append("%s مواد بلا حقوق موثقة" % name)
    missing = [s for s in REQUIRED_ROUTE_STAGES if s not in seen]
    if missing:
        problems.append("مراحل غائبة: %s" % ", ".join(missing))
    return {"ok": not problems, "problems": problems,
            "stages": sorted(seen),
            "detail_ar": ("مسار محلي صفر-مفتاح بصوت عمر"
                          if not problems else
                          "المسار ليس مجانيًا/محليًا كما يُروَّج")}


def material_terms(phrases, max_terms=3):
    """مصطلحات بصرية حتمية لكل عبارة سرد (بلا نموذج ولا شبكة)."""
    if max_terms < 1:
        raise ValueError("max_terms يجب أن يكون 1 فأكثر")
    out = []
    for i, phrase in enumerate(phrases or []):
        words = _WORD_RE.split(_norm(phrase))
        terms = []
        for w in words:
            if len(w) >= 3 and w not in _AR_STOP and w not in terms:
                terms.append(w)
            if len(terms) >= max_terms:
                break
        out.append({
            "phrase_index": i,
            "terms": terms,
            "query": " ".join(terms),
            "needs_visual": bool(terms),
            "fallback_ar": (None if terms else
                            "عبارة بلا مصطلح بصري — مشهد مرجع "
                            "مجمّد (بند 42) لا بحث مخزون عشوائي"),
        })
    return out


def rights_gate(materials):
    """لا مادة خارجية بلا ترخيص مسجل؛ رخصة الكود لا تغطي الوسائط."""
    problems = []
    for m in materials or []:
        if not isinstance(m, dict):
            problems.append("عنصر مادة غير صالح")
            continue
        name = m.get("name") or m.get("source") or "مادة"
        if m.get("rights") not in _ALLOWED_RIGHTS:
            problems.append("%s بلا حقوق موثقة (%s)"
                            % (name, m.get("rights") or "غير مسجلة"))
        if m.get("attribution_required") and not _norm(
                m.get("attribution_text")):
            problems.append("%s يحتاج نسبة مصدر غير مكتوبة" % name)
    if not materials:
        problems.append("لا مواد مسجلة أصلًا")
    return {"ok": not problems, "problems": problems,
            "count": len(materials or [])}


_PHRASE_SPLIT_RE = re.compile(r"[؟?!.:،؛\n]+")
_SRT_TIME_RE = re.compile(
    r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*"
    r"(\d+):(\d+):(\d+)[,.](\d+)")
_MATCH_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا",
                             "ى": "ي", "ة": "ه", "ؤ": "و",
                             "ئ": "ي"})


def split_frozen_phrases(script):
    """عبارات السكربت المجمّد حرفيًا (تقسيم بعلامات الترقيم
    فقط؛ لا كلمة تُضاف أو تُبدَّل)."""
    return [p.strip() for p in _PHRASE_SPLIT_RE.split(
        str(script or "")) if p.strip()]


def parse_srt_cues(text):
    """إشارات SRT إلى [{start,end,text}] بالثواني؛ نصها
    للتوقيت والمحاذاة فقط لا للعرض."""
    cues, block = [], []
    for line in str(text or "").splitlines() + [""]:
        if line.strip():
            block.append(line.strip())
            continue
        if block:
            m = next((_SRT_TIME_RE.search(b) for b in block
                      if _SRT_TIME_RE.search(b)), None)
            if m:
                g = [int(x) for x in m.groups()]
                cues.append({
                    "start": g[0] * 3600 + g[1] * 60 + g[2]
                             + g[3] / 1000.0,
                    "end": g[4] * 3600 + g[5] * 60 + g[6]
                           + g[7] / 1000.0,
                    "text": " ".join(
                        b for b in block
                        if not _SRT_TIME_RE.search(b)
                        and not b.isdigit())})
            block = []
    return cues


def _match_norm(word):
    return _norm(word).translate(_MATCH_FOLD).strip(
        "؟?!.:،؛\"'«»()")


def _word_similarity(a, b):
    a, b = _match_norm(a), _match_norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    # مسافة تحرير مقيسة: «سكت/سكه» و«خد/يخد» قريبتان بما
    # يكفي للمحاذاة، ونص العرض يبقى المجمّد حرفيًا.
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return 1.0 - prev[-1] / max(len(a), len(b))


def align_frozen_phrases(phrases, asr_cues):
    """محاذاة عبارات مجمّدة على توقيت ASR الفعلي.

    ``phrases``: سكربت مجمّد (نص) أو قائمة عباراته.
    ``asr_cues``: إشارات SRT من الصوت الفعلي (نصها لا
    يُعرض أبدًا). محاذاة كلمات رتيبة (برمجة ديناميكية):
    كل كلمة مجمّدة تأخذ طابع الكلمة المقابلة في ASR
    (مستوفًى داخل إشارتها)، وعبارة الكابشن نصها المجمّد
    حرفيًا من أول كلماتها إلى آخرها. اختلاف عدد العبارات
    عن عدد إشارات ASR لا يكسر شيئًا — وهو ما أسقط تصحيح
    MoneyPrinterTurbo الداخلي في تجربة 24 ديسمبر 2026.
    فشل مغلق: بلا عبارات أو بلا إشارات صالحة لا كابشن.
    """
    if isinstance(phrases, str):
        phrases = split_frozen_phrases(phrases)
    phrases = [str(p).strip() for p in (phrases or [])
               if str(p).strip()]
    cues = [c for c in (asr_cues or [])
            if isinstance(c, dict)
            and type(c.get("start")) in (int, float)
            and type(c.get("end")) in (int, float)
            and c["end"] > c["start"] and _norm(c.get("text"))]
    if not phrases:
        return {"ok": False, "cues": [],
                "problems": ["لا عبارات سكربت مجمّد"]}
    if not cues:
        return {"ok": False, "cues": [],
                "problems": ["لا إشارات توقيت من الصوت الفعلي"]}
    frozen = []  # (phrase_index, word)
    for i, phrase in enumerate(phrases):
        frozen.extend((i, w) for w in phrase.split())
    timed = []  # (word, start, end) من ASR — توقيت فقط
    for cue in cues:
        words = str(cue["text"]).split()
        span = (cue["end"] - cue["start"]) / max(len(words), 1)
        for j, w in enumerate(words):
            timed.append((w, cue["start"] + j * span,
                          cue["start"] + (j + 1) * span))
    # محاذاة رتيبة: تشابه كلمة بكلمة، وفجوة بغرامة ثابتة.
    n, m, gap = len(frozen), len(timed), -0.6
    score = [[0.0] * (m + 1) for _ in range(n + 1)]
    move = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        score[i][0], move[i][0] = i * gap, "frozen_gap"
    for j in range(1, m + 1):
        score[0][j], move[0][j] = j * gap, "asr_gap"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sim = _word_similarity(frozen[i - 1][1],
                                   timed[j - 1][0])
            options = (
                (score[i - 1][j - 1] + 2.0 * sim - 0.5, "pair"),
                (score[i - 1][j] + gap, "frozen_gap"),
                (score[i][j - 1] + gap, "asr_gap"))
            score[i][j], move[i][j] = max(options)
    pairs, i, j = {}, n, m
    while i > 0 and j > 0:
        step = move[i][j]
        if step == "pair":
            pairs[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif step == "frozen_gap":
            i -= 1
        else:
            j -= 1
    if not pairs:
        return {"ok": False, "cues": [],
                "problems": ["المحاذاة لم تجد أي كلمة مقابلة"]}
    # طابع كل كلمة مجمّدة: مقابلتها، أو استيفاء بين جارتيها.
    stamps = [None] * n
    for fi, tj in pairs.items():
        stamps[fi] = (timed[tj][1], timed[tj][2])
    known = sorted(pairs)
    for fi in range(n):
        if stamps[fi] is not None:
            continue
        before = [k for k in known if k < fi]
        after = [k for k in known if k > fi]
        if before and after:
            t0, t1 = stamps[before[-1]][1], stamps[after[0]][0]
            frac = (fi - before[-1]) / (after[0] - before[-1])
            at = t0 + frac * max(t1 - t0, 0.0)
            stamps[fi] = (at, at)
        elif before:
            stamps[fi] = (stamps[before[-1]][1],) * 2
        else:
            stamps[fi] = (stamps[after[0]][0],) * 2
    out, pos = [], 0
    for i, phrase in enumerate(phrases):
        count = len(phrase.split())
        start = stamps[pos][0]
        end = stamps[pos + count - 1][1]
        pos += count
        if out and start < out[-1]["end"]:
            start = out[-1]["end"]
        out.append({"start": round(start, 3),
                    "end": round(max(end, start + 0.4), 3),
                    "text": phrase})
    for i in range(len(out) - 1):
        if out[i]["end"] > out[i + 1]["start"]:
            out[i]["end"] = out[i + 1]["start"]
    return {"ok": True, "cues": out, "problems": [],
            "aligned_words": len(pairs), "frozen_words": n,
            "asr_text_used": False,
            "detail_ar": ("كابشن %d عبارة مجمّدة حرفيًا "
                          "بتوقيت الصوت الفعلي (%d/%d كلمة "
                          "محاذاة)؛ نص ASR لم يُستخدم"
                          % (len(out), len(pairs), n))}


def _srt_stamp(seconds):
    ms = int(round(max(seconds, 0.0) * 1000))
    return "%02d:%02d:%02d,%03d" % (
        ms // 3600000, ms // 60000 % 60, ms // 1000 % 60,
        ms % 1000)


def frozen_caption_srt(phrases, asr_cues):
    """SRT جاهز للتجميع: نص مجمّد حرفيًا، توقيت فعلي."""
    aligned = align_frozen_phrases(phrases, asr_cues)
    if not aligned["ok"]:
        return dict(aligned, srt="")
    blocks = ["%d\n%s --> %s\n%s" % (
        i, _srt_stamp(c["start"]), _srt_stamp(c["end"]),
        c["text"]) for i, c in enumerate(aligned["cues"], 1)]
    return dict(aligned, srt="\n\n".join(blocks) + "\n")


def subtitle_source(sources):
    """اختيار مصدر كابشن بفشل مغلق للنشر: النص مجمّد دائمًا،
    والتوقيت من الصوت الفعلي وحده."""
    sources = sources or {}
    if sources.get("tts_timing"):
        return {"ok": False, "chosen": None, "publishable": False,
                "problems": ["توقيت TTS لا يطابق صوت عمر — مرفوض"]}
    if sources.get("frozen_phrases_asr_timing"):
        return {"ok": True,
                "chosen": "frozen_phrases_asr_timing",
                "publishable": True, "problems": []}
    if sources.get("omar_phrase_timings"):
        return {"ok": True, "chosen": "omar_phrase_timings",
                "publishable": True, "problems": []}
    if sources.get("whisper_local"):
        return {"ok": True, "chosen": "whisper_local_asr_text",
                "publishable": False,
                "problems": ["نص ASR وحده مسودة لا نشر — "
                             "الكابشن عبارات مجمّدة حرفيًا "
                             "وwhisper للتوقيت فقط"]}
    if sources.get("proportional_estimate"):
        return {"ok": True, "chosen": "proportional_estimate",
                "publishable": False,
                "problems": ["تقدير تناسبي مسودة فقط — "
                             "الكابشن المتزامن شرط نشر"]}
    return {"ok": False, "chosen": None, "publishable": False,
            "problems": ["لا مصدر توقيت كابشن"]}


def _find_secret_keys(obj, path=""):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = str(k).lower()
            here = "%s.%s" % (path, k) if path else str(k)
            if any(s in key for s in _SECRET_KEYS):
                found.append(here)
            found.extend(_find_secret_keys(v, here))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found.extend(_find_secret_keys(v, "%s[%d]" % (path, i)))
    return found


def batch_manifest(text, max_tasks=MAX_BATCH_TASKS):
    """تحقق بيان دفعة JSON أو JSONL قبل أي إنتاج جماعي."""
    raw = text if isinstance(text, str) else ""
    if len(raw.encode("utf-8")) > MAX_MANIFEST_BYTES:
        return {"ok": False, "problems": ["البيان أكبر من السقف"],
                "tasks": [], "ready": 0, "waiting_voice": []}
    tasks = None
    stripped = raw.strip()
    if stripped.startswith("["):
        try:
            tasks = json.loads(stripped)
        except ValueError:
            tasks = None
    else:
        tasks = []
        for line in stripped.splitlines():
            if not line.strip():
                continue
            try:
                tasks.append(json.loads(line))
            except ValueError:
                tasks = None
                break
    if not isinstance(tasks, list) or not tasks:
        return {"ok": False,
                "problems": ["بيان غير قابل للقراءة أو فارغ"],
                "tasks": [], "ready": 0, "waiting_voice": []}
    problems = []
    if len(tasks) > max_tasks:
        problems.append("دفعة %d مهمة فوق سقف %d — ضد الإغراق"
                        % (len(tasks), max_tasks))
    secrets = _find_secret_keys(tasks)
    if secrets:
        problems.append("أسرار داخل البيان: %s — البيان بلا مفاتيح أبدًا"
                        % ", ".join(secrets[:5]))
    seen_slot_topic, seen_family_day = set(), set()
    ready, waiting = 0, []
    for i, t in enumerate(tasks):
        if not isinstance(t, dict):
            problems.append("مهمة %d غير صالحة" % i)
            continue
        topic, slot = _norm(t.get("topic")), t.get("slot")
        family, day = _norm(t.get("moral_family")), _norm(t.get("day"))
        if not topic:
            problems.append("مهمة %d بلا موضوع" % i)
        if slot not in SLOTS:
            problems.append("مهمة %d بموعد غير معروف: %s" % (i, slot))
        if not family or not day:
            problems.append("مهمة %d بلا عائلة عبرة/يوم" % i)
        key = (day, slot, topic)
        if topic and key in seen_slot_topic:
            problems.append("تكرار موضوع في الموعد نفسه: %s" % topic)
        seen_slot_topic.add(key)
        fam_key = (day, family)
        if family and day and fam_key in seen_family_day:
            problems.append(
                "عائلة عبرة مكررة في اليوم نفسه: %s (بندا 45 و62)"
                % family)
        seen_family_day.add(fam_key)
        platforms = t.get("platforms") or []
        if len(platforms) != len(set(platforms)):
            problems.append("مهمة %d بمنصة مكررة — لا رفع مكرر" % i)
        if t.get("script_frozen") is not True:
            problems.append("مهمة %d سكربتها غير مجمّد" % i)
        elif not _norm(t.get("omar_recording_ref")):
            waiting.append(topic or i)
        else:
            ready += 1
    return {"ok": not problems, "problems": problems,
            "tasks": tasks, "ready": ready,
            "waiting_voice": waiting,
            "detail_ar": ("دفعة صالحة: %d جاهزة و%d تنتظر صوت عمر"
                          % (ready, len(waiting)))}


def plan_moneyprinter_patterns(cfg=None):
    """خطة أنماط خط الكلمة-لفيديو: بوابات، بلا شبكة/إنفاق."""
    return {
        "paid": False, "network": False,
        "gates": ["topic_to_brief", "stage_plan", "zero_key_route",
                  "rights_gate", "subtitle_source",
                  "align_frozen_phrases", "batch_manifest"],
        "detail_ar": ("موضوع لموجز فشل مغلق ولا إنتاج بلا سكربت "
                      "مجمّد وتسجيل عمر؛ مسار بلا مفتاح/حساب/TTS "
                      "وبوابة حقوق لقطات وكابشن عبارات مجمّدة "
                      "حرفيًا بتوقيت الصوت الفعلي لا نص ASR"),
    }
