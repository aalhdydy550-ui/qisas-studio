#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ميزات نمو مهمة فقط — فوق الموجود بلا تكرار:

- ``proposals``: أسئلة/طلبات جمهور حقيقية (من ملف تعليقات
  تملكه، بصيغة yt-research) ← مقترحات قصص مرقمة للمراجعة،
  مجمعة بالتكرار والإعجاب، مع تنبيه تشابه مع عناوين طابور
  قائمة إن مررتها. لا نشر ولا تعليق مخترع.
- ``thumb-ab``: 2–3 مصغرات للفيديو نفسه بهوكات مختلفة
  (``ab.suggest_hooks_n`` + ``thumbnail.make_thumbnail``
  الموجودتان) مع بيان JSON، و``thumb-record`` يسجل أي متغير
  اختير/أدى في سجل محلي ويربطه بذاكرة الأداء عند توفر
  أرقام حقيقية بمصدرها.
- ``series``: سجل أجزاء قصة واحدة عبر فيسبوك/يوتيوب/تيك توك
  (JSONL خارج المستودع) يبين ما نُشر أين وما ينقص لكل جزء.
- مزايا 2026-12-17 داخل الأمر نفسه: قاموس نطق متراكم، ربط
  احتفاظ بأنواع الجمل، منبّه فيديو بيولّع، قمع كتب/مدونة،
  وبنك أسئلة جمهور حقيقية.
- ``video_improvement_audit``: تدقيق قياسي قبل النشر (هوك/
  كابشن/ثبات صور/مزامنة مشهد مع الصوت/جهارة/تصدير) — صور
  ثابتة فقط، صوت عمر الأصلي تقرير فقط بلا تعديل، وبلا صيغة
  معضلة؛ السؤال المفتوح أول تعليق لا بطاقة نهاية.
"""
import json
import os
from datetime import datetime

from lib import yt_research

DEFAULT_SERIES_FILE = os.path.join(
    os.path.expanduser("~"), ".config", "qisas-studio",
    "series-track.jsonl")
DEFAULT_THUMB_LOG = os.path.join(
    os.path.expanduser("~"), ".config", "qisas-studio",
    "thumb-ab.jsonl")
PLATFORMS = ("facebook", "youtube", "tiktok")
_REQUEST_WORDS = ("عايز", "عاوز", "ياريت", "ممكن", "اعمل", "كمل",
                  "الجزء", "قصة عن", "احكي", "نزل", "انشر")


class GrowthKitError(ValueError):
    """خطأ عربي واضح."""


def _load_json(path, what):
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        raise GrowthKitError("%s غير مقروء: %s" % (what, path))
    except json.JSONDecodeError as e:
        raise GrowthKitError("%s JSON مشوّه (سطر %d): %s"
                             % (what, e.lineno, path))


def load_comments(path):
    data = _load_json(path, "ملف التعليقات")
    if isinstance(data, dict):
        data = data.get("comments") or data.get("items") or []
    if not isinstance(data, list) or not data:
        raise GrowthKitError(
            "ملف التعليقات يحتاج قائمة تعليقات غير فارغة "
            "[{text, likes}] أو {comments:[...]}")
    return data


def _word_tokens(text):
    """كلمات النص مجردة من الترقيم، بلا مطابقة داخل كلمة أخرى.

    المطابقة الجزئية كانت تصنّف «المنزل» طلبًا (فيه «نزل»)
    و«أهلًا» سؤالًا (فيه «هل») — فالحكم على الكلمة كاملة
    بعد تجريد بادئات و/ف/ال الشائعة.
    """
    import re as _re_tok
    tokens = []
    for raw in _re_tok.split(r"[\s،؛:.!?؟«»\"'()\[\]{}|/\\-]+",
                             str(text or "")):
        token = yt_research.normalize_ar(raw).strip()
        if not token:
            continue
        tokens.append(token)
        stripped = token
        for _ in range(2):
            if len(stripped) > 2 and stripped[0] in "وف":
                stripped = stripped[1:]
            elif len(stripped) > 3 and stripped.startswith("ال"):
                stripped = stripped[2:]
            else:
                break
            if stripped and stripped != token:
                tokens.append(stripped)
    return tokens


def _has_word(text, words):
    tokens = set(_word_tokens(text))
    return any(yt_research.normalize_ar(w) in tokens for w in words)


def _is_request(text):
    norm = yt_research.normalize_ar(text)
    if "قصة عن" in norm or "قصه عن" in norm:
        return True
    return _has_word(
        text, [w for w in _REQUEST_WORDS if " " not in w])


def _safe_likes(value):
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _positive_int(value, what):
    """عدد صحيح ≥1 صراحة — السالب/الصفر كان يقطع القوائم بصمت
    (``bank[:-1]``) أو يلغي حد العينة بدل رفضه."""
    if isinstance(value, bool):
        raise GrowthKitError("%s عدد صحيح ≥1" % what)
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise GrowthKitError("%s عدد صحيح ≥1" % what)
    if number < 1 or number != value and type(value) is float:
        raise GrowthKitError("%s عدد صحيح ≥1" % what)
    return number


def build_proposals(comments, top=10, existing_titles=None):
    """مقترحات قصص من أسئلة/طلبات جمهور حقيقية فقط."""
    top = _positive_int(top, "عدد المقترحات")
    clean = []
    for c in comments or []:
        if isinstance(c, dict):
            text = c.get("text")
            if isinstance(text, str) and text.strip():
                clean.append({"text": text,
                              "likes": _safe_likes(c.get("likes"))})
        elif isinstance(c, str) and c.strip():
            clean.append({"text": c, "likes": 0})
    comments = clean
    mined = yt_research.mine_questions(comments, top_n=200)
    groups = {}
    for g in mined["top"]:
        # طلب بلا علامة استفهام يُصنَّف طلبًا لا سؤالًا.
        if _is_request(g["question"]) and "؟" not in g["question"] \
                and "?" not in g["question"]:
            continue
        groups[yt_research.normalize_ar(g["question"])] = dict(
            text=g["question"], count=g["count"],
            likes=g["likes"], kind="سؤال")
    for c in comments:
        text = (c.get("text", "") if isinstance(c, dict)
                else str(c)).strip()
        if not text or not _is_request(text):
            continue
        key = yt_research.normalize_ar(text)
        if key in groups:
            continue
        likes = _safe_likes(c.get("likes")) if isinstance(c, dict) else 0
        g = groups.setdefault(key, {"text": text, "count": 0,
                                    "likes": 0, "kind": "طلب"})
        g["count"] += 1
        g["likes"] += likes
    existing = [yt_research.normalize_ar(t)
                for t in (existing_titles or [])]
    ranked = sorted(groups.values(),
                    key=lambda g: (-g["count"], -g["likes"],
                                   g["text"]))[:top]
    proposals = []
    for i, g in enumerate(ranked, 1):
        norm = yt_research.normalize_ar(g["text"])
        dup = any(norm and (norm in e or e in norm)
                  for e in existing if e)
        proposals.append({
            "rank": i, "kind": g["kind"], "audience_text": g["text"],
            "count": g["count"], "likes": g["likes"],
            "proposal": "قصة تجيب/تلبي: %s" % g["text"],
            "possible_duplicate": dup,
            "status": "للمراجعة — لا نشر تلقائي"})
    return {"comments_seen": len(comments),
            "questions_found": mined["questions_found"],
            "proposals": proposals}


def make_thumb_variants(video, title, out_dir, count=3,
                        hooks=None, make_fn=None, log_path=None):
    """2–3 مصغرات بهوكات مختلفة + بيان وسجل اختيار لاحق."""
    if count not in (2, 3):
        raise GrowthKitError("عدد المتغيرات 2 أو 3 فقط")
    if not os.path.isfile(os.path.expanduser(video)):
        raise GrowthKitError("ملف الفيديو غير موجود: %s" % video)
    if hooks is None:
        from lib import ab as _ab
        hooks, _src = _ab.suggest_hooks_n(title, n=count)
    hooks = [str(h).strip() for h in hooks if str(h).strip()][:count]
    if len(hooks) < 2:
        raise GrowthKitError("يلزم هوكان مختلفان على الأقل")
    if len({yt_research.normalize_ar(h) for h in hooks}) < len(hooks):
        raise GrowthKitError(
            "الهوكات مكررة — متغيرات A/B تحتاج هوكات مختلفة فعلًا")
    if make_fn is None:
        from lib import thumbnail as _th
        make_fn = _th.make_thumbnail
    os.makedirs(os.path.expanduser(out_dir), exist_ok=True)
    variants = []
    for i, hook in enumerate(hooks, 1):
        out = os.path.join(os.path.expanduser(out_dir),
                           "thumb-%s.jpg" % "abc"[i - 1])
        make_fn(os.path.expanduser(video), hook, out)
        variants.append({"variant": "abc"[i - 1], "hook": hook,
                         "path": out})
    record = {"video": os.path.expanduser(video), "title": title,
              "variants": variants,
              "created_at": datetime.now().isoformat(
                  timespec="seconds"),
              "chosen": None}
    manifest = os.path.join(os.path.expanduser(out_dir),
                            "thumb-ab.json")
    with open(manifest, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2, allow_nan=False)
    record["manifest"] = manifest
    _append_jsonl(log_path or DEFAULT_THUMB_LOG,
                  {"event": "created", **record})
    return record


def record_thumb_choice(variant, views=None, source=None,
                        log_path=None, perf_file=None,
                        platform="youtube", published_at=None,
                        duration_s=None):
    """تسجيل اختيار/أداء متغير؛ الأداء لذاكرة الأداء بمصدره."""
    variant = str(variant or "").strip().lower()
    if variant not in ("a", "b", "c"):
        raise GrowthKitError("المتغير a أو b أو c")
    if views is not None:
        try:
            views = int(views)
        except (TypeError, ValueError):
            raise GrowthKitError("المشاهدات رقم صحيح ≥0")
        if views < 0:
            raise GrowthKitError("المشاهدات رقم صحيح ≥0")
    entry = {"event": "choice", "variant": variant,
             "recorded_at": datetime.now().isoformat(
                 timespec="seconds")}
    if views is not None:
        if not source:
            raise GrowthKitError(
                "أرقام الأداء تحتاج مصدرها — لا رقم بلا مصدر")
        entry.update(views=int(views), source=source)
        if perf_file and published_at:
            from lib import perf_memory as _pm
            _pm.append_record({
                "platform": platform,
                "title": "thumb-ab:%s" % variant,
                "hook": variant, "views": int(views),
                "duration_s": duration_s,
                "published_at": published_at,
                "source": source}, path=perf_file)
            entry["perf_recorded"] = True
    _append_jsonl(log_path or DEFAULT_THUMB_LOG, entry)
    return entry


def _append_jsonl(path, entry):
    path = os.path.expanduser(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, allow_nan=False) + "\n")


def series_add(series, part, platform, url=None, status="published",
               path=None):
    if platform not in PLATFORMS:
        raise GrowthKitError("المنصة: %s" % "/".join(PLATFORMS))
    if not str(series).strip():
        raise GrowthKitError("اسم سلسلة ورقم جزء ≥1 لازمان")
    part = _positive_int(part, "رقم الجزء")
    entry = {"series": str(series).strip(), "part": int(part),
             "platform": platform, "url": url, "status": status,
             "recorded_at": datetime.now().isoformat(
                 timespec="seconds")}
    _append_jsonl(path or DEFAULT_SERIES_FILE, entry)
    return entry


def series_show(series=None, path=None):
    path = os.path.expanduser(path or DEFAULT_SERIES_FILE)
    entries = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    raise GrowthKitError(
                        "سجل السلسلة مشوّه في السطر %d: %s"
                        % (lineno, path))
                if not isinstance(entry, dict) or not all(
                        k in entry for k in
                        ("series", "part", "platform")):
                    raise GrowthKitError(
                        "سجل السلسلة ناقص الحقول في السطر %d: %s"
                        % (lineno, path))
                entries.append(entry)
    by = {}
    for e in entries:
        if series and e["series"] != series:
            continue
        by.setdefault(e["series"], {}).setdefault(
            e["part"], {})[e["platform"]] = e
    out = []
    for name in sorted(by):
        parts = []
        for part in sorted(by[name]):
            have = by[name][part]
            parts.append({
                "part": part,
                "published_on": sorted(have),
                "missing_on": [p for p in PLATFORMS
                               if p not in have],
                "urls": {p: have[p].get("url") for p in have}})
        out.append({"series": name, "parts": parts})
    return {"series": out, "entries": len(entries)}


# --- تجربة مواعيد نشر مسجّلة + سلّم مدة (نمط مسح 2026-12-13) ---
# الفكرة المأخوذة كنمط فقط: جرّب مواعيد مرشحة بالتناوب، سجّل
# نتيجة كل موعد، وكرّر حتى تتقارب لأفضل 3 مواعيد لحسابك أنت —
# لا موعد «سحري» عام. الحكم بوسيط عينات حقيقية بمصدرها فقط،
# ولا تغيير كرونات من هنا (اقتراح للمراجعة).

def slot_experiment_plan(candidate_hours, days=9, per_day=3):
    """خطة تناوب مواعيد مرشحة: كل موعد يُجرَّب بالتساوي.

    ``candidate_hours`` ساعات 0-23، ``per_day`` منشورات اليوم
    (قاعدتنا: واحد في كل تشغيل، موزعة على مواعيد اليوم).
    يرجع جدول أيام وعدد تجارب كل موعد وحد العينات للحكم.
    """
    hours = []
    for h in candidate_hours or []:
        try:
            h = int(h)
        except (TypeError, ValueError):
            raise GrowthKitError("ساعة مرشحة غير رقمية: %r" % (h,))
        if not 0 <= h <= 23:
            raise GrowthKitError("ساعة مرشحة خارج 0-23: %d" % h)
        if h not in hours:
            hours.append(h)
    if len(hours) < 2:
        raise GrowthKitError(
            "تجربة المواعيد تحتاج ساعتين مرشحتين على الأقل")
    days = _positive_int(days, "الأيام")
    per_day = _positive_int(per_day, "منشورات اليوم")
    if per_day > len(hours):
        raise GrowthKitError(
            "منشورات اليوم (%d) أكثر من المواعيد المرشحة (%d) — "
            "الموعد نفسه سيتكرر في اليوم الواحد خلاف قاعدة "
            "منشور واحد في كل موعد" % (per_day, len(hours)))
    schedule, counts = [], {h: 0 for h in hours}
    idx = 0
    for day in range(1, days + 1):
        todays = []
        for _ in range(per_day):
            h = hours[idx % len(hours)]
            idx += 1
            counts[h] += 1
            todays.append(h)
        schedule.append({"day": day,
                         "hours": sorted(todays)})
    return {
        "candidate_hours": hours, "days": days,
        "per_day": per_day, "schedule": schedule,
        "trials_per_hour": counts,
        "min_samples_for_verdict": 3,
        "record": "سجّل مشاهدات كل منشور بعد 24 ساعة بمصدرها، "
                  "ثم قيّم بـevaluate_slot_trials؛ لا حكم قبل "
                  "3 عينات للموعد الواحد، ولا تغيير مواعيد "
                  "الكرونات إلا بقرارك بعد الحكم",
    }


def evaluate_slot_trials(trials, min_samples=3, top=3):
    """حكم مواعيد من تجارب مسجلة [{hour, views, source}].

    الوسيط لكل موعد؛ موعد بعينات أقل من الحد يُعلَّم «عينات
    غير كافية» ولا يدخل الترتيب. رقم بلا مصدر مرفوض.
    """
    import statistics
    min_samples = _positive_int(min_samples, "حد العينات")
    top = _positive_int(top, "عدد أفضل المواعيد")
    by_hour = {}
    for t in trials or []:
        if not isinstance(t, dict):
            raise GrowthKitError("تجربة موعد يجب أن تكون كائنًا")
        if not str(t.get("source") or "").strip():
            raise GrowthKitError(
                "رقم مشاهدات بلا مصدر مرفوض — اذكر مصدره")
        try:
            hour, views = int(t["hour"]), float(t["views"])
        except (KeyError, TypeError, ValueError):
            raise GrowthKitError(
                "تجربة موعد تحتاج hour وviews رقميين")
        if not 0 <= hour <= 23 or views < 0:
            raise GrowthKitError("ساعة 0-23 ومشاهدات ≥0")
        by_hour.setdefault(hour, []).append(views)
    ranked, insufficient = [], []
    for hour, vals in sorted(by_hour.items()):
        row = {"hour": hour, "samples": len(vals),
               "median_views": statistics.median(vals)}
        if len(vals) >= int(min_samples):
            ranked.append(row)
        else:
            insufficient.append(row)
    ranked.sort(key=lambda r: -r["median_views"])
    return {
        "ranked": ranked, "insufficient": insufficient,
        "best_hours": [r["hour"] for r in ranked[:int(top)]],
        "verdict": ("أفضل مواعيد حسابك من تجاربك: %s"
                    % "، ".join("%02d:00" % r["hour"]
                                 for r in ranked[:int(top)]))
        if ranked else
        "لا حكم بعد — أكمل التجارب حتى %d عينات للموعد"
        % int(min_samples),
    }


def duration_ladder(followers):
    """سلّم مدة مقترح حسب حجم الحساب، داخل قواعد صيغتنا.

    النمط: ابدأ بالأقصر والأسرع خطّافًا ثم زد المدة مع النمو؛
    الشورت يبقى 50-60 ثانية والطويل قصة كاملة 65-120 لتيك توك.
    اقتراح مراجعة فقط، لا تغيير إنتاج تلقائي.
    """
    try:
        followers = int(followers)
    except (TypeError, ValueError):
        raise GrowthKitError("عدد المتابعين رقم صحيح")
    if followers < 0:
        raise GrowthKitError("عدد المتابعين لا يكون سالبًا")
    if followers < 1000:
        stage, short = "بداية", "50-55 ثانية، خطّاف في أول ثانيتين"
    elif followers < 10000:
        stage, short = "نمو", "55-60 ثانية، عبرة أبكر وأوضح"
    else:
        stage, short = "ثبات", "50-60 ثانية + طويل أسبوعي أقوى"
    return {"followers": followers, "stage": stage,
            "short": short,
            "long": "65-120 ثانية قصة واحدة كاملة (تيك توك)",
            "note": "اقتراح من نمط مسح، لا يغيّر قواعد الصيغة "
                    "المعتمدة ولا الإنتاج تلقائيًا"}


# --- مزايا 2026-12-17: نطق/احتفاظ/طفرة/قمع/أسئلة جمهور ---
# توصيلات داخل growth-kit الموجود، لا أوامر جديدة مكدسة.
# كلها محلية قراءة/تسجيل فقط: لا نشر ولا تعليق ولا دفع.
import re as _re
import statistics as _statistics

DEFAULT_PRONUNCIATION_FILE = os.path.join(
    os.path.expanduser("~"), ".config", "qisas-studio",
    "pronunciation-ar.json")
# بذرة صغيرة لأسماء/أماكن تتكرر في قصصنا ويخطئ فيها Piper
# بلا تشكيل؛ القاموس يتراكم بعدها من أخطاء حقيقية فقط.
PRONUNCIATION_SEED = {
    "مكة": "مَكَّة", "المدينة": "الْمَدِينَة",
    "القاهرة": "الْقَاهِرَة", "بغداد": "بَغْدَاد",
    "دمشق": "دِمَشْق", "القدس": "الْقُدْس",
    "يوسف": "يُوسُف", "إبراهيم": "إِبْرَاهِيم",
    "إسماعيل": "إِسْمَاعِيل", "موسى": "مُوسَى",
    "عيسى": "عِيسَى", "محمد": "مُحَمَّد",
    "عمر": "عُمَر", "خديجة": "خَدِيجَة",
    "فاطمة": "فَاطِمَة", "مريم": "مَرْيَم",
}
_SUSPECT_RE = _re.compile(r"[A-Za-z]|\d")
_WORD_RE = _re.compile(r"[^\s،؛:.!?؟«»\"'()\[\]]+")


def load_pronunciation(path=None):
    """قاموس النطق: بذرة + ما تراكم في ملف المشغّل."""
    merged = dict(PRONUNCIATION_SEED)
    target = os.path.expanduser(path or DEFAULT_PRONUNCIATION_FILE)
    if os.path.exists(target):
        data = _load_json(target, "قاموس النطق")
        if isinstance(data, dict):
            for word, say in data.items():
                if isinstance(say, dict):
                    say = say.get("say", "")
                if word and say:
                    merged[str(word)] = str(say)
    return merged


def pronounce_add(word, say, path=None):
    """أضف/حدّث كلمة في قاموس النطق المتراكم (خارج المستودع)."""
    word, say = (word or "").strip(), (say or "").strip()
    if not word or not say:
        raise GrowthKitError("الكلمة ونطقها المشكول مطلوبان")
    target = os.path.expanduser(path or DEFAULT_PRONUNCIATION_FILE)
    data = {}
    if os.path.exists(target):
        loaded = _load_json(target, "قاموس النطق")
        if isinstance(loaded, dict):
            data = loaded
    data[word] = say
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
    return {"word": word, "say": say, "dictionary_size":
            len(load_pronunciation(target)), "path": target}


def pronounce_check(text, dictionary=None, path=None):
    """فحص قبل التسجيل: طبّق القاموس ونبّه للمشكوك فيه.

    المشكوك: حروف لاتينية/أرقام داخل النص العربي، وكلمات
    طويلة جدًا بلا تشكيل. لا اختراع نطق — التنبيه للمراجعة.
    """
    if not (text or "").strip():
        raise GrowthKitError("نص فارغ لفحص النطق")
    dic = dictionary if dictionary is not None \
        else load_pronunciation(path)
    applied, suspects, out = [], [], text
    # حدود كلمة عربية صريحة: الاستبدال الجزئي كان يشكّل
    # «عمرها» إلى «عُمَرها» (عمر داخل كلمة أخرى) فيفسد نطق
    # السرد اليومي. تُحفظ بادئات و/ف/ال الملتصقة كما هي.
    _letter = r"[\u0621-\u064A\u064B-\u0652\u066E-\u06D3]"
    for word in sorted(dic, key=len, reverse=True):
        pattern = _re.compile(
            r"(?<!%s)(وال|فال|ال|و|ف)?(%s)(?!%s)"
            % (_letter, _re.escape(word), _letter))
        out, count = pattern.subn(
            lambda m: (m.group(1) or "") + dic[word], out)
        if count:
            applied.append({"word": word, "say": dic[word],
                            "count": count})
    for token in _WORD_RE.findall(text):
        if _SUSPECT_RE.search(token):
            suspects.append({"word": token,
                             "reason": "حروف لاتينية/أرقام في نص عربي"})
        elif len(token) >= 11 and token not in dic:
            suspects.append({"word": token,
                             "reason": "كلمة طويلة بلا تشكيل معروف"})
    seen, uniq = set(), []
    for s in suspects:
        if s["word"] not in seen:
            seen.add(s["word"])
            uniq.append(s)
    return {"text_for_tts": out, "applied": applied,
            "suspects": uniq,
            "note": "المشكوك يُراجَع ويُضاف بـpronounce-add "
                    "بعد سماعه، لا يُخمَّن نطقه"}


_SENTENCE_KINDS = ("hook", "second_beat", "background",
                   "escalation", "moral", "other")


def retention_sentence_link(records, min_videos=6):
    """اربط احتفاظ كل فيديو بأنواع جمل افتتاحه.

    records: [{video, retention_pct, sentences:[{kind,start_s}]}]
    الحكم لكل نوع يحتاج عينة كافية؛ دونها «غير كافٍ» صراحة.
    """
    if not records:
        raise GrowthKitError("لا سجلات احتفاظ للربط")
    min_videos = _positive_int(min_videos, "حد عينة الاحتفاظ")
    by_kind = {}
    usable = 0
    for rec in records:
        if not isinstance(rec, dict):
            continue
        try:
            retention = float(rec.get("retention_pct"))
        except (TypeError, ValueError):
            continue
        if retention != retention or not 0.0 <= retention <= 100.0:
            continue
        usable += 1
        kinds = {s.get("kind") for s in rec.get("sentences") or []
                 if isinstance(s, dict)
                 and s.get("kind") in _SENTENCE_KINDS}
        for kind in kinds:
            by_kind.setdefault(kind, []).append(retention)
    if not usable:
        raise GrowthKitError("لا سجل فيه احتفاظ رقمي بمصدره")
    rows = []
    for kind, values in sorted(by_kind.items()):
        rows.append({
            "kind": kind, "videos": len(values),
            "median_retention_pct": round(
                _statistics.median(values), 2),
            "verdict": ("مقاس" if len(values) >= min_videos
                        else "عينة غير كافية للحكم")})
    rows.sort(key=lambda r: r["median_retention_pct"])
    return {"videos": usable, "by_kind": rows,
            "weakest": rows[0] if rows and
            rows[0]["verdict"] == "مقاس" else None,
            "note": "ارتباط لا سببية؛ الحكم بعد عينة كافية "
                    "وبوابة السكربت أولًا"}


def viral_alert(videos, factor=3.0, min_views=200):
    """منبّه «فيديو بيولّع»: سرعة مشاهدات مقابل الوسيط.

    videos: [{title, views, hours, platform}] بأرقام حقيقية.
    يجهّز حزمة تصرف للمراجعة فقط — لا نشر ولا تعليق تلقائي.
    """
    try:
        factor = float(factor)
        min_views = float(min_views)
    except (TypeError, ValueError):
        raise GrowthKitError("عامل الطفرة وحد المشاهدات رقميان")
    if factor <= 1.0 or min_views < 0:
        raise GrowthKitError(
            "عامل الطفرة يجب أن يزيد على 1 وحد المشاهدات ≥0 — "
            "عامل ≤1 يجعل نصف الفيديوهات «طفرة»")
    rows = []
    for v in videos or []:
        if not isinstance(v, dict):
            continue
        try:
            views, hours = float(v["views"]), float(v["hours"])
        except (KeyError, TypeError, ValueError):
            continue
        if hours > 0 and views >= 0:
            rows.append({"title": v.get("title", ""),
                         "platform": v.get("platform", ""),
                         "views": int(views), "hours": hours,
                         "views_per_hour": round(views / hours, 2)})
    if len(rows) < 3:
        raise GrowthKitError(
            "يلزم 3 فيديوهات على الأقل بأرقام حقيقية للوسيط")
    median_vph = _statistics.median(
        r["views_per_hour"] for r in rows)
    alerts = []
    for r in rows:
        ratio = (r["views_per_hour"] / median_vph
                 if median_vph else 0)
        if ratio >= factor and r["views"] >= min_views:
            alerts.append(dict(
                r, ratio=round(ratio, 2),
                action_pack={
                    "pinned_comment":
                        "سؤال مفتوح خاص بهذه القصة يُكتب "
                        "ويُثبَّت يدويًا/بكرون النشر",
                    "sequel": "قصة شقيقة بنفس العلاقة/المكان "
                              "تُجهَّز لموعد النشر التالي",
                    "next_slot": "فيسبوك 20:30 / يوتيوب ~21:00 "
                                 "— لا نشر فوري عشوائي"}))
    return {"median_views_per_hour": round(median_vph, 2),
            "alerts": sorted(alerts, key=lambda a: -a["ratio"]),
            "note": "تنبيه وحزمة مراجعة فقط، لا تصرف تلقائي"}


def funnel_tag(story, platform, date):
    """وسم مصدر موحد لربط فيديو بزيارة كتاب/مدونة."""
    slug = _re.sub(r"\s+", "-", str(story or "").strip())
    platform = str(platform or "").strip().lower()
    date = str(date or "").strip()
    if not slug or not platform or not date:
        raise GrowthKitError("القصة والمنصة والتاريخ مطلوبة للوسم")
    if any("|" in part or "\n" in part
           for part in (slug, platform, date)):
        raise GrowthKitError(
            "وسم القمع بلا «|» أو سطر جديد — الفاصل بنية الوسم")
    return "src=%s|%s|%s" % (slug, platform, date)


def funnel_report(posts):
    """قمع كتب/مدونة: أي قصة جابت زيارات/مهتمين فعلًا.

    posts: [{story, platform, views, visits, interested}]
    أرقام حقيقية فقط؛ الغائب صفر معلن لا تقدير.
    """
    if not posts:
        raise GrowthKitError("لا منشورات بأرقام قمع للقياس")
    rows, totals = [], {"views": 0, "visits": 0, "interested": 0}
    for p in posts:
        if not isinstance(p, dict):
            continue
        row = {"story": p.get("story", ""),
               "platform": p.get("platform", "")}
        for key in totals:
            try:
                row[key] = max(0, int(p.get(key) or 0))
            except (TypeError, ValueError):
                row[key] = 0
            totals[key] += row[key]
        row["visit_rate_pct"] = round(
            100.0 * row["visits"] / row["views"], 3) \
            if row["views"] else None
        rows.append(row)
    rows.sort(key=lambda r: (-r["interested"], -r["visits"]))
    return {"totals": totals, "rows": rows,
            "best": rows[0] if rows and
            (rows[0]["interested"] or rows[0]["visits"]) else None,
            "note": "الحكم على بناء المنتج بعد قياس الطُعم "
                    "7 أيام و20 مهتمًا، لا من انطباع"}


_QUESTION_WORDS = ("ليه", "لماذا", "إزاي", "ازاي", "كيف", "إمتى",
                   "امتى", "مين", "هل", "فين", "أين", "كام")


def question_bank(comments, top=10):
    """بنك أسئلة جمهور حقيقية ← بذور هوكات/قصص للمراجعة.

    عينة التعليقات شبه صفر حاليًا؛ الفارغ يُقال صراحة ولا
    يُخترع سؤال. الاعتراضات (نقد قراءة/صوت) تُوسم منفصلة.
    """
    top = _positive_int(top, "عدد أسئلة البنك")
    bank, seen = [], {}
    for c in comments or []:
        text = str(c.get("text") or "").strip() \
            if isinstance(c, dict) else str(c).strip()
        if not text:
            continue
        is_q = "؟" in text or "?" in text or _has_word(
            text, _QUESTION_WORDS)
        is_objection = _has_word(
            text, ("قراءة", "قراءته", "صوت", "صوته", "نطق",
                   "غلط", "غلطة"))
        if not (is_q or is_objection):
            continue
        key = _re.sub(r"\s+", " ", text)
        likes = _safe_likes(c.get("likes")) \
            if isinstance(c, dict) else 0
        if key in seen:
            seen[key]["count"] += 1
            seen[key]["likes"] += likes
        else:
            entry = {"question": text, "count": 1, "likes": likes,
                     "kind": "اعتراض" if is_objection else "سؤال",
                     "hook_seed": "هوك يبدأ من سؤال الجمهور: "
                                  + text[:60],
                     "status": "للمراجعة — لا نشر تلقائي"}
            seen[key] = entry
            bank.append(entry)
    bank.sort(key=lambda e: (-e["count"], -e["likes"]))
    return {"bank": bank[:top], "total": len(bank),
            "note": ("لا أسئلة جمهور حقيقية بعد — البنك ينتظر "
                     "تعليقات السؤال المفتوح" if not bank
                     else "أسئلة حقيقية فقط، للمراجعة")}


# ─── تدقيق تحسين الفيديو القابل للقياس (2026-12-17) ───
# بحث المستخدم «ابحث عن كل الطرق لتحسين الفيديوهات» قيس على
# أحدث إنتاجات فعلية: هوك ~1.97ث لكن فجوات سرد 7.0–8.2%،
# عبارة كابشن وامضة في كل فيديو، 7 خانات مشاهد بأربع صور
# فريدة فقط وأطول ثبات 8.9–13.8ث، خط أساس كابشن عند 86.7%
# من الارتفاع، وصوت 22.05kHz أحادي. هذه الدالة تجمع القياس
# في مكان واحد داخل growth-kit الموجود (لا أمر جديد)، وتصدر
# تحذيرات وخطة تجارب منفصلة الأبعاد. لا تدّعي أثر احتفاظ:
# الأثر لا يثبت إلا بأرقام المنصات بعد النشر. قواعد ثابتة:
# صور ثابتة بلا حركة، صوت عمر الأصلي لا يُعدَّل أبدًا، ولا
# صيغة معضلة.
VIDEO_AUDIT_TARGETS = {
    "hook_end_max_s": 2.0,
    "second_beat_start_max_s": 5.0,
    "gap_pct_max": 5.0,
    "caption_cps_max": 17.0,
    "caption_min_dwell_s": 0.83,
    "static_hold_max_s": 5.0,
    "caption_baseline_pct": (82.0, 88.0),  # معتمد 2026-12-18: تجربة 85.16% حكمها المستخدم «احسن»
    "caption_side_margin_pct_min": 6.0,
    "piper_lufs": (-17.0, -15.0),
    "true_peak_max_dbtp": -1.0,
    "audio_sample_rate": 48000,
    "tail_after_payoff_max_s": 2.0,
}
_DILEMMA_MARKERS = ("اكتب 1 أو 2", "اكتب 1 او 2", "1 ولا 2")
_DILEMMA_RE = _re.compile(
    r"(?:اكتب|اختر|اختار|علق|علّق)\s+"
    r"(?:1|واحد)\s+(?:او|ولا)\s+(?:2|اثنين|اتنين)\b"
    r"|\b1\s+ولا\s+2\b"
    r"|\bواحد\s+ولا\s+(?:اثنين|اتنين)\b")


def contains_dilemma_formula(text):
    """هل النص يحمل صيغة المعضلة المحذوفة بأي تهجئة شائعة؟

    التطابق الحرفي القديم كان يفوّت «اكتب ١ أو ٢» والأقواس
    والمسافات المضاعفة والسطر الجديد و«اختر/واحد أو اثنين» —
    فيمرّ المحذوف إلى النشر. التطبيع: أرقام عربية/مشرقية،
    تشكيل وتطويل، همزات، وترقيم يتحول لمسافة.
    """
    if not text:
        return False
    norm = str(text)
    for src, dst in (("٠١٢٣٤٥٦٧٨٩", "0123456789"),
                     ("۰۱۲۳۴۵۶۷۸۹", "0123456789")):
        norm = norm.translate(str.maketrans(src, dst))
    norm = _re.sub(r"[\u064B-\u0652\u0640]", "", norm)
    norm = norm.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}))
    norm = _re.sub(r"[^\w\s]", " ", norm, flags=_re.UNICODE)
    norm = _re.sub(r"\s+", " ", norm).strip()
    return bool(_DILEMMA_RE.search(norm))


def _audit_num(value):
    if isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out and abs(out) != float("inf") else None


def _audit_pos(value):
    """رقم موجب صراحة أو None — السالب في أبعاد/معدلات ffprobe
    بيانات مشوّهة لا قياس، وكان يظهر في المخرجات كما هو."""
    out = _audit_num(value)
    return out if out is not None and out > 0 else None


def _audit_items(items):
    rows = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        start, end = _audit_num(item.get("start")), _audit_num(
            item.get("end"))
        if (start is None or end is None or end <= start
                or start < 0):
            continue
        row = dict(item)
        row["start"], row["end"] = start, end
        row["duration_s"] = round(end - start, 3)
        rows.append(row)
    return sorted(rows, key=lambda r: (r["start"], r["end"]))


def _median(values):
    vals = sorted(values)
    if not vals:
        return None
    mid = len(vals) // 2
    if len(vals) % 2:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2.0


def video_improvement_audit(segments, captions=None, scenes=None,
                            probe=None, audio=None,
                            caption_style=None, voice="piper",
                            caption_text="", payoff_end=None):
    """تدقيق قياسي واحد لتحسين فيديو قصير قبل النشر.

    المدخلات بيانات مقاسة/مقروءة فقط: مقاطع سرد timing،
    عبارات كابشن، خانات مشاهد ثابتة، ffprobe، جهارة/قمة،
    ونمط ASS. الغائب يظهر ``measured: False`` ولا يتحول إلى
    نجاح. التحذيرات لا تحجب وحدها عدا مخالفة قاعدة صريحة
    (حركة/معضلة) فتظهر ``severity: error``.
    """
    segs = _audit_items(segments)
    caps = _audit_items(captions)
    shots = _audit_items(scenes)
    probe = probe if isinstance(probe, dict) else {}
    audio = audio if isinstance(audio, dict) else {}
    style = caption_style if isinstance(caption_style, dict) else {}
    warnings = []

    def warn(code, detail, action, severity="warning"):
        warnings.append({"code": code, "severity": severity,
                         "detail_ar": detail, "action_ar": action})

    duration = _audit_pos(probe.get("duration"))
    if duration is None and segs:
        duration = max(s["end"] for s in segs)
    words = sum(len(str(s.get("text") or "").split()) for s in segs)
    gaps = []
    narration_overlaps = 0
    for prev, nxt in zip(segs, segs[1:]):
        gap = nxt["start"] - prev["end"]
        if gap > 0:
            gaps.append(round(gap, 3))
        elif gap < 0:
            narration_overlaps += 1
    gap_total = round(sum(gaps), 3)
    narration = {
        "measured": bool(segs),
        "segments": len(segs),
        "words": words,
        "words_per_minute": (round(words * 60.0 / duration, 1)
                             if duration and words else None),
        "hook_end_s": round(segs[0]["end"], 3) if segs else None,
        "second_beat_start_s": (round(segs[1]["start"], 3)
                                if len(segs) > 1 else None),
        "second_beat_end_s": (round(segs[1]["end"], 3)
                              if len(segs) > 1 else None),
        "gap_total_s": gap_total,
        "gap_pct": (round(100.0 * gap_total / duration, 2)
                    if duration else None),
        "longest_gap_s": max(gaps) if gaps else 0.0,
        "longest_segment_s": (max(s["duration_s"] for s in segs)
                              if segs else None),
        "hook_start_s": round(segs[0]["start"], 3) if segs else None,
        "overlaps": narration_overlaps,
    }
    if not segs:
        warn("timing-missing", "لا مقاطع timing مقاسة",
             "قِس توقيت السرد قبل الحكم على الهوك والإيقاع")
    else:
        if narration["hook_end_s"] > VIDEO_AUDIT_TARGETS[
                "hook_end_max_s"]:
            warn("hook-late",
                 "الهوك ينتهي عند %.2fث" % narration["hook_end_s"],
                 "قصّر الهوك/التسجيل حتى ينتهي قبل 2ث")
        if narration["hook_start_s"] > 0.5:
            warn("hook-start-late",
                 "الهوك يبدأ عند %.2fث — صمت قبل أول كلمة"
                 % narration["hook_start_s"],
                 "ابدأ السرد من أول إطار؛ الصمت الافتتاحي "
                 "يقتل الاحتفاظ قبل الهوك")
        if len(segs) == 1:
            warn("second-beat-missing",
                 "مقطع سرد واحد بلا ضربة ثانية مقاسة",
                 "قسّم السرد عبارات مقاسة؛ الضربة الثانية "
                 "الملموسة قبل 5ث بوابة السكربت")
        if narration_overlaps:
            warn("narration-overlap",
                 "%d تداخل مقاطع سرد" % narration_overlaps,
                 "أصلح حدود المقاطع من توقيت الصوت المقاس")
        if (narration["second_beat_start_s"] is not None and
                narration["second_beat_start_s"] >
                VIDEO_AUDIT_TARGETS["second_beat_start_max_s"]):
            warn("second-beat-late",
                 "الضربة الثانية تبدأ عند %.2fث"
                 % narration["second_beat_start_s"],
                 "قدّم تفصيلة ملموسة/سؤالًا جديدًا قبل 5ث")
        if (narration["gap_pct"] is not None and
                narration["gap_pct"] >
                VIDEO_AUDIT_TARGETS["gap_pct_max"]):
            warn("narration-gaps",
                 "فجوات السرد %.2fث (%.1f%%)"
                 % (gap_total, narration["gap_pct"]),
                 "لPiper فقط: قصّر فواصل المقاطع أو أعد استثمار "
                 "الوقت في وضوح الكلام؛ لا تعدّل تسجيل عمر الأصلي")

    payoff = _audit_num(payoff_end)
    if payoff is None:
        for seg in segs:
            if "العبرة" in str(seg.get("text") or ""):
                payoff = seg["end"]
    if payoff is not None and (
            payoff < 0 or (duration is not None
                           and payoff > duration)):
        # عبرة سالبة/بعد نهاية الفيديو كانت تنتج خطة نهاية
        # سالبة و«ثوانٍ موفرة» أكبر من الفيديو نفسه.
        warn("payoff-invalid",
             "نهاية العبرة %.2fث خارج مدة الفيديو" % payoff,
             "قِس نهاية العبرة من توقيت السرد داخل المدة")
        payoff = None
    tail = (round(duration - payoff, 3)
            if duration is not None and payoff is not None else None)
    narration["payoff_end_s"] = payoff
    narration["tail_after_payoff_s"] = tail
    if tail is not None and tail > VIDEO_AUDIT_TARGETS[
            "tail_after_payoff_max_s"]:
        warn("long-tail", "ذيل بعد العبرة %.2fث" % tail,
             "ادمج السؤال المفتوح مع العبرة أو انقله للكابشن/"
             "أول تعليق، واختبر نهاية على العبرة/حلقة بصرية")

    cps_values, flashing, short_dwell = [], [], []
    overlaps = caption_gaps = empty_phrases = 0
    for cap in caps:
        text = str(cap.get("text") or "").strip()
        if not text:
            # عبارة فارغة كانت تدخل الوسيط بـ0 حرف/ث فتخفي
            # الوامض وتُحسب تغطية بلا نص.
            empty_phrases += 1
            cap["cps"] = None
            continue
        cps = len(text) / cap["duration_s"]
        cap["cps"] = round(cps, 2)
        cps_values.append(cps)
        if cps > VIDEO_AUDIT_TARGETS["caption_cps_max"]:
            flashing.append({"text": text, "cps": round(cps, 2),
                             "start": cap["start"],
                             "end": cap["end"]})
        if cap["duration_s"] < VIDEO_AUDIT_TARGETS[
                "caption_min_dwell_s"]:
            short_dwell.append({"text": text,
                                "duration_s": cap["duration_s"]})
    covered = 0.0
    _union_end = None
    for cap in caps:
        if not str(cap.get("text") or "").strip():
            continue
        if _union_end is None or cap["start"] >= _union_end:
            covered += cap["duration_s"]
            _union_end = cap["end"]
        elif cap["end"] > _union_end:
            covered += cap["end"] - _union_end
            _union_end = cap["end"]
    for prev, nxt in zip(caps, caps[1:]):
        if nxt["start"] < prev["end"]:
            overlaps += 1
        elif nxt["start"] > prev["end"]:
            caption_gaps += 1
    caption_metrics = {
        "measured": bool(caps), "phrases": len(caps),
        "median_cps": (round(_median(cps_values), 2)
                       if cps_values else None),
        "max_cps": round(max(cps_values), 2) if cps_values else None,
        "flashing": flashing, "short_dwell": short_dwell,
        "overlaps": overlaps, "gaps_between_phrases": caption_gaps,
        "empty_phrases": empty_phrases,
        "coverage_pct": (round(100.0 * covered / duration, 2)
                         if duration and caps else None),
    }
    if not caps:
        warn("captions-unmeasured", "لا عبارات كابشن للقياس",
             "مرّر captions.json/ASS؛ لا نجاح مُدّعى بلا قياس")
    if flashing:
        warn("caption-flashing",
             "%d عبارة فوق 17 حرف/ث، أقصاها %.1f"
             % (len(flashing), caption_metrics["max_cps"]),
             "قسّم العبارة عند حد كلمة مقاس من الصوت لا تناسبًا")
    if overlaps:
        warn("caption-overlap", "%d تداخل عبارات" % overlaps,
             "أصلح حدود العبارات من توقيت الكلمات المقاس")
    if empty_phrases:
        warn("caption-empty",
             "%d عبارة كابشن فارغة النص" % empty_phrases,
             "احذف العبارات الفارغة أو املأها من نص السكربت")

    play_x = _audit_pos(style.get("play_res_x")) or _audit_pos(
        probe.get("width"))
    play_y = _audit_pos(style.get("play_res_y")) or _audit_pos(
        probe.get("height"))
    margin_v = _audit_num(style.get("margin_v"))
    margin_l = _audit_num(style.get("margin_l"))
    margin_r = _audit_num(style.get("margin_r"))
    baseline_pct = (round(100.0 * (play_y - margin_v) / play_y, 2)
                    if play_y and margin_v is not None else None)
    side_pct = (round(100.0 * min(margin_l, margin_r) / play_x, 2)
                if play_x and margin_l is not None
                and margin_r is not None else None)
    caption_position = {
        "measured": baseline_pct is not None,
        "baseline_pct": baseline_pct,
        "side_margin_pct": side_pct,
        "target_baseline_pct": list(
            VIDEO_AUDIT_TARGETS["caption_baseline_pct"]),
        "note_ar": "الهدف تجربة منطقة آمنة أسفل الوسط، لا نص "
                   "أعلى الشاشة؛ إرشادات المنصات المنشورة للإعلانات "
                   "أشد من العضوي فلا تُقدَّم كقانون عضوي",
    }
    if baseline_pct is not None:
        lo, hi = VIDEO_AUDIT_TARGETS["caption_baseline_pct"]
        if not lo <= baseline_pct <= hi:
            warn("caption-safe-zone",
                 "خط أساس الكابشن عند %.1f%% من الارتفاع"
                 % baseline_pct,
                 "المعتمد 85.16%% (MarginV ‏190 عند 1280، حكم "
                 "المستخدم «احسن» 2026-12-18) — اضبط الموضع عليه")
    if (side_pct is not None and side_pct <
            VIDEO_AUDIT_TARGETS["caption_side_margin_pct_min"]):
        warn("caption-side-margin",
             "هامش الكابشن الجانبي %.1f%%" % side_pct,
             "ارفع الهامش الجانبي إلى 6%% على الأقل")

    images = [str(s.get("image") or s.get("file") or "")
              for s in shots]
    named = [x for x in images if x]
    holds = [s["duration_s"] for s in shots]
    # الحركة قد تُسجَّل effect/animation/camera لا motion فقط —
    # فحص مفتاح واحد كان يمرّر kenburns مسجلًا كـeffect.
    # Seedance معتمدة في الخط اليومي (2026-12-18) داخل
    # الكريدت المجاني؛ kenburns/بارالاكس/تحريك محلي ممنوع.
    _still_values = ("still", "none", "", "static", "cut",
                     "hard-cut", "hard_cut", "ثابت", "بدون",
                     "قطع", "false", "0", "seedance")
    motion = []
    for shot in shots:
        for key in ("motion", "effect", "animation", "camera"):
            value = shot.get(key)
            if value is True:
                motion.append(key)
            elif value is not None and str(value).strip().lower() \
                    not in _still_values:
                motion.append(str(value).strip().lower())
    scene_overlaps = sum(
        1 for a, b in zip(shots, shots[1:]) if b["start"] < a["end"])
    scene_gaps = [round(b["start"] - a["end"], 3)
                  for a, b in zip(shots, shots[1:])
                  if b["start"] - a["end"] > 1.0]
    visual = {
        "measured": bool(shots), "shots": len(shots),
        "unique_images": len(set(named)) if named else None,
        "repeated_slots": (len(named) - len(set(named))
                           if named else None),
        "consecutive_repeats": sum(
            1 for a, b in zip(images, images[1:]) if a and a == b),
        "cuts_per_10s": (round(max(0, len(shots) - 1) * 10.0 /
                               duration, 2)
                         if duration and shots else None),
        "longest_hold_s": max(holds) if holds else None,
        "holds_over_5s": sum(
            1 for h in holds
            if h > VIDEO_AUDIT_TARGETS["static_hold_max_s"]),
        "motion": motion,
        "scene_overlaps": scene_overlaps,
        "scene_gaps_over_1s": scene_gaps,
        "unnamed_slots": len(shots) - len(named),
    }
    if not shots:
        warn("shots-unmeasured", "لا خانات مشاهد للقياس",
             "مرّر خانات الصور الثابتة وحدودها الزمنية")
    if visual["longest_hold_s"] is not None and visual[
            "longest_hold_s"] > VIDEO_AUDIT_TARGETS[
                "static_hold_max_s"]:
        warn("static-hold",
             "أطول ثبات صورة %.2fث و%d خانة فوق 5ث"
             % (visual["longest_hold_s"], visual["holds_over_5s"]),
             "قصّ عند حدود العبارات بصور مختلفة أو مقطع Seedance؛ "
             "بلا زوم/بان/بارالاكس محلي")
    if visual["repeated_slots"]:
        warn("image-reuse",
             "%d خانة مكررة من %d صورة فريدة"
             % (visual["repeated_slots"], visual["unique_images"]),
             "ولّد/اختر صورة ثابتة مميزة لكل خانة قدر الإمكان")
    if motion:
        warn("motion-forbidden", "حركة مسجلة: %s" % ", ".join(motion),
             "أعد الريندر بصور ثابتة أو حركة Seedance المعتمدة فقط",
             severity="error")
    if scene_overlaps:
        warn("scene-overlap", "%d تداخل خانات مشاهد" % scene_overlaps,
             "حدود المشاهد قصّات صلبة متتابعة بلا تداخل")
    if scene_gaps:
        warn("scene-gap",
             "%d فجوة مشاهد فوق ثانية (أطولها %.2fث)"
             % (len(scene_gaps), max(scene_gaps)),
             "مدّ الصورة الثابتة أو أضف مشهدًا؛ لا فراغ بصري")

    # مزامنة المشهد مع الحدث المنطوق (طلب المستخدم
    # 2026-12-18 «اعمل المشاهد مع الصوت»): كل خانة مشهد
    # يجب أن تبدأ عند بداية عبارتها في السرد المقاس، لا
    # قبلها بزمن يكشف الحدث ولا بعدها بزمن يفوّته.
    # التسامح 0.35ث؛ الغائب غير مقاس لا نجاح.
    _sync_tol = 0.35
    _scene_rows, _lagging = [], []
    for shot in shots:
        if not segs:
            break
        nearest = min(segs, key=lambda s: abs(
            shot["start"] - s["start"]))
        delta = round(shot["start"] - nearest["start"], 3)
        row = {"scene_start_s": shot["start"],
               "segment_start_s": nearest["start"],
               "delta_s": delta,
               "segment_text": str(nearest.get("text") or "")[:80],
               "synced": abs(delta) <= _sync_tol}
        _scene_rows.append(row)
        if not row["synced"]:
            _lagging.append(row)
    # التغطية: عبارة داخل مدة مشهد (مشهد واحد يغطي
    # عبارات عدة)؛ والمزامنة عند بداية المشهد أعلاه.
    _covered_segs = sum(
        1 for s in segs
        if any(sh["start"] - _sync_tol <= s["start"] < sh["end"]
               for sh in shots))
    scene_sync = {
        "measured": bool(shots and segs),
        "tolerance_s": _sync_tol,
        "scenes": _scene_rows,
        "lagging": _lagging,
        "segments_covered": _covered_segs if segs else None,
        "segments_total": len(segs) or None,
        "coverage_pct": (round(100.0 * _covered_segs / len(segs), 1)
                         if segs and shots else None),
        "max_abs_delta_s": (max(abs(r["delta_s"])
                                for r in _scene_rows)
                            if _scene_rows else None),
    }
    if _lagging:
        warn("scene-voice-desync",
             "%d مشهدًا لا يبدأ مع عبارته (أقصى انحراف %.2fث)"
             % (len(_lagging), scene_sync["max_abs_delta_s"]),
             "حرّك بداية كل مشهد إلى بداية عبارته المقاسة "
             "من الصوت؛ صور ثابتة وقصّ صلب فقط")
    if (scene_sync["coverage_pct"] is not None
            and scene_sync["coverage_pct"] < 100.0):
        warn("scene-event-coverage",
             "مشاهد تغطي %.0f%% من عبارات السرد"
             % scene_sync["coverage_pct"],
             "أضف مشهدًا ثابتًا لكل عبارة حدث بلا مشهد، "
             "يبدأ مع صوتها")

    loudness = _audit_num(audio.get("loudness_lufs"))
    peak = _audit_num(audio.get("true_peak_dbtp"))
    if peak is None:
        peak = _audit_num(audio.get("true_peak_dbfs"))
    # صيغ اسم الصوت الأصلي فقط — «omar-original» كان يُعامل
    # Piper فيقترح التدقيق تطبيع صوت عمر المحظور تعديله.
    is_omar = str(voice or "").strip().lower() in (
        "omar", "omar-original", "omar_original", "omar original",
        "عمر", "عمر محسن")
    audio_metrics = {
        "measured": loudness is not None or peak is not None,
        "voice": "omar-original" if is_omar else str(voice or ""),
        "loudness_lufs": loudness, "true_peak_dbtp": peak,
        "action": ("report-only: لا تطبيع ولا تعديل مستوى/إيقاع/"
                   "طبقة لصوت عمر الأصلي" if is_omar else
                   "Piper/مزيج غير أصلي: هدف ‎-16±1 LUFS وقمة "
                   "≤‎-1dBTP"),
    }
    if not is_omar and loudness is not None:
        lo, hi = VIDEO_AUDIT_TARGETS["piper_lufs"]
        if not lo <= loudness <= hi:
            warn("loudness", "الجهارة %.2f LUFS" % loudness,
                 "طبّع مزيج Piper فقط إلى نحو ‎-16 LUFS")
    if not is_omar and peak is not None and peak > VIDEO_AUDIT_TARGETS[
            "true_peak_max_dbtp"]:
        warn("true-peak", "القمة الحقيقية %.2f dBTP" % peak,
             "اخفض سقف المزيج إلى ‎-1dBTP أو أقل قبل الترميز")

    width, height = _audit_pos(probe.get("width")), _audit_pos(
        probe.get("height"))
    source_w = _audit_pos(probe.get("source_width"))
    source_h = _audit_pos(probe.get("source_height"))
    export = {
        "measured": bool(probe), "duration_s": duration,
        "width": int(width) if width else None,
        "height": int(height) if height else None,
        "fps": _audit_pos(probe.get("fps")),
        "video_bitrate": _audit_pos(probe.get("video_bitrate")),
        "audio_bitrate": _audit_pos(probe.get("audio_bitrate")),
        "audio_sample_rate": _audit_pos(probe.get("sample_rate")),
        "audio_channels": _audit_pos(probe.get("channels")),
        "source_width": int(source_w) if source_w else None,
        "source_height": int(source_h) if source_h else None,
        "upscale_without_detail": bool(
            width and source_w and width > source_w),
    }
    if export["upscale_without_detail"]:
        warn("fake-upscale",
             "تصدير %dpx من مصدر %dpx" % (width, source_w),
             "لا تدّعِ جودة أعلى؛ اطلب مصدرًا أعلى دقة فعلًا أو "
             "صدّر بمقاس المصدر مع ترميز نظيف")
    if (export["audio_sample_rate"] is not None and
            export["audio_sample_rate"] <
            VIDEO_AUDIT_TARGETS["audio_sample_rate"]):
        warn("audio-sample-rate",
             "معدل الصوت %dHz" % export["audio_sample_rate"],
             "صدّر AAC عند 48kHz؛ لعمر الأصلي هذا ترميز حاوية "
             "فقط بلا تغيير مستوى/إيقاع/طبقة، ويُقاس قبل/بعد")

    all_text = " ".join(
        [str(caption_text or "")] +
        [str(s.get("text") or "") for s in segs] +
        [str(c.get("text") or "") for c in caps] +
        [str(s.get(key) or "") for s in shots
         for key in ("text", "overlay", "title", "caption")])
    dilemma_present = contains_dilemma_formula(all_text)
    if dilemma_present:
        warn("dilemma-present", "صيغة المعضلة المحذوفة حاضرة",
             "احذفها من الكابشن والتراكب وبطاقة النهاية",
             severity="error")

    # خطط إصلاح قابلة للتنفيذ من القياس نفسه (2026-12-18):
    # نهاية على العبرة، صور مميزة لكل خانة، وتقسيم
    # العبارات الوامضة — خطط فقط، لا تعديل صوت عمر ولا
    # حدود كابشن مخترعة بلا توقيت كلمات مقاس.
    _tail_max = VIDEO_AUDIT_TARGETS["tail_after_payoff_max_s"]
    if duration is not None and payoff is not None:
        _rec_end = round(min(duration, payoff + _tail_max), 3)
        ending_plan = {
            "measured": True,
            "payoff_end_s": payoff,
            "current_end_s": round(duration, 3),
            "recommended_end_s": _rec_end,
            "seconds_saved": round(duration - _rec_end, 3),
            "resulting_duration_s": _rec_end,
            "within_50_60": 50.0 <= _rec_end <= 60.0,
            "action_ar": (
                "انهِ على العبرة/بعدها ≤2ث وانقل السؤال "
                "المفتوح لأول تعليق"
                if duration - _rec_end > 0 else
                "الذيل ضمن الهدف؛ لا قصّ مطلوب"),
        }
        if (duration - _rec_end > 0
                and not ending_plan["within_50_60"]):
            ending_plan["action_ar"] += (
                " — لكن الناتج خارج 50–60ث، فادمج السؤال "
                "مع العبرة بدل قصّ أعمى")
    else:
        ending_plan = {"measured": False,
                       "action_ar": "لا نهاية عبرة مقاسة"}
    image_plan = {
        "measured": bool(named),
        "shots": len(shots),
        "unnamed_slots": visual["unnamed_slots"],
        "unique_images": visual["unique_images"],
        "needed_unique": len(shots) if shots else None,
        "deficit": (max(0, len(shots) - len(set(named)))
                    if named else None),
        "consecutive_repeat_starts_s": [
            shots[i]["start"] for i in range(1, len(images))
            if images[i] and images[i] == images[i - 1]],
        "action_ar": ("ولّد/اختر صورة ثابتة مميزة لكل خانة؛ "
                      "القصّ المختلف من نفس الصورة لا يُحسب "
                      "صورة جديدة"),
    }
    caption_repair_plan = []
    for flash in flashing:
        _dur = max(0.01, flash["end"] - flash["start"])
        _max_chars = max(8, int(
            VIDEO_AUDIT_TARGETS["caption_cps_max"] * _dur))
        _chunks, _cur = [], ""
        for _word in flash["text"].split():
            _cand = (_cur + " " + _word).strip()
            if _cur and len(_cand) > _max_chars:
                _chunks.append(_cur)
                _cur = _word
            else:
                _cur = _cand
        if _cur:
            _chunks.append(_cur)
        caption_repair_plan.append({
            "start_s": flash["start"], "end_s": flash["end"],
            "cps": flash["cps"], "chunks": _chunks,
            "splittable": len(_chunks) > 1,
            "note_ar": ("حدود القطع عند حدود كلمات مقاسة من "
                        "الصوت (faster-whisper)، لا تناسبًا"
                        if len(_chunks) > 1 else
                        "كلمة/عبارة واحدة لا تنقسم عند حد كلمة — "
                        "أطِل زمن عرضها من توقيت الصوت أو قصّر "
                        "نصها؛ التقسيم وحده لا يصلحها"),
        })

    experiments = [
        {"dimension": "caption-safe-zone",
         "change_ar": "خط أساس 60–68% بدل أسفل الإطار",
         "judge_ar": "احتفاظ فيسبوك/يوتيوب ووضوح الإطار؛ "
                     "لا حكم من يوم واحد"},
        {"dimension": "static-cadence",
         "change_ar": "قصّ ثابت عند كل عبارة، أطول ثبات ≤5ث",
         "judge_ar": "احتفاظ ومتوسط مشاهدة مقابل خط الأساس"},
        {"dimension": "measured-captions",
         "change_ar": "حدود كلمات faster-whisper مع نص السكربت "
                      "الأصلي، صفر عبارة فوق 17 حرف/ث",
         "judge_ar": "مزامنة مقاسة واحتفاظ؛ النص لا يُستبدل "
                     "بتفريغ Whisper"},
        {"dimension": "piper-audio",
         "change_ar": "‎-16±1 LUFS، قمة ≤‎-1dBTP، AAC 48kHz",
         "judge_ar": "قياس ملف فقط؛ عمر الأصلي خارج التجربة"},
        {"dimension": "ending",
         "change_ar": "ذيل بعد العبرة ≤2ث أو نهاية على العبرة",
         "judge_ar": "إكمال/إعادة مشاهدة وتعليقات سؤال مفتوح"},
    ]
    return {
        "measured": bool(segs),
        # الغائب ليس نجاحًا: بلا مقاطع مقاسة ok=False صراحة،
        # وإلا ادّعى تدقيق فارغ أن الفيديو سليم.
        "ok": bool(segs) and not any(
            w["severity"] == "error" for w in warnings),
        "duration_s": round(duration, 3) if duration else None,
        "narration": narration, "captions": caption_metrics,
        "caption_position": caption_position, "visual": visual,
        "scene_sync": scene_sync, "ending_plan": ending_plan,
        "image_plan": image_plan,
        "caption_repair_plan": caption_repair_plan,
        "audio": audio_metrics, "export": export,
        "rules": {"still_images_only": not motion,
                  "omar_original_untouched": True,
                  "dilemma_absent": not dilemma_present},
        "warnings": warnings, "experiments": experiments,
        "detail_ar": ("تدقيق تحسين فيديو: هوك %sث، فجوات %s%%، "
                      "كابشن أقصى %s حرف/ث، أطول ثبات %sث، "
                      "%d تحذيرًا" % (
                          narration["hook_end_s"],
                          narration["gap_pct"],
                          caption_metrics["max_cps"],
                          visual["longest_hold_s"], len(warnings))),
        "note_ar": "قياس ملف/توقيت فقط؛ تحسّن الاحتفاظ لا يُدّعى "
                   "إلا بأرقام المنصات بعد النشر وبمعيار مسبق",
    }
