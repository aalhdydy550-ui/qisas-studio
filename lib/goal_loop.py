# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حلقة هدف بمعايير قبول مقاسة — أنماط DevEco Code من الصفر.

البديل الأصلي عن أنماط Plan+Build وGoal والتحقق في DevEco Code
(Huawei، لا نسخة Linux واشتراك/حساب خارجي): عقد هدف واحد بملف
JSON محلي، بلا شبكة وبلا تنفيذ أوامر وبلا نموذج خارجي.

- Plan: ``init`` يكتب الهدف ومعايير قبول رقمية (اسم:عامل:قيمة)
  وقواعد إيقاف (أقصى محاولات، ركود بلا تحسّن، موعد نهائي).
- Build: لا محاولة قبل ``approve`` بشري يربط بصمة المعايير؛
  تغيير أي معيار بعد الاعتماد يُبطل الاعتماد ويرجع للحالة
  «مخطط» (فشل مغلق، كنمط stage-gate).
- Verify: كل ``attempt`` يسجل قيمًا مقاسة بمصدرها (evidence)
  ويحسب لكل معيار: تحقق/الفجوة/نسبة التقدم نحو الهدف من خط
  الأساس — الحكم محسوب من الأرقام لا مروي، ومعيار بلا قياس
  «غير مقاس» لا يُحسب محققًا أبدًا.
- Goal: ``verdict`` يحسم: محقق (الكل) / متوقف (محاولات/ركود/
  موعد) / جارٍ مع الفعل التالي. محاولة بعد إيقاف تُرفض؛
  ``reopen`` بشري بسبب مكتوب وحده يعيد الفتح.

الوقت يُحقن (epoch) في كل عملية فالحكم حتمي قابل للاختبار.
"""
import hashlib
import json
import os

OPS = (">=", "<=", "==")
MAX_ATTEMPTS_CAP = 1000


class GoalError(ValueError):
    pass


def _num(value, what):
    if isinstance(value, bool) or type(value) not in (int, float):
        raise GoalError("%s رقم: %r" % (what, value))
    return float(value)


def parse_criterion(text):
    """«مشتركون:>=:1000» أو «احتفاظ:>=:30:%» → dict معيار."""
    parts = [p.strip() for p in str(text).split(":")]
    if len(parts) not in (3, 4) or not parts[0]:
        raise GoalError(
            "المعيار بصيغة اسم:عامل:قيمة[:وحدة]: %r" % text)
    name, op = parts[0], parts[1]
    if op not in OPS:
        raise GoalError("عامل المعيار واحد من %s: %r"
                        % ("/".join(OPS), op))
    try:
        target = float(parts[2])
    except ValueError:
        raise GoalError("قيمة المعيار رقم: %r" % parts[2])
    return {"name": name, "op": op, "target": target,
            "unit": parts[3] if len(parts) == 4 else ""}


def _met(criterion, value):
    if value is None:
        return False
    op, target = criterion["op"], criterion["target"]
    if op == ">=":
        return value >= target
    if op == "<=":
        return value <= target
    return value == target


def _progress(criterion, baseline, value):
    """نسبة التقدم 0..100 من خط الأساس نحو الهدف (محسوبة)."""
    if value is None:
        return None
    if _met(criterion, value):
        return 100.0
    if baseline is None:
        return 0.0
    span = criterion["target"] - baseline
    if span == 0:
        return 0.0
    pct = (value - baseline) / span * 100.0
    return round(max(0.0, min(100.0, pct)), 1)


class GoalLoop:
    def __init__(self, path):
        self.path = os.path.expanduser(path)
        self.data = None
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if not isinstance(loaded, dict) \
                    or "criteria" not in loaded:
                raise GoalError("ملف هدف تالف: %s" % self.path)
            self.data = loaded

    # -- داخلي --------------------------------------------------
    def _require(self):
        if self.data is None:
            raise GoalError("لا هدف بعد — ابدأ بـinit")

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    def _fingerprint(self):
        blob = json.dumps(
            {"title": self.data["title"],
             "criteria": self.data["criteria"],
             "max_attempts": self.data["max_attempts"],
             "plateau": self.data["plateau"],
             "deadline": self.data["deadline"]},
            ensure_ascii=False, sort_keys=True, allow_nan=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    # -- Plan ----------------------------------------------------
    def init(self, title, criteria, now, max_attempts=10,
             plateau=3, deadline=None, baseline=None):
        if self.data is not None:
            raise GoalError(
                "هدف قائم أصلًا في هذا الملف — ملف جديد لهدف جديد")
        if not str(title).strip():
            raise GoalError("عنوان الهدف مطلوب")
        parsed = [parse_criterion(c) if isinstance(c, str) else c
                  for c in criteria]
        if not parsed:
            raise GoalError("معيار قبول واحد على الأقل")
        names = [c["name"] for c in parsed]
        if len(set(names)) != len(names):
            raise GoalError("أسماء المعايير مكررة: %s" % names)
        max_attempts = int(max_attempts)
        plateau = int(plateau)
        if not 1 <= max_attempts <= MAX_ATTEMPTS_CAP:
            raise GoalError("أقصى محاولات بين 1 و%d"
                            % MAX_ATTEMPTS_CAP)
        if plateau < 1:
            raise GoalError("حد الركود 1 على الأقل")
        base = {}
        for name, value in (baseline or {}).items():
            if name not in names:
                raise GoalError("خط أساس لمعيار مجهول: %s" % name)
            base[name] = _num(value, "خط أساس %s" % name)
        self.data = {
            "title": str(title).strip(), "criteria": parsed,
            "baseline": base, "max_attempts": max_attempts,
            "plateau": plateau,
            "deadline": float(deadline) if deadline else None,
            "status": "planned", "approved_fingerprint": None,
            "attempts": [], "reopens": [],
            "created_at": float(now),
        }
        self._save()
        return self.show(now)

    def amend_criterion(self, criterion, now):
        """تعديل/إضافة معيار — يُبطل أي اعتماد قائم."""
        self._require()
        parsed = parse_criterion(criterion) \
            if isinstance(criterion, str) else criterion
        names = [c["name"] for c in self.data["criteria"]]
        if parsed["name"] in names:
            self.data["criteria"][names.index(parsed["name"])] = parsed
        else:
            self.data["criteria"].append(parsed)
        if self.data["status"] != "planned":
            self.data["status"] = "planned"
            self.data["approved_fingerprint"] = None
        self._save()
        return self.show(now)

    def approve(self, now, by=""):
        self._require()
        self.data["status"] = "building"
        self.data["approved_fingerprint"] = self._fingerprint()
        self.data["approved_at"] = float(now)
        self.data["approved_by"] = str(by)
        self._save()
        return self.show(now)

    # -- Build + Verify ------------------------------------------
    def attempt(self, values, now, note="", evidence=""):
        self._require()
        verdict = self.verdict(now)
        if self.data["status"] == "planned":
            raise GoalError(
                "لا محاولة قبل اعتماد الخطة (approve) — Plan قبل Build")
        if verdict["state"] in ("achieved", "stopped"):
            raise GoalError(
                "الهدف %s — لا محاولة جديدة إلا بـreopen بسبب مكتوب"
                % verdict["state_ar"])
        names = {c["name"] for c in self.data["criteria"]}
        measured = {}
        for name, value in (values or {}).items():
            if name not in names:
                raise GoalError("قيمة لمعيار مجهول: %s" % name)
            measured[name] = _num(value, "قيمة %s" % name)
        if not measured:
            raise GoalError("محاولة بلا أي قيمة مقاسة مرفوضة")
        if not str(evidence).strip():
            raise GoalError(
                "مصدر القياس (evidence) مطلوب — رقم بلا مصدر لا يُقبل")
        entry = {"at": float(now), "values": measured,
                 "note": str(note), "evidence": str(evidence)}
        self.data["attempts"].append(entry)
        self._save()
        return self.verdict(now)

    def reopen(self, now, reason, extra_attempts=0):
        self._require()
        if not str(reason).strip():
            raise GoalError("إعادة الفتح بسبب مكتوب فقط")
        if extra_attempts:
            self.data["max_attempts"] += int(extra_attempts)
        self.data["reopens"].append(
            {"at": float(now), "reason": str(reason),
             "extra_attempts": int(extra_attempts)})
        self.data["status"] = "building"
        self.data["approved_fingerprint"] = self._fingerprint()
        self._save()
        return self.verdict(now)

    # -- الحكم ---------------------------------------------------
    def _latest_values(self):
        latest = {}
        for entry in self.data["attempts"]:
            latest.update(entry["values"])
        return latest

    def _score(self, values):
        """مجموع نسب تقدم المعايير المقاسة — لكشف الركود."""
        total = 0.0
        for c in self.data["criteria"]:
            pct = _progress(c, self.data["baseline"].get(c["name"]),
                            values.get(c["name"]))
            total += pct or 0.0
        return total

    def verdict(self, now):
        self._require()
        latest = self._latest_values()
        rows = []
        for c in self.data["criteria"]:
            value = latest.get(c["name"])
            rows.append({
                "name": c["name"], "op": c["op"],
                "target": c["target"], "unit": c["unit"],
                "value": value, "met": _met(c, value),
                "measured": value is not None,
                "gap": (None if value is None else
                        round(c["target"] - value, 6)),
                "progress_pct": _progress(
                    c, self.data["baseline"].get(c["name"]), value),
            })
        attempts = len(self.data["attempts"])
        all_met = all(r["met"] for r in rows)
        # ركود: آخر plateau محاولة بلا أي تحسّن في مجموع التقدم
        plateau_hit = False
        if attempts > self.data["plateau"]:
            scores, running = [], {}
            for entry in self.data["attempts"]:
                running.update(entry["values"])
                scores.append(self._score(dict(running)))
            window = scores[-self.data["plateau"]:]
            plateau_hit = max(window) <= scores[
                -self.data["plateau"] - 1]
        if all_met and attempts:
            state, state_ar = "achieved", "محقق"
            next_ar = "أغلق الهدف ووثّق النتيجة بمصدرها"
        elif self.data["status"] == "planned":
            state, state_ar = "planned", "مخطط بلا اعتماد"
            next_ar = "راجع المعايير ثم approve قبل أي محاولة"
        elif attempts >= self.data["max_attempts"]:
            state, state_ar = "stopped", "متوقف: نفدت المحاولات"
            next_ar = "قرار بشري: reopen بسبب مكتوب أو إغلاق الهدف"
        elif plateau_hit:
            state, state_ar = "stopped", "متوقف: ركود بلا تحسّن"
            next_ar = "غيّر الطريقة جذريًا أو أغلق — تكرار نفس المحاولة لا يفيد"
        elif self.data["deadline"] and float(now) > self.data["deadline"]:
            state, state_ar = "stopped", "متوقف: فات الموعد النهائي"
            next_ar = "قرار بشري: موعد جديد بـreopen أو إغلاق الهدف"
        else:
            state, state_ar = "in_progress", "جارٍ"
            unmet = [r["name"] for r in rows if not r["met"]]
            next_ar = "محاولة تالية تستهدف: %s" % "، ".join(unmet)
        return {
            "title": self.data["title"], "state": state,
            "state_ar": state_ar, "criteria": rows,
            "attempts": attempts,
            "attempts_left": max(
                0, self.data["max_attempts"] - attempts),
            "next_ar": next_ar,
        }

    def show(self, now):
        self._require()
        result = self.verdict(now)
        result.update({
            "status": self.data["status"],
            "max_attempts": self.data["max_attempts"],
            "plateau": self.data["plateau"],
            "deadline": self.data["deadline"],
            "baseline": self.data["baseline"],
            "history": self.data["attempts"],
            "reopens": self.data["reopens"],
        })
        return result
