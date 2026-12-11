#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ضاغط مخرجات الأوامر المطوّلة — نمط RTK (نمط م1).

من تقرير مسح MCP-SuperAssistant-G
(``~/workspace/studio-work/mcp-superassistant-g-survey/REPORT-AR.md`` §3 بند 1):
ملخّص حتمي لمخرجات الأوامر الصاخبة يبقي الفشل والعدّادات والأسطر
الحاسمة ويحذف ضجيج النجاح، بقائمة سماح صارمة (قراءة/بناء/اختبار
فقط) وضمانة إعادة التشغيل الخام عند الحاجة.

يملأ فراغًا حقيقيًا في الاستوديو: الاستوديو اليوم يملك اقتطاعًا
حرفيًا فقط (``lib/arabic_text.py::truncate_chars`` — اقتطاع واعٍ
للغرافيم بلا فهم للمحتوى) ولا يملك ضغطًا دلاليًا للمخرجات، بينما
حلقة الوكيل والمنسّق تبتلع مخرجات ضخمة كسياق (الفحص الكامل، فحص
doctor، سجلات melt/ffmpeg، مخرجات faster-whisper).

منفَّذ من الصفر من وصف التقرير فقط (المكتبة القياسية فقط، بلا
نسخ كود من أي مستودع):

- ``compress_output(text, kind=None)`` — يميّز نمط الإخراج
  (``unittest`` / ``build`` / ``file_list`` / ``error`` /
  ``generic``) ويرجع قاموسًا حتميًا فيه الملخّص والعدّادات
  والفشل والأسطر المبقاة والمحذوفة وعلامة ``raw_needed``.
- ``should_compress(command)`` — قائمة سماح صارمة: يرفض أي أمر
  خارج القراءة/البناء/الاختبار (تعديل ملف، ``python -c``،
  heredoc، إعادة توجيه/pipe، ``--json``/``--porcelain``،
  سجل كامل/تدقيق).
- ``compress_command_output(command, text, kind=None)`` —
  يرفض الضغط بخطأ واضح يطلب التشغيل الخام بدل التخمين.
- ``needs_raw(result, detail)`` / ``request_raw(result, detail)``
  — ضمانة إعادة التشغيل الخام: إن طُلب تفصيل محذوف، فالنتيجة
  تحمل ``raw_needed=True`` ورسالة «أعد التشغيل خامًا» بدل
  اختراع رقم.

حتمية كاملة: نفس المدخل يعطي نفس المخرج دائمًا؛ بلا عشوائية
وبلا شبكة وبلا قراءة ملفات خارج المدخل.
"""

import os
import re

__all__ = [
    "compress_command_output",
    "compress_output",
    "detect_kind",
    "needs_raw",
    "request_raw",
    "should_compress",
]

# -- كشف نمط الإخراج -------------------------------------------------

_RAN_RE = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
_OK_RE = re.compile(r"^OK(?: \(skipped=(\d+)\))?\s*$", re.MULTILINE)
_FAILED_RE = re.compile(
    r"^FAILED \((?:failures=(\d+))?(?:, )?(?:errors=(\d+))?"
    r"(?:, )?(?:skipped=(\d+))?\)\s*$",
    re.MULTILINE,
)
_FAIL_LINE_RE = re.compile(r"^(FAIL|ERROR): (\S+ \([^)]+\))")
_TRACEBACK_RE = re.compile(r"^Traceback \(most recent call last\):", re.MULTILINE)
_ERROR_WORD_RE = re.compile(r"\b(error|ERROR|Error|خطأ)\b")
_WARNING_WORD_RE = re.compile(r"\b(warning|WARNING|Warning|تحذير)\b")
_COUNTER_RE = re.compile(
    r"(\d+)\s+(tests?|errors?|warnings?|files?|passed|failed|skipped)"
    r"|(passed|failed|ok|OK|FAIL|FAILED)\b",
    re.IGNORECASE,
)
_PROGRESS_RE = re.compile(r"^[.sEFx]+$")

# سطر يبدو مسار ملف: يبدأ بـ / أو ./ أو ../ أو ~/ أو حرف قرص،
# وينتهي بامتداد، وبلا مسافات داخلية كثيرة.
_PATH_RE = re.compile(
    r"^(?:/|~\/|\.\.?\/|[A-Za-z]:\\)[^\s]*\.[A-Za-z0-9]{1,10}$"
)

# كلمات حاسمة تجعل مسارًا في قائمة ملفات يستحق الإبقاء عليه.
# (لا «studio»: كل مسارات الاستوديو تحويها فتصبح بلا معنى.)
_CRITICAL_PATH_WORDS = ("test", "fail", "error", "lib/", "config")

# -- قائمة السماح الصارمة --------------------------------------------

# أفعال كتابة/تعديل: أي أمر يعدّل ملفًا أو حالة خارجية لا يُضغط.
_WRITE_WORDS = frozenset([
    "rm", "mv", "cp", "sed", "tee", "touch", "mkdir", "chmod", "chown",
    "ln", "truncate", "dd", "install", "unlink", "rmdir",
])
# أوامر git الكاتبة (القراءة مثل status/log/diff مسموحة).
_GIT_WRITE_WORDS = frozenset([
    "commit", "push", "checkout", "merge", "rebase", "reset", "add",
    "stash", "tag", "branch", "clone",
])
# علامات تعني أن المخرج كامل بطبيعته أو آلي: لا يُلخَّص أبدًا.
_MACHINE_FLAGS = frozenset(["--json", "--porcelain"])
# علامات/كلمات سجل كامل أو تدقيق: الملخّص هنا يخفي ما يُراد رؤيته.
# (``-v`` وحده مستثنى عمدًا: علم إسهاب شائع في أوامر الاختبار
# العادية مثل ``unittest -v``، لا سجل كامل.)
_FULL_LOG_WORDS = frozenset([
    "--full", "--audit", "audit", "--verbose", "--debug",
    "tail", "--follow",
])

_REFUSAL_MESSAGE = (
    "لا يُضغط هذا الأمر — أعد التشغيل خامًا بدل التخمين: "
    "الضغط مسموح لأوامر القراءة/البناء/الاختبار فقط."
)


def _split_words(command):
    """قسّم أمرًا إلى كلمات على المسافات، مع إسقاط الفارغ."""
    return [w for w in re.split(r"\s+", command.strip()) if w]


def should_compress(command):
    """هل يجوز ضغط مخرجات هذا الأمر؟

    False (ويرفض الضغط) لأي أمر خارج القراءة/البناء/الاختبار —
    تحديدًا: تعديل ملف، أو ``python -c``، أو heredoc، أو إعادة
    توجيه/pipe، أو ``--json``/``--porcelain``، أو سجل كامل/تدقيق.
    """
    if not command or not command.strip():
        return False
    text = command.strip()
    words = _split_words(text)
    first = words[0].lower() if words else ""
    rest = [w.lower() for w in words[1:]]

    # heredoc أو إعادة توجيه أو pipe: المخرج لم يعد نصًا عاديًا.
    if "<<" in text or ">>" in text or ">" in text or "<" in text or "|" in text:
        return False
    # python -c: كود يُنفَّذ لا أمر قراءة/بناء/اختبار.
    if first == "python" or first in ("python3", "python3.12"):
        if "-c" in rest:
            return False
    if "python" in first and "-c" in rest:
        return False
    # أعلام آلية أو سجل كامل/تدقيق.
    for flag in _MACHINE_FLAGS:
        if flag in rest:
            return False
    for word in _FULL_LOG_WORDS:
        if word in rest or word in words:
            return False
    # أفعال كتابة/تعديل ملفات.
    if first in _WRITE_WORDS:
        return False
    if first == "git" and rest and rest[0] in _GIT_WRITE_WORDS:
        return False
    if first in ("sed", "awk", "perl") and "-i" in rest:
        return False
    return True


def detect_kind(text):
    """ميّز نمط مخرجات نصٍّ ما (حتمي، بلا حالة خارجية)."""
    if not text or not text.strip():
        return "generic"
    lines = text.splitlines()
    non_empty = [ln for ln in lines if ln.strip()]

    # مخرجات unittest تحمل Traceback داخل كتل الفشل، فتُفحص
    # علامات unittest أولًا قبل علامة الخطأ العام.
    if _RAN_RE.search(text) or _OK_RE.search(text) or _FAILED_RE.search(text):
        return "unittest"
    if any(_FAIL_LINE_RE.match(ln) for ln in non_empty):
        return "unittest"
    if _TRACEBACK_RE.search(text):
        return "error"
    # قائمة ملفات: أغلب الأسطر غير الفارغة مسارات ملفات.
    path_lines = [ln for ln in non_empty if _PATH_RE.match(ln.strip())]
    if non_empty and len(path_lines) * 2 >= len(non_empty):
        return "file_list"
    if any(
        _ERROR_WORD_RE.search(ln) or _WARNING_WORD_RE.search(ln)
        for ln in non_empty
    ):
        return "build"
    return "generic"


def _base_result(kind):
    return {
        "kind": kind,
        "summary": "",
        "counts": {},
        "failures": [],
        "kept_lines": [],
        "dropped_lines": 0,
        "raw_needed": False,
    }


def _compress_unittest(text, lines):
    result = _base_result("unittest")
    counts = {"tests_run": 0, "failures": 0, "errors": 0, "skipped": 0, "passed": 0}
    kept = []
    failures = []
    dropped = 0

    ran = _RAN_RE.search(text)
    if ran:
        counts["tests_run"] = int(ran.group(1))
    ok = _OK_RE.search(text)
    failed = _FAILED_RE.search(text)
    if ok:
        counts["skipped"] = int(ok.group(1)) if ok.group(1) else 0
    if failed:
        counts["failures"] = int(failed.group(1)) if failed.group(1) else 0
        counts["errors"] = int(failed.group(2)) if failed.group(2) else 0
        counts["skipped"] = int(failed.group(3)) if failed.group(3) else 0

    for ln in lines:
        stripped = ln.strip()
        if not stripped:
            continue
        m = _FAIL_LINE_RE.match(stripped)
        if m:
            failures.append(m.group(2))
            kept.append(ln)
            continue
        if _RAN_RE.match(stripped) or _OK_RE.match(stripped) or _FAILED_RE.match(stripped):
            kept.append(ln)
            continue
        if _PROGRESS_RE.match(stripped):
            dropped += 1
            continue
        # أسطر تفاصيل الفشل (traceback داخل كتلة فشل) تُبقى إن
        # وردت بعد سطر FAIL:/ERROR:؛ غير ذلك ضجيج نجاح.
        if failures and (
            stripped.startswith("Traceback")
            or stripped.startswith("File ")
            or stripped.startswith(("AssertionError", "Error", "Exception"))
        ):
            kept.append(ln)
            continue
        dropped += 1

    counts["passed"] = max(
        0,
        counts["tests_run"]
        - counts["failures"]
        - counts["errors"]
        - counts["skipped"],
    )
    result["counts"] = counts
    result["failures"] = failures
    result["kept_lines"] = kept
    result["dropped_lines"] = dropped
    if counts["tests_run"]:
        if counts["failures"] or counts["errors"]:
            result["summary"] = (
                "اختبارات unittest: {run} اختبارًا، {failed} فشل، "
                "{errors} أخطاء، {passed} ناجح".format(
                    run=counts["tests_run"],
                    failed=counts["failures"],
                    errors=counts["errors"],
                    passed=counts["passed"],
                )
            )
        else:
            result["summary"] = (
                "اختبارات unittest: {run} اختبارًا كلها ناجحة".format(
                    run=counts["tests_run"]
                )
            )
    else:
        result["summary"] = "مخرجات unittest بلا عدّاد اختبارات"
    return result


def _compress_build(text, lines):
    result = _base_result("build")
    counts = {"errors": 0, "warnings": 0, "lines": 0}
    kept = []
    failures = []
    dropped = 0

    for ln in lines:
        stripped = ln.strip()
        if not stripped:
            continue
        counts["lines"] += 1
        # سطر عدّاد ملخّص («1 error, 1 warning») ليس خطأً بذاته:
        # يُبقى كعدّاد ولا يُحتسب خطأً/تحذيرًا.
        is_summary = bool(
            re.search(r"\d+\s+(errors?|warnings?|passed|failed)",
                      stripped, re.IGNORECASE)
        )
        is_error = bool(_ERROR_WORD_RE.search(stripped))
        is_warning = bool(_WARNING_WORD_RE.search(stripped))
        is_counter = bool(_COUNTER_RE.search(stripped))
        if is_summary:
            kept.append(ln)
        elif is_error:
            counts["errors"] += 1
            failures.append(stripped)
            kept.append(ln)
        elif is_warning:
            counts["warnings"] += 1
            kept.append(ln)
        elif is_counter:
            kept.append(ln)
        else:
            dropped += 1

    result["counts"] = counts
    result["failures"] = failures
    result["kept_lines"] = kept
    result["dropped_lines"] = dropped
    result["summary"] = (
        "سجل بناء/فحص: {errors} أخطاء، {warnings} تحذيرات، "
        "من {lines} سطرًا".format(
            errors=counts["errors"],
            warnings=counts["warnings"],
            lines=counts["lines"],
        )
    )
    return result


def _compress_file_list(text, lines):
    result = _base_result("file_list")
    paths = []
    for ln in lines:
        stripped = ln.strip()
        if stripped:
            paths.append(stripped)

    extensions = {}
    for path in paths:
        _, ext = os.path.splitext(path)
        ext = ext.lower() if ext else "(بلا امتداد)"
        extensions[ext] = extensions.get(ext, 0) + 1

    kept = []
    for path in paths:
        lowered = path.lower()
        if any(word in lowered for word in _CRITICAL_PATH_WORDS):
            kept.append(path)
    # أبقِ أول 5 مسارات كعيّنة حتمية إن لم يكن بينها حاسم.
    if not kept:
        kept = paths[:5]
    else:
        kept = kept[:10]

    result["counts"] = {
        "files": len(paths),
        "extensions": dict(sorted(extensions.items())),
        "kept": len(kept),
    }
    result["kept_lines"] = kept
    result["dropped_lines"] = len(paths) - len(kept)
    ext_summary = ", ".join(
        "{ext}: {n}".format(ext=ext, n=n)
        for ext, n in sorted(extensions.items())
    )
    result["summary"] = "قائمة ملفات: {n} ملفًا ({exts})".format(
        n=len(paths), exts=ext_summary
    )
    return result


def _compress_error(text, lines):
    result = _base_result("error")
    non_empty = [ln for ln in lines if ln.strip()]
    kept = []
    if non_empty:
        # السطر الأخير من الـtraceback هو رسالة الخطأ نفسها.
        kept.append(non_empty[-1])
        # آخر إطار ملف قبل رسالة الخطأ، إن وجد.
        for ln in reversed(non_empty[:-1]):
            if ln.strip().startswith("File "):
                kept.insert(0, ln)
                break
    result["failures"] = [non_empty[-1].strip()] if non_empty else []
    result["kept_lines"] = kept
    result["dropped_lines"] = len(non_empty) - len(kept)
    result["counts"] = {"lines": len(non_empty)}
    result["summary"] = (
        "خطأ: {msg}".format(msg=non_empty[-1].strip())
        if non_empty
        else "نص خطأ فارغ"
    )
    return result


def _compress_generic(text, lines):
    result = _base_result("generic")
    non_empty = [ln for ln in lines if ln.strip()]
    if not non_empty:
        result["summary"] = "مخرجات فارغة"
        result["counts"] = {"lines": 0}
        return result
    head = non_empty[:3]
    tail = non_empty[-3:] if len(non_empty) > 3 else []
    kept = head + [ln for ln in tail if ln not in head]
    result["kept_lines"] = kept
    result["dropped_lines"] = len(non_empty) - len(kept)
    result["counts"] = {"lines": len(non_empty)}
    result["summary"] = "مخرجات عامة: {n} سطرًا، أُبقي أولها وآخرها".format(
        n=len(non_empty)
    )
    return result


def compress_output(text, kind=None):
    """اضغط مخرجات أمر مطوّل إلى قاموس حتمي.

    ``text`` نص المخرجات الخام. ``kind`` نمط الإخراج
    (``unittest`` / ``build`` / ``file_list`` / ``error`` /
    ``generic``)؛ إن تُرك None يُكتشف تلقائيًا.

    القاموس المرجَع::

        {
            "kind": ...,
            "summary": ...,
            "counts": {...},
            "failures": [...],
            "kept_lines": [...],
            "dropped_lines": int,
            "raw_needed": False,
        }
    """
    if text is None:
        text = ""
    text = str(text)
    chosen = kind if kind in ("unittest", "build", "file_list", "error", "generic") else detect_kind(text)
    lines = text.splitlines()
    if chosen == "unittest":
        return _compress_unittest(text, lines)
    if chosen == "build":
        return _compress_build(text, lines)
    if chosen == "file_list":
        return _compress_file_list(text, lines)
    if chosen == "error":
        return _compress_error(text, lines)
    return _compress_generic(text, lines)


def compress_command_output(command, text, kind=None):
    """اضغط مخرجات أمر بعد التحقق من قائمة السماح.

    يرفع ``ValueError`` برسالة واضحة تطلب التشغيل الخام إن كان
    الأمر خارج القراءة/البناء/الاختبار — لا يلخّص أبدًا في هذه
    الحالة، بدل التخمين.
    """
    if not should_compress(command):
        raise ValueError(_REFUSAL_MESSAGE)
    return compress_output(text, kind=kind)


def needs_raw(result, detail):
    """هل يتطلب تفصيل مطلوب إعادة التشغيل الخام؟

    ``detail`` نص التفصيل المطلوب (مثلًا «عدد الناجحين» أو مسار
    ملف). يرجع True إن كان التفصيل محذوفًا من الملخّص — أي ورد
    في أسطر محذوفة أو لم يُحفظ في العدّادات — بدل اختراع رقم.
    """
    if not detail:
        return False
    detail = str(detail).strip()
    if not detail:
        return False
    kept_text = "\n".join(str(ln) for ln in result.get("kept_lines", []))
    if detail in kept_text:
        return False
    summary = str(result.get("summary", ""))
    if detail in summary:
        return False
    counts = result.get("counts", {})
    for value in counts.values():
        if isinstance(value, dict):
            if detail in value or str(detail) in [str(v) for v in value.values()]:
                return False
        elif str(value) == detail:
            return False
    return True


def request_raw(result, detail):
    """أعد نسخة من النتيجة بعلامة إعادة التشغيل الخام.

    تُستدعى حين يُطلب تفصيل محذوف: ترجع نسخة من ``result`` فيها
    ``raw_needed=True`` ورسالة «أعد التشغيل خامًا» بدل اختراع رقم.
    """
    copied = dict(result)
    copied["counts"] = dict(result.get("counts", {}))
    copied["failures"] = list(result.get("failures", []))
    copied["kept_lines"] = list(result.get("kept_lines", []))
    copied["raw_needed"] = True
    copied["summary"] = (
        str(result.get("summary", ""))
        + " — أعد التشغيل خامًا لمعرفة «{detail}»؛ "
          "الملخّص حذف هذا التفصيل ولا يُخترع رقم.".format(
            detail=str(detail)
        )
    )
    return copied
