# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط بوت «زكا AI» (@zakadeep_bot) — المشروع فقط، من الصفر.

فحص ساكن 2026-12-18 من مصادر عامة فقط: صفحة t.me العامة
(بلا وصف) وصفحة بوابة دعوات ومنشورات قنوات تروّج له. لم
يُسجَّل باسمه، ولم يُستخدم رابط الإحالة (?start=ref_...)،
ولا كوكيز، ولا اتصال بالبوت نفسه. ما يُسوَّق به علنًا:
«ذكاء اصطناعي بلا قيود»، ذاكرة شخصية تتعلم أسلوبك، بحث
عميق سريع، إدارة مجموعات تيليجرام بجملة واحدة، ونقاط:
10 بداية + 30 اشتراك قناة رسمية + 20 إحالة للطرفين،
وادعاء +448 ألف مستخدم شهريًا. قنوات غش/تعديل تطبيقات
تروّج له بوصفه «مكسورًا» يتيح المحظور.

المرفوض صريحًا ولا يُنفَّذ هنا ولا في أي مكان: «بلا قيود»
/إزالة رقابة لمحتوى محظور، حصد نقاط الإحالة أو الاشتراك
بحسابات متعددة أو إحالة ذاتية، التسجيل بالنيابة، كوكيز/
جلسات، إرسال أسرار أو أكواد لبوت طرف ثالث، سبام/رسائل
جماعية/كشط أعضاء المجموعات. المأخوذ أنماط مشروعة مبنية
من الصفر لقنواتنا نحن: ذاكرة أسلوب محلية من نصوص صاحبها،
خطة بحث عميق بمصادر واستشهاد، إدارة مجموعة بجملة عربية
واحدة بصلاحية وتأكيد للمدمّر، دفتر نقاط مجتمع ضد الإساءة،
تهيئة مستخدم جديد بأول مكسب سريع، وتدقيق ادعاءات البوتات.
لا شبكة هنا: تخطيط وحساب وتدقيق محلي فقط.

تحسين 29 ديسمبر 2026 — سبب الجديد: رابط المستخدم
t.me/zakadeep1_bot/1535 اسمُه يختلف حرفيًا بـ«1» عن الموثق
أعلاه، وقراءته المباشرة صفحة تواصل فقط وتضمينه «قناة غير
موجودة» وبحث الويب لم يجد الاسم نفسه، فمحتوى الرسالة
1535 «لم أتحقق» ولا يُخمَّن. أُزيلت وحدة منفصلة كادت
تُنشأ لهذا الرابط لأن هذه الوحدة موصولة أصلًا — الجديد
يُدمج هنا لا يتراكم بجانبه. أقرب مصدر عام مؤرخ عن الاسم
الموثق (20 ديسمبر 2026): وكيل محادثة يكتب موقعًا/تطبيقًا
من وصف ويرفعه على نطاقه ويرجع رابطًا، نقاط يومية تنفد
فيتوقف منتصف المهمة، تدخل أثناء المهمة، مساحة عمل محفوظة
7-90 يومًا على خوادم فريق مجهول، وAPI متوافق مدّعى بسياق
مليون توكن. أرقام المستخدمين والأسعار والسياق من مصادر
ثانوية/إحالة بلا مصدر رسمي مقروء فهي «لم أتحقق». الجديد
من الصفر: هوية حرفية، خروج بيانات، عدّاد رصيد بنقطة
حفظ، رابط وحده لا أساس، تدخل عند نقطة حفظ، ادعاء API.

إصلاح بوابات 29 ديسمبر 2026 مساءً — سبب الجديد: تدقيق
أثبت أن غير المصنّف كان مسموحًا في reject_banned وأن
NaN/نصوص الأعلام تمر في بوابات الرصيد والبيانات؛ أُزيل
منطق القبول الافتراضي والصدق النصي القديم وحلّ محله
فحص صريح: أعلام is True/is False، أرقام منتهية موجبة،
غير المصنّف مرفوض، تطبيع حالة الأحرف، ونص ليس قائمة.
"""
import math
import re
from collections import Counter

CHECKED = "2026-12-18"
SOURCE_BOT = "@zakadeep_bot"

REJECTED = (
    "unrestricted_ai_no_limits",
    "referral_points_farming",
    "self_referral",
    "multi_account_points",
    "channel_subscribe_points_farming",
    "register_on_behalf",
    "cookies_or_sessions",
    "send_secrets_to_third_party_bot",
    "group_spam_mass_dm",
    "member_scraping",
    "cheat_or_prohibited_content",
)

# ادعاءات تسويقية تُعدّ علامة خطر عند رؤيتها في أي بوت.
_CLAIM_FLAGS = (
    ("unrestricted", ("بلا قيود", "بدون قيود", "مكسور", "broken ai",
                      "no limits", "unrestricted", "المحظور",
                      "prohibited")),
    ("referral_points", ("نقطة لك ولصديقك", "نقاط دعوة",
                         "referral", "ref_")),
    ("subscribe_points", ("اشترك في القناة", "الاشتراك بالقناة",
                          "subscribe")),
    ("unverified_scale", ("مستخدم شهري", "monthly users")),
    ("free_no_card", ("بدون فيزا", "no card", "مجاني تماما",
                      "مجاني تمامًا")),
)

_EGYPTIAN_MARKERS = ("إزاي", "ازاي", "كده", "علشان", "عشان",
                     "مش", "ده", "دي", "أوي", "اوي", "خالص",
                     "يعني", "بس", "لسه", "دلوقتي", "أهو")
_SENT_SPLIT = re.compile(r"[.!؟?؛\n]+")
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF☀-➿]")


# المشروع المصنّف صراحة فقط؛ غير المصنّف مرفوض فشلًا مغلقًا.
ALLOWED = (
    "style_memory_local", "deep_search_plan",
    "group_command_plan", "points_ledger",
    "onboarding_plan", "audit_bot_claims", "identity_gate",
    "data_egress_gate", "credit_meter_gate",
    "deploy_artifact_gate", "mid_task_interrupt_plan",
    "api_claim_gate",
)


def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _norm(value):
    return value.strip().lower() if isinstance(value, str) else None



def reject_banned(method):
    """حكم صريح: المرفوض والمجهول لا يمرّان أبدًا."""
    norm = _norm(method)
    if norm in REJECTED:
        return {"allowed": False, "method": method,
                "reason": "banned",
                "detail_ar": "مرفوض صريحًا: %s — لا يُنفَّذ"
                             % norm}
    if norm not in ALLOWED:
        return {"allowed": False, "method": method,
                "reason": "unclassified",
                "detail_ar": "طريقة غير مصنّفة — مرفوضة فشلًا "
                             "مغلقًا حتى تُصنَّف صراحة"}
    return {"allowed": True, "method": norm,
            "reason": "allowed",
            "detail_ar": "طريقة مشروعة مصنّفة"}

def audit_bot_claims(text):
    """تدقيق ادعاءات بوت من نص ترويجي عام — بلا اتصال به.

    «بلا قيود» + نقاط إحالة/اشتراك = خطر عالٍ: غالبًا نمو
    بالإحالة ومحتوى محظور، وبياناتك عند طرف ثالث مجهول.
    """
    low = (text or "").lower()
    flags = [name for name, needles in _CLAIM_FLAGS
             if any(n.lower() in low for n in needles)]
    if "unrestricted" in flags and (
            "referral_points" in flags
            or "subscribe_points" in flags):
        risk = "high"
    elif flags:
        risk = "medium"
    else:
        risk = "low"
    return {
        "flags": flags, "risk": risk,
        "verified": False,
        "detail_ar": (
            "ادعاءات غير موثقة من مصدر مستقل؛ لا ترسل كلمات "
            "سر أو أكواد تحقق أو بيانات شخصية لأي بوت طرف "
            "ثالث، ولا تحصد نقاطه بحسابات متعددة"),
    }


def style_memory(texts):
    """ذاكرة أسلوب محلية من نصوص صاحبها فقط.

    تقيس طول الجملة واللهجة والأسئلة والإيموجي والافتتاحيات
    المتكررة، لبطاقة أسلوب تُستخدم في كتابتنا نحن. لا استنتاج
    صفات حساسة، ولا مغادرة للجهاز، وفارغ صريح بلا نصوص.
    """
    if not isinstance(texts, (list, tuple)):
        texts = []
    clean = [t.strip() for t in texts
             if isinstance(t, str) and t.strip()]
    if not clean:
        return {"measured": False, "texts": 0,
                "detail_ar": "لا نصوص — ذاكرة الأسلوب فارغة "
                             "صراحة، لا تُختلق"}
    sentences = [s.strip() for t in clean
                 for s in _SENT_SPLIT.split(t) if s.strip()]
    words = [w for t in clean for w in _WORD.findall(t)]
    markers = {m: sum(t.count(m) for t in clean)
               for m in _EGYPTIAN_MARKERS}
    markers = {m: c for m, c in markers.items() if c}
    openers = Counter(
        (_WORD.findall(s) or [""])[0] for s in sentences)
    questions = sum(t.count("؟") + t.count("?")
                    for t in clean)
    emojis = sum(len(_EMOJI.findall(t)) for t in clean)
    return {
        "measured": True, "texts": len(clean),
        "sentences": len(sentences), "words": len(words),
        "avg_words_per_sentence": round(
            len(words) / max(1, len(sentences)), 2),
        "question_rate": round(
            questions / max(1, len(sentences)), 3),
        "emoji_per_text": round(emojis / len(clean), 2),
        "egyptian_markers": markers,
        "top_openers": [w for w, _ in openers.most_common(5)
                        if w],
        "privacy_ar": "محلي فقط من نصوص صاحبها؛ قابل للحذف؛ "
                      "لا استنتاج صفات حساسة",
        "detail_ar": "بطاقة أسلوب مقاسة من %d نصًا" % len(clean),
    }


def deep_search_plan(question, max_sources=8):
    """خطة بحث عميق: تفكيك، طبقات مصادر، استشهاد، تناقض.

    بحث مشروع بمصادر عامة واستشهاد؛ لا تجاوز حواجز دفع أو
    تسجيل، ولا إجابة بلا مصدر عند ادعاء واقعة متغيرة.
    """
    q = question.strip() if isinstance(question, str) else ""
    if not q:
        return {"ok": False, "detail_ar": "سؤال فارغ"}
    if not _finite_number(max_sources) or max_sources < 1:
        return {"ok": False,
                "detail_ar": "حد مصادر غير صالح (NaN/سالب مرفوض)"}
    return {
        "ok": True, "question": q,
        "subqueries": [
            q,
            q + " مصدر رسمي",
            q + " آخر تحديث",
            q + " نقد أو حدود أو شروط",
        ],
        "source_tiers": ["official", "primary_document",
                         "reputable_reporting", "community"],
        "max_sources": max(3, min(20, int(max_sources))),
        "rules_ar": [
            "كل واقعة متغيرة باستشهاد ورابط وتاريخ",
            "عند تناقض المصادر يُعرض التناقض ولا يُحسم صامتًا",
            "لا تجاوز حاجز دفع/تسجيل ولا كوكيز حساب",
            "التوقف عند تشبع: مصدران مستقلان متفقان على "
            "الجوهر أو بلوغ حد المصادر",
        ],
        "detail_ar": "خطة بحث عميق بـ4 استعلامات فرعية "
                     "واستشهاد إلزامي",
    }


_GROUP_ACTIONS = (
    ("ban", ("احظر", "حظر"), True),
    ("delete_message", ("احذف", "حذف الرسالة"), True),
    ("mute", ("اكتم", "كتم"), True),
    ("pin", ("ثبت", "ثبّت"), False),
    ("welcome", ("رحب", "رحّب", "ترحيب"), False),
    ("poll", ("استطلاع", "تصويت"), False),
    ("reminder", ("ذكر", "ذكّر", "تذكير"), False),
    ("summary", ("لخص", "لخّص", "ملخص"), False),
)
_GROUP_BANNED = ("سبام", "رسائل جماعية", "كل الأعضاء خاص",
                 "اكشط", "اسحب الأعضاء", "أضف أعضاء")


def group_command_plan(command_ar, actor_role="member"):
    """إدارة مجموعة بجملة عربية واحدة — خطة آمنة لا تنفيذ أعمى.

    المدمّر (حظر/حذف/كتم) يحتاج مشرفًا وتأكيدًا صريحًا
    ومعاينة جافة أولًا، وكل فعل يُسجَّل. السبام وكشط
    الأعضاء مرفوضان بالاسم.
    """
    cmd = command_ar.strip() if isinstance(command_ar, str) else ""
    actor_role = _norm(actor_role)
    if any(b in cmd for b in _GROUP_BANNED):
        return {"allowed": False, "action": None,
                "detail_ar": "مرفوض: سبام/كشط أعضاء لا يُنفَّذ"}
    for action, needles, destructive in _GROUP_ACTIONS:
        if any(n in cmd for n in needles):
            needs_admin = destructive
            allowed = (not needs_admin
                       or actor_role in ("admin", "owner"))
            return {
                "allowed": allowed, "action": action,
                "destructive": destructive,
                "dry_run_first": True,
                "requires_confirmation": destructive,
                "requires_admin": needs_admin,
                "audit_log": True,
                "detail_ar": (
                    "خطة %s: معاينة جافة أولًا%s وتسجيل "
                    "في سجل تدقيق" % (
                        action,
                        " وتأكيد صريح وصلاحية مشرف"
                        if destructive else "")),
            }
    return {"allowed": False, "action": None,
            "detail_ar": "أمر مجموعة غير مفهوم — لا تنفيذ "
                         "بالتخمين"}


# دفتر نقاط مجتمعنا نحن (لا حصد نقاط بوت غيرنا): مكافآت
# معلنة بسقف، مرة واحدة للسبب الواحد، وبلا إحالة ذاتية.
POINT_RULES = {
    "welcome": {"points": 10, "once": True},
    "subscribe_own_channel": {"points": 30, "once": True},
    "referral_real_friend": {"points": 20, "once": False},
    "daily_cap": 100,
}


def award_points(ledger, user_id, reason, referrer_id=None,
                 today_total=0):
    """منح نقاط بضد إساءة: تكرار/ذاتي/سقف يومي يُرفض."""
    if ledger is None:
        ledger = {}
    reason = _norm(reason)
    if not isinstance(ledger, dict) \
            or not _finite_number(today_total) or today_total < 0:
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "دفتر/مجموع يومي غير صالح "
                             "(NaN/سالب مرفوض)"}
    rule = POINT_RULES.get(reason)
    if not isinstance(rule, dict) \
            or not isinstance(user_id, str) or not user_id.strip():
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "سبب نقاط غير معروف"}
    if reason == "referral_real_friend" and (
            not referrer_id or referrer_id == user_id):
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "إحالة ذاتية/بلا محيل — مرفوضة"}
    seen = ledger.setdefault(user_id, {})
    if not isinstance(seen, dict) or not _finite_number(
            seen.get("balance", 0)):
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "رصيد دفتر فاسد — لا منح"}
    if rule["once"] and seen.get(reason):
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "سبب مرة واحدة وقد مُنح — "
                             "لا تكرار بحسابات أو إعادة"}
    if today_total + rule["points"] > POINT_RULES["daily_cap"]:
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "سقف النقاط اليومي — توقف صريح"}
    seen[reason] = seen.get(reason, 0) + 1
    seen["balance"] = seen.get("balance", 0) + rule["points"]
    return {"awarded": rule["points"], "ledger": ledger,
            "balance": seen["balance"],
            "detail_ar": "مُنحت %d نقطة (%s) بسجل معلن"
                         % (rule["points"], reason)}


def onboarding_plan(channel_name="قصص وعبر"):
    """تهيئة مستخدم جديد: أول مكسب في أقل من دقيقة."""
    return {
        "channel": channel_name,
        "steps_ar": [
            "ترحيب بسطر واحد: ماذا سيحصل عليه هنا",
            "ثلاثة أزرار اختيار فقط (قصة اليوم/الأكثر "
            "مشاهدة/روايات) — لا قائمة طويلة",
            "أول مكسب فوري: قصة كاملة أو مقطع جاهز قبل أي "
            "طلب اشتراك أو دعوة",
            "شرح النقاط بشفافية: قيمتها وحدودها وسقفها، "
            "بلا وعد ربح",
            "دعوة صديق اختيارية بعد القيمة، لا بوابة متابعة",
        ],
        "measure_ar": "قياس التسرب عند كل خطوة؛ إصلاح أكبر "
                      "تسرب أولًا بالأرقام",
        "detail_ar": "تهيئة %s: قيمة أولًا ثم دعوة"
                     % channel_name,
    }



def identity_gate(linked_username, documented_username,
                  public_message_readable):
    """هوية حرفية: اسم مشابه ليس الاسم، وغير المقروء مجهول."""
    linked = (linked_username.strip()
              if isinstance(linked_username, str) else "")
    documented = (documented_username.strip()
                  if isinstance(documented_username, str) else "")
    if not linked or not documented:
        return {"ok": False, "reason": "identity_unverified",
                "detail_ar": "هوية «لم أتحقق»: اسم ناقص"}
    if linked != documented:
        return {"ok": False, "reason": "username_mismatch",
                "detail_ar": "الاسم المرتبط %s يختلف حرفيًا عن "
                             "الموثق %s فلا تُنسب إليه صفاته"
                             % (linked, documented)}
    if public_message_readable is not True:
        return {"ok": False, "reason": "message_unreadable",
                "detail_ar": "الرسالة غير مقروءة علنًا فمحتواها "
                             "«لم أتحقق» ولا يُخمَّن"}
    return {"ok": True,
            "detail_ar": "هوية مطابقة حرفيًا ورسالة مقروءة"}


def data_egress_gate(team_known, privacy_policy, retention_days,
                     payload_kind):
    """خروج بيانات لخادم غيرنا: أسرار/عملاء ممنوع دائمًا."""
    kind = _norm(payload_kind)
    if kind in ("secret", "api_key", "env_file",
                "client_code", "personal_data"):
        return {"ok": False, "reason": "payload_forbidden",
                "detail_ar": "ممنوع إرسال %s لأي وكيل خارجي"
                             % kind}
    if kind not in ("prototype_brief", "public_text",
                    "throwaway_code"):
        return {"ok": False, "reason": "payload_unknown",
                "detail_ar": "نوع حمولة مجهول فشل مغلق"}
    if type(team_known) is not bool \
            or type(privacy_policy) is not bool:
        return {"ok": False, "reason": "flags_unverified",
                "detail_ar": "أعلام فريق/خصوصية غير صريحة "
                             "(نص «false» ليس False) فشل مغلق"}
    if team_known is not True or privacy_policy is not True:
        return {"ok": True, "scope": "prototype_only",
                "detail_ar": "فريق/خصوصية غير موثقين: نموذج أولي "
                             "قابل للرمي فقط، والحفظ %s يومًا "
                             "على خوادمهم" % retention_days}
    return {"ok": True, "scope": "documented",
            "detail_ar": "فريق وسياسة موثقان وحفظ %s يومًا معلن"
                         % retention_days}


def credit_meter_gate(daily_points, estimated_task_points,
                      checkpoint_before_exhaustion,
                      referral_points_needed):
    """رصيد بنقاط: تقدير قبل البدء ونقطة حفظ قبل النفاد."""
    if type(referral_points_needed) is not bool \
            or type(checkpoint_before_exhaustion) is not bool:
        return {"ok": False, "reason": "flags_unverified",
                "detail_ar": "أعلام رصيد غير صريحة فشل مغلق"}
    if referral_points_needed is True:
        return {"ok": False, "reason": "referral_harvesting",
                "detail_ar": "إتمام المهمة بنقاط إحالة مرفوض: "
                             "لا حصاد إحالات"}
    if not _finite_number(daily_points) \
            or not _finite_number(estimated_task_points) \
            or daily_points <= 0 or estimated_task_points <= 0:
        return {"ok": False, "reason": "credit_unverified",
                "detail_ar": "نقاط/كلفة «غير متاح» لا صفر "
                             "(NaN/سالب مرفوض)"}
    if estimated_task_points > daily_points and \
            checkpoint_before_exhaustion is not True:
        return {"ok": False, "reason": "stops_mid_task",
                "detail_ar": "الكلفة %s فوق اليومي %s وبلا نقطة "
                             "حفظ فيتوقف منتصف المهمة"
                             % (estimated_task_points, daily_points)}
    return {"ok": True,
            "tasks_per_day": daily_points // estimated_task_points
            if estimated_task_points <= daily_points else 0,
            "detail_ar": "كلفة مقدّرة قبل البدء ونقطة حفظ قبل "
                         "النفاد فلا توقف صامت منتصف مهمة"}

def deploy_artifact_gate(source_export, own_hosting, rollback):
    """رابط حي وحده ليس أصلًا: مصدر واستضافة وتراجع."""
    missing = [n for n, v in (("source_export", source_export),
                              ("own_hosting", own_hosting),
                              ("rollback", rollback))
               if v is not True]
    if missing:
        return {"ok": False, "reason": "url_only_artifact",
                "missing": missing,
                "detail_ar": "رابط على نطاقهم بلا %s: معاينة "
                             "نموذج أولي لا أساس عمل"
                             % "، ".join(missing)}
    return {"ok": True,
            "detail_ar": "مصدر قابل للتصدير واستضافة لنا "
                         "وتراجع موثق"}



def mid_task_interrupt_plan(completed_steps, revised_brief,
                            reserved_action_approved):
    """تدخل أثناء مهمة: عند نقطة حفظ وبموجز معدَّل."""
    if not isinstance(completed_steps, (list, tuple)):
        return {"ok": False, "reason": "no_checkpoint",
                "detail_ar": "خطوات منجزة قائمة صريحة، "
                             "النص ليس قائمة"}
    done = [x.strip() for x in completed_steps
            if isinstance(x, str) and x.strip()]
    if not done or len(done) != len(completed_steps):
        return {"ok": False, "reason": "no_checkpoint"}
    if not isinstance(revised_brief, str) \
            or not revised_brief.strip():
        return {"ok": False, "reason": "no_revised_brief"}
    if reserved_action_approved is not True:
        return {"ok": False, "reason": "reserved_unapproved",
                "detail_ar": "نشر/إرسال/دفع أثناء التدخل "
                             "بموافقة حاضرة فقط"}
    return {"ok": True, "preserved_steps": done,
            "restart_from_zero": False,
            "detail_ar": "توقف عند نقطة حفظ %d خطوة وموجز "
                         "معدَّل يكمل بلا إعادة من الصفر"
                         % len(done)}


def api_claim_gate(official_source_dated, context_tokens,
                   price_known, paid_approved, key_in_vault):
    """ادعاء API: مصدر رسمي مؤرخ وموافقة مبلغ ومفتاح خزنة."""
    if official_source_dated is not True \
            or not _finite_number(context_tokens) \
            or context_tokens <= 0 or price_known is not True:
        return {"ok": False, "reason": "api_claim_unverified",
                "detail_ar": "سياق/سعر/توافق بلا مصدر رسمي "
                             "مؤرخ «لم أتحقق» (NaN مرفوض)"}
    if paid_approved is not True:
        return {"ok": False, "reason": "paid_unapproved",
                "detail_ar": "مبلغ بلا موافقة تسمي المبلغ "
                             "والخدمة مرفوض"}
    if key_in_vault is not True:
        return {"ok": False, "reason": "key_not_in_vault",
                "detail_ar": "مفتاح API في الخزنة فقط لا محادثة"}
    return {"ok": True,
            "detail_ar": "API موثق المصدر والسعر وبموافقة "
                         "ومفتاح خزنة"}

def plan_zaka_patterns(cfg=None, texts=None):
    """ملخص يومي: الأنماط المشروعة جاهزة، والمرفوض مسمى."""
    style = style_memory(texts or [])
    return {
        "source": SOURCE_BOT, "checked": CHECKED,
        "patterns": ["style_memory_local", "deep_search_plan",
                     "group_command_plan", "points_ledger",
                     "onboarding_plan", "audit_bot_claims",
                     "identity_gate", "data_egress_gate",
                     "credit_meter_gate", "deploy_artifact_gate",
                     "mid_task_interrupt_plan", "api_claim_gate"],
        # وقائع رابط 29 ديسمبر نفسه: الهوية والمخرج وAPI
        # مرفوضة عمدًا ورفضها هو النتيجة الصحيحة.
        "gates": [
            identity_gate("zakadeep1_bot", "zakadeep_bot",
                          False),
            data_egress_gate(False, False, "7-90",
                             "prototype_brief"),
            credit_meter_gate(15, 20, True, False),
            deploy_artifact_gate(False, False, False),
            mid_task_interrupt_plan(["brief", "draft"],
                                    "عدّل العنوان", True),
            api_claim_gate(False, None, False, False, False),
        ],
        "rejected": list(REJECTED),
        "style_measured": style["measured"],
        "paid": False, "network": False,
        "detail_ar": (
            "أنماط زكا المشروعة من الصفر: ذاكرة أسلوب محلية"
            "%s، بحث عميق باستشهاد، إدارة مجموعة بتأكيد، "
            "نقاط ضد الإساءة وهوية حرفية وبيانات نموذج أولي "
            "ورصيد بنقطة حفظ — «بلا قيود» وحصد الإحالة "
            "ورابط وحده أساسًا مرفوضة" % (" مقاسة" if style["measured"]
                         else " فارغة بلا نص")),
    }
