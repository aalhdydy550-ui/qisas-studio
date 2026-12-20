#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة لقطات وحزمة تسليم — أنماط youtube-ai-video-editing-system من الصفر.

المصدر المفحوص ساكنًا (2026-12-16): palash-alt/
youtube-ai-video-editing-system — مستودعه صفحة هبوط فقط
(README + index.html + صور) لسكربت إعداد PowerShell على
Windows 10/11 يُنزَّل من الإنترنت، بترخيص MIT مع علامة TEIN
خارج المنح. فحص أمان النظام رفض محتواه فلم يُثبَّت ولم
يُشغَّل ولم يُنزَّل سكربته، وهو أصلًا لا يعمل على لينكس.
البديل أنماط عامة معاد بناؤها من الصفر بما يناسب خطنا
(راوٍ Piper/صوتنا، كتابة مقاسة من الصوت، نص أسفل الصورة):
- ``session``: خطة جلسة تسجيل/تعليق من نصنا: تقدير زمن
  القراءة بسرعة كلمات/دقيقة، تقسيم عبارات، علامات تعثّر،
  وشجرة مجلدات اللقطة (صوت/نص/بيانات/تقرير) — بلا ميكروفون
  متصفح ولا تعرّف كلام خارجي.
- ``candidate``: خطة قصّ مرشحة من لقطات مقيّمة: أفضل لقطة
  لكل مقطع بهوامش مصدر محفوظة (handles)، في ملف مقترح
  منفصل لا يمس الخطة النشطة — الإنسان يعتمد.
- ``drift``: تقدير إزاحة وانحراف مزامنة كاميرا/صوت من
  نقطتي ارتكاز، وتصحيح زمن بهما — حساب محلي صرف.
- ``handoff``: حزمة تسليم للمونتاج: قائمة ملفات متوقعة
  (صوت معتمد/نص/خطة مرتبطة بالمصدر/لوحات/ترجمة/بيان
  توقيت) وفحص الناقص من قائمة موجودة — بلا محرر تجاري.
- ``review``: قائمة مراجعة حواف: صمت الموجة ليس دليل انتهاء
  كلمة، أعلام تفريغ مشبوهة، وفحص هوامش قبل الاعتماد.
"""
import json

CARD = {
    "sources": ["palash-alt/youtube-ai-video-editing-system "
                "(فحص ساكن 2026-12-16، لم يُثبَّت ولم يُشغَّل)"],
    "taken": ["جلسة لقطات: نص/بيانات/تقرير في مجلد واحد",
              "خطة قصّ مرشحة منفصلة عن النشطة والإنسان يعتمد",
              "هوامش مصدر محفوظة وربط باللقطات الأصلية",
              "تقدير إزاحة/انحراف مزامنة من نقطتي ارتكاز",
              "حزمة تسليم متوقعة الملفات وفحص الناقص",
              "مراجعة حواف: الصمت ليس دليل انتهاء كلمة"],
    "rejected": ["سكربت PowerShell يُنزَّل من الإنترنت (Windows فقط)",
                 "تعرّف كلام متصفح يرسل الصوت لخدمة البائع",
                 "وضع عرض شبكة محلية لشاشة ثانية",
                 "قوالب/لوحات/علامة TEIN الخاصة بالمشروع",
                 "قيادة محررات تجارية (Resolve/Premiere)"],
}

HANDOFF_EXPECTED = [
    ("approved_audio", "الصوت المعتمد (WAV)"),
    ("transcript", "نص التفريغ بتوقيت كلمات"),
    ("cut_plan", "خطة القص المرتبطة بالمصدر"),
    ("boards", "اللوحات المرسومة"),
    ("captions", "ملف الترجمة/الكتابة المتزامنة"),
    ("timing_manifest", "بيان التوقيت"),
    ("checklist", "قائمة إنهاء المونتاج"),
]


def session(script, wpm=150):
    """خطة جلسة من نص: زمن قراءة وعبارات وشجرة مجلدات."""
    lines = [s.strip() for s in str(script).replace("|", "\n")
             .splitlines() if s.strip()]
    if not lines:
        raise ValueError("النص فارغ — مرّر --text بسطور مفصولة بـ|")
    if wpm <= 0:
        raise ValueError("سرعة القراءة يجب أن تكون موجبة")
    phrases, t = [], 0.0
    for line in lines:
        words = len(line.split())
        dur = words / wpm * 60.0
        phrases.append({"text": line, "words": words,
                        "start_s": round(t, 2),
                        "end_s": round(t + dur, 2)})
        t += dur
    return {
        "phrases": phrases,
        "total_words": sum(p["words"] for p in phrases),
        "estimated_s": round(t, 2),
        "wpm": wpm,
        "fits_short_50_60": 50.0 <= t <= 60.0,
        "take_folder": ["audio/", "script.txt", "take-meta.json",
                        "captions.srt", "take-report.md"],
        "flub_rule_ar": "علّم التعثّر لحظته وأعد العبارة فقط؛ "
                        "لا تحذف الأصل أبدًا",
        "note_ar": "تقدير إيقاع فقط — التوقيت النهائي يُقاس من "
                   "الصوت الفعلي (faster-whisper) لا من التقدير",
    }


def candidate(takes, handle_s=0.25):
    """خطة قصّ مرشحة: أفضل لقطة لكل مقطع، بهوامش محفوظة.

    takes: قائمة قواميس {segment, take, start_s, end_s, score}.
    الناتج مقترح منفصل — لا يعدّل أي خطة نشطة.
    """
    if not takes:
        raise ValueError("لا لقطات — مرّر --file JSON بقائمة لقطات")
    if handle_s < 0:
        raise ValueError("الهامش لا يكون سالبًا")
    best = {}
    for tk in takes:
        seg = str(tk.get("segment", "")).strip()
        if not seg:
            raise ValueError("لقطة بلا مقطع (segment)")
        start, end = float(tk["start_s"]), float(tk["end_s"])
        if end <= start:
            raise ValueError("نهاية لقطة قبل بدايتها: %s" % seg)
        score = float(tk.get("score", 0))
        if seg not in best or score > best[seg]["score"]:
            best[seg] = {"segment": seg,
                         "take": str(tk.get("take", "")),
                         "source_start_s": round(
                             max(0.0, start - handle_s), 3),
                         "source_end_s": round(end + handle_s, 3),
                         "score": score}
    plan = [best[k] for k in sorted(best)]
    total = round(sum(p["source_end_s"] - p["source_start_s"]
                      for p in plan), 3)
    return {"proposal_only": True, "plan": plan,
            "segments": len(plan), "total_s": total,
            "handle_s": handle_s,
            "rule_ar": "مقترح في ملف منفصل — الخطة النشطة لا "
                       "تُمسّ، والاعتماد للإنسان بعد السماع"}


def drift(a1, b1, a2, b2, at=None):
    """إزاحة/انحراف من نقطتي ارتكاز: زمن أ ↔ زمن ب."""
    if a2 == a1:
        raise ValueError("نقطتا الارتكاز على المحور الأول متطابقتان")
    rate = (b2 - b1) / (a2 - a1)
    offset = b1 - rate * a1
    out = {"offset_s": round(offset, 6),
           "rate": round(rate, 8),
           "drift_ppm": round((rate - 1.0) * 1e6, 2),
           "verdict_ar": ("انحراف مهمل" if abs(rate - 1.0) < 1e-5
                          else "صحّح بالانحراف قبل القص")}
    if at is not None:
        out["corrected_s"] = round(offset + rate * float(at), 6)
    return out


def handoff(present):
    """فحص حزمة تسليم: المتوقع مقابل الموجود (أسماء مفاتيح)."""
    have = {str(p).strip() for p in present if str(p).strip()}
    items = [{"key": k, "label_ar": label, "present": k in have}
             for k, label in HANDOFF_EXPECTED]
    missing = [i["key"] for i in items if not i["present"]]
    return {"items": items, "missing": missing,
            "complete": not missing,
            "rule_ar": "حزمة ناقصة لا تُسلَّم — أكمل الناقص "
                       "أو وثّق سبب غيابه"}


def review(edges):
    """مراجعة حواف قصّ: أعلام صمت/تفريغ/هامش قبل الاعتماد."""
    if not edges:
        raise ValueError("لا حواف — مرّر --file JSON بقائمة حواف")
    flagged = []
    for e in edges:
        reasons = []
        if e.get("silence_only"):
            reasons.append("حافة مبنية على صمت الموجة فقط — "
                           "اسمع قبل القص")
        if e.get("transcript_suspect"):
            reasons.append("تفريغ مشبوه عند الحافة — قارن بالسماع")
        if float(e.get("handle_s", 0)) <= 0:
            reasons.append("بلا هامش مصدر — أعد الهامش")
        if reasons:
            flagged.append({"edge": str(e.get("edge", "")),
                            "reasons_ar": reasons})
    return {"edges": len(edges), "flagged": flagged,
            "clean": not flagged,
            "rule_ar": "المقترح لا يُعتمد بحواف معلّمة دون سماع"}


def _load_json_list(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        data = data.get("takes") or data.get("edges") or []
    if not isinstance(data, list):
        raise ValueError("الملف يجب أن يحمل قائمة JSON")
    return data


def dispatch(args):
    action = args.action
    if action == "card":
        return {"card": CARD}
    if action == "session":
        return session(args.text, wpm=args.wpm)
    if action == "candidate":
        return candidate(_load_json_list(args.file),
                         handle_s=args.handle)
    if action == "drift":
        return drift(args.a1, args.b1, args.a2, args.b2,
                     at=args.at if args.at >= 0 else None)
    if action == "handoff":
        present = [p for p in str(args.present).split(",")]
        return handoff(present)
    if action == "review":
        return review(_load_json_list(args.file))
    raise ValueError("إجراء غير معروف: %s" % action)


def _human(result):
    if "card" in result:
        c = result["card"]
        return ("المأخوذ: " + "؛ ".join(c["taken"]) +
                "\nالمرفوض: " + "؛ ".join(c["rejected"]))
    if "phrases" in result:
        return ("جلسة: %d عبارة، %d كلمة، تقدير %.1f ثانية%s"
                % (len(result["phrases"]), result["total_words"],
                   result["estimated_s"],
                   " (ضمن 50–60)" if result["fits_short_50_60"]
                   else " (خارج 50–60)"))
    if "proposal_only" in result:
        return ("خطة مرشحة: %d مقطعًا، %.1f ثانية — مقترح فقط، "
                "الاعتماد بعد السماع"
                % (result["segments"], result["total_s"]))
    if "drift_ppm" in result:
        return ("إزاحة %.3f ثانية، انحراف %.1f ppm — %s"
                % (result["offset_s"], result["drift_ppm"],
                   result["verdict_ar"]))
    if "missing" in result:
        return ("حزمة التسليم مكتملة" if result["complete"]
                else "ناقص: " + "، ".join(result["missing"]))
    if "flagged" in result:
        return ("الحواف نظيفة" if result["clean"]
                else "%d حافة معلّمة تحتاج سماعًا"
                     % len(result["flagged"]))
    return json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "take-kit",
        help="عدّة لقطات وحزمة تسليم أصلية (أنماط "
             "youtube-ai-video-editing-system من الصفر بلا "
             "تثبيته ولا PowerShell ولا شبكة): session خطة "
             "جلسة، candidate قصّ مرشح منفصل، drift مزامنة، "
             "handoff حزمة تسليم، review مراجعة حواف")
    p.add_argument("action", choices=[
        "card", "session", "candidate", "drift", "handoff",
        "review"])
    p.add_argument("--text", default="",
                   help="سطور النص مفصولة بـ| (session)")
    p.add_argument("--wpm", type=float, default=150.0,
                   help="سرعة قراءة كلمات/دقيقة (session)")
    p.add_argument("--file", default="",
                   help="ملف JSON لقطات/حواف (candidate/review)")
    p.add_argument("--handle", type=float, default=0.25,
                   help="هامش مصدر بالثواني (candidate)")
    p.add_argument("--a1", type=float, default=0.0)
    p.add_argument("--b1", type=float, default=0.0)
    p.add_argument("--a2", type=float, default=0.0)
    p.add_argument("--b2", type=float, default=0.0)
    p.add_argument("--at", type=float, default=-1.0,
                   help="زمن لتصحيحه (drift)")
    p.add_argument("--present", default="",
                   help="مفاتيح موجودة مفصولة بفواصل (handoff)")
    return p


__all__ = ["CARD", "HANDOFF_EXPECTED", "session", "candidate",
           "drift", "handoff", "review", "dispatch", "register"]
