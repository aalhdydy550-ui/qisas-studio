#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""المفيد فعليًا من «فيديو واي» — 2027-01-01، من الصفر.

سبب الجديد (أمر المستخدم «خد كل ما هو مفيد فعليا»
1 يناير 2027): النسخة الأولى كانت ست بوابات بقيم
منطقية ثابتة في خطة اليوم — بلا مستدعي يقيس حزمة
حقيقية وبلا أثر على الإنتاج، فحُذفت في هذا التعديل
(claim/setup/timeline/project_card الشكلية، مكررة
أصلًا في بوابات الترخيص والبيئة والمظهر). الباقي
المفيد فعليًا لخطنا اليومي ثلاث أدوات تقيس ملفات
حقيقية: تدقيق تشكيل/RTL وموضع كابشن أسفل الصورة
ومطابقة النص المجمد على حزمة فعلية، تقدير تصدير
من مدة/حجم الملف الفعليين، وترتيب متغيرات هوك
محلية ببوابة الاسمين قبل التجميد لا نشر مكرر.

المصدر: منشور Muhammed Aladawy 30 ديسمبر 2026 عن
محرر ريلز عربي محلي ويندوز أولًا؛ مستودعه
aladawymuhammed5-ui/video-way بلا ملف ترخيص ظاهر
وقت فحص 1 يناير 2027 فترخيصه «لم أتحقق» — لا
تثبيت ولا نسخ كود/قوالب، والأنماط من الصفر.
"""
import glob
import json
import os
import re

CHECKED = "2027-01-01"
CAPTION_BASELINE_PCT = 85.16

REJECTED = [
    "تثبيت الأداة أو نسخ كودها وقوالبها بلا ترخيص ظاهر",
    "بوابات شكلية بقيم ثابتة بلا قياس حزمة حقيقية",
    "نشر متغيرات هوك مكررة على المنصات لقياسها",
    "عزل متحدث أو تحسين صوت يعدّل تسجيل عمر الأصلي",
]


def _norm(text):
    text = re.sub(r"[ً-ٰٟ]", "", text or "")
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def _ass_styles_and_dialogues(path):
    styles, dialogues, section = {}, [], None
    play_res_y = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("PlayResY:"):
                play_res_y = int(line.split(":", 1)[1])
            elif line.startswith("["):
                section = line
            elif section == "[V4+ Styles]" and line.startswith("Style:"):
                vals = [v.strip() for v in line[6:].split(",")]
                if len(vals) >= 23:
                    styles[vals[0]] = {
                        "alignment": int(vals[18]),
                        "margin_v": int(vals[21])}
            elif section == "[Events]" and line.startswith("Dialogue:"):
                parts = line[9:].split(",", 9)
                if len(parts) == 10:
                    dialogues.append({
                        "start": parts[1].strip(),
                        "end": parts[2].strip(),
                        "style": parts[3].strip(),
                        "text": parts[9].strip()})
    return play_res_y, styles, dialogues


def _seconds(stamp):
    h, m, s = stamp.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def audit_pack(pack_dir):
    """دقّق حزمة فيديو حقيقية: تشكيل وموضع ونص مجمد.

    يرجع قياسات فعلية من ملفات الحزمة، و«غير متاح»
    صراحة لما غاب — لا قيم افتراضية ناجحة.
    """
    pack_dir = os.path.expanduser(pack_dir)
    ass_files = sorted(glob.glob(os.path.join(pack_dir, "*.ass")))
    if not ass_files:
        return {"ok": False, "reason": "ass_unavailable",
                "detail_ar": "لا ملف ASS في الحزمة فالتدقيق غير متاح"}
    from lib import ass_shaping
    ass = ass_files[0]
    shaping = ass_shaping.audit_ass_file(ass)
    play_y, styles, dialogues = _ass_styles_and_dialogues(ass)
    positions = []
    for name, st in styles.items():
        pct = None
        if play_y:
            pct = round(100.0 * (play_y - st["margin_v"]) / play_y, 2)
        positions.append({"style": name, **st, "baseline_pct": pct,
                          "below_picture": st["alignment"] in (1, 2, 3)})
    caption_text = _norm(" ".join(
        ass_shaping.strip_ass_tags(d["text"]) for d in dialogues))
    script_text = ""
    for cand in ("script.txt", "script.json"):
        p = os.path.join(pack_dir, cand)
        if os.path.isfile(p):
            raw = open(p, encoding="utf-8").read()
            if cand.endswith(".json"):
                try:
                    data = json.loads(raw)
                    raw = data.get("script") or data.get("text") or raw
                except ValueError:
                    raw = raw  # نص خام غير JSON: يُقاس كما هو
            script_text = _norm(raw)
            break
    frozen = None
    if script_text and caption_text:
        cap_words = caption_text.split()
        scr_words = script_text.split()
        common = sum(1 for w in cap_words if w in set(scr_words))
        frozen = {"caption_words": len(cap_words),
                  "script_words": len(scr_words),
                  "caption_in_script_pct": round(
                      100.0 * common / max(1, len(cap_words)), 1)}
    hook_end = (_seconds(dialogues[0]["end"]) if dialogues else None)
    second_hit = None
    for d in dialogues[1:]:
        if _seconds(d["start"]) <= 5.0:
            second_hit = _seconds(d["start"])
    mp4s = [p for p in sorted(glob.glob(os.path.join(pack_dir, "*.mp4")))
            if "scene" not in os.path.basename(p)]
    export = None
    if mp4s:
        main = max(mp4s, key=os.path.getsize)
        export = {"file": os.path.basename(main),
                  "size_bytes": os.path.getsize(main),
                  "caption_end_s": (_seconds(dialogues[-1]["end"])
                                    if dialogues else None)}
    below_ok = bool(positions) and all(
        p["below_picture"] for p in positions)
    return {
        "ok": shaping["ok"] and below_ok,
        "ass_file": os.path.basename(ass),
        "shaping_issues": len(shaping["issues"]),
        "dialogues": shaping["lines_checked"],
        "positions": positions,
        "caption_below_picture": below_ok,
        "frozen_text": frozen,
        "hook_end_s": hook_end,
        "second_hit_start_s": second_hit,
        "export": export,
        "detail_ar": "تشكيل %d مشكلة في %d عبارة، كابشن أسفل "
                     "الصورة %s، هوك ينتهي %sث" % (
                         len(shaping["issues"]),
                         shaping["lines_checked"],
                         "نعم" if below_ok else "لا", hook_end),
    }


def score_hook_variants(variants, hero, antagonist):
    """رتّب متغيرات هوك محلية ببوابة الاسمين والثمن.

    قياس قبل التجميد فقط — لا نشر مكرر لأي متغير.
    """
    scored = []
    for v in variants:
        words = v.split()
        has_price = bool(re.search(r"\d|دينار|جنيه|سنة|يوم|شهر|مليون|ألف", v))
        score = (2 if hero in v else 0) + (2 if antagonist in v else 0) \
            + (1 if has_price else 0) + (1 if len(words) <= 7 else 0)
        scored.append({"variant": v, "words": len(words),
                       "hero": hero in v, "antagonist": antagonist in v,
                       "price_or_time": has_price, "score": score})
    return sorted(scored, key=lambda x: -x["score"])


def plan_video_way_patterns(cfg=None, pack_dir=None):
    """خطة اليوم: تدقيق حزمة حقيقية إن سُمّيت، وإلا إعلان حدّها."""
    if pack_dir:
        audit = audit_pack(pack_dir)
        gates = [{"gate": "real_pack_audit", "ok": audit["ok"],
                  "detail_ar": audit["detail_ar"]}]
        detail = "فيديو واي مفيد فعليًا: " + audit["detail_ar"]
    else:
        gates = [{"gate": "real_pack_audit", "ok": False,
                  "detail_ar": "لا حزمة مسماة اليوم فالتدقيق غير متاح، "
                               "ولا بوابة شكلية بديلة"}]
        detail = ("فيديو واي: لا تثبيت ولا نسخ (ترخيص لم أتحقق)، "
                  "والمفيد تدقيق حزمة حقيقية عند تسميتها فقط")
    return {"paid": False, "network": False, "ok": True,
            "gates": gates, "detail_ar": detail}
