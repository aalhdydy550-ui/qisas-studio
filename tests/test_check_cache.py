#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات كاش الفحص والوضع السريع والقراءة فقط.

تحسينات UX بند 3 + أمر «اصلح» (2026-12-14): الفحص قراءة
فقط افتراضيًا — لا عينات تُكتب قبل الحكم ولا بعده بلا طلب
صريح — والكاش ببصمة ملف خارج المستودع، وquick يتخطى
الاستشاري المكلف مع إبقاء الفحوصات الستة.
"""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import check as check_lib
from lib import check_cache


def _make_video(out, duration=6):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i",
         "color=c=0x2a2a2a:s=720x1280:r=30:d=%s" % duration,
         "-f", "lavfi", "-i",
         "sine=frequency=440:sample_rate=48000:duration=%s" % duration,
         "-vf", "drawbox=x=600:y=20:w=100:h=100:color=0xE0AF5C:t=fill",
         "-t", str(duration), "-c:v", "libx264", "-preset",
         "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
         "-c:a", "aac", out],
        check=True, timeout=300)


def _snapshot(root):
    snap = {}
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            path = os.path.join(dirpath, name)
            st = os.stat(path)
            snap[os.path.relpath(path, root)] = (st.st_size,
                                                 st.st_mtime_ns)
    return snap


class TestCacheDir(unittest.TestCase):
    def test_explicit_wins(self):
        self.assertEqual(check_cache.cache_dir("/tmp/x", environ={}),
                         "/tmp/x")

    def test_env_override(self):
        env = {check_cache.CACHE_DIR_ENV: "/tmp/env-cache"}
        self.assertEqual(check_cache.cache_dir(environ=env),
                         "/tmp/env-cache")

    def test_xdg_default_outside_repo(self):
        env = {"XDG_CACHE_HOME": "/tmp/xdg"}
        self.assertEqual(
            check_cache.cache_dir(environ=env),
            os.path.join("/tmp/xdg", "qisas-studio", "check"))


class TestFingerprint(unittest.TestCase):
    def test_same_size_same_mtime_content_change_detected(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "v.mp4")
            with open(path, "wb") as f:
                f.write(b"A" * 300000)
            before = check_cache.fingerprint(path)
            st = os.stat(path)
            with open(path, "r+b") as f:
                f.seek(150000)
                f.write(b"B" * 1000)
            os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
            after = check_cache.fingerprint(path)
            self.assertEqual(before["video"]["size"],
                             after["video"]["size"])
            self.assertEqual(before["video"]["mtime_ns"],
                             after["video"]["mtime_ns"])
            self.assertNotEqual(check_cache.cache_key(before),
                                check_cache.cache_key(after))

    def test_ass_change_and_options_change_key(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            ass = os.path.join(td, "v.ass")
            with open(video, "wb") as f:
                f.write(b"V" * 1000)
            with open(ass, "w", encoding="utf-8") as f:
                f.write("Dialogue: one\n")
            base = check_cache.fingerprint(video, ass_path=ass)
            with open(ass, "w", encoding="utf-8") as f:
                f.write("Dialogue: two changed\n")
            self.assertNotEqual(
                check_cache.cache_key(base),
                check_cache.cache_key(
                    check_cache.fingerprint(video, ass_path=ass)))
            self.assertNotEqual(
                check_cache.cache_key(base),
                check_cache.cache_key(check_cache.fingerprint(
                    video, ass_path=ass,
                    options={"quick": True})))
            self.assertNotEqual(
                check_cache.cache_key(base),
                check_cache.cache_key(check_cache.fingerprint(
                    video, ass_path=ass,
                    options={"story_text": "قصة"})))


class TestCacheStore(unittest.TestCase):
    def test_roundtrip_and_corrupt_and_disabled(self):
        with tempfile.TemporaryDirectory() as td:
            video = os.path.join(td, "v.mp4")
            with open(video, "wb") as f:
                f.write(b"V" * 1000)
            cache = os.path.join(td, "cache")
            fp = check_cache.fingerprint(video)
            result = {"checks": [], "passed": True}
            self.assertIsNone(check_cache.get(fp, explicit_dir=cache))
            self.assertTrue(check_cache.put(fp, result,
                                            explicit_dir=cache))
            self.assertEqual(check_cache.get(fp, explicit_dir=cache),
                             result)
            # تعطيل بالبيئة: لا قراءة ولا كتابة.
            env = {check_cache.NO_CACHE_ENV: "1"}
            self.assertIsNone(check_cache.get(
                fp, explicit_dir=cache, environ=env))
            self.assertFalse(check_cache.put(
                fp, result, explicit_dir=cache, environ=env))
            # مدخل تالف = لا إصابة، لا استثناء.
            entry = os.path.join(
                cache, check_cache.cache_key(fp) + ".json")
            with open(entry, "w", encoding="utf-8") as f:
                f.write("{تالف")
            self.assertIsNone(check_cache.get(fp, explicit_dir=cache))


class TestRunChecksCacheQuickReadOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        cls.video = os.path.join(cls._td.name, "v.mp4")
        _make_video(cls.video)

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def test_default_is_read_only_no_samples(self):
        """انحدار «اصلح»: فحص افتراضي لا يكتب شيئًا إطلاقًا."""
        before = _snapshot(self._td.name)
        result = check_lib.run_checks(self.video)
        self.assertFalse(result["cached"])
        self.assertFalse(result["quick"])
        self.assertEqual(_snapshot(self._td.name), before)
        for rel in _snapshot(self._td.name):
            self.assertNotIn("samples", rel)

    def test_sample_video_refuses_without_allow_write(self):
        out_dir = os.path.join(self._td.name, "samples", "v")
        with self.assertRaises(check_lib.CheckError):
            check_lib.sample_video(self.video, out_dir)
        self.assertFalse(os.path.exists(out_dir))

    def test_cache_hit_skips_scan_and_change_misses(self):
        with tempfile.TemporaryDirectory() as cache:
            real_probe = check_lib.probe
            with mock.patch.object(check_lib, "probe",
                                   wraps=real_probe) as probe:
                first = check_lib.run_checks(
                    self.video, use_cache=True, cache_dir=cache)
                self.assertFalse(first["cached"])
                calls = probe.call_count
                second = check_lib.run_checks(
                    self.video, use_cache=True, cache_dir=cache)
                self.assertTrue(second["cached"])
                self.assertEqual(probe.call_count, calls,
                                 "إصابة الكاش أعادت المسح")
                self.assertEqual(second["checks"], first["checks"])
                self.assertEqual(second["passed"], first["passed"])
                self.assertIn("كاش الفحص",
                              check_lib.format_report(second))
            # تغيير الملف (حجم) يُبطل الإصابة.
            with open(self.video, "ab") as f:
                f.write(b"\0")
            try:
                third = check_lib.run_checks(
                    self.video, use_cache=True, cache_dir=cache)
                self.assertFalse(third["cached"])
            finally:
                with open(self.video, "r+b") as f:
                    f.truncate(os.path.getsize(self.video) - 1)

    def test_quick_keeps_core_skips_advisory(self):
        with tempfile.TemporaryDirectory() as cache:
            result = check_lib.run_checks(self.video, quick=True,
                                          cache_dir=cache)
            self.assertTrue(result["quick"])
            self.assertEqual(len(result["checks"]), 6)
            self.assertTrue(result["pacing"]["skipped"])
            self.assertIsNone(result["pacing"]["ok"])
            self.assertTrue(result["audio_qc"]["skipped"])
            self.assertTrue(result["similarity"]["skipped"])
            # الحكم من الأساسية وحدها (المدة 6ث تفشل هنا).
            self.assertEqual(
                result["passed"],
                all(c["ok"] for c in result["checks"]))
            self.assertIn("وضع سريع", check_lib.format_report(result))
            # quick يفعّل الكاش ضمنًا: الثانية إصابة.
            again = check_lib.run_checks(self.video, quick=True,
                                         cache_dir=cache)
            self.assertTrue(again["cached"])

    def test_quick_cache_write_only_outside_video_dir(self):
        before = _snapshot(self._td.name)
        with tempfile.TemporaryDirectory() as cache:
            check_lib.run_checks(self.video, quick=True,
                                 cache_dir=cache)
            self.assertTrue(os.listdir(cache))
        self.assertEqual(_snapshot(self._td.name), before)

    def test_combined_audio_pass_matches_separate(self):
        silences, levels = check_lib._silences_and_levels(self.video)
        self.assertEqual(silences,
                         check_lib.detect_silences(self.video))
        self.assertEqual(levels, check_lib.audio_levels(self.video))


if __name__ == "__main__":
    unittest.main()


class TestHotAssetCacheLru(unittest.TestCase):
    def test_lru_eviction_by_size_cap(self):
        cache = check_cache.HotAssetCache(max_bytes=10,
                                          max_entries=10)
        self.assertTrue(cache.put("a", b"12345"))
        self.assertTrue(cache.put("b", b"12345"))
        self.assertEqual(cache.get("a"), b"12345")  # a صار ساخنًا
        self.assertTrue(cache.put("c", b"12345"))
        self.assertIsNone(cache.get("b"))  # الأقل استخدامًا أُخلي
        self.assertEqual(cache.get("a"), b"12345")
        stats = cache.stats()
        self.assertLessEqual(stats["bytes"], 10)
        self.assertGreaterEqual(stats["evictions"], 1)

    def test_oversize_asset_rejected_not_evicting_all(self):
        cache = check_cache.HotAssetCache(max_bytes=4)
        self.assertTrue(cache.put("a", b"12"))
        self.assertFalse(cache.put("big", b"12345"))
        self.assertEqual(cache.get("a"), b"12")
        with self.assertRaises(ValueError):
            check_cache.HotAssetCache(max_bytes=0)
        with self.assertRaises(ValueError):
            cache.put("x", "not-bytes")

    def test_disk_prune_by_total_bytes_oldest_first(self):
        with tempfile.TemporaryDirectory() as td:
            paths = []
            for i in range(3):
                path = os.path.join(td, "e%d.json" % i)
                with open(path, "wb") as fh:
                    fh.write(b"x" * 100)
                os.utime(path, (time.time() - 100 + i,
                                time.time() - 100 + i))
                paths.append(path)
            evicted = check_cache.prune_directory(
                td, max_entries=200, max_total_bytes=150,
                max_age_seconds=10 ** 9)
            self.assertEqual(evicted, 2)
            self.assertFalse(os.path.exists(paths[0]))
            self.assertFalse(os.path.exists(paths[1]))
            self.assertTrue(os.path.exists(paths[2]))
