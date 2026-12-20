#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة إعادة صنع أصلية — أنماط Popost من الصفر بلا تشغيله.

المصدر المفحوص ساكنًا (2026-12-16): Popost (إعادة صنع فيديو/
كاروسيل رائج من مرجع، محرر قابل للتحرير، تصدير MP4/صور).
فحصه الساكن: شبكة لـpopost.ai وnpm وروابط المستخدم ومحرر
محلي، مفاتيح API اختيارية وخدمات مستضافة وfeedback وتحديث
ذاتي في التثبيت القياسي وقيود ترخيص تجارية — ولم يظهر سرقة
كوكيز/مفاتيح ولا eval. مع ذلك لم يُشغَّل: فحص أمان النظام
رفض محتواه، فالبديل هنا أنماط عامة معاد بناؤها من الصفر:
- ``structure``: بنية مرجع كإيقاع فقط (خطّاف/تصعيد/ذروة/
  ختام بنسب زمنية) من مدة وعدد لقطات — بلا جلب رابط وبلا
  نسخ محتوى أو هوية بصرية لغيرنا.
- ``carousel``: خطة شرائح كاروسيل أصلية من سطورنا (خطّاف/
  متن/دعوة) بمناطق أمان ونص أسفل الصورة فقط.
- ``project``: مشروع JSON قابل للتحرير (مشاهد/شرائح/أصول
  نملكها/إعدادات تصدير) يُكتب بـ--out أو يُعرض فقط.
- ``export-plan``: خطة تصدير محلية (صور شرائح/MP4 عمودي)
  بأدوات الاستوديو الحالية — بلا خدمة مستضافة ولا مفاتيح.
- ``gate``: بوابة حقوق قبل أي إعادة صنع: ملكية/ترخيص كل
  أصل، وبنية مستلهمة لا محتوى منسوخ، وبلا كوكيز منصات.
"""
import json
import os

CARD = {
    "sources": ["Popost (فحص ساكن 2026-12-16، لم يُشغَّل)"],
    "taken": ["بنية مرجع كإيقاع زمني لا محتوى منسوخ",
              "كاروسيل خطّاف/متن/دعوة بمناطق أمان",
              "مشروع JSON قابل للتحرير محليًا",
              "خطة تصدير صور/MP4 بأدواتنا",
              "بوابة حقوق وملكية قبل الإنتاج"],
    "rejected": ["تشغيل كود Popost أو تحديثه الذاتي",
                 "خدمات مستضافة ومفاتيح API وfeedback",
                 "جلب محتوى منصات بكوكيز أو جلسات",
                 "نسخ قوالب/أصول/هوية بصرية لغيرنا"],
}

BEATS = [("hook", 0.00, 0.08, "خطّاف: سؤال/مفارقة في أول ثانيتين"),
         ("setup", 0.08, 0.30, "تمهيد: شخصية وموقف بلا حشو"),
         ("escalation", 0.30, 0.65, "تصعيد: عقبة أو مفاجأة كل لقطة"),
         ("climax", 0.65, 0.88, "ذروة: لحظة الحسم"),
         ("payoff", 0.88, 1.00, "ختام: عبرة ودعوة لطيفة")]


def structure(duration=55.0, shots=0):
    if duration <= 0:
        raise ValueError("المدة يجب أن تكون موجبة")
    beats = [{"beat": name, "start_s": round(duration * a, 2),
              "end_s": round(duration * b, 2), "note_ar": note}
             for name, a, b, note in BEATS]
    shots = shots or max(5, round(duration / 6))
    return {"duration_s": duration, "beats": beats,
            "suggested_shots": shots,
            "avg_shot_s": round(duration / shots, 2),
            "rule_ar": "إيقاع مستلهم فقط — النص والصور والصوت أصلية"}


def carousel(lines, title=""):
    lines = [ln.strip() for ln in lines if ln.strip()]
    if len(lines) < 2:
        raise ValueError("الكاروسيل يحتاج سطرين على الأقل")
    slides = []
    for i, line in enumerate(lines):
        role = ("hook" if i == 0 else
                "cta" if i == len(lines) - 1 else "body")
        slides.append({
            "index": i + 1, "role": role, "text": line,
            "words": len(line.split()),
            "text_zone": "bottom", "safe_margin_pct": 8,
            "warn_ar": ("أكثر من 14 كلمة — اختصر" if
                        len(line.split()) > 14 else "")})
    return {"title": title, "slides": slides,
            "size": "1080x1350", "count": len(slides)}


def project(title, lines, duration=55.0):
    if not title.strip():
        raise ValueError("عنوان المشروع مطلوب")
    return {"format": "qisas-remake-project/1", "title": title,
            "structure": structure(duration),
            "carousel": carousel(lines, title),
            "assets": [], "owned_assets_only": True,
            "export": {"video": "1080x1920 mp4",
                       "slides": "1080x1350 png"},
            "editable_ar": "عدّل النصوص والترتيب ثم أعد التصدير"}


def export_plan(proj):
    if proj.get("format") != "qisas-remake-project/1":
        raise ValueError("ملف مشروع غير معروف الصيغة")
    n = proj["carousel"]["count"]
    return {"steps": [
        "رندر %d شريحة PNG بمقاس 1080x1350 (Pillow محليًا)" % n,
        "تجميع فيديو عمودي 1080x1920 من مشاهدنا (melt/ffmpeg)",
        "كتابة متزامنة أسفل الصورة من صوت الراوي المقاس",
        "فحص check قبل أي نشر"],
        "network": "none", "paid": "none"}


def gate(owned, licensed, copied):
    problems = []
    if not owned and not licensed:
        problems.append("لا ملكية ولا ترخيص للأصول")
    if copied:
        problems.append("محتوى/هوية منسوخة — استلهم البنية فقط")
    return {"verdict": "PASS" if not problems else "REJECT",
            "problems_ar": problems}


def dispatch(args):
    if args.action == "card":
        return {"action": "card", **CARD}
    if args.action == "structure":
        return {"action": "structure",
                **structure(args.duration, args.shots)}
    lines = [s for s in (args.text or "").split("|")]
    if args.action == "carousel":
        return {"action": "carousel",
                **carousel(lines, args.title)}
    if args.action == "project":
        proj = project(args.title, lines, args.duration)
        if args.out:
            path = os.path.expanduser(args.out)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(proj, fh, ensure_ascii=False, indent=1, allow_nan=False)
            proj = {**proj, "written": path}
        return {"action": "project", **proj}
    if args.action == "export-plan":
        with open(os.path.expanduser(args.file),
                  encoding="utf-8") as fh:
            return {"action": "export-plan",
                    **export_plan(json.load(fh))}
    if args.action == "gate":
        return {"action": "gate",
                **gate(args.owned, args.licensed, args.copied)}
    raise ValueError("إجراء غير معروف: %s" % args.action)


def _human(result):
    a = result.get("action")
    if a == "structure":
        return "بنية %.0fث: %d ضربات، %d لقطات مقترحة" % (
            result["duration_s"], len(result["beats"]),
            result["suggested_shots"])
    if a == "carousel":
        return "كاروسيل %d شرائح بمقاس %s" % (
            result["count"], result["size"])
    if a == "gate":
        return "بوابة الحقوق: %s" % result["verdict"]
    return "remake-kit %s جاهز" % a


def register(subparsers):
    p = subparsers.add_parser(
        "remake-kit",
        help="عدّة إعادة صنع أصلية (أنماط Popost من الصفر بلا "
             "تشغيله ولا شبكة ولا مفاتيح): structure إيقاع "
             "مرجع، carousel شرائح، project مشروع قابل "
             "للتحرير، export-plan تصدير محلي، gate حقوق")
    p.add_argument("action", choices=[
        "card", "structure", "carousel", "project",
        "export-plan", "gate"])
    p.add_argument("--title", default="")
    p.add_argument("--text", default="",
                   help="سطور مفصولة بـ| (carousel/project)")
    p.add_argument("--duration", type=float, default=55.0)
    p.add_argument("--shots", type=int, default=0)
    p.add_argument("--file", default="",
                   help="ملف مشروع JSON (export-plan)")
    p.add_argument("--out", default="",
                   help="كتابة المشروع إلى ملف (project)")
    p.add_argument("--owned", action="store_true",
                   help="الأصول نملكها (gate)")
    p.add_argument("--licensed", action="store_true",
                   help="الأصول مرخّصة (gate)")
    p.add_argument("--copied", action="store_true",
                   help="يوجد محتوى منسوخ (gate)")
