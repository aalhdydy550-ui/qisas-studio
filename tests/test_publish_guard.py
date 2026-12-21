#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حارس النشر — جولة Ibrahim (v0.1.67)، المرحلة 1.

كلها على ملفات مؤقتة وقارئات وفحوصات وهمية؛ بلا شبكة.
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import publish_guard
from lib import schedule_watch


CLEAN_CAPTION = "قصة مؤثرة عن الصبر.\nالعبرة أن الصبر مفتاح الفرج."
BAD_CAPTION = "لو عايز الجزء الثاني اعمل متابعة واكتب تعليق."

FAKE_FB_PREFLIGHT = lambda **kw: {"ok": True}  # noqa: E731
FAKE_YT_PREFLIGHT = lambda *a, **kw: {"ok": True}  # noqa: E731
FAKE_YT_RUN = lambda *a, **kw: {"ok": True}  # noqa: E731


def _make_asset(tmpdir, platform="facebook", **overrides):
    video = os.path.join(tmpdir, "video.mp4")
    with open(video, "wb") as fh:
        fh.write(b"\x00" * 100)
    image = os.path.join(tmpdir, "cover.jpg")
    with open(image, "wb") as fh:
        fh.write(b"\x00" * 10)
    asset = {"platform": platform, "video": video,
             "caption": CLEAN_CAPTION, "image": image,
             "page_id": "1048148471706586",
             "title": "قصة الصبر",
             "description": "قصة مؤثرة عن الصبر.",
             "tags": ["قصص"], "token": "token.json"}
    asset.update(overrides)
    return asset


def _fb_preflights():
    return {"facebook_token": FAKE_FB_PREFLIGHT}


def _yt_preflights():
    return {"youtube": FAKE_YT_PREFLIGHT,
            "youtube_run": FAKE_YT_RUN}


class TestCheckAsset(unittest.TestCase):
    def test_rejects_missing_video_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir)
            asset["video"] = os.path.join(tmpdir, "nope.mp4")
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("غير موجود", str(ctx.exception))

    def test_rejects_missing_caption(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, caption="   ")
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("الكابشن", str(ctx.exception))

    def test_rejects_missing_image(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir)
            asset["image"] = os.path.join(tmpdir, "nope.jpg")
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("الصورة", str(ctx.exception))

    def test_rejects_excluded_almani_page(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir,
                                page_id="1317605784778181")
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("الألماني", str(ctx.exception))

    def test_rejects_non_original_content(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, original=False)
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("أصلي", str(ctx.exception))

    def test_rejects_follow_gate_flag(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, follow_gate=True)
            with self.assertRaises(publish_guard.PublishGuardError):
                publish_guard.check(asset,
                                    preflights=_fb_preflights())

    def test_rejects_keyword_comment_suppression(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(
                tmpdir, keyword_comment_suppression=True)
            with self.assertRaises(publish_guard.PublishGuardError):
                publish_guard.check(asset,
                                    preflights=_fb_preflights())


class TestCheckCaptionAndLimits(unittest.TestCase):
    def test_rejects_violating_caption(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, caption=BAD_CAPTION)
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("الكابشن مخالف", str(ctx.exception))

    def test_rejects_caption_over_facebook_limit(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, caption="قصة. " * 400)
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            self.assertIn("1024", str(ctx.exception))

    def test_rejects_youtube_title_over_limit(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, platform="youtube",
                                title="ع" * 101)
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(asset,
                                    preflights=_yt_preflights())
            self.assertIn("100", str(ctx.exception))

    def test_ok_facebook_calls_public_preflight(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            calls = []

            def fake(**kw):
                calls.append(kw)
                return {"ok": True}

            asset = _make_asset(tmpdir)
            result = publish_guard.check(
                asset, preflights={"facebook_token": fake})
            self.assertTrue(result["ok"])
            self.assertIn("facebook_token_preflight",
                          result["checks"])
            self.assertEqual(len(calls), 1)

    def test_ok_youtube_calls_both_public_preflights(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            calls = {"yt": 0, "run": 0}

            def fake_yt(*a, **kw):
                calls["yt"] += 1
                return {"ok": True}

            def fake_run(*a, **kw):
                calls["run"] += 1
                return {"ok": True}

            asset = _make_asset(tmpdir, platform="youtube")
            result = publish_guard.check(
                asset, preflights={"youtube": fake_yt,
                                   "youtube_run": fake_run})
            self.assertTrue(result["ok"])
            self.assertIn("youtube_preflight", result["checks"])
            self.assertIn("run_preflight", result["checks"])
            self.assertEqual(calls, {"yt": 1, "run": 1})

    def test_preflight_failure_becomes_guard_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            def failing(**kw):
                raise Exception("توكن فيسبوك غير صالح")

            asset = _make_asset(tmpdir)
            with self.assertRaises(publish_guard.PublishGuardError) \
                    as ctx:
                publish_guard.check(
                    asset, preflights={"facebook_token": failing})
            self.assertIn("توكن فيسبوك", str(ctx.exception))

    def test_tiktok_stale_token_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            def stale(platform, studio_dir=None):
                return {"platform": platform, "stale": True,
                        "message": "توكن تيك توك قديم"}

            asset = _make_asset(tmpdir, platform="tiktok")
            with self.assertRaises(publish_guard.PublishGuardError):
                publish_guard.check(
                    asset, preflights={"token_freshness": stale})

    def test_no_private_check_functions_called(self):
        # الحارس لا يستدعي الدوال الخاصة من خارج وحدتها:
        # لا ذكر لها كاستدعاء في مصدر الوحدة إطلاقًا.
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "lib", "publish_guard.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        self.assertNotIn("_check_video", source)
        self.assertNotIn("_check_duration", source)

    def test_all_guard_errors_are_arabic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir, caption="")
            try:
                publish_guard.check(asset,
                                    preflights=_fb_preflights())
            except publish_guard.PublishGuardError as e:
                text = str(e)
                self.assertTrue(
                    any("\u0600" <= ch <= "\u06ff" for ch in text),
                    "رسالة الخطأ ليست عربية: %s" % text)
            else:
                self.fail("كان يجب أن يرفض الكابشن الفارغ")


class TestVerify(unittest.TestCase):
    def test_facebook_match_verified(self):
        result = publish_guard.verify(
            "facebook", "123",
            {"caption": CLEAN_CAPTION,
             "reported": {"state": "published", "post_id": "123"}},
            facebook_reader=lambda pid: {"text": CLEAN_CAPTION})
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["evidence"]["level2_tool"],
                         "facebook-cli post read")

    def test_facebook_envelope_post_caption_verified(self):
        # انحدار (دخان حي 29 نوفمبر): facebook-cli يرجع غلاف
        # {"posts": [{"post_caption": ...}]} لا حقل "caption"
        # مسطحًا — فالكابشن كان يُقرأ غائبًا والتحقق يرجع
        # mismatch كاذبًا على منشور منشور فعلًا ومطابق.
        envelope = {"posts": [{"post_caption": CLEAN_CAPTION,
                                "post_id": "123"}],
                    "count": 1}
        result = publish_guard.verify(
            "facebook", "123",
            {"caption": CLEAN_CAPTION,
             "reported": {"state": "published", "post_id": "123"}},
            facebook_reader=lambda pid: envelope)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["level2"]["diffs"], [])

    def test_facebook_mismatch(self):
        result = publish_guard.verify(
            "facebook", "123", {"caption": CLEAN_CAPTION},
            facebook_reader=lambda pid: {"text": "نص مختلف تمامًا"})
        self.assertEqual(result["status"], "mismatch")
        self.assertEqual(len(result["level2"]["diffs"]), 1)
        self.assertEqual(result["level2"]["diffs"][0]["field"],
                         "caption")

    def test_youtube_match_verified(self):
        result = publish_guard.verify(
            "youtube", "abc123",
            {"title": "قصة الصبر",
             "description": "قصة مؤثرة عن الصبر.",
             "reported": {"state": "published"}},
            youtube_reader=lambda vid: {
                "title": "قصة الصبر",
                "description": "قصة مؤثرة عن الصبر."})
        self.assertEqual(result["status"], "verified")

    def test_youtube_mismatch_on_title(self):
        result = publish_guard.verify(
            "youtube", "abc123",
            {"title": "قصة الصبر", "description": "وصف"},
            youtube_reader=lambda vid: {
                "title": "عنوان آخر", "description": "وصف"})
        self.assertEqual(result["status"], "mismatch")
        fields = [d["field"] for d in result["level2"]["diffs"]]
        self.assertIn("title", fields)

    def test_tiktok_not_verifiable(self):
        result = publish_guard.verify(
            "tiktok", "999", {"caption": CLEAN_CAPTION})
        self.assertEqual(result["status"], "not_verifiable")
        self.assertIn("غير قابلة للتحقق", result["reason"])
        self.assertIsNone(result["level2"])

    def test_reported_failure_is_mismatch(self):
        result = publish_guard.verify(
            "facebook", "123", {"caption": CLEAN_CAPTION},
            reported={"state": "failed"},
            facebook_reader=lambda pid: {"text": CLEAN_CAPTION})
        self.assertEqual(result["status"], "mismatch")

    def test_read_failure_is_not_verifiable_not_verified(self):
        def failing_reader(pid):
            raise RuntimeError("الشبكة معطلة")

        result = publish_guard.verify(
            "facebook", "123", {"caption": CLEAN_CAPTION},
            facebook_reader=failing_reader)
        self.assertEqual(result["status"], "not_verifiable")


def _seed_ledger(runs_dir, routine, state, reason, ts):
    return schedule_watch.append_ledger(runs_dir, routine, state,
                                        reason, ts=ts)


class TestYoutubeReaderRunner(unittest.TestCase):
    def test_runs_client_directly_not_sys_executable(self):
        # انحدار (دخان حي 29 نوفمبر): القارئ كان يشغّل العميل
        # بـ sys.executable فيتجاوز shebang الـvenv فيفشل
        # بـ ModuleNotFoundError: No module named 'mcp' — بينما
        # التشغيل المباشر للعميل يعمل (الـvenv فيه mcp).
        seen = {}

        def fake_runner(argv, timeout):
            seen["argv"] = list(argv)
            seen["timeout"] = timeout
            import json as _json
            from types import SimpleNamespace
            return SimpleNamespace(
                stdout=_json.dumps(
                    {"id": "abc123", "title": "قصة الصبر",
                     "description": "قصة مؤثرة عن الصبر."}),
                stderr="", returncode=0)

        record = publish_guard._read_youtube_video(
            "abc123", runner=fake_runner)
        self.assertEqual(record["title"], "قصة الصبر")
        self.assertEqual(seen["argv"][0],
                         publish_guard.YOUTUBE_MCP_CLIENT)
        self.assertNotEqual(seen["argv"][0], sys.executable)
        self.assertEqual(seen["argv"][1], "call-tool")

    def test_unwraps_mcp_envelope(self):
        # انحدار (دخان حي 29 نوفمبر): مخرجات العميل غلاف MCP
        # {"content": [{"text": "{...}"}]} — فالعنوان كان يُقرأ
        # نص JSON الداخلي كاملًا والتحقق يرجع mismatch كاذبًا.
        import json as _json
        from types import SimpleNamespace
        inner = {"id": "abc123", "title": "قصة الصبر",
                 "description": "قصة مؤثرة عن الصبر."}

        def fake_runner(argv, timeout):
            return SimpleNamespace(
                stdout=_json.dumps(
                    {"isError": False,
                     "content": [{"type": "text",
                                  "text": _json.dumps(inner)}]}),
                stderr="", returncode=0)

        record = publish_guard._read_youtube_video(
            "abc123", runner=fake_runner)
        self.assertEqual(record["title"], "قصة الصبر")
        self.assertEqual(record["description"],
                         "قصة مؤثرة عن الصبر.")


class TestWatch(unittest.TestCase):
    def _slots(self):
        return [{"time": "09:00", "routine": "qisas-morning-publish",
                 "label": "النشر الصباحي"}]

    def test_notifies_once_on_new_missed_slot(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "missed", "missed_window",
                         "2026-11-29T09:05:00+02:00")
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            result = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T10:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(len(result["notified"]), 1)
            self.assertEqual(len(calls), 1)
            self.assertEqual(result["slots"][0]["status"],
                             "notified")

    def test_second_run_does_not_notify_again(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "failed", "failed",
                         "2026-11-29T09:05:00+02:00")
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            first = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T10:00:00+02:00",
                notify_fn=fake_notify)
            second = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T11:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(len(first["notified"]), 1)
            self.assertEqual(second["notified"], [])
            self.assertEqual(len(calls), 1)
            self.assertEqual(second["slots"][0]["status"],
                             "already_notified")

    def test_does_not_notify_on_old_known_failure(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "failed", "failed",
                         "2026-11-29T09:05:00+02:00")
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            # التشغيل الأول ينبّه ويسجّل المفتاح في ملف الحالة.
            publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T10:00:00+02:00",
                notify_fn=fake_notify)
            # فشل قديم معروف: سطر سجل أقدم من آخر أساس سليم
            # (سجل نجاح لاحق ثم فشل أقدم منه لا يُعاد تنبيهه).
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "ran", "completed",
                         "2026-11-29T09:30:00+02:00")
            result = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T12:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(result["notified"], [])
            self.assertEqual(len(calls), 1)

    def test_no_notify_when_latest_is_ran(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "ran", "completed",
                         "2026-11-29T09:05:00+02:00")
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            result = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T10:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(result["notified"], [])
            self.assertEqual(result["slots"][0]["status"], "ok")
            # آخر أساس سليم سُجّل في ملف الحالة.
            state = publish_guard._read_guard_state(
                publish_guard.state_path(runs_dir))
            self.assertTrue(state["last_ok"])

    def test_no_notify_before_due_time(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "failed", "failed",
                         "2026-11-28T09:05:00+02:00")
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            result = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T08:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(result["notified"], [])
            self.assertEqual(result["slots"][0]["status"], "not_due")

    def test_unknown_when_no_ledger_entry(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            result = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T10:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(result["slots"][0]["status"], "unknown")
            self.assertEqual(calls, [])

    def test_watch_calls_no_publish_function(self):
        # تجسس: أي استدعاء لدالة نشر أثناء watch يرفع فورًا.
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "missed", "missed_window",
                         "2026-11-29T09:05:00+02:00")

            def _boom(*args, **kwargs):
                raise AssertionError("استُدعيت دالة نشر من watch!")

            from lib import publish as publish_lib
            from lib import social_publish as social_lib
            from lib import youtube_upload as yt_lib
            patches = [
                mock.patch.object(publish_lib, "post_facebook",
                                  _boom),
                mock.patch.object(publish_lib, "upload_youtube",
                                  _boom),
                mock.patch.object(publish_lib, "youtube_preflight",
                                  _boom),
                mock.patch.object(social_lib,
                                  "facebook_token_preflight", _boom),
                mock.patch.object(yt_lib, "run_preflight", _boom),
            ]
            for patch in patches:
                patch.start()
            try:
                result = publish_guard.watch(
                    self._slots(), runs_dir=runs_dir,
                    now="2026-11-29T10:00:00+02:00",
                    notify_fn=lambda k, m, c, r: True)
            finally:
                for patch in patches:
                    patch.stop()
            self.assertEqual(len(result["notified"]), 1)

    def test_default_slots_cover_four_times(self):
        times = [slot["time"]
                 for slot in publish_guard.DEFAULT_SLOTS]
        self.assertIn("09:00", times)
        self.assertIn("15:00", times)
        self.assertIn("20:03", times)
        self.assertIn("21:00", times)

    def test_corrupt_state_file_is_tolerated(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            _seed_ledger(runs_dir, "qisas-morning-publish",
                         "failed", "failed",
                         "2026-11-29T09:05:00+02:00")
            bad_path = publish_guard.state_path(runs_dir)
            with open(bad_path, "w", encoding="utf-8") as fh:
                fh.write("{تالف")
            calls = []

            def fake_notify(key, message, channel, runs_dir_arg):
                calls.append(key)
                return True

            result = publish_guard.watch(
                self._slots(), runs_dir=runs_dir,
                now="2026-11-29T10:00:00+02:00",
                notify_fn=fake_notify)
            self.assertEqual(len(result["notified"]), 1)


class TestCoverageMatrix(unittest.TestCase):
    def test_four_distinct_states_and_gaps(self):
        matrix = publish_guard.coverage_matrix(
            ["story-a", "story-b"],
            ["facebook", "youtube"],
            evidence={("story-a", "facebook"): "tested",
                      ("story-a", "youtube"): "inspected",
                      ("story-b", "facebook"): "invalid"})
        self.assertEqual(matrix["cells"]["story-a"]["facebook"],
                         "tested")
        self.assertEqual(matrix["cells"]["story-a"]["youtube"],
                         "inspected")
        self.assertEqual(matrix["cells"]["story-b"]["facebook"],
                         "invalid")
        # خلية لم تُفحص إطلاقًا تظهر never_reached وتُحسب فجوة.
        self.assertEqual(matrix["cells"]["story-b"]["youtube"],
                         "never_reached")
        self.assertEqual(matrix["gaps"],
                         [{"asset": "story-b", "check": "youtube"}])
        self.assertEqual(matrix["summary"]["tested"], 1)
        self.assertEqual(matrix["summary"]["inspected"], 1)
        self.assertEqual(matrix["summary"]["invalid"], 1)
        self.assertEqual(matrix["summary"]["never_reached"], 1)
        self.assertEqual(matrix["summary"]["total"], 4)

    def test_nested_evidence_form(self):
        matrix = publish_guard.coverage_matrix(
            ["story-a"], ["facebook"],
            evidence={"story-a": {"facebook": "tested"}})
        self.assertEqual(matrix["cells"]["story-a"]["facebook"],
                         "tested")
        self.assertEqual(matrix["gaps"], [])

    def test_unknown_evidence_state_raises(self):
        with self.assertRaises(ValueError):
            publish_guard.coverage_matrix(
                ["story-a"], ["facebook"],
                evidence={("story-a", "facebook"): "maybe"})

    def test_gaps_and_summary_helpers(self):
        matrix = publish_guard.coverage_matrix(
            ["a", "b"], ["facebook", "youtube"],
            evidence={("a", "facebook"): "tested"})
        gaps = publish_guard.coverage_gaps(matrix)
        self.assertEqual(gaps, matrix["gaps"])
        self.assertEqual(len(gaps), 3)
        summary = publish_guard.summarize_coverage(matrix)
        self.assertEqual(summary["tested"], 1)
        self.assertEqual(summary["never_reached"], 3)
        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["gaps"], gaps)

    def test_empty_matrix(self):
        matrix = publish_guard.coverage_matrix([], [])
        self.assertEqual(matrix["cells"], {})
        self.assertEqual(matrix["gaps"], [])
        self.assertEqual(matrix["summary"]["total"], 0)

    def test_recorded_verdicts_drive_cells(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            publish_guard.record_verdict(
                "story-a", "facebook", "tested", runs_dir=runs_dir)
            publish_guard.record_verdict(
                "story-a", "youtube", "inspected",
                runs_dir=runs_dir)
            matrix = publish_guard.coverage_matrix(
                ["story-a"], ["facebook", "youtube", "tiktok"],
                runs_dir=runs_dir)
            self.assertEqual(matrix["cells"]["story-a"]["facebook"],
                             "tested")
            self.assertEqual(matrix["cells"]["story-a"]["youtube"],
                             "inspected")
            self.assertEqual(matrix["cells"]["story-a"]["tiktok"],
                             "never_reached")
            self.assertEqual(matrix["gaps"],
                             [{"asset": "story-a",
                               "check": "tiktok"}])

    def test_explicit_evidence_beats_recorded_verdict(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            publish_guard.record_verdict(
                "story-a", "facebook", "tested", runs_dir=runs_dir)
            matrix = publish_guard.coverage_matrix(
                ["story-a"], ["facebook"], runs_dir=runs_dir,
                evidence={("story-a", "facebook"): "invalid"})
            self.assertEqual(matrix["cells"]["story-a"]["facebook"],
                             "invalid")


class TestCanary(unittest.TestCase):
    def test_canary_ok_on_golden_file(self):
        result = publish_guard.canary_check()
        self.assertTrue(result["ok"])
        self.assertEqual(result["verify_status"], "verified")
        self.assertGreater(result["bytes"], 0)
        self.assertGreater(result["chars"], 0)
        self.assertTrue(result["golden_path"].endswith(
            os.path.join("demo", "story.txt")))

    def test_canary_ok_on_custom_golden_file(self):
        with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", suffix=".txt",
                delete=False) as fh:
            fh.write("قصة الكناري الذهبية.")
            path = fh.name
        try:
            result = publish_guard.canary_check(golden_path=path)
        finally:
            os.unlink(path)
        self.assertTrue(result["ok"])

    def test_canary_fails_on_missing_file(self):
        result = publish_guard.canary_check(
            golden_path="/tmp/no-such-golden-xyz.txt")
        self.assertFalse(result["ok"])
        self.assertIn("الملف الذهبي", result["reason"])

    def test_canary_fails_on_empty_file(self):
        with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", suffix=".txt",
                delete=False) as fh:
            fh.write("   \n")
            path = fh.name
        try:
            result = publish_guard.canary_check(golden_path=path)
        finally:
            os.unlink(path)
        self.assertFalse(result["ok"])

    def test_canary_fails_when_verify_mismatches(self):
        result = publish_guard.canary_check(
            verify_reader=lambda pid: {"text": "نص مختلف تمامًا"})
        self.assertFalse(result["ok"])

    def test_check_failing_canary_invalidates_whole_batch(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            calls = []

            def fake(**kw):
                calls.append(kw)
                return {"ok": True}

            asset = _make_asset(tmpdir)
            asset["video"] = os.path.join(tmpdir, "nope.mp4")
            with self.assertRaises(
                    publish_guard.PublishGuardError) as ctx:
                publish_guard.check(
                    asset, preflights={"facebook_token": fake},
                    canary_fn=lambda: {"ok": False,
                                       "reason": "القارئ معطوب"})
            self.assertIn("الكناري", str(ctx.exception))
            self.assertIn("غير صالحة", str(ctx.exception))
            # لم يُقيَّم الأصل إطلاقًا: لا preflight ولا فحص ملف.
            self.assertEqual(calls, [])

    def test_check_canary_disabled_skips_gate(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            asset = _make_asset(tmpdir)
            result = publish_guard.check(
                asset, preflights=_fb_preflights(), canary=False,
                canary_fn=lambda: {"ok": False})
            self.assertTrue(result["ok"])


class TestRecordedVerdict(unittest.TestCase):
    def test_successful_check_records_inspected_verdict(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            runs_dir = os.path.join(tmpdir, "runs")
            asset = _make_asset(tmpdir)
            result = publish_guard.check(
                asset, preflights=_fb_preflights(),
                runs_dir=runs_dir)
            self.assertTrue(result["ok"])
            entry = publish_guard.verdict_for(
                "video.mp4", "facebook", runs_dir=runs_dir)
            self.assertIsNotNone(entry)
            self.assertEqual(entry["state"], "inspected")
            self.assertTrue(entry["at"])
            matrix = publish_guard.coverage_matrix(
                ["video.mp4"], ["facebook", "youtube"],
                runs_dir=runs_dir)
            self.assertEqual(
                matrix["cells"]["video.mp4"]["facebook"],
                "inspected")
            self.assertEqual(
                matrix["cells"]["video.mp4"]["youtube"],
                "never_reached")

    def test_skip_if_recorded_does_not_rerun_preflight(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            runs_dir = os.path.join(tmpdir, "runs")
            calls = []

            def fake(**kw):
                calls.append(kw)
                return {"ok": True}

            asset = _make_asset(tmpdir)
            publish_guard.check(
                asset, preflights={"facebook_token": fake},
                runs_dir=runs_dir)
            self.assertEqual(len(calls), 1)
            second = publish_guard.check(
                asset, preflights={"facebook_token": fake},
                runs_dir=runs_dir, skip_if_recorded=True)
            self.assertTrue(second["ok"])
            self.assertEqual(len(calls), 1)
            self.assertIn("recorded_verdict", second["checks"])

    def test_record_verdict_rejects_unknown_state(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            with self.assertRaises(ValueError):
                publish_guard.record_verdict(
                    "story-a", "facebook", "maybe",
                    runs_dir=runs_dir)

    def test_verified_verify_records_tested_verdict(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            result = publish_guard.verify(
                "facebook", "123",
                {"caption": CLEAN_CAPTION,
                 "reported": {"state": "published",
                              "post_id": "123"}},
                facebook_reader=lambda pid: {"text": CLEAN_CAPTION},
                runs_dir=runs_dir)
            self.assertEqual(result["status"], "verified")
            entry = publish_guard.verdict_for(
                "123", "verify:facebook", runs_dir=runs_dir)
            self.assertIsNotNone(entry)
            self.assertEqual(entry["state"], "tested")
            matrix = publish_guard.coverage_matrix(
                ["123"], ["verify:facebook"], runs_dir=runs_dir)
            self.assertEqual(
                matrix["cells"]["123"]["verify:facebook"], "tested")

    def test_skip_if_recorded_verify_returns_recorded(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            publish_guard.record_verdict(
                "123", "verify:facebook", "tested",
                runs_dir=runs_dir)

            def boom(pid):
                raise AssertionError("أُعيد التحقق أعمى!")

            result = publish_guard.verify(
                "facebook", "123", {"caption": CLEAN_CAPTION},
                facebook_reader=boom, runs_dir=runs_dir,
                skip_if_recorded=True)
            self.assertEqual(result["status"], "verified")
            self.assertTrue(result.get("recorded"))
            self.assertEqual(result["level2"]["tool"],
                             "control-ledger")

    def test_old_state_without_verdicts_still_loads(self):
        with tempfile.TemporaryDirectory() as runs_dir:
            path = publish_guard.state_path(runs_dir)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"schema_version": 1,
                           "last_ok": {"k": "v"},
                           "notified": {}}, fh)
            state = publish_guard._read_guard_state(path)
            self.assertEqual(state["verdicts"], {})
            self.assertEqual(state["last_ok"], {"k": "v"})



class TestVerifyAudit20261220(unittest.TestCase):
    """تدقيق 2026-12-20: verified بلا توقع/بمعرّف مختلف."""

    def test_empty_expectation_not_verified(self):
        result = publish_guard.verify(
            "facebook", "123", {},
            facebook_reader=lambda pid: {})
        self.assertEqual(result["status"], "not_verifiable")

    def test_id_mismatch_not_verified(self):
        result = publish_guard.verify(
            "facebook", "123", {"caption": "hi"},
            facebook_reader=lambda pid: {"id": "999",
                                         "text": "hi"})
        self.assertEqual(result["status"], "mismatch")

    def test_original_false_string_rejected(self):
        with self.assertRaises(publish_guard.PublishGuardError):
            publish_guard._check_scope(
                {"original": "false"}, "facebook")

if __name__ == "__main__":
    unittest.main()
