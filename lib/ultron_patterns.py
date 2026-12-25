#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط منشور Open Ultron — 2026-12-25، من الصفر.

المنشور (24 ديسمبر 2026) عن Open Ultron: مساعد صوتي
مفتوح المصدر لويندوز وأندرويد، وضع Pilot ينقر ويمرر
ويكتب نيابة عن المستخدم، ذاكرة شخصية، تشغيل محلي
Ollama/Gemma، ربط هاتف بكمبيوتر QR، وموافقة قبل النشر
أو الإرسال أو الحذف. المستودع حقيقي على GitHub
(codeWithNitish01/OpenUltron، Apache-2.0، أُنشئ
28 نوفمبر 2026، مبني على OpenJarvis من ستانفورد)؛
التحقق 25 ديسمبر 2026 من README الرسمي نفسه:
Pilot على الكمبيوتر ويندوز فقط، نسخة أندرويد 1.0.6
تجريبية APK ‏arm64 خارج Google Play، اللغات إنجليزية
وهندية وبرتغالية برازيلية فقط (لا عربية)، «مجاني»
يعني كودًا بلا اشتراك لكن العقل إما مفاتيح مجانية
بحدود معدل أو نموذج محلي، والتشغيلات الحقيقية
الموثقة في README هي الحاسبة على ويندوز وصفحة
تجريبية على محاكي أندرويد وباقي الأمثلة أمثلة
لا نتائج. تعليق مجرّب قال إنه بطيء ولا ينفذ صح،
وتعليقان «فيروس» بلا دليل — لا يُعتمد أيٌّ منهما
حكمًا، لكنهما سبب كافٍ لعدم تثبيت APK تجريبي
بصلاحية وصولية على هاتف فيه حساباته.

لا تثبيت ولا نسخ كود ولا APK على هواتف المستخدم
(arm64 لا يناسب armeabi-v7a أصلًا) ولا صلاحية
وصولية لأداة خارجية على حساباته. المفيد يُبنى
من الصفر بوابات وخطة فقط — لا شبكة، لا دفع،
لا تحكم فعلي في جهاز:
- ``pilot_action_gate``: فشل مغلق لأي أتمتة واجهة —
  رفض تطبيقات البنوك/الدفع/كلمات المرور، لا كتابة
  في حقل كلمة مرور/PIN/بطاقة أبدًا، موافقة صريحة
  قبل نشر/إرسال/شراء/حذف/تثبيت، سقف 8 شاشات
  للطلب الواحد ثم توقف وسؤال، وإشارة إيقاف
  (Esc مرتين/تحريك ماوس/زر STOP) توقف فورًا.
- ``perception_plan``: أسماء عناصر التحكم نصًا أولًا
  كقارئ شاشة، ولقطة نافذة واحدة فقط لعنصر بلا اسم،
  ولا لقطة أبدًا وحقل كلمة مرور ظاهر.
- ``instant_route``: أمر حتمي معروف (وقت/صوت/وسائط/
  سطوع/قفل/فتح تطبيق) يُنفذ بلا استدعاء نموذج،
  وغيره للنموذج — لا حرق كريدت على «الساعة كام».
- ``listener_arbitration``: مستمع صوتي واحد نشط
  فقط، الباقي موقوف مؤقتًا ويستأنف بعد سكوت،
  فلا إجابتان لنفس النداء.
- ``memory_gate``/``scrub_secrets``: الذاكرة لما
  يُطلب حفظه صراحة فقط، وكلمات المرور والأكواد
  وأرقام البطاقات والمفاتيح لا تُحفظ وتُنقّى من
  أي نص قبل خروجه لنموذج سحابي.
- ``pairing_plan``: ربط أجهزة المستخدم عبر شبكة
  خاصة فقط (Tailscale/LAN) لا خادم عام، وانقطاع
  الجهاز الرئيسي يعني طابورًا محليًا ومزامنة
  مؤجلة لا فقدان ولا تنفيذ مكرر.
- ``demo_claim_label``: وسم أي عرض «تشغيل حقيقي
  موثق» أو «مثال لما يمكن طلبه» — لا يُقدَّم
  المثال نتيجةً، ويكمل بندَي 64 و69.
"""
import re

CHECKED = "2026-12-25"
SCREEN_CAP = 8
RESUME_AFTER_S = 8

REJECTED = (
    "install_test_apk_on_user_phone",
    "accessibility_control_of_user_accounts",
    "pilot_on_non_windows_claim",
    "arm64_apk_on_armeabi_v7a_phone",
    "arabic_support_claim",
    "always_on_camera_mic",
    "type_password_pin_card",
    "banking_payment_password_app_control",
    "paid_key_without_cost_warning",
    "copy_repo_code",
    "register_account_as_user",
    "cookie_session_bridge",
)

_APPROVAL_ACTIONS = ("post", "send", "buy", "delete",
                     "install", "publish", "pay")
_REFUSED_APPS = ("banking", "payment", "password",
                 "wallet", "authenticator")
_REFUSED_FIELDS = ("password", "pin", "card",
                   "otp", "secret")

_INSTANT = (
    ("time", ("الساعة كام", "الوقت", "what time")),
    ("volume", ("ارفع الصوت", "وطي الصوت", "volume")),
    ("media", ("وقف الموسيقى", "شغل الموسيقى",
               "pause", "next song", "الأغنية اللي بعدها")),
    ("brightness", ("السطوع", "brightness")),
    ("lock", ("اقفل الجهاز", "lock")),
    ("flashlight", ("الكشاف", "flashlight")),
    ("open_app", ("افتح تطبيق", "open app")),
)

_SECRET_PATTERNS = (
    ("api_key", re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{8,}|nvapi-[A-Za-z0-9_-]{8,}"
        r"|ghp_[A-Za-z0-9]{8,})\b")),
    ("card_number", re.compile(
        r"\b(?:\d[ -]?){13,19}\b")),
    ("otp_code", re.compile(
        r"(?:كود|رمز|otp|code)\D{0,12}(\d{4,8})",
        re.IGNORECASE)),
    ("password_value", re.compile(
        r"(?:كلمة السر|الباسورد|password)\s*[:=]\s*\S+",
        re.IGNORECASE)),
)


def reject_banned(method):
    """رفض صريح للطرق المحظورة؛ غيرها مسموح مبدئيًا."""
    m = str(method or "").strip().lower()
    if m in REJECTED:
        return {"allowed": False, "method": m,
                "reason_ar": "طريقة محظورة في هذه الجولة"}
    return {"allowed": True, "method": m, "reason_ar": ""}


def pilot_action_gate(action, app_kind="normal",
                      field_kind="text", approved=False,
                      screens_seen=0, stop_signal=False):
    """بوابة أي فعل أتمتة واجهة — فشل مغلق بالترتيب:
    إيقاف، تطبيق مرفوض، حقل مرفوض، سقف شاشات، موافقة.
    """
    act = str(action or "").strip().lower()
    app = str(app_kind or "").strip().lower()
    field = str(field_kind or "").strip().lower()
    if type(screens_seen) not in (int, float) \
            or isinstance(screens_seen, bool) \
            or screens_seen < 0:
        raise ValueError("عدد شاشات غير صالح")
    if stop_signal:
        return {"allowed": False, "action": act,
                "reason_ar": "إشارة إيقاف — توقف فوري"}
    if app in _REFUSED_APPS:
        return {"allowed": False, "action": act,
                "reason_ar": "تطبيق بنوك/دفع/كلمات مرور "
                             "لا يُتحكم فيه أبدًا"}
    if field in _REFUSED_FIELDS:
        return {"allowed": False, "action": act,
                "reason_ar": "لا كتابة في حقل كلمة "
                             "مرور/PIN/بطاقة/كود أبدًا"}
    if screens_seen >= SCREEN_CAP:
        return {"allowed": False, "action": act,
                "reason_ar": "بلغ سقف %d شاشات للطلب — "
                             "توقف واسأل قبل الإكمال"
                             % SCREEN_CAP,
                "needs_user": True}
    if act in _APPROVAL_ACTIONS and not approved:
        return {"allowed": False, "action": act,
                "reason_ar": "فعل نشر/إرسال/شراء/حذف/"
                             "تثبيت يحتاج موافقة صريحة "
                             "قبل التنفيذ",
                "needs_approval": True}
    return {"allowed": True, "action": act,
            "reason_ar": "", "screens_left":
            SCREEN_CAP - int(screens_seen)}


def perception_plan(controls, password_visible=False):
    """أسماء عناصر التحكم أولًا؛ لقطة نافذة واحدة فقط
    لعنصر بلا اسم، ولا لقطة وحقل كلمة مرور ظاهر."""
    if not isinstance(controls, (list, tuple)):
        raise ValueError("قائمة عناصر تحكم مطلوبة")
    named, unnamed = [], []
    for c in controls:
        if not isinstance(c, dict):
            raise ValueError("عنصر تحكم غير صالح")
        name = str(c.get("name") or "").strip()
        if name:
            named.append(name)
        else:
            unnamed.append(str(c.get("kind") or "icon"))
    screenshot = bool(unnamed) and not password_visible
    return {"named_controls": named,
            "unnamed_controls": unnamed,
            "screenshot": screenshot,
            "screenshot_scope": "one_window" if screenshot
            else "none",
            "reason_ar": ("حقل كلمة مرور ظاهر — لا لقطة"
                          if unnamed and password_visible
                          else "أسماء نصية أولًا، لقطة "
                               "نافذة واحدة لعنصر بلا اسم "
                               "فقط" if screenshot
                          else "كل العناصر مسماة — "
                               "لا لقطة أصلًا")}


def instant_route(text):
    """أمر حتمي معروف بلا استدعاء نموذج؛ غيره للنموذج."""
    t = str(text or "").strip().lower()
    if not t:
        raise ValueError("نص أمر مطلوب")
    for kind, phrases in _INSTANT:
        if any(p in t for p in phrases):
            return {"route": "instant", "kind": kind,
                    "ai_call": False,
                    "reason_ar": "أمر حتمي معروف — تنفيذ "
                                 "محلي بلا كريدت نموذج"}
    return {"route": "model", "kind": "open",
            "ai_call": True,
            "reason_ar": "طلب مفتوح — للنموذج المحلي "
                         "أولًا ثم السحابي بحدوده"}


def listener_arbitration(listeners):
    """مستمع صوتي واحد نشط فقط (الأعلى أولوية)،
    والباقي موقوف يستأنف بعد سكوت — لا إجابتان."""
    if not isinstance(listeners, (list, tuple)) \
            or not listeners:
        raise ValueError("قائمة مستمعين مطلوبة")
    rows = []
    for item in listeners:
        if not isinstance(item, dict) \
                or not str(item.get("name") or "").strip():
            raise ValueError("مستمع باسم مطلوب")
        prio = item.get("priority", 0)
        if type(prio) not in (int, float) \
                or isinstance(prio, bool):
            raise ValueError("أولوية غير صالحة")
        rows.append({"name": str(item["name"]).strip(),
                     "priority": prio})
    rows.sort(key=lambda r: -r["priority"])
    return {"active": rows[0]["name"],
            "paused": [r["name"] for r in rows[1:]],
            "resume_after_s": RESUME_AFTER_S,
            "reason_ar": "مستمع واحد نشط؛ الموقوف "
                         "يستأنف بعد %d ثوانٍ من السكوت"
                         % RESUME_AFTER_S}


def scrub_secrets(text):
    """تنقية مفاتيح/بطاقات/أكواد/كلمات مرور من نص
    قبل خروجه لأي نموذج سحابي — بلا تسجيل القيم."""
    out = str(text or "")
    kinds = []
    for kind, pattern in _SECRET_PATTERNS:
        out, n = pattern.subn("[محذوف:%s]" % kind, out)
        if n:
            kinds.append(kind)
    return {"text": out, "redactions": len(kinds),
            "kinds": kinds}


def memory_gate(text, explicit=False):
    """الذاكرة لما يُطلب حفظه صراحة فقط، ولا أسرار."""
    t = str(text or "").strip()
    if not t:
        raise ValueError("نص ذاكرة مطلوب")
    found = scrub_secrets(t)
    if found["redactions"]:
        return {"allowed": False,
                "reason_ar": "فيه سر (%s) — لا يُحفظ أبدًا"
                             % "، ".join(found["kinds"])}
    if not explicit:
        return {"allowed": False,
                "reason_ar": "لا حفظ بلا طلب صريح "
                             "«افتكر كذا»"}
    return {"allowed": True, "reason_ar": "",
            "stored_text": t}


def pairing_plan(transport, main_online=True):
    """ربط أجهزة المستخدم بشبكة خاصة فقط؛ انقطاع
    الرئيسي = طابور محلي ومزامنة مؤجلة بلا تكرار."""
    tr = str(transport or "").strip().lower()
    if tr not in ("tailscale", "lan", "private_vpn"):
        return {"allowed": False, "transport": tr,
                "reason_ar": "الربط عبر شبكة خاصة فقط "
                             "(Tailscale/LAN) — لا خادم "
                             "عام يرى أجهزة المستخدم"}
    if main_online:
        return {"allowed": True, "transport": tr,
                "mode": "live",
                "reason_ar": "اقتران QR مرة واحدة، "
                             "تاريخ مشترك واحد"}
    return {"allowed": True, "transport": tr,
            "mode": "deferred_sync",
            "reason_ar": "الرئيسي مقفول — عمل محلي "
                         "وطابور مزامنة مؤجلة، بلا "
                         "تنفيذ مكرر عند العودة"}


def demo_claim_label(kind, verified_runs=0):
    """وسم عرض: تشغيل حقيقي موثق أو مثال لا نتيجة."""
    k = str(kind or "").strip().lower()
    if type(verified_runs) not in (int, float) \
            or isinstance(verified_runs, bool) \
            or verified_runs < 0:
        raise ValueError("عدد تشغيلات غير صالح")
    if k == "real_run" and verified_runs >= 1:
        return {"label_ar": "تشغيل حقيقي موثق",
                "present_as_result": True}
    return {"label_ar": "مثال لما يمكن طلبه — "
                        "لا نتيجة موثقة",
            "present_as_result": False}


def plan_ultron_patterns(cfg=None):
    """خطة الجولة: بوابات فقط، بلا شبكة ولا دفع
    ولا تحكم فعلي في جهاز ولا تثبيت."""
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "detail_ar": ("بوابة أتمتة واجهة فشل مغلق "
                          "(لا بنوك/كلمات مرور، موافقة "
                          "قبل نشر/حذف، سقف 8 شاشات، "
                          "إيقاف فوري) وإدراك بالأسماء "
                          "قبل اللقطة وأوامر فورية بلا "
                          "نموذج ومستمع واحد وذاكرة "
                          "بلا أسرار واقتران خاص "
                          "بمزامنة مؤجلة؛ لا APK تجريبي "
                          "ولا وصولية على حساباته"),
            "rejected": list(REJECTED),
            "gates": ["pilot_action_gate",
                      "perception_plan", "instant_route",
                      "listener_arbitration",
                      "memory_gate", "scrub_secrets",
                      "pairing_plan",
                      "demo_claim_label"],
            "voice_rule_ar": "صوت عمر محسن الأصلي فقط، "
                             "لا بديل ولا استنساخ"}
