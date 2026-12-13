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
"""
import json
import os
import re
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
    except OSError as e:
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


def _is_request(text):
    norm = yt_research.normalize_ar(text)
    return any(yt_research.normalize_ar(w) in norm
               for w in _REQUEST_WORDS)


def _safe_likes(value):
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def build_proposals(comments, top=10, existing_titles=None):
    """مقترحات قصص من أسئلة/طلبات جمهور حقيقية فقط."""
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
    hooks = [h.strip() for h in hooks if str(h).strip()][:count]
    if len(hooks) < 2:
        raise GrowthKitError("يلزم هوكان مختلفان على الأقل")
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
        json.dump(record, f, ensure_ascii=False, indent=2)
    record["manifest"] = manifest
    _append_jsonl(log_path or DEFAULT_THUMB_LOG,
                  {"event": "created", **record})
    return record


def record_thumb_choice(variant, views=None, source=None,
                        log_path=None, perf_file=None,
                        platform="youtube", published_at=None,
                        duration_s=None):
    """تسجيل اختيار/أداء متغير؛ الأداء لذاكرة الأداء بمصدره."""
    if variant not in ("a", "b", "c"):
        raise GrowthKitError("المتغير a أو b أو c")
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
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def series_add(series, part, platform, url=None, status="published",
               path=None):
    if platform not in PLATFORMS:
        raise GrowthKitError("المنصة: %s" % "/".join(PLATFORMS))
    if not str(series).strip() or int(part) < 1:
        raise GrowthKitError("اسم سلسلة ورقم جزء ≥1 لازمان")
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
            for line in f:
                if line.strip():
                    entries.append(json.loads(line))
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
    if int(days) < 1 or int(per_day) < 1:
        raise GrowthKitError("الأيام ومنشورات اليوم ≥1")
    days, per_day = int(days), int(per_day)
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
        stage, short = "نمو", "55-60 ثانية، معضلة أبكر وأوضح"
    else:
        stage, short = "ثبات", "50-60 ثانية + طويل أسبوعي أقوى"
    return {"followers": followers, "stage": stage,
            "short": short,
            "long": "65-120 ثانية قصة واحدة كاملة (تيك توك)",
            "note": "اقتراح من نمط مسح، لا يغيّر قواعد الصيغة "
                    "المعتمدة ولا الإنتاج تلقائيًا"}
