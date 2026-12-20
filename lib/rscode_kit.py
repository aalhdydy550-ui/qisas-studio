#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة إعادة البناء الأصلية — أنماط RSCode من الصفر.

المصدر (2026-12-17): منشور مجموعة فيسبوك عن RSCode
(rokartur/rscode، Apache-2.0): إعادة بناء VS Code بلغة Rust
على GPUI بلا Electron وبلا تتبع وبلا خدمات Microsoft، مع
تشغيل إضافات VS Code الأصلية بلا تعديل في مضيف إضافات
منفصل. ادعاءات المنشور (ذاكرة أقل 82.7%، 18.7 مليار رمز،
10,434 دولارًا، 19 يومًا) أرقام صاحب المشروع؛ وفحص مستقل
على لينكس وجد ذروة RSS أقل 46% فقط وبدءًا أبطأ باردًا —
فالقياس الصادق بشروطه هو الدرس، لا الرقم التسويقي.
تعليقات المنشور: شكوى بطء وأخطاء ومشاكل سوق إضافات وغياب
نسخة ويندوز، وتسويق محرر بديل في التعليقات رُفض.
فُحص ساكنًا فقط — لم يُستنسخ ولم يُشغَّل ولم تُدخل كوكيز.

البديل أنماط عامة معاد بناؤها من الصفر:
- ``benchmark``: مقارنة أداء صادقة — وسيط تشغيلات، كاش
  دافئ/بارد معلن، نفس الإضافات، نفس حجم النافذة، وذاكرة
  بثلاثة مقاييس (RSS/footprint/PSS) لا رقم واحد مختار.
- ``parity_ledger``: سجل تطابق أجزاء المنفذ مع الأصل
  جزءًا جزءًا ونسبة إنجاز صريحة بدل «مطابق بالكامل».
- ``port_plan``: خطة نقل بلا تفريع — الأصل نسخة نظيفة
  تُقرأ ولا تُعدَّل، ومضيف الإضافات معزول عن الواجهة.
- ``telemetry_audit``: تدقيق تتبع وخدمات خارجية قبل اعتماد.
- ``cost_ledger``: تكلفة بناء بالوكلاء (جلسات/رموز/دولار
  بأسعار قائمة معلنة) حتى لا يُباع الرقم كحقيقة محاسبية.
- ``adoption_gate``: بوابة اعتماد محرر بديل ترفض البناء
  غير الموقّع والمعاينة وسوق الإضافات المكسور بلا تجربة.

حيل روابط GitHub (منشور 2026-12-17، طُبّقت 2026-12-18):
gitreverse/gitdiagram/gitingest/deepwiki/github1s/github.dev
— خدمات خارجية لا تُشغَّل ولا تُرسل لها أكوادنا؛ بدائلها
المحلية من الصفر هنا: ``github_url_variants`` (روابط فقط
مع تحذير)، ``repo_digest`` (نص واحد محلي بلا أسرار)،
``repo_diagram`` (Mermaid من البنية والاستيرادات)،
``repo_docs`` (فهرس وبحث محلي)، ``repo_reverse_prompt``
(برومبت إعادة بناء مشابه من الصفر بلا نسخ)، ``repo_browse``
(تصفح/بحث قراءة فقط؛ التحرير والكوميت محليًا لا عبر ويب).
"""
from __future__ import annotations

import math
import statistics

MEMORY_METRICS = ("rss", "footprint", "pss")


def _num(value, name, *, positive=False):
    """رقم منتهٍ صالح؛ NaN كان يمرّ صامتًا في الوسيط والنسب."""
    if isinstance(value, bool) \
            or type(value) not in (int, float) \
            or not math.isfinite(value) \
            or value < 0 or (positive and value == 0):
        raise ValueError("رقم غير صالح لـ%s: %r" % (name, value))
    return float(value)


def benchmark(runs, *, warm_cache=True, same_extensions=True,
              same_window=True, ai_features_off=True):
    """مقارنة تشغيلات: وسيط لكل مقياس وتحذيرات شروط غير متكافئة.

    runs: قائمة قواميس {name, ready_s, rss_mib, footprint_mib,
    pss_mib} — تشغيلة لكل قاموس، والوسيط يُحسب لكل اسم.
    """
    if not runs:
        raise ValueError("لا تشغيلات للمقارنة")
    warnings = []
    if not warm_cache:
        warnings.append("كاش بارد: أرقام البدء لا تُقارن بتشغيل دافئ")
    if not same_extensions:
        warnings.append("إضافات مختلفة: فرق الذاكرة قد يكون منها لا المحرر")
    if not same_window:
        warnings.append("حجم نافذة مختلف: ذاكرة الرسم غير متكافئة")
    if not ai_features_off:
        warnings.append("ميزات ذكاء مفعّلة في طرف واحد: مقارنة غير عادلة")
    by_name = {}
    for r in runs:
        by_name.setdefault(r["name"], []).append(r)
    summary = {}
    for name, rows in by_name.items():
        entry = {"runs": len(rows)}
        for key in ("ready_s", "rss_mib", "footprint_mib", "pss_mib"):
            vals = [_num(r[key], key) for r in rows
                    if r.get(key) is not None]
            entry[key] = round(statistics.median(vals), 2) if vals else None
        summary[name] = entry
    return {"summary": summary, "warnings": warnings,
            "warm_cache": warm_cache}


def memory_saving_pct(baseline_mib, candidate_mib):
    """نسبة توفير ذاكرة صريحة بمقياس واحد معلن، لا رقمًا مختارًا."""
    baseline_mib = _num(baseline_mib, "baseline_mib",
                        positive=True)
    candidate_mib = _num(candidate_mib, "candidate_mib")
    return round((1 - candidate_mib / baseline_mib) * 100, 1)


def parity_ledger(parts):
    """سجل تطابق: parts قائمة (name, done) — نسبة ونواقص صريحة."""
    if not parts:
        raise ValueError("لا أجزاء في السجل")
    done = [n for n, ok in parts if ok]
    missing = [n for n, ok in parts if not ok]
    return {"total": len(parts), "done": len(done),
            "pct": round(len(done) / len(parts) * 100, 1),
            "missing": missing}


def port_plan(upstream, target_stack, *, extension_host="isolated"):
    """خطة نقل بلا تفريع: الأصل يُقرأ نظيفًا ولا يُعدَّل أبدًا."""
    if extension_host not in ("isolated", "in-process"):
        raise ValueError("مضيف الإضافات: isolated أو in-process")
    return {
        "upstream": upstream,
        "target_stack": target_stack,
        "rules": [
            "الأصل نسخة إصدار نظيفة تُقرأ وقت البناء ولا تُحرَّر",
            "النقل في مستودع مستقل حتى يبقى التحديث للأصل ممكنًا",
            "الإضافات الأصلية تعمل بلا تعديل أو لا تُدّعى التوافقية",
            "لا تتبع ولا خدمات بائع في البناء الأصلي",
        ],
        "extension_host": extension_host,
        "extension_host_note": (
            "معزول: عطل إضافة لا يُسقط الواجهة"
            if extension_host == "isolated"
            else "داخلي: أسرع لكن عطل إضافة قد يُسقط الكل"),
    }


def telemetry_audit(*, telemetry=False, vendor_services=False,
                    auto_update=False, crash_reports=False):
    """تدقيق خصوصية قبل اعتماد أداة: كل بند مفعّل يُذكر صراحة."""
    findings = []
    if telemetry:
        findings.append("تتبع استخدام مفعّل")
    if vendor_services:
        findings.append("خدمات بائع خارجية متصلة")
    if auto_update:
        findings.append("تحديث تلقائي بلا موافقة لكل إصدار")
    if crash_reports:
        findings.append("تقارير أعطال تُرسل خارجيًا")
    return findings


def cost_ledger(sessions, tokens_billion, usd_list_price):
    """تكلفة بناء بالوكلاء بأسعار قائمة معلنة لا فاتورة فعلية."""
    _num(sessions, "sessions", positive=True)
    _num(tokens_billion, "tokens_billion")
    _num(usd_list_price, "usd_list_price")
    return {
        "sessions": sessions,
        "tokens_billion": tokens_billion,
        "usd_list_price": usd_list_price,
        "usd_per_session": round(usd_list_price / sessions, 2),
        "note": "تقدير بأسعار قائمة معلنة، ليس مبلغًا مدفوعًا مؤكدًا",
    }


def adoption_gate(*, signed=True, preview=False,
                  marketplace_ok=True, tried_locally=False,
                  license_clear=True):
    """بوابة اعتماد محرر بديل: أسباب رفض صريحة أو قائمة فارغة."""
    reasons = []
    if not license_clear:
        reasons.append("ترخيص غير واضح")
    if not signed:
        reasons.append("بناء غير موقّع: تحذير نظام عند أول تشغيل")
    if preview:
        reasons.append("بناء معاينة: لا اعتماد إنتاجيًا قبل إصدار مستقر")
    if not marketplace_ok:
        reasons.append("سوق إضافات به مشاكل معروفة")
    if not tried_locally:
        reasons.append("لم يُجرَّب محليًا على مشروعنا قبل الاعتماد")
    return reasons



# --- حيل روابط GitHub: بدائل محلية من الصفر (2026-12-18) ---
import os as _os
import re as _re
from pathlib import Path as _Path
from urllib.parse import urlparse as _urlparse

_SKIP_DIRS = {".git", "__pycache__", "node_modules", "build",
              ".gradle", "runs", "backups", ".ruff_cache",
              ".venv", "venv", "dist", ".idea",
              # كشفتها مخرجات 18 ديسمبر: كاش/مولّد/أوزان تبتلع
              # digest مشاريع الفيديو (آلاف الثنائيات) بلا فائدة
              ".next", ".nuxt", ".turbo", ".cache", "coverage",
              "htmlcov", "target", ".tox", ".mypy_cache",
              ".pytest_cache", ".parcel-cache", "checkpoints",
              "weights", "tmp"}
_BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4",
               ".mp3", ".wav", ".ogg", ".apk", ".zip", ".gz",
               ".pyc", ".so", ".onnx", ".bin", ".pdf", ".ico",
               ".mov", ".mkv", ".webm", ".flac", ".aac", ".m4a",
               ".ttf", ".otf", ".woff", ".woff2", ".sqlite", ".db",
               ".parquet", ".npy", ".npz", ".pt", ".pth",
               ".safetensors", ".gguf", ".dex", ".dll", ".exe",
               ".dylib", ".class", ".jar", ".aar", ".heic",
               ".heif", ".tiff", ".tif", ".psd", ".blend", ".stl"}
_GENERATED_NAME = {"package-lock.json", "yarn.lock",
                   "pnpm-lock.yaml", "cargo.lock", "poetry.lock",
                   "composer.lock", "gemfile.lock"}
_SECRET_NAME = _re.compile(
    r"(^\.env|credential|secret|\.pem$|\.key$|id_rsa|id_ed25519|"
    r"id_ecdsa|id_dsa|\.keystore$|\.jks$|\.p12$|\.pfx$|\.ovpn$|"
    r"^service\.json$|^auth\.json$|^\.netrc$|^\.npmrc$|"
    r"^\.pypirc$|^\.dockercfg$|^kubeconfig$|^wallet\.dat$|"
    r"^(access_)?token\.json$)",
    _re.I)
_SECRET_LINE = _re.compile(
    r"(?i)(api[_-]?key|apikey|token|password|passwd|secret|"
    r"private[_-]?key|cookie|session[_-]?id)"
    r"([\"']?\s*[:=]\s*[\"']?)(\S+?)((?=[\"',\s])|$)")
# أشكال سرّية لا يلتقطها سطر مفتاح=قيمة: كشفتها مراجعة المخرجات
# (Authorization: Bearer كان يحذف كلمة Bearer ويُبقي التوكن).
_SECRET_SHAPES = [
    _re.compile(r"(?i)(authorization\s*:\s*(?:bearer|basic)\s+)\S+"),
    _re.compile(r"(?i)((?:set-)?cookie\s*:\s*).+"),
    _re.compile(r"(://[^/\s:@]+:)[^@\s/]+(@)"),
    _re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?"
                r"-----END [A-Z ]*PRIVATE KEY-----", _re.S),
    _re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    _re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    _re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    _re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    _re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
                r"\.[A-Za-z0-9_-]{10,}\b"),
]


def github_url_variants(url):
    """روابط الحيل الست لرابط GitHub — توليد فقط، بلا تشغيل خارجي."""
    u = _urlparse(str(url).strip())
    if u.scheme not in ("http", "https") or u.hostname != "github.com" \
            or u.username or u.password:
        raise ValueError("رابط GitHub عام فقط بلا بيانات دخول")
    parts = [x for x in u.path.split("/") if x]
    if len(parts) < 2:
        raise ValueError("الرابط يحتاج مالكًا ومستودعًا")
    owner, repo = parts[0], parts[1].removesuffix(".git")
    rest = "/".join(parts[2:])
    suffix = ("/" + rest) if rest else ""
    def v(host):
        return "https://%s/%s/%s%s" % (host, owner, repo, suffix)
    return {
        "owner": owner, "repo": repo,
        "variants": {
            "gitreverse": v("gitreverse.com"),
            "gitdiagram": v("gitdiagram.com"),
            "gitingest": v("gitingest.com"),
            "deepwiki": v("deepwiki.com"),
            "github1s": v("github1s.com"),
            "github_dev": v("github.dev"),
        },
        "external_warning": "خدمات خارجية: لا تُرسل لها أكوادًا خاصة "
                            "ولا كوكيز؛ البدائل المحلية في rscode-kit",
        "local_equivalents": {
            "gitreverse": "rscode-kit reverse --path <dir>",
            "gitdiagram": "rscode-kit diagram --path <dir>",
            "gitingest": "rscode-kit digest --path <dir>",
            "deepwiki": "rscode-kit docs --path <dir> --query <سؤال>",
            "github1s": "rscode-kit browse --path <dir>",
            "github_dev": "تحرير محلي فقط؛ لا كوميت عبر الويب من هنا",
        },
    }


def _generated_dir(name):
    low = name.lower()
    return (low in _SKIP_DIRS or low.startswith(".venv")
            or low.startswith("venv-") or low.startswith("venv_")
            or low.startswith("squashfs-root")
            or low in ("site-packages", "dist-packages"))


def _walk_repo(root, max_files=4000):
    root = _Path(root).expanduser()
    if not root.is_dir():
        raise ValueError("مجلد مشروع غير موجود: %s" % root)
    files = []
    skipped = {"secret": 0, "binary": 0, "large": 0,
               "generated": 0, "symlink": 0}
    for dirpath, dirnames, filenames in _os.walk(root):
        # روابط المجلدات الرمزية لا تُتبع ولا تُحسب ملفات؛
        # والبيئات/الحزم المولّدة (.venv*/squashfs-root*) كشفتها
        # الروابط نفسها: مكتبات مجمّعة لا معمارية مشروع
        kept = []
        for d in sorted(dirnames):
            if _generated_dir(d) or d.startswith(".git"):
                continue
            if (_Path(dirpath) / d).is_symlink():
                skipped["symlink"] += 1
                continue
            kept.append(d)
        dirnames[:] = kept
        for name in sorted(filenames):
            path = _Path(dirpath) / name
            rel = str(path.relative_to(root))
            if path.is_symlink():
                # رابط رمزي قد يهرب خارج جذر المشروع إلى سرّ
                skipped["symlink"] += 1
                continue
            if _SECRET_NAME.search(name):
                skipped["secret"] += 1
                continue
            if name.lower() in _GENERATED_NAME:
                skipped["generated"] += 1
                continue
            if path.suffix.lower() in _BINARY_EXT:
                skipped["binary"] += 1
                continue
            try:
                size = path.stat().st_size
            except OSError:
                continue
            if size > 200_000:
                skipped["large"] += 1
                continue
            files.append((rel, path, size))
            if len(files) >= max_files:
                # اقتطاع صامت كشفته مخرجات studio/voicestudio
                # (4000 بالضبط): يُعلن ولا يُقدَّم كمشروع كامل
                return root, files, skipped, True
    return root, files, skipped, False


def _link_tags(rel, target_rel, scope):
    parts = [x.lower() for x in rel.split("/")]
    name = parts[-1]
    tags = []
    if any(x.startswith(".venv") or x.startswith("venv")
           or x in ("node_modules", "site-packages",
                    "dist-packages") for x in parts):
        tags.append("generated_environment")
    if any(x.startswith("squashfs-root") for x in parts) \
            or "/usr/lib/" in "/" + rel.lower() + "/" \
            or "/ollama/lib/" in "/" + rel.lower() + "/":
        tags.append("bundled_runtime")
    if ".so" in name:
        tags.append("versioned_library")
    if name == "apprun" or (len(parts) > 1
                            and parts[-2] in ("bin", ".bin")):
        tags.append("entrypoint")
    if name in ("latest", "current", "stable"):
        tags.append("latest_pointer")
    if name.endswith(".md"):
        tags.append("docs_alias")
    if _Path(name).suffix.lower() in _BINARY_EXT - {
            ".so", ".dll", ".dylib", ".exe", ".bin", ".dex",
            ".class", ".jar", ".aar"}:
        tags.append("media_alias")
    if _SECRET_NAME.search(name) or (
            target_rel and _SECRET_NAME.search(
                target_rel.rsplit("/", 1)[-1])):
        tags.append("secret_named")
    if scope != "internal":
        tags.append("external_link")
    if not tags:
        tags.append("internal_alias")
    return tags


def repo_symlinks(root, max_links=500, max_entries=20000):
    """تدقيق روابط رمزية بقراءة readlink فقط — بلا اتباع هدف.

    المفيد المستخرج (18 ديسمبر): أغلب الروابط بيئات مولّدة
    (python داخل .venv*) أو مكتبات مجمّعة بإصدارات وسلاسل
    soname داخل squashfs/ollama، لا كود مشروع؛ وبعضها نقاط
    دخول (AppRun) أو مؤشر latest أو أسماء بديلة لتوثيق/وسائط.
    الهدف الخارجي لا يُعرض نصه أبدًا، والسرّي الاسم يُخفى،
    والوجود/الكسر يُحكم معجميًا من مداخل المسح فقط.
    """
    for v, n in ((max_links, "max_links"),
                 (max_entries, "max_entries")):
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise ValueError("%s رقم صحيح >= 1" % n)
    root = _Path(root).expanduser()
    if not root.is_dir():
        raise ValueError("مجلد مشروع غير موجود: %s" % root)
    import posixpath as _posix
    entries = set()
    links = []
    scanned = 0
    truncated = False
    stack = [root]
    while stack and not truncated:
        current = stack.pop()
        try:
            with _os.scandir(current) as it:
                children = sorted(it, key=lambda e: e.name)
        except OSError:
            continue
        dirs = []
        for entry in children:
            scanned += 1
            if scanned > max_entries:
                truncated = True
                break
            rel = str(_Path(entry.path).relative_to(root))
            entries.add(rel)
            if entry.is_symlink():
                if len(links) >= max_links:
                    truncated = True
                    break
                try:
                    raw = _os.readlink(entry.path)
                except OSError:
                    continue
                if _os.path.isabs(raw):
                    scope, target_rel = "external_absolute", None
                else:
                    parent = _posix.dirname(rel)
                    norm = _posix.normpath(
                        _posix.join(parent, raw)) if parent \
                        else _posix.normpath(raw)
                    if norm == ".." or norm.startswith("../"):
                        scope, target_rel = "external_relative", None
                    else:
                        scope, target_rel = "internal", norm
                tags = _link_tags(rel, target_rel, scope)
                secret = "secret_named" in tags
                links.append({
                    "path": (rel.rsplit("/", 1)[0] + "/[سرّي]"
                             if secret and "/" in rel
                             else "[سرّي]" if secret else rel),
                    "_rel": rel, "scope": scope,
                    "target": (None if secret or scope != "internal"
                               else target_rel),
                    "_target_rel": target_rel, "tags": tags})
            elif entry.is_dir(follow_symlinks=False):
                if entry.name != ".git":
                    dirs.append(_Path(entry.path))
        stack.extend(reversed(dirs))
    by_rel = {x["_rel"]: x for x in links}
    categories = {}
    scopes = {}
    for x in links:
        scopes[x["scope"]] = scopes.get(x["scope"], 0) + 1
        for t in x["tags"]:
            categories[t] = categories.get(t, 0) + 1
    broken = []
    if not truncated:
        broken = [x["path"] for x in links
                  if x["scope"] == "internal"
                  and x["_target_rel"] not in entries
                  and "secret_named" not in x["tags"]]
    # سلاسل ودورات معجمية: lib.so -> lib.so.1 -> lib.so.1.0.0
    max_chain = 0
    cycles = 0
    for x in links:
        seen, cur, depth = set(), x, 0
        while cur is not None and cur["_rel"] not in seen:
            seen.add(cur["_rel"])
            depth += 1
            cur = by_rel.get(cur["_target_rel"] or "")
        if cur is not None:
            cycles += 1
        max_chain = max(max_chain, depth)
    targets = {}
    for x in links:
        if x["scope"] == "internal" and x["target"]:
            targets[x["target"]] = targets.get(x["target"], 0) + 1
    duplicate_targets = sum(1 for v in targets.values() if v > 1)
    recommendations = []
    if categories.get("generated_environment"):
        recommendations.append(
            "روابط بيئة مولّدة تُستبعد من المعمارية والتوثيق")
    if categories.get("bundled_runtime") or \
            categories.get("versioned_library"):
        recommendations.append(
            "مكتبات مجمّعة بإصدارات: تُوثَّق كحزمة تشغيل لا مصدر")
    if scopes.get("external_absolute"):
        recommendations.append(
            "روابط مطلقة خارجية تكسر النقل بين الأجهزة")
    if categories.get("secret_named"):
        recommendations.append(
            "روابط سرّية الاسم لا تُضمَّن ولا تُعرض أهدافها")
    if broken:
        recommendations.append("روابط داخلية مكسورة تحتاج إصلاحًا")
    if cycles:
        recommendations.append("دورات روابط تحتاج كسرًا")
    if duplicate_targets:
        recommendations.append(
            "أسماء بديلة لنفس الهدف تُحسب مرة واحدة في digest")
    examples = [{"path": x["path"], "scope": x["scope"],
                 "target": x["target"], "tags": x["tags"]}
                for x in links
                if "secret_named" not in x["tags"]][:20]
    return {"project": root.name, "total": len(links),
            "scopes": scopes, "categories": categories,
            "broken_internal": broken[:20],
            "broken_unknown": truncated,
            "max_chain": max_chain, "cycles": cycles,
            "duplicate_targets": duplicate_targets,
            "examples": examples, "scanned_entries": scanned,
            "truncated": truncated,
            "recommendations": recommendations,
            "note": "readlink فقط؛ لم يُتبع أي هدف ولم يُقرأ محتواه"}


def _symlink_summary(root):
    a = repo_symlinks(root)
    return {k: a[k] for k in (
        "total", "scopes", "categories", "broken_internal",
        "broken_unknown", "max_chain", "cycles",
        "duplicate_targets", "truncated", "recommendations")}



def _redact(text):
    """تنقيح بلا قيم: يرجع (النص، عدد ما حُذف) للتدقيق فقط."""
    count = 0
    for shape in _SECRET_SHAPES:
        text, n = shape.subn(
            lambda m: (m.group(1) if m.lastindex else "")
            + "[محذوف]"
            + (m.group(2) if (m.lastindex or 0) >= 2 else ""), text)
        count += n
    text, n = _SECRET_LINE.subn(r"\1\2[محذوف]", text)
    return text, count + n


def _read_redacted(path, *, count=False):
    try:
        text = path.read_text(encoding="utf-8", errors="strict")
    except (OSError, UnicodeDecodeError):
        return (None, 0) if count else None
    text, n = _redact(text)
    return (text, n) if count else text


_MANIFESTS = {"package.json", "pyproject.toml", "cargo.toml",
              "requirements.txt", "makefile", "dockerfile",
              "build.gradle", "build.gradle.kts", "pom.xml",
              "go.mod", "composer.json", "gemfile", "setup.py"}
_ENTRY_STEMS = {"main", "app", "index", "cli", "studio",
                "__main__", "server", "manage"}


def _digest_priority(item):
    """أولوية محتوى digest: توثيق/بيانات/مداخل قبل الأبجدي.

    مخرجات 18 ديسمبر: الترتيب الأبجدي أعطى studio ملفًا
    واحدًا مقتطعًا وOmniRoute سبعة — غير ممثّل للمشروع.
    """
    rel, path, size = item
    name = path.name.lower()
    parts = rel.lower().split("/")
    if len(parts) == 1 and name.startswith("readme"):
        rank = 0
    elif name in _MANIFESTS:
        rank = 1
    elif path.stem.lower() in _ENTRY_STEMS:
        rank = 2
    elif "test" in parts[0] or name.startswith("test_"):
        rank = 5
    elif path.suffix.lower() in (".py", ".ts", ".tsx", ".js",
                                 ".jsx", ".mjs", ".kt", ".java",
                                 ".sh", ".rs", ".go"):
        rank = 3
    elif path.suffix.lower() == ".md":
        rank = 4
    else:
        rank = 6
    return (rank, len(parts), size, rel)


def repo_digest(root, max_chars=120000):
    """gitingest محلي: شجرة ملخصة + محتوى ذو أولوية، بلا أسرار.

    السقف صارم: النص كله <= max_chars حتى لو الشجرة وحدها
    أكبر منه (مخرج studio كان 336 ألفًا عند سقف 120 ألفًا).
    """
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) \
            or max_chars < 1000:
        raise ValueError("max_chars رقم صحيح >= 1000")
    root, files, skipped, walk_truncated = _walk_repo(root)
    symlinks = _symlink_summary(root)
    ordered = sorted(files, key=_digest_priority)
    tops = {}
    for rel, _, _ in files:
        top = rel.split("/")[0] if "/" in rel else "(جذر)"
        tops[top] = tops.get(top, 0) + 1
    header = ["# Digest محلي: %s" % root.name,
              "ملفات: %d | متخطاة: %s | مسح مقتطع: %s"
              % (len(files), skipped, walk_truncated), "",
              "روابط رمزية: %s" % symlinks,
              "## الشجرة (ملخص)",
              "مجلدات عليا: %s" % dict(
                  sorted(tops.items(), key=lambda x: -x[1])[:15])]
    tree_budget = max(400, max_chars // 5)
    used = sum(len(x) + 1 for x in header)
    shown = 0
    for rel, _, size in ordered:
        line = "- %s (%dB)" % (rel, size)
        if used + len(line) + 1 > tree_budget:
            break
        header.append(line)
        used += len(line) + 1
        shown += 1
    if shown < len(files):
        header.append("- … و%d ملفًا آخر في الشجرة"
                      % (len(files) - shown))
    header.append("\n## المحتوى (بأولوية)")
    out = header
    used = sum(len(x) + 1 for x in out)
    per_file = max(1000, max_chars // 10)
    included = truncated_files = redactions = 0
    for rel, path, _ in ordered:
        text, n = _read_redacted(path, count=True)
        if text is None:
            continue
        redactions += n
        room = max_chars - used
        if room < 200:
            break
        chunk = "\n### %s\n%s" % (rel, text)
        limit = min(per_file, room)
        if len(chunk) > limit:
            marker = "\n[مقتطع: ملف أطول من حصته]"
            chunk = chunk[:max(0, limit - len(marker))] + marker
            truncated_files += 1
        out.append(chunk)
        used += len(chunk) + 1
        included += 1
    text = "\n".join(out)[:max_chars]
    return {"project": root.name, "files": len(files),
            "included": included,
            "omitted": len(files) - included,
            "truncated_files": truncated_files,
            "tree_shown": shown,
            "walk_truncated": walk_truncated,
            "redactions": redactions,
            "skipped": skipped, "symlinks": symlinks,
            "chars": len(text),
            "text": text}


def repo_diagram(root):
    """gitdiagram محلي: Mermaid من المجلدات واستيرادات بايثون."""
    root, files, skipped, walk_truncated = _walk_repo(root)
    tops = {}
    modules = {}
    for rel, path, _ in files:
        top = rel.split("/")[0] if "/" in rel else "(جذر)"
        tops[top] = tops.get(top, 0) + 1
        if path.suffix == ".py":
            modules[path.stem] = top
    edges = set()
    for rel, path, _ in files:
        text = _read_redacted(path) or ""
        src = rel.split("/")[0] if "/" in rel else "(جذر)"
        if path.suffix == ".py":
            for m in _re.finditer(r"(?m)^\s*(?:from|import)\s+"
                                  r"(?:lib\.)?([A-Za-z_]\w*)", text):
                dst = modules.get(m.group(1))
                if dst and dst != src:
                    edges.add((src, dst))
        elif path.suffix.lower() in (".ts", ".tsx", ".js", ".jsx",
                                     ".mjs", ".cjs"):
            # استيرادات JS/TS النسبية: تُحلّ لمجلدها الأعلى
            base = _Path(rel).parent
            for m in _re.finditer(
                    r"""(?:from|import|require\()\s*["']"""
                    r"""(\.{1,2}/[^"']+|@/[^"']+)["']""", text):
                spec = m.group(1)
                if spec.startswith("@/"):
                    target = _Path("src") / spec[2:]
                else:
                    target = base / spec
                parts = []
                for part in target.parts:
                    if part == "..":
                        if parts:
                            parts.pop()
                    elif part != ".":
                        parts.append(part)
                dst = parts[0] if len(parts) > 1 else "(جذر)"
                if dst in tops and dst != src:
                    edges.add((src, dst))
    def nid(name):
        return "n" + _re.sub(r"\W", "_", name)
    lines = ["flowchart TD",
             '  root["%s"]' % root.name]
    for top, count in sorted(tops.items(), key=lambda x: -x[1]):
        lines.append('  %s["%s (%d)"]' % (nid(top), top, count))
        lines.append("  root --> %s" % nid(top))
    for src, dst in sorted(edges):
        lines.append("  %s -.-> %s" % (nid(src), nid(dst)))
    return {"project": root.name, "files": len(files),
            "walk_truncated": walk_truncated,
            "top_dirs": tops, "import_edges": sorted(edges),
            "mermaid": "\n".join(lines)}


def repo_docs(root, query=None, limit=30):
    """deepwiki محلي: فهرس عناوين/دوال وبحث بالكلمات، بلا نموذج خارجي."""
    if isinstance(limit, bool) or not isinstance(limit, int) \
            or limit < 1:
        raise ValueError("limit رقم صحيح >= 1")
    root, files, skipped, walk_truncated = _walk_repo(root)
    index = []
    for rel, path, _ in files:
        if path.suffix.lower() not in (".md", ".py", ".kt", ".java",
                                       ".js", ".ts", ".tsx", ".jsx",
                                       ".mjs", ".cjs", ".sh"):
            continue
        text = _read_redacted(path)
        if text is None:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            m = _re.match(
                r"#{1,3}\s+(.+)|\s*(?:export\s+)?(?:default\s+)?"
                r"(?:async\s+)?(?:def|class|fun|function|interface|"
                r"type|enum|const|let|var)\s+([A-Za-z_$][\w$]*)",
                line)
            if m:
                index.append({"file": rel, "line": i,
                              "title": (m.group(1) or m.group(2)).strip()})
    hits = []
    if query:
        terms = [t for t in _re.split(r"\s+", str(query).lower()) if t]
        scored = []
        for e in index:
            title = e["title"].lower()
            hay = (e["file"] + " " + title).lower()
            if all(t in hay for t in terms):
                # ترتيب: عنوان مطابق > عنوان يحوي > اسم ملف فقط
                score = sum(3 if t == title else
                            2 if t in title else 1 for t in terms)
                scored.append((-score, e["file"], e["line"], e))
        hits = [e for *_, e in sorted(scored)][:limit]
    return {"project": root.name, "index_entries": len(index),
            "index": index[:500],
            "index_truncated": len(index) > 500,
            "walk_truncated": walk_truncated,
            "query": query, "hits": hits,
            "note": "بحث محلي في الفهرس فقط؛ لا إجابة مولّدة بلا مصدر"}


def repo_reverse_prompt(root):
    """gitreverse محلي: برومبت بناء مشابه من الصفر من البنية فقط."""
    root, files, skipped, walk_truncated = _walk_repo(root)
    diagram = repo_diagram(root)
    # عناوين README تُقرأ مباشرة: فهرس docs مقتطع عند 500
    # مدخل، وفي مشروع كبير قد يمتلئ قبل الوصول إلى README.
    headings = []
    for rel, path, _ in files:
        if "/" not in rel and rel.lower().startswith("readme"):
            text = _read_redacted(path) or ""
            headings = [m.group(1).strip() for m in _re.finditer(
                r"(?m)^#{1,3}\s+(.+)$", text)][:12]
            break
    exts = {}
    for rel, path, _ in files:
        exts[path.suffix or "(بلا)"] = exts.get(path.suffix or "(بلا)", 0) + 1
    manifests = sorted({rel for rel, path, _ in files
                        if path.name.lower() in _MANIFESTS})[:10]
    entrypoints = sorted(
        {rel for rel, path, _ in files
         if path.stem.lower() in _ENTRY_STEMS})[:10]
    has_tests = any("test" in rel.lower().split("/")[0]
                    or path.name.lower().startswith("test_")
                    for rel, path, _ in files)
    symlinks = _symlink_summary(root)
    prompt = "\n".join([
        "ابنِ من الصفر مشروعًا مشابهًا في الغرض لمشروع «%s» "
        "دون نسخ أي كود أو نص أو أصل منه." % root.name,
        "البنية المرصودة: %s" % diagram["top_dirs"],
        "أنواع الملفات: %s" % dict(sorted(exts.items(),
                                          key=lambda x: -x[1])[:8]),
        "عناوين توثيق مرصودة: %s" % (headings or "لا README"),
        "بيانات بناء مرصودة: %s" % (manifests or "لا شيء"),
        "نقاط دخول مرصودة: %s" % (entrypoints or "لا شيء"),
        "اختبارات مرصودة: %s" % ("نعم" if has_tests else "لا"),
        "روابط رمزية مرصودة: %s" % symlinks,
        "المطلوب: خطة وحدات، واجهات، اختبارات، وحدود أمان؛ "
        "أنماط عامة فقط، ترخيص واضح، ولا تشغيل خارجي ولا كوكيز.",
    ])
    return {"project": root.name, "files": len(files),
            "walk_truncated": walk_truncated,
            "manifests": manifests, "entrypoints": entrypoints,
            "has_tests": has_tests, "symlinks": symlinks,
            "prompt": prompt}


def repo_browse(root, query=None, limit=50):
    """github1s محلي قراءة فقط: شجرة وبحث اسم/محتوى بلا تحرير."""
    if isinstance(limit, bool) or not isinstance(limit, int) \
            or limit < 1:
        raise ValueError("limit رقم صحيح >= 1")
    root, files, skipped, walk_truncated = _walk_repo(root)
    tree = [{"path": rel, "bytes": size} for rel, _, size in files]
    hits = []
    if query:
        q = str(query).lower()
        for rel, path, _ in files:
            if q in rel.lower():
                hits.append({"path": rel, "where": "name"})
                continue
            text = _read_redacted(path)
            if text and q in text.lower():
                line = next(i for i, x in enumerate(
                    text.splitlines(), 1) if q in x.lower())
                hits.append({"path": rel, "where": "content",
                             "line": line})
            if len(hits) >= limit:
                break
    audit = repo_symlinks(root)
    return {"project": root.name, "files": len(files),
            "symlinks": audit["examples"],
            "symlink_summary": {k: audit[k] for k in (
                "total", "scopes", "categories", "broken_internal",
                "broken_unknown", "max_chain", "cycles",
                "duplicate_targets", "truncated",
                "recommendations")},
            "tree": tree[:1000],
            "tree_truncated": len(tree) > 1000,
            "walk_truncated": walk_truncated, "query": query,
            "hits": hits[:limit], "read_only": True,
            "note": "تصفح محلي؛ التحرير والكوميت بأدواتنا المحلية فقط"}

import json as _json


def dispatch(args):
    if args.action == "saving":
        return {"saving_pct": memory_saving_pct(args.baseline,
                                                args.candidate)}
    if args.action == "telemetry":
        return telemetry_audit(telemetry=args.telemetry,
                               vendor_services=args.vendor)
    if args.action == "gate":
        return {"reasons": adoption_gate(
            signed=not args.unsigned, preview=args.preview,
            marketplace_ok=not args.marketplace_broken,
            tried_locally=args.tried,
            license_clear=not args.license_unclear)}
    if args.action == "cost":
        return cost_ledger(args.sessions, args.tokens,
                           args.price)
    if args.action == "urls":
        return github_url_variants(args.url)
    if args.action == "digest":
        return repo_digest(args.path, max_chars=args.max_chars)
    if args.action == "diagram":
        return repo_diagram(args.path)
    if args.action == "docs":
        return repo_docs(args.path, query=args.query or None)
    if args.action == "reverse":
        return repo_reverse_prompt(args.path)
    if args.action == "links":
        return repo_symlinks(args.path)
    if args.action == "browse":
        return repo_browse(args.path, query=args.query or None)
    raise ValueError("إجراء غير معروف: %s" % args.action)


def _human(result):
    if "saving_pct" in result:
        return "توفير الذاكرة: %.1f%%" % result["saving_pct"]
    if "reasons" in result:
        return ("بوابة الاعتماد: " + ("مقبول" if not result["reasons"]
                else "؛ ".join(result["reasons"])))
    return _json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "rscode-kit",
        help="عدّة إعادة البناء والقياس الصادق أصلية "
             "(أنماط RSCode من الصفر): saving نسبة توفير "
             "ذاكرة، telemetry تدقيق تتبع، gate بوابة "
             "اعتماد محرر بديل، cost سجل تكلفة وكلاء "
             "بأسعار معلنة؛ urls روابط حيل GitHub بتحذير، "
             "digest/diagram/docs/reverse/browse بدائل محلية "
             "وlinks تدقيق روابط رمزية بلا اتباع هدف؛ "
             "لgitingest/gitdiagram/deepwiki/gitreverse/github1s")
    p.add_argument("action",
                   choices=["saving", "telemetry", "gate", "cost", "urls",
                 "digest", "diagram", "docs", "reverse", "browse",
                 "links"])
    p.add_argument("--baseline", type=float, default=0.0)
    p.add_argument("--candidate", type=float, default=0.0)
    p.add_argument("--telemetry", action="store_true")
    p.add_argument("--vendor", action="store_true")
    p.add_argument("--unsigned", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--marketplace-broken", action="store_true")
    p.add_argument("--tried", action="store_true")
    p.add_argument("--license-unclear", action="store_true")
    p.add_argument("--sessions", type=int, default=1)
    p.add_argument("--tokens", type=float, default=0.0)
    p.add_argument("--price", type=float, default=0.0)
    p.add_argument("--url", default="")
    p.add_argument("--path", default=".")
    p.add_argument("--query", default="")
    p.add_argument("--max-chars", type=int, default=120000)
    return p
