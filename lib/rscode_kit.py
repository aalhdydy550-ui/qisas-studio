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
            or not isinstance(value, (int, float)) \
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
              ".venv", "venv", "dist", ".idea"}
_BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4",
               ".mp3", ".wav", ".ogg", ".apk", ".zip", ".gz",
               ".pyc", ".so", ".onnx", ".bin", ".pdf", ".ico"}
_SECRET_NAME = _re.compile(
    r"(^\.env|credential|secret|\.pem$|\.key$|id_rsa|"
    r"\.keystore$|\.jks$|^service\.json$|^auth\.json$|^\.netrc$)",
    _re.I)
_SECRET_LINE = _re.compile(
    r"(?i)(api[_-]?key|token|password|passwd|secret|authorization)"
    r"([\"']?\s*[:=]\s*[\"']?)(\S+?)((?=[\"',\s])|$)")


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


def _walk_repo(root, max_files=4000):
    root = _Path(root).expanduser()
    if not root.is_dir():
        raise ValueError("مجلد مشروع غير موجود: %s" % root)
    files, skipped = [], {"secret": 0, "binary": 0, "large": 0}
    for dirpath, dirnames, filenames in _os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in _SKIP_DIRS
                             and not d.startswith(".git"))
        for name in sorted(filenames):
            path = _Path(dirpath) / name
            rel = str(path.relative_to(root))
            if _SECRET_NAME.search(name):
                skipped["secret"] += 1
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
                return root, files, skipped
    return root, files, skipped


def _read_redacted(path):
    try:
        text = path.read_text(encoding="utf-8", errors="strict")
    except (OSError, UnicodeDecodeError):
        return None
    return _SECRET_LINE.sub(r"\1\2[محذوف]", text)


def repo_digest(root, max_chars=120000):
    """gitingest محلي: شجرة + نص الملفات في نص واحد، بلا أسرار."""
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) \
            or max_chars < 1000:
        raise ValueError("max_chars رقم صحيح >= 1000")
    root, files, skipped = _walk_repo(root)
    out = ["# Digest محلي: %s" % root.name,
           "ملفات: %d | متخطاة: %s" % (len(files), skipped), "",
           "## الشجرة"]
    out += ["- %s (%dB)" % (rel, size) for rel, _, size in files]
    out.append("\n## المحتوى")
    used = sum(len(x) for x in out)
    included = 0
    for rel, path, _ in files:
        text = _read_redacted(path)
        if text is None:
            continue
        chunk = "\n### %s\n%s" % (rel, text)
        if used + len(chunk) > max_chars:
            chunk = chunk[:max(0, max_chars - used)] + "\n[مقتطع عند السقف]"
            out.append(chunk)
            included += 1
            break
        out.append(chunk)
        used += len(chunk)
        included += 1
    return {"project": root.name, "files": len(files),
            "included": included, "skipped": skipped,
            "chars": sum(len(x) for x in out),
            "text": "\n".join(out)}


def repo_diagram(root):
    """gitdiagram محلي: Mermaid من المجلدات واستيرادات بايثون."""
    root, files, skipped = _walk_repo(root)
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
            "top_dirs": tops, "import_edges": sorted(edges),
            "mermaid": "\n".join(lines)}


def repo_docs(root, query=None, limit=30):
    """deepwiki محلي: فهرس عناوين/دوال وبحث بالكلمات، بلا نموذج خارجي."""
    root, files, skipped = _walk_repo(root)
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
        for e in index:
            hay = (e["file"] + " " + e["title"]).lower()
            if all(t in hay for t in terms):
                hits.append(e)
        hits = hits[:limit]
    return {"project": root.name, "index_entries": len(index),
            "index": index[:500], "query": query, "hits": hits,
            "note": "بحث محلي في الفهرس فقط؛ لا إجابة مولّدة بلا مصدر"}


def repo_reverse_prompt(root):
    """gitreverse محلي: برومبت بناء مشابه من الصفر من البنية فقط."""
    root, files, skipped = _walk_repo(root)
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
    prompt = "\n".join([
        "ابنِ من الصفر مشروعًا مشابهًا في الغرض لمشروع «%s» "
        "دون نسخ أي كود أو نص أو أصل منه." % root.name,
        "البنية المرصودة: %s" % diagram["top_dirs"],
        "أنواع الملفات: %s" % dict(sorted(exts.items(),
                                          key=lambda x: -x[1])[:8]),
        "عناوين توثيق مرصودة: %s" % (headings or "لا README"),
        "المطلوب: خطة وحدات، واجهات، اختبارات، وحدود أمان؛ "
        "أنماط عامة فقط، ترخيص واضح، ولا تشغيل خارجي ولا كوكيز.",
    ])
    return {"project": root.name, "files": len(files),
            "prompt": prompt}


def repo_browse(root, query=None, limit=50):
    """github1s محلي قراءة فقط: شجرة وبحث اسم/محتوى بلا تحرير."""
    root, files, skipped = _walk_repo(root)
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
    return {"project": root.name, "files": len(files),
            "tree": tree[:1000], "query": query,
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
    if args.action == "browse":
        return repo_browse(args.path, query=args.query or None)
    raise ValueError("إجراء غير معروف: %s" % args.action)


def _human(result):
    if "saving_pct" in result:
        return "توفير الذاكرة: %.1f%%" % result["saving_pct"]
    if "reasons" in result:
        return ("بوابة الاعتماد: " + ("مقبول" if not result["reasons"]
                else "؛ ".join(result["reasons"])))
    return _json.dumps(result, ensure_ascii=False)


def register(subparsers):
    p = subparsers.add_parser(
        "rscode-kit",
        help="عدّة إعادة البناء والقياس الصادق أصلية "
             "(أنماط RSCode من الصفر): saving نسبة توفير "
             "ذاكرة، telemetry تدقيق تتبع، gate بوابة "
             "اعتماد محرر بديل، cost سجل تكلفة وكلاء "
             "بأسعار معلنة؛ urls روابط حيل GitHub بتحذير، "
             "digest/diagram/docs/reverse/browse بدائل محلية "
             "لgitingest/gitdiagram/deepwiki/gitreverse/github1s")
    p.add_argument("action",
                   choices=["saving", "telemetry", "gate", "cost", "urls",
                 "digest", "diagram", "docs", "reverse", "browse"])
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
