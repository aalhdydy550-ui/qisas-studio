# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس روتينات مجدولة (مسح CopilotKit/OpenBot) — من الصفر.

جملة واحدة من إنسان لا يجب أن تجدول أكثر مما قصد:
- أرضية فاصل 15 دقيقة بين تشغيلات الروتين الواحد.
- سقف 20 روتينًا مفعّلًا في وقت واحد.
- 10 إخفاقات متتالية تطفئ الروتين بدل حرق إنفاق النموذج للأبد؛
  نجاح واحد يصفّر العدّاد، وإعادة التفعيل قرار بشري صريح.
الحالة ملف JSON محلي؛ لا جدولة فعلية هنا — الحارس يحكم القبول.
"""
import json
import os
import time

MIN_INTERVAL_MINUTES = 15
MAX_ENABLED = 20
MAX_CONSECUTIVE_FAILURES = 10


class RoutineError(ValueError):
    pass


class RoutineGuard:
    def __init__(self, path):
        self.path = os.path.expanduser(path)
        self.data = {"routines": {}}
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict) and isinstance(
                    loaded.get("routines"), dict):
                self.data = loaded

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    def _enabled_count(self):
        return sum(1 for r in self.data["routines"].values()
                   if r.get("enabled"))

    def add(self, name, interval_minutes, description=""):
        name = str(name or "").strip()
        if not name:
            raise RoutineError("اسم الروتين فارغ")
        if name in self.data["routines"]:
            raise RoutineError("روتين موجود أصلًا: %s" % name)
        interval = int(interval_minutes)
        if interval < MIN_INTERVAL_MINUTES:
            raise RoutineError(
                "الفاصل %d دقيقة دون الأرضية %d — جملة واحدة لا "
                "تجدول أكثر مما قصد صاحبها"
                % (interval, MIN_INTERVAL_MINUTES))
        if self._enabled_count() >= MAX_ENABLED:
            raise RoutineError(
                "سقف الروتينات المفعّلة %d ممتلئ — عطّل واحدًا أولًا"
                % MAX_ENABLED)
        row = {"name": name, "interval_minutes": interval,
               "description": str(description or ""),
               "enabled": True, "consecutive_failures": 0,
               "runs": 0, "created_at": int(time.time())}
        self.data["routines"][name] = row
        self._save()
        return dict(row)

    def list_routines(self):
        return {"routines": [dict(r) for r in
                             self.data["routines"].values()],
                "enabled": self._enabled_count(),
                "max_enabled": MAX_ENABLED,
                "min_interval_minutes": MIN_INTERVAL_MINUTES}

    def record(self, name, ok):
        row = self.data["routines"].get(name)
        if row is None:
            raise RoutineError("روتين مجهول: %s" % name)
        row["runs"] = int(row.get("runs") or 0) + 1
        if ok:
            row["consecutive_failures"] = 0
        else:
            row["consecutive_failures"] = int(
                row.get("consecutive_failures") or 0) + 1
            if row["consecutive_failures"] >= MAX_CONSECUTIVE_FAILURES:
                row["enabled"] = False
                row["auto_disabled"] = True
        self._save()
        return dict(row)

    def set_enabled(self, name, enabled):
        row = self.data["routines"].get(name)
        if row is None:
            raise RoutineError("روتين مجهول: %s" % name)
        if enabled and not row.get("enabled") \
                and self._enabled_count() >= MAX_ENABLED:
            raise RoutineError(
                "سقف الروتينات المفعّلة %d ممتلئ" % MAX_ENABLED)
        row["enabled"] = bool(enabled)
        if enabled:
            # إعادة تفعيل بشرية تصفّر العدّاد — قرار صريح لا انزلاق
            row["consecutive_failures"] = 0
            row.pop("auto_disabled", None)
        self._save()
        return dict(row)
