#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انضباط حلقة الأدوات: تجميع الدفعات + انتظار البطيء + منع التكرار.

النمط م3 من تقرير مسح MCP-SuperAssistant-G
(``~/workspace/studio-work/mcp-superassistant-g-survey/REPORT-AR.md``،
القسم 3 بند 3) — مُعاد بناؤه من الصفر من وصف التقرير فقط،
بلا أي سطر منقول من المستودع الممسوح. موضعه في الاستوديو:
طبقة التنسيق (المنسّق والجولات المتوازية) — فوق طبقة
الدفعات الموجودة (``lib/batch.py`` و``lib/round_state.py``)
لا بدلًا منها: تلك تدير خطط القصص وحالة الجولات الدائمة،
وهذه تدير انضباط استدعاءات أدواتٍ واحدة داخل العملية.

القواعد الأربع (صريحة، بلا استثناء صامت):

1. **انتظار الدفعة كاملة:** ``begin_batch`` ثم ``register``
   لكل استدعاء ثم ``complete`` عند انتهاء كل واحد؛ و
   ``merged_result`` لا ترجع إلا بعد اكتمال كل استدعاءات
   الدفعة — بما فيها البطيء (فوق 60 ثانية، انظر
   ``SLOW_CALL_SECONDS``) — وإن طُلبت قبل الاكتمال ترفع
   ``BatchIncomplete`` بأسماء المعلّقة، لا ردًا جزئيًا
   صامتًا. حد مهلة اختياري ``timeout`` يُبلَّغ بانتهائه
   صراحةً (``BatchTimeout``) ولا يخترع نتائج ولا يلغي
   الدفعة تلقائيًا — القرار بعدها للمنسّق (إكمال أو إلغاء).
2. **منع التكرار:** تسجيل نفس ``call_id`` مرتين في نفس
   الدفعة — أو معلّقًا في دفعة نشطة أخرى — مرفوض
   (``DuplicateCall``)؛ لا تنفيذ مكرر ولا نتيجة مكررة صامتة.
   وتطبيق النتيجة نفسها مرتين مرفوض بالعلة نفسها.
3. **إلغاء النتائج القديمة عند تبديل السياق:**
   ``switch_context`` يجعل كل دفعات السياق القديم «قديمة»
   (``stale``)؛ و``apply_result`` و``complete`` و
   ``merged_result`` على دفعة قديمة ترفض (``StaleResult``)
   ولا تطبّق شيئًا. واستدعاءات الدفعات القديمة المعلّقة
   تدخل سجل التاريخ (انظر القاعدة 4) فلا تُعاد بصمت.
4. **حظر إعادة تشغيل التاريخ:** إعادة تقديم ``call_id``
   من دفعة مكتملة أو ملغاة أو أُلغيت بتبديل السياق مرفوضة
   (``ReplayBlocked``) ما لم يُطلب صراحةً بمعامل
   ``replay=True`` في ``register`` — والافتراضي الرفض.

التصميم متزامن صريح: بلا شبكة وبلا خيوط وبلا قراءة ملفات
وبلا ذاكرة إلا ذاكرة العملية — الاستدعاءات البطيئة تُكمَّل
يدويًا عبر ``complete``، والساعة قابلة للحقن (``clock``)
ليبقى الانتظار والمهلة حتميين في الاختبارات.

لماذا بلا أمر CLI (قرار 2026-12-12 «اعمل الاحسن»): الحالة كلها
داخل العملية (دفعات معلّقة وسياق نشط) — أمر CLI منفصل لكل
استدعاء لا يملك الدفعة نفسها، فيكون واجهة شكلية فوق حالة
مفقودة. موضعه الصحيح طبقة تنسيق الوكلاء داخل العملية، لا
سطر الأوامر.
"""
import time

# عتبة «الاستدعاء البطيء» من وصف التقرير: استدعاء يتجاوز
# 60 ثانية يُنتظر كغيره ولا يُسقَط — انظر slow_pending.
SLOW_CALL_SECONDS = 60

# حالات الدفعة الداخلية.
_STATUS_PENDING = "pending"
_STATUS_COMPLETE = "complete"
_STATUS_MERGED = "merged"
_STATUS_CANCELLED = "cancelled"
_STATUS_STALE = "stale"


class ToolLoopError(Exception):
    """خطأ في حلقة الأدوات (رسالته عربية)."""


class DuplicateCall(ToolLoopError):
    """استدعاء مكرر: نفس ``call_id`` سُجّل مرتين.

    يحمل ``.batch_id`` و``.call_id``.
    """

    def __init__(self, batch_id, call_id, message=None):
        self.batch_id = batch_id
        self.call_id = call_id
        super().__init__(message or
                         "استدعاء مكرر: «%s» مسجَّل من قبل في "
                         "الدفعة «%s» — لا تنفيذ مكرر"
                         % (call_id, batch_id))


class UnknownBatch(ToolLoopError):
    """دفعة مجهولة (``.batch_id``)."""

    def __init__(self, batch_id):
        self.batch_id = batch_id
        super().__init__("دفعة مجهولة: «%s»" % batch_id)


class UnknownCall(ToolLoopError):
    """استدعاء مجهول في دفعة معروفة (``.batch_id``، ``.call_id``)."""

    def __init__(self, batch_id, call_id):
        self.batch_id = batch_id
        self.call_id = call_id
        super().__init__("استدعاء مجهول في الدفعة «%s»: «%s»"
                         % (batch_id, call_id))


class BatchIncomplete(ToolLoopError):
    """دفعة طُلب دمجها قبل اكتمالها — تحمل ``.pending``.

    ``.batch_id`` الدفعة، و``.pending`` أسماء الاستدعاءات
    المعلّقة بالترتيب.
    """

    def __init__(self, batch_id, pending):
        self.batch_id = batch_id
        self.pending = list(pending)
        super().__init__(
            "الدفعة «%s» غير مكتملة — معلّقة: %s"
            % (batch_id, "، ".join("«%s»" % c for c in self.pending)))


class BatchTimeout(ToolLoopError):
    """انتهت مهلة دفعة قبل اكتمالها — تحمل ``.pending``.

    إبلاغ صريح فقط: لا نتائج مخترعة ولا إلغاء تلقائي —
    الدفعة تبقى معلّقة حتى تُكمَّل أو تُلغى صراحةً.
    """

    def __init__(self, batch_id, pending):
        self.batch_id = batch_id
        self.pending = list(pending)
        super().__init__(
            "انتهت مهلة الدفعة «%s» قبل اكتمالها — معلّقة: %s"
            % (batch_id, "، ".join("«%s»" % c for c in self.pending)))


class StaleResult(ToolLoopError):
    """نتيجة قديمة: دفعتها من سياق أُلغي بتبديل السياق.

    تحمل ``.batch_id`` و``.call_id`` و``.context_id`` (سياق
    الدفعة القديم). فشل مغلق: النتيجة لا تُطبَّق ولا تُسجَّل.
    """

    def __init__(self, batch_id, call_id, context_id):
        self.batch_id = batch_id
        self.call_id = call_id
        self.context_id = context_id
        if call_id is None:
            super().__init__(
                "نتيجة قديمة مرفوضة: الدفعة «%s» تنتمي إلى السياق "
                "«%s» وقد أُلغيت بتبديل السياق — لا تُطبَّق"
                % (batch_id, context_id))
            return
        super().__init__(
            "نتيجة قديمة مرفوضة: الاستدعاء «%s» من الدفعة «%s» "
            "ينتمي إلى السياق «%s» وقد أُلغي بتبديل السياق — "
            "لا تُطبَّق" % (call_id, batch_id, context_id))


class ReplayBlocked(ToolLoopError):
    """إعادة تشغيل تاريخ مرفوضة (``.call_id``).

    الاستدعاء من دفعة مكتملة أو ملغاة أو أُلغيت بتبديل
    سياق؛ ولا يُعاد إلا بمعامل ``replay=True`` صريح في
    ``register``.
    """

    def __init__(self, call_id):
        self.call_id = call_id
        super().__init__(
            "إعادة تشغيل مرفوضة: الاستدعاء «%s» من التاريخ "
            "(دفعة مكتملة أو ملغاة) — أعد تقديمه صراحةً "
            "بـ replay=True إن كان مقصودًا" % call_id)


def _require_text(value, name):
    """نص غير فارغ أو خطأ عربي صريح."""
    if not isinstance(value, str) or not value.strip():
        raise ToolLoopError("%s يجب أن يكون نصًا غير فارغ" % name)
    return value


class ToolLoop:
    """مدير دفعات استدعاءات أدوات بالقواعد الأربع.

    ``context_id``: سياق البداية (افتراضيًا ``"main"``) —
    الدفعات تُنسب إليه حتى ``switch_context``. ``clock``:
    دالة بلا معاملات ترجع ثواني الساعة الرتيبة (افتراضيًا
    ``time.monotonic``) — تُحقن في الاختبارات لساعة وهمية
    حتمية؛ فالانتظار والمهلة والبطء كلها تقاس بها.
    """

    def __init__(self, context_id="main", clock=None):
        self._context_id = _require_text(context_id, "معرّف السياق")
        self._clock = clock if clock is not None else time.monotonic
        self._batches = {}
        # سجل التاريخ: call_id من دفعات مكتملة أو ملغاة أو
        # أُلغيت بتبديل سياق — إعادة تقديمها محظورة افتراضيًا.
        self._history = set()

    @property
    def current_context(self):
        """معرّف السياق الحالي."""
        return self._context_id

    # ---------------------------------------------------------- دفعات
    def begin_batch(self, batch_id, timeout=None):
        """افتح دفعة جديدة في السياق الحالي.

        ``timeout`` (اختياري): مهلة بالثواني — 0 تعني انتهاءً
        فوريًا عند أول طلب دمج قبل الاكتمال، وبلاها انتظار
        بلا حد (بما فيه البطيء فوق 60 ثانية). يرفع
        ``ToolLoopError`` عند معرّف دفعة مكرر أو مهلة غير
        صالحة (ليست عددًا ≥ 0).
        """
        batch_id = _require_text(batch_id, "معرّف الدفعة")
        if batch_id in self._batches:
            raise ToolLoopError("دفعة موجودة من قبل: «%s»" % batch_id)
        deadline = None
        if timeout is not None:
            if isinstance(timeout, bool) \
                    or not isinstance(timeout, (int, float)) \
                    or timeout < 0:
                raise ToolLoopError(
                    "مهلة الدفعة يجب أن تكون عددًا 0 أو أكثر "
                    "(وصل: %s)" % (timeout,))
            deadline = self._clock() + timeout
        self._batches[batch_id] = {
            "context_id": self._context_id,
            "timeout": timeout,
            "deadline": deadline,
            "calls": {},
            "status": _STATUS_PENDING,
            "merged": None,
        }
        return batch_id

    def register(self, batch_id, call_id, tool=None, replay=False):
        """سجّل استدعاءً في دفعة معلّقة.

        ``tool``: اسم الأداة اختياريًا (للتتبع فقط — لا يؤثر
        في القواعد). ``replay``: إعادة تقديم استدعاء من
        التاريخ صراحةً (الافتراضي الرفض — ``ReplayBlocked``).
        يرفع ``DuplicateCall`` عند تكرار ``call_id`` في نفس
        الدفعة أو معلّقًا في دفعة نشطة أخرى، و``StaleResult``
        عند التسجيل في دفعة قديمة، و``ToolLoopError`` عند
        التسجيل في دفعة مغلقة (مكتملة/ملغاة).
        """
        batch = self._get_batch(batch_id)
        call_id = _require_text(call_id, "معرّف الاستدعاء")
        self._check_not_stale(batch, batch_id, call_id)
        if batch["status"] != _STATUS_PENDING:
            from lib import state_unify as _su
            raise ToolLoopError(
                "الدفعة «%s» مغلقة (حالتها: %s) — لا تسجيل فيها"
                % (batch_id, _su.status_label(batch["status"])))
        if call_id in batch["calls"]:
            raise DuplicateCall(batch_id, call_id)
        for other_id, other in self._batches.items():
            if other_id != batch_id \
                    and other["status"] == _STATUS_PENDING \
                    and call_id in other["calls"] \
                    and not other["calls"][call_id]["done"]:
                raise DuplicateCall(
                    batch_id, call_id,
                    "استدعاء مكرر: «%s» معلّق من قبل في الدفعة "
                    "«%s» — لا تنفيذ مكرر عبر الدفعات"
                    % (call_id, other_id))
        if call_id in self._history and not replay:
            raise ReplayBlocked(call_id)
        batch["calls"][call_id] = {
            "tool": tool,
            "result": None,
            "done": False,
            "applied": False,
            "registered_at": self._clock(),
        }
        return call_id

    def complete(self, batch_id, call_id, result):
        """سجّل انتهاء استدعاء بنتيجته.

        نتيجة متأخرة لدفعة قديمة مرفوضة (``StaleResult``)
        ولا تُسجَّل؛ وإكمال استدعاء مكتمل من قبل مرفوض
        (``DuplicateCall``). عند اكتمال آخر استدعاء معلّق
        تصبح الدفعة مكتملة وتدخل استدعاءاتها سجل التاريخ.
        """
        batch = self._get_batch(batch_id)
        call_id = _require_text(call_id, "معرّف الاستدعاء")
        self._check_not_stale(batch, batch_id, call_id)
        call = self._get_call(batch, batch_id, call_id)
        if call["done"]:
            raise DuplicateCall(
                batch_id, call_id,
                "استدعاء مكرر: «%s» اكتمل من قبل في الدفعة "
                "«%s» — لا نتيجة مكررة" % (call_id, batch_id))
        call["result"] = result
        call["done"] = True
        if all(c["done"] for c in batch["calls"].values()):
            batch["status"] = _STATUS_COMPLETE
            self._history.update(batch["calls"].keys())
        return call_id

    def merged_result(self, batch_id):
        """الرد الواحد المدمج للدفعة — بعد اكتمالها فقط.

        يرجع قاموسًا ``{call_id: result}`` بترتيب التسجيل
        (نسخة — تعديلها لا يمس المخزَّن). قبل الاكتمال يرفع
        ``BatchIncomplete`` بأسماء المعلّقة، أو
        ``BatchTimeout`` إن انتهت المهلة المضبوطة — وفي
        الحالين بلا رد جزئي. طلب دمج دفعة مدموجة من قبل
        يرجع النتيجة نفسها (قراءة مكررة لا تنفيذ مكرر).
        دفعة قديمة أو ملغاة ترفض (``StaleResult`` /
        ``ToolLoopError``).
        """
        batch = self._get_batch(batch_id)
        self._check_not_stale(batch, batch_id, None)
        if batch["status"] == _STATUS_MERGED:
            return dict(batch["merged"])
        if batch["status"] == _STATUS_CANCELLED:
            raise ToolLoopError(
                "الدفعة «%s» ملغاة — لا نتيجة مدمجة لها"
                % batch_id)
        pending = self.pending_calls(batch_id)
        if pending:
            if self.is_expired(batch_id):
                raise BatchTimeout(batch_id, pending)
            raise BatchIncomplete(batch_id, pending)
        merged = {call_id: call["result"]
                  for call_id, call in batch["calls"].items()}
        batch["merged"] = merged
        batch["status"] = _STATUS_MERGED
        return dict(merged)

    def apply_result(self, batch_id, call_id):
        """طبّق نتيجة استدعاء مكتمل (مرة واحدة فقط).

        يرجع النتيجة المخزَّنة ويسمها مطبَّقة. نتيجة قديمة
        (دفعة من سياق أُلغي) مرفوضة (``StaleResult``) ولا
        تُطبَّق؛ وتطبيق استدعاء بلا نتيجة بعد أو مطبَّق من
        قبل مرفوض — فالتطبيق المكرر تنفيذ مكرر.
        """
        batch = self._get_batch(batch_id)
        call_id = _require_text(call_id, "معرّف الاستدعاء")
        self._check_not_stale(batch, batch_id, call_id)
        call = self._get_call(batch, batch_id, call_id)
        if not call["done"]:
            raise ToolLoopError(
                "الاستدعاء «%s» في الدفعة «%s» بلا نتيجة بعد — "
                "أكمله أولًا بـ complete" % (call_id, batch_id))
        if call["applied"]:
            raise DuplicateCall(
                batch_id, call_id,
                "استدعاء مكرر: «%s» طُبّقت نتيجته من قبل في "
                "الدفعة «%s» — لا تطبيق مكرر"
                % (call_id, batch_id))
        call["applied"] = True
        return call["result"]

    def cancel_batch(self, batch_id):
        """ألغِ دفعة معلّقة أو مكتملة بلا دمج.

        استدعاءاتها تدخل سجل التاريخ (إعادة تقديمها محظورة
        افتراضيًا). يرجع قائمة معرّفات الاستدعاءات الملغاة
        بالترتيب. إلغاء دفعة مدموجة أو ملغاة أو قديمة مرفوض.
        """
        batch = self._get_batch(batch_id)
        self._check_not_stale(batch, batch_id, None)
        if batch["status"] in (_STATUS_MERGED, _STATUS_CANCELLED):
            from lib import state_unify as _su
            raise ToolLoopError(
                "الدفعة «%s» مغلقة (حالتها: %s) — لا إلغاء"
                % (batch_id, _su.status_label(batch["status"])))
        cancelled = list(batch["calls"].keys())
        batch["status"] = _STATUS_CANCELLED
        self._history.update(cancelled)
        return cancelled

    # ---------------------------------------------------------- سياق
    def switch_context(self, new_context_id):
        """بدّل السياق وألغِ نتائج السياق القديم.

        كل دفعات السياق القديم (معلّقة أو مكتملة أو مدموجة)
        تصبح «قديمة»؛ واستدعاءاتها المعلّقة تدخل سجل التاريخ.
        يرجع قائمة معرّفات الدفعات التي صارت قديمة بالترتيب.
        تبديل إلى السياق الحالي نفسه لا يغيّر شيئًا ويرجع [].
        """
        new_context_id = _require_text(new_context_id,
                                        "معرّف السياق الجديد")
        if new_context_id == self._context_id:
            return []
        old_context = self._context_id
        stale = []
        for batch_id, batch in self._batches.items():
            if batch["context_id"] != old_context:
                continue
            if batch["status"] == _STATUS_STALE:
                continue
            stale.append(batch_id)
            pending = [call_id for call_id, call
                       in batch["calls"].items()
                       if not call["done"]]
            self._history.update(pending)
            batch["status"] = _STATUS_STALE
        self._context_id = new_context_id
        return stale

    # ---------------------------------------------------------- استعلام
    def pending_calls(self, batch_id):
        """أسماء الاستدعاءات المعلّقة في دفعة (بالترتيب)."""
        batch = self._get_batch(batch_id)
        return [call_id for call_id, call in batch["calls"].items()
                if not call["done"]]

    def slow_pending(self, batch_id):
        """المعلّقة البطيئة: مسجَّلة منذ أكثر من 60 ثانية.

        للمنسّق فقط — معرفة أي استدعاء بطيء؛ والبطيء يُنتظر
        كغيره (``merged_result`` لا تُسقطه ولا تتجاوزه).
        """
        batch = self._get_batch(batch_id)
        now = self._clock()
        return [call_id for call_id, call in batch["calls"].items()
                if not call["done"]
                and now - call["registered_at"] > SLOW_CALL_SECONDS]

    def batch_status(self, batch_id):
        """حالة دفعة: pending/complete/merged/cancelled/stale."""
        return self._get_batch(batch_id)["status"]

    def is_expired(self, batch_id):
        """هل انتهت مهلة دفعة معلّقة؟ بلا مهلة مضبوطة: False."""
        batch = self._get_batch(batch_id)
        if batch["status"] != _STATUS_PENDING:
            return False
        deadline = batch["deadline"]
        return deadline is not None and self._clock() >= deadline

    # ---------------------------------------------------------- داخلي
    def _get_batch(self, batch_id):
        batch_id = _require_text(batch_id, "معرّف الدفعة")
        batch = self._batches.get(batch_id)
        if batch is None:
            raise UnknownBatch(batch_id)
        return batch

    def _get_call(self, batch, batch_id, call_id):
        call = batch["calls"].get(call_id)
        if call is None:
            raise UnknownCall(batch_id, call_id)
        return call

    def _check_not_stale(self, batch, batch_id, call_id):
        if batch["status"] == _STATUS_STALE:
            raise StaleResult(batch_id, call_id,
                              batch["context_id"])
