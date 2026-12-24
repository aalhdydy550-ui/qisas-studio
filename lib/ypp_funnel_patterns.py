# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط قمع الربح يوتيوب — من الصفر (2026-12-20).

المصدر: فيديو «كيف تحقق 1000 مشترك و4000 ساعة مشاهدة
في اليوتيوب؟» (قناة «كيف تربح؟»، 17 ديسمبر 2026) قُرئ
نصه الكامل، وادعاؤه المركزي مُتحقق منه من مصادر تنقل
صفحات مساعدة يوتيوب الرسمية ومدونتها (إعلان 10 أغسطس
2026): من 1 فبراير 2027 عتبة الدخول للمتقدمين الجدد
1000 مشترك + 8000 ساعة مؤهلة/365 يومًا أو 20 مليون
مشاهدة شورتس/90 يومًا (مضاعفة)، ومن دخل قبلها يحتفظ
بوضعه، وربح الشورتس الشهري يحتاج 10 ملايين/90 يومًا.

الأنماط المبنية: (1) عداد موعد نهائي وحساب المطلوب
يوميًا من أرقام حقيقية لا أمنيات، وحكم جدوى صريح؛
(2) الشورتس للمشتركين والطويل للساعات — مشاهدات
الشورتس لا تدخل عداد الساعات؛ (3) ربط كل شورت بفيديو
طويل عبر «الفيديو ذو الصلة» فالشورت إعلان مجاني؛
(4) فيديو بحث يجاوب سؤالًا واحدًا محددًا من اقتراحات
البحث؛ (5) أول 30 ثانية للطويل: تأكيد الوصول والحل
في 10 ثوانٍ وخطوات متسلسلة، وحساب أثر متوسط المشاهدة
على المشاهدات المطلوبة. لا شبكة هنا، وفشل الخطة لا
يعطّل النشر.

المرفوض بالاسم: شراء مشتركين/مشاهدات، جروبات تبادل
اشتراكات، مشاهدة بالوكالة، حسابات متعددة، أي التفاف
على عتبات يوتيوب — تضر الوصول أصلًا وتخالف السياسات.
"""
import datetime

from lib import strict as _strict

# عتبات رسمية (متحقق 2026-12-20 من نقل صفحات يوتيوب)
OLD = {"subscribers": 1000, "watch_hours": 4000,
       "shorts_views_90d": 10_000_000}
NEW = {"subscribers": 1000, "watch_hours": 8000,
       "shorts_views_90d": 20_000_000}
DEADLINE = datetime.date(2027, 1, 31)  # آخر يوم بالعتبة القديمة
SHORTS_PAY_FLOOR_90D = 10_000_000     # من فبراير 2027 شهريًا

REJECTED = (
    "buy_subscribers_or_views",
    "sub4sub_groups",
    "proxy_watching",
    "multiple_accounts_for_thresholds",
    "threshold_circumvention",
)


def views_needed(watch_hours, avg_view_minutes):
    """مشاهدات لازمة لساعات عند متوسط مشاهدة معين."""
    hours = _strict.require_number(watch_hours, "watch_hours",
                                   min=0)
    avg = _strict.require_number(avg_view_minutes,
                                 "avg_view_minutes", min=0)
    if avg <= 0:
        raise ValueError("avg_view_minutes must be > 0")
    return int(-(-hours * 60 // avg)) if hours else 0


def _num(metrics, key):
    value = (metrics or {}).get(key, 0)
    return _strict.require_number(value, key, min=0)


def progress(metrics=None, today=None):
    """تقدم حقيقي مقابل العتبتين والمطلوب يوميًا للموعد."""
    today = today or datetime.date.today()
    if isinstance(today, str):
        today = datetime.date.fromisoformat(today)
    subs = _num(metrics, "subscribers")
    hours = _num(metrics, "watch_hours")
    shorts = _num(metrics, "shorts_views_90d")
    days_left = max((DEADLINE - today).days, 0)
    gap_subs = max(OLD["subscribers"] - subs, 0)
    gap_hours = max(OLD["watch_hours"] - hours, 0)
    per_day = {
        "subscribers": (gap_subs / days_left) if days_left else None,
        "watch_hours": (gap_hours / days_left) if days_left else None,
    }
    # جدوى صريحة: أكثر من 20 مشتركًا أو 50 ساعة يوميًا من
    # قاعدة صغيرة = غير واقعي بالوتيرة الحالية، فالخطة
    # تُبنى على العتبة الجديدة ولا يُوعد بالقديمة.
    feasible = bool(days_left) and (
        per_day["subscribers"] <= 20
        and per_day["watch_hours"] <= 50)
    return {
        "today": today.isoformat(),
        "deadline_old_threshold": DEADLINE.isoformat(),
        "days_left": days_left,
        "current": {"subscribers": subs, "watch_hours": hours,
                    "shorts_views_90d": shorts},
        "old_threshold": dict(OLD),
        "new_threshold": dict(NEW),
        "gap_to_old": {"subscribers": gap_subs,
                       "watch_hours": gap_hours},
        "required_per_day": per_day,
        "old_threshold_feasible": feasible,
        "plan_on": "old" if feasible else "new",
    }


def funnel_plan():
    """أدوار القمع: شورت للمشتركين، طويل للساعات، بحث دائم."""
    return {
        "shorts_role": "subscribers",
        "shorts_views_count_watch_hours": False,
        "related_video_link": {
            "required_per_short": True,
            "target": "long_form_same_story_or_series",
            "spoken_cue": "القصة كاملة في الفيديو المرتبط",
        },
        "search_video": {
            "one_specific_question": True,
            "source": "youtube_search_suggestions",
            "title_rule": "سؤال بحثي واحد محدد، لا عنوان عام",
        },
        "long_first_30s": {
            "confirm_arrival_and_answer_by_s": 10,
            "no_like_subscribe_ask_before_value": True,
            "chained_steps": True,
        },
        "retention_math_example": {
            "video_minutes": 8,
            "views_at_1min_avg": views_needed(4000, 1),
            "views_at_6min_avg": views_needed(4000, 6),
        },
    }


def plan_ypp_funnel(cfg=None, metrics=None, today=None):
    prog = progress(metrics=metrics, today=today)
    plan_on = prog["plan_on"]
    detail = (
        "قمع يوتيوب: شورت للمشتركين مربوط بفيديو طويل "
        "للساعات + فيديو بحث بسؤال واحد؛ باقي %d يومًا "
        "للعتبة القديمة والخطة على %s"
        % (prog["days_left"],
           "القديمة" if plan_on == "old"
           else "الجديدة (8000 ساعة/20م شورتس) لعدم جدوى "
                "القديمة بالوتيرة الحالية"))
    return {
        "paid": False,
        "network": False,
        "detail_ar": detail,
        "progress": prog,
        "funnel": funnel_plan(),
        "rejected": list(REJECTED),
    }


def reviewer_eye_audit(videos, top_n=5):
    """تدقيق القناة بعين مراجع الربح قبل التقديم (2026-12-24).

    المراجع البشري يحكم على القناة كلها من: الفكرة الأساسية،
    أحدث الفيديوهات، الأكثر مشاهدة، الأكبر حصة ساعات،
    والعناوين والمصغرات والوصف (صفحات مساعدة يوتيوب).
    فيديو قمة واحد قالب مكرر بلا بصمة بشرية يوقّع القناة
    حتى لو الأحدث ممتاز. كل فيديو: dict فيه views و
    watch_hours وhuman_fingerprint (صوت/سرد/إخراج أصيل
    موثق) وtemplate_only. الحكم فشل مغلق: أي فيديو في
    قمة المشاهدات أو قمة الساعات قالب فقط = غير جاهز.
    """
    vids = list(videos or [])
    if not vids:
        return {"ready": False, "reason": "no_videos",
                "flagged": []}
    def _key(v, field):
        return _strict.require_number(v.get(field, 0), field,
                                      min=0)
    by_views = sorted(vids, key=lambda v: -_key(v, "views"))
    by_hours = sorted(vids,
                      key=lambda v: -_key(v, "watch_hours"))
    flagged = []
    for group, ranked in (("most_viewed", by_views),
                          ("watch_hours", by_hours)):
        for v in ranked[:top_n]:
            weak = bool(v.get("template_only")) or not bool(
                v.get("human_fingerprint"))
            if weak:
                flagged.append({
                    "title": str(v.get("title", "")),
                    "seen_via": group,
                    "views": _key(v, "views"),
                    "watch_hours": _key(v, "watch_hours"),
                })
    return {"ready": not flagged, "flagged": flagged,
            "checked": len(vids)}


def appeal_path(original_work_share, days_since_rejection,
                first_rejection=True):
    """قرار الاستئناف أو الإصلاح وإعادة التقديم بعد رفض YPP.

    رسميًا: الاستئناف خلال 21 يومًا بفيديو غير مدرج أقل من
    5 دقائق ورابط القناة في أول 30 ثانية والرد خلال 14
    يومًا، ولا حذف قبل الاستئناف لأن القناة تُقيَّم بحالتها؛
    إعادة التقديم بعد 30 يومًا من أول رفض و90 بعد رفض
    لاحق أو استئناف مرفوض. حصة عمل أصيل موثق >= 0.8
    وحدها تبرر حرق الاستئناف؛ غيرها إصلاح ثم إعادة تقديم.
    """
    share = _strict.require_number(
        original_work_share, "original_work_share", min=0)
    if share > 1:
        raise ValueError("original_work_share must be <= 1")
    days = _strict.require_number(
        days_since_rejection, "days_since_rejection", min=0)
    if share >= 0.8 and days <= 21:
        return {"path": "appeal", "deadline_days": 21,
                "answer_within_days": 14,
                "do_not_delete_before_appeal": True,
                "video": {"unlisted": True, "max_minutes": 5,
                          "channel_url_first_30s": True,
                          "show_process_not_claims": True}}
    wait = 30 if first_rejection else 90
    return {"path": "fix_and_reapply", "wait_days": wait,
            "do_not_delete_before_appeal": False,
            "fix_first": ["most_viewed", "watch_hours",
                          "newest"],
            "hours_lost_if_deleted": True}
