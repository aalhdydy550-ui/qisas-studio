# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import os
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
from lib import defect_ratchet as dr  # noqa: E402

STUDIO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_root(test, lib_code="", studio_code="", extra_lib=None):
    """جذر استوديو اصطناعي: lib/mod.py + studio.py في مجلد مؤقت."""
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    os.makedirs(os.path.join(tmp.name, "lib"))
    with open(os.path.join(tmp.name, "lib", "mod.py"), "w",
              encoding="utf-8") as handle:
        handle.write(textwrap.dedent(lib_code))
    for name, code in (extra_lib or {}).items():
        path = os.path.join(tmp.name, "lib", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(textwrap.dedent(code))
    with open(os.path.join(tmp.name, "studio.py"), "w",
              encoding="utf-8") as handle:
        handle.write(textwrap.dedent(studio_code))
    return tmp.name


def count(test, category, lib_code="", **kwargs):
    root = make_root(test, lib_code, **kwargs)
    return dr.audit(root)[category]["count"]


def clean_baseline(test, root):
    report = dr.audit(root)
    return {category: report[category]["count"]
            for category in dr.RATCHET_CATEGORIES}


class TestZeroTolerance(unittest.TestCase):
    def test_shell_true_and_unproven_flagged_false_passes(self):
        self.assertEqual(count(self, "shell_true", """
            import subprocess
            subprocess.run("ls", shell=True)
            """), 1)
        self.assertEqual(count(self, "shell_true", """
            import subprocess
            subprocess.run(["ls"], shell=False)
            """), 0)
        self.assertEqual(count(self, "shell_true", """
            import subprocess
            def go(flag):
                subprocess.run("ls", shell=flag)
            """), 1)

    def test_dangerous_calls_and_aliases(self):
        self.assertEqual(count(self, "dangerous_call", """
            eval("1+1")
            exec("x = 1")
            """), 2)
        self.assertEqual(count(self, "dangerous_call", """
            import os
            import pickle as p
            from pickle import loads
            os.system("ls")
            p.loads(b"x")
            loads(b"y")
            """), 3)
        self.assertEqual(count(self, "dangerous_call", """
            import json
            json.loads("{}")
            """), 0)

    def test_bare_except_and_mktemp(self):
        self.assertEqual(count(self, "bare_except", """
            try:
                pass
            except:
                raise
            """), 1)
        self.assertEqual(count(self, "bare_except", """
            try:
                pass
            except ValueError:
                raise
            """), 0)
        self.assertEqual(count(self, "mktemp", """
            import tempfile
            from tempfile import mktemp as mt
            tempfile.mktemp()
            mt()
            """), 2)
        self.assertEqual(count(self, "mktemp", """
            import tempfile
            tempfile.mkstemp()
            """), 0)

    def test_except_fail_open_shapes(self):
        for body in ('return True', 'return "allow"',
                     'return True, "ok"', 'return {"ok": True}',
                     'return {"allowed": True}'):
            with self.subTest(body=body):
                self.assertEqual(count(self, "except_fail_open", """
                    def gate():
                        try:
                            check()
                        except Exception:
                            %s
                    """ % body), 1)

    def test_except_fail_closed_passes(self):
        for body in ('return False', 'return "deny"', 'return 1',
                     'return {"ok": False}', 'raise'):
            with self.subTest(body=body):
                self.assertEqual(count(self, "except_fail_open", """
                    def gate():
                        try:
                            check()
                        except Exception:
                            %s
                    """ % body), 0)

    def test_return_true_outside_except_and_nested_function_pass(self):
        self.assertEqual(count(self, "except_fail_open", """
            def gate():
                return True
            """), 0)
        self.assertEqual(count(self, "except_fail_open", """
            def gate():
                try:
                    check()
                except Exception:
                    def inner():
                        return True
                    return inner
            """), 0)

    def test_approval_truthiness_flagged(self):
        for cond in ('d.get("approved")', 'not d.get("consent")',
                     'd.get("allow") and ready',
                     'd.get("authorized") == True',
                     'bool(d.get("confirmed"))'):
            with self.subTest(cond=cond):
                self.assertEqual(
                    count(self, "approval_truthiness", """
                        def gate(d, ready):
                            if %s:
                                return 1
                            return 0
                        """ % cond), 1)

    def test_approval_is_true_passes(self):
        for cond in ('d.get("approved") is True',
                     'd.get("approved") is not True',
                     'True is d.get("consent")',
                     'd.get("approved") is True and ready',
                     'd.get("name")'):
            with self.subTest(cond=cond):
                self.assertEqual(
                    count(self, "approval_truthiness", """
                        def gate(d, ready):
                            if %s:
                                return 1
                            return 0
                        """ % cond), 0)

    def test_approval_in_while_assert_and_comprehension(self):
        self.assertEqual(count(self, "approval_truthiness", """
            def gate(d):
                while d.get("approved"):
                    break
                assert d.get("consent")
                return [x for x in [] if d.get("allow")]
            """), 3)

    def test_known_limit_assignment_not_tracked(self):
        # حد موثق في وحدة الماسح: لا تتبع تدفق بيانات.
        self.assertEqual(count(self, "approval_truthiness", """
            def gate(d):
                ok = d.get("approved")
                if ok:
                    return 1
                return 0
            """), 0)

    def test_parse_error_flagged_not_skipped(self):
        self.assertEqual(count(self, "parse_error", "def broken(:\n"), 1)


class TestRatchetCounts(unittest.TestCase):
    def test_except_pass_and_ellipsis(self):
        self.assertEqual(count(self, "except_pass", """
            try:
                pass
            except ValueError:
                pass
            try:
                pass
            except OSError:
                ...
            try:
                pass
            except KeyError:
                log()
            """), 2)

    def test_tmp_files_counts_files_not_occurrences(self):
        root = make_root(
            self, 'A = "x.tmp"\nB = "y.tmp"\n',
            extra_lib={"other.py": 'C = "z.tmp"\n',
                       "clean.py": "D = 1\n"})
        report = dr.audit(root)
        self.assertEqual(report["tmp_files"]["count"], 2)
        self.assertEqual(report["_meta"]["files_scanned"], 4)

    def test_isinstance_float_forms(self):
        self.assertEqual(count(self, "isinstance_float", """
            def f(x):
                a = isinstance(x, float)
                b = isinstance(x, (int, float))
                c = isinstance(x, int | float)
                d = isinstance(x, int)
                e = isinstance(x, (int, str))
                return a, b, c, d, e
            """), 3)

    def test_json_allow_nan(self):
        self.assertEqual(count(self, "json_no_allow_nan", """
            import json
            import json as _json
            json.dumps({})
            json.dump({}, open("x", "w"))
            _json.dumps({})
            json.dumps({}, allow_nan=True)
            json.dumps({}, **opts)
            """), 5)
        self.assertEqual(count(self, "json_no_allow_nan", """
            import json
            json.dumps({}, allow_nan=False)
            json.dump({}, open("x", "w"), allow_nan=False)
            """), 0)

    def test_text_no_errors_replace(self):
        self.assertEqual(count(self, "text_no_errors_replace", """
            import subprocess
            subprocess.run(["ls"], text=True)
            subprocess.run(["ls"], text=True, errors="strict")
            subprocess.run(["ls"], text=True, **opts)
            subprocess.Popen(["ls"], universal_newlines=True)
            subprocess.run(["ls"], text=flag)
            """), 5)
        self.assertEqual(count(self, "text_no_errors_replace", """
            import subprocess
            subprocess.run(["ls"], text=True, errors="replace")
            subprocess.run(["ls"], text=False)
            subprocess.run(["ls"])
            draw(text="عنوان")
            draw(text=title)
            """), 0)

    def test_nested_lib_and_studio_scanned(self):
        root = make_root(
            self, "", studio_code="eval('1')\n",
            extra_lib={"sub/deep.py": "exec('x')\n"})
        self.assertEqual(dr.audit(root)["dangerous_call"]["count"], 2)

    def test_audit_shape_and_example_cap(self):
        root = make_root(self, "eval('1')\n" * 15)
        report = dr.audit(root, example_limit=3)
        for category in dr.ALL_CATEGORIES:
            self.assertIn("count", report[category])
            self.assertIn("examples", report[category])
        self.assertEqual(report["dangerous_call"]["count"], 15)
        self.assertEqual(len(report["dangerous_call"]["examples"]), 3)
        self.assertTrue(
            report["dangerous_call"]["examples"][0].startswith(
                "lib/mod.py:"))


class TestCheck(unittest.TestCase):
    def test_clean_synthetic_passes(self):
        root = make_root(self, """
            def gate(d):
                if d.get("approved") is True:
                    return True
                return False
            """)
        self.assertEqual(
            dr.check(root, baseline=clean_baseline(self, root),
                     exceptions=()), [])

    def test_zero_tolerance_violation_reported(self):
        root = make_root(self, "eval('1')\n")
        violations = dr.check(
            root, baseline=clean_baseline(self, root), exceptions=())
        self.assertEqual(len(violations), 1)
        self.assertIn("dangerous_call", violations[0])
        self.assertIn("lib/mod.py", violations[0])

    def test_ratchet_above_and_below_both_fail(self):
        root = make_root(self, """
            try:
                pass
            except ValueError:
                pass
            """)
        baseline = clean_baseline(self, root)
        above = dict(baseline, except_pass=baseline["except_pass"] - 1)
        violations = dr.check(root, baseline=above, exceptions=())
        self.assertTrue(any("تجاوز" in v for v in violations))
        below = dict(baseline, except_pass=baseline["except_pass"] + 1)
        violations = dr.check(root, baseline=below, exceptions=())
        self.assertTrue(any("اخفض" in v for v in violations))
        self.assertEqual(
            dr.check(root, baseline=baseline, exceptions=()), [])

    def test_exception_exact_excess_and_stale(self):
        code = """
            def gate():
                try:
                    check()
                except Exception:
                    return True
            """
        root = make_root(self, code)
        baseline = clean_baseline(self, root)
        exact = ({"category": "except_fail_open", "path": "lib/mod.py",
                  "function": "gate", "count": 1, "reason": "مقصود"},)
        self.assertEqual(
            dr.check(root, baseline=baseline, exceptions=exact), [])
        # ظهور ثانٍ في الدالة نفسها فوق الاستثناء = انتهاك.
        root2 = make_root(self, code + """
            def gate2():
                try:
                    check()
                except Exception:
                    return True
            """)
        violations = dr.check(
            root2, baseline=clean_baseline(self, root2),
            exceptions=exact)
        self.assertTrue(any("except_fail_open" in v for v in violations))
        # اختفاء الموضع يجعل الاستثناء قديمًا يجب حذفه.
        root3 = make_root(self, "def gate():\n    return False\n")
        violations = dr.check(
            root3, baseline=clean_baseline(self, root3),
            exceptions=exact)
        self.assertTrue(any("قديم" in v for v in violations))

    def test_malformed_baseline_and_exceptions_fail_closed(self):
        root = make_root(self, "")
        violations = dr.check(
            root, baseline={"except_pass": True},
            exceptions=({"category": "except_pass", "path": "lib/mod.py",
                         "function": "f", "count": 1, "reason": "x"},
                        {"category": "bare_except", "path": "lib/mod.py",
                         "function": "f", "count": 1, "reason": "  "}))
        self.assertGreaterEqual(len(violations), 4)

    def test_missing_root_parts_raise(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                dr.audit(tmp)
            os.makedirs(os.path.join(tmp, "lib"))
            with self.assertRaises(ValueError):
                dr.audit(tmp)

    def test_scanner_itself_is_clean(self):
        with open(os.path.join(STUDIO_ROOT, "lib", "defect_ratchet.py"),
                  encoding="utf-8") as handle:
            source = handle.read()
        root = make_root(self, source)
        report = dr.audit(root)
        for category in dr.ALL_CATEGORIES:
            self.assertEqual(
                report[category]["count"], 0,
                "%s: %s" % (category, report[category]["examples"]))


class TestLiveTree(unittest.TestCase):
    def test_live_studio_tree_passes_ratchet(self):
        violations = dr.check(STUDIO_ROOT)
        self.assertEqual(violations, [])
        report = dr.audit(STUDIO_ROOT)
        for category in dr.RATCHET_CATEGORIES:
            self.assertEqual(
                report[category]["count"], dr.BASELINE[category],
                category)
        for category in ("shell_true", "dangerous_call", "bare_except",
                         "mktemp", "parse_error"):
            self.assertEqual(report[category]["count"], 0, category)


if __name__ == "__main__":
    unittest.main()
