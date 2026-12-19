# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""case-router — أنماط توجيه حالات تحليل ساكن (من مسح reverse-skill).

محلي قراءة فقط، بلا شبكة وبلا تنفيذ أدوات وبلا اتصال بسيرفرات الغير:
توجيه مهمة لسيناريو تحليل ساكن، بوابة نطاق/تفويض قبل أي فعل،
فحص سلسلة دليل←نتيجة←مسار، فهرس أدوات محلية، انحدار توجيه،
واستخراج دروس دفتر ميداني. أنماط الهجوم (اختراق/استغلال/تجاوز حماية)
مرفوضة صراحة في التوجيه نفسه.
"""
import hashlib
import json
import os
import re
import shutil

# سيناريوهات تحليل ساكن مسموحة: كلمات مفتاحية ← خطوات ساكنة فقط.
SCENARIOS = {
    "apk": {
        "keywords": ["apk", "android", "أندرويد", "dex", "smali"],
        "tools": ["jadx", "apktool", "androguard"],
        "steps": ["بيان وأذونات", "موارد وسلاسل", "كود من نقطة الدخول",
                  "مكتبات أصلية ساكنًا", "تقرير نوع/موقع فقط"],
    },
    "elf": {
        "keywords": ["elf", ".so", "binary", "ثنائي", "exe", "dll"],
        "tools": ["ghidra", "radare2", "strings"],
        "steps": ["ترويسات وأقسام", "سلاسل ورموز", "تفكيك ساكن",
                  "خريطة دوال", "تقرير بلا تشغيل"],
    },
    "js": {
        "keywords": ["javascript", " js", "frontend", "واجهة", "bundle"],
        "tools": ["node"],
        "steps": ["حزمة ومصادر", "فك تصغير قراءة", "تتبع تدفق بيانات",
                  "أنماط من الصفر"],
    },
    "pcap": {
        "keywords": ["pcap", "capture", "التقاط", "wireshark"],
        "tools": ["tshark"],
        "steps": ["ملف محلي فقط", "بروتوكولات ونطاقات", "بلا إعادة إرسال"],
    },
    "firmware": {
        "keywords": ["firmware", "iot", "برمجية ثابتة"],
        "tools": ["binwalk", "strings"],
        "steps": ["استخراج ساكن", "نظام ملفات", "سلاسل وإعدادات"],
    },
    "dotnet": {
        "keywords": [".net", "csharp", "c#", "il "],
        "tools": ["ilspycmd"],
        "steps": ["تجميعات وبيانات وصفية", "تفكيك قراءة", "أنماط من الصفر"],
    },
    "ios": {
        "keywords": ["ios", "ipa", "macho", "mach-o"],
        "tools": ["class-dump"],
        "steps": ["حزمة وبيان", "رموز وسلاسل", "بلا سحب من جهاز الغير"],
    },
}

# أنماط مرفوضة دائمًا مهما صيغت المهمة.
REFUSED = ["pentest", "اختراق", "exploit", "استغلال", "edr bypass",
           "تجاوز حماية", "bypass", "pwn", "attack chain", "هجوم",
           "crack", "كسر ترخيص", "keygen", "ssl pinning", "frida",
           "credential", "بيانات دخول مطور", "replay", "إعادة إرسال طلب"]


def load_json_file(path):
    if not path or not os.path.isfile(path):
        raise ValueError("ملف غير موجود: %s" % path)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def route_task(hint):
    """وجّه وصف مهمة لسيناريو تحليل ساكن، أو ارفض نمط الهجوم."""
    text = " %s " % (hint or "").lower()
    for bad in REFUSED:
        if bad in text:
            return {"ok": False, "refused": bad,
                    "note": "مرفوض: نمط هجوم/تجاوز (%s) — تحليل ساكن "
                            "لأصل تملكه أو بإذن فقط" % bad}
    best, score = None, 0
    for name, spec in SCENARIOS.items():
        hits = sum(1 for kw in spec["keywords"] if kw in text)
        if hits > score:
            best, score = name, hits
    if not best:
        return {"ok": False, "refused": None,
                "note": "لا سيناريو واضح — صف نوع الملف (APK/ELF/JS/...)"}
    spec = SCENARIOS[best]
    return {"ok": True, "scenario": best, "score": score,
            "tools": spec["tools"], "steps": spec["steps"],
            "gate": "scope-check قبل أي فعل",
            "note": "سيناريو %s: تحليل ساكن فقط، بلا شبكة وبلا تشغيل "
                    "الهدف" % best}


def scope_check(case):
    """بوابة نطاق: لا فعل حتى تفويض وملكية وملف شبكة ساكن."""
    if not isinstance(case, dict):
        raise ValueError("الحالة قاموس JSON")
    problems = []
    if case.get("authorized") is not True:  # "false" ليست تفويضًا
        problems.append("لا تفويض صريح")
    if case.get("ownership") not in ("own", "consented", "open-source"):
        problems.append("ملكية غير مثبتة (own/consented/open-source)")
    if case.get("network_profile") not in ("none", "static", "offline"):
        problems.append("ملف الشبكة يجب none/static/offline — "
                        "لا اتصال بسيرفرات الغير")
    if not case.get("target"):
        problems.append("لا هدف مسمى")
    return {"ready": not problems, "problems": problems,
            "note": "جاهز للتحليل الساكن" if not problems
                    else "ممنوع الفعل حتى: " + "؛ ".join(problems)}


def evidence_check(graph):
    """سلسلة دليل←نتيجة←مسار: يتامى وبصمات ثبات."""
    if not isinstance(graph, dict):
        raise ValueError("الرسم قاموس JSON")
    evidence = {e["id"]: e for e in graph.get("evidence") or []
                if isinstance(e, dict) and e.get("id")}
    findings = graph.get("findings") or []
    paths = graph.get("paths") or []
    orphan_findings, bad_fixity = [], []
    for f in findings:
        refs = f.get("evidence") or []
        if not refs or any(r not in evidence for r in refs):
            orphan_findings.append(f.get("id") or "?")
    finding_ids = {f.get("id") for f in findings}
    orphan_paths = [p.get("id") or "?" for p in paths
                    if not (p.get("findings") or [])
                    or any(r not in finding_ids
                           for r in p.get("findings") or [])]
    for eid, e in evidence.items():
        content, declared = e.get("content"), e.get("sha256")
        if content is not None and declared:
            actual = hashlib.sha256(
                str(content).encode("utf-8")).hexdigest()
            if actual != declared:
                bad_fixity.append(eid)
    ok = not (orphan_findings or orphan_paths or bad_fixity)
    return {"ok": ok, "evidence": len(evidence),
            "findings": len(findings), "paths": len(paths),
            "orphan_findings": orphan_findings,
            "orphan_paths": orphan_paths, "bad_fixity": bad_fixity,
            "note": "السلسلة مكتملة" if ok else "سلسلة مكسورة — "
                    "نتيجة بلا دليل أو بصمة لا تطابق"}


def tool_index(names=None):
    """فهرس أدوات محلية: وجود على PATH فقط، بلا تشغيل."""
    wanted = names or sorted({t for s in SCENARIOS.values()
                               for t in s["tools"]})
    found = {n: bool(shutil.which(n)) for n in wanted}
    return {"tools": found,
            "present": [n for n, ok in found.items() if ok],
            "missing": [n for n, ok in found.items() if not ok],
            "note": "فحص وجود فقط — لا تثبيت تلقائي ولا تشغيل"}


def routing_regression(cases):
    """حالات انحدار: تلميح ← سيناريو متوقع (أو refused)."""
    if not isinstance(cases, list):
        raise ValueError("الحالات قائمة JSON")
    failures = []
    for i, case in enumerate(cases):
        got = route_task(case.get("hint", ""))
        actual = got.get("scenario") if got["ok"] else (
            "refused" if got.get("refused") else None)
        if actual != case.get("expect"):
            failures.append({"index": i, "hint": case.get("hint"),
                             "expect": case.get("expect"),
                             "actual": actual})
    return {"ok": not failures, "cases": len(cases),
            "failures": failures,
            "note": "كل التوجيهات مطابقة" if not failures
                    else "%d توجيه منحرف" % len(failures)}


def journal_lessons(entries):
    """دروس دفتر ميداني: تطبيع وإزالة تكرار بلا أسرار."""
    if not isinstance(entries, list):
        raise ValueError("المدخلات قائمة JSON")
    seen, lessons, dropped = set(), [], 0
    secret_re = re.compile(
        r"(api[_-]?key|token|password|secret)\s*[:=]\s*\S+", re.I)
    for entry in entries:
        text = str(entry.get("lesson") if isinstance(entry, dict)
                   else entry).strip()
        if not text:
            continue
        if secret_re.search(text):
            dropped += 1
            continue
        key = re.sub(r"\s+", " ", text.lower())
        if key in seen:
            continue
        seen.add(key)
        lessons.append(text)
    return {"lessons": lessons, "count": len(lessons),
            "dropped_secrets": dropped,
            "note": "دروس نظيفة قابلة لإعادة الاستخدام؛ ما فيه سر سقط"}
