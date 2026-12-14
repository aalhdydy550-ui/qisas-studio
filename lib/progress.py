#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مؤشر تقدم على stderr فقط (تحسينات UX — بند 2).

سطر تقدم واحد يُعاد رسمه بـ``\\r`` أثناء المسارات الطويلة
(فحص الجودة مثلًا) حتى لا يبدو الأمر معلّقًا. قواعد صارمة:

- يكتب على **stderr فقط** — stdout يبقى نقيًا للتقرير/JSON.
- يُعطَّل تلقائيًا عند أيٍّ من: وضع ``--json``
  (``json_mode=True``)، أو stderr ليست طرفية (أنبوب/ملف/
  اختبارات)، أو متغير البيئة ``QISAS_NO_PROGRESS`` مضبوطًا
  بقيمة صادقة (ليست فارغة/``0``/``false``/``no``)، أو
  ``TERM=dumb``، أو تمرير ``enabled=False`` صراحةً.
- لا يرفع استثناءً أبدًا: أي عطل كتابة يُبتلع ويُعطِّل
  المؤشر — التقدم زينة لا يعطّل العمل.
- بلا مكتبات خارجية وبلا ألوان (نص عربي + شريط ASCII).

الاستعمال النموذجي عند المنسّق::

    from lib import progress as progress_lib
    bar = progress_lib.make_progress(json_mode=out.json_mode,
                                     total=8, label="فحص الجودة")
    result = check_lib.run_checks(video, progress=bar)

أو مباشرة::

    with progress_lib.Progress(total=3) as bar:
        bar.step("الخطوة الأولى")
        ...
        bar.done("انتهى")
"""
import os
import sys
import time

# متغير البيئة المعطِّل (أي قيمة صادقة).
NO_PROGRESS_ENV = "QISAS_NO_PROGRESS"
_FALSEY = ("", "0", "false", "no", "off")
_BAR_WIDTH = 20


def _env_disabled(environ=None):
    env = os.environ if environ is None else environ
    value = env.get(NO_PROGRESS_ENV)
    if value is not None and str(value).strip().lower() not in _FALSEY:
        return True
    if str(env.get("TERM", "")).strip().lower() == "dumb":
        return True
    return False


def _is_tty(stream):
    try:
        return bool(stream is not None and stream.isatty())
    except Exception:
        return False


def progress_enabled(enabled=None, json_mode=False, stream=None,
                     environ=None):
    """هل سيظهر مؤشر التقدم فعلًا؟ (قرار واحد قابل للاختبار).

    ``enabled=False`` يعطّل دائمًا؛ و``enabled=True`` طلبٌ
    لا يتجاوز البوابات: ``--json`` وبيئة التعطيل وstderr
    غير الطرفية تعطّل مهما كان الطلب. ``stream`` الافتراضي
    ``sys.stderr``.
    """
    if enabled is False:
        return False
    if json_mode:
        return False
    if _env_disabled(environ):
        return False
    return _is_tty(sys.stderr if stream is None else stream)


class Progress:
    """مؤشر تقدم بسطر واحد على stderr (أو صامت تمامًا).

    ``total`` عدد الخطوات إن عُرف (يُرسَم شريط ونسبة)؛
    وبلاه يُرسَم عدّاد خطوات ووقت منقضٍ فقط. ``step`` قبل
    كل مرحلة، و``done`` عند الانتهاء (يمسح السطر ويطبع
    خلاصة بسطر جديد)، و``clear`` لمسح السطر بلا خلاصة
    (عند خطأ مثلًا). كل الطرق آمنة على مؤشر معطَّل.
    """

    def __init__(self, total=None, label="", enabled=None,
                 json_mode=False, stream=None, environ=None,
                 min_interval=0.1):
        self.stream = sys.stderr if stream is None else stream
        self.enabled = progress_enabled(
            enabled=enabled, json_mode=json_mode,
            stream=self.stream, environ=environ)
        self.total = total if (isinstance(total, int)
                               and not isinstance(total, bool)
                               and total > 0) else None
        self.label = label or ""
        self.current = 0
        self._min_interval = max(0.0, float(min_interval or 0))
        self._started = time.monotonic()
        self._last_write = 0.0
        self._line_len = 0
        self._finished = False

    # -- رسم -------------------------------------------------
    def _render(self, text):
        if not self.enabled or self._finished:
            return
        now = time.monotonic()
        if (self._last_write
                and now - self._last_write < self._min_interval):
            return
        self._last_write = now
        elapsed = now - self._started
        if self.total:
            frac = min(1.0, self.current / float(self.total))
            filled = int(round(frac * _BAR_WIDTH))
            bar = "#" * filled + "-" * (_BAR_WIDTH - filled)
            head = "[%s] %d/%d" % (bar, self.current, self.total)
        else:
            head = "[%d]" % self.current
        line = "%s %s (%.0fث)" % (head, text, elapsed)
        if self.label:
            line = "%s: %s" % (self.label, line)
        try:
            # مسح بقايا سطر أطول سابق بمسافات ثم عودة المؤشر.
            pad = " " * max(0, self._line_len - len(line))
            self.stream.write("\r" + line + pad + "\r" + line)
            self.stream.flush()
            self._line_len = len(line)
        except Exception:
            self.enabled = False

    # -- واجهة -----------------------------------------------
    def step(self, text="", current=None):
        """أعلن بدء مرحلة جديدة (يزيد العدّاد ما لم يُمرَّر)."""
        if current is None:
            self.current += 1
        else:
            self.current = int(current)
        self._render(text or self.label)
        return self

    def update(self, current, text=""):
        """حدّث العدّاد إلى قيمة مطلقة (لتقدم داخل مرحلة)."""
        return self.step(text, current=current)

    def clear(self):
        """امسح سطر التقدم بلا خلاصة (مسار الخطأ)."""
        if self.enabled and not self._finished and self._line_len:
            try:
                self.stream.write("\r" + " " * self._line_len + "\r")
                self.stream.flush()
            except Exception:
                pass
            self._line_len = 0
        return self

    def done(self, text=""):
        """أنهِ المؤشر: مسح السطر + خلاصة اختيارية بسطر جديد."""
        if self._finished:
            return self
        self.clear()
        self._finished = True
        if self.enabled and text:
            try:
                self.stream.write(text + "\n")
                self.stream.flush()
            except Exception:
                self.enabled = False
        return self

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.done()
        else:
            self.clear()
            self._finished = True
        return False


def make_progress(total=None, label="", enabled=None,
                  json_mode=False, stream=None, environ=None):
    """ابنِ مؤشرًا بالقرار الموحّد (المنسّق يمرّر json_mode)."""
    return Progress(total=total, label=label, enabled=enabled,
                    json_mode=json_mode, stream=stream,
                    environ=environ)
