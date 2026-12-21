#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس النشر — جولة Ibrahim (v0.1.67)، المرحلة 1.

بوابة واحدة قبل النشر + تحقق مستقل من مستويين بعد النشر +
ناظر مواعيد ينبّه على الفشل الجديد فقط. الحارس يفحص
ويتحقق وينبّه — ولا ينشر أبدًا، ولا يعيد النشر تلقائيًا
أبدًا (المراجعة البشرية هي البوابة النهائية).

- ``check(asset)``: فحص قبل النشر يرفض بسرعة بخطأ عربي
  صريح عند أول نقص — الأصل (ملف + كابشن + صورة)، ثم
  النطاق المغلق بالفشل (ليست صفحة «مركز الألماني»
  المستبعدة؛ محتوى أصلي فقط؛ بلا بوابة متابعة؛ بلا قمع
  تعليق بكلمة مفتاحية)، ثم ``check_caption``، ثم حدود
  المنصة من ثوابت ``publish.py``، ثم فحوصات ما قبل النشر
  القائمة عبر واجهاتها العامة فقط.
- ``verify(platform, post_id, expected)``: مستويان —
  المستوى 1 سجل نتيجة النشر كما أبلغ بها الناشر؛ والمستوى
  2 إعادة قراءة مستقلة للمنشور المنشور فعلًا عبر أداة
  القراءة القائمة للمنصة ومطابقته بدقة مع المتوقع. لا
  نتيجة ``verified`` إلا بدليل المستوى 2 مربوط. منصة بلا
  مسار قراءة متحقق (TikTok) → ``not_verifiable`` صراحةً.
- ``watch(slots)``: يقرأ سجل وقائع ``schedule_watch``
  قبل كل موعد؛ وعند موعد فائت/فاشل جديد يصدر تنبيهًا
  واحدًا عبر ``notify.notify_once`` (مفتاح لكل منشور) —
  التنبيه فقط على الفشل الجديد مقابل آخر أساس سليم معروف
  في ملف حالة الحارس.

قارئا المنصتين قابلان للحقن/المحاكاة (نمط ``runner=`` في
``social_publish.py``) فتعمل الاختبارات بلا شبكة. التنبيهات
عبر قناة السجل فقط؛ لا عميل شبكة جديد في هذه الوحدة إطلاقًا.

مصفوفة الفجوات + سجل التحكم + بوابة الكناري (أنماط AlphaCLI
§4.5 و§4.6 — جولة تنفيذ الأنماط، T4):

- ``coverage_matrix(assets, checks)``: مصفوفة (أصل × منصة/فحص)
  كل خلية واحدة من أربع حالات مميزة: ``tested`` (مُختبَر
  وناجح) / ``inspected`` (مُفتَّش ولم يُنشر) / ``invalid``
  (غير صالح) / ``never_reached`` (لم يُصَل إليه إطلاقًا).
  خلايا ``never_reached`` وحدها هي قائمة الفجوات من الدقيقة
  الأولى (مفتاح ``gaps`` + ``coverage_gaps()`` +
  ``summarize_coverage()``). تُستمد الحالات من دليل صريح
  ثم من أحكام مسجَّلة في حالة الحارس؛ وما عداها
  ``never_reached`` عمدًا — الفراغ نفسه هو المعلومة.
- ``canary_check()``: بوابة كناري — قراءة الملف الذهبي
  المعروف ``demo/story.txt`` والتحقق منه عبر ``verify()``
  بقارئ يرجع النص نفسه؛ أي فشل يعني مسار التحقق نفسه
  معطوب. ``check()`` يشغّلها أولًا افتراضيًا، وفشلها يُبطل
  الدفعة كلها (``PublishGuardError`` بحكم «غير صالحة») قبل
  تقييم أي أصل منفردًا.
- ``record_verdict()`` / ``verdict_for()``: حكم واحد نهائي
  لكل عنصر تحكم (أصل × فحص) في حقل ``verdicts`` بملف حالة
  الحارس؛ فحص قبل نشر ناجح يُسجَّل ``inspected`` وتحقق
  ناجح ``tested``. مع ``skip_if_recorded=True`` لا يعيد
  ``check()`` / ``verify()`` الفحص أعمى — الحكم المسجَّل
  يغلق السؤال. ``check()`` نفسه يعيد التقييم افتراضيًا لأن
  الأصل قد يتغير؛ التخطي اختيار صريح من المتصل وحده.
"""
import json
import os
import subprocess
import tempfile
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from lib import caption_check as caption_check_lib
from lib import notify as notify_lib
from lib import publish as publish_lib
from lib import schedule_watch as schedule_watch_lib
from lib import social_publish as social_publish_lib

CAIRO = ZoneInfo("Africa/Cairo")

# صفحة «مركز الألماني المتكامل للسيارات» — مستبعدة من كل
# النشر (قرار دائم منذ 28 نوفمبر 2026: تحدي المليون مشاهدة
# على «قصص وعبر» وحدها). أي أصل يستهدفها يُرفض فورًا.
EXCLUDED_PAGE_IDS = frozenset({"1317605784778181"})

PLATFORMS = ("facebook", "youtube", "tiktok", "instagram")

# المنصات التي لها مسار قراءة متحقق لإعادة قراءة المنشور
# (بوابة T0): فيسبوك عبر facebook-cli، ويوتيوب عبر
# youtube-mcp-server. TikTok بلا مسار قراءة متحقق.
READABLE_PLATFORMS = ("facebook", "youtube")

STATE_FILENAME = "publish-guard-state.json"
STATE_SCHEMA_VERSION = 1

# المواعيد الافتراضية (بتوقيت القاهرة): النشر الصباحي،
# أعلى شورت، الفيديو الطويل المسائي، وفصل الرواية اليومي.
# routine هو اسم الروتين كما يظهر في سجل الوقوعات
# (runs/routines.ledger.jsonl)؛ والمواعيد تُمرَّر كمدخل
# عادةً فيتجاوز المتصل هذه القائمة.
DEFAULT_SLOTS = (
    {"time": "09:00", "routine": "qisas-morning-publish",
     "label": "النشر الصباحي"},
    {"time": "15:00", "routine": "qisas-top-shorts",
     "label": "أعلى شورت"},
    {"time": "20:03", "routine": "qisas-evening-publish",
     "label": "الفيديو الطويل المسائي"},
    {"time": "21:00", "routine": "novel-daily-chapter",
     "label": "فصل الرواية اليومي"},
)

YOUTUBE_MCP_CLIENT = os.path.expanduser(
    "~/workspace/custom-connectors/custom.youtube-mcp/bin/client.py")

# قفل خيوط داخل العملية لكتابة ملف الحالة (يكمل الكتابة
# الذرية بين العمليات).
_STATE_THREAD_LOCK = threading.Lock()


class PublishGuardError(Exception):
    """خطأ حارس النشر (رسالته عربية)."""


def default_runs_dir():
    """مجلد runs الافتراضي: runs/ بجانب مجلد lib هذا."""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "runs")


def state_path(runs_dir=None):
    """مسار ملف حالة الحارس (runs/publish-guard-state.json)."""
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    return os.path.join(base, STATE_FILENAME)


def _empty_state():
    return {"schema_version": STATE_SCHEMA_VERSION,
            "last_ok": {}, "notified": {}, "verdicts": {},
            "approvals": {}, "drafts": {}, "novel_gates": {}}


def _read_dict_section(data, key):
    """اقرأ قسم قاموس-قواميس من ملف الحالة؛ تالف ← {}."""
    section = data.get(key)
    if not isinstance(section, dict):
        return {}
    return {k: dict(v) for k, v in section.items()
            if isinstance(v, dict)}


def _read_guard_state(path):
    """اقرأ ملف حالة الحارس؛ غائب أو تالف ← حالة فارغة."""
    if not os.path.isfile(path):
        return _empty_state()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return _empty_state()
    if not isinstance(data, dict):
        return _empty_state()
    state = _empty_state()
    if isinstance(data.get("last_ok"), dict):
        state["last_ok"] = dict(data["last_ok"])
    if isinstance(data.get("notified"), dict):
        state["notified"] = dict(data["notified"])
    if isinstance(data.get("verdicts"), dict):
        # أحكام نهائية فقط (قواميس)؛ أي قيمة أخرى تُهمل
        # لتتحمل ملفات حالة قديمة أو تالفة جزئيًا.
        state["verdicts"] = {
            key: dict(value)
            for key, value in data["verdicts"].items()
            if isinstance(value, dict)}
    # أقسام البوابات غير الملزِمة (جولة الأنماط v0.1.68):
    # اعتماد سكربتات، ومراجعات مسودات، وبوابات بداية روايات.
    state["approvals"] = _read_dict_section(data, "approvals")
    state["drafts"] = _read_dict_section(data, "drafts")
    state["novel_gates"] = _read_dict_section(data, "novel_gates")
    return state


def _write_guard_state(state, path):
    """اكتب ملف حالة الحارس ذريًا بصلاحية 0600.

    هذه الدالة الوحيدة التي تكتب ملف الحالة في الوحدة
    (نمط مسار كتابة واحد) — كل تحديث للحالة يمر بها.
    """
    with _STATE_THREAD_LOCK:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=os.path.dirname(path), prefix=".publish-guard-",
            suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(state, fh, ensure_ascii=False, indent=2, allow_nan=False)
                fh.write("\n")
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    return path


def now_cairo_iso():
    """الآن بتوقيت القاهرة بصيغة ISO."""
    return datetime.now(tz=CAIRO).isoformat(timespec="seconds")


def _coerce_now(now):
    """وحّد now (datetime/نص ISO/بلا قيمة) إلى datetime القاهرة."""
    if isinstance(now, datetime):
        when = now
    elif isinstance(now, str) and now.strip():
        try:
            when = datetime.fromisoformat(now.strip())
        except ValueError:
            raise PublishGuardError(
                "وقت غير صالح للمراقبة: %s" % now)
    elif now is None:
        return datetime.now(tz=CAIRO)
    else:
        raise PublishGuardError("وقت غير صالح للمراقبة: %r" % (now,))
    if when.tzinfo is None:
        when = when.replace(tzinfo=CAIRO)
    return when.astimezone(CAIRO)


def _parse_ts(value):
    """نص ISO ← datetime القاهرة، أو None إن تعذّر."""
    if isinstance(value, datetime):
        when = value
    elif isinstance(value, str) and value.strip():
        try:
            when = datetime.fromisoformat(value.strip())
        except ValueError:
            return None
    else:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=CAIRO)
    return when.astimezone(CAIRO)


# ─── مصفوفة الفجوات + سجل التحكم + بوابة الكناري ───
# (أنماط AlphaCLI §4.5 و§4.6 — جولة تنفيذ الأنماط، T4)

# الحالات الأربع المميزة لخلية في مصفوفة التغطية:
# tested: مُختبَر وناجح (تحقق بعد النشر بدليل المستوى 2).
# inspected: مُفتَّش ولم يُنشر (فحص قبل النشر ناجح بلا نشر).
# invalid: غير صالح (حكم مسجَّل بالفساد أو دليل صريح به).
# never_reached: لم يُصَل إليه إطلاقًا — وهذه الخلايا وحدها
# هي قائمة الفجوات.
CELL_STATES = ("tested", "inspected", "invalid", "never_reached")

# الملف الذهبي للكناري: قصة معروفة موجودة في الشجرة
# (demo/story.txt) — صغيرة وثابتة؛ قراءتها والتحقق منها
# عبر verify() هما «الطلب معروف-الصلاحية».
CANARY_GOLDEN_REL = os.path.join("demo", "story.txt")


def default_canary_path():
    """المسار الافتراضي للملف الذهبي (demo/story.txt في الشجرة)."""
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        CANARY_GOLDEN_REL)


def _read_canary_text(path):
    """اقرأ الملف الذهبي نصًا UTF-8."""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def canary_check(golden_path=None, reader=None, verify_reader=None):
    """بوابة الكناري: طلب معروف-الصلاحية.

    يقرأ الملف الذهبي (افتراضيًا ``demo/story.txt``) ويتحقق
    منه عبر ``verify()`` بقارئ يرجع النص نفسه كما قُرئ من
    القرص؛ فإن رجع ``verify()`` أي شيء غير ``"verified"``
    فالكناري فاشل — أي أن مسار التحقق نفسه معطوب، لا أن
    الأصل المعيَّن فاشل.

    golden_path: تجاوز لمسار الملف الذهبي (للمحاكاة).
    reader: تجاوز قابل للحقن ``reader(path) -> نص``
    (افتراضيًا قراءة UTF-8 من القرص). verify_reader: تجاوز
    لقارئ فيسبوك داخل ``verify()`` (للمحاكاة).

    ترجع ``{"ok": True, "golden_path", "bytes", "chars",
    "verify_status": "verified"}`` عند النجاح، و``{"ok":
    False, "reason": ...}`` عند أي فشل — ولا ترفع إطلاقًا.
    المتصل (``check()``) يحوّل الفشل إلى
    ``PublishGuardError`` يُبطل الدفعة كلها.
    """
    path = os.path.abspath(os.path.expanduser(
        golden_path or default_canary_path()))
    read = reader or _read_canary_text
    try:
        text = read(path)
    except Exception as e:  # noqa: BLE001 — أي فشل قراءة
        # هو فشل كناري، لا استثناء يُمرَّر للمتصل.
        return {"ok": False, "golden_path": path,
                "reason": "تعذّرت قراءة الملف الذهبي %s: %s"
                          % (path, e)}
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "golden_path": path,
                "reason": "الملف الذهبي فارغ أو غير نصي: %s"
                          % path}
    fb_reader = verify_reader or (lambda pid: {"text": text})
    result = verify("facebook", "canary",
                    {"caption": text,
                     "reported": {"state": "published"}},
                    facebook_reader=fb_reader)
    if result.get("status") != "verified":
        from lib import state_unify as _su
        return {"ok": False, "golden_path": path,
                "reason": "الكناري فشل: التحقق من الملف الذهبي "
                          "رجع بحالة %s — %s"
                          % (_su.status_label(result.get("status")),
                             result.get("reason") or "بلا تفاصيل")}
    return {"ok": True, "golden_path": path,
            "bytes": len(text.encode("utf-8")), "chars": len(text),
            "verify_status": "verified"}


# ─── سجل التحكم: حكم نهائي واحد لكل عنصر تحكم ───


def _verdict_key(asset_id, check_name):
    """مفتاح حكم موحَّد «أصل|فحص» (الفحص بحروف صغيرة)."""
    return "%s|%s" % (str(asset_id).strip(),
                      str(check_name).strip().lower())


def _asset_id(asset, files=None):
    """معرّف الأصل: id/slug صريح، وإلا اسم ملف الفيديو."""
    for key in ("id", "slug", "name"):
        value = asset.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    video = (files or {}).get("video") \
        or asset.get("video") or asset.get("file") or ""
    return os.path.basename(str(video).strip()) or "asset"


def record_verdict(asset_id, check_name, state="tested",
                   runs_dir=None, state_path_override=None,
                   evidence=None):
    """سجّل حكمًا نهائيًا واحدًا لعنصر تحكم (أصل × فحص).

    الحكم المسجَّل يغلق السؤال نهائيًا: ``coverage_matrix()``
    تقرؤه فتظهر الخلية بالحالة المسجَّلة، و``verdict_for()``
    يرجعه، و``check()`` / ``verify()`` مع
    ``skip_if_recorded=True`` لا يعيدان الفحص أعمى.
    ``state`` واحدة من ``CELL_STATES``؛ أي حالة أخرى ترفع
    ``ValueError``. ``evidence``: دليل حر (مثل معرّف المنشور
    أو قائمة الفحوصات) يُحفظ مع الحكم.

    ترجع نسخة من القيد المسجَّل ``{"state", "at",
    "evidence"?}``.
    """
    if state not in CELL_STATES:
        raise ValueError("حالة حكم غير صالحة: %s (المسموح: %s)"
                         % (state, "/".join(CELL_STATES)))
    path = state_path_override or state_path(runs_dir)
    saved = _read_guard_state(path)
    entry = {"state": state, "at": now_cairo_iso()}
    if evidence is not None:
        entry["evidence"] = evidence
    saved["verdicts"][_verdict_key(asset_id, check_name)] = entry
    _write_guard_state(saved, path)
    return dict(entry)


def verdict_for(asset_id, check_name, runs_dir=None,
                state_path_override=None):
    """أرجع الحكم النهائي المسجَّل لعنصر تحكم، أو None إن غاب."""
    path = state_path_override or state_path(runs_dir)
    entry = _read_guard_state(path)["verdicts"].get(
        _verdict_key(asset_id, check_name))
    return dict(entry) if isinstance(entry, dict) else None


def is_recorded(asset_id, check_name, runs_dir=None,
                state_path_override=None):
    """هل لعنصر التحكم حكم نجاح مسجَّل (tested/inspected)؟"""
    entry = verdict_for(asset_id, check_name, runs_dir=runs_dir,
                        state_path_override=state_path_override)
    return entry is not None \
        and entry.get("state") in ("tested", "inspected")


# ─── مصفوفة تغطية الفجوات ───


def _normalize_matrix_axis(values):
    """وحّد محور مصفوفة إلى قائمة معرّفات نصية بلا تكرار."""
    items = []
    for value in (values or []):
        if isinstance(value, dict):
            item = value.get("id") or value.get("name")
        else:
            item = value
        if isinstance(item, str) and item.strip():
            item = item.strip()
            if item not in items:
                items.append(item)
    return items


def _normalize_evidence(evidence):
    """وحّد الدليل الصريح إلى {مفتاح حكم: حالة}.

    يقبل شكلين: ``{(أصل، فحص): حالة}`` أو ``{أصل: {فحص:
    حالة}}``. حالة خارج ``CELL_STATES`` ترفع ``ValueError``
    بصوت عالٍ — دليل فاسد لا يُبتلع بصمت.
    """
    flat = {}
    if not evidence:
        return flat
    if not isinstance(evidence, dict):
        raise ValueError("الدليل evidence يجب أن يكون قاموسًا")
    for key, value in evidence.items():
        if isinstance(key, (tuple, list)) and len(key) == 2:
            pairs = [((key[0], key[1]), value)]
        elif isinstance(value, dict):
            pairs = [((key, check), state)
                     for check, state in value.items()]
        else:
            raise ValueError(
                "صيغة دليل غير صالحة للمفتاح %r" % (key,))
        for (asset_id, check_name), state in pairs:
            if state not in CELL_STATES:
                raise ValueError(
                    "حالة خلية غير صالحة: %s (المسموح: %s)"
                    % (state, "/".join(CELL_STATES)))
            flat[_verdict_key(asset_id, check_name)] = state
    return flat


def coverage_matrix(assets, checks, evidence=None, runs_dir=None,
                    state_path_override=None):
    """مصفوفة تغطية (أصل × منصة/فحص) بأربع حالات مميزة.

    كل خلية واحدة من ``CELL_STATES``. تُستمد الحالة
    بالترتيب:
    1. دليل صريح ``evidence`` — وهو الأقوى؛
    2. حكم نهائي مسجَّل في حالة الحارس (``verdicts``) —
       فحص قبل نشر ناجح يسجَّل ``inspected`` وتحقق ناجح
       ``tested``؛
    3. وإلا ``never_reached`` — والخلايا بهذه الحالة وحدها
       هي قائمة الفجوات (مفتاح ``gaps``).

    ملاحظة صريحة: سجل الوقوعات (``schedule_watch``)
    مفاتيحه روتينات لا (أصل × فحص)، فلا يُشتق منه تعيين
    مخترع — الخلايا بلا دليل تبقى ``never_reached`` عمدًا،
    فالفراغ نفسه هو المعلومة.

    ترجع ``{"assets", "checks", "cells": {أصل: {فحص: حالة}},
    "gaps": [{"asset", "check"}], "summary": {حالة: عدد،
    "total": ...}}``.
    """
    asset_list = _normalize_matrix_axis(assets)
    check_list = _normalize_matrix_axis(checks)
    flat_evidence = _normalize_evidence(evidence)
    path = state_path_override or state_path(runs_dir)
    verdicts = _read_guard_state(path)["verdicts"]
    cells = {}
    gaps = []
    summary = {state: 0 for state in CELL_STATES}
    for asset_id in asset_list:
        row = {}
        for check_name in check_list:
            key = _verdict_key(asset_id, check_name)
            if key in flat_evidence:
                state = flat_evidence[key]
            else:
                entry = verdicts.get(key)
                state = entry.get("state") \
                    if isinstance(entry, dict) else None
                if state not in CELL_STATES:
                    state = "never_reached"
            row[check_name] = state
            summary[state] += 1
            if state == "never_reached":
                gaps.append({"asset": asset_id,
                             "check": check_name})
        cells[asset_id] = row
    summary["total"] = sum(summary.values())
    return {"assets": asset_list, "checks": check_list,
            "cells": cells, "gaps": gaps, "summary": summary}


def coverage_gaps(matrix):
    """فجوات مصفوفة: خلايا ``never_reached`` صراحةً.

    ترجع ``[{"asset", "check"}]`` — من مفتاح ``gaps`` إن
    وُجد، وإلا بحسابها من ``cells``.
    """
    if isinstance(matrix, dict) \
            and isinstance(matrix.get("gaps"), list):
        return [dict(gap) for gap in matrix["gaps"]
                if isinstance(gap, dict)]
    gaps = []
    cells = (matrix or {}).get("cells") or {}
    for asset_id, row in cells.items():
        for check_name, state in (row or {}).items():
            if state == "never_reached":
                gaps.append({"asset": asset_id,
                             "check": check_name})
    return gaps


def summarize_coverage(matrix):
    """تلخيص مصفوفة: عدّاد كل حالة + الإجمالي + الفجوات."""
    cells = (matrix or {}).get("cells") or {}
    summary = {state: 0 for state in CELL_STATES}
    for row in cells.values():
        for state in (row or {}).values():
            if state in summary:
                summary[state] += 1
    summary["total"] = sum(summary.values())
    summary["gaps"] = coverage_gaps(matrix)
    return summary


# ─── الفحص قبل النشر ───


def _fail(message):
    raise PublishGuardError(message)


def _check_scope(asset, platform):
    """بوابة النطاق المغلق بالفشل — أول فحص بعد المنصة."""
    page_id = asset.get("page_id")
    if platform == "facebook" and page_id is not None:
        if str(page_id).strip() in EXCLUDED_PAGE_IDS:
            _fail("النشر على صفحة «مركز الألماني» مستبعد — "
                  "هذه الصفحة خارج نطاق النشر (تحدي المليون "
                  "مشاهدة على «قصص وعبر» وحدها)")
    # original صريح غير True (ومنها "false"/0) يرفض؛ الغياب
    # وحده يمرّ كالسابق (تدقيق 2026-12-20).
    if "original" in asset and asset.get("original") is not True:
        _fail("المحتوى ليس أصليًا — النشر مسموح للمحتوى "
              "الأصلي فقط (إعادة نشر محتوى الغير مرفوضة)")
    if asset.get("follow_gate") or asset.get("require_follow"):
        _fail("الكابشن يجعل الجزء التالي مشروطًا بالمتابعة — "
              "بوابات المتابعة مرفوضة قبل النشر")
    if asset.get("keyword_comment_suppression") \
            or asset.get("suppress_comments_by_keyword"):
        _fail("قمع التعليق بكلمة مفتاحية مرفوض — لا يُنشر "
              "أصل يقمع تعليقات المشاهدين")


def _check_asset_files(asset):
    """الأصل موجود؟ ملف + كابشن + صورة."""
    video = (asset.get("video") or asset.get("file") or "")
    video = str(video).strip() if isinstance(video, str) else ""
    if not video:
        _fail("ملف الفيديو مفقود — مرّر مسار video موجودًا")
    if not os.path.isfile(video):
        _fail("ملف الفيديو غير موجود: %s" % video)
    caption = asset.get("caption")
    if caption is None:
        caption = asset.get("text")
    caption = str(caption) if isinstance(caption, str) else ""
    if not caption.strip():
        _fail("الكابشن مفقود — لا نشر بلا كابشن")
    image = (asset.get("image") or asset.get("thumbnail") or "")
    image = str(image).strip() if isinstance(image, str) else ""
    if not image:
        _fail("الصورة التوضيحية مفقودة — كل أصل يحتاج "
              "صورة (غلاف/مصغّرة) قبل النشر")
    if not os.path.isfile(image):
        _fail("الصورة التوضيحية غير موجودة: %s" % image)
    return {"video": video, "caption": caption, "image": image}


def _check_caption_compliance(caption):
    """فحص امتثال الكابشن (استدعاء قراءة فقط)."""
    result = caption_check_lib.check_caption(caption)
    if result.get("ok"):
        return
    issues = result.get("issues") or []
    first = issues[0] if issues else {}
    reason = first.get("reason") or "مخالفة امتثال"
    fix = first.get("fix") or ""
    message = "الكابشن مخالف: %s" % reason
    if fix:
        message += " — %s" % fix
    _fail(message)


def _check_platform_limits(asset, platform, caption):
    """حدود المنصة من ثوابت publish.py (قراءة فقط)."""
    if platform == "facebook":
        if len(caption) > publish_lib.FB_CAPTION_LIMIT:
            _fail("الكابشن أطول من حد فيسبوك (%d حرفًا): %d حرفًا"
                  % (publish_lib.FB_CAPTION_LIMIT, len(caption)))
        return
    if platform == "youtube":
        title = str(asset.get("title") or "").strip()
        if not title:
            _fail("عنوان يوتيوب مفقود — لا نشر بلا عنوان")
        if len(title) > publish_lib.YT_TITLE_LIMIT:
            _fail("عنوان يوتيوب أطول من %d حرفًا: %d حرفًا"
                  % (publish_lib.YT_TITLE_LIMIT, len(title)))
        description = asset.get("description")
        description = str(description) if description is not None \
            else caption
        if len(description) > publish_lib.YT_DESC_LIMIT:
            _fail("وصف يوتيوب أطول من %d حرفًا: %d حرفًا"
                  % (publish_lib.YT_DESC_LIMIT, len(description)))
        tags = [t for t in (asset.get("tags") or [])
                if isinstance(t, str) and t.strip()]
        if len(",".join(tags)) > publish_lib.YT_TAGS_LIMIT:
            _fail("وسوم يوتيوب أطول من %d حرفًا"
                  % publish_lib.YT_TAGS_LIMIT)
        return
    # TikTok وإنستغرام: لا ثوابت حدود لهما في publish.py —
    # لا حدّ يُفرض هنا (يُسجَّل في تقرير العامل).


def _run_preflights(asset, platform, files, runner, preflights):
    """فحوصات ما قبل النشر القائمة — واجهاتها العامة فقط.

    preflights: تجاوزات اختيارية {facebook_token,
    token_freshness, youtube, youtube_run} — افتراضيًا
    الدوال العامة الحقيقية؛ والتجاوز للمحاكاة في الاختبارات.
    """
    hooks = dict(preflights or {})
    try:
        if platform == "facebook":
            fn = hooks.get("facebook_token") \
                or social_publish_lib.facebook_token_preflight
            fn(facebook_bin=asset.get("facebook_bin"),
               runner=runner)
            return ["facebook_token_preflight"]
        if platform == "youtube":
            fn = hooks.get("youtube") \
                or publish_lib.youtube_preflight
            token = asset.get("token") or asset.get("youtube_token")
            title = str(asset.get("title") or "").strip()
            description = asset.get("description")
            description = str(description) \
                if description is not None else files["caption"]
            tags = [t for t in (asset.get("tags") or [])
                    if isinstance(t, str) and t.strip()]
            video_size = os.path.getsize(files["video"])
            fn(token, title, description, tags, video_size,
               runner=runner)
            passed = ["youtube_preflight"]
            # فحص الرفع نفسه (youtube_upload.run_preflight) —
            # هو الفحص الذي ينفذه youtube_preflight داخل
            # العملية الفرعية؛ ويُستدعى مباشرةً فقط عند
            # حقنه (اختبارًا) لتفادي جلسة شبكة ثانية.
            run_fn = hooks.get("youtube_run")
            if run_fn is not None:
                run_fn(token, title, description, tags,
                       video_size)
                passed.append("run_preflight")
            return passed
        if platform in ("tiktok", "instagram"):
            fn = hooks.get("token_freshness") \
                or social_publish_lib.check_token_freshness
            result = fn(platform,
                        studio_dir=asset.get("studio_dir"))
            if result.get("stale") is None:
                _fail("لا يوجد توكن محفوظ لـ %s — اربط الحساب "
                      "قبل النشر"
                      % social_publish_lib.PLATFORM_NAMES[platform])
            if result.get("stale"):
                _fail(result.get("message")
                      or "توكن %s قديم — جدّده قبل النشر"
                      % social_publish_lib.PLATFORM_NAMES[platform])
            return ["check_token_freshness"]
    except PublishGuardError:
        raise
    except Exception as e:  # noqa: BLE001 — رسائل الفحص
        # نفسها عربية جاهزة؛ تُمرَّر كما هي.
        _fail(str(e) or "فشل فحص ما قبل النشر بلا تفاصيل")
    return []


def check(asset, runner=None, preflights=None, runs_dir=None,
          state_path_override=None, canary=True, canary_fn=None,
          skip_if_recorded=False):
    """افحص أصلًا قبل النشر؛ ارفض بسرعة عند أول نقص.

    asset: قاموس {platform, page_id, video, caption, image,
    title, description, tags, token, original, follow_gate,
    keyword_comment_suppression, ...}. runner: دالة قابلة
    للحقن runner(argv, timeout) — نمط social_publish.
    preflights: تجاوزات واجهات الفحص العامة (للمحاكاة).

    بوابة الكناري (``canary=True`` افتراضيًا): تُشغَّل
    ``canary_check()`` (أو ``canary_fn`` المحقونة) **قبل**
    تقييم أي أصل؛ فإن فشلت رُفعت ``PublishGuardError`` بحكم
    أن الدفعة كلها «غير صالحة» — بلا فحص أصول وبلا استدعاء
    أي ``preflight``. مرّر ``canary=False`` لتخطي البوابة
    صراحةً فقط حيث يُقصد ذلك.

    تسجيل الحكم: عند النجاح، وإن أُعطي ``runs_dir`` أو
    ``state_path_override``، يُسجَّل حكم نهائي ``inspected``
    لعنصر التحكم (الأصل × المنصة) في حالة الحارس. ومع
    ``skip_if_recorded=True`` وحكم نجاح مسجَّل، يرجع
    ``{"ok": True, "checks": ["recorded_verdict"]}`` بلا
    إعادة فحص أعمى — التخطي اختيار صريح من المتصل، لأن
    الأصل قد يتغير؛ افتراضيًا يعيد ``check()`` التقييم
    دائمًا.

    يرجع {"ok": True, "platform", "checks": [...]} عند
    النجاح؛ ويرفع PublishGuardError برسالة عربية عند أول
    فشل — بلا أي محاولة نشر.
    """
    # بوابة الكناري أولًا: فشلها يُبطل الدفعة كلها قبل تقييم
    # أي أصل منفردًا.
    if canary:
        probe = canary_fn or canary_check
        result = probe()
        ok = result.get("ok") is True \
            if isinstance(result, dict) else result is True
        if not ok:
            reason = result.get("reason") \
                if isinstance(result, dict) else ""
            _fail("بوابة الكناري فشلت — الدفعة كلها غير صالحة "
                  "ولا تُقيَّم نتائجها واحدة واحدة"
                  + (" — %s" % reason if reason else ""))
    if not isinstance(asset, dict):
        _fail("الأصل غير صالح — مرّر قاموس asset")
    platform = str(asset.get("platform") or "").strip().lower()
    if platform not in PLATFORMS:
        _fail("منصة غير معروفة: %s (المسموح: %s)"
              % (asset.get("platform") or "بلا منصة",
                 "/".join(PLATFORMS)))
    # النطاق يُفحص دائمًا قبل أي تخطٍّ بحكم مسجل (تدقيق
    # 2026-12-20: التخطي كان يتجاوز صفحة مستبعدة).
    _check_scope(asset, platform)
    state_given = runs_dir is not None \
        or state_path_override is not None
    if skip_if_recorded and state_given:
        entry = verdict_for(_asset_id(asset), platform,
                            runs_dir=runs_dir,
                            state_path_override=state_path_override)
        if entry is not None \
                and entry.get("state") in ("tested", "inspected"):
            return {"ok": True, "platform": platform,
                    "checks": ["recorded_verdict"],
                    "recorded": entry}
    files = _check_asset_files(asset)
    _check_caption_compliance(files["caption"])
    _check_platform_limits(asset, platform, files["caption"])
    passed = _run_preflights(asset, platform, files, runner,
                             preflights)
    result = {"ok": True, "platform": platform,
              "checks": ["scope", "asset", "caption", "limits"]
                        + list(passed)}
    if state_given:
        record_verdict(_asset_id(asset, files), platform,
                       "inspected", runs_dir=runs_dir,
                       state_path_override=state_path_override,
                       evidence={"checks": result["checks"]})
    return result


# ─── التحقق بعد النشر ───

def _default_runner(argv, timeout):
    return subprocess.run(argv, capture_output=True, text=True, errors="replace",
                          timeout=timeout)


def _extract_text(record, keys):
    """استخرج نصًا من سجل قراءة (حقول متعددة محتملة)."""
    if isinstance(record, str):
        return record
    if isinstance(record, list):
        # غلاف قوائم (مثل {"posts": [...]} في facebook-cli):
        # فتّش عناصر القائمة واحدًا واحدًا.
        for item in record:
            found = _extract_text(item, keys)
            if found:
                return found
        return None
    if not isinstance(record, dict):
        return None
    for key in keys:
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value
    # ابحث بعمق مستوى واحد (مثل {"data": {...}} أو
    # {"post": {...}} أو {"posts": [...]}).
    for value in record.values():
        if isinstance(value, (dict, list)):
            found = _extract_text(value, keys)
            if found:
                return found
    return None


def _read_facebook_post(post_id, runner=None):
    """إعادة قراءة منشور فيسبوك عبر facebook-cli (قراءة فقط)."""
    fb = publish_lib.find_facebook_bin()
    if not fb:
        raise PublishGuardError(
            "facebook-cli غير متاح في PATH — لا يمكن إعادة "
            "قراءة المنشور")
    run = runner or _default_runner
    proc = run([fb, "post", "read", "--post-id", str(post_id)], 60)
    out = (getattr(proc, "stdout", "") or "").strip()
    err = (getattr(proc, "stderr", "") or "").strip()
    if getattr(proc, "returncode", 1) != 0:
        raise PublishGuardError(
            "تعذّرت إعادة قراءة منشور فيسبوك %s: %s"
            % (post_id, (err or out or "بلا تفاصيل")[:300]))
    if not out:
        raise PublishGuardError(
            "إعادة قراءة منشور فيسبوك %s رجعت بلا مخرجات"
            % post_id)
    try:
        record = json.loads(out)
    except ValueError:
        # مخرجات نصية: النص نفسه هو المنشور.
        return {"text": out}
    if not isinstance(record, dict):
        return {"text": str(record)}
    return record


def _read_youtube_video(video_id, runner=None):
    """إعادة قراءة فيديو يوتيوب عبر youtube-mcp-server.

    يستدعي أداة القراءة youtube_get_video (قراءة فقط) عبر
    عميل MCP المحلي؛ ويمرّر معرّف الفيديو في ملف وسائط
    مؤقت يُحذف بعد القراءة.
    """
    client = YOUTUBE_MCP_CLIENT
    # فحص وجود العميل للـrunner الافتراضي فقط: الـrunner
    # المحقون (اختبار) هو الوصلة نفسها، ومسار العميل ما زال
    # يُمرَّر كـ argv[0] فيتحقق منه الاختبار.
    if runner is None and not os.path.isfile(client):
        raise PublishGuardError(
            "عميل قراءة يوتيوب غير موجود: %s" % client)
    run = runner or _default_runner
    fd, args_path = tempfile.mkstemp(prefix="yt-read-",
                                     suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"video_id": str(video_id)}, fh,
                      ensure_ascii=False, allow_nan=False)
        proc = run([client, "call-tool",
                    "--name", "youtube_get_video",
                    "--arguments-file", args_path], 120)
    finally:
        try:
            os.unlink(args_path)
        except OSError:
            pass
    out = (getattr(proc, "stdout", "") or "").strip()
    err = (getattr(proc, "stderr", "") or "").strip()
    if getattr(proc, "returncode", 1) != 0:
        raise PublishGuardError(
            "تعذّرت إعادة قراءة فيديو يوتيوب %s: %s"
            % (video_id, (err or out or "بلا تفاصيل")[:300]))
    if not out:
        raise PublishGuardError(
            "إعادة قراءة فيديو يوتيوب %s رجعت بلا مخرجات"
            % video_id)
    try:
        record = json.loads(out)
    except ValueError:
        raise PublishGuardError(
            "إعادة قراءة فيديو يوتيوب %s ليست JSON صالحًا"
            % video_id)
    if not isinstance(record, dict):
        raise PublishGuardError(
            "إعادة قراءة فيديو يوتيوب %s بصيغة غير متوقعة"
            % video_id)
    # فكّ غلاف MCP: {"content": [{"type": "text",
    # "text": "{...JSON داخلي...}"}]} — وإلا يرجع السجل كما هو.
    content = record.get("content")
    if isinstance(content, list):
        for item in content:
            text = item.get("text") \
                if isinstance(item, dict) else None
            if isinstance(text, str) and text.strip():
                try:
                    inner = json.loads(text)
                except ValueError:
                    continue
                if isinstance(inner, dict):
                    return inner
    return record


def _compare_exact(field, expected_value, found_value, diffs):
    """طابق حقلًا بدقة (بعد تقليم الفراغات)."""
    expected = (expected_value or "").strip() \
        if isinstance(expected_value, str) else expected_value
    found = (found_value or "").strip() \
        if isinstance(found_value, str) else found_value
    if expected is None or expected == "":
        return True
    if found is None:
        diffs.append({"field": field, "expected": expected,
                      "found": None,
                      "detail": "الحقل غائب في المنشور المقروء"})
        return False
    if found != expected:
        diffs.append({"field": field,
                      "expected": str(expected)[:200],
                      "found": str(found)[:200],
                      "detail": "النص المقروء لا يطابق المتوقع "
                                "حرفيًا"})
        return False
    return True


def verify(platform, post_id, expected, reported=None,
           facebook_reader=None, youtube_reader=None,
           runner=None, runs_dir=None, state_path_override=None,
           skip_if_recorded=False):
    """تحقق بعد النشر بمستويين.

    platform: المنصة؛ post_id: معرّف المنشور المنشور؛
    expected: المتوقع {caption/text, title, description}؛
    reported: نتيجة النشر كما أبلغ بها الناشر (المستوى 1 —
    أو expected["reported"])؛ facebook_reader/youtube_reader:
    قارئان قابلان للحقن reader(post_id) -> سجل.

    تسجيل الحكم: عند ``"verified"``، وإن أُعطي ``runs_dir``
    أو ``state_path_override``، يُسجَّل حكم نهائي ``tested``
    لعنصر التحكم (المنشور × ``verify:<المنصة>``). ومع
    ``skip_if_recorded=True`` وحكم ``tested`` مسجَّل، يرجع
    ``"verified"`` من سجل التحكم (``level2.tool`` هو
    ``"control-ledger"``) بلا إعادة قراءة — الحكم المسجَّل
    يغلق السؤال.

    ترجع {"status": "verified"|"mismatch"|"not_verifiable",
    "platform", "post_id", "level1", "level2", "evidence"}.
    لا "verified" إلا بدليل المستوى 2 مربوط.
    """
    platform = str(platform or "").strip().lower()
    post_id = str(post_id or "").strip()
    if not post_id:
        return {"status": "not_verifiable", "platform": platform,
                "post_id": post_id, "level1": None, "level2": None,
                "reason": "معرّف المنشور مفقود — لا يمكن "
                          "التحقق بلا معرّف"}
    expected = dict(expected or {})
    if reported is None:
        reported = expected.get("reported")
    level1 = {"reported": reported,
              "state": (reported or {}).get("state")
              if isinstance(reported, dict) else None}
    if isinstance(reported, dict):
        state = reported.get("state")
        if state is not None and state not in ("published",
                                               "scheduled"):
            return {"status": "mismatch", "platform": platform,
                    "post_id": post_id, "level1": level1,
                    "level2": None,
                    "reason": "الناشر أبلغ أن النشر لم ينجح "
                              "(state=%s) — لا تحقق" % state}
    # حكم نهائي مسجَّل يغلق السؤال: لا إعادة قراءة أعمى.
    # (بعد فحص reported أعلاه، فبلاغ فشل جديد يغلبه.)
    if skip_if_recorded and (runs_dir is not None
                             or state_path_override is not None):
        entry = verdict_for(post_id, "verify:%s" % platform,
                            runs_dir=runs_dir,
                            state_path_override=state_path_override)
        if entry is not None and entry.get("state") == "tested":
            return {"status": "verified", "platform": platform,
                    "post_id": post_id, "level1": level1,
                    "level2": {"tool": "control-ledger",
                               "recorded": True, "matched": True,
                               "diffs": []},
                    "evidence": {"level2_tool": "control-ledger",
                                 "post_id": post_id,
                                 "matched": True},
                    "recorded": True}
    if platform not in READABLE_PLATFORMS:
        return {"status": "not_verifiable", "platform": platform,
                "post_id": post_id, "level1": level1,
                "level2": None,
                "reason": "لا يوجد مسار قراءة متحقق لمنصة %s — "
                          "النتيجة غير قابلة للتحقق، وليست "
                          "مؤكدة أبدًا بلا دليل"
                          % (platform or "غير معروفة")}
    comparable = [expected.get(k) for k in
                  ("caption", "text", "title", "description")]
    if not any(isinstance(v, str) and v.strip()
               for v in comparable):
        return {"status": "not_verifiable", "platform": platform,
                "post_id": post_id, "level1": level1,
                "level2": None,
                "reason": "لا توقع قابل للمقارنة — لا verified "
                          "بلا دليل (تدقيق 2026-12-20)"}
    try:
        if platform == "facebook":
            reader = facebook_reader or _read_facebook_post
            record = reader(post_id) if facebook_reader \
                else reader(post_id, runner=runner)
            tool = "facebook-cli post read"
            caption = _extract_text(
                record, ("text", "message", "caption",
                         "post_caption", "description", "story"))
            title = _extract_text(record, ("title",))
            diffs = []
            ok = True
            ok = _compare_exact(
                "caption",
                expected.get("caption") or expected.get("text"),
                caption, diffs) and ok
            if expected.get("title"):
                ok = _compare_exact("title", expected.get("title"),
                                    title, diffs) and ok
            level2 = {"tool": tool, "record": record,
                      "matched": ok, "diffs": diffs}
        else:
            reader = youtube_reader or _read_youtube_video
            record = reader(post_id) if youtube_reader \
                else reader(post_id, runner=runner)
            tool = "youtube_get_video"
            title = _extract_text(record, ("title",))
            description = _extract_text(
                record, ("description", "caption", "text"))
            diffs = []
            ok = True
            ok = _compare_exact("title", expected.get("title"),
                                title, diffs) and ok
            ok = _compare_exact(
                "description",
                expected.get("description")
                or expected.get("caption"),
                description, diffs) and ok
            level2 = {"tool": tool, "record": record,
                      "matched": ok, "diffs": diffs}
        # معرّف السجل المقروء إن وُجد يجب أن يطابق post_id.
        if isinstance(record, dict):
            found_id = None
            for id_key in ("id", "post_id", "video_id"):
                if record.get(id_key) is not None:
                    found_id = str(record[id_key]).strip()
                    break
            if found_id and found_id != post_id:
                level2["diffs"].append({
                    "field": "id", "expected": post_id,
                    "found": found_id,
                    "detail": "معرّف السجل المقروء لا يطابق "
                              "المنشور المطلوب التحقق منه"})
                level2["matched"] = False
    except PublishGuardError as e:
        return {"status": "not_verifiable", "platform": platform,
                "post_id": post_id, "level1": level1,
                "level2": None, "reason": str(e)}
    except Exception as e:  # noqa: BLE001 — فشل القراءة
        # ليس عدم تطابق: بلا قراءة لا دليل، فلا ادعاء.
        return {"status": "not_verifiable", "platform": platform,
                "post_id": post_id, "level1": level1,
                "level2": None,
                "reason": "تعذّرت إعادة قراءة المنشور: %s" % e}
    if not level2["matched"]:
        return {"status": "mismatch", "platform": platform,
                "post_id": post_id, "level1": level1,
                "level2": level2,
                "reason": "المنشور المقروء لا يطابق المتوقع "
                          "بدقة (%d اختلاف)"
                          % len(level2["diffs"])}
    # تحقق ناجح: سجّله حكمًا نهائيًا tested إن أُعطي موضع حالة.
    if runs_dir is not None or state_path_override is not None:
        record_verdict(post_id, "verify:%s" % platform, "tested",
                       runs_dir=runs_dir,
                       state_path_override=state_path_override,
                       evidence={"level2_tool": level2["tool"],
                                 "post_id": post_id})
    return {"status": "verified", "platform": platform,
            "post_id": post_id, "level1": level1,
            "level2": level2,
            "evidence": {"level2_tool": level2["tool"],
                         "post_id": post_id,
                         "matched": True}}


# ─── ناظر المواعيد ───


def _normalize_slots(slots):
    """وحّد المواعيد إلى قائمة {time, routine, label}."""
    normalized = []
    for slot in (slots if slots is not None else DEFAULT_SLOTS):
        if isinstance(slot, str):
            normalized.append({"time": slot.strip(),
                               "routine": None,
                               "label": slot.strip()})
        elif isinstance(slot, dict):
            normalized.append(
                {"time": str(slot.get("time") or "").strip(),
                 "routine": slot.get("routine"),
                 "label": str(slot.get("label")
                              or slot.get("routine")
                              or slot.get("time") or "")})
    return [s for s in normalized if s["time"]]


def _slot_due(slot_time, now):
    """موعد الخانة اليوم بتوقيت القاهرة (أو None لصيغة خاطئة)."""
    try:
        hour, minute = (int(part) for part in
                        slot_time.split(":", 1))
        return now.replace(hour=hour, minute=minute, second=0,
                           microsecond=0)
    except (ValueError, TypeError):
        return None


def _latest_relevant_entry(runs_dir, routine, due):
    """آخر سطر سجل للروتين بطابع ≥ الموعد؛ None إن غاب."""
    entries = schedule_watch_lib.read_ledger(
        runs_dir, routine=routine)
    relevant = []
    for entry in entries:
        when = _parse_ts(entry.get("ts"))
        if when is not None and when >= due:
            relevant.append(entry)
    return relevant[-1] if relevant else None


def watch(slots=None, runs_dir=None, now=None, notify_fn=None,
          state_path_override=None):
    """راقب مواعيد النشر ونبّه مرة واحدة على الفشل الجديد.

    slots: قائمة {time "HH:MM", routine, label} أو نصوص
    "HH:MM" — الافتراضي DEFAULT_SLOTS. runs_dir: مجلد runs
    (سجل الوقوعات + ملف حالة الحارس). now: وقت الفحص
    (datetime/نص ISO/بلا قيمة = الآن). notify_fn: تجاوز
    قابل للحقن notify_fn(key, message, channel, runs_dir)
    — افتراضيًا notify.notify_durable (صندوق صادر، قناة السجل).

    ترجع {"checked_at", "slots": [{slot, status, ...}],
    "notified": [مفاتيح أُشعر بها الآن]}. لا يستدعي أي
    دالة نشر إطلاقًا — قراءة سجل + تنبيه فقط.
    """
    base = os.path.abspath(os.path.expanduser(
        runs_dir or default_runs_dir()))
    moment = _coerce_now(now)
    state_file = state_path_override or state_path(base)
    state = _read_guard_state(state_file)
    state_changed = False
    results = []
    notified = []
    # الافتراضي منذ جولة التكييف الشامل: إشعار دائم عبر صندوق
    # الصادر (إعادة تصاعدية) لا notify_once وحده — تنبيه موعد
    # فائت لا يجب أن يضيع إن فشل تسليمه الأول.
    send = notify_fn or (lambda key, message, channel, runs_dir:
                         notify_lib.notify_durable(
                             key, message, channel=channel,
                             runs_dir=runs_dir,
                             event="publish_guard")["accepted"])
    for slot in _normalize_slots(slots):
        due = _slot_due(slot["time"], moment)
        entry = {"slot": slot["time"],
                 "routine": slot["routine"],
                 "label": slot["label"]}
        if due is None:
            entry["status"] = "invalid_slot"
            entry["reason"] = "صيغة موعد غير صالحة: %s" \
                % slot["time"]
            results.append(entry)
            continue
        entry["due"] = due.isoformat(timespec="seconds")
        if moment < due:
            entry["status"] = "not_due"
            results.append(entry)
            continue
        latest = _latest_relevant_entry(base, slot["routine"], due)
        if latest is None:
            # بلا سطر سجل بعد الموعد: لا دليل على وقوع —
            # «غير معروف» لا فشل ولا تنبيه (بلا اختراع).
            entry["status"] = "unknown"
            entry["reason"] = "لا سجل وقوع بعد الموعد — "
            entry["reason"] += "لا يمكن الجزم بالفشل"
            results.append(entry)
            continue
        entry["ledger_state"] = latest.get("state")
        entry["ledger_ts"] = latest.get("ts")
        if latest.get("state") == "ran":
            key = "%s:%s" % (slot["routine"] or slot["label"],
                             due.date().isoformat())
            if state["last_ok"].get(key) != latest.get("ts"):
                state["last_ok"][key] = latest.get("ts")
                state_changed = True
            entry["status"] = "ok"
            results.append(entry)
            continue
        if latest.get("state") in ("failed", "missed"):
            due_key = "%s:%s" % (
                slot["routine"] or slot["label"],
                due.strftime("%Y-%m-%d %H:%M"))
            notify_key = "publish-guard:%s" % due_key
            entry["notify_key"] = notify_key
            if notify_key in state["notified"]:
                entry["status"] = "already_notified"
                results.append(entry)
                continue
            message = ("موعد النشر %s (%s) فائت/فاشل — آخر "
                       "وقوع في السجل: %s (%s). لم تُعَد جدولة "
                       "النشر تلقائيًا — راجع يدويًا قبل إعادة "
                       "النشر."
                       % (slot["label"], entry["due"],
                          latest.get("state"),
                          latest.get("reason") or "بلا سبب"))
            sent = send(notify_key, message, "log", base)
            if sent is not False:
                state["notified"][notify_key] = now_cairo_iso()
                state_changed = True
                notified.append(notify_key)
                entry["status"] = "notified"
            else:
                entry["status"] = "already_notified"
            results.append(entry)
            continue
        # skipped / queued / running: ليست فشلًا — بلا تنبيه.
        entry["status"] = "pending"
        results.append(entry)
    if state_changed:
        _write_guard_state(state, state_file)
    return {"checked_at": moment.isoformat(timespec="seconds"),
            "slots": results, "notified": notified}


# ─── بوابات اعتماد غير ملزِمة + بوابة بداية الروايات ───
# (أنماط shorts §6.6 وstory-video §6.1 — جولة أنماط المشاريع
# v0.1.68)
#
# القاعدة الصلبة: الافتراضي لا يوقف أي كرون يومي أبدًا.
# - اعتماد السكربت/برومبتات الصور: تغيير برومبت أو صوت بعد
#   الاعتماد يستلزم اعتمادًا جديدًا **مسجَّلًا كتحذير لا
#   كإيقاف** — لا استثناء يُرفع ولا بوابة تُغلق.
# - مراجعة المسودة: قرار صريح approve | fix | reject يُسجَّل؛
#   والمنع (blocking) خلف علامة صريحة `enforce_blocking=True`
#   فقط — افتراضيًا حتى الرفض تحذير مسجَّل لا يوقف شيئًا.
# - بوابة بداية الروايات: خط الروايات (غير اليومي) فقط —
#   الخط اليومي بلا بوابة إطلاقًا (start_gate_applies).
#
# سؤال الحوكمة الموقوف بانتظار قرار المستخدم:
# «الملزِمة أم المراجعة اللاحقة» — هل تُضاف بوابة اعتماد
# السكربت قبل توليد الصور كبوابة ملزِمة توقف الكرون بانتظاره،
# أم تبقى مراجعة لاحقة؟ (shorts §6.6 + story-video §6.1).

import hashlib as _hashlib

PENDING_GOVERNANCE_QUESTION = (
    "الملزِمة أم المراجعة اللاحقة: هل تُضاف بوابة «اعتماد "
    "السكربت قبل توليد الصور» كبوابة ملزِمة توقف الكرون "
    "بانتظار الاعتماد، أم تبقى مراجعة لاحقة؟ — موقوف بانتظار "
    "قرار المستخدم (shorts §6.6 + story-video §6.1).")

DRAFT_DECISIONS = ("approve", "fix", "reject")

NOVEL_GATE_STAGES = ("beats", "script", "stills")

NOVEL_GATE_DECISIONS = ("approve", "you_pick", "fix", "reject")

# «you pick» تعني أن الوكيل يختار ويواصل — تُسجَّل كموافقة
# من الوكيل لا من الإنسان.
_YOU_PICK_STATUS = "approved_by_agent"


def pending_governance_questions():
    """أسئلة الحوكمة الموقوفة بانتظار قرار المستخدم."""
    return [{"question": PENDING_GOVERNANCE_QUESTION,
             "status": "pending_user_decision",
             "scope": "script-approval-gate"}]


def _approval_hash(prompts, voice):
    """بصمة اعتماد: برومبتات الصور + الصوت (ترتيب ثابت)."""
    payload = json.dumps({"prompts": prompts or [],
                           "voice": voice or ""},
                          ensure_ascii=False, sort_keys=True, allow_nan=False)
    return _hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _gate_state_path(runs_dir, state_path_override):
    return state_path_override or state_path(runs_dir)


def _load_gate_state(runs_dir=None, state_path_override=None):
    return _read_guard_state(
        _gate_state_path(runs_dir, state_path_override))


def _save_gate_state(state, runs_dir=None,
                     state_path_override=None):
    _write_guard_state(
        state, _gate_state_path(runs_dir, state_path_override))


def approve_script(script_id, prompts, voice=None, approver="human",
                   runs_dir=None, state_path_override=None):
    """سجّل اعتماد سكربت وبرومبتات صوره (وصوته).

    prompts: قائمة برومبتات الصور المعتمدة؛ voice: اسم/معرّف
    الصوت المعتمد. ترجع القيد المسجَّل {script_id, status,
    hash, prompts_count, voice, approver, at}.
    """
    if not isinstance(script_id, str) or not script_id.strip():
        raise ValueError("معرّف السكربت فارغ — الاعتماد يحتاج معرّفًا")
    if not isinstance(prompts, (list, tuple)) or not prompts:
        raise ValueError("برومبتات الصور فارغة — الاعتماد يحتاج "
                         "برومبتًا واحدًا على الأقل")
    state = _load_gate_state(runs_dir, state_path_override)
    entry = {"status": "approved",
             "hash": _approval_hash(list(prompts), voice),
             "prompts_count": len(prompts),
             "voice": voice or "",
             "approver": approver or "human",
             "at": now_cairo_iso()}
    state["approvals"][script_id.strip()] = entry
    _save_gate_state(state, runs_dir, state_path_override)
    return {"script_id": script_id.strip(), **dict(entry)}


def script_approval_status(script_id, prompts, voice=None,
                           runs_dir=None, state_path_override=None):
    """حالة اعتماد سكربت — تحذير فقط، لا إيقاف أبدًا.

    ترجع {"script_id", "status": approved|stale|not_approved,
    "warning": نص|None, "blocking": False}: تغيير برومبت أو
    صوت بعد الاعتماد ← "stale" مع تحذير «يلزم اعتماد جديد»
    — ولا ترفع استثناءً ولا توقف أي كرون.
    """
    key = str(script_id or "").strip()
    state = _load_gate_state(runs_dir, state_path_override)
    entry = state["approvals"].get(key)
    if entry is None:
        return {"script_id": key, "status": "not_approved",
                "warning": "السكربت %s بلا اعتماد مسجَّل — راجعه "
                           "قبل توليد الصور (تحذير فقط — لا يوقف "
                           "أي كرون)" % (key or "بلا معرّف"),
                "blocking": False}
    current = _approval_hash(list(prompts or []), voice)
    if entry.get("hash") == current:
        return {"script_id": key, "status": "approved",
                "warning": None, "blocking": False,
                "approved_at": entry.get("at")}
    return {"script_id": key, "status": "stale",
            "warning": "تغيّر برومبت أو صوت بعد اعتماد السكربت %s "
                       "— يلزم اعتماد جديد (تحذير مسجَّل فقط — "
                       "لا يوقف أي كرون)" % key,
            "blocking": False,
            "approved_at": entry.get("at")}


def check_script_approval(script_id, prompts, voice=None,
                          runs_dir=None, state_path_override=None):
    """فحص اعتماد السكربت (اسم بديل) — تحذير فقط، لا إيقاف."""
    return script_approval_status(script_id, prompts, voice=voice,
                                  runs_dir=runs_dir,
                                  state_path_override=state_path_override)


def review_draft(draft_id, decision, note="", runs_dir=None,
                 state_path_override=None, enforce_blocking=False):
    """راجع مسودة بقرار صريح — يُسجَّل، ولا يوقف افتراضيًا.

    decision: approve | fix | reject (غيرها ValueError).
    ترجع {"draft_id", "decision", "status", "note",
    "blocking", "warning", "at"} حيث status واحدة من
    approved/needs_fix/rejected. المنع (blocking=True) خلف
    علامة صريحة `enforce_blocking=True` مع reject فقط —
    وبدونها حتى الرفض تحذير مسجَّل لا يوقف أي كرون يومي.
    """
    if decision not in DRAFT_DECISIONS:
        raise ValueError("قرار مراجعة غير صالح: %s (المسموح: %s)"
                         % (decision, "/".join(DRAFT_DECISIONS)))
    if not isinstance(draft_id, str) or not draft_id.strip():
        raise ValueError("معرّف المسودة فارغ — المراجعة تحتاج معرّفًا")
    status = {"approve": "approved", "fix": "needs_fix",
              "reject": "rejected"}[decision]
    blocking = bool(enforce_blocking and decision == "reject")
    if decision == "reject" and not enforce_blocking:
        warning = ("المسودة مرفوضة لكن المنع غير مفعّل — القرار "
                   "مسجَّل كتحذير فقط ولا يوقف أي كرون")
    elif decision == "reject":
        warning = ("المسودة مرفوضة والمنع مفعّل بعلامة صريحة — "
                   "لا تُنشر هذه المسودة")
    elif decision == "fix":
        warning = "المسودة تحتاج إصلاحًا قبل النشر — تحذير مسجَّل"
    else:
        warning = None
    state = _load_gate_state(runs_dir, state_path_override)
    entry = {"decision": decision, "status": status,
             "note": note or "", "blocking": blocking,
             "enforce_blocking": bool(enforce_blocking),
             "warning": warning, "at": now_cairo_iso()}
    state["drafts"][draft_id.strip()] = entry
    _save_gate_state(state, runs_dir, state_path_override)
    return {"draft_id": draft_id.strip(), **dict(entry)}


def draft_review_for(draft_id, runs_dir=None,
                     state_path_override=None):
    """أرجع مراجعة مسودة مسجَّلة، أو None إن غابت."""
    state = _load_gate_state(runs_dir, state_path_override)
    entry = state["drafts"].get(str(draft_id or "").strip())
    return dict(entry) if isinstance(entry, dict) else None


# ─── بوابة بداية الروايات (خط الروايات فقط) ───

def start_gate_applies(line):
    """هل تنطبق بوابة البداية على هذا الخط؟

    الروايات ("novel") فقط — نعم. الخط اليومي ("daily") —
    لا، أبدًا (موقوف بقرار الجولة بانتظار قرار المستخدم).
    أي خط آخر — لا.
    """
    return str(line or "").strip().lower() in ("novel", "novels",
                                               "روايات", "رواية")


def present_novel_gate(novel_id, beats, script, stills,
                       runs_dir=None, state_path_override=None):
    """اعرض بوابة بداية رواية للمراجعة قبل بناء الفيديو الكامل.

    beats: ورقة الإيقاعات (قائمة)؛ script: السكربت الكامل
    (نص)؛ stills: 6 مسارات لقطات مفتاحية موجودة بالضبط.
    تُسجَّل كل مرحلة (beats/script/stills) بحالة "presented"
    والبوابة "awaiting_review". ترجع نسخة من البوابة.
    """
    if not isinstance(novel_id, str) or not novel_id.strip():
        raise ValueError("معرّف الرواية فارغ — بوابة البداية تحتاج معرّفًا")
    if not isinstance(beats, (list, tuple)) or not beats:
        raise ValueError("ورقة الإيقاعات فارغة — بوابة البداية تحتاج إيقاعات")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("السكربت فارغ — بوابة البداية تحتاج سكربتًا كاملًا")
    if not isinstance(stills, (list, tuple)) or len(stills) != 6:
        raise ValueError("بوابة البداية تحتاج 6 لقطات ثابتة بالضبط — "
                         "وصل %d" % len(stills or []))
    for path in stills:
        if not isinstance(path, str) or not os.path.isfile(path):
            raise ValueError("لقطة مفتاحية غير موجودة: %s" % path)
    key = novel_id.strip()
    now = now_cairo_iso()
    gate = {"novel_id": key, "line": "novel",
            "status": "awaiting_review", "complete": False,
            "beats_count": len(beats),
            "script_chars": len(script.strip()),
            "stills": [str(p) for p in stills],
            "presented_at": now,
            "stages": {stage: {"status": "presented", "at": now,
                               "decision": None, "note": ""}
                       for stage in NOVEL_GATE_STAGES}}
    state = _load_gate_state(runs_dir, state_path_override)
    state["novel_gates"][key] = gate
    _save_gate_state(state, runs_dir, state_path_override)
    return _novel_gate_view(gate)


def _novel_gate_view(gate):
    """نسخة بوابة مع حقلَي status/complete محسوبين."""
    view = dict(gate)
    view["stages"] = {k: dict(v) for k, v in gate["stages"].items()}
    statuses = [s["status"] for s in view["stages"].values()]
    if any(s == "rejected" for s in statuses):
        view["status"] = "rejected"
        view["complete"] = False
    elif all(s in ("approved", _YOU_PICK_STATUS) for s in statuses):
        view["status"] = "ready_to_build"
        view["complete"] = True
    elif any(s == "needs_fix" for s in statuses):
        view["status"] = "needs_fix"
        view["complete"] = False
    else:
        view["status"] = "awaiting_review"
        view["complete"] = False
    return view


def decide_novel_gate(novel_id, stage, decision, note="",
                      runs_dir=None, state_path_override=None):
    """قرّر مرحلة من بوابة بداية رواية.

    stage: beats | script | stills؛ decision: approve |
    you_pick | fix | reject — و«you_pick» تعني أن الوكيل
    يختار ويواصل (تُسجَّل approved_by_agent). ترجع البوابة
    كاملةً مع complete=True عند اكتمال المراحل الثلاث.
    """
    if stage not in NOVEL_GATE_STAGES:
        raise ValueError("مرحلة بوابة غير صالحة: %s (المسموح: %s)"
                         % (stage, "/".join(NOVEL_GATE_STAGES)))
    if decision not in NOVEL_GATE_DECISIONS:
        raise ValueError("قرار بوابة غير صالح: %s (المسموح: %s)"
                         % (decision, "/".join(NOVEL_GATE_DECISIONS)))
    key = str(novel_id or "").strip()
    state = _load_gate_state(runs_dir, state_path_override)
    gate = state["novel_gates"].get(key)
    if gate is None:
        raise ValueError("لا توجد بوابة بداية معروضة للرواية: %s — "
                         "اعرضها أولًا بـ present_novel_gate" % key)
    status = {"approve": "approved",
              "you_pick": _YOU_PICK_STATUS,
              "fix": "needs_fix", "reject": "rejected"}[decision]
    gate["stages"][stage] = {"status": status, "decision": decision,
                             "note": note or "", "at": now_cairo_iso()}
    view = _novel_gate_view(gate)
    gate["status"] = view["status"]
    gate["complete"] = view["complete"]
    state["novel_gates"][key] = gate
    _save_gate_state(state, runs_dir, state_path_override)
    return view


def novel_gate_status(novel_id, runs_dir=None,
                      state_path_override=None):
    """حالة بوابة بداية رواية، أو not_presented إن غابت."""
    key = str(novel_id or "").strip()
    state = _load_gate_state(runs_dir, state_path_override)
    gate = state["novel_gates"].get(key)
    if gate is None:
        return {"novel_id": key, "status": "not_presented",
                "complete": False, "line": "novel",
                "stages": {stage: {"status": "not_presented"}
                           for stage in NOVEL_GATE_STAGES}}
    return _novel_gate_view(gate)


def novel_gate_ready(novel_id, runs_dir=None,
                     state_path_override=None):
    """هل اكتملت بوابة بداية الرواية (المراحل الثلاث)؟"""
    return bool(novel_gate_status(
        novel_id, runs_dir=runs_dir,
        state_path_override=state_path_override).get("complete"))
