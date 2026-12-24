#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""لقطة نسخ احتياطي أسبوعية للاستوديو — بلا أسرار إطلاقًا.

تضم اللقطة (tar.gz في ``~/workspace/backups/``): كود الاستوديو
ووثائقه واختباراته وسكربتاته، و``config.example.yaml`` فقط من
الإعدادات (إعداد غير سري)، وتراكرات النشر من ``studio-work``.
تُستبعد صراحة وبالتحقق: ``config.yaml`` و``~/.config/qisas-studio``
والمفاتيح و``.env`` والبيئات الافتراضية و``runs`` والنسخ
الاحتياطية الداخلية وبيانات العملاء. قبل إتمام اللقطة يُفحص
محتواها: أسماء محظورة وأنماط مفاتيح عالية الثقة — أي إصابة
تحذف اللقطة وتفشل بصوت عالٍ (فشل مغلق). بصمة SHA-256 تُكتب
بجانب اللقطة، والاحتفاظ بآخر 4 لقطات أسبوعية فقط.
"""
import contextlib
import glob
import hashlib
import os
import re
import tarfile
import tempfile
from datetime import datetime

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_DIR = os.path.dirname(STUDIO_DIR)
DEFAULT_OUT_DIR = os.path.join(WORKSPACE_DIR, "backups")
KEEP = 4
PREFIX = "studio-weekly-"

# مجلدات الاستوديو الداخلة في اللقطة (كود/وثائق/اختبارات فقط).
INCLUDE_DIRS = ("lib", "tests", "docs", "scripts", "recipes",
                "assets", "examples", "config")
# ملفات جذرية داخلة — config.example.yaml هو الإعداد الوحيد.
INCLUDE_FILES = (
    "studio.py", "client_orders.py", "make_quote_cards.py",
    "AGENTS.md", "CHANGELOG.md", "README.md", "README-AR.md",
    "README_EN.md", "LICENSE", "LICENSE-COMMERCIAL-TEMPLATE.md",
    "config.example.yaml", "requirements.txt", "profiles.toml",
    "ensure-env.sh", "setup-env.sh", "setup.sh", ".gitignore",
)
# استبعاد صريح مهما كان الموضع.
EXCLUDE_DIRS = {"__pycache__", ".ruff_cache", ".git", "runs",
                "backups", "queue", "client-orders", "memory",
                "demo", "whisper-test-results", "round-packs",
                "free-keys", "skills"}
EXCLUDE_FILES = {"config.yaml", ".env"}
EXCLUDE_SUFFIXES = (".pyc", ".pyo", ".log", ".zip", ".mp4",
                    ".mp3", ".wav", ".onnx")
FORBIDDEN_NAME_RE = re.compile(
    r"(^|/)(config\.yaml|\.env(\..*)?|.*\.(pem|key)|"
    r"credentials(\..*)?|api[-_]?keys?(\..*)?|"
    r"secrets?(\..*)?)$", re.I)
# أنماط مفاتيح عالية الثقة (فحص محتوى، فشل مغلق عند الإصابة).
SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"ghp_[A-Za-z0-9]{36,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{32,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


class SnapshotError(RuntimeError):
    """فشل لقطة — رسالة عربية واضحة."""


def _included_studio_files(studio_dir):
    files = []
    for name in INCLUDE_FILES:
        path = os.path.join(studio_dir, name)
        if os.path.isfile(path):
            files.append((path, os.path.join("studio", name)))
    for dirname in INCLUDE_DIRS:
        base = os.path.join(studio_dir, dirname)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames
                           if d not in EXCLUDE_DIRS
                           and not d.startswith(".venv")]
            for name in sorted(filenames):
                if name in EXCLUDE_FILES:
                    continue
                if name.lower().endswith(EXCLUDE_SUFFIXES):
                    continue
                # config/ قد يحمل إعدادات حقيقية — أمثلة فقط.
                if dirname == "config" and "example" not in name:
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, studio_dir)
                files.append((path, os.path.join("studio", rel)))
    return files


def _tracker_files(workspace_dir):
    files = []
    patterns = (
        os.path.join(workspace_dir, "studio-work", "*",
                     "*tracker*.md"),
        os.path.join(workspace_dir, "studio-work", "*",
                     "published-tracker.md"),
    )
    seen = set()
    for pattern in patterns:
        for path in sorted(glob.glob(pattern)):
            if path in seen or not os.path.isfile(path):
                continue
            seen.add(path)
            rel = os.path.relpath(path, workspace_dir)
            files.append((path, rel))
    return files


def collect_files(studio_dir=None, workspace_dir=None):
    """قائمة (مسار، اسم داخل الأرشيف) — بلا أي مسار سري."""
    studio_dir = studio_dir or STUDIO_DIR
    workspace_dir = workspace_dir or WORKSPACE_DIR
    files = (_included_studio_files(studio_dir)
             + _tracker_files(workspace_dir))
    for _path, arcname in files:
        if FORBIDDEN_NAME_RE.search(arcname.replace(os.sep, "/")):
            raise SnapshotError(
                "ملف محظور في قائمة اللقطة: %s" % arcname)
    return files


def scan_for_secrets(files):
    """افحص محتوى الملفات الداخلة؛ ارجع قائمة إصابات."""
    hits = []
    for path, arcname in files:
        try:
            with open(path, encoding="utf-8", errors="strict") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                hits.append(arcname)
                break
    return hits


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prune(out_dir, keep=KEEP):
    """احتفظ بآخر keep لقطات أسبوعية (وبصماتها) فقط.

    غياب ملف البصمة طبيعي (لقطة قديمة بلا بصمة) فيُتخطى
    بالاسم؛ أي فشل حذف آخر يُجمَع ويُرفع SnapshotError بعد
    محاولة الكل (راتشت 2026-12-24) — ابتلاعه صامتًا كان
    يترك اللقطات تتراكم بلا حد ولا إنذار."""
    snaps = sorted(glob.glob(os.path.join(out_dir, PREFIX + "*.tar.gz")))
    removed = []
    failures = []
    for old in snaps[:-keep] if keep > 0 else snaps:
        for victim in (old, old + ".sha256"):
            try:
                os.remove(victim)
                removed.append(victim)
            except FileNotFoundError:
                continue
            except OSError as exc:
                failures.append("%s (%s)" % (victim, exc))
    if failures:
        raise SnapshotError(
            "تعذّر حذف لقطات قديمة أثناء التقليم: %s"
            % "، ".join(failures))
    return removed


def make_snapshot(out_dir=None, studio_dir=None, workspace_dir=None,
                  keep=KEEP, now=None):
    """أنشئ لقطة أسبوعية متحققًا منها؛ ارجع تقريرًا."""
    out_dir = os.path.abspath(out_dir or DEFAULT_OUT_DIR)
    os.makedirs(out_dir, exist_ok=True)
    files = collect_files(studio_dir, workspace_dir)
    hits = scan_for_secrets(files)
    if hits:
        raise SnapshotError(
            "فحص الأسرار وجد أنماط مفاتيح في: %s — لا لقطة"
            % "، ".join(hits))
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    snap_path = os.path.join(out_dir, PREFIX + stamp + ".tar.gz")
    # مؤقت عشوائي 0600 (تدقيق 2026-12-20): الاسم المتوقع
    # snap+لاحقة مؤقتة وملف البصمة كانا يتبعان رابطًا مزروعًا،
    # واللقطة نفسها تخرج 0644.
    fd, tmp_path = tempfile.mkstemp(
        dir=out_dir, prefix=".snapshot-", suffix=".part")
    os.close(fd)
    try:
        with tarfile.open(tmp_path, "w:gz") as tar:
            for path, arcname in files:
                tar.add(path, arcname=arcname)
        # تحقق من الأرشيف نفسه: لا اسم محظور داخله.
        with tarfile.open(tmp_path, "r:gz") as tar:
            names = tar.getnames()
        bad = [n for n in names if FORBIDDEN_NAME_RE.search(n)]
        if bad:
            raise SnapshotError("أسماء محظورة داخل اللقطة: %s"
                                % "، ".join(bad))
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, snap_path)
    except BaseException:
        # تنظيف أفضل-جهد: فشل الحذف لا يحجب الخطأ الأصلي.
        with contextlib.suppress(OSError):
            os.unlink(tmp_path)
        raise
    digest = _sha256(snap_path)
    fd, sha_tmp = tempfile.mkstemp(
        dir=out_dir, prefix=".snapshot-sha-", suffix=".part")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("%s  %s\n"
                     % (digest, os.path.basename(snap_path)))
        os.chmod(sha_tmp, 0o600)
        os.replace(sha_tmp, snap_path + ".sha256")
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(sha_tmp)
        raise
    removed = prune(out_dir, keep)
    return {
        "path": snap_path,
        "size_bytes": os.path.getsize(snap_path),
        "sha256": digest,
        "files": len(files),
        "archive_members": len(names),
        "secret_scan": "clean",
        "pruned": removed,
    }
