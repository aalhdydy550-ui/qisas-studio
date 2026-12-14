# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مخطط مقاطعات/متابعات (نمط عام من تحليل Claude Duet) — من الصفر.

الوكيل الذي يتابع بنفسه لا يقاطع على كل شيء: كل عنصر معلّق
(عنوان، إلحاح 0–3، موعد نهائي اختياري، توصية) يُحسم إلى واحد
من ثلاثة: مقاطعة الآن، تجميع في ملخص (digest)، أو موجز صباحي.
ساعات الهدوء تحجب المقاطعة إلا لحرجٍ موعده وشيك، وميزانية
مقاطعات يومية تحدّ عدد «الآن» فيُرحَّل الفائض إلى الملخص.
كل بطاقة تحمل توصية جاهزة لقرار سريع (وإن غابت التوصية وُلّدت
واحدة حتمية من الإلحاح والموعد — لا بطاقة بلا قرار مقترح).

منطق حتمي خالص: الوقت يُحقن (``now`` بالثواني epoch) وإزاحة
المنطقة الزمنية معامل، فلا قراءة ساعة حائط هنا — قابل للاختبار
بالكامل. لا إرسال ولا جدولة فعلية؛ المخطط يحكم التوقيت فقط.
"""
import datetime

DECISION_NOW = "now"
DECISION_DIGEST = "digest"
DECISION_BRIEF = "morning_brief"

DECISION_AR = {
    DECISION_NOW: "الآن",
    DECISION_DIGEST: "تجميع في ملخص",
    DECISION_BRIEF: "موجز صباحي",
}

# مفاتيح مقبولة في JSON الإدخال (إنجليزية وعربية).
_KEYS = {
    "title": ("title", "عنوان"),
    "urgency": ("urgency", "إلحاح", "الحاح"),
    "deadline": ("deadline", "deadline_at", "due",
                 "موعد_نهائي", "الموعد_النهائي", "موعد"),
    "recommendation": ("recommendation", "توصية", "التوصية"),
}

_HOUR = 3600


class CheckinError(ValueError):
    pass


def _pick(item, field):
    for key in _KEYS[field]:
        if key in item and item[key] is not None:
            return item[key]
    return None


def _parse_deadline(value):
    """موعد نهائي: epoch رقمي أو ISO-8601؛ None إن غاب."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise CheckinError("موعد نهائي غير صالح: %r" % (value,))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        try:
            return float(text)
        except ValueError:
            pass
        try:
            parsed = datetime.datetime.fromisoformat(
                text.replace("Z", "+00:00"))
        except ValueError:
            raise CheckinError(
                "موعد نهائي غير مفهوم (epoch أو ISO): %r" % value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        return parsed.timestamp()
    raise CheckinError("موعد نهائي غير صالح: %r" % (value,))


def _validate_item(item, index):
    if not isinstance(item, dict):
        raise CheckinError("العنصر %d ليس كائن JSON" % index)
    title = str(_pick(item, "title") or "").strip()
    if not title:
        raise CheckinError("العنصر %d بلا عنوان" % index)
    raw_urgency = _pick(item, "urgency")
    if raw_urgency is None:
        urgency = 0
    elif isinstance(raw_urgency, bool) or not isinstance(
            raw_urgency, (int, float)) or int(raw_urgency) != raw_urgency:
        raise CheckinError(
            "إلحاح «%s» ليس عددًا صحيحًا 0–3" % title)
    else:
        urgency = int(raw_urgency)
    if not 0 <= urgency <= 3:
        raise CheckinError(
            "إلحاح «%s» %d خارج النطاق 0–3" % (title, urgency))
    recommendation = str(
        _pick(item, "recommendation") or "").strip()
    return {
        "index": index,
        "title": title,
        "urgency": urgency,
        "deadline": _parse_deadline(_pick(item, "deadline")),
        "recommendation": recommendation,
    }


def _local(now, tz_offset_hours):
    tz = datetime.timezone(
        datetime.timedelta(hours=tz_offset_hours))
    return datetime.datetime.fromtimestamp(now, tz=tz)


def _in_quiet(hour, quiet_start, quiet_end):
    if quiet_start == quiet_end:
        return False  # نافذة فارغة: لا هدوء
    if quiet_start < quiet_end:
        return quiet_start <= hour < quiet_end
    return hour >= quiet_start or hour < quiet_end  # تعبر منتصف الليل


def _next_slot(now, tz_offset_hours, slot_hour):
    """أقرب وقت محلي بساعة slot_hour بعد now تمامًا (epoch)."""
    local = _local(now, tz_offset_hours)
    candidate = local.replace(hour=slot_hour, minute=0, second=0,
                              microsecond=0)
    if candidate.timestamp() <= now:
        candidate += datetime.timedelta(days=1)
    return candidate.timestamp()


def _fallback_recommendation(item, now):
    deadline = item["deadline"]
    if deadline is not None and deadline <= now:
        return "الموعد فات — قرّر الآن: إتمام فوري أو إلغاء صريح"
    if item["urgency"] >= 3:
        return "اعتمد الإجراء المقترح الآن أو أجّله بقرار صريح"
    if item["urgency"] == 2:
        return "راجعه في الملخص واعتمد أو أجّل قبل الموعد"
    return "لا إجراء اليوم — يكفي ظهوره في الموجز الصباحي"


def _wants_now(item, now, next_digest):
    """هل يستحق العنصر مقاطعة فورية قبل قيود الهدوء والميزانية؟"""
    deadline = item["deadline"]
    urgency = item["urgency"]
    if urgency >= 3:
        return True, "urgency_max", "إلحاح أقصى (3)"
    if deadline is not None and deadline <= now and urgency >= 1:
        return True, "deadline_passed", "الموعد النهائي فات"
    if deadline is not None and deadline - now <= 2 * _HOUR \
            and urgency >= 1:
        return True, "deadline_imminent", "الموعد خلال ساعتين"
    if urgency == 2 and deadline is not None \
            and deadline - now <= 24 * _HOUR:
        return True, "urgent_deadline_day", "إلحاح 2 وموعد خلال يوم"
    if urgency >= 1 and deadline is not None \
            and deadline < next_digest:
        return True, "deadline_before_digest", \
            "الموعد قبل موعد الملخص التالي"
    return False, "", ""


def plan(items, now, quiet_start=23, quiet_end=7, daily_budget=3,
         used_today=0, tz_offset_hours=2, digest_hour=18,
         brief_hour=8):
    """خطّط مقاطعات العناصر المعلقة عند وقت مُحقن ``now`` (epoch).

    يرجع ``{cards, counts, quiet, budget, ...}``؛ كل بطاقة فيها
    القرار وسببه وموعد التسليم المقترح وتوصية جاهزة للقرار.
    """
    if isinstance(items, dict):
        items = items.get("items")
    if not isinstance(items, list):
        raise CheckinError(
            "الإدخال قائمة عناصر أو كائن فيه items")
    for name, value in (("quiet_start", quiet_start),
                        ("quiet_end", quiet_end),
                        ("digest_hour", digest_hour),
                        ("brief_hour", brief_hour)):
        if isinstance(value, bool) or not isinstance(value, int) \
                or not 0 <= value <= 23:
            raise CheckinError("%s ساعة 0–23: %r" % (name, value))
    if isinstance(daily_budget, bool) \
            or not isinstance(daily_budget, int) or daily_budget < 0:
        raise CheckinError("ميزانية المقاطعات عدد صحيح ≥ 0")
    if isinstance(used_today, bool) \
            or not isinstance(used_today, int) or used_today < 0:
        raise CheckinError("المستخدم اليوم عدد صحيح ≥ 0")
    now = float(now)

    parsed = [_validate_item(item, i)
              for i, item in enumerate(items)]
    local_hour = _local(now, tz_offset_hours).hour
    quiet = _in_quiet(local_hour, quiet_start, quiet_end)
    next_digest = _next_slot(now, tz_offset_hours, digest_hour)
    next_brief = _next_slot(now, tz_offset_hours, brief_hour)
    remaining = max(0, daily_budget - used_today)

    # ترتيب أولوية حتمي: إلحاح أعلى، موعد أقرب (بلا موعد أخيرًا)،
    # ثم ترتيب الإدخال — فالميزانية تذهب للأهم لا للأسبق ورودًا.
    ordered = sorted(
        parsed,
        key=lambda it: (-it["urgency"],
                        it["deadline"] is None,
                        it["deadline"] or 0.0,
                        it["index"]))

    cards = []
    now_used = 0
    for item in ordered:
        wants, reason, reason_ar = _wants_now(item, now, next_digest)
        deadline = item["deadline"]
        critical = item["urgency"] >= 3 and deadline is not None \
            and deadline - now <= 2 * _HOUR
        if wants and quiet and not critical:
            decision = DECISION_BRIEF \
                if deadline is None or deadline >= next_brief \
                else DECISION_DIGEST
            reason, reason_ar = "quiet_hours", \
                "ساعات هدوء — لا مقاطعة إلا لحرج وشيك الموعد"
        elif wants and now_used >= remaining:
            decision = DECISION_DIGEST
            reason, reason_ar = "budget_exhausted", \
                "ميزانية مقاطعات اليوم نفدت — يُجمَّع في الملخص"
        elif wants:
            decision = DECISION_NOW
            now_used += 1
        elif item["urgency"] >= 2 or (
                deadline is not None
                and deadline - now <= 48 * _HOUR):
            decision = DECISION_DIGEST
            reason, reason_ar = "digest_worthy", \
                "يستحق ملخص اليوم لا مقاطعة ولا انتظار صباح"
        else:
            decision = DECISION_BRIEF
            reason, reason_ar = "low_urgency", \
                "إلحاح منخفض — الموجز الصباحي يكفي"
        deliver_at = {DECISION_NOW: now,
                      DECISION_DIGEST: next_digest,
                      DECISION_BRIEF: next_brief}[decision]
        recommendation = item["recommendation"] \
            or _fallback_recommendation(item, now)
        cards.append({
            "title": item["title"],
            "urgency": item["urgency"],
            "deadline": deadline,
            "decision": decision,
            "decision_ar": DECISION_AR[decision],
            "reason": reason,
            "reason_ar": reason_ar,
            "deliver_at": deliver_at,
            "recommendation": recommendation,
            "quick_decision": "قرار سريع: %s" % recommendation,
        })

    counts = {key: sum(1 for c in cards if c["decision"] == key)
              for key in (DECISION_NOW, DECISION_DIGEST,
                          DECISION_BRIEF)}
    return {
        "generated_at": now,
        "local_hour": local_hour,
        "quiet": quiet,
        "quiet_hours": [quiet_start, quiet_end],
        "budget": {
            "daily": daily_budget,
            "used_before": used_today,
            "used_by_plan": now_used,
            "remaining_after": remaining - now_used,
        },
        "next_digest_at": next_digest,
        "next_brief_at": next_brief,
        "counts": counts,
        "cards": cards,
    }
