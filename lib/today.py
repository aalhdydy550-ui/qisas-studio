#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أمر `today` — شاشة اليوم الواحدة (تحسينات UX 2026-12-14).

قراءة فقط وبلا شبكة إطلاقًا: كل ما هنا من ملفات محلية —
ملف الطابور، config.yaml، سجل لقطات metrics-board، وسجل
perf-memory. الشاشة تجيب أربعة أسئلة بسطر حكم أول وفعل
تالٍ واحد:

1. القصة التالية من الطابور وجاهزيتها (ملاحظة/أجزاء/نص
   محفوظ إن أُشير إليه وحالة منصاتها).
2. العوائق المعروفة محليًا: رصيد Veo غير مسجل/قديم/تجديده
   مضى، صفحة فيسبوك غير مضبوطة أو facebook-cli غائبة، نص
   قصة مُشار إليه ومفقود. دخول فيسبوك نفسه لا يُكشف من
   ملفات محلية — تُعرض آخر إشارة محلية مسجلة عنه (نجاح أو
   فشل من سجل لقطات metrics-board وذاكرة الأداء، بتاريخها)
   بصياغة لا تدّعي الحالة الحالية، وإن لم توجد إشارة يُسمّى
   «غير معروف محليًا» صراحةً بدل ادعاء فحص لم يحدث.
3. دلتا الأرقام من سجل لقطات metrics-board (آخر لقطتين)
   وخلاصة perf-memory (حجم العينة وأقوى توصية إن وُجدت).
4. الفعل التالي الواحد — أعلى عائق أولوية، وإلا إنتاج
   القصة التالية.

لا يكتب شيئًا ولا يستدعي أي شبكة؛ كل المصادر قابلة للحقن
لاختبار (cfg/مسارات/now).
"""
import os
import re
import shutil
from datetime import date, datetime, timezone

from lib import balance as balance_lib
from lib import metrics_board as metrics_lib
from lib import perf_memory as perf_lib
from lib import queue as queue_lib

STUDIO_ROOT = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))
# كليب Veo Lite واحد = 10 وحدات (تسعيرة معتمدة في balance).
ONE_CLIP_UNITS = 10


def load_cfg(cfg=None):
    """إعداد الاستوديو: cfg جاهز أو config.yaml بجانب الجذر
    (أو STUDIO_CONFIG) — {} عند الغياب/التلف، بلا استثناء."""
    if cfg is not None:
        return cfg
    override = os.environ.get("STUDIO_CONFIG", "").strip()
    candidates = ([os.path.expanduser(override)] if override
                  else [os.path.join(STUDIO_ROOT, n) for n in
                        ("config.yaml", "config.yml")])
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            import yaml
            with open(path, encoding="utf-8") as fh:
                return yaml.safe_load(fh) or {}
        except Exception:
            return {}
    return {}


def resolve_queue_path(cfg, queue_path=None):
    """مسار ملف الطابور: صريح، أو paths.queue_file من
    الإعداد، أو runs/queue.md داخل الاستوديو (نفس قاعدة
    studio.py::_queue_path)."""
    raw = queue_path or (cfg.get("paths") or {}).get("queue_file")
    if raw:
        path = os.path.expanduser(str(raw))
        if not os.path.isabs(path):
            path = os.path.join(STUDIO_ROOT, path)
        return path
    return os.path.join(STUDIO_ROOT, "runs", "queue.md")


_PARTS_RE = re.compile(r"(?:تحتاج|يحتاج)\s+(\d+)\s+أجزاء")
_TEXT_FILE_RE = re.compile(r"\(النص:\s*queue/([^)]+)\)")


def _parts_from_note(note):
    """عدد الأجزاء من ملاحظة الطابور — أو None إن لم يُذكر."""
    if "منشور واحد" in note:
        return 1
    if "جزأين" in note or "جزئين" in note:
        return 2
    m = _PARTS_RE.search(note)
    return int(m.group(1)) if m else None


def next_story(entries, studio_root=None):
    """القصة التالية (أول الانتظار) وجاهزيتها — أو None.

    الجاهزية من الملف فقط: ملاحظة موجودة (وصف/مصدر)، عدد
    أجزاء مذكور، ونص محفوظ موجود فعلًا إن أشارت الملاحظة
    إليه (النص: queue/<ملف>). ما لا يُعرف محليًا لا يُدّعى.
    """
    if not entries:
        return None
    entry = entries[0]
    note = entry.get("note") or ""
    text_ref = _TEXT_FILE_RE.search(note)
    text_file, text_exists = None, None
    if text_ref:
        text_file = os.path.join(studio_root or STUDIO_ROOT,
                                 "queue", text_ref.group(1).strip())
        text_exists = os.path.isfile(text_file)
    parts = _parts_from_note(note)
    gaps = []
    if not note:
        gaps.append("بلا ملاحظة (وصف/مصدر القصة غير مذكور)")
    if parts is None:
        gaps.append("عدد الأجزاء غير مذكور في الملاحظة")
    if text_exists is False:
        gaps.append("النص المحفوظ المُشار إليه مفقود: %s"
                    % os.path.basename(text_file))
    return {"number": entry.get("number"),
            "title": entry.get("title", ""),
            "note": note, "parts": parts,
            "text_file": text_file, "text_exists": text_exists,
            "publish": entry.get("publish") or {},
            "ready": not gaps, "gaps": gaps}


def _blocker(kind, severity, detail, action):
    return {"kind": kind, "severity": severity,
            "detail": detail, "action": action}


def veo_blockers(cfg, now=None):
    """عوائق رصيد Veo من الإعداد فقط (مسجَّل لا حي)."""
    veo = cfg.get("veo") or {}
    balance = veo.get("balance_units")
    if balance is None:
        return [_blocker(
            "veo_unset", "تحذير",
            "رصيد Veo غير مسجَّل في الإعداد — %s"
            % balance_lib.UNSET_BALANCE_MSG,
            "سجّل رصيد Veo الحالي بـ `balance --set N` بعد "
            "قراءته من Flow")]
    out = []
    try:
        balance = int(balance)
    except (TypeError, ValueError):
        return [_blocker(
            "veo_invalid", "مانع",
            "رصيد Veo المسجَّل غير صالح: %r" % (balance,),
            "صحّح veo.balance_units في config.yaml أو "
            "`balance --set N`")]
    label, _hours, stale = balance_lib.balance_age(
        veo.get("updated_at"), now=now)
    warnings = balance_lib.balance_age_warnings(
        veo.get("updated_at"), now=now)
    if warnings:
        out.append(_blocker(
            "veo_age", "تحذير", warnings[0],
            "حدّث رصيد Veo من Flow بـ `balance --set N` قبل "
            "أي توليد"))
    elif stale:
        out.append(_blocker(
            "veo_stale", "تحذير",
            "رصيد Veo المسجَّل %d وحدة لكنه قديم (%s بلا "
            "تحديث) — قد يكون تغيّر بعد آخر توليد"
            % (balance, label),
            "حدّث رصيد Veo من Flow بـ `balance --set N`"))
    renews = veo.get("renews")
    renews_date = None
    if isinstance(renews, datetime):
        renews_date = renews.date()
    elif isinstance(renews, date):
        renews_date = renews
    elif renews:
        try:
            renews_date = date.fromisoformat(str(renews)[:10])
        except ValueError:
            renews_date = None
    today = (now or datetime.now(timezone.utc)).date()
    if renews_date is not None and renews_date < today:
        out.append(_blocker(
            "veo_renews_past", "تحذير",
            "تاريخ تجديد Veo المسجَّل مضى (%s) والرصيد %d "
            "وحدة (%s) — الرقم لا يعكس ما بعد التجديد"
            % (renews_date.isoformat(), balance, label),
            "اقرأ رصيد Veo وتاريخ تجديده الجديد من Flow "
            "وحدّثهما (`balance --set N`)"))
    if balance < ONE_CLIP_UNITS:
        out.append(_blocker(
            "veo_low", "مانع",
            "رصيد Veo المسجَّل %d وحدة — أقل من كليب Lite "
            "واحد (%d وحدات)" % (balance, ONE_CLIP_UNITS),
            "استخدم المسار المجاني اليوم أو حدّث الرصيد إن "
            "تجدّد"))
    return out


def facebook_signal(history, perf_records):
    """آخر إشارة محلية مسجلة عن فيسبوك — أو None.

    من مصدرين يقرأهما `today` أصلًا، بلا شبكة وبلا ادعاء
    حالة حالية:
    - نجاح: لقطة metrics-board فيها رقم فيسبوك (قراءة
      فيسبوك أنتجت رقمًا يومها)، أو سجل أداء لمنشور فيسبوك
      (قياسه أو نشره مسجل محليًا).
    - فشل: لقطة metrics-board مسجلة بلا رقم فيسبوك — قراءة
      فيسبوك لم تُسجّل رقمًا في تلك اللقطة (لا يُدّعى أنها
      فشل دخول؛ السبب غير مسجل في اللقطة).
    الأحدث تاريخًا يفوز، وعند التعادل يفوز الفشل (الأحوط:
    يدعو للتحقق الحي). يرجع {kind, date, at, detail}.
    """
    successes, failures = [], []
    for row in history or []:
        at = str(row.get("ts") or row.get("date") or "")
        if not at:
            continue
        if row.get("facebook_views_7d") is not None:
            successes.append((at, "قراءة أرقام فيسبوك ناجحة "
                              "مسجلة في سجل لقطات metrics-board"))
        elif row.get("date"):
            failures.append((at, "لقطة أرقام مسجلة بلا رقم "
                             "فيسبوك في سجل لقطات metrics-board "
                             "(قراءة فيسبوك لم تُسجّل رقمًا في "
                             "تلك اللقطة)"))
    for rec in perf_records or []:
        if str(rec.get("platform") or "").lower() != "facebook":
            continue
        if rec.get("measured_at"):
            successes.append((str(rec["measured_at"]),
                              "قياس منشور فيسبوك مسجل في "
                              "ذاكرة الأداء"))
        elif rec.get("published_at"):
            successes.append((str(rec["published_at"]),
                              "نشر فيسبوك مسجل في ذاكرة الأداء"))
    best_success = max(successes, default=None)
    best_failure = max(failures, default=None)
    if best_failure and (not best_success
                         or best_failure[0] >= best_success[0]):
        kind, (at, detail) = "failure", best_failure
    elif best_success:
        kind, (at, detail) = "success", best_success
    else:
        return None
    return {"kind": kind, "at": at, "date": at[:10],
            "detail": detail}


def facebook_blockers(cfg, fb_binary=None, signal=None):
    """عوائق فيسبوك القابلة للكشف محليًا + ما لا يُكشف.

    يرجع (عوائق، مجهولات): معرّف الصفحة من الإعداد ووجود
    facebook-cli يُفحصان من ملفات؛ أما حالة الدخول نفسها
    فلا ملف محلي يثبتها — تُعرض آخر إشارة محلية مسجلة
    (signal من facebook_signal) بتاريخها دون ادعاء أنها
    الحالة الحالية، وبلا إشارة تُسمّى مجهولة صراحةً.
    """
    page_id = str((cfg.get("metrics") or {}).get("facebook_page_id")
                  or (cfg.get("publish") or {}).get("page_id")
                  or "").strip()
    blockers, unknowns = [], []
    if not page_id:
        blockers.append(_blocker(
            "fb_page_unset", "مانع",
            "معرّف صفحة فيسبوك غير مضبوط في الإعداد "
            "(metrics.facebook_page_id أو publish.page_id)",
            "اضبط معرّف صفحة فيسبوك في config.yaml"))
    binary = fb_binary or shutil.which("facebook-cli") \
        or "/opt/hatch/bin/facebook-cli"
    if not os.path.exists(binary):
        blockers.append(_blocker(
            "fb_cli_missing", "مانع",
            "أداة facebook-cli غير موجودة — قراءة/نشر فيسبوك "
            "من الاستوديو متوقفان",
            "أكمل ربط facebook-cli ثم أعد `today`"))
    if not blockers:
        if signal:
            unknowns.append(
                "[آخر إشارة محلية] دخول فيسبوك لا يُكشف من "
                "ملفات محلية — آخر إشارة محلية: %s بتاريخ %s؛ "
                "لا تثبت الحالة الحالية، وتأكيدها يحتاج قراءة "
                "حية: `metrics-board show`"
                % (signal["detail"], signal["date"]))
        else:
            unknowns.append(
                "[غير معروف محليًا] دخول فيسبوك لا يُكشف من "
                "ملفات محلية (الصفحة مضبوطة والأداة موجودة) "
                "ولا إشارة محلية مسجلة بعد — تأكيده يحتاج "
                "قراءة حية: `metrics-board show`")
    return blockers, unknowns


def metrics_delta(history):
    """دلتا آخر لقطتين من سجل metrics-board — أو سبب غيابها."""
    rows = [r for r in (history or []) if r.get("date")]
    if len(rows) < 2:
        return {"available": False,
                "reason": ("لقطة واحدة فقط في سجل الأرقام (%s) "
                           "— لا دلتا بعد؛ تُبنى اللقطات من "
                           "`metrics-board show` اليومي"
                           % rows[0]["date"]) if rows else
                          "لا لقطات بعد في سجل الأرقام — أول "
                          "`metrics-board show` يبدأ السجل"}
    prev, cur = rows[-2], rows[-1]
    labels = {"facebook_views_7d": "مشاهدات فيسبوك (7 أيام)",
              "youtube_median_views":
                  "وسيط مشاهدات أحدث فيديوهات يوتيوب"}
    deltas = {}
    for key, label in labels.items():
        base, now_val = prev.get(key), cur.get(key)
        if base is None or now_val is None:
            deltas[key] = {"label": label, "available": False}
            continue
        diff = float(now_val) - float(base)
        deltas[key] = {
            "label": label, "available": True,
            "from": float(base), "to": float(now_val),
            "diff": diff,
            "pct": (round(diff / float(base) * 100.0, 1)
                    if base else None)}
    return {"available": True, "from_date": prev["date"],
            "to_date": cur["date"], "deltas": deltas}


def perf_summary(records, bad_lines=0):
    """خلاصة perf-memory: حجم العينة وأقوى توصية — بلا شبكة."""
    report = perf_lib.suggest(records)
    latest = max((r.get("published_at") or "" for r in records),
                 default="")
    return {"sample": len(records), "bad_lines": bad_lines,
            "unit": report.get("unit"),
            "latest_published_at": latest[:10] or None,
            "suggestion": (report["suggestions"][0]
                           if report["suggestions"] else None),
            "note": report.get("note")}


def build_today(cfg=None, queue_path=None, now=None,
                history_path=None, perf_path=None,
                fb_binary=None, studio_root=None):
    """شاشة اليوم كاملة كقاموس — قراءة فقط، بلا شبكة.

    cfg: إعداد جاهز أو None فيُقرأ config.yaml. queue_path/
    history_path/perf_path: مسارات بديلة (للاختبار أو
    التوصيل). fb_binary: مسار facebook-cli بديل للفحص
    المحلي. يرجع {verdict, next_action, next_story,
    queue:{path,total,exists}, blockers, unknowns,
    facebook_signal, metrics_delta, perf, generated_at}.
    """
    cfg = load_cfg(cfg)
    now = now or datetime.now(timezone.utc)
    qpath = resolve_queue_path(cfg, queue_path)
    entries, queue_exists = [], os.path.isfile(qpath)
    if queue_exists:
        try:
            with open(qpath, encoding="utf-8") as fh:
                entries = queue_lib.entries_with_publish(
                    fh.read(), qpath)
        except OSError:
            queue_exists = False
    story = next_story(entries, studio_root=studio_root)

    blockers, unknowns = [], []
    if not queue_exists:
        blockers.append(_blocker(
            "queue_missing", "مانع",
            "لا ملف طابور بعد (%s)" % qpath,
            "أضف أول قصة بـ `queue add --title \"العنوان\" "
            "--text-file <ملف>`"))
    elif not entries:
        blockers.append(_blocker(
            "queue_empty", "مانع",
            "الطابور فارغ (%s) — لا قصة تالية" % qpath,
            "أضف قصة بـ `queue add --title \"العنوان\" "
            "--text-file <ملف>`"))
    if story and story["text_exists"] is False:
        blockers.append(_blocker(
            "story_text_missing", "مانع",
            "نص القصة التالية المُشار إليه مفقود: %s"
            % story["text_file"],
            "أعد حفظ نص «%s» أو صحّح إشارته في الطابور"
            % story["title"]))
    blockers.extend(veo_blockers(cfg, now=now))
    history = metrics_lib.load_history(history_path)
    loaded = perf_lib.load_records(perf_path)
    signal = facebook_signal(history, loaded["records"])
    fb_blockers, fb_unknowns = facebook_blockers(
        cfg, fb_binary=fb_binary, signal=signal)
    blockers.extend(fb_blockers)
    unknowns.extend(fb_unknowns)

    delta = metrics_delta(history)
    perf = perf_summary(loaded["records"], loaded["bad_lines"])

    # الفعل التالي الواحد: أول مانع بترتيب الأولوية أعلاه
    # (طابور ← نص ← Veo ← فيسبوك)، وإلا إنتاج التالية.
    hard = [b for b in blockers if b["severity"] == "مانع"]
    if hard:
        next_action = hard[0]["action"]
    elif story:
        next_action = ("أنتج القصة التالية «%s» (رقم %s) — "
                       "`daily` أو خط الإنتاج المعتاد"
                       % (story["title"], story["number"]))
    else:
        next_action = "أضف قصة إلى الطابور أولًا"

    if hard:
        verdict = "الحكم: متوقف على %d عائق — أولها: %s" % (
            len(hard), hard[0]["detail"].split(" — ")[0])
        if story:
            verdict += "؛ القصة التالية «%s» %s." % (
                story["title"],
                "جاهزة" if story["ready"] else "غير مكتملة الجاهزية")
        else:
            verdict += "."
    elif story:
        verdict = ("الحكم: جاهز — القصة التالية «%s» (%s)، "
                   "ولا عوائق مانعة معروفة محليًا."
                   % (story["title"],
                      "جاهزة" if story["ready"]
                      else "بها نقص: " + "؛ ".join(story["gaps"])))
        warns = [b for b in blockers if b["severity"] == "تحذير"]
        if warns:
            verdict += " تنبيه: %s." % \
                warns[0]["detail"].split(" — ")[0]
    else:
        verdict = "الحكم: لا قصة تالية — الطابور فارغ."

    return {"generated_at": now.isoformat(),
            "verdict": verdict, "next_action": next_action,
            "next_story": story,
            "queue": {"path": qpath, "exists": queue_exists,
                      "total": len(entries)},
            "blockers": blockers, "unknowns": unknowns,
            "facebook_signal": signal,
            "metrics_delta": delta, "perf": perf}


def _delta_lines(delta):
    if not delta.get("available"):
        return ["- الأرقام: %s" % delta.get("reason", "غير متاحة")]
    lines = []
    for entry in delta["deltas"].values():
        if not entry.get("available"):
            lines.append("- %s: لا مقارنة (رقم ناقص في إحدى "
                         "اللقطتين)" % entry["label"])
            continue
        pct = ("%+.1f%%" % entry["pct"]
               if entry["pct"] is not None else "بلا نسبة (أساس صفر)")
        lines.append("- %s: %s ← %s (%+g، %s) بين %s و%s"
                     % (entry["label"],
                        metrics_lib._fmt_num(entry["from"]),
                        metrics_lib._fmt_num(entry["to"]),
                        entry["diff"], pct,
                        delta["from_date"], delta["to_date"]))
    return lines


def format_today(report):
    """نص الشاشة: حكم أول، فعل تالٍ واحد، ثم التفاصيل."""
    lines = [report["verdict"],
             "الفعل التالي: %s" % report["next_action"], ""]
    story = report.get("next_story")
    queue = report.get("queue") or {}
    if story:
        parts = ("%d أجزاء" % story["parts"] if story["parts"]
                 and story["parts"] > 1 else
                 "منشور واحد" if story["parts"] == 1
                 else "أجزاء غير مذكورة")
        lines.append("القصة التالية: رقم %s «%s» — %s، %s "
                     "(في الطابور %d قصة)"
                     % (story["number"], story["title"], parts,
                        "جاهزة" if story["ready"]
                        else "نقص: " + "؛ ".join(story["gaps"]),
                        queue.get("total", 0)))
        label = queue_lib._publish_label(story)
        if label:
            lines.append("- حالة المنصات: %s" % label)
    else:
        lines.append("القصة التالية: لا شيء في الانتظار (%s)"
                     % queue.get("path", ""))
    lines.append("")
    lines.append("العوائق المعروفة محليًا:")
    if report.get("blockers"):
        for b in report["blockers"]:
            lines.append("- [%s] %s" % (b["severity"], b["detail"]))
    else:
        lines.append("- لا عوائق معروفة من الملفات المحلية.")
    for unknown in report.get("unknowns") or []:
        # التسمية داخل النص نفسه: [غير معروف محليًا] بلا
        # إشارة، و[آخر إشارة محلية] عند وجود إشارة مسجلة.
        lines.append("- %s" % unknown)
    lines.append("")
    lines.append("دلتا الأرقام (محليًا، بلا شبكة):")
    lines.extend(_delta_lines(report.get("metrics_delta") or {}))
    perf = report.get("perf") or {}
    perf_line = "- ذاكرة الأداء: عينة %s، الوحدة %s" % (
        perf_lib.records_label(perf.get("sample", 0)),
        perf.get("unit") or "?")
    if perf.get("latest_published_at"):
        perf_line += "، أحدث نشر %s" % perf["latest_published_at"]
    lines.append(perf_line)
    if perf.get("suggestion"):
        lines.append("- توصية الأداء: %s" % perf["suggestion"])
    elif perf.get("note"):
        lines.append("- %s" % perf["note"])
    if perf.get("bad_lines"):
        lines.append("- تحذير: %d سطر تالف في سجل الأداء"
                     % perf["bad_lines"])
    return "\n".join(lines)


def run_today(cfg=None, **kwargs):
    """(تقرير، نص) جاهزان لتوصيل studio.py — قراءة فقط."""
    report = build_today(cfg=cfg, **kwargs)
    return report, format_today(report)
