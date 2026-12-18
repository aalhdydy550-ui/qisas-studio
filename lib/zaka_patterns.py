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
"""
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


def reject_banned(method):
    """حكم صريح: الطريقة المرفوضة لا تمرّ أبدًا."""
    if method in REJECTED:
        return {"allowed": False, "method": method,
                "detail_ar": "مرفوض صريحًا: %s — لا يُنفَّذ"
                             % method}
    return {"allowed": True, "method": method,
            "detail_ar": "طريقة مشروعة"}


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
    clean = [t.strip() for t in (texts or [])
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
    q = (question or "").strip()
    if not q:
        return {"ok": False, "detail_ar": "سؤال فارغ"}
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
    cmd = (command_ar or "").strip()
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
    ledger = {} if ledger is None else ledger
    rule = POINT_RULES.get(reason)
    if not isinstance(rule, dict) or not user_id:
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "سبب نقاط غير معروف"}
    if reason == "referral_real_friend" and (
            not referrer_id or referrer_id == user_id):
        return {"awarded": 0, "ledger": ledger,
                "detail_ar": "إحالة ذاتية/بلا محيل — مرفوضة"}
    seen = ledger.setdefault(user_id, {})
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


def plan_zaka_patterns(cfg=None, texts=None):
    """ملخص يومي: الأنماط المشروعة جاهزة، والمرفوض مسمى."""
    style = style_memory(texts or [])
    return {
        "source": SOURCE_BOT, "checked": CHECKED,
        "patterns": ["style_memory_local", "deep_search_plan",
                     "group_command_plan", "points_ledger",
                     "onboarding_plan", "audit_bot_claims"],
        "rejected": list(REJECTED),
        "style_measured": style["measured"],
        "paid": False, "network": False,
        "detail_ar": (
            "أنماط زكا المشروعة من الصفر: ذاكرة أسلوب محلية"
            "%s، بحث عميق باستشهاد، إدارة مجموعة بتأكيد، "
            "نقاط ضد الإساءة — «بلا قيود» وحصد الإحالة "
            "مرفوضان" % (" مقاسة" if style["measured"]
                         else " فارغة بلا نص")),
    }
