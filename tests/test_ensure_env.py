# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات انحدار لحارس البيئة (إصلاح 2026-11-22: حل مشكلة التثبيت
بعد إعادة التشغيل). بلا شبكة وبلا تنفيذ فعلي لسكربتات الإصلاح —
الفحص الجاف ومسبار قفل apt يعملان محليًا فقط."""
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
WORKSPACE = os.path.dirname(STUDIO)
# جولة v0.1.41 (إصلاح CI): سكربتا الإعداد يعيشان داخل شجرة
# المستودع (جذر الاستوديو) بعدما كانا في ~/workspace/ خارجها
# فيغيبان عن نسخة CI. أما restore-system-tools.sh و
# update-clamav-db.sh فيبقيان سكربتي مضيف في ~/workspace/ فقط،
# فالاختبارات التي تقرأهما تتخطى نظيفًا عند غيابهما (CI).
GUARD = os.path.join(STUDIO, "ensure-env.sh")
SETUP = os.path.join(STUDIO, "setup-env.sh")
RESTORE = os.path.join(WORKSPACE, "restore-system-tools.sh")
UPDATE_DB = os.path.join(WORKSPACE, "update-clamav-db.sh")
STUDIO_PY = os.path.join(STUDIO, "studio.py")

FULL_PATH = ":".join([
    os.path.expanduser("~/.local/bin"),
    os.path.expanduser("~/.npm-global/bin"),
    "/usr/local/bin", "/usr/bin", "/usr/sbin", "/bin", "/sbin",
])


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# أدوات الحماية المنزلية + قاعدة ClamAV: موجودة على آلة المستخدم
# المهيأة فقط؛ غيابها في CI لا يعني عطلًا في الحارس نفسه،
# فالفحص الجاف «الصحي» يتخطى عند غيابها (جولة v0.1.41).
# جولة env-permanence-round (T7، (ب)): الفحص صار على مسارات الـhome
# بدل `shutil.which` على أسماء apt و`/var/lib/clamav` — لأن الحارس
# نفسه (T6) صار يفحص تلك المسارات؛ فالمساعد هنا يطابق الحارس حرفيًا
# (المسارات من مواصفتي T4/T5)، وإلا لتخطى الاختبار الصحي خطأً رغم
# أن الأدوات المنزلية موجودة.
_HOME_PROTECT_TOOL_PATHS = {
    "lynis": "~/workspace/protection/bin/lynis/lynis",
    "clamscan": "~/opt/clamav/usr/bin/clamscan",
    "rkhunter": "~/opt/rkhunter/bin/rkhunter",
    "chkrootkit": "~/opt/chkrootkit/usr/sbin/chkrootkit",
    "fail2ban-client": "~/opt/fail2ban/bin/fail2ban-client",
    "ufw": "~/opt/ufw/bin/ufw",
}


def _protection_tools_present():
    import glob
    for rel in _HOME_PROTECT_TOOL_PATHS.values():
        path = os.path.expanduser(rel)
        if not os.path.isfile(path) or not os.access(path, os.X_OK):
            return False
    db_dir = os.path.join(os.path.expanduser("~"), "opt", "clamav", "db")
    return bool(glob.glob(os.path.join(db_dir, "*.cvd"))
                + glob.glob(os.path.join(db_dir, "*.cld")))


class TestGuardDryRun(unittest.TestCase):
    @unittest.skipUnless(
        os.path.isfile(os.path.expanduser(
            "~/workspace/studio-env-restore.service")),
        "آلة غير مهيأة (بلا ملف خدمة) — بيئة CI")
    def test_dry_run_healthy(self):
        """بيئة سليمة: الفحص الجاف يخرج 0 ويبلغ OK عن كل شيء."""
        env = dict(os.environ, PATH=FULL_PATH)
        r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("unit: OK", r.stdout)
        self.assertIn("home-tools missing: none", r.stdout)
        self.assertIn("links missing: none", r.stdout)
        self.assertIn("fc-list: OK", r.stdout)
        self.assertIn("python-libs yaml/PIL: OK", r.stdout)
        # جولة env-permanence-round (T7، (أ)): سطر الفحص الجاف أُعيدت
        # تسميته من `apt-tools missing:` إلى `protect-tools missing:`
        # لأن الفحص صار على مسارات home بدل أسماء apt (PLAN §3.3) —
        # التسمية القديمة صارت مضللة، والسلوك نفسه (لا غائب) لم يتغير.
        self.assertIn("protect-tools missing: none", r.stdout)
        self.assertIn("clamav-db: OK", r.stdout)

    @unittest.skipUnless(
        _protection_tools_present(),
        # جولة env-permanence-round (T7، (ب)): التخطي صار عند غياب
        # أدوات الحماية المنزلية أو القاعدة المنزلية (لا أدوات apt).
        "آلة غير مهيأة بالكامل (أدوات الحماية المنزلية أو قاعدة "
        "ClamAV المنزلية غائبة) — بيئة CI")
    def test_dry_run_apt_only_healthy(self):
        env = dict(os.environ, PATH=FULL_PATH)
        r = subprocess.run(["/bin/bash", GUARD, "--apt-only", "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        # جولة env-permanence-round (T7، (أ)): إعادة التسمية نفسها
        # كما في test_dry_run_healthy — الفحص على مسارات home.
        self.assertIn("protect-tools missing: none", r.stdout)
        self.assertIn("clamav-db: OK", r.stdout)


class TestAptLockProbe(unittest.TestCase):
    """مسبار قفل apt بـfcntl (لا بـflock — flock لا يرى قفل apt)."""

    def _probe_bash(self, lock_path, held):
        """شغّل دالة apt_lock_held المستخرجة من الحارس نفسه ضد ملف
        قفل مؤقت (ممسوك بـfcntl أو حر)، وأرجع exit code الدالة."""
        src = _read(GUARD)
        m = re.search(r"(?ms)^apt_lock_held\(\) \{.*?^\}", src)
        self.assertIsNotNone(m, "لم تُوجد دالة apt_lock_held في الحارس")
        holder = None
        with tempfile.TemporaryDirectory() as d:
            funcs = os.path.join(d, "funcs.sh")
            with open(funcs, "w", encoding="utf-8") as f:
                f.write(m.group(0) + "\n")
            if held:
                code = (
                    "import fcntl, sys, time\n"
                    "fh = open(sys.argv[1], 'r+')\n"
                    "fcntl.lockf(fh, fcntl.LOCK_EX)\n"
                    "open(sys.argv[2], 'w').write('locked')\n"
                    "time.sleep(15)\n"
                )
                ready = os.path.join(d, "ready")
                holder = subprocess.Popen(
                    [sys.executable, "-c", code, lock_path, ready])
                for _ in range(50):
                    if os.path.exists(ready):
                        break
                    time.sleep(0.1)
                self.assertTrue(os.path.exists(ready),
                                "حامل القفل لم يمسك القفل")
            try:
                script = ("source %s; APT_LOCKS=(%s); "
                          "apt_lock_held; echo $?") % (funcs, lock_path)
                r = subprocess.run(["/bin/bash", "-c", script],
                                   capture_output=True, text=True, timeout=30)
                return int(r.stdout.strip().splitlines()[-1])
            finally:
                if holder is not None:
                    holder.terminate()
                    holder.wait(timeout=5)

    def test_probe_sees_held_lock(self):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            path = f.name
        try:
            self.assertEqual(self._probe_bash(path, held=True), 0)
        finally:
            os.unlink(path)

    def test_probe_sees_free_lock(self):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            path = f.name
        try:
            self.assertEqual(self._probe_bash(path, held=False), 1)
        finally:
            os.unlink(path)


class TestGuardFixesPresent(unittest.TestCase):
    """الإصلاحات نفسها موجودة في السكربتات (حماية من الانحدار)."""

    def test_guard_checks_symlinks_and_pylibs(self):
        src = _read(GUARD)
        self.assertIn("missing_links", src)
        self.assertIn('readlink "/usr/local/bin/', src)
        self.assertIn("fc-list", src)
        self.assertIn("import yaml, PIL", src)
        self.assertIn("apt_lock_held", src)
        self.assertNotIn('BG_LOG="/tmp/ensure-env-bg.log"', src)
        self.assertIn('BG_LOG="$WORKSPACE/ensure-env-bg.log"', src)
        # الإصلاح الخلفي لا يرث أنابيب المستدعي (2026-12-26):
        # output_drain_timeout في تشغيلات الكرون رغم EXIT=0.
        self.assertIn(') >>"$BG_LOG" 2>&1 </dev/null &', src)

    @unittest.skipUnless(
        os.path.isfile(RESTORE),
        "restore-system-tools.sh سكربت مضيف في ~/workspace/ فقط — "
        "بيئة CI")
    def test_restore_retries_and_proxy_and_exit_code(self):
        src = _read(RESTORE)
        self.assertIn("apt_retry", src)
        self.assertIn("80hatch-egress-proxy", src)
        self.assertIn("exit $FAILED", src)

    def test_setup_env_serializes_and_covers_extras(self):
        src = _read(SETUP)
        # Round 4 (L9): serialization is a mkdir lock dir now, not flock
        # on a predictable /tmp path — still a 240s blocking wait.
        self.assertIn("SETUP_LOCKDIR", src)
        self.assertIn("mkdir \"$SETUP_LOCKDIR\"", src)
        self.assertIn("_lock_waited", src)
        self.assertIn("240", src)
        self.assertIn("fontconfig", src)
        self.assertIn("python3-yaml", src)
        self.assertIn("python3-pil", src)
        self.assertIn("ensure_apt_proxy", src)
        self.assertIn("/etc/environment", src)

    @unittest.skipUnless(
        os.path.isfile(UPDATE_DB),
        "update-clamav-db.sh سكربت مضيف في ~/workspace/ فقط — "
        "بيئة CI")
    def test_update_db_proxy_fallback(self):
        self.assertIn("/etc/environment", _read(UPDATE_DB))

    def test_studio_expected_tools_cover(self):
        src = _read(STUDIO_PY)
        self.assertIn('"fc-list"', src)
        self.assertIn('("yaml", "PIL")', src)
        self.assertIn("find_spec", src)

    def test_all_guard_scripts_parse(self):
        # سكربتا الإعداد داخل الشجرة فيجب وجودهما وفحصهما دائمًا؛
        # أما سكربتا المضيف فيُفحصان إن وُجدا فقط (غيابهما في CI
        # متوقَّع وتغطيه حراسات التخطي في اختباراتهما المخصصة).
        for path in (GUARD, SETUP):
            self.assertTrue(os.path.isfile(path),
                            "سكربت الإعداد مفقود: %s" % path)
        scripts = [p for p in (GUARD, SETUP, RESTORE, UPDATE_DB)
                   if os.path.isfile(p)]
        for path in scripts:
            r = subprocess.run(["/bin/bash", "-n", path],
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, "%s: %s" % (path, r.stderr))
        # تدقيق 2026-12-17: --help كان يُتجاهل فيشغّل الإصلاح
        # الكامل، والوسيط المجهول/الخطأ المطبعي (--dryrun) كذلك —
        # الآن مساعدة بخروج 0 ورفض بخروج 2 قبل أي أثر جانبي.
        for path in (GUARD, SETUP):
            r = subprocess.run(["/bin/bash", path, "--help"],
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, "%s: %s" % (path, r.stderr))
            self.assertIn("الاستخدام:", r.stdout)
            r = subprocess.run(["/bin/bash", path, "--dryrun"],
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 2, "%s: %s" % (path, r.stdout))
            self.assertIn("وسيط غير معروف", r.stderr)



class TestRound4EnvFixes(unittest.TestCase):
    """إصلاحات الجولة الرابعة (2026-11-22): H2 وM6 وM7 وL7 وL9."""

    def test_omniroute_bind_uses_hostname(self):
        """H2: الحزمة تقرأ HOSTNAME لا OMNIROUTE_SERVER_HOST (server.js:
        `HOSTNAME || '0.0.0.0'`) — السكربتان والملف ~/.omniroute/.env
        يضبطون HOSTNAME، ويفحصان الربط الفعلي بعد الإقلاع."""
        for path in (GUARD, SETUP):
            src = _read(path)
            self.assertIn("HOSTNAME=127.0.0.1", src, path)
            self.assertIn("omniroute_bind_address", src, path)
            self.assertNotIn(
                "REQUIRE_API_KEY=true OMNIROUTE_SERVER_HOST=127.0.0.1",
                src, path)
            self.assertIn(
                "HOSTNAME=127.0.0.1 OMNIROUTE_SERVER_HOST=127.0.0.1",
                src, path)
        env_path = os.path.expanduser("~/.omniroute/.env")
        if not os.path.isfile(env_path):
            # تأكيدات السكربت أعلاه جرت؛ والملف الحي اختياري.
            raise unittest.SkipTest(
                "~/.omniroute/.env غائب — بيئة CI")
        with open(env_path, encoding="utf-8") as f:
            self.assertIn("HOSTNAME=127.0.0.1", f.read())

    def test_omniroute_bind_address_live(self):
        """H2 حيًا: الدالة المستخرجة من الحارس تقرأ /proc/net/tcp
        وتعيد 127.0.0.1 والخادم شغال."""
        src = _read(GUARD)
        m = re.search(r"(?ms)^omniroute_bind_address\(\) \{.*?^\}", src)
        self.assertIsNotNone(m, "لم تُوجد omniroute_bind_address في الحارس")
        env = dict(os.environ, PATH=FULL_PATH)
        health = subprocess.run(
            ["curl", "-sf", "--max-time", "2",
             "http://127.0.0.1:20128/api/health"],
            capture_output=True, timeout=30, env=env)
        if health.returncode != 0:
            self.skipTest("خادم OmniRoute متوقف — لا يمكن فحص الربط حيًا")
        with tempfile.TemporaryDirectory() as d:
            funcs = os.path.join(d, "funcs.sh")
            with open(funcs, "w", encoding="utf-8") as f:
                f.write(m.group(0) + "\nomniroute_bind_address\n")
            r = subprocess.run(["/bin/bash", funcs], capture_output=True,
                               text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "127.0.0.1")

    @unittest.skipUnless(
        os.path.isfile(UPDATE_DB),
        "update-clamav-db.sh سكربت مضيف في ~/workspace/ فقط — "
        "بيئة CI")
    def test_clamav_proxy_writes_creds_only_with_at(self):
        """M6 حيًا (محاكاة منطق السكربت نفسه): بروكسي بلا '@' لا يكتب
        بيانات اعتماد وهمية، وبروكسي فيه '@' يكتبها صحيحة."""
        src = _read(UPDATE_DB)
        start = src.index('PROXY="${http_proxy')
        end = src.index('chmod 600 "$CFG"') + len('chmod 600 "$CFG"')
        block = src[start:end] + '\ncat "$CFG"\n'
        cases = [
            ("http://hatch-egress-proxy:3128", False, None, None),
            ("http://user1:s3cret@hatch-egress-proxy:3128",
             True, "user1", "s3cret"),
        ]
        for proxy, want_creds, user, password in cases:
            with tempfile.TemporaryDirectory() as d:
                script = os.path.join(d, "cfg.sh")
                with open(script, "w", encoding="utf-8") as f:
                    f.write("#!/bin/bash\nset -u\n" + block)
                env = {"PATH": "/usr/bin:/bin", "http_proxy": proxy}
                r = subprocess.run(["/bin/bash", script],
                                   capture_output=True, text=True,
                                   env=env, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("HTTPProxyServer hatch-egress-proxy", r.stdout)
            self.assertIn("HTTPProxyPort 3128", r.stdout)
            if want_creds:
                self.assertIn("HTTPProxyUsername %s" % user, r.stdout)
                self.assertIn("HTTPProxyPassword %s" % password, r.stdout)
            else:
                self.assertNotIn("HTTPProxyUsername", r.stdout)
                self.assertNotIn("HTTPProxyPassword", r.stdout)

    @unittest.skipUnless(
        os.path.isfile(UPDATE_DB),
        "update-clamav-db.sh سكربت مضيف في ~/workspace/ فقط — "
        "بيئة CI")
    def test_proxy_fallback_keeps_inner_quotes(self):
        """L9 حيًا: بديل البروكسي من /etc/environment يزيل زوج علامات
        محيطة واحدًا فقط — كلمة سر فيها علامة اقتباس تبقى سليمة."""
        src = _read(UPDATE_DB)
        start = src.index('if [ -z "${http_proxy')
        end = src.index("\nfi\n", start) + len("\nfi\n")
        snippet = src[start:end]
        with tempfile.TemporaryDirectory() as d:
            env_file = os.path.join(d, "environment")
            with open(env_file, "w", encoding="utf-8") as f:
                f.write('http_proxy="http://user1:p"ss@host:3128"\n')
            snippet = snippet.replace("/etc/environment", env_file)
            script = os.path.join(d, "fb.sh")
            with open(script, "w", encoding="utf-8") as f:
                f.write("#!/bin/bash\nset -u\n" + snippet
                        + 'printf \'%s\' "$http_proxy"\n')
            r = subprocess.run(["/bin/bash", script], capture_output=True,
                               text=True,
                               env={"PATH": "/usr/bin:/bin"}, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, 'http://user1:p"ss@host:3128')

    def test_download_hardening_and_pin(self):
        """M7: curl مقيّد + تحقق SHA256 منشور + npm مثبّت الإصدار."""
        src = _read(SETUP)
        self.assertIn("verify_sha256", src)
        self.assertIn("SHA2-256SUMS", src)
        self.assertIn("sha256sum.txt", src)
        self.assertIn("--fail --proto =https --max-redirs 3 --max-time 60",
                      src)
        self.assertNotIn("curl -L", src)
        self.assertIn("npm install -g omniroute@3.8.54", src)

    def test_verify_sha256_logic_live(self):
        """M7 حيًا: الدالة المستخرجة تقبل ملفًا ببصمة صحيحة وترفض
        ملفًا ببصمة خاطئة (curl يُستبدل بنسخ ملف مجاميع مُعدّ)."""
        import hashlib
        src = _read(SETUP)
        m = re.search(r"(?ms)^verify_sha256\(\) \{.*?^\}", src)
        self.assertIsNotNone(m, "لم تُوجد verify_sha256 في setup-env.sh")
        with tempfile.TemporaryDirectory() as d:
            good = os.path.join(d, "good.bin")
            bad = os.path.join(d, "bad.bin")
            with open(good, "wb") as f:
                f.write(b"good-bytes")
            with open(bad, "wb") as f:
                f.write(b"tampered-bytes")
            digest = hashlib.sha256(b"good-bytes").hexdigest()
            sums = os.path.join(d, "SUMS")
            with open(sums, "w", encoding="utf-8") as f:
                f.write("%s  ./good.bin\n" % digest)
            funcs = os.path.join(d, "funcs.sh")
            with open(funcs, "w", encoding="utf-8") as f:
                f.write(m.group(0) + "\n")
                # stub curl: copy the prepared sums file to the -o target
                f.write('curl() { local out=""; local prev=""; '
                        'for a in "$@"; do '
                        'if [ "$prev" = "-o" ]; then out="$a"; fi; '
                        'prev="$a"; done; '
                        'cp "$SUMS_FILE" "$out"; }\n')
                f.write('export SUMS_FILE="%s"\n' % sums)
                f.write('verify_sha256 "%s" https://example.invalid/SUMS good.bin\n'
                        'echo "good=$?"\n' % good)
                f.write('verify_sha256 "%s" https://example.invalid/SUMS good.bin\n'
                        'echo "bad=$?"\n' % bad)
                f.write('[ -e "%s" ] && echo "bad-still-there" || echo "bad-deleted"\n'
                        % bad)
            r = subprocess.run(["/bin/bash", funcs], capture_output=True,
                               text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("good=0", r.stdout)
        self.assertIn("bad=1", r.stdout)
        self.assertIn("bad-deleted", r.stdout)

    @unittest.skipUnless(
        os.path.isfile(UPDATE_DB),
        "update-clamav-db.sh سكربت مضيف في ~/workspace/ فقط — "
        "بيئة CI")
    def test_freshclam_config_is_mktemp(self):
        """L7: ملف إعداد freshclam عبر mktemp + umask 077 + حذف عند الخروج."""
        src = _read(UPDATE_DB)
        self.assertIn("mktemp /tmp/freshclam-runtime", src)
        self.assertIn("umask 077", src)
        self.assertIn('trap \'rm -f "$CFG"\' EXIT', src)
        self.assertNotIn("CFG=/tmp/freshclam-runtime.conf", src)

    @unittest.skipUnless(
        os.path.isfile(GUARD) and os.path.isfile(SETUP)
        and os.path.isfile(RESTORE) and os.path.isfile(UPDATE_DB),
        "أحد سكربتات المضيف غائب — بيئة CI")
    def test_predictable_locks_and_tmps_gone(self):
        """L9: لا مسارات قفل /tmp متوقعة ولا ملفات .tmp متوقعة،
        وrestore يفشل سريعًا، ولا tr -d '\"' في أي سكربت."""
        guard = _read(GUARD)
        setup = _read(SETUP)
        self.assertNotIn("LOCK_FILE=", guard)
        self.assertNotIn("flock -n 9", guard)
        self.assertNotIn("SETUP_LOCK=", setup)
        self.assertNotIn("flock -w 240 9", setup)
        self.assertIn("lock.d", guard)
        self.assertIn("lock.d", setup)
        self.assertIn("mktemp", guard)
        self.assertIn("set -e", _read(RESTORE))
        self.assertIn("set -o pipefail", _read(RESTORE))
        for path in (SETUP, UPDATE_DB):
            # The old pattern survives only inside explanatory comments;
            # no live code may pipe through tr -d '"'.
            code = "\n".join(
                line for line in _read(path).splitlines()
                if not line.strip().startswith("#"))
            self.assertNotIn("| tr -d '\"'", code, path)


class TestGuardScriptsInSync(unittest.TestCase):
    """نسختا سكربتي الإعداد (المستودع + ~/workspace/) متزامنتان.

    النسخة الحية التي يستدعيها studio.py والخطافات تعيش في
    ~/workspace/ (لا يمكن نقلها: studio.py يشير إليها بمسار
    مطلق)؛ ونسخة المستودع هي المُلزَمة في GitHub. أي تعديل
    على إحداهما يجب أن يُنسخ إلى الأخرى — هذا الاختبار يمنع
    الانجراف صامتًا. يتخطى في CI حيث لا توجد نسخة
    ~/workspace/ أصلًا (جولة v0.1.41).
    """

    @unittest.skipUnless(
        os.path.isfile(os.path.join(WORKSPACE, "ensure-env.sh"))
        and os.path.isfile(os.path.join(WORKSPACE, "setup-env.sh")),
        "نسختا ~/workspace/ غائبتان — بيئة CI")
    def test_repo_copies_match_workspace_copies(self):
        import hashlib
        for name in ("ensure-env.sh", "setup-env.sh"):
            repo = os.path.join(STUDIO, name)
            live = os.path.join(WORKSPACE, name)
            self.assertTrue(os.path.isfile(repo),
                            "نسخة المستودع مفقودة: %s" % repo)
            with open(repo, "rb") as f:
                repo_hash = hashlib.sha256(f.read()).hexdigest()
            with open(live, "rb") as f:
                live_hash = hashlib.sha256(f.read()).hexdigest()
            self.assertEqual(
                repo_hash, live_hash,
                "%s انحرف بين المستودع و~/workspace/ — زامنهما" % name)


class TestEnvPermanenceHomePaths(unittest.TestCase):
    """السلوك الجديد في جولة env-permanence-round (T7، (ج)):
    الحارس وسكربت الإعداد يعملان من الـhome بلا apt بعد الريستارت.
    كل اختبار هنا جديد في هذه الجولة؛ لا يضعف تأكيدًا قائمًا."""

    def test_guard_clamav_db_points_to_home_db(self):
        """T4: فحص قاعدة ClamAV في الحارس يشير إلى ~/opt/clamav/db
        لا إلى /var/lib/clamav (الذي يُمسح كل ريستارت).
        استثناء موثّق 2026-12-01: /var/lib/clamav يظهر فقط كوجهة
        رابط رمزي تشير إلى قاعدة الـhome (المسار الافتراضي المترجم
        في clamscan + شهادات توقيع CVD في /etc/clamav/certs يحتاجان
        مساري التشغيل هذين ليُحلا إلى بادئة الـhome) — والقاعدة
        نفسها تبقى في الـhome، فلا glob لقاعدة يشير إلى /var/lib."""
        src = _read(GUARD)
        self.assertIn('"$HOME_DIR/opt/clamav/db"/*.cvd', src)
        self.assertIn('"$HOME_DIR/opt/clamav/db"/*.cld', src)
        for pat in re.findall(r'"[^"]*\*\.cv[dl]"', src):
            self.assertIn("$HOME_DIR/opt/clamav/db", pat,
                          "glob قاعدة يشير خارج الـhome: %s" % pat)
        self.assertNotIn("DatabaseDirectory /var/lib/clamav", src)
        self.assertIn('"/var/lib/clamav|$HOME_DIR/opt/clamav/db"', src)
        # حيًا: القاعدة المنزلية موجودة فعلًا على الآلة المهيأة.
        # عيب CI (2026-11-29): هذا الجزء الحي بلا تخطٍّ ففشل
        # على عدّاء CI حيث ~/opt/clamav/db غائبة أصلًا — فهو
        # يتخطى عند غياب القاعدة؛ والتأكيدات الساكنة أعلاه
        # (مسارات الحارس نفسه) تعمل دائمًا بلا تخطٍّ.
        import glob
        db_dir = os.path.expanduser("~/opt/clamav/db")
        if not (glob.glob(os.path.join(db_dir, "*.cvd"))
                + glob.glob(os.path.join(db_dir, "*.cld"))):
            raise unittest.SkipTest(
                "القاعدة المنزلية غائبة — بيئة CI")
        self.assertTrue(
            glob.glob(os.path.join(db_dir, "*.cvd"))
            + glob.glob(os.path.join(db_dir, "*.cld")),
            "القاعدة المنزلية غائبة: %s" % db_dir)

    def test_guard_protect_tools_point_to_home_paths(self):
        """T5: فحص أدوات الحماية في الحارس يشير إلى مسارات home
        (protect_tool_path) لا إلى `command -v` على أسماء apt،
        وسطر الفحص الجاف `protect-tools missing:` لا `apt-tools`."""
        src = _read(GUARD)
        self.assertIn(
            "PROTECT_TOOLS=(lynis clamscan rkhunter chkrootkit "
            "fail2ban-client ufw)", src)
        self.assertIn("protect_tool_path", src)
        self.assertIn("missing_protect", src)
        self.assertIn("protect-tools missing:", src)
        self.assertNotIn("APT_TOOLS=", src)
        self.assertNotIn("missing_apt", src)
        self.assertNotIn("apt-tools missing:", src)
        for tool, rel in _HOME_PROTECT_TOOL_PATHS.items():
            if tool == "lynis":
                # lynis شجرة في protection/bin/lynis (سكربتها
                # bin/lynis/lynis) — مسارها عبر LYNIS_BIN.
                self.assertIn('LYNIS_BIN="$PROTECT_DIR/bin/lynis/lynis"',
                              src)
            else:
                home_path = rel.replace("~", "$HOME_DIR", 1)
                self.assertIn('"%s"' % home_path, src, tool)
        # حيًا: كل أداة منزلية موجودة وقابلة للتنفيذ.
        # عيب CI (2026-11-29): هذا الجزء الحي بلا تخطٍّ ففشل
        # على عدّاء CI حيث أدوات ~/workspace/protection/ و~/opt/
        # غائبة أصلًا — فهو يتخطى عند غياب أي أداة؛ والتأكيدات
        # الساكنة أعلاه (مسارات الحارس نفسه) تعمل دائمًا.
        missing = [rel for rel in _HOME_PROTECT_TOOL_PATHS.values()
                   if not (os.path.isfile(os.path.expanduser(rel))
                           and os.access(os.path.expanduser(rel),
                                         os.X_OK))]
        if missing:
            raise unittest.SkipTest(
                "أدوات الحماية المنزلية غائبة — بيئة CI: %s"
                % ", ".join(missing))
        for tool, rel in _HOME_PROTECT_TOOL_PATHS.items():
            # حيًا: كل أداة منزلية موجودة وقابلة للتنفيذ.
            path = os.path.expanduser(rel)
            self.assertTrue(os.path.isfile(path),
                            "أداة الحماية المنزلية غائبة: %s" % path)
            self.assertTrue(os.access(path, os.X_OK),
                            "أداة الحماية المنزلية غير قابلة للتنفيذ: %s"
                            % path)

    def test_setup_env_step7_extracts_full_melt_closure(self):
        """T2: الخطوة 7 في setup-env.sh تستخرج إغلاق melt الكامل
        (130 حزمة من مواصفة melt-patch-spec.md) أساسيًا، وapt بديل
        أخير فقط؛ والغلاف يضبط متغيرات الإغلاق الكامل."""
        src = _read(SETUP)
        m = re.search(r"(?ms)^MLT_CLOSURE_PKGS=\"(.*?)\"", src)
        self.assertIsNotNone(m, "لم تُوجد قائمة MLT_CLOSURE_PKGS")
        pkgs = m.group(1).split()
        self.assertEqual(len(pkgs), 130,
                         "الإغلاق يجب أن يكون 130 حزمة كما في مواصفة T2")
        for pkg in ("melt", "libmlt7", "libmlt++7", "libmlt-data",
                    "libavformat60", "libavcodec60", "libqt5network5t64",
                    "libqt5gui5t64", "libexif12", "libopencv-core406t64",
                    "libgdal34t64", "libsdl1.2debian"):
            self.assertIn(pkg, pkgs, "حزمة الإغلاق غائبة: %s" % pkg)
        self.assertIn("extract_melt_closure", src)
        self.assertIn("melt_home_ok", src)
        # الغلاف المضمَّن: متغيرات الإغلاق الكامل (مواصفة T2 §4).
        self.assertIn(
            'export LD_LIBRARY_PATH="$MLT_HOME/usr/lib/x86_64-linux-gnu:'
            '$MLT_HOME/usr/lib', src)
        self.assertIn('export MLT_REPOSITORY="$MLT_HOME/usr/lib/'
                      'x86_64-linux-gnu/mlt-7"', src)
        self.assertIn('export MLT_DATA="$MLT_HOME/usr/share/mlt-7"', src)
        self.assertIn('export QT_PLUGIN_PATH="$MLT_HOME/usr/lib/'
                      'x86_64-linux-gnu/qt5/plugins', src)
        self.assertIn('export GDAL_DATA="$MLT_HOME/usr/share/gdal"', src)
        self.assertIn('export PROJ_LIB="$MLT_HOME/usr/share/proj"', src)
        self.assertNotIn("export VK_ICD_FILENAMES", src)
        # المنزلي أولًا وapt بديل أخير مرة واحدة فقط (مواصفة T2 §3).
        self.assertLess(src.index("if melt_home_ok; then"),
                        src.index("apt_install melt"))
        self.assertEqual(src.count("apt_install melt"), 1)
        # عيب 2026-11-22 (استخراج 5 حزم فقط) لا يُعاد إنتاجه.
        self.assertNotIn(
            "apt-get download melt libmlt7 libmlt++7 libmlt-data "
            "libsdl2-2.0-0", src)
        # حيًا: melt_home_ok المستخرجة من setup-env.sh تقبل melt المنزلي.
        # عيب CI (2026-11-29): هذا الجزء الحي بلا تخطٍّ ففشل
        # على عدّاء CI حيث ~/opt/mlt/bin/melt غائب أصلًا
        # (melt_home_ok ترجع 1) — فهو يتخطى عند غياب melt
        # المنزلي؛ والتأكيدات الساكنة أعلاه تعمل دائمًا.
        if not os.access(os.path.expanduser("~/opt/mlt/bin/melt"),
                         os.X_OK):
            raise unittest.SkipTest(
                "~/opt/mlt/bin/melt غائب — بيئة CI")
        m2 = re.search(r"(?ms)^melt_home_ok\(\) \{.*?^\}", src)
        self.assertIsNotNone(m2, "لم تُوجد melt_home_ok في setup-env.sh")
        with tempfile.TemporaryDirectory() as d:
            funcs = os.path.join(d, "funcs.sh")
            with open(funcs, "w", encoding="utf-8") as f:
                f.write('MLT_HOME="%s"\n' % os.path.expanduser("~/opt/mlt"))
                f.write(m2.group(0) + "\nmelt_home_ok; echo $?\n")
            r = subprocess.run(["/bin/bash", funcs], capture_output=True,
                               text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines()[-1], "0")

    def test_setup_env_step6_uses_tts_venv(self):
        """T3: الخطوة 6 في setup-env.sh تفحص piper عبر بايثون الـvenv
        المنزلي ~/workspace/tts-venv، لا عبر `python3` النظامي ولا
        وحدة /usr/local/lib (التي تُمسح كل ريستارت)."""
        src = _read(SETUP)
        self.assertIn('TTS_VENV="$HOME/workspace/tts-venv"', src)
        self.assertIn("write_piper_wrapper", src)
        self.assertIn('exec "$HOME/workspace/tts-venv/bin/python" '
                      '-m piper "$@"', src)
        self.assertIn('"$TTS_VENV/bin/python" -c "import piper"', src)
        self.assertIn('"$TTS_VENV/bin/pip" install piper-tts', src)
        # لا فحص بالنظامي ولا إعادة تثبيت في /usr/local/lib إطلاقًا.
        self.assertNotIn('python3 -c "import piper"', src)
        self.assertNotIn("pip3 install --break-system-packages piper-tts",
                         src)
        # كتلة الخطوة 6 نفسها (بين == 6) و== 7)) تفحص عبر الـvenv.
        step6 = src[src.index("== 6) piper"):src.index("== 7) melt")]
        self.assertIn('"$TTS_VENV/bin/python" -c "import piper"', step6)
        # حيًا: بايثون الـvenv يستورد piper حتى مع PYTHONNOUSERSITE=1
        # (الذي يخفي حزم ~/.local) — أي بلا اعتماد على /usr/local/lib.
        venv_python = os.path.expanduser("~/workspace/tts-venv/bin/python")
        if not os.path.isfile(venv_python):
            raise unittest.SkipTest(
                "~/workspace/tts-venv غائب — بيئة CI")
        env = dict(os.environ, PYTHONNOUSERSITE="1")
        r = subprocess.run([venv_python, "-c", "import piper"],
                           capture_output=True, text=True, env=env,
                           timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_guard_link_target_prefers_home_melt(self):
        """قرار المنسّق (قلب ذهابًا وإيابًا): link_target في الحارس
        يفضّل melt المنزلي (~/opt/mlt) عند عمله، كما يفعل
        setup-env.sh — فلا يقلب الرابط عند كل إصلاح."""
        src = _read(GUARD)
        m_target = re.search(r"(?ms)^link_target\(\) \{.*?^\}", src)
        m_ok = re.search(r"(?ms)^melt_home_ok\(\) \{.*?^\}", src)
        self.assertIsNotNone(m_target, "لم تُوجد link_target في الحارس")
        self.assertIsNotNone(m_ok, "لم تُوجد melt_home_ok في الحارس")
        # ثابتًا: في فرع melt يأتي فحص المنزلي قبل بديل apt.
        melt_case = src[src.index("melt) if melt_home_ok"):
                         src.index("yt-dlp) echo")]
        self.assertLess(melt_case.index("$HOME_DIR/opt/mlt/bin/melt"),
                        melt_case.index("/usr/bin/melt"))
        # حيًا: مع melt منزلي يعمل، الهدف هو المنزلي لا apt.
        if not os.access(os.path.expanduser("~/opt/mlt/bin/melt"),
                         os.X_OK):
            raise unittest.SkipTest(
                "~/opt/mlt/bin/melt غائب — بيئة CI")
        with tempfile.TemporaryDirectory() as d:
            funcs = os.path.join(d, "funcs.sh")
            with open(funcs, "w", encoding="utf-8") as f:
                f.write('HOME_DIR="%s"\n' % os.path.expanduser("~"))
                f.write(m_ok.group(0) + "\n")
                f.write(m_target.group(0) + "\nlink_target melt\n")
            r = subprocess.run(["/bin/bash", funcs], capture_output=True,
                               text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines()[-1],
                         os.path.expanduser("~/opt/mlt/bin/melt"))

    def test_lynis_version_checked_from_its_own_dir(self):
        """عطل 2026-11-29 (3 فشل إصلاح): lynis يرفض --version من خارج
        مجلده ("can't find include directory") — فكان فحص الحارس
        يبلغها غائبة رغم سلامتها، وكان restore-lynis.sh يحذف الشجرة
        المثبتة حديثًا بعد فشل فحصه؛ فكل فحص إصدار يعمل من داخل
        مجلد lynis نفسه."""
        src = _read(GUARD)
        self.assertIn('LYNIS_DIR="$PROTECT_DIR/bin/lynis"', src)
        self.assertIn('(cd "$LYNIS_DIR" && ./lynis --version', src)
        self.assertNotIn('"$LYNIS_BIN" --version', src)
        restore = os.path.join(WORKSPACE, "protection",
                               "restore-lynis.sh")
        if not os.path.isfile(restore):
            raise unittest.SkipTest("restore-lynis.sh غائب — بيئة CI")
        rsrc = _read(restore)
        self.assertIn('(cd "$LYNIS_DIR" && ./lynis --version', rsrc)
        self.assertNotIn('"$LYNIS_BIN" --version', rsrc)
        # حيًا: --version يطبع 3.1.7 من داخل المجلد.
        lynis_dir = os.path.expanduser(
            "~/workspace/protection/bin/lynis")
        if not os.path.isfile(os.path.join(lynis_dir, "lynis")):
            raise unittest.SkipTest("شجرة lynis غائبة — بيئة CI")
        r = subprocess.run(["./lynis", "--version"], cwd=lynis_dir,
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("3.1.7", r.stdout)
        # حيًا: الفحص الجاف على الآلة المهيأة لا يطلب استعادة lynis.
        if not os.path.isfile(os.path.expanduser(
                "~/workspace/studio-env-restore.service")):
            raise unittest.SkipTest(
                "آلة غير مهيأة (بلا ملف خدمة) — بيئة CI")
        env = dict(os.environ, PATH=FULL_PATH)
        r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("protect-tools missing: none", r.stdout)
        self.assertNotIn("WOULD: run restore-lynis.sh", r.stdout)


class TestPermanentEnvFix20261201(unittest.TestCase):
    """تثبيت جولة «حل دائم لمشكلة مسح الأدوات» (2026-12-01):
    الخادم يُفحص ويُقلع بلا اعتماد على PATH ولا على apt، وعمليات
    apt بمهلة، ولا تثبيت لـmesa-vulkan-drivers. كل اختبار هنا
    جديد في هذه الجولة؛ لا يضعف تأكيدًا قائمًا."""

    def test_guard_server_probe_needs_no_omniroute_on_path(self):
        """فشل 2026-12-01 04:22: فحص الخادم في الحارس كان مشروطًا
        بـ`command -v omniroute` — والرابط يُمسح مع الريستارت،
        والبحث يفشل في cron بمساره المختصر حتى والرابط موجود —
        فتُخطّى إعادة التشغيل والخادم DOWN حتى 04:52. الفحص
        الآن عبر نقطة الصحة دائمًا، بلا أي شرط على الثنائي."""
        src = _read(GUARD)
        self.assertNotIn("command -v omniroute", src)
        self.assertNotIn("if command -v omniroute", src)
        self.assertIn("http://127.0.0.1:20128/api/health", src)
        self.assertIn('OMNIROUTE_BIN="$HOME_DIR/.npm-global/bin/omniroute"',
                      src)

    def test_guard_server_start_uses_absolute_path(self):
        """الإقلاع يستخدم المسار المطلق للثنائي المنزلي (ينجو من
        الريستارت) أولًا، ثم اسمًا عاريًا يُحلّ عبر PATH — لا بحث
        `command -v` صريحًا. وتأكيد الربط عبر omniroute_bind_address
        باقٍ كما هو."""
        src = _read(GUARD)
        self.assertIn('OMNIROUTE_BIN="$HOME_DIR/.npm-global/bin/omniroute"',
                      src)
        self.assertIn('"$OMNIROUTE_BIN" serve --no-open --daemon '
                      '--port 20128', src)
        self.assertIn("omniroute_bind_address", src)
        self.assertIn("REQUIRE_API_KEY=true HOSTNAME=127.0.0.1 "
                      "OMNIROUTE_SERVER_HOST=127.0.0.1", src)

    def test_guard_dry_run_server_true_with_minimal_path(self):
        """حيًا في سياق cron (PATH=/usr/bin:/bin): الفحص الجاف
        يبلغ حالة الخادم الحقيقية. التثبيت الحقيقي ضد الانحدار
        هو الاختبار الساكن أعلاه (غياب شرط `command -v`)؛ وهذا
        يثبّت أن الفحص يعمل في سياق cron لا في PATH الكامل فقط."""
        env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~")}
        health = subprocess.run(
            ["curl", "-sf", "--max-time", "2",
             "http://127.0.0.1:20128/api/health"],
            capture_output=True, timeout=30, env=env)
        if health.returncode != 0:
            raise unittest.SkipTest(
                "خادم OmniRoute متوقف — لا يمكن فحص الإبلاغ الحي")
        r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("server: OK", r.stdout)

    def test_setup_env_server_starts_before_apt(self):
        """إقلاع مبكر للخادم بعد خطوة PATH وقبل أي apt: خطوة 8
        قد تعلق (علق apt-get update فجر 2026-12-01 بصفر CPU)
        فلا يجوز أن ينتظر الخادم apt. وخطوة 10 تبقى تحققًا
        نهائيًا idempotent."""
        src = _read(SETUP)
        early = src.index("إقلاع مبكر لخادم OmniRoute")
        self.assertLess(early, src.index("== 8) حزم apt"))
        block = src[early:src.index("== 2) yt-dlp")]
        self.assertIn('"$NPM_GLOBAL/bin/omniroute"', block)
        self.assertIn("serve --no-open --daemon", block)
        self.assertIn("omniroute_bind_address", block)
        self.assertIn("== 10) خادم OmniRoute", src)

    def test_setup_env_apt_operations_have_timeouts(self):
        """تعليق شبكي واحد بلا مهلة كان يجمّد setup-env.sh كله
        بلا نهاية — كل عملية apt الآن بمهلة، وفشل المهلة يُعامل
        كأي فشل عادي (إعادة 3 مرات)."""
        src = _read(SETUP)
        m = re.search(r"(?ms)^apt_install\(\) \{.*?^\}", src)
        self.assertIsNotNone(m, "لم تُوجد apt_install في setup-env.sh")
        self.assertIn("timeout 300 apt-get update -qq", m.group(0))
        self.assertIn('timeout 600 apt-get install -y "$@"', m.group(0))
        for line in src.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if "apt-get update" in line or "apt-get install" in line \
                    or "apt-get download" in line:
                self.assertIn("timeout", line,
                              "عملية apt بلا مهلة: %s" % line)

    def test_setup_env_no_mesa_vulkan_install(self):
        """mesa-vulkan-drivers (lavapipe) لا تُثبَّت بعد الآن:
        melt لا يحتاجه إطلاقًا (اختبار T2). كلمة mesa تبقى في
        موضعين مشروعين فقط: `libegl-mesa0` اسم حزمة حقيقي في
        إغلاق melt (حذفه يكسر الإغلاق)، وتعليقات توثق الاستبعاد
        عمدًا — فالتأكيد هنا على غياب التثبيت لا غياب الكلمة."""
        src = _read(SETUP)
        self.assertNotIn("apt_install mesa-vulkan-drivers", src)
        self.assertNotIn("dpkg -s mesa-vulkan-drivers", src)
        header = [line for line in src.splitlines()
                  if line.startswith('echo "== 8)')]
        self.assertEqual(len(header), 1)
        self.assertNotIn("mesa-vulkan-drivers", header[0])
        self.assertIn("libegl-mesa0", src)

    def test_guard_clamav_paths_real_certs_dir_accepted(self):
        """فشل 2026-12-01: بعد كل ريستارت تعيد حزم apt إنشاء
        `/etc/clamav/certs` مجلدًا حقيقيًا فيه `clamav.crt` —
        فالفحص يعدّه سليمًا (المحرك يعمل به: 28,197 توقيعًا
        حيًا)، أما `/var/lib/clamav` فلا يقبل إلا الرابط إلى
        قاعدة الـhome (وإلا قاعدتان منفصلتان)."""
        src = _read(GUARD)
        self.assertIn('if [ "$_dst" = "/etc/clamav/certs" ]', src)
        self.assertIn('[ -f "$_dst/clamav.crt" ]', src)
        self.assertIn('"/etc/clamav/certs|$HOME_DIR/opt/clamav/etc/'
                      'clamav/certs"', src)
        # القبول بالمجلد الحقيقي خاص بالشهادات فقط — لا شرط
        # مماثل لمسار القاعدة.
        check = src[src.index("2أ) مسارات تشغيل ClamAV"):
                    src.index("2ب) fc-list")]
        self.assertNotIn('"/var/lib/clamav"', check.replace(
            '"/var/lib/clamav|$HOME_DIR/opt/clamav/db"', ""))

    def test_guard_clamav_paths_no_ln_on_real_dir(self):
        """`ln -sfn` على مجلد موجود كان يصنع رابطًا متداخلًا
        زائدًا (`/etc/clamav/certs/certs`) ويُسجَّل تحذير عند كل
        استدعاء — الآن لا يُشغَّل إلا بعد التأكد أن الوجهة ليست
        مجلدًا غير رابط، والزائد الموجود يُحذف (رابط فقط)."""
        src = _read(GUARD)
        code_lines = [line for line in src.splitlines()
                      if line.strip() and not line.strip().startswith("#")]
        ln_lines = [line for line in code_lines if "ln -sfn" in line]
        self.assertEqual(len(ln_lines), 1, ln_lines)
        self.assertIn('ln -sfn "$_src" "$_dst"', ln_lines[0])
        repair = src[src.index("for _cp in \"${missing_clamav_paths[@]}\""):
                    src.index("# --- تحذيرات متزامنة")]
        self.assertLess(repair.index('[ -d "$_dst" ] && [ ! -L "$_dst" ]'),
                        repair.index('ln -sfn "$_src" "$_dst"'))
        self.assertIn('rm "$_dst/certs"', src)
        self.assertIn("/etc/clamav/certs/certs", src)

    def test_guard_dry_run_reports_clamav_paths(self):
        """الفحص الجاف يبلّغ عن مسارات تشغيل ClamAV (كان لا
        يبلّغ عنها إطلاقًا) — حيًا: المجلد الحقيقي فيه
        `clamav.crt` فيُطبع OK."""
        if not os.path.isfile(os.path.expanduser(
                "~/workspace/studio-env-restore.service")):
            raise unittest.SkipTest(
                "آلة غير مهيأة (بلا ملف خدمة) — بيئة CI")
        env = dict(os.environ, PATH=FULL_PATH)
        r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("clamav-paths: OK", r.stdout)

    def test_server_start_is_race_safe_in_guard(self):
        """سباق 2026-12-01: إطلاقا الحارس والخلفية معًا عطّلا
        الخادم ~دقيقتين (الثاني يُطلق بينما الأول ما زال يُهيَّأ
        والربط يظهر قبل جاهزية HTTP) — فالإقلاع الآن ينتظر
        الصحة حتى مهلة واضحة 60ث أولًا (omniroute_wait_health
        بموعد نهائي — الحلقات القديمة seq 1 30 × (curl حتى 2ث
        + نوم 1ث) كانت تنتظر حتى ~90ث)، ولا يُطلق ثانيًا إن
        كان شيء يستمع على المنفذ أصلًا."""
        src = _read(GUARD)
        self.assertIn("OMNIROUTE_HEALTH_WAIT_SECONDS=60", src)
        self.assertIn("omniroute_wait_health() {", src)
        self.assertNotIn("for i in $(seq 1 30)", src)
        block = src[src.index("إصلاح سريع متزامن: خادم OmniRoute المتوقف"):
                    src.index("تحذيرات متزامنة: سكربت حماية")]
        self.assertIn("Race-safe", block)
        self.assertLess(block.index("omniroute_wait_health"),
                        block.index("serve --no-open --daemon"))
        self.assertLess(block.index("omniroute_bind_address"),
                        block.index("serve --no-open --daemon"))
        self.assertIn("لا يُطلق ثانٍ", block)

    def test_server_start_lock_single_starter(self):
        """قفل إقلاع ذري: دالة واحدة في كل سكربت، وكل موقع إقلاع
        (الحارس + الكتلة المبكرة + خطوة 10) يأخذ القفل قبل `serve`
        ويحرره بعده؛ ومَن يجده ممسوكًا ينتظر الصحة فقط ولا يُطلق
        ثانيًا؛ والقفل القديم (مات صاحبه) يُزال بعد دقيقتين."""
        for src_path in (GUARD, SETUP):
            src = _read(src_path)
            self.assertIn("omniroute_start_lock_acquire() {", src)
            self.assertIn("omniroute_start_lock_release() {", src)
            self.assertIn("mkdir /tmp/omniroute-start.lock.d", src)
            self.assertIn("-mmin +2", src)
        guard = _read(GUARD)
        guard_block = guard[guard.index(
            "إصلاح سريع متزامن: خادم OmniRoute المتوقف"):
            guard.index("تحذيرات متزامنة: سكربت حماية")]
        self.assertLess(guard_block.index("omniroute_start_lock_acquire"),
                        guard_block.index("serve --no-open --daemon"))
        self.assertIn("أثناء انتظار القفل", guard_block)
        setup = _read(SETUP)
        early = setup[setup.index("إقلاع مبكر لخادم OmniRoute"):
                      setup.index("== 2) yt-dlp")]
        self.assertLess(early.index("omniroute_start_lock_acquire"),
                        early.index("serve --no-open --daemon"))
        self.assertIn("أثناء انتظار القفل", early)
        step10 = setup[setup.index("== 10) خادم OmniRoute"):
                       setup.index("== 11) gitleaks")]
        self.assertLess(step10.index("omniroute_start_lock_acquire"),
                        step10.index("serve --no-open --daemon"))
        self.assertIn("أثناء انتظار القفل", step10)

    def test_server_start_is_race_safe_in_setup_env(self):
        """النمط نفسه في موقعي setup-env.sh: الكتلة المبكرة
        وخطوة 10 — انتظار صحة بمهلة واضحة 60ث أولًا
        (omniroute_wait_health كما في ensure-env.sh، بلا حلقات
        seq 1 30 القديمة) ثم فحص الربط قبل أي إطلاق ثانٍ."""
        src = _read(SETUP)
        self.assertEqual(src.count("Race-safe"), 2)
        self.assertIn("omniroute_wait_health() {", src)
        self.assertNotIn("for i in $(seq 1 30)", src)
        early = src[src.index("إقلاع مبكر لخادم OmniRoute"):
                    src.index("== 2) yt-dlp")]
        self.assertLess(early.index("omniroute_wait_health"),
                        early.index("serve --no-open --daemon"))
        self.assertIn("لا يُطلق ثانٍ", early)
        step10 = src[src.index("== 10) خادم OmniRoute"):
                     src.index("== 11) gitleaks")]
        self.assertLess(step10.index("omniroute_wait_health"),
                        step10.index("serve --no-open --daemon"))
        self.assertIn("لا يُطلق ثانٍ", step10)


class TestMesaVulkanGuard20261207(unittest.TestCase):
    """Mesa Vulkan منزلي (حل دائم 2026-12-12 بأمر المستخدم):
    الفحص منزلي أولًا (~/opt/mesa: ICD + libvulkan_lvp.so)
    وحزمة النظام بديل مقبول؛ والإصلاح الخلفي يستخرج الـ.deb
    إلى الـhome (apt-get download) وتثبيت apt بديل أخير فقط.
    بلا إزالة لأي حزمة مثبتة — الغياب يُحاكى ببديل dpkg ومجلدات
    مؤقتة. setup-env.sh ما زال بلا تثبيت mesa (اختبار T2)."""

    def _mesa_func_src(self):
        src = _read(GUARD)
        m = re.search(r"(?ms)^mesa_vulkan_ok\(\) \{.*?^\}", src)
        self.assertIsNotNone(m, "لم تُوجد mesa_vulkan_ok في الحارس")
        return m.group(0)

    def _run_mesa_func(self, dpkg_exit=None, icd_files=None,
                       home_files=None):
        """شغّل mesa_vulkan_ok المستخرجة: dpkg_exit بديل لأمر dpkg
        (None = الحقيقي)، وicd_files ملفات ICD نظامية مزيفة في
        مجلد مؤقت (() = فارغ؛ None = النظامي الحقيقي)، وhome_files
        ملفات منزلية مزيفة نسبية إلى STUDIO_MESA_HOME مؤقت
        (() = مجلد فارغ؛ None = المنزلي الحقيقي ~/opt/mesa)."""
        with tempfile.TemporaryDirectory() as d:
            funcs = os.path.join(d, "funcs.sh")
            with open(funcs, "w", encoding="utf-8") as f:
                f.write('HOME_DIR="%s"\n' % os.path.expanduser("~")
                        + self._mesa_func_src()
                        + "\nmesa_vulkan_ok; echo $?\n")
            env = dict(os.environ)
            if dpkg_exit is not None:
                stub_dir = os.path.join(d, "bin")
                os.makedirs(stub_dir)
                stub = os.path.join(stub_dir, "dpkg")
                with open(stub, "w", encoding="utf-8") as f:
                    f.write("#!/bin/bash\nexit %d\n" % dpkg_exit)
                os.chmod(stub, 0o755)
                env["PATH"] = (stub_dir + ":"
                               + env.get("PATH", "/usr/bin:/bin"))
            if icd_files is not None:
                icd_dir = os.path.join(d, "icd.d")
                os.makedirs(icd_dir)
                for name in icd_files:
                    with open(os.path.join(icd_dir, name),
                              "w", encoding="utf-8") as f:
                        f.write("{}\n")
                env["VULKAN_ICD_DIR"] = icd_dir
            if home_files is not None:
                mesa_home = os.path.join(d, "mesa")
                os.makedirs(mesa_home)
                for rel in home_files:
                    path = os.path.join(mesa_home, rel)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w", encoding="utf-8") as f:
                        f.write("{}\n")
                env["STUDIO_MESA_HOME"] = mesa_home
            r = subprocess.run(["/bin/bash", funcs],
                               capture_output=True, text=True,
                               env=env, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            return int(r.stdout.strip().splitlines()[-1])

    @staticmethod
    def _mesa_home_live():
        """الملفات المنزلية موجودة فعلًا على هذه الآلة."""
        home = os.path.expanduser("~/opt/mesa")
        return (os.path.isfile(os.path.join(home, "lvp_icd.json"))
                and os.path.isfile(os.path.join(
                    home, "usr", "lib", "x86_64-linux-gnu",
                    "libvulkan_lvp.so")))

    @staticmethod
    def _mesa_installed_live():
        """حزمة النظام مثبّتة فعلًا + ملف ICD نظامي موجود."""
        import glob
        r = subprocess.run(["dpkg", "-s", "mesa-vulkan-drivers"],
                           capture_output=True, timeout=30)
        if r.returncode != 0:
            return False
        return bool(glob.glob("/usr/share/vulkan/icd.d/lvp_icd*.json"))

    _HOME_BOTH = ("lvp_icd.json",
                  "usr/lib/x86_64-linux-gnu/libvulkan_lvp.so")

    def test_guard_has_mesa_check_and_repair(self):
        """الفحص المنزلي أولًا والإصلاح بالاستخراج للـhome موجودان،
        وتثبيت apt بديل أخير، والتثبيت ليس في setup-env.sh."""
        src = _read(GUARD)
        self.assertIn("mesa_vulkan_ok() {", src)
        self.assertIn("mesa_home_restore() {", src)
        self.assertIn("STUDIO_MESA_HOME", src)
        self.assertIn("libvulkan_lvp.so", src)
        self.assertIn("dpkg -s mesa-vulkan-drivers", src)
        self.assertIn("mesa_vulkan_ok || mesa_missing=1", src)
        self.assertIn("mesa-vulkan:", src)
        self.assertIn(
            "WOULD: restore mesa-vulkan to ~/opt/mesa "
            "(background, apt download)", src)
        self.assertIn("NEED_MESA", src)
        self.assertIn("apt-get download mesa-vulkan-drivers", src)
        self.assertIn("dpkg-deb -x", src)
        # تثبيت apt بديل أخير فقط بعد فشل الاستخراج المنزلي.
        self.assertIn("apt-get install -y mesa-vulkan-drivers", src)
        self.assertLess(src.index("mesa_home_restore; then"),
                        src.index("apt-get install -y "
                                  "mesa-vulkan-drivers"))
        self.assertIn("timeout 600 apt-get install", src)
        # مهلة التحديث 900ث لا 300ث: apt-get update استغرق ~8.5 دقائق
        # في 7 ديسمبر 2026 فتجاوز 300ث وفشل الإصلاح الخلفي قبل التثبيت.
        self.assertIn("timeout 900 apt-get update", src)
        self.assertIn("install exited 0 but check still fails", src)
        # الإصلاح داخل الإصلاح الخلفي وبعد انتظار قفل apt لا قبله.
        self.assertLess(src.index("while apt_lock_held"),
                        src.index("mesa-vulkan-drivers (apt download"))
        # غياب Mesa وحده يطلق الإصلاح الخلفي حتى مع NEED فارغة.
        self.assertIn('[ "${#NEED[@]}" -gt 0 ] || [ "$NEED_MESA" -eq 1 ]',
                      src)
        # التثبيت في الحارس وحده — setup-env.sh بلا تثبيت (T2).
        self.assertNotIn("apt-get install -y mesa-vulkan-drivers",
                         _read(SETUP))

    def test_mesa_home_files_pass_without_package(self):
        """ملفات منزلية كاملة = 0 حتى مع غياب حزمة النظام وICD
        النظامي — قلب الحل الدائم: لا اعتماد على apt."""
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=1, icd_files=(),
            home_files=self._HOME_BOTH), 0)

    def test_mesa_home_missing_one_leg_falls_back(self):
        """رجل منزلية واحدة (ICD بلا مكتبة) لا تكفي وحدها؛ بلا
        حزمة نظام أيضًا = 1."""
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=1, icd_files=(),
            home_files=("lvp_icd.json",)), 1)
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=1, icd_files=(),
            home_files=("usr/lib/x86_64-linux-gnu/"
                        "libvulkan_lvp.so",)), 1)

    def test_mesa_vulkan_ok_live_present(self):
        """حيًا: منزلي أو نظامي موجود فالدالة ترجع 0."""
        if not (self._mesa_home_live()
                or self._mesa_installed_live()):
            raise unittest.SkipTest(
                "mesa-vulkan غائبة حيًا (منزليًا ونظاميًا) — بيئة CI")
        self.assertEqual(self._run_mesa_func(), 0)

    def test_mesa_vulkan_ok_detects_missing_package(self):
        """حزمة غائبة ومنزلي فارغ = 1 رغم وجود ICD نظامي حيًا."""
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=1, icd_files=None, home_files=()), 1)

    def test_mesa_vulkan_ok_detects_missing_icd(self):
        """حزمة مثبّتة بلا ICD نظامي ومنزلي فارغ = 1."""
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=0, icd_files=(), home_files=()), 1)

    def test_mesa_vulkan_ok_accepts_fake_icd(self):
        """حزمة مثبّتة + ICD نظامي مزيف = 0 (البديل النظامي)."""
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=0, icd_files=("lvp_icd.x86_64.json",),
            home_files=()), 0)
        self.assertEqual(self._run_mesa_func(
            dpkg_exit=0, icd_files=("lvp_icd.json",),
            home_files=()), 0)

    @unittest.skipUnless(
        os.path.isfile(os.path.expanduser(
            "~/workspace/studio-env-restore.service")),
        "آلة غير مهيأة (بلا ملف خدمة) — بيئة CI")
    def test_dry_run_reports_mesa_ok_live(self):
        """حيًا على الآلة المهيأة: الفحص الجاف يبلغ mesa-vulkan: OK
        بلا سطر WOULD للاستعادة."""
        if not (self._mesa_home_live()
                or self._mesa_installed_live()):
            raise unittest.SkipTest(
                "mesa-vulkan غائبة حيًا (منزليًا ونظاميًا) — بيئة CI")
        env = dict(os.environ, PATH=FULL_PATH)
        r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("mesa-vulkan: OK", r.stdout)
        self.assertNotIn("WOULD: restore mesa-vulkan", r.stdout)

    @unittest.skipIf(
        os.path.expanduser("~").startswith(("/tmp/", "/var/tmp/")),
        "HOME مؤقت: الحارس يكتم سطور WOULD عمدًا")
    def test_dry_run_reports_mesa_missing_when_simulated(self):
        """غياب مُحاكى (بديل dpkg + ICD نظامي فارغ + منزلي فارغ):
        الفحص الجاف يبلغ MISSING + سطر WOULD — بلا تنفيذ فعلي."""
        with tempfile.TemporaryDirectory() as d:
            stub_dir = os.path.join(d, "bin")
            os.makedirs(stub_dir)
            stub = os.path.join(stub_dir, "dpkg")
            with open(stub, "w", encoding="utf-8") as f:
                f.write("#!/bin/bash\nexit 1\n")
            os.chmod(stub, 0o755)
            icd_dir = os.path.join(d, "icd.d")
            os.makedirs(icd_dir)
            mesa_home = os.path.join(d, "mesa")
            os.makedirs(mesa_home)
            env = dict(os.environ,
                       PATH=stub_dir + ":" + FULL_PATH,
                       VULKAN_ICD_DIR=icd_dir,
                       STUDIO_MESA_HOME=mesa_home)
            r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                               capture_output=True, text=True, env=env,
                               timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("mesa-vulkan: MISSING", r.stdout)
        self.assertIn(
            "WOULD: restore mesa-vulkan to ~/opt/mesa "
            "(background, apt download)", r.stdout)


class TestEnvWipePermanentFix(unittest.TestCase):
    """حل دائم لمسح البيئة (2026-12-15): المسح لا يُمنع على هذه
    المنصة، فالاستعادة فورية عند أول طلب."""

    def test_links_restored_before_server(self):
        """الروابط ومسارات ClamAV قبل الخادم: مهلة خطاف الشل (20ث)
        كانت تقتل الحارس أثناء انتظار صحة الخادم قبل إعادة الروابط."""
        src = _read(GUARD)
        self.assertLess(src.index("إصلاح سريع متزامن: روابط"),
                        src.index("إصلاح سريع متزامن: خادم OmniRoute"))
        self.assertLess(src.index("إصلاح سريع متزامن: مسارات تشغيل ClamAV"),
                        src.index("إصلاح سريع متزامن: خادم OmniRoute"))

    def test_server_no_prewait_when_nothing_listening(self):
        """لا انتظار 30ث إن لم يستمع شيء — الإقلاع فوري بعد الريستارت."""
        src = _read(GUARD)
        block = src[src.index("إصلاح سريع متزامن: خادم OmniRoute"):]
        self.assertIn('if [ -n "$(omniroute_bind_address)" ]; then',
                      block[:1200])

    def test_fast_mode_skips_server_and_background(self):
        """--fast: خدمة+روابط+مسارات فقط، بلا خادم ولا إصلاح خلفي."""
        src = _read(GUARD)
        self.assertIn("--fast) FAST=1", src)
        self.assertIn('[ "$server_down" -eq 1 ] && [ "$FAST" -eq 0 ]',
                      src)
        # بوابة الخلفية صارت تشمل TEMP_HOME أيضًا (2026-12-19):
        # HOME مؤقت لا يطلق إصلاحًا خلفيًا يكتب روابط النظام.
        self.assertIn('[ "$FAST" -eq 0 ] && [ "$TEMP_HOME" -eq 0 ] '
                      '&& { [ "${#NEED[@]}" -gt 0 ]', src)

    def test_studio_fast_restore_and_home_path(self):
        """studio.py: استعادة فورية عند كل أمر (حتى القراءة فقط)
        ومجلدات أدوات الـhome على PATH فلا اعتماد على الروابط."""
        src = _read(STUDIO_PY)
        self.assertIn("def _fast_restore_links():", src)
        self.assertIn('"/bin/bash", script, "--fast"', src)
        self.assertIn("_fast_restore_links()", src)
        for d in ('"opt", "mlt", "bin"', '"opt", "ollama", "bin"',
                  '"opt", "clamav", "usr", "bin"'):
            self.assertIn(d, src)


class TestTempHomeGuard20261219(unittest.TestCase):
    """HOME مؤقت لا يكتب روابط النظام (2026-12-19): محاكاة CI
    بـHOME نظيف تحت /tmp أعادت كتابة روابط /usr/local/bin ومسارات
    ClamAV لتشير إلى الـhome المؤقت فكسرت البيئة الحقيقية."""

    _SYSTEM_LINKS = (
        ["/usr/local/bin/" + t for t in
         ("melt", "yt-dlp", "omniroute", "ollama", "piper", "zstd",
          "clamscan")]
        + ["/var/lib/clamav", "/etc/clamav/certs"])

    def _snapshot(self):
        snap = {}
        for path in self._SYSTEM_LINKS:
            snap[path] = os.readlink(path) if os.path.islink(path) else None
        unit = "/etc/systemd/system/studio-env-restore.service"
        snap[unit] = _read(unit) if os.path.isfile(unit) else None
        return snap

    def test_temp_home_detection_and_gates_in_source(self):
        src = _read(GUARD)
        self.assertIn("TEMP_HOME=0", src)
        self.assertIn("/tmp|/tmp/*|/var/tmp|/var/tmp/*", src)
        self.assertIn('pwd -P', src)
        # الإصلاح يُلغى قبل أي كتابة نظامية، والخلفية مبوّبة أيضًا.
        self.assertIn("missing_links=()", src)
        self.assertIn("missing_clamav_paths=()", src)
        self.assertIn('[ "$TEMP_HOME" -eq 0 ] && { [ "${#NEED[@]}" -gt 0 ]',
                      src)
        self.assertIn("temp-home: ", src)
        self.assertIn("WOULD: skip system link writes (temporary HOME)",
                      src)

    def test_temp_home_fast_run_writes_no_system_links(self):
        before = self._snapshot()
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, PATH=FULL_PATH, HOME=home)
            r = subprocess.run(["/bin/bash", GUARD, "--fast"],
                               capture_output=True, text=True, env=env,
                               timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(before, self._snapshot(),
                         "HOME مؤقت غيّر روابط النظام أو ملف الخدمة")

    def test_temp_home_dry_run_reports_skip(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, PATH=FULL_PATH, HOME=home)
            r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                               capture_output=True, text=True, env=env,
                               timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("temp-home: YES (system link writes skipped)",
                      r.stdout)
        self.assertIn("WOULD: skip system link writes (temporary HOME)",
                      r.stdout)
        self.assertNotIn("WOULD: restore unit file", r.stdout)
        self.assertNotIn("WOULD: run setup-env.sh", r.stdout)

    def test_symlink_to_tmp_home_is_temp(self):
        """رابط في مكان حقيقي يشير إلى /tmp مؤقت أيضًا (pwd -P)."""
        with tempfile.TemporaryDirectory() as target:
            link = os.path.join(WORKSPACE, ".temp-home-link-test")
            try:
                os.symlink(target, link)
            except OSError as e:
                self.skipTest("تعذّر إنشاء رابط اختبار: %s" % e)
            try:
                env = dict(os.environ, PATH=FULL_PATH, HOME=link)
                r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                                   capture_output=True, text=True, env=env,
                                   timeout=60)
            finally:
                os.unlink(link)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("temp-home: YES", r.stdout)

    def test_real_home_is_not_temp(self):
        home = os.path.expanduser("~")
        if home.startswith(("/tmp/", "/var/tmp/")):
            self.skipTest("HOME الحقيقي نفسه تحت /tmp في هذه البيئة")
        env = dict(os.environ, PATH=FULL_PATH, HOME=home)
        r = subprocess.run(["/bin/bash", GUARD, "--dry-run"],
                           capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("temp-home: no", r.stdout)


if __name__ == "__main__":
    unittest.main()
