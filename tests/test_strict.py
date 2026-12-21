# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات lib/strict.py — قبول ورفض كل شكل خبيث، وذرية فعلية."""

import json
import math
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib.strict import (
    atomic_write_json,
    embedded_ipv4,
    is_public_ip,
    parse_ip_literal,
    atomic_write_text,
    require_choice,
    require_int,
    require_number,
    require_true,
    safe_join,
)


class TestRequireTrue(unittest.TestCase):
    def test_accepts_literal_true_only(self):
        self.assertIs(require_true(True, "موافقة"), True)

    def test_rejects_truthy_impostors(self):
        for bad in ("false", "true", "yes", "True", 1, 1.0, [True], (True,),
                    {"approved": True}, object()):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_true(bad, "موافقة")

    def test_rejects_falsy_and_none(self):
        for bad in (False, None, 0, "", [], {}):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_true(bad, "موافقة")

    def test_error_names_the_field(self):
        with self.assertRaises(ValueError) as ctx:
            require_true("false", "موافقة_النشر")
        self.assertIn("موافقة_النشر", str(ctx.exception))


class TestRequireNumber(unittest.TestCase):
    def test_accepts_int_and_float_returns_float(self):
        self.assertEqual(require_number(5, "سعر"), 5.0)
        self.assertIsInstance(require_number(5, "سعر"), float)
        self.assertEqual(require_number(-2.5, "سعر"), -2.5)
        self.assertEqual(require_number(0, "سعر"), 0.0)

    def test_rejects_bool_nan_inf(self):
        for bad in (True, False, math.nan, math.inf, -math.inf,
                    float("nan"), float("inf")):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_number(bad, "سعر")

    def test_rejects_non_numeric(self):
        for bad in ("5", "5.0", "", None, [5], {"v": 5}, (5,), object()):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_number(bad, "سعر")

    def test_bounds_inclusive(self):
        self.assertEqual(require_number(0, "نسبة", min=0, max=1), 0.0)
        self.assertEqual(require_number(1, "نسبة", min=0, max=1), 1.0)
        with self.assertRaises(ValueError):
            require_number(-0.001, "نسبة", min=0, max=1)
        with self.assertRaises(ValueError):
            require_number(1.001, "نسبة", min=0, max=1)

    def test_nan_cannot_slip_past_bounds(self):
        # NaN يجعل كل المقارنات False — يجب أن يُرفض قبل الحدود.
        with self.assertRaises(ValueError):
            require_number(math.nan, "نسبة", min=0, max=1)

    def test_bad_bounds_rejected(self):
        for kwargs in ({"min": math.nan}, {"max": math.inf},
                       {"min": True}, {"max": "5"}, {"min": 2, "max": 1}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    require_number(1, "نسبة", **kwargs)


class TestRequireInt(unittest.TestCase):
    def test_accepts_int_and_integral_float(self):
        self.assertEqual(require_int(7, "عدد"), 7)
        self.assertIsInstance(require_int(7, "عدد"), int)
        self.assertEqual(require_int(7.0, "عدد"), 7)
        self.assertEqual(require_int(-3, "عدد"), -3)

    def test_rejects_bool_fractional_nan_inf(self):
        for bad in (True, False, 7.5, -0.1, math.nan, math.inf, -math.inf):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_int(bad, "عدد")

    def test_rejects_non_numeric(self):
        for bad in ("7", "", None, [7], object()):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_int(bad, "عدد")

    def test_bounds_inclusive_and_bad_bounds(self):
        self.assertEqual(require_int(1, "عدد", min=1, max=3), 1)
        self.assertEqual(require_int(3, "عدد", min=1, max=3), 3)
        with self.assertRaises(ValueError):
            require_int(0, "عدد", min=1, max=3)
        with self.assertRaises(ValueError):
            require_int(4, "عدد", min=1, max=3)
        with self.assertRaises(ValueError):
            require_int(2, "عدد", min=math.nan)
        with self.assertRaises(ValueError):
            require_int(2, "عدد", min=5, max=1)


class TestRequireChoice(unittest.TestCase):
    def test_accepts_listed_and_returns_canonical(self):
        self.assertEqual(
            require_choice("still", ["still", "motion"], "الحركة"), "still"
        )
        # التطبيع الموثق: strip/lower، والرجوع بصيغة القائمة.
        self.assertEqual(
            require_choice("  Motion ", ["still", "motion"], "الحركة"), "motion"
        )
        self.assertEqual(
            require_choice("motion", ["Still", "Motion"], "الحركة"), "Motion"
        )

    def test_rejects_unknown_surface(self):
        for bad in ("seedance", "", "   ", "still2", "stil"):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_choice(bad, ["still", "motion"], "الحركة")

    def test_rejects_non_string_value(self):
        for bad in (None, 1, True, ["still"], object()):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    require_choice(bad, ["still", "motion"], "الحركة")

    def test_rejects_bad_allowlist(self):
        for allowed in ([], ["still", "STILL"], ["still", ""], ["still", 1],
                        "still", None, 5):
            with self.subTest(allowed=repr(allowed)):
                with self.assertRaises(ValueError):
                    require_choice("still", allowed, "الحركة")

    def test_error_lists_allowed(self):
        with self.assertRaises(ValueError) as ctx:
            require_choice("مجهول", ["still", "motion"], "الحركة")
        self.assertIn("still", str(ctx.exception))
        self.assertIn("الحركة", str(ctx.exception))


class TestAtomicWrite(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _leftovers(self):
        return sorted(p.name for p in self.dir.iterdir())

    def test_json_roundtrip_arabic_and_no_temp_left(self):
        target = self.dir / "بيانات.json"
        result = atomic_write_json(target, {"العنوان": "قصة", "عدد": 3})
        self.assertEqual(result, target)
        self.assertEqual(
            json.loads(target.read_text(encoding="utf-8")),
            {"العنوان": "قصة", "عدد": 3},
        )
        self.assertIn("قصة", target.read_text(encoding="utf-8"))
        self.assertEqual(self._leftovers(), ["بيانات.json"])

    def test_json_permissions_600(self):
        target = self.dir / "سر.json"
        atomic_write_json(target, {"a": 1})
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        # إعادة الكتابة فوق ملف أوسع صلاحيات تضيّقها أيضًا.
        os.chmod(target, 0o644)
        atomic_write_json(target, {"a": 2})
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)

    def test_json_rejects_nan_inf_and_original_untouched(self):
        target = self.dir / "data.json"
        atomic_write_json(target, {"ok": True})
        before = target.read_bytes()
        for bad in ({"v": math.nan}, {"v": math.inf}, [float("-inf")],
                    {"nested": {"v": math.nan}}):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    atomic_write_json(target, bad)
                self.assertEqual(target.read_bytes(), before)
                self.assertEqual(self._leftovers(), ["data.json"])

    def test_json_unserializable_original_untouched(self):
        target = self.dir / "data.json"
        atomic_write_json(target, {"ok": 1})
        before = target.read_bytes()
        circular = {}
        circular["self"] = circular
        for bad in ({"v": object()}, circular, {"v": {1, 2}}):
            with self.subTest(bad=type(bad).__name__):
                with self.assertRaises((ValueError, TypeError)):
                    atomic_write_json(target, bad)
                self.assertEqual(target.read_bytes(), before)
                self.assertEqual(self._leftovers(), ["data.json"])

    def test_text_roundtrip_and_overwrite(self):
        target = self.dir / "نص.txt"
        atomic_write_text(target, "أول\n")
        atomic_write_text(target, "ثانٍ\n")
        self.assertEqual(target.read_text(encoding="utf-8"), "ثانٍ\n")
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        self.assertEqual(self._leftovers(), ["نص.txt"])

    def test_text_rejects_non_string(self):
        target = self.dir / "نص.txt"
        for bad in (b"bytes", None, 5, ["نص"]):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    atomic_write_text(target, bad)
        self.assertEqual(self._leftovers(), [])

    def test_write_failure_cleans_temp_and_keeps_original(self):
        # الهدف مجلد: os.replace يفشل بعد إنشاء المؤقت — يجب تنظيفه.
        target = self.dir / "مجلد"
        target.mkdir()
        with self.assertRaises(OSError):
            atomic_write_text(target, "نص")
        self.assertTrue(target.is_dir())
        self.assertEqual(self._leftovers(), ["مجلد"])

    def test_missing_parent_is_explicit_error(self):
        with self.assertRaises(FileNotFoundError):
            atomic_write_json(self.dir / "غير-موجود" / "data.json", {"a": 1})
        self.assertEqual(self._leftovers(), [])


class TestSafeJoin(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name) / "base"
        self.base.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_accepts_inside_paths(self):
        self.assertEqual(
            safe_join(self.base, "a", "b.txt"),
            (self.base / "a" / "b.txt").resolve(),
        )
        self.assertEqual(safe_join(self.base), self.base.resolve())
        self.assertEqual(
            safe_join(self.base, "a/../b.txt"),
            (self.base / "b.txt").resolve(),
        )
        self.assertEqual(
            safe_join(str(self.base), Path("x.txt")),
            (self.base / "x.txt").resolve(),
        )

    def test_rejects_dotdot_escape(self):
        for parts in (("../خارج.txt",), ("a", "../../خارج.txt"),
                      ("..",), ("a/../../..",)):
            with self.subTest(parts=parts):
                with self.assertRaises(ValueError):
                    safe_join(self.base, *parts)

    def test_rejects_absolute_part(self):
        for part in ("/etc/passwd", str(self.base / "داخلي.txt")):
            with self.subTest(part=part):
                with self.assertRaises(ValueError):
                    safe_join(self.base, part)

    def test_rejects_escaping_symlink(self):
        outside = Path(self._tmp.name) / "outside"
        outside.mkdir()
        (self.base / "هارب").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            safe_join(self.base, "هارب", "ملف.txt")
        with self.assertRaises(ValueError):
            safe_join(self.base, "هارب")

    def test_accepts_internal_symlink(self):
        inner = self.base / "حقيقي"
        inner.mkdir()
        (self.base / "رابط").symlink_to(inner, target_is_directory=True)
        self.assertEqual(
            safe_join(self.base, "رابط", "ملف.txt"),
            (inner / "ملف.txt").resolve(),
        )

    def test_rejects_empty_and_bad_parts(self):
        for parts in (("",), ("   ",), ("a\x00b",), (None,), (5,)):
            with self.subTest(parts=repr(parts)):
                with self.assertRaises(ValueError):
                    safe_join(self.base, *parts)

    def test_rejects_bad_base(self):
        for base in ("", "   ", None, 5):
            with self.subTest(base=repr(base)):
                with self.assertRaises(ValueError):
                    safe_join(base, "a.txt")


class TestParseIpLiteral(unittest.TestCase):
    """أشكال inet_aton البديلة (عيب مؤجل 3)."""

    def test_alternate_forms_parse_to_canonical(self):
        for form in ("0x7f000001", "2130706433", "0177.0.0.1",
                     "127.1", "0x7f.1", "0177.1", "127.0.0.1.",
                     "１２７.0.0.1"):
            self.assertEqual(str(parse_ip_literal(form)),
                             "127.0.0.1", form)
        self.assertEqual(str(parse_ip_literal("0")), "0.0.0.0")
        self.assertEqual(str(parse_ip_literal("0x08080808")),
                         "8.8.8.8")

    def test_hostname_is_none_and_bad_numeric_raises(self):
        self.assertIsNone(parse_ip_literal("example.com"))
        self.assertIsNone(parse_ip_literal("localhost"))
        for form in ("256.0.0.1", "08.0.0.1", "4294967296",
                     "1.2.3.4.5", "127.0.0.256"):
            with self.assertRaises(ValueError, msg=form):
                parse_ip_literal(form)

    def test_public_judgement_unwraps_embedding(self):
        self.assertTrue(is_public_ip("8.8.8.8"))
        for form in ("10.0.0.1", "100.64.0.1", "224.0.0.1",
                     "::ffff:127.0.0.1", "64:ff9b::a9fe:a9fe",
                     "::ffff:0:127.0.0.1", "fe80::1", "::"):
            self.assertFalse(is_public_ip(form), form)
        self.assertEqual(
            str(embedded_ipv4("64:ff9b::a9fe:a9fe")),
            "169.254.169.254")
        self.assertIsNone(embedded_ipv4("example.com"))


if __name__ == "__main__":
    unittest.main()
