# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحسين الاستوديو وتطويره من نفسه كل يوم — حلقة مقاسة آمنة.

أمر المستخدم 2026-12-21: «خلي الاستوديو يحسن ويطور من
نفسه كل يوم». الحلقة تجمع ما هو موجود أصلًا بدل تكديس
نظام موازٍ: فحص الصحة اليومي وحواجز العيوب الدائمة
وقياس الفيديو السابق وبوابة المهام المحتجزة. كل يوم
تركيز واحد فقط يختاره أضعف بُعد مقاس، ومرشح واحد على
الأكثر يُعتمد محليًا، ولا يُفرض تغيير لمجرد أن اليوم
جديد: التعادل أو التراجع أو غياب الدليل يعني تسجيل
القياس وعدم الاعتماد.

الحدود الصريحة: لا دفع ولا دمج تلقائي، لا مدفوع بلا
موافقة مبلغ، لا أسرار/مفاتيح/حسابات، لا حذف، لا تعديل
صامت لذاكرة أو مهارة أو شخصية، ولا رفع سقف راتشت.
تعديل الكود المحلي يحتاج إعادة إنتاج واختبار انحدار
وحاجزًا دائمًا وقابلية تراجع؛ والدفع يبقى ببطاقة موافقة
وCI أخضر قبل إعلان الإكمال.
"""
import hashlib
import re

from lib import strict as _strict

CHECKED = "2026-12-21"
CADENCE = "daily"
RUN_TIME_CAIRO = "06:30"
MAX_CANDIDATES_PER_DAY = 3
MAX_ADOPTED_PER_DAY = 1
MAX_EDITS_PER_CANDIDATE = 4
MIN_EVIDENCE = 2
MIN_HELDOUT_CASES = 3

DOMAINS = (
    "reliability",
    "retention",
    "quality",
    "speed_cost",
    "security_guards",
    "skills_docs",
    "growth",
)

DOMAIN_LABELS_AR = {
    "reliability": "الاعتمادية ونجاح التشغيلات",
    "retention": "الهوك والاحتفاظ",
    "quality": "جودة الفيديو وفحصه",
    "speed_cost": "السرعة والتكلفة",
    "security_guards": "الأمان والحواجز الدائمة",
    "skills_docs": "المهارات والوثائق",
    "growth": "النمو والربح",
}

CANDIDATE_KINDS = (
    "mechanical",
    "code",
    "experiment",
    "skill",
)

REJECTED = (
    "auto_push_or_merge",
    "skip_tests_or_ci",
    "raise_ratchet_ceiling",
    "paid_without_amount_approval",
    "change_secrets_keys_or_accounts",
    "delete_files_or_history",
    "silent_memory_skill_or_persona_edit",
    "force_daily_change_without_gain",
    "adopt_on_tie_or_regression",
    "feature_stacking_without_evidence",
)

_ALLOWED_METHODS = (
    "measured_daily_focus",
    "bounded_candidate",
    "heldout_strict_gain_gate",
    "local_adoption_with_rollback",
    "draft_for_human_review",
    "no_change_when_no_gain",
)

_SECRET_RE = re.compile(
    r"(api[_-]?key|token|secret|password|cookie|authorization)"
    r"\s*[:=]\s*\S+",
    re.IGNORECASE,
)


def reject_banned(method):
    """حكم fail-closed: المجهول لا يُعتمد كطريقة تحسين."""
    norm = method.strip().lower() if isinstance(method, str) else ""
    if norm in REJECTED:
        return {"allowed": False, "method": norm,
                "detail_ar": "مرفوض صريحًا: %s — لا يُنفَّذ" % norm}
    if norm in _ALLOWED_METHODS:
        return {"allowed": True, "method": norm,
                "detail_ar": "طريقة تحسين مقاسة معروفة"}
    return {"allowed": False, "method": norm,
            "detail_ar": "طريقة غير مصنّفة — لا اعتماد بلا قائمة سماح"}


def _clean_text(value, limit=240):
    text = _SECRET_RE.sub(
        lambda match: match.group(1) + "=[REDACTED]",
        str(value or ""),
    ).strip()
    return text[:limit]


def _number(value, name, minimum=None, maximum=None):
    try:
        return _strict.require_number(
            value, name, min=minimum, max=maximum)
    except ValueError:
        return None


def _integer(value, name, minimum=None, maximum=None):
    try:
        return _strict.require_int(
            value, name, min=minimum, max=maximum)
    except ValueError:
        return None


def _choice(value, allowed, name):
    try:
        return _strict.require_choice(value, allowed, name)
    except ValueError:
        return None


def fingerprint(candidate):
    """بصمة ثابتة تمنع إعادة اعتماد المرشح نفسه كل يوم."""
    item = candidate if isinstance(candidate, dict) else {}
    raw = "|".join(
        _clean_text(item.get(key)).lower()
        for key in ("domain", "kind", "title", "target")
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def choose_daily_focus(metrics=None, critical_domain=None):
    """أضعف بُعد مقاس هو تركيز اليوم؛ الحرج يتقدم دائمًا.

    metrics: {domain: {"score": 0..1, "sample": n}}.
    بلا عينة صالحة لا نخترع تركيزًا: القياس أولًا.
    """
    critical = _choice(critical_domain, DOMAINS, "critical_domain")
    if critical is not None:
        return {
            "domain": critical,
            "label_ar": DOMAIN_LABELS_AR[critical],
            "reason": "critical_override",
            "score": None,
            "sample": None,
        }

    measured = []
    source = metrics if isinstance(metrics, dict) else {}
    for domain in DOMAINS:
        raw = source.get(domain)
        if not isinstance(raw, dict):
            continue
        score = _number(raw.get("score"), "score", 0, 1)
        sample = _integer(raw.get("sample"), "sample", 0)
        if score is None or sample is None or sample < 1:
            continue
        measured.append((score, -sample, domain, sample))

    if not measured:
        return {
            "domain": "measure_first",
            "label_ar": "القياس أولًا",
            "reason": "no_valid_metric",
            "score": None,
            "sample": None,
        }

    measured.sort()
    score, _negative_sample, domain, sample = measured[0]
    return {
        "domain": domain,
        "label_ar": DOMAIN_LABELS_AR[domain],
        "reason": "weakest_measured_domain",
        "score": score,
        "sample": sample,
    }


def evaluate_candidate(candidate):
    """بوابة اعتماد مرشح واحد؛ كل نقص يمنع الاعتماد.

    الدرجات على مقياس 0..1، والمرشح لا ينجو إلا بتحسن
    صارم على مهام محتجزة لم تُستخدم في صياغته.
    """
    raw = candidate if isinstance(candidate, dict) else {}
    domain = _choice(raw.get("domain"), DOMAINS, "domain")
    kind = _choice(raw.get("kind"), CANDIDATE_KINDS, "kind")
    risk = _choice(raw.get("risk"), ("low", "medium", "high"), "risk")
    evidence = _integer(raw.get("evidence_count"), "evidence_count", 0)
    heldout = _integer(raw.get("heldout_cases"), "heldout_cases", 0)
    edits = _integer(raw.get("edit_count"), "edit_count", 0)
    baseline = _number(raw.get("baseline_score"), "baseline", 0, 1)
    candidate_score = _number(
        raw.get("candidate_score"), "candidate", 0, 1)

    reasons = []
    if domain is None:
        reasons.append("unknown_domain")
    if kind is None:
        reasons.append("unknown_kind")
    if risk is None or risk == "high":
        reasons.append("risk_not_auto_adoptable")
    if evidence is None or evidence < MIN_EVIDENCE:
        reasons.append("insufficient_evidence")
    if heldout is None or heldout < MIN_HELDOUT_CASES:
        reasons.append("insufficient_heldout_cases")
    if edits is None or edits < 1 or edits > MAX_EDITS_PER_CANDIDATE:
        reasons.append("edit_budget_exceeded")
    if baseline is None or candidate_score is None:
        reasons.append("scorer_required")
    elif candidate_score <= baseline:
        reasons.append("no_strict_heldout_gain")
    if raw.get("reversible") is not True:
        reasons.append("not_reversible")
    # تدقيق 29 ديسمبر 2026: paid="yes" كان يمر لأن الفحص
    # `is True` فقط. الجديد fail-closed: غياب الحقل أو
    # False الصريح وحدهما «غير مدفوع»؛ أي قيمة أخرى
    # (True/"yes"/1/None) غامضة أو مدفوعة فتحتاج موافقة
    # مبلغ ولا تُعتمد. أُزيل الفحص القديم لهذا السبب.
    if "paid" in raw and raw.get("paid") is not False:
        reasons.append("paid_requires_amount_approval")

    if kind == "code":
        if raw.get("tests_passed") is not True:
            reasons.append("tests_not_passed")
        if raw.get("guard_added") is not True:
            reasons.append("permanent_guard_missing")
    elif kind == "mechanical":
        if raw.get("verification_passed") is not True:
            reasons.append("verification_not_passed")
    elif kind == "experiment":
        if raw.get("measurement_plan") is not True:
            reasons.append("measurement_plan_missing")

    gain = None
    if baseline is not None and candidate_score is not None:
        gain = round(candidate_score - baseline, 6)

    if reasons:
        status = "rejected_buffer"
    elif kind == "skill":
        # المهارة/الذاكرة لا تُعدَّل صامتًا حتى مع تحسن مقاس.
        status = "draft_for_human_review"
    else:
        status = "adopt_locally"

    return {
        "fingerprint": fingerprint(raw),
        "domain": domain or "unknown",
        "kind": kind or "unknown",
        "title": _clean_text(raw.get("title")),
        "target": _clean_text(raw.get("target")),
        "risk": risk or "unknown",
        "evidence_count": evidence,
        "heldout_cases": heldout,
        "edit_count": edits,
        "baseline_score": baseline,
        "candidate_score": candidate_score,
        "gain": gain,
        "status": status,
        "reasons": reasons,
        "auto_push": False,
        "rollback_required": True,
    }


LATE_THRESHOLD_MINUTES = 15


def _minutes_of_day(value):
    """«HH:MM» إلى دقائق من منتصف الليل؛ غير الصالح None."""
    text = str(value or "").strip()
    parts = text.split(":")
    if len(parts) != 2:
        return None
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour * 60 + minute


def _row_date(item):
    """تاريخ صف (checked_at/date/day) كـdate أو None."""
    import datetime
    for key in ("checked_at", "date", "day"):
        match = re.search(r"(\d{4})-(\d{2})-(\d{2})",
                          str(item.get(key) or ""))
        if match:
            try:
                return datetime.date(
                    *(int(g) for g in match.groups()))
            except ValueError:
                return None
    return None


def _today_cairo(now):
    """تاريخ اليوم (القاهرة) من now محقون أو الآن فعليًا."""
    import datetime
    if isinstance(now, datetime.datetime):
        return now.date()
    if isinstance(now, datetime.date):
        return now
    if isinstance(now, str) and now.strip():
        parsed = _row_date({"date": now})
        if parsed is not None:
            return parsed
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(
        tz=ZoneInfo("Africa/Cairo")).date()


def publish_lateness(slots=None,
                     threshold_minutes=LATE_THRESHOLD_MINUTES,
                     now=None):
    """قياس انضباط مواعيد النشر: مخطط مقابل فعلي.

    24 ديسمبر 2026 نُشر «القاتل» 16:23 بدل 15:00 (تأخر
    83 دقيقة سببه غير موثق) وفات موعد 09:00، ولم يكن في
    الاستوديو قياس بنيوي يسمّي التأخر أو الفوات، فمرّ
    بلا سبب مسجل. كل موعد: {"slot": اسم, "planned":
    "HH:MM", "actual": "HH:MM" أو None إن فات}. الحكم:
    on_time ضمن العتبة، late فوقها، missed بلا فعلي،
    unknown لمدخل غير صالح (fail-closed لا يُحسب نجاحًا).
    بلا مواعيد: غير مقاس صراحة لا صفر مخترع.
    25 ديسمبر 2026 فات موعدان بسببين معروفين (كابتشا
    تيك توك 09:00 ودخول Business Suite 21:00) ولم يكن
    للسبب مكان في الصف فمرّ الفوات بلا سبب مسجل بنيويًا:
    «reason» اختياري يُحفظ منظفًا، وكل متأخر/فائت/مجهول
    بلا سبب يُعدّ في reason_missing لا يمر صامتًا.
    26 ديسمبر 2026 سجّلت الجاهزية 7 صفوف not_ready قبل
    مواعيدها (actual=None) ونُشرت المواعيد المسائية،
    فحسبها القياس 9 فائتة من 11 لمواعيد 4: صفوف الموعد
    الواحد تُدمج (الاسم بلا أوقات مضمّنة ومخطط متقارب
    <=15 دقيقة، والفعلي يغلب None)، وفحص ما قبل الموعد
    وحده بلا فعلي ولا صف فوات صريح = unresolved غير
    مقاس لا فائت مخترع. 27 ديسمبر 2026 أضافت الجاهزية
    صف ready_correction قبل موعد تيك توك 20:00 فكسر
    شرط ما قبل الموعد وحُسب فائتًا مخترعًا وسببه نص
    التصحيح: صفوف ready/ready_correction قبل الموعد
    فحوص ما قبل موعد كغيرها، ونص التصحيح ليس سبب
    فوات/تأخر فلا يُختار سببًا. 28 ديسمبر 2026 نُشر
    فيسبوك 20:30 من منشور مجدول (صف scheduled قبل
    الموعد) ويوتيوب بعد صف corrected_guard_ok، فحسبهما
    القياس فائتين وسبب يوتيوب نص التصحيح: صف scheduled
    قبل الموعد فحص ما قبل موعد (unresolved لا فائت
    مخترع ولا في-الموعد مخترع حتى يأتي actual)، وصفوف
    التصحيح بصيغتيها *_correction وcorrected_* لا تكسر
    شرط ما قبل الموعد ولا تُختار سببًا.
    تدقيق 29 ديسمبر 2026 أصلح عيوبًا وأزال سلوكها
    القديم: (أ) تأخر عبر منتصف الليل (مخطط 23:50 وفعلي
    00:10) كان سالبًا فيُحسب في الموعد — التأخر يُلفّ
    الآن لأقرب اتجاه ضمن ±12 ساعة. (ب) صف بلا planned
    كان يندمج في أي مجموعة بنفس الاسم ويختفي — لا دمج
    بلا planned صالح في الطرفين، فيظهر unknown بنفسه.
    30 ديسمبر 2026: ملف أمس صفوف جاهزية فقط بلا صفوف
    actual، فحسب القياس 6 فائتة والواقع 4 منشورة و1
    متأخرة و1 فائتة — أُزيل حكم «scheduled فات تاريخه =
    missed» لأنه يخترع فواتًا لمنشور مجدول نُشر فعلًا؛
    الجديد: آخر حالة مُجهِّزة (scheduled/ready/guard_ok)
    بلا actual = unresolved «نتيجة غير مسجلة» لا فائت
    مخترع ولا في-الموعد مخترع، وآخر حالة فشل معروف
    (not_created/long_uncovered/not_ready بلا تجهيز
    لاحق) بعد فوات التاريخ = missed مقاس.
    31 ديسمبر 2026: صفوف النشر الفعلية كتبت التجهيز في
    reason=\"scheduled_ready\" بلا status فحُسب منشوران
    مجدولان منشوران فائتين، وصف late_check (فحص متأخر
    بحزمة جاهزة وبلا حاجب، يوتيوب نُشر فعلًا) حُسب
    فائتًا لمجرد فوات تاريخه — أُزيل الحكمان: التجهيز
    يُقرأ من reason الصريح أيضًا، وlate_check بلا
    حاجب فحص ما قبل موعد نتيجته غير مسجلة unresolved
    لا فشل معروف؛ late_check بحاجب يبقى missed.
    1 يناير 2027: صف not_created_* المسجل قبل موعده
    (بهلول 29 ديسمبر 14:55 نُشر 16:52، وعم سيد 31
    ديسمبر 18:17 نُشر 22:26) حالة وسيطة لا نتيجة
    نهائية، فحُسب منشوران متأخران فائتين — أُزيل حكم
    «not_created قبل الموعد = missed»؛ الجديد unresolved
    حتى صف نهائي/actual، وnot_created عند الموعد أو
    بعده يبقى missed مقاسًا.
    """
    threshold = _integer(threshold_minutes, "threshold", 0)
    if threshold is None:
        threshold = LATE_THRESHOLD_MINUTES
    groups = []
    for raw in list(slots or []):
        item = raw if isinstance(raw, dict) else {}
        key = re.sub(r"\d{1,2}:\d{2}", "",
                     _clean_text(item.get("slot"), 60))
        key = " ".join(key.split()).lower()
        planned = _minutes_of_day(item.get("planned"))
        placed = None
        for group in groups:
            if group["key"] != key or not key:
                continue
            # لا دمج بلا planned صالح في الطرفين (29 ديسمبر
            # 2026): صف بلا planned كان يلتحق بأي مجموعة
            # بنفس الاسم ويختفي من القياس.
            if planned is not None \
                    and group["planned"] is not None \
                    and abs(planned - group["planned"]) <= 15:
                placed = group
                break
        if placed is None:
            placed = {"key": key, "planned": planned,
                      "items": []}
            groups.append(placed)
        placed["items"].append(item)
    rows = []
    counts = {"on_time": 0, "late": 0, "missed": 0,
              "unknown": 0, "unresolved": 0, "skipped": 0}
    for group in groups:
        items = group["items"]
        actual_item = next(
            (i for i in items if i.get("actual") is not None),
            None)
        item = actual_item or items[-1]
        planned = _minutes_of_day(item.get("planned"))
        planned_text = item.get("planned")
        if planned is None:
            # صف فعلي بلا planned داخل مجموعة مخططة: مخطط
            # المجموعة هو مخططه، لا unknown مخترع.
            for other in items:
                planned = _minutes_of_day(other.get("planned"))
                if planned is not None:
                    planned_text = other.get("planned")
                    break
        actual_raw = item.get("actual")
        actual = _minutes_of_day(actual_raw)
        def _is_correction(row):
            status = str(row.get("status") or "")
            return (status.endswith("_correction")
                    or status.startswith("corrected_"))

        def _is_prepared(row):
            status = str(row.get("status") or "")
            # 31 ديسمبر 2026: صفوف النشر الفعلية كتبت
            # التجهيز في reason بلا status (scheduled_ready)
            # فحُسب المنشور المجدول فائتًا؛ السبب الصريح
            # المطابق تجهيز كالحالة.
            return (status in ("ready", "scheduled")
                    or str(row.get("reason") or "").strip()
                    in ("scheduled_ready", "scheduled")
                    or status.startswith("guard_ok")
                    or _is_correction(row))

        pre_slot_only = actual_item is None and all(
            (i.get("status") in ("not_ready", "late_check")
             or _is_prepared(i))
            and (_integer(i.get("minutes_until"),
                          "minutes_until") or 0) > 0
            for i in items)
        # آخر حالة ذات معنى تحسم: تجهيز أخير بلا actual
        # نتيجة غير مسجلة، وفشل معروف أخير فوات مقاس
        # (30 ديسمبر 2026، سبب الجديد في docstring).
        prepared_last = _is_prepared(items[-1])
        # not_created قبل الموعد حالة وسيطة قد تنقلب نشرًا
        # متأخرًا (1 يناير 2027، سبب الجديد في docstring).
        last = items[-1]
        last_minutes = _integer(last.get("minutes_until"),
                                "minutes_until")
        checked = re.search(r"(\d{1,2}:\d{2})",
                            str(last.get("checked_at") or ""))
        checked_minutes = (_minutes_of_day(checked.group(1))
                           if checked else None)
        pre_slot_not_created = (
            str(last.get("status") or "").startswith(
                "not_created")
            and (last_minutes > 0 if last_minutes is not None
                 else checked_minutes is not None
                 and planned is not None
                 and checked_minutes < planned))
        if planned is None or (
                actual_raw is not None and actual is None):
            status, delay = "unknown", None
        elif actual is None:
            # تخطٍّ مقرر بقاعدة (27 ديسمبر 2026: تيك توك
            # 09:00 بلا شورت مؤهل، يلتقطه موعد لاحق) ليس
            # فواتًا ولا يدخل المقاس، وسببه مطلوب كغيره.
            skipped = any(
                str(i.get("status") or "").startswith("skipped")
                for i in items)
            # فشل معروف أخير بتاريخ فات ولا actual =
            # missed مقاس؛ تجهيز أخير بلا actual نتيجة
            # غير مسجلة unresolved مهما فات التاريخ
            # (30 ديسمبر 2026). بلا تاريخ صف لا حكم جديد.
            dates = [d for d in (_row_date(i) for i in items)
                     if d is not None]
            date_passed = bool(dates) and \
                max(dates) < _today_cairo(now)
            status = ("skipped" if skipped else
                      "unresolved" if prepared_last else
                      # late_check بلا حاجب فحص متأخر بحزمة
                      # جاهزة لا فشل معروف (31 ديسمبر 2026:
                      # يوتيوب نُشر فعلًا وحُسب فائتًا).
                      "unresolved" if (
                          str(items[-1].get("status") or "")
                          == "late_check"
                          and not items[-1].get("blockers"))
                      else
                      "unresolved" if pre_slot_not_created
                      else
                      "missed" if date_passed else
                      "unresolved" if pre_slot_only else "missed")
            delay = None
        else:
            delay = actual - planned
            # لفّ منتصف الليل (29 ديسمبر 2026): 23:50→00:10
            # تأخر +20 لا ‎-1420 في الموعد، و00:10←23:50
            # مبكر ‎-20 لا تأخر 1420.
            if delay < -720:
                delay += 1440
            elif delay > 720:
                delay -= 1440
            status = "late" if delay > threshold else "on_time"
        counts[status] += 1
        # نص صف تصحيح يلغي صفًا سابقًا، ليس سبب نتيجة.
        reason = (None if _is_correction(item) else
                  _clean_text(item.get("reason"), 120) or None)
        if reason is None and status != "on_time":
            for other in reversed(items):
                if _is_correction(other):
                    continue
                reason = _clean_text(
                    other.get("reason"), 120) or None
                if reason:
                    break
        rows.append({
            "slot": _clean_text(item.get("slot"), 60),
            "planned": _clean_text(planned_text, 10),
            "actual": (_clean_text(actual_raw, 10)
                       if actual_raw is not None else None),
            "delay_minutes": delay,
            "status": status,
            "reason": reason,
        })
    measured = counts["on_time"] + counts["late"] + counts["missed"]
    return {
        "threshold_minutes": threshold,
        "slots": rows,
        "counts": counts,
        "reason_missing": sum(
            1 for row in rows
            if row["status"] != "on_time"
            and row["reason"] is None),
        "measured": measured,
        "on_time_rate": (round(counts["on_time"] / measured, 4)
                         if measured else None),
        "detail_ar": (
            "انضباط النشر: %d في الموعد، %d متأخر، %d فائت "
            "من %d موعدًا مقاسًا" % (
                counts["on_time"], counts["late"],
                counts["missed"], measured)
            if measured else
            "انضباط النشر غير مقاس: لا مواعيد مدخلة"),
    }


def schedule_policy():
    """سياسة الحلقة اليومية وحدودها غير القابلة للتجاوز."""
    return {
        "cadence": CADENCE,
        "run_time_cairo": RUN_TIME_CAIRO,
        "before_daily_publishing": True,
        "one_focus_per_day": True,
        "max_candidates_per_day": MAX_CANDIDATES_PER_DAY,
        "max_adopted_per_day": MAX_ADOPTED_PER_DAY,
        "max_edits_per_candidate": MAX_EDITS_PER_CANDIDATE,
        "min_evidence": MIN_EVIDENCE,
        "min_heldout_cases": MIN_HELDOUT_CASES,
        "strict_gain_required": True,
        "no_forced_change": True,
        "local_adoption_only": True,
        "auto_push": False,
        "auto_merge": False,
        "ci_green_required_before_completion": True,
        "routine_silence": True,
        "ledger_path": (
            "~/workspace/studio-work/self-improvement/ledger.jsonl"),
        "report_exceptions_ar": (
            "فشل مؤثر أو محجوب يحتاج قراره أو اعتماد اكتمل "
            "بدفع وCI أخضر — غير ذلك سطر في الملخص اليومي"),
    }


def plan_self_improvement(cfg=None, metrics=None, candidates=(),
                          critical_domain=None,
                          known_fingerprints=(),
                          publish_slots=None, now=None):
    """خطة تحسين اليوم لخط النشر: قياس واختيار، بلا شبكة.

    التنفيذ الفعلي يقوم به تشغيل 06:30 اليومي؛ هذه الخطة
    تثبت التركيز والبوابات داخل نتيجة daily، وفشلها لا
    يعطّل النشر.
    تدقيق 29 ديسمبر 2026: الاقتطاع لثلاثة مرشحين كان
    قبل حذف المكرر/المعروف فيحجز المكرر مكان مرشح جديد
    — الحذف بالبصمة أولًا ثم سقف الثلاثة على المقيَّم.
    وبلا metrics مُدخلة يُشتق بُعد reliability من قياس
    انضباط النشر نفسه إن كان مقاسًا (on_time_rate بعينة
    measured) فلا تبقى الخطة «قياس أولًا» أبدًا رغم
    صفوف مواعيد حقيقية؛ بلا صفوف مقاسة لا رقم مخترع.
    """
    timing = publish_lateness(publish_slots, now=now)
    effective_metrics = dict(metrics) \
        if isinstance(metrics, dict) else {}
    if "reliability" not in effective_metrics \
            and timing["measured"] > 0 \
            and timing["on_time_rate"] is not None:
        effective_metrics["reliability"] = {
            "score": timing["on_time_rate"],
            "sample": timing["measured"]}
    focus = choose_daily_focus(
        effective_metrics or None, critical_domain)
    known = set(known_fingerprints or ())
    evaluated = []
    duplicates = 0
    already_known = 0
    seen = set()

    for candidate in list(candidates or ()):
        fp = fingerprint(candidate)
        if fp in seen:
            duplicates += 1
            continue
        seen.add(fp)
        if fp in known:
            already_known += 1
            continue
        if len(evaluated) >= MAX_CANDIDATES_PER_DAY:
            continue
        evaluated.append(evaluate_candidate(candidate))

    adoptable = [
        item for item in evaluated
        if item["status"] == "adopt_locally"
    ]
    adoptable.sort(
        key=lambda item: (
            -(item["gain"] or 0),
            -(item["evidence_count"] or 0),
            item["fingerprint"],
        )
    )
    adopted = adoptable[:MAX_ADOPTED_PER_DAY]
    adopted_fps = {item["fingerprint"] for item in adopted}
    drafts = [
        item for item in evaluated
        if item["status"] == "draft_for_human_review"
        or (
            item["status"] == "adopt_locally"
            and item["fingerprint"] not in adopted_fps
        )
    ]
    rejected = [
        item for item in evaluated
        if item["status"] == "rejected_buffer"
    ]

    stages = [
        "قياس أمس: تشغيلات واختبارات ونشر واحتفاظ ونمو",
        "اختيار أضعف بُعد مقاس واحد لتركيز اليوم",
        "مرشح محدود التعديلات بدليل ومهام محتجزة",
        "اعتماد محلي واحد فقط عند تحسن صارم واختبارات خضراء",
        "حاجز دائم وسجل بصمة وتراجع جاهز",
        "لا دفع إلا ببطاقة موافقة وCI أخضر قبل الإكمال",
    ]

    if adopted:
        outcome_ar = "مرشح واحد جاهز للاعتماد المحلي"
    elif drafts:
        outcome_ar = "مسودة للمراجعة بلا اعتماد صامت"
    elif evaluated:
        outcome_ar = "لا اعتماد اليوم: لا تحسن صارم مثبت"
    else:
        outcome_ar = "قياس وتدقيق اليوم بلا تغيير مفروض"

    return {
        "paid": False,
        "network": False,
        "checked": CHECKED,
        "policy": schedule_policy(),
        "focus": focus,
        "stages_ar": stages,
        "candidate_count": len(evaluated),
        "adopted_count": len(adopted),
        "draft_count": len(drafts),
        "rejected_count": len(rejected),
        "duplicates": duplicates,
        "already_known": already_known,
        "adopted": adopted,
        "drafts": drafts,
        "rejected_buffer": rejected,
        "rejected": list(REJECTED),
        "publish_timing": timing,
        "detail_ar": (
            "تحسين ذاتي يومي 06:30: تركيز «%s»، %s؛ "
            "مرشح واحد كحد أقصى وبلا دفع تلقائي"
            % (focus["label_ar"], outcome_ar)
        ),
    }
