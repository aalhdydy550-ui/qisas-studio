# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""دفتر رصيد ترويجي/استخدام (نمط عام من تحليل Claude Duet) — من الصفر.

رصيد ترويجي يُمنح أسبوعيًا ويُستهلك قبل حدود الخطة، بسقف عمر
24 ساعة من المنح: ما لم يُستخدم خلالها ينتهي بلا ترحيل — المنح
التالي يبدأ من مبلغه وحده لا مضافًا إلى بقايا. الاستهلاك يخصم
من الرصيد أولًا ثم من حد الخطة، وإن عُرف المتبقي من الخطة ولم
يكفِ رُفض الاستهلاك كله (لا خصم جزئي صامت).

الحالة ملف JSON محلي يُكتب ذرّيًا، والوقت يُحقن (``now`` بالثواني
epoch) في كل عملية — لا قراءة ساعة حائط هنا، فالانتهاء والمنح
الأسبوعي قابلان للاختبار الحتمي. لا شبكة ولا حساب خارجي؛ الدفتر
يحسب محليًا فقط.
"""
import json
import math
import os

WEEK_SECONDS = 7 * 24 * 3600
CREDIT_TTL_SECONDS = 24 * 3600
DEFAULT_WEEKLY_AMOUNT = 100
MAX_HISTORY = 200


class CreditError(ValueError):
    pass


def _amount(value, what):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)) \
            or not math.isfinite(value):
        raise CreditError(
            "%s رقم موجب منتهٍ: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (what, value))
    amount = float(value)
    if amount <= 0:
        raise CreditError("%s رقم موجب: %r" % (what, value))
    return int(amount) if amount == int(amount) else round(amount, 6)


def _now(value):
    """وقت epoch محقون منتهٍ غير bool — NaN كان يجمّد
    الانتهاء/المنح بالمقارنات ويُكتب في الحالة حرفيًا."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)) \
            or not math.isfinite(value):
        raise CreditError(
            "الوقت now رقم منتهٍ: %r (bool/NaN/Inf مرفوض صراحةً)"
            % (value,))
    return float(value)


def _reject_constant(name):
    raise CreditError(
        "ثابت JSON غير صالح في ملف الحالة: %s "
        "(NaN/Infinity مرفوض صراحةً)" % name)


def _check_state_number(value, what, allow_none=False):
    if value is None and allow_none:
        return
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)) \
            or not math.isfinite(value):
        raise CreditError(
            "%s في ملف الحالة غير صالح: %r "
            "(bool/NaN/Inf مرفوض صراحةً)" % (what, value))


class CreditLedger:
    def __init__(self, path, weekly_amount=None):
        self.path = os.path.expanduser(path)
        self.data = {
            "weekly_amount": DEFAULT_WEEKLY_AMOUNT,
            "balance": 0,
            "last_grant_at": None,
            "grant_expires_at": None,
            "total_granted": 0,
            "total_spent_credit": 0,
            "total_spent_plan": 0,
            "total_expired": 0,
            "history": [],
        }
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh,
                                   parse_constant=_reject_constant)
            if isinstance(loaded, dict):
                for key in self.data:
                    if key in loaded:
                        self.data[key] = loaded[key]
                self._validate_state()
        if weekly_amount is not None:
            # تغيير مبلغ المنح يسري على المنح التالي، لا بأثر رجعي.
            self.data["weekly_amount"] = _amount(
                weekly_amount, "مبلغ المنح الأسبوعي")

    def _validate_state(self):
        """أرقام الحالة المحمّلة منتهية غير bool — رصيد NaN
        لا ينتهي ولا يُخصم منه أبدًا بالمقارنات الصامتة."""
        for key in ("weekly_amount", "balance", "total_granted",
                    "total_spent_credit", "total_spent_plan",
                    "total_expired"):
            _check_state_number(self.data[key], key)
        for key in ("last_grant_at", "grant_expires_at"):
            _check_state_number(self.data[key], key,
                                allow_none=True)
        if not isinstance(self.data["history"], list):
            raise CreditError("history في ملف الحالة ليست قائمة")
        for index, entry in enumerate(self.data["history"]):
            if not isinstance(entry, dict):
                raise CreditError(
                    "history[%d] في ملف الحالة ليست قاموسًا"
                    % index)
            for key in ("at", "amount", "from_credit",
                        "from_plan", "expired"):
                if key in entry:
                    _check_state_number(
                        entry[key],
                        "history[%d].%s" % (index, key))

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, ensure_ascii=False,
                          indent=1, allow_nan=False)
        except ValueError as exc:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise CreditError(
                "رفض كتابة حالة بقيمة NaN/Inf: %s" % exc)
        os.replace(tmp, self.path)

    def _log(self, now, event, **fields):
        entry = {"at": _now(now), "event": event}
        entry.update(fields)
        self.data["history"] = (
            self.data["history"] + [entry])[-MAX_HISTORY:]

    def _expire(self, now):
        """انتهاء بلا ترحيل: بعد 24 ساعة من المنح يصفَّر الباقي."""
        expires = self.data["grant_expires_at"]
        if expires is None or now < expires \
                or not self.data["balance"]:
            return 0
        expired = self.data["balance"]
        self.data["balance"] = 0
        self.data["total_expired"] += expired
        self._log(now, "expire", amount=expired)
        return expired

    def _grant_due(self, now):
        last = self.data["last_grant_at"]
        return last is None or now - last >= WEEK_SECONDS

    def _apply_grant(self, now):
        expired = self._expire(now)
        if self.data["balance"]:
            # بقايا لم تنتهِ بعد (منح مبكر بقرار صريح): تُفقد أيضًا
            # — لا ترحيل أبدًا، المنح الجديد يبدأ من مبلغه وحده.
            expired += self.data["balance"]
            self.data["total_expired"] += self.data["balance"]
            self._log(now, "expire", amount=self.data["balance"],
                      reason="no_rollover")
            self.data["balance"] = 0
        amount = self.data["weekly_amount"]
        self.data["balance"] = amount
        self.data["last_grant_at"] = float(now)
        self.data["grant_expires_at"] = float(now) \
            + CREDIT_TTL_SECONDS
        self.data["total_granted"] += amount
        self._log(now, "grant", amount=amount, expired=expired)
        return amount, expired

    def grant(self, now, force=False):
        """منح أسبوعي: عند الاستحقاق (أو أول مرة)؛ force قرار صريح."""
        now = _now(now)
        if not force and not self._grant_due(now):
            expired = self._expire(now)
            self._save()
            return {"granted": 0, "due": False, "expired": expired,
                    "next_grant_at": self.data["last_grant_at"]
                    + WEEK_SECONDS,
                    "balance": self.data["balance"]}
        amount, expired = self._apply_grant(now)
        self._save()
        return {"granted": amount, "due": True, "expired": expired,
                "balance": self.data["balance"],
                "grant_expires_at": self.data["grant_expires_at"],
                "next_grant_at": now + WEEK_SECONDS}

    def spend(self, amount, now, plan_remaining=None):
        """استهلاك: الرصيد الترويجي أولًا، ثم حد الخطة.

        ``plan_remaining`` إن أُعطي وكان الباقي بعد الرصيد أكبر
        منه رُفض الاستهلاك كله بلا أي خصم. المنح الأسبوعي
        المستحق يُطبَّق تلقائيًا قبل الخصم، والمنتهي يُصفَّر.
        """
        amount = _amount(amount, "مبلغ الاستهلاك")
        if plan_remaining is not None:
            # NaN/Inf هنا كانا يتجاوزان فحص الكفاية صامتًا
            # (from_plan > NaN كاذبة دائمًا، وInf يكفي كل شيء).
            if isinstance(plan_remaining, bool) or not isinstance(
                    plan_remaining, (int, float)) \
                    or not math.isfinite(plan_remaining) \
                    or plan_remaining < 0:
                raise CreditError(
                    "متبقي الخطة رقم منتهٍ ≥ 0: %r "
                    "(bool/NaN/Inf مرفوض صراحةً)"
                    % (plan_remaining,))
        now = _now(now)
        expired = 0
        granted = 0
        if self._grant_due(now):
            granted, expired = self._apply_grant(now)
        else:
            expired = self._expire(now)
        from_credit = min(self.data["balance"], amount)
        from_plan = amount - from_credit
        if plan_remaining is not None and from_plan > plan_remaining:
            self._save()  # الانتهاء/المنح واقعان حتى لو رُفض الصرف
            raise CreditError(
                "لا يكفي: رصيد %s + متبقي خطة %s < مطلوب %s"
                % (self.data["balance"], plan_remaining, amount))
        self.data["balance"] -= from_credit
        self.data["total_spent_credit"] += from_credit
        self.data["total_spent_plan"] += from_plan
        self._log(now, "spend", amount=amount,
                  from_credit=from_credit, from_plan=from_plan)
        self._save()
        return {
            "spent": amount,
            "from_credit": from_credit,
            "from_plan": from_plan,
            "balance": self.data["balance"],
            "granted": granted,
            "expired": expired,
            "grant_expires_at": self.data["grant_expires_at"],
            "plan_remaining_after": None if plan_remaining is None
            else plan_remaining - from_plan,
        }

    def report(self, now):
        """رصيد متبقٍّ وتقرير إجماليات عند وقت مُحقن.

        التقرير يطبّق الانتهاء المستحق (ويحفظه) لكنه لا يمنح
        تلقائيًا — المنح فعلٌ صريح أو يسبق أول استهلاك مستحق.
        """
        now = _now(now)
        expired = self._expire(now)
        if expired:
            self._save()
        expires = self.data["grant_expires_at"]
        last = self.data["last_grant_at"]
        return {
            "balance": self.data["balance"],
            "weekly_amount": self.data["weekly_amount"],
            "last_grant_at": last,
            "grant_expires_at": expires,
            "seconds_to_expiry": None if expires is None else
            max(0, expires - now) if self.data["balance"] else 0,
            "next_grant_at": None if last is None
            else last + WEEK_SECONDS,
            "grant_due": self._grant_due(now),
            "total_granted": self.data["total_granted"],
            "total_spent_credit": self.data["total_spent_credit"],
            "total_spent_plan": self.data["total_spent_plan"],
            "total_expired": self.data["total_expired"],
            "expired_now": expired,
            "history": list(self.data["history"][-20:]),
        }
