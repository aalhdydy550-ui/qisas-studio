#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تدقيق دوري لتبعيات بايثون — النمط 4.17.

يفحص ``requirements.txt`` مقابل البيئة المثبّتة فعلًا، بلا شبكة
وبلا قاعدة تنبيهات خارجية:

(أ) كل متطلب مباشر مثبّت بـ``==`` (غير المثبّت يُعلَّم)؛
(ب) الإصدارات المثبتة فعلًا مقابل المطلوبة (عبر importlib.metadata)؛
(ج) حزم مثبّتة ليست في المتطلبات ولا في تبعياتها العابرة (انحراف)؛
(د) تراخيص الحزم المثبّتة من بياناتها (حقل License / تعبير SPDX /
    مصنّفات OSI) مع الإبلاغ عن المجهول.

الخروج 1 عند: متطلب غير مثبّت، أو متطلب غير مثبّت بإصدار، أو
إصدار مثبّت يخالف المطلوب. الانحراف والترخيص المجهول تحذيران
فقط (يُطبعان ولا يُسقطان الفحص) — فبيئة CI تثبّت أدوات خارج
المتطلبات (``pip``، ``numpy``، ``pyyaml``) وتراخيص بعض الحزم
غير معلنة في بياناتها أصلًا.

الاستخدام::

    python -m lib.dep_audit
    python -m lib.dep_audit requirements.txt

مذكرة ربط (T-wire): الأمر ``dep-audit`` في ``studio.py`` يستدعي
``main()`` هنا؛ لا تربط من هذا الملف.
"""

import argparse
from importlib import metadata as importlib_metadata
from pathlib import Path
import re
import sys

# اسم حزمة اختياري بإضافات ومواصفات إصدار، مثل ``mcp[cli]==2.3.0``
# أو ``Pillow>=13`` أو ``numpy``. العلامات البيئية بعد ``;`` تُحذف.
_REQUIREMENT_RE = re.compile(
    r"^\s*([A-Za-z0-9_.\-]+)(?:\[([^\]]*)\])?\s*(.*?)\s*$")
_PINNED_RE = re.compile(r"^==\s*([^\s,;]+)")


def _normalize(name):
    """تطبيع اسم حزمة حسب PEP 503 (حالة + ``-``/``_``/``.`` موحّدة)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_requirements(text):
    """يحلّل نص requirements.txt إلى قائمة متطلبات مباشرة.

    كل عنصر: ``{"name", "extras", "spec", "pinned", "required_version"}``.
    تُتجاهل الأسطر الفارغة والتعليقات وخيارات pip (``-r``، ``--…``).
    """
    requirements = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        line = line.split(";", 1)[0].strip()
        if not line:
            continue
        match = _REQUIREMENT_RE.match(line)
        if not match:
            continue
        name, extras, spec = match.groups()
        pinned = _PINNED_RE.match(spec)
        requirements.append({
            "name": _normalize(name),
            "extras": extras or "",
            "spec": spec,
            "pinned": bool(pinned),
            "required_version": pinned.group(1) if pinned else None,
        })
    return requirements


def _license_of(dist_name):
    """ترخيص حزمة مثبّتة من بياناتها، أو ``"unknown"``.

    الترتيب: تعبير SPDX (PEP 639) ثم مصنّف OSI ثم حقل License
    (أول سطر، مقتطع) — فبعض الحقول نص ترخيص كامل لا اسمًا.
    """
    try:
        info = importlib_metadata.metadata(dist_name)
    except importlib_metadata.PackageNotFoundError:
        return "unknown"
    expression = info.get("License-Expression")
    if expression and expression.strip():
        return expression.strip()
    for classifier in info.get_all("Classifier") or []:
        prefix = "License :: OSI Approved :: "
        if classifier.startswith(prefix):
            return classifier[len(prefix):].strip()
    license_text = info.get("License")
    if license_text and license_text.strip():
        first_line = license_text.strip().splitlines()[0].strip()
        if first_line.upper() != "UNKNOWN":
            return first_line[:80]
    return "unknown"


def _installed_distributions():
    """كل التوزيعات المثبّتة: ``{الاسم المطبّع: الإصدار}``."""
    installed = {}
    for dist in importlib_metadata.distributions():
        name = dist.metadata.get("Name")
        # قد تتكرر الحزمة نفسها في موقعين (مثال: PyYAML في ~/.local
        # وفي حزم النظام)؛ الأول في sys.path هو الفعّال، وهو ما
        # يرجعه importlib.metadata.version() — فلا يُستبدل باللاحق.
        if name and _normalize(name) not in installed:
            installed[_normalize(name)] = dist.version
    return installed


def _transitive_dependencies(names):
    """تبعيات ``names`` العابرة من بيانات Requires-Dist المثبّتة."""
    wanted = set()
    queue = list(names)
    seen = set()
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        try:
            info = importlib_metadata.metadata(name)
        except importlib_metadata.PackageNotFoundError:
            continue
        for raw in info.get_all("Requires-Dist") or []:
            dep = raw.split(";", 1)[0].strip()
            dep = re.split(r"[\s(<>=!~]", dep, 1)[0].strip()
            if dep:
                dep = _normalize(dep)
                if dep not in wanted:
                    wanted.add(dep)
                    queue.append(dep)
    return wanted


def audit(requirements_path="requirements.txt"):
    """يدقّق المتطلبات مقابل البيئة المثبّتة ويرجع تقريرًا (dict).

    مفاتيح التقرير: ``requirements`` (كل متطلب مع حالته)،
    ``unpinned``، ``missing``، ``mismatches``، ``drift``،
    ``licenses`` (كل حزمة مثبّتة → ترخيصها)، ``unknown_licenses``،
    ``problems`` (سطور بشرية لكل مشكلة مسقِطة).
    """
    path = Path(requirements_path)
    requirements = parse_requirements(path.read_text(encoding="utf-8"))
    installed = _installed_distributions()

    report = {
        "requirements": [],
        "unpinned": [],
        "missing": [],
        "mismatches": [],
        "drift": [],
        "licenses": {},
        "unknown_licenses": [],
        "problems": [],
    }

    required_names = set()
    for req in requirements:
        name = req["name"]
        required_names.add(name)
        installed_version = installed.get(name)
        entry = dict(req)
        entry["installed"] = installed_version
        if installed_version is None:
            entry["status"] = "missing"
            report["missing"].append(name)
            report["problems"].append(
                "المتطلب '%s' غير مثبّت (المطلوب %s)"
                % (name, req["spec"] or "أي إصدار"))
        elif not req["pinned"]:
            entry["status"] = "unpinned"
            report["unpinned"].append(name)
            report["problems"].append(
                "المتطلب '%s' غير مثبّت بإصدار (%s) — المثبّت %s"
                % (name, req["spec"] or "بلا مواصفات", installed_version))
        elif installed_version != req["required_version"]:
            entry["status"] = "mismatch"
            report["mismatches"].append({
                "name": name,
                "required": req["required_version"],
                "installed": installed_version,
            })
            report["problems"].append(
                "المتطلب '%s': المطلوب %s لكن المثبّت %s"
                % (name, req["required_version"], installed_version))
        else:
            entry["status"] = "ok"
        report["requirements"].append(entry)

    allowed = required_names | _transitive_dependencies(required_names)
    report["drift"] = sorted(name for name in installed if name not in allowed)

    for name in sorted(installed):
        license_name = _license_of(name)
        report["licenses"][name] = license_name
        if license_name == "unknown":
            report["unknown_licenses"].append(name)
    return report


def main(argv=None):
    """واجهة CLI: ``python -m lib.dep_audit [requirements.txt]``.

    يرجع 0 عند النجاح و1 عند وجود متطلب غير مثبّت / غير مثبّت
    بإصدار / بإصدار مخالف. الانحراف والترخيص المجهول تحذيران فقط.
    """
    parser = argparse.ArgumentParser(
        description="تدقيق تبعيات بايثون مقابل requirements.txt.")
    parser.add_argument("requirements", nargs="?", default="requirements.txt",
                        help="ملف المتطلبات (الافتراضي: requirements.txt)")
    args = parser.parse_args(argv)
    try:
        report = audit(args.requirements)
    except OSError as exc:
        print("dep-audit: خطأ: تعذّر قراءة %s: %s"
              % (args.requirements, exc), file=sys.stderr)
        return 1

    for entry in report["requirements"]:
        status = {
            "ok": "مطابق",
            "unpinned": "غير مثبّت بإصدار",
            "missing": "غير مثبّت",
            "mismatch": "إصدار مخالف",
        }[entry["status"]]
        required = entry["required_version"] or entry["spec"] or "—"
        installed = entry["installed"] or "—"
        license_name = report["licenses"].get(entry["name"], "unknown")
        print("dep-audit: %-18s مطلوب %-10s مثبّت %-10s %-16s ترخيص: %s"
              % (entry["name"], required, installed, status, license_name))
    if report["drift"]:
        print("dep-audit: تحذير: %d حزمة مثبّتة ليست في المتطلبات "
              "ولا تبعياتها: %s"
              % (len(report["drift"]), ", ".join(report["drift"])))
    if report["unknown_licenses"]:
        print("dep-audit: تحذير: %d حزمة بترخيص مجهول في بياناتها: %s"
              % (len(report["unknown_licenses"]),
                 ", ".join(report["unknown_licenses"])))
    if report["problems"]:
        for problem in report["problems"]:
            print("dep-audit: مشكلة: %s" % problem, file=sys.stderr)
        print("dep-audit: %d مشكلة — فشل" % len(report["problems"]),
              file=sys.stderr)
        return 1
    print("dep-audit: كل المتطلبات مثبّتة بإصداراتها (%d متطلبات)"
          % len(report["requirements"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
