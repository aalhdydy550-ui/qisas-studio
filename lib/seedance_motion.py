# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حركة Seedance المعتمدة في الخط اليومي (قرار المستخدم 2026-12-18).

«الحركة حلوة» ثم اعتمادها في الخط اليومي — داخل الكريدت
المجاني المشروع فقط (~120/يوم، نموذج Mini ‏5 كريدت/ثانية،
مقطع 6 ثوانٍ = 30 كريدت، أي 4 مقاطع كحد أقصى يوميًا)، وبلا
أي نظام كريدت ملتوي وبلا دفع. الرجوع للصور الثابتة تلقائي
وصريح عند: تعطيل الحركة، نفاد كريدت اليوم، فشل التوليد، أو
غياب ملف المقطع — النشر لا يتوقف أبدًا بسبب الحركة.

الدفتر JSON محلي بتاريخ اليوم (يُصفَّر بتغيّر التاريخ)، والوقت
يُحقن (``today``) للاختبار الحتمي. لا شبكة هنا: التوليد نفسه
يتم بحساب المستخدم في Dreamina، وهذه الوحدة تخطط وتحسب فقط.
"""
import json
import math
import os

DAILY_FREE_CREDITS = 120
MODEL = "seedance-2.0-mini"
CREDIT_PER_SECOND = 5
CLIP_SECONDS = 6
MAX_CLIPS_PER_DAY = DAILY_FREE_CREDITS // (
    CREDIT_PER_SECOND * CLIP_SECONDS)


def clip_cost(seconds=CLIP_SECONDS):
    if isinstance(seconds, bool) \
            or type(seconds) not in (int, float) \
            or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("مدة المقطع رقم موجب: %r" % (seconds,))
    return int(math.ceil(CREDIT_PER_SECOND * seconds))


def _load_ledger(path, today):
    data = {"date": today, "spent": 0, "clips": []}
    if path and os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
        except Exception:
            loaded = None
        if isinstance(loaded, dict) and loaded.get("date") == today:
            spent = loaded.get("spent")
            if type(spent) in (int, float) \
                    and not isinstance(spent, bool) \
                    and math.isfinite(spent) and spent >= 0:
                data["spent"] = int(spent)
            if isinstance(loaded.get("clips"), list):
                data["clips"] = loaded["clips"]
    return data


def _save_ledger(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1, allow_nan=False)
    os.replace(tmp, path)


def plan_daily_motion(cfg=None, clip_path=None,
                      generation_error=None, today=None,
                      ledger_path=None):
    """خطة حركة فيديو اليوم: seedance أو رجوع ثابت بسبب صريح."""
    import time
    today = today or time.strftime("%Y-%m-%d")
    motion_cfg = {}
    if isinstance(cfg, dict) and isinstance(cfg.get("motion"), dict):
        motion_cfg = cfg["motion"]
    enabled = motion_cfg.get("enabled", True)
    daily_cap = motion_cfg.get("daily_free_credits",
                               DAILY_FREE_CREDITS)
    if isinstance(daily_cap, bool) \
            or type(daily_cap) not in (int, float) \
            or not math.isfinite(daily_cap) or daily_cap < 0:
        daily_cap = DAILY_FREE_CREDITS
    daily_cap = int(daily_cap)
    seconds = motion_cfg.get("clip_seconds", CLIP_SECONDS)
    try:
        cost = clip_cost(seconds)
    except ValueError:
        seconds, cost = CLIP_SECONDS, clip_cost()
    ledger = _load_ledger(ledger_path, today)
    spent = ledger["spent"]
    remaining = max(0, daily_cap - spent)
    base = {"model": MODEL, "clip_seconds": seconds,
            "cost_credits": cost, "daily_free_credits": daily_cap,
            "spent_today": spent, "remaining_today": remaining,
            "max_clips_per_day": daily_cap // cost if cost else 0,
            "paid": False}
    if motion_cfg.get("monetized_line", True) is not False:
        # حكم 2026-12-19: Seedance أحدّ لكن علامته وشروطه غير
        # التجارية تمنعانه من خط الربح — تجربة/مسودة فقط.
        return dict(base, mode="still", fallback=True,
                    reason="seedance_not_monetized",
                    detail_ar="Seedance تجربة/مسودة فقط (علامة وشروط غير تجارية) — خط الربح Flow/Vids أو صور ثابتة")
    if enabled is not True:
        return dict(base, mode="still", fallback=True,
                    reason="motion_disabled",
                    detail_ar="صور ثابتة — الحركة معطّلة في الإعداد")
    if generation_error:
        return dict(base, mode="still", fallback=True,
                    reason="generation_failed",
                    detail_ar="صور ثابتة — فشل توليد Seedance "
                              "(%s) والرجوع تلقائي بلا توقف نشر"
                              % generation_error)
    if remaining < cost:
        return dict(base, mode="still", fallback=True,
                    reason="free_credits_exhausted",
                    detail_ar="صور ثابتة — كريدت Seedance المجاني "
                              "اليوم نفد (%d/%d) والرجوع تلقائي"
                              % (spent, daily_cap))
    if not clip_path or not os.path.isfile(
            os.path.expanduser(str(clip_path))):
        return dict(base, mode="still", fallback=True,
                    reason="no_motion_clip",
                    detail_ar="حركة Seedance معتمدة (%d كريدت من "
                              "%d مجاني/يوم، متبقٍ %d) — بلا مقطع "
                              "مولّد بعد فصور ثابتة بلا توقف نشر"
                              % (cost, daily_cap, remaining))
    return dict(base, mode="seedance", fallback=False,
                reason=None, clip_path=str(clip_path),
                detail_ar="حركة Seedance معتمدة — مقطع %sث "
                          "بـ%d كريدت مجاني (متبقٍ %d/%d اليوم)"
                          % (seconds, cost, remaining, daily_cap))


def record_spend(ledger_path, today=None, seconds=CLIP_SECONDS,
                 clip_path=None):
    """سجّل كريدت مقطع ناجح فقط؛ الفشل لا يخصم (قاعدة الخدمة)."""
    import time
    today = today or time.strftime("%Y-%m-%d")
    cost = clip_cost(seconds)
    ledger = _load_ledger(ledger_path, today)
    if ledger["spent"] + cost > DAILY_FREE_CREDITS:
        return {"recorded": False, "reason": "would_exceed_free_cap",
                "spent_today": ledger["spent"],
                "daily_free_credits": DAILY_FREE_CREDITS}
    ledger["spent"] += cost
    ledger["clips"].append({"cost": cost, "clip": clip_path})
    _save_ledger(ledger_path, ledger)
    return {"recorded": True, "spent_today": ledger["spent"],
            "remaining_today": DAILY_FREE_CREDITS - ledger["spent"]}
