#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط AlphaCode الدفاعية/الإدارية — من الصفر، على مشروعنا فقط.

المصدر (2026-12-19): منشور فيسبوك عن AlphaCode، وكيل مفتوح المصدر
لمحرك بحث أمني (102 فئة ثغرات، OWASP WSTG، تحليل JS bundles) وإدارة
Hunting: worklist بالأولوية/الأثر، مراحل، تتبع تغطية كل فئة، ربط
اكتشاف باختبارات مرتبطة، حفظ حالة/أدلة واستكمال بلا فقد تقدم،
اكتشاف غير المفحوص والمحجوب وغير الحاسم، ثقة أدلة خماسية، بوابة
تحقق قبل تأكيد الأثر، تصنيف خطورة بضوابط ضد تضخيم غير المؤكد،
تقارير بأدلة ناقصة ونتائج سلبية ومحجوب ومصفوفة تغطية، مولّد تقرير
9 أقسام يرفض الناقص، حد أدنى للفحص لكل فئة، تنفيذ متوازٍ للمستقل،
استرجاع جلسات، وإدارة مخرجات أدوات.

المأخوذ هنا هو طبقة الإدارة والتدقيق فقط، مطبّقة على تدقيق
الاستوديو/الفيديو اليومي (سكربت، إطار افتتاح، كابشن، صوت، مشاهد،
مصغّرة، بيانات نشر، احتفاظ). لا محرك بحث ثغرات ولا أي قدرة هجومية.

المرفوض بالاسم (``REJECTED_ACTIONS`` ويفرضه ``assert_defensive``):
اختبار اختراق أو استغلال ضد أنظمة الغير، fuzzing هجومي، تجاوز
مصادقة، وأي قدرة هجومية عمومًا — دفاعي على مشروعنا فقط.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile

# --- المرفوض بالاسم: لا يُبنى ولا يُشغَّل هنا ---------------------------
REJECTED_ACTIONS = (
    "penetration testing against third-party systems",
    "exploitation of third-party systems",
    "offensive fuzzing",
    "authentication bypass",
    "any offensive capability",
    "اختبار اختراق ضد أنظمة الغير",
    "استغلال أنظمة الغير",
    "تجاوز مصادقة",
)

_REJECTED_MARKERS = (
    "exploit", "pentest", "penetration test", "fuzz", "bypass auth",
    "auth bypass", "brute force", "credential stuffing",
    "اختراق", "استغلال ثغرة", "تجاوز مصادقة", "تجاوز تسجيل الدخول",
)


class OffensiveActionRejected(ValueError):
    """طلب خارج النطاق الدفاعي على مشروعنا."""


class IncompleteReportError(ValueError):
    """التقرير ناقص: يحمل قائمة النواقص في ``missing``."""

    def __init__(self, missing):
        self.missing = list(missing)
        super().__init__("تقرير ناقص: " + "؛ ".join(self.missing))


class VerificationGateError(ValueError):
    """بوابة التحقق لم تُجتز: يحمل النواقص في ``missing``."""

    def __init__(self, missing):
        self.missing = list(missing)
        super().__init__("بوابة التحقق: " + "؛ ".join(self.missing))


def assert_defensive(action):
    """يرفض أي إجراء هجومي بالاسم؛ المسموح تدقيق مشروعنا فقط."""
    if not isinstance(action, str) or not action.strip():
        raise OffensiveActionRejected("نطاق فارغ/غير نصي — لا اعتماد")
    text = action.lower()
    for marker in _REJECTED_MARKERS:
        if marker in text:
            raise OffensiveActionRejected(
                f"مرفوض: {action!r} — دفاعي على مشروعنا فقط، "
                f"والمرفوض يشمل: {'، '.join(REJECTED_ACTIONS[:5])}")
    return True


# --- ثقة الأدلة الخماسية والخطورة المضادة للتضخيم ----------------------
CONFIDENCE = ("confirmed", "strong", "inconclusive", "informational",
              "false_positive")
CONFIDENCE_AR = {
    "confirmed": "مؤكد", "strong": "قوي", "inconclusive": "غير حاسم",
    "informational": "معلوماتي", "false_positive": "إيجابي كاذب",
}
SEVERITY = ("none", "info", "low", "medium", "high", "critical")
# سقف الخطورة حسب الثقة: غير المؤكد لا يُضخَّم أبدًا.
_SEVERITY_CAP = {
    "confirmed": "critical",
    "strong": "medium",        # قوي لكن غير مؤكد: لا high/critical
    "inconclusive": "low",
    "informational": "info",
    "false_positive": "none",
}

OUTCOMES = ("pass", "fail", "blocked", "inconclusive")
# pass = نتيجة سلبية (فحصنا ولم نجد عيبًا) وتُذكر في التقرير صراحة.


def capped_severity(confidence, claimed):
    """خطورة فعلية = الأقل بين المدّعاة وسقف الثقة (ضد التضخيم)."""
    if confidence not in CONFIDENCE:
        raise ValueError(f"ثقة غير معروفة: {confidence!r}")
    if claimed not in SEVERITY:
        raise ValueError(f"خطورة غير معروفة: {claimed!r}")
    return SEVERITY[min(SEVERITY.index(claimed),
                        SEVERITY.index(_SEVERITY_CAP[confidence]))]


# --- فئات تدقيق الاستوديو/الفيديو وحدّها الأدنى ------------------------
# كل فئة: حد أدنى لعدد الفحوص المنفذة قبل قبول التقرير، وقائمة فحوصها.
CATEGORIES = {
    "script_gate": {"label": "بوابة السكربت", "min_checks": 3, "checks": (
        "hook_words", "second_hit_5s", "no_background_before_10s")},
    "opening_frame": {"label": "إطار الافتتاح", "min_checks": 2, "checks": (
        "big_stakes_element", "close_face")},
    "captions": {"label": "الكابشن", "min_checks": 3, "checks": (
        "phrase_sync", "below_picture_only", "readability")},
    "audio": {"label": "الصوت", "min_checks": 2, "checks": (
        "narrator_original_or_fallback", "music_level")},
    "scenes": {"label": "المشاهد", "min_checks": 2, "checks": (
        "scene_event_match", "scene_voice_sync")},
    "thumbnail_meta": {"label": "المصغّرة والبيانات", "min_checks": 2,
                       "checks": ("thumbnail_hook", "title_no_part_number")},
    "publish": {"label": "جاهزية النشر", "min_checks": 2, "checks": (
        "previous_video_analysed", "open_question_first_comment")},
    "retention": {"label": "الاحتفاظ", "min_checks": 1, "checks": (
        "retention_vs_previous",)},
}
PHASES = ("plan", "check", "verify", "report")


def _check_category(category):
    if category not in CATEGORIES:
        raise ValueError(f"فئة غير معروفة: {category!r}")


# --- إدارة مخرجات الأدوات ----------------------------------------------
def ingest_tool_output(name, text, max_chars=2000):
    """يلخّص مخرجات أداة: بصمة وعدد أسطر ومقتطف مقصوص، لا الخام كله."""
    if isinstance(max_chars, bool) or type(max_chars) not in (int, float) or not math.isfinite(max_chars) or max_chars < 0:
        raise ValueError("max_chars must be finite and non-negative")
    max_chars = int(max_chars)
    raw = text if isinstance(text, str) else ""
    return {
        "tool": str(name),
        "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16],
        "chars": len(raw),
        "lines": (raw.count("\n") + (0 if raw.endswith("\n") else 1)
                  if raw else 0),
        "excerpt": raw[:max_chars],
        "truncated": len(raw) > max_chars,
    }


# --- جلسة تدقيق قابلة للاستكمال -----------------------------------------
class AuditSession:
    """حالة تدقيق واحدة: worklist ونتائج وأدلة، تُحفظ وتُستكمل.

    الحالة كلها dict قابلة لـJSON؛ ``save`` كتابة ذرّية و``load``
    استرجاع جلسة بلا فقد تقدم (غير المفحوص يبقى ظاهرًا بعد الاسترجاع).
    """

    def __init__(self, scope, target="studio"):
        assert_defensive(scope)
        self.state = {
            "scope": str(scope), "target": str(target),
            "worklist": [],       # بنود: id/category/check/priority/impact/phase/deps
            "results": {},        # "category:check" -> نتيجة
            "findings": [],       # اكتشافات مرتبطة باختبارات
            "tool_outputs": [],
            "seq": 0,
        }

    # -- worklist بالأولوية/الأثر والمراحل --
    def add_work(self, category, check, priority=3, impact=3,
                 phase="check", deps=()):
        _check_category(category)
        if phase not in PHASES:
            raise ValueError(f"مرحلة غير معروفة: {phase!r}")
        for name, value in (("priority", priority), ("impact", impact)):
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
                raise ValueError(f"{name} عدد صحيح بين 1 و5: {value!r}")
        self.state["seq"] += 1
        item = {"id": self.state["seq"], "category": category,
                "check": str(check), "priority": int(priority),
                "impact": int(impact), "phase": phase,
                "deps": [d for d in deps if isinstance(d, int) and not isinstance(d, bool)]}
        self.state["worklist"].append(item)
        return item["id"]

    def seed_all_categories(self, priority=3, impact=3):
        """بند لكل فحص معروف في كل فئة (الحد الأدنى يصبح قابلًا للقياس)."""
        ids = []
        for category, spec in CATEGORIES.items():
            for check in spec["checks"]:
                ids.append(self.add_work(category, check,
                                         priority=priority, impact=impact))
        return ids

    def _key(self, category, check):
        return f"{category}:{check}"

    def record(self, category, check, outcome, evidence="",
               confidence="informational", claimed_severity="info",
               reason="", related_tests=()):
        """تسجيل نتيجة فحص: pass سلبي، fail عيب، blocked، inconclusive."""
        _check_category(category)
        if outcome not in OUTCOMES:
            raise ValueError(f"نتيجة غير معروفة: {outcome!r}")
        if confidence not in CONFIDENCE:
            raise ValueError(f"ثقة غير معروفة: {confidence!r}")
        result = {
            "category": category, "check": str(check), "outcome": outcome,
            "evidence": str(evidence or ""), "confidence": confidence,
            "claimed_severity": claimed_severity,
            "severity": capped_severity(confidence, claimed_severity),
            "reason": str(reason or ""),
            "related_tests": [str(t) for t in related_tests],
        }
        self.state["results"][self._key(category, check)] = result
        return result

    def add_finding(self, title, category, confidence="inconclusive",
                    claimed_severity="low", evidence=(), related_tests=()):
        """اكتشاف مرتبط باختبارات مرتبطة؛ لا يُؤكَّد إلا عبر البوابة."""
        _check_category(category)
        if confidence not in CONFIDENCE:
            raise ValueError(f"ثقة غير معروفة: {confidence!r}")
        self.state["seq"] += 1
        finding = {
            "id": self.state["seq"], "title": str(title),
            "category": category, "confidence": confidence,
            "claimed_severity": claimed_severity,
            "severity": capped_severity(confidence, claimed_severity),
            "evidence": [str(e) for e in evidence if str(e).strip()],
            "related_tests": [str(t) for t in related_tests],
            "rechecked": False, "confirmed": False,
        }
        self.state["findings"].append(finding)
        return finding["id"]

    def _finding(self, finding_id):
        for finding in self.state["findings"]:
            if finding["id"] == finding_id:
                return finding
        raise KeyError(f"اكتشاف غير موجود: {finding_id}")

    def link_tests(self, finding_id, tests):
        """ربط اكتشاف باختبارات مرتبطة (بلا تكرار)."""
        finding = self._finding(finding_id)
        for test in tests:
            if str(test) not in finding["related_tests"]:
                finding["related_tests"].append(str(test))
        return finding["related_tests"]

    # -- بوابة التحقق قبل تأكيد عيب/أثر/إصلاح --
    def verification_gate(self, finding_id):
        """(ok, missing): تأكيد الأثر يحتاج دليلًا واختبارًا وإعادة فحص."""
        finding = self._finding(finding_id)
        missing = []
        if finding["confidence"] not in ("confirmed", "strong"):
            missing.append("الثقة غير كافية للتأكيد "
                           f"({CONFIDENCE_AR[finding['confidence']]})")
        if not finding["evidence"]:
            missing.append("لا دليل مرفق")
        if not finding["related_tests"]:
            missing.append("لا اختبار مرتبط يثبت العيب/الإصلاح")
        if not finding["rechecked"]:
            missing.append("لم يُعاد الفحص مستقلًا بعد الاكتشاف")
        return (not missing, missing)

    def recheck(self, finding_id, evidence=""):
        finding = self._finding(finding_id)
        finding["rechecked"] = True
        if str(evidence).strip():
            finding["evidence"].append(str(evidence))
        return finding

    def confirm_finding(self, finding_id):
        """تأكيد عيب/أثر: يرفض إن لم تُجتز بوابة التحقق."""
        ok, missing = self.verification_gate(finding_id)
        if not ok:
            raise VerificationGateError(missing)
        finding = self._finding(finding_id)
        finding["confirmed"] = True
        finding["confidence"] = "confirmed"
        finding["severity"] = capped_severity(
            "confirmed", finding["claimed_severity"])
        return finding

    def attach_tool_output(self, name, text, max_chars=2000):
        summary = ingest_tool_output(name, text, max_chars=max_chars)
        self.state["tool_outputs"].append(summary)
        return summary

    # -- اكتشاف غير المفحوص والمحجوب وغير الحاسم --
    def unchecked(self):
        done = set(self.state["results"])
        return [item for item in self.state["worklist"]
                if self._key(item["category"], item["check"]) not in done]

    def by_outcome(self, outcome):
        return [r for r in self.state["results"].values()
                if r["outcome"] == outcome]

    def ordered_worklist(self):
        """غير المفحوص أولًا، مرتبًا مرحلة ثم أولوية×أثر تنازليًا."""
        phase_rank = {phase: i for i, phase in enumerate(PHASES)}
        return sorted(
            self.unchecked(),
            key=lambda it: (phase_rank[it["phase"]],
                            -(it["priority"] * it["impact"]), it["id"]))

    def parallel_batches(self):
        """دفعات تنفيذ متوازٍ: المستقل معًا، والتابع بعد اعتماده.

        الاعتماد على بند منجز أصلًا لا يحجب؛ والدورة في الاعتمادات
        تُرفض بدل تعليق صامت.
        """
        pending = {it["id"]: it for it in self.unchecked()}
        batches, placed = [], set()
        while pending:
            ready = [it for it in pending.values()
                     if all(d not in pending or d in placed
                            for d in it["deps"])]
            if not ready:
                raise ValueError("دورة في اعتمادات الـworklist")
            ready.sort(key=lambda it: (-(it["priority"] * it["impact"]),
                                       it["id"]))
            batches.append([it["id"] for it in ready])
            placed.update(it["id"] for it in ready)
            for it in ready:
                del pending[it["id"]]
        return batches

    # -- مصفوفة التغطية والحد الأدنى لكل فئة --
    def coverage_matrix(self):
        matrix = {}
        for category, spec in CATEGORIES.items():
            results = [r for r in self.state["results"].values()
                       if r["category"] == category]
            executed = [r for r in results if r["outcome"] != "blocked"]
            matrix[category] = {
                "label": spec["label"], "min_checks": spec["min_checks"],
                "known_checks": len(spec["checks"]),
                "executed": len(executed),
                "pass": sum(r["outcome"] == "pass" for r in results),
                "fail": sum(r["outcome"] == "fail" for r in results),
                "blocked": sum(r["outcome"] == "blocked" for r in results),
                "inconclusive": sum(r["outcome"] == "inconclusive"
                                     for r in results),
                "unchecked": [c for c in spec["checks"]
                              if self._key(category, c)
                              not in self.state["results"]],
                "min_met": len(executed) >= spec["min_checks"],
            }
        return matrix

    def missing_evidence(self):
        """عيوب/اكتشافات بلا دليل — تُذكر في التقرير وتمنع التأكيد."""
        gaps = [f"{r['category']}:{r['check']}"
                for r in self.state["results"].values()
                if r["outcome"] == "fail" and not r["evidence"].strip()]
        gaps += [f"finding#{f['id']} {f['title']}"
                 for f in self.state["findings"] if not f["evidence"]]
        return gaps

    # -- حفظ/استرجاع جلسة بلا فقد تقدم --
    def save(self, path):
        directory = os.path.dirname(os.path.abspath(path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self.state, handle, ensure_ascii=False, indent=1, allow_nan=False)
            os.replace(tmp, path)  # ذرّي: لا حالة نصف مكتوبة
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
        return path

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as handle:
            state = json.load(handle)
        if not isinstance(state, dict):
            raise ValueError("حالة جلسة غير صالحة")
        for key in ("scope", "worklist", "results", "findings"):
            if key not in state:
                raise ValueError("حالة جلسة ناقصة: %s" % key)
        for finding in state.get("findings") or []:
            if not isinstance(finding, dict) or finding.get("confidence") not in CONFIDENCE:
                raise ValueError("اكتشاف بثقة غير معروفة في الحالة المحملة")
        session = cls(state.get("scope", ""), state.get("target", "studio"))
        merged = dict(session.state); merged.update(state)
        session.state = merged
        return session

    # -- تقرير 9 أقسام يرفض الناقص --
    def report_gaps(self):
        gaps = []
        if not self.state["scope"].strip():
            gaps.append("النطاق غير مذكور")
        for category, row in self.coverage_matrix().items():
            if not row["min_met"]:
                gaps.append(f"فئة {row['label']} تحت الحد الأدنى "
                            f"({row['executed']}/{row['min_checks']})")
        for gap in self.missing_evidence():
            gaps.append(f"دليل ناقص: {gap}")
        for result in self.by_outcome("blocked"):
            if not result["reason"].strip():
                gaps.append("محجوب بلا سبب: "
                            f"{result['category']}:{result['check']}")
        for finding in self.state["findings"]:
            if finding["confirmed"]:
                ok, missing = self.verification_gate(finding["id"])
                if not ok:
                    gaps.append(f"مؤكد بلا بوابة تحقق #{finding['id']}: "
                                + "؛ ".join(missing))
        return gaps

    def build_report(self):
        """تقرير 9 أقسام؛ يرفض الناقص بـIncompleteReportError."""
        gaps = self.report_gaps()
        if gaps:
            raise IncompleteReportError(gaps)
        matrix = self.coverage_matrix()
        confirmed = [f for f in self.state["findings"] if f["confirmed"]]
        unconfirmed = [f for f in self.state["findings"]
                       if not f["confirmed"]
                       and f["confidence"] != "false_positive"]
        return {
            "1_scope": {"scope": self.state["scope"],
                        "target": self.state["target"],
                        "defensive_only": True},
            "2_worklist": {"total": len(self.state["worklist"]),
                           "remaining": [it["id"]
                                         for it in self.ordered_worklist()]},
            "3_coverage_matrix": matrix,
            "4_confirmed_findings": confirmed,
            "5_unconfirmed": unconfirmed,
            "6_negative_results": self.by_outcome("pass"),
            "7_blocked_and_inconclusive": {
                "blocked": self.by_outcome("blocked"),
                "inconclusive": self.by_outcome("inconclusive")},
            "8_missing_evidence": self.missing_evidence(),
            "9_next_steps": {
                "unchecked": [f"{it['category']}:{it['check']}"
                              for it in self.unchecked()],
                "parallel_batches": self.parallel_batches(),
                "resumable": True},
        }


# --- خطة الوصل في daily ---------------------------------------------------
def daily_audit_plan(slot="", title="", previous_analysed=False):
    """خطة تدقيق فيديو اليوم لوصلها في daily قبل النشر.

    ترجع dict جاهزًا: جلسة مهيأة بكل الفئات، worklist مرتبة
    بالأولوية/الأثر، دفعات متوازية للمستقل، ومصفوفة تغطية بحد أدنى
    لكل فئة. الأولوية أعلى لما يوقف النشر (بوابة سكربت/إطار افتتاح/
    نشر) وأقل للاحتفاظ (قياس لاحق). لا تنشر ولا تعدّل شيئًا بنفسها؛
    daily يسجّل النتائج على ``session`` ثم يطلب ``build_report`` —
    وتقرير ناقص يعني لا تأكيد عيب/إصلاح ولا إغلاق تدقيق.
    """
    session = AuditSession(
        scope=f"تدقيق فيديو يومي {slot} {title}".strip(), target="daily")
    weights = {"script_gate": (5, 5), "opening_frame": (5, 4),
               "publish": (5, 4), "captions": (4, 4), "audio": (4, 3),
               "scenes": (4, 4), "thumbnail_meta": (3, 3),
               "retention": (2, 3)}
    for category, spec in CATEGORIES.items():
        priority, impact = weights[category]
        for check in spec["checks"]:
            session.add_work(category, check, priority=priority,
                             impact=impact)
    if previous_analysed:
        session.record("publish", "previous_video_analysed", "pass",
                       evidence="حُلّل فيديو الأمس قبل إنتاج اليوم",
                       confidence="strong")
    return {
        "session": session,
        "worklist": session.ordered_worklist(),
        "parallel_batches": session.parallel_batches(),
        "coverage_matrix": session.coverage_matrix(),
        "report_gaps": session.report_gaps(),
        "defensive_only": True,
        "rejected": REJECTED_ACTIONS,
    }
