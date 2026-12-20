#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""صندوق صادر للإشعارات بإعادة تصاعدية — نمط من مسح Y2A-Auto.

الفكرة المستخرجة (إعادة بناء من الصفر): إشعار مهم (اكتمل نشر،
فشل رفع، قفل حساب) لا يُرسل مرة ويُنسى؛ يدخل صندوق صادر
دائمًا ويُعاد بفواصل متصاعدة حتى يُسلَّم أو يستنفد جدوله
فيُحفظ في رسائل ميتة للمراجعة بدل أن يضيع بصمت.

يكمل ``lib/notify.py`` ولا يكرره: ذاك يمنع تكرار الإشعار نفسه
(إزالة تكرار)، وهذا يضمن وصول الإشعار المقبول أصلًا.

- اشتراك أحداث: قناة لا تستقبل إلا أحداثها المشتركة.
- تراجع صيغة: محاولة غنية (markdown) تفشل تُعاد نصًا عاديًا
  قبل أن تُحسب محاولة فاشلة كاملة.
- التسليم والساعة قابلان للحقن: اختبار كامل بلا شبكة وبلا نوم.
- التخزين ملف JSON واحد بكتابة ذرية (مؤقت + os.replace).

الجدول الافتراضي للفواصل بالثواني متصاعد حادّ: دقيقة، خمس،
عشرون، ساعة، ثلاث ساعات — إشعار فشل نشر لا يحتاج إلحاحًا
دقيقيًا بعد أول محاولتين، لكنه لا يجب أن يموت قبل أن يراه
المستخدم في جلسته التالية.
"""
import json
import os
import tempfile
import time

DEFAULT_DELAYS_S = (60, 300, 1200, 3600, 10800)


class NotifyOutbox:
    """صندوق صادر دائم: enqueue ثم deliver_due دوريًا."""

    def __init__(self, path, delays_s=DEFAULT_DELAYS_S):
        self.path = path
        self.delays_s = tuple(delays_s)
        self._items = self._load()

    # -- تخزين -------------------------------------------------
    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    # سقف الاحتفاظ بالمسلَّمة: أثر تدقيق قصير بلا نمو لا نهائي
    # لملف الصندوق (تدقيق مستخدم جديد 12 ديسمبر).
    KEEP_DELIVERED = 100

    def _prune_delivered(self):
        delivered = [i for i in self._items
                     if i.get("state") == "delivered"]
        excess = len(delivered) - self.KEEP_DELIVERED
        if excess <= 0:
            return
        drop = {id(i) for i in delivered[:excess]}
        self._items = [i for i in self._items
                       if id(i) not in drop]

    def _save(self):
        self._prune_delivered()
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._items, fh, ensure_ascii=False, allow_nan=False)
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    # -- واجهة -------------------------------------------------
    def enqueue(self, event, message, channels, subscriptions=None,
                now=None):
        """أضف إشعارًا للقنوات المشتركة في الحدث؛ أعد عدد المضاف.

        ``subscriptions``: {قناة: مجموعة أحداث}؛ غيابه يعني كل
        القنوات تستقبل كل الأحداث.
        """
        now = time.time() if now is None else now
        added = 0
        for channel in channels:
            if subscriptions is not None:
                allowed = subscriptions.get(channel, ())
                if event not in allowed:
                    continue
            self._items.append({
                "event": event, "message": message,
                "channel": channel, "attempts": 0,
                "next_at": now, "state": "pending",
                "created_at": now,
            })
            added += 1
        if added:
            self._save()
        return added

    def deliver_due(self, deliver, now=None):
        """سلّم المستحق الآن؛ أعد {delivered, retried, dead}.

        ``deliver(channel, message, rich)`` ترجع True عند النجاح.
        المحاولة الغنية أولًا؛ فشلها يعيد نصًا عاديًا في نفس
        المحاولة قبل احتساب الفشل وجدولة الفاصل التالي.
        """
        now = time.time() if now is None else now
        counts = {"delivered": 0, "retried": 0, "dead": 0}
        changed = False
        for item in self._items:
            if item["state"] != "pending" or item["next_at"] > now:
                continue
            changed = True
            ok = False
            for rich in (True, False):
                try:
                    if deliver(item["channel"], item["message"], rich):
                        ok = True
                        break
                except Exception:
                    continue
            if ok:
                item["state"] = "delivered"
                counts["delivered"] += 1
                continue
            item["attempts"] += 1
            if item["attempts"] > len(self.delays_s):
                item["state"] = "dead"
                counts["dead"] += 1
            else:
                item["next_at"] = now + self.delays_s[
                    item["attempts"] - 1]
                counts["retried"] += 1
        if changed:
            self._save()
        return counts

    def pending(self):
        return [i for i in self._items if i["state"] == "pending"]

    def dead_letters(self):
        """رسائل استنفدت جدولها — للمراجعة لا للحذف الصامت."""
        return [i for i in self._items if i["state"] == "dead"]
