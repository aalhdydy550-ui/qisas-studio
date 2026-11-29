#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تحقق ذاتي من ملفات سير عمل GitHub Actions — النمط 4.14.

يفحص ملفات workflow ويرفض:

(أ) أي مهمة تشغّل سكربتًا من المستودع (مسار نسبي ``.py``/``.sh``، أو
    ``python -m <وحدة من المستودع>``) دون أن تسبقها خطوة
    ``actions/checkout`` في المهمة نفسها — فبلا checkout لا وجود
    لملفات المستودع أصلًا على العدّاء، والخطوة تفشل أو، أسوأ،
    تشغّل شيئًا آخر بالاسم نفسه.

(ب) أي مفتاح YAML مكرر في الملف. PyYAML يظلّل المكرر بصمت عند
    التحميل العادي (الأخير يفوز بلا أي تحذير)، فالكشف هنا بمحمّل
    مخصّص مبني على ``yaml.compose`` يفحص عقد الـmapping نفسها
    ويسجّل كل مفتاح يتكرر داخل mapping واحد، مع رقم سطره.

بلا شبكة. الاستخدام::

    python -m lib.workflow_check .github/workflows/ci.yml
    python -m lib.workflow_check            # كل ملفات .github/workflows/

مذكرة ربط (T-wire): الأمر ``workflow-check`` في ``studio.py`` يستدعي
``main()`` هنا؛ لا تربط من هذا الملف.
"""

import argparse
from pathlib import Path
import re
import sys

import yaml

# مسار نسبي ينتهي بـ .py أو .sh — مثل ``script.py`` أو ``./deploy.sh``
# أو ``lib/check.py``. لا يطابق الروابط (``https://…/x.py``) ولا الرايات
# (``--config.py``) بفضل lookbehind.
_SCRIPT_TOKEN_RE = re.compile(
    r"(?<![\w/.:-])"
    r"(?:\./)?"
    r"(?:[A-Za-z0-9_.\-]+/)*"
    r"[A-Za-z0-9_.\-]+\.(?:py|sh)\b"
)

# ``python -m lib.foo`` / ``python3 -m studio`` — وحدة تُشغَّل كسكربت.
_MODULE_RUN_RE = re.compile(r"\bpython3?\s+(?:-\S+\s+)*-m\s+([A-Za-z_][\w.]*)")

_CHECKOUT_PREFIX = "actions/checkout"


def _repo_root_for(workflow_path):
    """جذر المستودع لملف workflow: أول سلف يحمل ``requirements.txt``.

    يبدأ من ملف الـworkflow نفسه ثم من دليل العمل الحالي؛ إن لم
    يوجد أي علامة يُرجع دليل العمل الحالي. الجذر لازم لتمييز
    ``python -m lib.x`` (وحدة من المستودع) عن ``python -m unittest``
    (مكتبة قياسية) بفحص وجود الملف المقابل.
    """
    starts = [Path(workflow_path).resolve(), Path.cwd()]
    for start in starts:
        node = start if start.is_dir() else start.parent
        for parent in [node, *node.parents]:
            if (parent / "requirements.txt").is_file() or (parent / ".git").exists():
                return parent
    return Path.cwd()


def _module_is_repo_script(module, repo_root):
    """هل ``-m <module>`` وحدة من المستودع (ملفها موجود في الجذر)؟"""
    parts = module.split(".")
    candidates = (
        repo_root.joinpath(*parts).with_suffix(".py"),
        repo_root.joinpath(*parts, "__main__.py"),
    )
    return any(candidate.is_file() for candidate in candidates)


def _script_refs(run_text, repo_root):
    """كل مراجع سكربتات المستودع في نص ``run:`` (مرتبة، بلا تكرار)."""
    refs = []
    for match in _SCRIPT_TOKEN_RE.finditer(run_text):
        ref = match.group(0)
        if ref not in refs:
            refs.append(ref)
    for match in _MODULE_RUN_RE.finditer(run_text):
        module = match.group(1)
        if _module_is_repo_script(module, repo_root):
            ref = "python -m %s" % module
            if ref not in refs:
                refs.append(ref)
    return refs


def _check_duplicate_keys(node, source, errors):
    """يمشي شجرة عقد ``yaml.compose`` ويسجّل مفاتيح الـmapping المكررة."""
    if isinstance(node, yaml.MappingNode):
        seen = {}
        for key_node, value_node in node.value:
            if isinstance(key_node, yaml.ScalarNode):
                key = key_node.value
                # مفتاح الدمج ``<<:`` قد يتكرر شرعًا؛ ليس مفتاحًا عاديًا.
                if key != "<<":
                    if key in seen:
                        errors.append(
                            "%s:%d: مفتاح YAML مكرر: '%s' "
                            "(الأول في السطر %d — PyYAML يظلّل "
                            "المكرر بصمت)"
                            % (source, key_node.start_mark.line + 1, key,
                               seen[key] + 1)
                        )
                    else:
                        seen[key] = key_node.start_mark.line
            _check_duplicate_keys(value_node, source, errors)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            _check_duplicate_keys(item, source, errors)


def _check_jobs(data, source, repo_root, errors):
    """يرفض مهمة تشغّل سكربت مستودع بلا ``actions/checkout`` قبلها."""
    jobs = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(jobs, dict):
        return
    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        steps = job.get("steps")
        if not isinstance(steps, list):
            continue
        has_checkout = any(
            isinstance(step, dict)
            and str(step.get("uses", "")).startswith(_CHECKOUT_PREFIX)
            for step in steps
        )
        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                continue
            run_text = step.get("run")
            if not isinstance(run_text, str):
                continue
            refs = _script_refs(run_text, repo_root)
            if refs and not has_checkout:
                label = step.get("name") or ("الخطوة %d" % (index + 1))
                errors.append(
                    "%s: المهمة '%s' — %s تشغّل سكربتًا من المستودع "
                    "(%s) دون خطوة actions/checkout في المهمة نفسها"
                    % (source, job_name, label, ", ".join(refs))
                )


def check_workflows(paths):
    """يفحص ملفات workflow ويرجع قائمة أخطاء (فارغة = ناجح).

    ``paths``: مسارات ملفات ``.yml``/``.yaml`` (str أو Path).
    """
    errors = []
    for raw_path in paths:
        path = Path(raw_path)
        source = str(path)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append("%s: تعذّر قراءة الملف: %s" % (source, exc))
            continue
        try:
            root = yaml.compose(text)
        except yaml.YAMLError as exc:
            errors.append("%s: تعذّر تحليل YAML: %s" % (source, exc))
            continue
        if root is not None:
            _check_duplicate_keys(root, source, errors)
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            errors.append("%s: تعذّر تحليل YAML: %s" % (source, exc))
            continue
        _check_jobs(data, source, _repo_root_for(path), errors)
    return errors


def _default_workflow_paths():
    workflows_dir = Path(".github/workflows")
    if not workflows_dir.is_dir():
        return []
    paths = sorted(workflows_dir.glob("*.yml"))
    paths += sorted(workflows_dir.glob("*.yaml"))
    return paths


def main(argv=None):
    """واجهة CLI: ``python -m lib.workflow_check [ملفات…]``.

    بلا مسارات يفحص كل ملفات ``.github/workflows/``. يرجع 0 عند
    النجاح و1 عند وجود أي خطأ.
    """
    parser = argparse.ArgumentParser(
        description="تحقق ذاتي من ملفات سير عمل GitHub Actions.")
    parser.add_argument("paths", nargs="*", metavar="WORKFLOW",
                        help="ملفات workflow لفحصها "
                             "(الافتراضي: .github/workflows/*)")
    args = parser.parse_args(argv)
    paths = args.paths or _default_workflow_paths()
    if not paths:
        print("workflow-check: لا ملفات workflow في .github/workflows/",
              file=sys.stderr)
        return 1
    errors = check_workflows(paths)
    if errors:
        for error in errors:
            print("workflow-check: خطأ: %s" % error, file=sys.stderr)
        print("workflow-check: %d خطأ في %d ملف(ات) — فشل"
              % (len(errors), len(paths)), file=sys.stderr)
        return 1
    print("workflow-check: لا أخطاء في %d ملف(ات)" % len(paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
