#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أمان إعادة التشغيل — علامة إنجاز لكل خطوة تنفق (جولة أنماط
v0.1.68، shorts-studio §6.15).

القاعدة: العمل المنجز يُتخطَّى والمنقطع يُستأنف بلا دفع ثانٍ.
كل خطوة تنفق (كريدت/صور/نشر) لها علامة إنجاز JSON في
``runs/.idempotent/<run_key>/<step>.done.json`` — تُكتب ذريًا
(ملف مؤقت + إعادة تسمية) بعد نجاح الخطوة فقط، فانقطاع
التشغيل في منتصف الخطوة لا يترك علامة (بلا علامة = تُعاد
الخطوة). إعادة التشغيل بنفس ``run_key`` تتخطى الخطوات
المكتملة وتستأنف من أول خطوة بلا علامة.

``run_key`` مستقر عبر التشغيلات لنفس العمل: لليومي
``daily-<date>-<slot>-<story#>``، وللدفعة
``batch-<story#>-<fingerprint|title>`` — فتشغيل الأمس لا
يمنع تشغيل اليوم (مفتاح مختلف)، وإعادة تشغيل اليوم نفسه
لا تدفع ثانيًا (المفتاح نفسه).
"""
import json
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")

MARKERS_DIRNAME = ".idempotent"


class IdempotencyError(Exception):
    """خطأ في مخزن علامات الإنجاز (رسالته عربية)."""


class IdempotencyStore:
    """مخزن علامات إنجاز تحت runs_dir (ملفات JSON ذرية)."""

    def __init__(self, runs_dir):
        self.runs_dir = os.path.abspath(os.path.expanduser(runs_dir))
        self.base = os.path.join(self.runs_dir, MARKERS_DIRNAME)

    def _dir_for(self, run_key):
        return os.path.join(self.base, _safe_key(run_key))

    def marker_path(self, run_key, step):
        """مسار علامة خطوة (للفحص الخارجي — لا تُنشئ المجلد)."""
        return os.path.join(self._dir_for(run_key),
                            "%s.done.json" % _safe_key(step))

    def is_done(self, run_key, step):
        """علامة الخطوة المكتملة (قاموس) أو None إن غابت/تلفت."""
        path = self.marker_path(run_key, step)
        if not os.path.isfile(path):
            return None
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (ValueError, OSError):
            return None
        if not isinstance(data, dict) or data.get("done") is not True:
            return None
        return data

    def mark_done(self, run_key, step, result=None):
        """اختم خطوة منجزة (تُستدعى بعد نجاح الخطوة فقط).

        يرجع قاموس العلامة المكتوب. الكتابة ذرية: ملف مؤقت
        في المجلد نفسه ثم إعادة تسمية — فانقطاع أثناء الكتابة
        لا يترك علامة نصف مكتوبة.
        """
        directory = self._dir_for(run_key)
        os.makedirs(directory, exist_ok=True)
        marker = {"done": True, "run_key": str(run_key),
                  "step": str(step),
                  "done_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "result": result}
        path = self.marker_path(run_key, step)
        tmp_path = "%s.tmp-%d" % (path, os.getpid())
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(marker, f, ensure_ascii=False, indent=2, allow_nan=False)
        os.replace(tmp_path, path)
        return marker

    def run_once(self, run_key, step, fn, *args, **kwargs):
        """نفّذ fn مرة واحدة آمنة التكلفة: (تُخطَّى؟، النتيجة).

        إن كانت العلامة موجودة يُرجَع (True, نتيجة العلامة
        المحفوظة) بلا استدعاء fn إطلاقًا؛ وإلا تُستدعى fn،
        وعند نجاحها تُختم العلامة بنتيجتها ويُرجَع
        (False, نتيجة fn). أي استثناء من fn ينتشر بلا علامة
        (الخطوة المنقطعة تُعاد في التشغيل التالي).
        """
        done = self.is_done(run_key, step)
        if done is not None:
            return True, done.get("result")
        result = fn(*args, **kwargs)
        self.mark_done(run_key, step, result=result)
        return False, result


def _safe_key(value):
    """مفتاح آمن لمسار ملف: أحرف/أرقام/شرطة/شرطة سفلية فقط."""
    text = str(value or "run")
    cleaned = "".join(ch if (ch.isalnum() or ch in ("-", "_")) else ""
                      for ch in text)
    return cleaned or "run"


def daily_run_key(slot, story_number, date=None, now=None):
    """مفتاح تشغيل يومي مستقر: daily-<date>-<slot>-<story#>.

    التاريخ بتوقيت القاهرة (تدقيق 2026-12-20): تاريخ الجهاز
    UTC كان يكسر منع التكرار لاسترداد بعد 02:00 قاهرة.
    """
    if date:
        day = date
    elif now is not None:
        moment = now if now.tzinfo is not None \
            else now.replace(tzinfo=CAIRO)
        day = moment.astimezone(CAIRO).strftime("%Y-%m-%d")
    else:
        day = datetime.now(tz=CAIRO).strftime("%Y-%m-%d")
    return "daily-%s-%s-%s" % (day, slot, story_number)


def batch_run_key(story_number, fingerprint=None, title=None):
    """مفتاح قصة في دفعة: batch-<story#>-<بصمة مختصرة|عنوان>."""
    suffix = ""
    if fingerprint:
        suffix = str(fingerprint)[:16]
    elif title:
        suffix = _safe_key(title)[:24]
    return "batch-%s-%s" % (story_number, suffix) if suffix \
        else "batch-%s" % story_number
