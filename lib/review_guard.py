#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس المراجعة — أنماط حوكمة من مسح OpenWorker (2026-12-13).

المصدر: andrewyng/openworker (MIT) — «Governed by design» و
docs/approval-guidance.md. الأنماط أُعيد بناؤها من الصفر هنا،
بلا نسخ كود، فوق بوابة الموافقة القائمة (``lib/approval.py``)
التي تملك أصلًا المستويات الخمسة وأرضية الأمان والمنح وسجل
القرارات. ما كان ناقصًا وأضيف هنا:

1. **قاطع الرفض المتكرر (circuit breaker):** رفضات متتالية
   (افتراضيًا 3) تُوقف الموافقة التلقائية وتعيد التحكم للإنسان؛
   لا يُصفَّر إلا بفعل صريح (``reset_breaker`` / أمر CLI)،
   وأي موافقة بشرية تكسر سلسلة الرفض.
2. **إرشاد مراجعة لكل دور (approval guidance):** نص قصير
   (≤2400 حرف) يكتبه الإنسان لكل دور/فريق ليصف العمل الطبيعي
   والحدود الصريحة لمراجع الموافقة. الإرشاد معلومة فقط: لا
   يمنح وصولًا، لا يتجاوز أرضية الأمان، ولا يغيّره توجيه
   وكيل — يُضبط من CLI الإنسان فقط ويُختم ببصمة محتوى.
3. **ركن الأسئلة غير المراقبة (parked asks):** تشغيل بلا إنسان
   لا يوافق على نفسه أبدًا؛ سؤال ``ask`` يُركن في صندوق وارد
   (``parked-asks.json``) حتى يجيب إنسان. تغيّر السياق يُبطل
   السؤال المركون: الحل ببصمة سياق مختلفة يُرفض كقديم (stale).
4. **سياق متضخم = عدم يقين للإنسان:** سياق مراجعة أطول من
   64000 حرف لا يُقتطع بصمت؛ يُعلن «uncertain-human».

حالة موجودة لكن فاسدة (JSON مقطوع/أنواع خاطئة/قاطع ناقص)
= قاطع مقطوع fail-closed لا تصفير صامت؛ الغياب وحده بداية
نظيفة، والتصفير البشري الصريح وحده يفكّ فسادًا أو قطعًا.
الحالة في مجلد إعداد الموافقة نفسه (``QISAS_APPROVAL_DIR`` أو
``~/.qisas-studio``): ``review-guard.json`` (القاطع + الإرشاد)
و``parked-asks.json`` (الصندوق). كتابة ذرية 0600. الوحدة
مستقلة: لا تستورد وحدات lib أخرى.
"""
import hashlib
import json
import os
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")

STATE_FILENAME = "review-guard.json"
PARKED_FILENAME = "parked-asks.json"
APPROVAL_DIR_ENV = "QISAS_APPROVAL_DIR"
DEFAULT_DIR = os.path.join("~", ".qisas-studio")

GUIDANCE_MAX_CHARS = 2400
CONTEXT_MAX_CHARS = 64000
DEFAULT_DENIAL_THRESHOLD = 3


class ReviewGuardError(Exception):
    """خطأ في حارس المراجعة (رسالته عربية)."""


def state_dir(directory=None):
    if directory:
        return os.path.expanduser(directory)
    override = os.environ.get(APPROVAL_DIR_ENV, "").strip()
    return os.path.expanduser(override or DEFAULT_DIR)


def _now():
    return datetime.now(tz=CAIRO).isoformat(timespec="seconds")


def _atomic_write(path, payload):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".",
                               suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load(path, default):
    """(موجود؟، بيانات، فاسد؟) — الفساد لا يُخفى بافتراضي صامت."""
    if not os.path.isfile(path):
        return False, default, False
    corrupt = False
    data = default
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        corrupt = True
    if corrupt or not isinstance(data, dict):
        return True, default, True
    return True, data, False

def _state_path(directory=None):
    return os.path.join(state_dir(directory), STATE_FILENAME)


def _parked_path(directory=None):
    return os.path.join(state_dir(directory), PARKED_FILENAME)


def _corrupt_state(guidance=None):
    """حالة فساد: قاطع مقطوع حتى تصفير بشري صريح (fail-closed)."""
    return {
        "breaker": {
            "consecutive_denials": DEFAULT_DENIAL_THRESHOLD,
            "threshold": DEFAULT_DENIAL_THRESHOLD,
            "tripped": True,
            "tripped_at": None,
            "last_denial_at": None,
            "corrupt": True,
        },
        "guidance": guidance if isinstance(guidance, dict) else {},
    }


def _load_state(directory=None):
    exists, data, corrupt = _load(_state_path(directory), {})
    if not exists:
        return {
            "breaker": {
                "consecutive_denials": 0,
                "threshold": DEFAULT_DENIAL_THRESHOLD,
                "tripped": False,
                "tripped_at": None,
                "last_denial_at": None,
            },
            "guidance": {},
        }
    guidance = data.get("guidance")
    if corrupt or not isinstance(data.get("breaker"), dict) \
            or not isinstance(guidance, dict):
        return _corrupt_state(guidance)
    breaker = data["breaker"]
    denials = breaker.get("consecutive_denials")
    threshold = breaker.get("threshold")
    tripped = breaker.get("tripped")
    stamps = (breaker.get("tripped_at"),
              breaker.get("last_denial_at"))
    if (type(denials) is not int or denials < 0
            or type(threshold) is not int or threshold < 1
            or type(tripped) is not bool
            or any(s is not None and not isinstance(s, str)
                   for s in stamps)):
        return _corrupt_state(guidance)
    return {
        "breaker": {
            "consecutive_denials": denials,
            "threshold": threshold,
            # رفض بلغ العتبة بلا قطع مسجل = قطع، لا فتح.
            "tripped": tripped or denials >= threshold,
            "tripped_at": stamps[0],
            "last_denial_at": stamps[1],
        },
        "guidance": guidance,
    }

def _save_state(state, directory=None):
    _atomic_write(_state_path(directory), state)


# ------------------------------------------------------------------
# 1) قاطع الرفض المتكرر
# ------------------------------------------------------------------

def breaker_status(directory=None):
    """حالة القاطع: مقطوع؟ كم رفضًا متتاليًا؟ ما العتبة؟"""
    return dict(_load_state(directory)["breaker"])


def record_denial(directory=None, threshold=None):
    """سجّل رفضًا؛ عند بلوغ العتبة يُقطع القاطع. ترجع الحالة."""
    state = _load_state(directory)
    b = state["breaker"]
    if threshold is not None:
        if type(threshold) is not int or threshold < 1:
            raise ReviewGuardError("عتبة القاطع يجب أن تكون ≥ 1")
        b["threshold"] = threshold
    b["consecutive_denials"] += 1
    b["last_denial_at"] = _now()
    if b["consecutive_denials"] >= b["threshold"] and not b["tripped"]:
        b["tripped"] = True
        b["tripped_at"] = _now()
    _save_state(state, directory)
    return dict(b)


def record_human_approval(directory=None):
    """موافقة بشرية تكسر سلسلة الرفض (ولا تُصفّر قاطعًا مقطوعًا)."""
    state = _load_state(directory)
    state["breaker"]["consecutive_denials"] = 0
    _save_state(state, directory)
    return dict(state["breaker"])


def reset_breaker(directory=None):
    """تصفير صريح بيد الإنسان وحده — الطريق الوحيد لفك القاطع."""
    state = _load_state(directory)
    state["breaker"].update(consecutive_denials=0, tripped=False,
                            tripped_at=None)
    _save_state(state, directory)
    return dict(state["breaker"])


def auto_approval_paused(directory=None):
    """هل الموافقة التلقائية موقوفة بالقاطع الآن؟"""
    return bool(_load_state(directory)["breaker"]["tripped"])


# ------------------------------------------------------------------
# 2) إرشاد مراجعة لكل دور
# ------------------------------------------------------------------

def set_guidance(role, text, directory=None):
    """اضبط إرشاد دور (فعل إنسان عبر CLI). ≤2400 حرف، مختوم ببصمة.

    نص فارغ يمسح الإرشاد. الإرشاد لا يمنح أي وصول — معلومة
    للمراجع فقط، ولا يتجاوز أرضية الأمان أبدًا.
    """
    role = (role or "").strip()
    if not role:
        raise ReviewGuardError("اسم الدور فارغ")
    text = (text or "").strip()
    if len(text) > GUIDANCE_MAX_CHARS:
        raise ReviewGuardError(
            "إرشاد المراجعة أطول من %d حرف (%d) — اختصره لفقرة "
            "أو فقرتين" % (GUIDANCE_MAX_CHARS, len(text)))
    state = _load_state(directory)
    if not text:
        state["guidance"].pop(role, None)
        _save_state(state, directory)
        return {"role": role, "cleared": True}
    entry = {
        "text": text,
        "fingerprint": hashlib.sha256(
            text.encode("utf-8")).hexdigest()[:16],
        "set_at": _now(),
        "grants_access": False,
    }
    state["guidance"][role] = entry
    _save_state(state, directory)
    return {"role": role, **entry}


def get_guidance(role=None, directory=None):
    """إرشاد دور بعينه، أو كل الإرشادات إن لم يُسمَّ دور."""
    guidance = _load_state(directory)["guidance"]
    if role is None:
        return dict(guidance)
    return guidance.get((role or "").strip())


# ------------------------------------------------------------------
# 3) ركن الأسئلة غير المراقبة
# ------------------------------------------------------------------

def context_fingerprint(context):
    return hashlib.sha256(
        (context or "").encode("utf-8")).hexdigest()[:16]


def assess_context(context):
    """سياق مراجعة متضخم لا يُقتطع بصمت: عدم يقين للإنسان."""
    size = len(context or "")
    if size > CONTEXT_MAX_CHARS:
        return {"verdict": "uncertain-human", "chars": size,
                "reason": "سياق المراجعة %d حرف > %d — لا اقتطاع "
                          "صامت؛ يلزم إنسان" % (size, CONTEXT_MAX_CHARS)}
    return {"verdict": "ok", "chars": size, "reason": ""}


def _load_parked_items(directory=None):
    """بنود الصندوق؛ ملف موجود فاسد يرفع ولا يُصفَّر/يُكتب فوقه."""
    exists, data, corrupt = _load(_parked_path(directory),
                                  {"items": []})
    items = data.get("items")
    if corrupt or (exists and not isinstance(items, list)) or (
            isinstance(items, list)
            and any(not isinstance(i, dict) for i in items)):
        raise ReviewGuardError(
            "صندوق الأسئلة المركونة فاسد — لا قراءة ولا كتابة فوقه "
            "حتى يصلحه إنسان (fail-closed)")
    return items if isinstance(items, list) else []


def park_ask(action, scope="*", reason="", context="",
             directory=None):
    """اركن سؤال موافقة غير مراقب في الصندوق؛ ترجع البند."""
    action = (action or "").strip()
    if not action:
        raise ReviewGuardError("اسم الفعل فارغ")
    path = _parked_path(directory)
    items = _load_parked_items(directory)
    item = {
        "id": "ask-%04d" % (len(items) + 1),
        "action": action,
        "scope": scope or "*",
        "reason": reason or "",
        "context_fingerprint": context_fingerprint(context),
        "parked_at": _now(),
        "status": "parked",
        "resolved_at": None,
        "resolution": None,
    }
    items.append(item)
    _atomic_write(path, {"items": items})
    return dict(item)


def list_parked(directory=None, include_resolved=False):
    items = _load_parked_items(directory)
    if include_resolved:
        return list(items)
    return [i for i in items if i.get("status") == "parked"]


def resolve_parked(item_id, resolution, context=None, directory=None):
    """حلّ سؤال مركون بيد إنسان. سياق تغيّر = سؤال قديم يُرفض.

    ``resolution``: ``approved`` أو ``denied``. إن مُرّر ``context``
    وبصمته تختلف عن بصمة الركن، يُبطل البند (stale) ولا يُحلّ.
    """
    if resolution not in ("approved", "denied"):
        raise ReviewGuardError(
            "الحل يجب أن يكون معتمدًا (approved) أو مرفوضًا (denied)")
    path = _parked_path(directory)
    items = _load_parked_items(directory)
    for item in items:
        if item.get("id") != item_id:
            continue
        if item.get("status") != "parked":
            from lib import state_unify as _su
            raise ReviewGuardError(
                "البند %s ليس مركونًا (حالته: %s)"
                % (item_id, _su.status_label(item.get("status"))))
        if context is not None and context_fingerprint(context) != \
                item.get("context_fingerprint"):
            item["status"] = "stale"
            item["resolved_at"] = _now()
            item["resolution"] = "stale-context"
            _atomic_write(path, {"items": items})
            raise ReviewGuardError(
                "السياق تغيّر منذ الركن — البند %s أُبطل (قديم) "
                "ولا يُحلّ على سياق جديد" % item_id)
        item["status"] = "resolved"
        item["resolution"] = resolution
        item["resolved_at"] = _now()
        _atomic_write(path, {"items": items})
        if resolution == "denied":
            record_denial(directory)
        else:
            record_human_approval(directory)
        return dict(item)
    raise ReviewGuardError("لا بند مركون بالمعرّف %s" % item_id)
