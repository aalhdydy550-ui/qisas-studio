#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مقارنة بوابة الدفع ضد البعيد (2026-12-16).

الدرس: علامة آخر دفع قفزت فوق lib/daily_brief.py واختباره
فقالت البوابة «0 ملفات معدلة» رغم اختلافهما عن البعيد.
الحسم الآن لبصمة blob ضد البعيد نفسه، والعلامة مساعدة فقط،
وتعذر البعيد فشل مغلق بـ«لم يُتحقق من البعيد» لا صفر مدّعى.
وهدوء ضد حد معدل GitHub (429): كاش بصمات 15 دقيقة يغني
التشغيلات المتقاربة عن النداءات، وعند 429 لا إعادة داخل
التشغيل وتهدئة محفوظة متصاعدة تمنع الطرق في التشغيل
التالي — بلا تجاوز حدود وبلا تبديل مزود.
"""
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import pre_push_gate as gate


def _write(path, text="x\n", mtime=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


def _fake_runner(tree):
    """runner مجلدات وهمي: tree = {path: [مدخلات]}."""
    def runner(path):
        if path not in tree:
            raise gate.PrePushGateError("لا مجلد %s" % path)
        return tree[path]
    return runner


def _entry(path, sha, kind="file"):
    return {"name": os.path.basename(path), "path": path,
            "type": kind, "sha": sha}


class TestBlobSha(unittest.TestCase):
    def test_known_git_vectors(self):
        # قيم git المعروفة: blob فارغ و«test content\n».
        self.assertEqual(
            gate.blob_sha_bytes(b""),
            "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(
            gate.blob_sha_bytes(b"test content\n"),
            "d670460b4b4aece5915caf5c68d12f560a9fe3e4")

    def test_local_file_and_symlink(self):
        td = tempfile.mkdtemp(prefix="gate-blob-")
        self.addCleanup(shutil.rmtree, td, True)
        path = _write(os.path.join(td, "a.txt"), "test content\n")
        self.assertEqual(
            gate.local_blob_sha(path),
            "d670460b4b4aece5915caf5c68d12f560a9fe3e4")
        link = os.path.join(td, "link.txt")
        os.symlink("a.txt", link)
        self.assertEqual(gate.local_blob_sha(link),
                         gate.blob_sha_bytes(b"a.txt"))


class TestCompareWithRemote(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="gate-remote-")
        self.addCleanup(shutil.rmtree, self.td, True)

    def test_changed_new_missing_identical(self):
        _write(os.path.join(self.td, "lib", "same.py"), "same\n")
        _write(os.path.join(self.td, "lib", "diff.py"), "new\n")
        _write(os.path.join(self.td, "lib", "brand.py"), "brand\n")
        remote = {
            "lib/same.py": gate.blob_sha_bytes(b"same\n"),
            "lib/diff.py": gate.blob_sha_bytes(b"old\n"),
            "lib/gone.py": gate.blob_sha_bytes(b"gone\n"),
        }
        report = gate.compare_with_remote(self.td, remote)
        self.assertEqual(report["changed"], ["lib/diff.py"])
        self.assertEqual(report["new"], ["lib/brand.py"])
        self.assertEqual(report["missing_locally"],
                         ["lib/gone.py"])
        self.assertEqual(report["identical"], 1)

    def test_new_respects_gitignore_and_skip_rules(self):
        _write(os.path.join(self.td, ".gitignore"),
               "queue/\n*.mp4\n*token*\n")
        _write(os.path.join(self.td, "queue", "job.json"))
        _write(os.path.join(self.td, "clip.mp4"))
        _write(os.path.join(self.td, "api-token.txt"))
        _write(os.path.join(self.td, "config.yaml"))
        _write(os.path.join(self.td, "run.log"))
        _write(os.path.join(self.td, ".venv-x", "lib.py"))
        _write(os.path.join(self.td, "real.py"))
        report = gate.compare_with_remote(
            self.td, {".gitignore": gate.blob_sha_bytes(
                b"queue/\n*.mp4\n*token*\n")})
        self.assertEqual(report["new"], ["real.py"])

    def test_new_source_py_never_hidden_by_token_pattern(self):
        # درس 2026-12-19: نمط *token* ابتلع ملفي حارس
        # التوكنز الجديدين ففاتا اكتشاف البوابة التلقائي.
        _write(os.path.join(self.td, ".gitignore"), "*token*\n")
        _write(os.path.join(self.td, "lib", "token_guard.py"))
        _write(os.path.join(self.td, "tests",
                            "test_token_guard.py"))
        _write(os.path.join(self.td, "scripts",
                            "token_tool.py"))
        _write(os.path.join(self.td, "api-token.txt"))
        report = gate.compare_with_remote(
            self.td, {".gitignore": gate.blob_sha_bytes(
                b"*token*\n")})
        self.assertEqual(report["new"], [
            "lib/token_guard.py",
            "scripts/token_tool.py",
            "tests/test_token_guard.py"])

    def test_tracked_but_gitignored_still_compared(self):
        # موجود بالبعيد = متتبَّع فعليًا؛ التجاهل لا يخفي اختلافه.
        _write(os.path.join(self.td, ".gitignore"),
               "client-orders/\n")
        _write(os.path.join(self.td, "client-orders", "a.md"),
               "جديد\n")
        remote = {"client-orders/a.md":
                  gate.blob_sha_bytes("قديم\n".encode())}
        report = gate.compare_with_remote(self.td, remote)
        self.assertEqual(report["changed"],
                         ["client-orders/a.md"])


class TestFetchRemoteShas(unittest.TestCase):
    def test_recurses_directories(self):
        tree = {
            "/": [_entry("lib", "d1", "dir"),
                  _entry("README.md", "aaa")],
            "lib": [_entry("lib/a.py", "bbb"),
                    _entry("lib/sub", "d2", "dir")],
            "lib/sub": [_entry("lib/sub/b.py", "ccc")],
        }
        shas = gate.fetch_remote_shas(runner=_fake_runner(tree))
        self.assertEqual(shas, {"README.md": "aaa",
                                "lib/a.py": "bbb",
                                "lib/sub/b.py": "ccc"})

    def test_empty_remote_refused(self):
        with self.assertRaises(gate.PrePushGateError):
            gate.fetch_remote_shas(runner=_fake_runner({"/": []}))

    def test_bad_cli_is_unverified_not_zero(self):
        td = tempfile.mkdtemp(prefix="gate-cache-")
        self.addCleanup(shutil.rmtree, td, True)
        with self.assertRaises(gate.PrePushGateError):
            gate.fetch_remote_shas(
                cli="/nonexistent/github",
                cache_path=os.path.join(td, "cache.json"))

    def test_rate_limit_no_close_retry_then_cooldown(self):
        # 429: محاولة واحدة فقط بلا إعادة داخل التشغيل،
        # وتهدئة محفوظة تمنع أي نداء في التشغيل التالي
        # المتقارب — ثم يعود الجلب بعد انتهائها.
        import json as _json
        from unittest import mock

        class Proc:
            def __init__(self, rc, out="", err=""):
                self.returncode, self.stdout, self.stderr = \
                    rc, out, err

        td = tempfile.mkdtemp(prefix="gate-429-")
        self.addCleanup(shutil.rmtree, td, True)
        cache = os.path.join(td, "cache.json")
        ok_payload = _json.dumps({"ok": True, "result": {
            "content": [{"text": _json.dumps(
                [_entry("a.py", "aaa")])}]}})
        t0 = 1700000000.0
        with mock.patch.object(
                gate.subprocess, "run",
                return_value=Proc(
                    1, err="HTTP 429: too many requests")) as run:
            with self.assertRaises(gate.RateLimitedError) as ctx:
                gate.fetch_remote_shas(cli="github",
                                       cache_path=cache, now=t0)
        self.assertEqual(run.call_count, 1,
                         "لا إعادة محاولة داخل التشغيل عند 429")
        self.assertIn("429", str(ctx.exception))
        self.assertEqual(ctx.exception.cooldown_until,
                         t0 + gate.RATE_LIMIT_BASE_COOLDOWN)
        # تشغيل متقارب أثناء التهدئة: صفر نداءات GitHub.
        with mock.patch.object(gate.subprocess, "run") as run:
            with self.assertRaises(gate.RateLimitedError):
                gate.fetch_remote_shas(cli="github",
                                       cache_path=cache,
                                       now=t0 + 60)
            # وحتى refresh لا يتجاوز التهدئة.
            with self.assertRaises(gate.RateLimitedError):
                gate.fetch_remote_shas(cli="github",
                                       cache_path=cache,
                                       now=t0 + 60, refresh=True)
        self.assertEqual(run.call_count, 0)
        # بعد انتهاء التهدئة يعود الجلب وينجح ويصفّر العدّاد.
        with mock.patch.object(
                gate.subprocess, "run",
                return_value=Proc(0, out=ok_payload)):
            shas = gate.fetch_remote_shas(
                cli="github", cache_path=cache,
                now=t0 + gate.RATE_LIMIT_BASE_COOLDOWN + 1)
        self.assertEqual(shas, {"a.py": "aaa"})
        state = gate._load_remote_state(cache)
        self.assertEqual(state["consecutive_429"], 0)
        self.assertEqual(state["cooldown_until"], 0)


class TestRemoteCacheCooldown(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="gate-cache-")
        self.addCleanup(shutil.rmtree, self.td, True)
        self.cache = os.path.join(self.td, "cache.json")
        self.tree = {"/": [_entry("a.py", "aaa")]}
        self.t0 = 1700000000.0

    def _counting_runner(self, calls):
        base = _fake_runner(self.tree)

        def runner(path):
            calls.append(path)
            return base(path)
        return runner

    def test_fresh_cache_skips_github_calls(self):
        calls = []
        shas, info = gate.fetch_remote_shas_info(
            runner=self._counting_runner(calls),
            cache_path=self.cache, now=self.t0)
        self.assertEqual(info["source"], "live")
        self.assertEqual(len(calls), 1)

        def boom(path):
            raise AssertionError("لا نداء GitHub مع كاش طازج")
        shas2, info2 = gate.fetch_remote_shas_info(
            runner=boom, cache_path=self.cache,
            now=self.t0 + 300)
        self.assertEqual(shas2, shas)
        self.assertEqual(info2["source"], "cache")
        self.assertEqual(info2["cache_age_seconds"], 300)

    def test_expired_cache_refetches_and_refresh_forces(self):
        gate.fetch_remote_shas(runner=_fake_runner(self.tree),
                               cache_path=self.cache, now=self.t0)
        calls = []
        _shas, info = gate.fetch_remote_shas_info(
            runner=self._counting_runner(calls),
            cache_path=self.cache,
            now=self.t0 + gate.REMOTE_CACHE_TTL + 1)
        self.assertEqual(info["source"], "live")
        self.assertEqual(len(calls), 1)
        # refresh يتجاهل حتى الكاش الطازج.
        calls = []
        _shas, info = gate.fetch_remote_shas_info(
            runner=self._counting_runner(calls),
            cache_path=self.cache,
            now=self.t0 + gate.REMOTE_CACHE_TTL + 2,
            refresh=True)
        self.assertEqual(info["source"], "live")
        self.assertEqual(len(calls), 1)

    def test_cache_for_other_remote_ignored(self):
        gate.fetch_remote_shas(runner=_fake_runner(self.tree),
                               cache_path=self.cache, now=self.t0)
        calls = []
        _shas, info = gate.fetch_remote_shas_info(
            owner="someone-else",
            runner=self._counting_runner(calls),
            cache_path=self.cache, now=self.t0 + 10)
        self.assertEqual(info["source"], "live")
        self.assertEqual(len(calls), 1)

    def test_corrupt_cache_ignored_not_fatal(self):
        _write(self.cache, "ليس json{{{")
        shas, info = gate.fetch_remote_shas_info(
            runner=_fake_runner(self.tree),
            cache_path=self.cache, now=self.t0)
        self.assertEqual(shas, {"a.py": "aaa"})
        self.assertEqual(info["source"], "live")

    def test_cooldown_doubles_and_retry_after_is_floor(self):
        def limited(path):
            raise gate.RateLimitedError("429")
        with self.assertRaises(gate.RateLimitedError) as ctx:
            gate.fetch_remote_shas(runner=limited,
                                   cache_path=self.cache,
                                   now=self.t0)
        first = ctx.exception.cooldown_until
        self.assertEqual(first - self.t0,
                         gate.RATE_LIMIT_BASE_COOLDOWN)
        # 429 ثانٍ بعد انتهاء التهدئة: تتضاعف.
        with self.assertRaises(gate.RateLimitedError) as ctx:
            gate.fetch_remote_shas(runner=limited,
                                   cache_path=self.cache,
                                   now=first + 1)
        self.assertEqual(ctx.exception.cooldown_until
                         - (first + 1),
                         gate.RATE_LIMIT_BASE_COOLDOWN * 2)
        # Retry-After المعلن حد أدنى لا يُنقص.
        self.assertEqual(gate._cooldown_seconds(1, 3600), 3600)
        self.assertEqual(
            gate._cooldown_seconds(99),
            gate.RATE_LIMIT_MAX_COOLDOWN)
        self.assertEqual(
            gate._parse_retry_after("429 Retry-After: 1800"),
            1800)
        self.assertIsNone(gate._parse_retry_after("429 فقط"))

    def test_stale_cache_not_served_during_cooldown(self):
        gate.fetch_remote_shas(runner=_fake_runner(self.tree),
                               cache_path=self.cache, now=self.t0)
        later = self.t0 + gate.REMOTE_CACHE_TTL + 100

        def limited(path):
            raise gate.RateLimitedError("429")
        with self.assertRaises(gate.RateLimitedError):
            gate.fetch_remote_shas(runner=limited,
                                   cache_path=self.cache,
                                   now=later)
        # الكاش المنتهي موجود على القرص لكنه لا يُقدَّم
        # كمتحقق أثناء التهدئة.
        def boom(path):
            raise AssertionError("لا نداء أثناء التهدئة")
        with self.assertRaises(gate.RateLimitedError):
            gate.fetch_remote_shas(runner=boom,
                                   cache_path=self.cache,
                                   now=later + 60)

    def test_non_rate_limit_failure_sets_no_cooldown(self):
        def broken(path):
            raise gate.PrePushGateError("الشبكة مقطوعة")
        with self.assertRaises(gate.PrePushGateError):
            gate.fetch_remote_shas(runner=broken,
                                   cache_path=self.cache,
                                   now=self.t0)
        # المحاولة التالية مسموحة فورًا (لا تهدئة لغير 429).
        shas = gate.fetch_remote_shas(
            runner=_fake_runner(self.tree),
            cache_path=self.cache, now=self.t0 + 5)
        self.assertEqual(shas, {"a.py": "aaa"})

    def test_write_marker_invalidates_sibling_cache(self):
        marker = os.path.join(self.td, "last-push-marker")
        sibling = os.path.join(self.td,
                               gate.REMOTE_CACHE_NAME)
        gate.fetch_remote_shas(runner=_fake_runner(self.tree),
                               cache_path=sibling, now=self.t0)
        self.assertTrue(os.path.exists(sibling))
        gate.write_marker(marker, when=self.t0)
        self.assertFalse(os.path.exists(sibling),
                         "الدفع غيّر البعيد فالكاش يُبطل")

    def test_resolve_changed_reports_cache_source(self):
        _write(os.path.join(self.td, "a.py"), "same\n")
        remote = {"a.py": gate.blob_sha_bytes(b"same\n")}
        tree = {"/": [_entry(p, s) for p, s in remote.items()]}
        # الكاش خارج جذر المقارنة حتى لا يُعدّ ملفًا جديدًا.
        cache_dir = tempfile.mkdtemp(prefix="gate-cache-out-")
        self.addCleanup(shutil.rmtree, cache_dir, True)
        cache = os.path.join(cache_dir, "cache.json")
        gate.fetch_remote_shas(runner=_fake_runner(tree),
                               cache_path=cache, now=self.t0)

        def boom(path):
            raise AssertionError("لا نداء GitHub مع كاش طازج")
        resolved = gate.resolve_changed(
            self.td, since_ts=None, runner=boom,
            cache_path=cache, now=self.t0 + 120)
        self.assertTrue(resolved["remote_verified"])
        self.assertEqual(resolved["remote_source"], "cache")
        self.assertEqual(
            resolved["remote_cache_age_seconds"], 120)
        self.assertEqual(resolved["changed"], [])


class TestResolveChanged(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="gate-resolve-")
        self.addCleanup(shutil.rmtree, self.td, True)

    def _tree_for(self, remote):
        return {"/": [_entry(p, s) for p, s in remote.items()]}

    def test_fresh_marker_but_remote_differs_is_caught(self):
        # حالة الدرس نفسها: ملفان أقدم من العلامة (العلامة
        # قفزت فوقهما) لكن بصمتيهما مختلفتان عن البعيد.
        old = time.time() - 10000
        _write(os.path.join(self.td, "lib", "daily_brief.py"),
               "إصلاح\n", mtime=old)
        os.makedirs(os.path.join(self.td, "tests"),
                    exist_ok=True)
        _write(os.path.join(self.td, "tests",
                            "test_daily_brief.py"),
               "اختبار\n", mtime=old)
        marker_ts = time.time()  # علامة حديثة بعد الملفين
        self.assertEqual(
            gate.changed_since(self.td, marker_ts), [],
            "العلامة وحدها عمياء — هذه هي المشكلة الأصلية")
        remote = {
            "lib/daily_brief.py":
                gate.blob_sha_bytes("قبل الإصلاح\n".encode()),
            "tests/test_daily_brief.py":
                gate.blob_sha_bytes("قبل\n".encode()),
        }
        # المجلدات في الشجرة الوهمية مسطحة للتبسيط.
        tree = {"/": [_entry(p, s) for p, s in remote.items()]}
        resolved = gate.resolve_changed(
            self.td, since_ts=marker_ts,
            runner=_fake_runner(tree))
        self.assertTrue(resolved["remote_verified"])
        self.assertEqual(
            resolved["changed"],
            ["lib/daily_brief.py",
             "tests/test_daily_brief.py"])
        self.assertEqual(resolved["marker_missed"],
                         resolved["changed"])

    def test_identical_to_remote_is_zero_verified(self):
        _write(os.path.join(self.td, "a.py"), "same\n")
        remote = {"a.py": gate.blob_sha_bytes(b"same\n")}
        resolved = gate.resolve_changed(
            self.td, since_ts=None,
            runner=_fake_runner(self._tree_for(remote)))
        self.assertTrue(resolved["remote_verified"])
        self.assertEqual(resolved["changed"], [])
        self.assertEqual(resolved["report"]["identical"], 1)
        # مجموعة البعيد لحارس اكتمال الدفعة.
        self.assertEqual(resolved["remote_files"], ["a.py"])

    def test_unreachable_remote_fails_closed(self):
        def boom(path):
            raise gate.PrePushGateError("الشبكة مقطوعة")
        with self.assertRaises(gate.PrePushGateError) as ctx:
            gate.resolve_changed(self.td, since_ts=time.time(),
                                 runner=boom)
        self.assertIn("لم يُتحقق من البعيد", str(ctx.exception))

    def test_unverified_override_never_claims_zero(self):
        def boom(path):
            raise gate.PrePushGateError("الشبكة مقطوعة")
        # علامة حديثة وقائمة فارغة: النتيجة «غير متحقق» صراحة،
        # لا «صفر تعديلات» مؤكد.
        resolved = gate.resolve_changed(
            self.td, since_ts=time.time(), runner=boom,
            allow_unverified=True)
        self.assertFalse(resolved["remote_verified"])
        self.assertEqual(resolved["remote_files"], [])
        self.assertEqual(resolved["source"], "marker-unverified")
        self.assertIn("لم يُتحقق من البعيد",
                      resolved["warning"])

    def test_unverified_without_marker_refused(self):
        def boom(path):
            raise gate.PrePushGateError("الشبكة مقطوعة")
        with self.assertRaises(gate.PrePushGateError) as ctx:
            gate.resolve_changed(self.td, since_ts=None,
                                 runner=boom,
                                 allow_unverified=True)
        self.assertIn("لم يُتحقق من البعيد", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
