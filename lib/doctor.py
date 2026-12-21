#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""فحص بيئة studio (doctor) — تقرير PASS/FAIL صادق بلا ادعاء.

يُستخدم من `studio.py doctor` ومن `setup.sh`. كل فحص يرجع قاموسًا:
  {"name": ..., "ok": bool, "level": "error"|"warn",
   "detail": ..., "fix": ...}

- level "error": أساسي (التجربة `run --demo` والنشر لا يعملان بدونه).
- level "warn": اختياري أو لخط الإنتاج الكامل فقط (يُكمل بدونه).
- لا يصلح شيئًا بنفسه إلا عبر `ensure_config` (إنشاء config.yaml
  من المثال) وإنشاء مجلدي الفيديو والتشغيل — وكلاهما صريح من
  `--fix` فقط. لا يدّعي نجاح فحص فشل أبدًا.
"""
import difflib
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys

from lib import queue_check
import urllib.request

from lib import long_narration

STUDIO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# مسارات افتراضية مطابقة لـ studio.DEFAULTS (تُتجاوز بـ cfg).
DEFAULT_PATHS = {
    "openmontage_root": "~/workspace/openmontage",
    "concat_bin": "~/workspace/concat/squashfs-root/usr/bin/concat",
    "headless_editor": "~/workspace/headless-editor/editor.py",
    "videos_dir": "~/workspace/videos",
    "runs_dir": "~/workspace/studio/runs",
    "ensure_env": "~/workspace/ensure-env.sh",
    "logo_badge": os.path.join(STUDIO_DIR, "assets", "qisas-logo-badge.png"),
    "config_example": os.path.join(STUDIO_DIR, "config.example.yaml"),
    "config": os.path.join(STUDIO_DIR, "config.yaml"),
    "youtube_venv": os.path.join(STUDIO_DIR, ".venv-youtube",
                                 "bin", "python"),
}

INSTALL_HINTS = {
    "ffmpeg": "sudo apt-get install -y ffmpeg",
    "ffprobe": "sudo apt-get install -y ffmpeg",
    "git": "sudo apt-get install -y git",
    "node": "sudo apt-get install -y nodejs",
    "npm": "sudo apt-get install -y npm",
    "melt": "sudo apt-get install -y melt",
    "yt-dlp": "pip install --user yt-dlp",
    "piper": "ثبّت Piper في ~/.local/bin/piper (انظر README)",
    "omniroute": "npm install -g omniroute (ثم omniroute serve --daemon)",
}


def _which(cmd):
    return shutil.which(cmd)


# مواقع ثابتة في الـhome تنجو من إعادة تشغيل الـVM (روابط
# /usr/local/bin تُمسح معها، فيبلّغ doctor عن أداة موجودة أصلًا
# كغائبة). تُفحص فقط إن غاب الأمر عن PATH، وdoctor لا يصلح شيئًا.
_WHICH_FALLBACKS = {
    "piper": ("~/.local/bin/piper",),
    "yt-dlp": ("~/.local/bin/yt-dlp",),
    "omniroute": ("~/.npm-global/bin/omniroute", "/usr/bin/omniroute"),
}


def _check(cmd, name, level="error"):
    path = _which(cmd)
    if path:
        return {"name": name, "ok": True, "level": level,
                "detail": path, "fix": ""}
    for cand in _WHICH_FALLBACKS.get(cmd, ()):
        cand = os.path.expanduser(cand)
        if os.path.isfile(cand):
            return {"name": name, "ok": True, "level": level,
                    "detail": cand, "fix": ""}
    return {"name": name, "ok": False, "level": level,
            "detail": "غير موجود في PATH",
            "fix": INSTALL_HINTS.get(cmd, "")}


def _file_check(path, name, level="error", fix=""):
    path = os.path.expanduser(str(path))
    if os.path.isfile(path):
        return {"name": name, "ok": True, "level": level,
                "detail": path, "fix": ""}
    return {"name": name, "ok": False, "level": level,
            "detail": "غير موجود: %s" % path, "fix": fix}


def _dir_check(path, name, level="warn", fix=""):
    path = os.path.expanduser(str(path))
    if os.path.isdir(path):
        return {"name": name, "ok": True, "level": level,
                "detail": path, "fix": ""}
    return {"name": name, "ok": False, "level": level,
            "detail": "غير موجود: %s" % path, "fix": fix}


def _python_check():
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 9)
    return {"name": "Python ‏3.9+", "ok": ok, "level": "error",
            "detail": "Python %d.%d.%d" % (v.major, v.minor, v.micro),
            "fix": "" if ok else "ثبّت Python 3.9 أو أحدث"}


def _lib_check(module, name, level="error", fix=""):
    try:
        __import__(module)
        return {"name": name, "ok": True, "level": level,
                "detail": "مثبّت", "fix": ""}
    except ImportError:
        return {"name": name, "ok": False, "level": level,
                "detail": "غير مثبّت", "fix": fix}


def _font_check():
    try:
        out = subprocess.run(["fc-list"], capture_output=True, text=True, errors="replace",
                             timeout=15)
        if "Noto Naskh" in (out.stdout or ""):
            return {"name": "خط Noto Naskh Arabic", "ok": True,
                    "level": "error", "detail": "موجود", "fix": ""}
        return {"name": "خط Noto Naskh Arabic", "ok": False,
                "level": "error", "detail": "غير موجود",
                "fix": "sudo apt-get install -y fonts-noto-core"}
    except (OSError, subprocess.TimeoutExpired):
        return {"name": "خط Noto Naskh Arabic", "ok": False,
                "level": "warn", "detail": "تعذر فحص الخطوط (fc-list)",
                "fix": "sudo apt-get install -y fontconfig"}


def _omniroute_server_check():
    try:
        with urllib.request.urlopen("http://127.0.0.1:20128/api/health",
                                    timeout=2) as resp:
            ok = 200 <= resp.status < 500
    except Exception:
        ok = False
    return {"name": "خادم OmniRoute ‏(127.0.0.1:20128)", "ok": ok,
            "level": "warn",
            "detail": "يعمل" if ok else "متوقف (يُشغَّل تلقائيًا عند الحاجة)",
            "fix": "omniroute serve --no-open --daemon --port 20128"}


# ------------------------------------------------------------------
# فحص الكناري + فحص loopback (أنماط AlphaCLI 4.6 و4.16، جولة
# v0.1.65) — فحصان جديدان في run_checks (27 ← 29).
#
# - الكناري (4.6): طلب معروف-الصلاحية — قراءة الملف الذهبي
#   demo/story.txt ومطابقة محتواه حرفيًا. فشله يعني بيئة
#   مكسورة تُبطل الدفعة كلها، لا فحصًا منفردًا، فمستواه error
#   ورسالته تذكر «كناري» صراحة. إن غُيّرت القصة التجريبية
#   عمدًا حدّث `_CANARY_EXPECTED_STORY` معها — الفحص مقصود
#   أن يفشل عند أي تغيير غير معلن في الملف الذهبي.
# - loopback ‏(4.16): أي واجهة ويب محلية يجب أن تبقى مقصورة
#   على loopback؛ الفحص يقرأ /proc/net/tcp وtcp6 ويتأكد أن
#   المنفذ 20128 مستمع على 127.0.0.1 (أو ::1) فقط لا على
#   0.0.0.0. وإن لم يكن الخادم يعمل يُتخطى الفحص نظيفًا كما
#   يفعل `_omniroute_server_check` — لا فشل على خادم متوقف.
# ------------------------------------------------------------------

# المحتوى المتوقع حرفيًا لـ demo/story.txt (القصة التجريبية
# المدمجة — `studio.py run --demo`): ثلاث فقرات تنتهي بسطر جديد.
_CANARY_STORY_FILE = os.path.join(STUDIO_DIR, "demo", "story.txt")
_CANARY_EXPECTED_STORY = (
    "في قرية صغيرة على ضفة النيل، عاش رجل عجوز اسمه سليم، "
    "يزرع أرضه وحده منذ أربعين سنة.\n"
    "\n"
    "وفي سنة قحط جفّت الأرض، فباع سليم بقرته واشترى بثمنها بذورًا، "
    "ووزّع نصفها على جيرانه الفقراء.\n"
    "\n"
    "جاء المطر أخيرًا، فأنبتت أرض سليم ضعف ما أنبتت أرض غيره، "
    "فقال جيرانه: من زرع الخير حصده. وعاد الخير إلى القرية كلها، "
    "وصارت قصة سليم تُروى في كل مجلس، وصار جيرانه يزرعون معه أرضه كل عام. "
    "وصار سليم يطعم كل جائع يمر ببابه.\n"
)


def _canary_check(path=None, expected=None):
    """فحص الكناري (4.6): اقرأ الملف الذهبي المعروف وطابق
    محتواه حرفيًا. `path` و`expected` للحقن في الاختبارات
    (محاكاة ملف سليم/مفسود)."""
    name = "كناري: الملف الذهبي demo/story.txt"
    target = path or _CANARY_STORY_FILE
    want = _CANARY_EXPECTED_STORY if expected is None else expected
    try:
        with open(target, encoding="utf-8") as f:
            got = f.read()
    except OSError as e:
        return {"name": name, "ok": False, "level": "error",
                "detail": "كناري: تعذّر قراءة الملف الذهبي %s (%s) — "
                          "البيئة مكسورة، والدفعة كلها غير صالحة"
                          % (target, e),
                "fix": "أعد الملف الذهبي demo/story.txt إلى مكانه "
                       "ومحتواه المعروف ثم أعد الفحص"}
    if got != want:
        return {"name": name, "ok": False, "level": "error",
                "detail": "كناري: محتوى الملف الذهبي %s لا يطابق "
                          "المتوقع حرفيًا — البيئة مكسورة، والدفعة "
                          "كلها غير صالحة" % target,
                "fix": "أعد الملف الذهبي demo/story.txt إلى محتواه "
                       "المعروف ثم أعد الفحص"}
    return {"name": name, "ok": True, "level": "error",
            "detail": "كناري: الملف الذهبي سليم (%s)" % target,
            "fix": ""}


_OMNIROUTE_PORT = 20128
_LOOPBACK_ADDRESSES = ("127.0.0.1", "::1")


def _read_proc_net_file(path):
    """اقرأ ملف /proc/net/tcp أو tcp6 كنص (للحقن في الاختبارات
    عبر تمرير `read_text` بدل هذه الدالة)."""
    with open(path, encoding="utf-8") as f:
        return f.read()


def _proc_net_ip(raw, family):
    """حوّل عنوانًا محليًا من /proc/net/tcp[6] (سداسي عشري،
    little-endian لكل كلمة 4 بايتات) إلى نص IP. يرفع ValueError
    عند صيغة غير صالحة."""
    if family == 4:
        if len(raw) != 8:
            raise ValueError("عنوان IPv4 غير صالح: %s" % raw)
        octets = bytes.fromhex(raw)[::-1]
        return str(ipaddress.IPv4Address(octets))
    if len(raw) != 32:
        raise ValueError("عنوان IPv6 غير صالح: %s" % raw)
    words = b"".join(bytes.fromhex(raw[i:i + 8])[::-1]
                     for i in (0, 8, 16, 24))
    return str(ipaddress.IPv6Address(words))


def _proc_net_listeners(port, read_text=None):
    """كل المستمعين على `port` من /proc/net/tcp وtcp6:
    قائمة (ip, state) حيث state سداسي عشري («0A» = LISTEN).
    `read_text` للحقن في الاختبارات: دالة (path) ترجع النص
    أو ترفع OSError؛ وغياب الملف يُتخطى (غير لينكس)."""
    reader = read_text or _read_proc_net_file
    listeners = []
    for path, family in (("/proc/net/tcp", 4),
                         ("/proc/net/tcp6", 6)):
        try:
            text = reader(path)
        except OSError:
            continue
        for line in (text or "").splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            try:
                addr_raw, port_raw = parts[1].rsplit(":", 1)
                if int(port_raw, 16) != port:
                    continue
                ip = _proc_net_ip(addr_raw, family)
            except ValueError:
                continue
            listeners.append((ip, parts[3]))
    return listeners


def _omniroute_loopback_check(port=_OMNIROUTE_PORT, read_text=None):
    """فحص loopback ‏(4.16): تأكد أن خادم OmniRoute مستمع على
    loopback فقط. يُتخطى نظيفًا إن لم يكن الخادم يعمل (لا مستمع
    LISTEN على المنفذ) أو تعذّرت قراءة /proc/net/tcp — لا فشل
    على خادم متوقف. `read_text` للحقن في الاختبارات."""
    name = "خادم OmniRoute مقيد بـloopback (127.0.0.1:20128)"
    listening = [(ip, st) for ip, st in
                 _proc_net_listeners(port, read_text) if st == "0A"]
    if not listening:
        return {"name": name, "ok": True, "level": "warn",
                "detail": "الخادم متوقف — يُتخطى فحص الربط "
                          "(لا مستمع على المنفذ %d)" % port,
                "fix": ""}
    exposed = sorted({ip for ip, _ in listening
                      if ip not in _LOOPBACK_ADDRESSES})
    if exposed:
        return {"name": name, "ok": False, "level": "error",
                "detail": "الخادم مستمع على %s — مكشوف خارج "
                          "loopback؛ أي جهاز على الشبكة يصل إليه"
                          % "، ".join(exposed),
                "fix": "أوقف الخادم وأعد تشغيله بـ "
                       "HOSTNAME=127.0.0.1 (omniroute serve --no-open "
                       "--daemon --port 20128)، ثم أعد الفحص"}
    return {"name": name, "ok": True, "level": "warn",
            "detail": "مستمع على %s فقط"
                      % "، ".join(sorted({ip for ip, _ in listening})),
            "fix": ""}


def _writable_dir_check(path, name):
    path = os.path.expanduser(str(path))
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(
            path, ".doctor-write-test-%d" % os.getpid())
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return {"name": name, "ok": True, "level": "error",
                "detail": path, "fix": ""}
    except OSError as e:
        return {"name": name, "ok": False, "level": "error",
                "detail": "غير قابل للكتابة: %s (%s)" % (path, e),
                "fix": "أصلح صلاحيات المجلد"}


# بند 8 من استخراج AlphaCLI (جولة v0.1.41): التحقق من PATH في
# shell جديدة — إطلاق shell دخول نظيفة (بيئة فارغة إلا HOME،
# وPATH أدنى) وسؤالها أين تجد الثنائيات، فيثبت أن تعديل PATH
# يعمل بدل افتراضه (كما في install.sh الخاص بـAlphaCLI).
_CLEAN_SHELL_BINARIES = ("piper", "ffmpeg", "omniroute")
_CLEAN_SHELL_MIN_PATH = "/usr/bin:/bin"


def _expected_binary_path(cmd):
    """الموضع المتوقع لثنائي كما يراه doctor الآن (PATH ثم
    بدائل الـhome الثابتة) — نفس منطق `_check`."""
    path = _which(cmd)
    if path:
        return path
    for cand in _WHICH_FALLBACKS.get(cmd, ()):
        cand = os.path.expanduser(cand)
        if os.path.isfile(cand):
            return cand
    return None


def _run_clean_shell(script, timeout=15):
    """شغّل سكربتًا في shell دخول نظيفة: بيئة فارغة إلا HOME
    وPATH أدنى (/usr/bin:/bin) — فتقرأ ملفات بدء التشغيل
    (~/.profile) وتعيد بناء PATH كما تراه طرفية جديدة.
    يرجع (stdout, "") أو (None, سبب الفشل)."""
    shell = shutil.which("bash") or shutil.which("sh")
    if not shell:
        return None, "لا توجد shell (bash/sh) لتشغيل الفحص"
    env = {"HOME": os.path.expanduser("~"),
           "PATH": _CLEAN_SHELL_MIN_PATH}
    try:
        proc = subprocess.run([shell, "-lc", script],
                              capture_output=True, text=True, errors="replace",
                              timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, "تعذر تشغيل الـshell النظيفة (%s)" % e
    return proc.stdout or "", ""


def _clean_shell_path_check(runner=None, timeout=15):
    """فحص PATH في shell جديدة (بند 8 — AlphaCLI).

    يمرّ إن وجدت الـshell النظيفة كلًا من piper وffmpeg
    وomniroute في مواضعه المتوقعة (بعد حل الروابط الرمزية —
    فـ /usr/local/bin/piper و~/.local/bin/piper الثنائي نفسه).
    تحذير لا خطأ عند غياب ثنائي أو فوز ثنائي آخر بالاسم،
    مع رسالة عربية تقول ماذا يفعل المستخدم.
    `runner` للحقن في الاختبارات: دالة (script, timeout)
    ترجع (stdout, error) كما يرجع `_run_clean_shell`."""
    name = "PATH في shell جديدة (piper/ffmpeg/omniroute)"
    run = runner or _run_clean_shell
    script = ("for b in piper ffmpeg omniroute; do "
              "echo \"$b=$(command -v \"$b\" || echo __MISSING__)\"; done")
    try:
        stdout, error = run(script, timeout)
    except Exception as e:
        stdout, error = None, str(e)
    if stdout is None:
        return {"name": name, "ok": False, "level": "warn",
                "detail": error or "تعذر تشغيل الـshell النظيفة",
                "fix": "تأكد من وجود bash وأن ملفات بدء التشغيل "
                       "(~/.profile) سليمة، ثم أعد doctor"}
    found = {}
    for line in (stdout or "").splitlines():
        if "=" in line:
            cmd, path = line.split("=", 1)
            found[cmd.strip()] = path.strip()
    problems = []
    good = []
    for cmd in _CLEAN_SHELL_BINARIES:
        expected = _expected_binary_path(cmd)
        got = found.get(cmd)
        if expected is None:
            problems.append(
                "%s غير مثبّت أصلًا (لا في PATH ولا في بدائل الـhome) — "
                "ثبّته أولًا: %s" % (cmd, INSTALL_HINTS.get(cmd, "")))
        elif not got or got == "__MISSING__":
            problems.append(
                "%s موجود في %s لكن الـshell الجديدة لا تجده — أضف "
                "مجلده إلى PATH" % (cmd, expected))
        elif os.path.realpath(got) != os.path.realpath(expected):
            problems.append(
                "ثنائي آخر يفوز باسم %s في الـshell الجديدة: %s بدل "
                "%s — أزل الثنائي الآخر من PATH أو أعد ترتيب PATH"
                % (cmd, got, expected))
        else:
            good.append("%s=%s" % (cmd, got))
    if not problems:
        return {"name": name, "ok": True, "level": "warn",
                "detail": "؛ ".join(good), "fix": ""}
    fix = ("أضف مجلدات الأدوات إلى PATH في ~/.bashrc و~/.profile: "
           "export PATH=\"$HOME/.local/bin:$HOME/.npm-global/bin:"
           "$PATH\" — ثم افتح طرفية جديدة وأعد "
           "`python3 studio.py doctor`")
    return {"name": name, "ok": False, "level": "warn",
            "detail": "؛ ".join(problems), "fix": fix}


def _protect_check(cfg=None):
    """حماية المشروع — مسح أسرار + .gitignore + نسخة احتياطية
    (المجموعة السريعة من `protect`، بلا عمليات خارجية).
    الفحص الكامل (سلامة + صلاحيات) بأمر `protect`."""
    from lib import protect as protect_lib
    results = protect_lib.run_fast_checks()
    fails = [r for r in results
             if r["ok"] is False and r["level"] == "error"]
    warns = [r for r in results if r["ok"] is False]
    detail = "؛ ".join(r["detail"] for r in results)
    if fails:
        return {"name": "حماية المشروع (protect)", "ok": False,
                "level": "error", "detail": detail[:300],
                "fix": "شغّل `python3 studio.py protect` للتفاصيل"}
    if warns:
        return {"name": "حماية المشروع (protect)", "ok": False,
                "level": "warn", "detail": detail[:300],
                "fix": "شغّل `python3 studio.py protect` للتفاصيل"}
    return {"name": "حماية المشروع (protect)", "ok": True,
            "level": "ok", "detail": detail[:300], "fix": ""}


def _queue_check(cfg=None):
    """بنية ملف الطابور (جولة v0.1.37) — خطأ إن معطوب،
    تحذير إن غاب الملف (تثبيت جديد بلا طابور بعد)."""
    queue_file = None
    if cfg:
        queue_file = (cfg.get("paths") or {}).get("queue_file")
    if not queue_file:
        # بلا طابور مُعدّ (تثبيت جديد): لا نشير إلى أي مسار
        # افتراضي — فلا مسار طابور داخل المستودع أصلًا — بل
        # نبلغ أن لا طابور بعد وأن `queue add` ينشئه.
        return {"name": "بنية الطابور",
                "ok": False,
                "level": "warn",
                "detail": "لا طابور بعد — أنشئه بـ `queue add`",
                "fix": "أنشئه بـ `queue add` أو انسخ ملف طابور موجود"}
    path = os.path.expanduser(queue_file)
    if not os.path.isfile(path):
        return {"name": "بنية الطابور",
                "ok": False,
                "level": "warn",
                "detail": "ملف الطابور غير موجود بعد: %s" % path,
                "fix": "أنشئه بـ `queue add` أو انسخ ملف طابور موجود"}
    ok, issues = queue_check.validate_queue_file(path)
    if ok:
        return {"name": "بنية الطابور",
                "ok": True,
                "level": "ok",
                "detail": "الطابور سليم (لا أرقام/عناوين/مواعيد مكررة)"}
    return {"name": "بنية الطابور",
            "ok": False,
            "level": "error",
            "detail": "; ".join(issues[:3]),
            "fix": "شغّل: python3 studio.py queue validate"}


# ------------------------------------------------------------------
# فحوصات تغطية doctor الموحَّد (جولة أنماط المشاريع v0.1.68):
# flow-agent §6.8 يطلب أن يغطي أمر doctor: الإصدار، قاعدة
# البيانات، الرصيد المخزَّن، مفاتيح API الرسمية، مجلدات
# الإخراج (الأخيرة مغطاة أصلًا بفحصي مجلدي الفيديو والتشغيل
# القابلين للكتابة)؛ وshorts §6.14 يطلب أن يسمّي doctor
# المشكلة ويقترح أقرب إعداد صحيح عند الخطأ المطبعي في إعداد.
# الخمسة هنا (الإصدار + سجل المهام + الرصيد + المفاتيح +
# مفاتيح الإعداد) رفعت run_checks من 29 إلى 34؛ والتقرير
# الرئيسي (مع الترخيص وفحوص المضيف الأربع) من 34 إلى 39.
# بوابة العتاد (جولة أنماط Mimvox، W5): +1 فحص موارد →
# run_checks ‏35 والتقرير الرئيسي 40.
# ------------------------------------------------------------------

_VERSION_LINE_RE = re.compile(r'^VERSION\s*=\s*"([^"]+)"', re.M)
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def _version_check(studio_py=None):
    """فحص الإصدار: VERSION معلنة في studio.py وبصيغة semver.

    بلا استيراد studio (يستورد doctor فيُدخل في حلقة) — قراءة
    نصية للسطر. خطأ أساسي عند غياب الإعلان أو فساد صيغته
    (شجرة مكسورة). `studio_py` للحقن في الاختبارات."""
    name = "إصدار الاستوديو (VERSION)"
    path = studio_py or os.path.join(STUDIO_DIR, "studio.py")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        return {"name": name, "ok": False, "level": "error",
                "detail": "تعذّر قراءة %s (%s)" % (path, e),
                "fix": "تأكد من وجود studio.py في مجلد الاستوديو"}
    match = _VERSION_LINE_RE.search(text)
    if not match:
        return {"name": name, "ok": False, "level": "error",
                "detail": "لا يوجد إعلان VERSION في studio.py",
                "fix": "أعد إعلان VERSION في studio.py "
                       "(مثال: VERSION = \"0.1.69\")"}
    version = match.group(1)
    if not _SEMVER_RE.match(version):
        return {"name": name, "ok": False, "level": "error",
                "detail": "الإصدار «%s» ليس بصيغة semver (X.Y.Z)"
                          % version,
                "fix": "صحّح VERSION في studio.py إلى صيغة X.Y.Z"}
    return {"name": name, "ok": True, "level": "error",
            "detail": "الإصدار %s" % version, "fix": ""}


def _jobs_registry_check(cfg=None):
    """فحص قاعدة البيانات — سجل المهام (runs/jobs.jsonl،
    مكافئ flow.db لدى flow-agent): غيابه تحذير (تثبيت جديد
    بلا مهام بعد)؛ وسطر JSON تالف أو بلا job_id خطأ أساسي
    يسمّي أول سطر تالف (القارئ العادي يتخطاه بصمت فلا يُعتمد
    عليه هنا)."""
    name = "قاعدة البيانات (سجل المهام jobs.jsonl)"
    runs_dir = ((cfg or {}).get("paths") or {}).get("runs_dir")
    if not runs_dir:
        runs_dir = DEFAULT_PATHS["runs_dir"]
    try:
        from lib import job_registry as _jr
        filename = _jr.REGISTRY_FILENAME
    except Exception:
        filename = "jobs.jsonl"
    path = os.path.join(os.path.expanduser(str(runs_dir)), filename)
    if not os.path.isfile(path):
        return {"name": name, "ok": False, "level": "warn",
                "detail": "لا سجل مهام بعد: %s (تثبيت جديد — يُنشأ "
                          "عند أول مهمة)" % path,
                "fix": "لا شيء — يُنشأ تلقائيًا عند أول مهمة"}
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as e:
        return {"name": name, "ok": False, "level": "error",
                "detail": "تعذّرت قراءة سجل المهام %s (%s)"
                          % (path, e),
                "fix": "أصلح صلاحيات الملف ثم أعد الفحص"}
    bad = []
    count = 0
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            bad.append(i)
            continue
        if isinstance(record, dict) and record.get("job_id"):
            count += 1
        else:
            bad.append(i)
    if bad:
        return {"name": name, "ok": False, "level": "error",
                "detail": "سجل المهام %s فيه %d سطرًا تالفًا "
                          "(أولها: سطر %s) من %d — السجل غير موثوق"
                          % (path, len(bad), bad[0], len(lines)),
                "fix": "احذف السطور التالفة من %s (بعد نسخة "
                       "احتياطية) أو أعد بناء السجل" % path}
    return {"name": name, "ok": True, "level": "warn",
            "detail": "سجل المهام سليم (%d مهمة في %s)"
                      % (count, path),
            "fix": ""}


def _stored_balance_check(cfg=None):
    """فحص الرصيد المخزَّن (veo.balance_units في الإعداد):
    غيابه تحذير (لم تُسجَّل قراءة بعد)؛ وقِدَمه أو جهل عمره
    تحذير بعمره؛ والرصيد الحديث سليم. قراءة مخزَّنة فقط —
    بلا شبكة وبلا إنفاق."""
    name = "الرصيد المخزَّن (Veo)"
    veo = (cfg or {}).get("veo") or {}
    balance = veo.get("balance_units")
    if balance is None:
        return {"name": name, "ok": False, "level": "warn",
                "detail": "لم تُسجَّل قراءة رصيد بعد",
                "fix": "حدّث `veo.balance_units` بعد أول توليد في "
                       "Flow (`balance --set N`)"}
    try:
        units = int(balance)
    except (TypeError, ValueError):
        return {"name": name, "ok": False, "level": "warn",
                "detail": "قراءة الرصيد المخزَّنة غير رقمية: %r"
                          % (balance,),
                "fix": "صحّح `veo.balance_units` في config.yaml "
                       "(`balance --set N`)"}
    try:
        from lib import balance as _balance
        age_warnings = _balance.balance_age_warnings(
            veo.get("updated_at"))
    except Exception:
        age_warnings = []
    if age_warnings:
        return {"name": name, "ok": False, "level": "warn",
                "detail": "%d وحدة — %s" % (units, age_warnings[0]),
                "fix": "حدّث الرصيد من Flow قبل أي توليد جديد "
                       "(`balance --set N`)"}
    return {"name": name, "ok": True, "level": "warn",
            "detail": "الرصيد المخزَّن %d وحدة (حديث)" % units,
            "fix": ""}


# مفاتيح API الرسمية التي يقرأها الاستوديو من البيئة (وجود
# فقط — القيمة لا تُقرأ ولا تُطبع أبدًا). Gemini عبر مساعد
# الـconnector الآمن مغطى في `doctor --llm` لا هنا.
_OFFICIAL_API_KEY_ENV = ("OMNIROUTE_API_KEY", "GROQ_API_KEY")


def _official_api_keys_check(environ=None):
    """فحص مفاتيح API الرسمية: OmniRoute (بوابة الذكاء) وGroq
    (الركن الثاني المجاني). غيابهما معًا تحذير لا خطأ —
    الاستوديو يعمل بلا مفاتيح عبر النماذج المجانية بلا مفتاح
    والمساعد الآمن. `environ` للحقن في الاختبارات."""
    name = "مفاتيح API الرسمية (OmniRoute/Groq)"
    env = os.environ if environ is None else environ
    present = [key for key in _OFFICIAL_API_KEY_ENV
               if (env.get(key) or "").strip()]
    if present:
        return {"name": name, "ok": True, "level": "warn",
                "detail": "مضبوط: %s" % "، ".join(present),
                "fix": ""}
    return {"name": name, "ok": False, "level": "warn",
            "detail": "لا مفتاح API رسمي مضبوط في البيئة "
                      "(OMNIROUTE_API_KEY ولا GROQ_API_KEY)",
            "fix": "أضف مفتاح OmniRoute (متغير البيئة "
                   "OMNIROUTE_API_KEY) أو اتصال Groq في OmniRoute "
                   "بمفتاح مجاني "
                   "(راجع free-keys/omniroute-combos.json)"}


def _known_config_keys(example_path=None):
    """مفاتيح الإعداد المعروفة من config.example.yaml (مستوى
    أعلى + مستوى واحد متداخل: `section.key`) + مفاتيح قسم
    `veo` (يكتبها `balance --set` ولا تظهر في المثال).
    تحليل نصي بسيط بلا YAML (الأسطر المعلّقة تُتخطى)؛ وغياب
    الملف يرجع مجموعة فارغة فيبلّغ الفحص بتخطيه."""
    path = example_path or os.path.join(STUDIO_DIR,
                                        "config.example.yaml")
    known = set()
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return known
    current = None
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        top = re.match(r"^([A-Za-z0-9_]+):", line)
        if top:
            current = top.group(1)
            known.add(current)
            continue
        nested = re.match(r"^  ([A-Za-z0-9_]+):", line)
        if nested and current:
            known.add("%s.%s" % (current, nested.group(1)))
    known.update({"veo", "veo.balance_units", "veo.cap_units",
                  "veo.updated_at", "veo.renews",
                  "veo.daily_cost_min", "veo.daily_cost_max"})
    return known


def _config_keys_check(cfg=None, example_path=None):
    """فحص مفاتيح الإعداد (shorts §6.14): أي مفتاح غير معروف
    في config.yaml يُسمَّى ويُقترح أقرب إعداد صحيح — فالخطأ
    المطبعي في مفتاح يُتجاهل بصمت اليوم فيبقى الإعداد بلا
    أثر. تحذير لا خطأ (المفاتيح المجهولة لا تكسر التشغيل).
    `example_path` للحقن في الاختبارات."""
    name = "مفاتيح الإعداد (بلا أخطاء مطبعية)"
    known = _known_config_keys(example_path)
    if not known:
        return {"name": name, "ok": False, "level": "warn",
                "detail": "تعذّر قراءة مفاتيح الإعداد المعروفة من "
                          "config.example.yaml — يُتخطى فحص الأخطاء "
                          "المطبعية",
                "fix": "تأكد من وجود config.example.yaml في مجلد "
                       "الاستوديو"}
    present = set()
    for key, value in (cfg or {}).items():
        present.add(str(key))
        if isinstance(value, dict):
            for sub in value:
                present.add("%s.%s" % (key, sub))
    unknown = sorted(present - known)
    if not unknown:
        return {"name": name, "ok": True, "level": "warn",
                "detail": "كل مفاتيح الإعداد معروفة "
                          "(%d مفتاحًا)" % len(present),
                "fix": ""}
    problems = []
    for key in unknown[:3]:
        close = difflib.get_close_matches(key, sorted(known),
                                          n=1, cutoff=0.6)
        if close:
            problems.append("«%s» غير معروف — هل تقصد «%s»؟"
                            % (key, close[0]))
        else:
            problems.append("«%s» غير معروف ولا يوجد إعداد قريب منه"
                            % key)
    detail = "؛ ".join(problems)
    if len(unknown) > 3:
        detail += "؛ و%d أخرى" % (len(unknown) - 3)
    return {"name": name, "ok": False, "level": "warn",
            "detail": detail,
            "fix": "صحّح المفتاح في config.yaml "
                   "(راجع config.example.yaml) — الإعدادات غير "
                   "المعروفة تُتجاهل بصمت"}


def run_checks(cfg=None, fast=False):
    """شغّل كل الفحوصات. يرجع قائمة قواميس (بالترتيب الظاهر للمستخدم).

    جولة أنماط المشاريع v0.1.68: 34 فحصًا (29 السابقة + 5
    تغطية: الإصدار، سجل المهام، الرصيد المخزَّن، مفاتيح API
    الرسمية، مفاتيح الإعداد)؛ وجولة أنماط Mimvox (W5):
    +1 بوابة عتاد (رام/قرص) = 35؛ ثم فحوص لاحقة حتى 40
    (جولة 2026-12-07: العدد الحي 40 — راجع `doctor --json`
    و`scripts/sync_doc_numbers.py --check` بدل هذا التعليق).

    `fast=True` يتخطى الفحصين البطيئين التحذيريين فقط (PATH في
    shell جديدة + خادم OmniRoute — كلاهما warn لا error)؛
    لبوابة دفعة الإنتاج قبل التنفيذ — فلا يغيّر نتيجة البوابة
    (التي توقف الدفعة عند error فقط) ويبقيها سريعة.
    """
    cfg = cfg or {}
    p = dict(DEFAULT_PATHS)
    if cfg.get("openmontage", {}).get("root"):
        p["openmontage_root"] = cfg["openmontage"]["root"]
    if cfg.get("concat", {}).get("bin"):
        p["concat_bin"] = cfg["concat"]["bin"]
    if (cfg.get("headless") or {}).get("editor"):
        p["headless_editor"] = cfg["headless"]["editor"]
    if cfg.get("paths", {}).get("videos_dir"):
        p["videos_dir"] = cfg["paths"]["videos_dir"]
    if cfg.get("paths", {}).get("runs_dir"):
        p["runs_dir"] = cfg["paths"]["runs_dir"]

    checks = [
        _canary_check(),
        _version_check(),
        _python_check(),
        _check("ffmpeg", "ffmpeg (أساسي للريندر)"),
        _check("ffprobe", "ffprobe (قراءة مدد الفيديو)"),
        _check("git", "git", level="warn"),
        _check("node", "node (لـ OpenMontage)", level="warn"),
        _check("npm", "npm (لتثبيت OmniRoute)", level="warn"),
        _check("melt", "melt/MLT (خلفية تجميع بديلة)", level="warn"),
        _check("yt-dlp", "yt-dlp (لتحليل المراجع)", level="warn"),
        # Piper وثنائيه وموديله وheadless-editor: تحذير لا خطأ
        # (جولة v0.1.68): غيابها لا يمنع المجموعة الكاملة —
        # الاختبارات تتخطى مساراتها أو تحاكيها، وheadless خلفية
        # بديلة من ثلاث — وكان مستوى error يُسقط `doctor --json`
        # في CI برمز 7 رغم أن الحاوية لا تحوي هذه الأدوات أصلًا.
        _check("piper", "Piper (ثنائي السرد)", level="warn"),
        _file_check(long_narration.PIPER_MODEL, "موديل صوت Piper "
                    "(ar_JO-kareem-medium)", level="warn",
                    fix="نزّل الموديل من "
                        "https://huggingface.co/rhasspy/piper-voices/"
                        "resolve/main/ar/ar_JO/kareem/medium/"
                        "ar_JO-kareem-medium.onnx إلى "
                        "~/workspace/tts-models/ (ومعه ملف الإعداد "
                        "من الرابط نفسه + .json) — أو شغّل bash setup.sh"),
        _file_check(p["headless_editor"], "محرر headless-editor "
                    "(خلفية التجربة)", level="warn",
                    fix="headless-editor نواة خاصة بالمالك غير متاحة "
                        "علنًا — لا استنساخ لها؛ والبديل لـ `run` هو "
                        "`--backend mlt` أو `concat`"),
        _lib_check("yaml", "PyYAML (قراءة config.yaml)",
                   fix="pip install --user pyyaml"),
        _lib_check("PIL", "Pillow (خلفيات التجربة)",
                   fix="pip install --user pillow"),
        _font_check(),
        _file_check(p["logo_badge"], "شارة شعار «قصص وعبر»",
                    fix="تأكد من وجود الشارة في assets/"
                        "qisas-logo-badge.png"),
        _file_check(p["config"], "ملف config.yaml", level="warn",
                    fix="cp config.example.yaml config.yaml"),
        _writable_dir_check(p["videos_dir"], "مجلد الفيديو (قابل للكتابة)"),
        _writable_dir_check(p["runs_dir"], "مجلد التشغيل (قابل للكتابة)"),
        _check("omniroute", "OmniRoute (بوابة الذكاء)", level="warn"),
        # fast=True يتخطى هذين الفحصين البطيئين التحذيريين
        # (انظر docstring أعلاه) — لبوابة الدفعة فقط.
        *([] if fast else [_clean_shell_path_check()]),
        *([] if fast else [_omniroute_server_check()]),
        _omniroute_loopback_check(),
        _dir_check(p["openmontage_root"], "OpenMontage (خط الإنتاج)",
                   level="warn",
                   fix="استنسخ https://github.com/OpenMontageInc/OpenMontage"),
        _file_check(p["concat_bin"], "Concat (التجميع الافتراضي)",
                    level="warn",
                    fix="استنسخ Concat واستخرج AppImage"),
        _file_check(p["ensure_env"], "حارس البيئة ensure-env.sh",
                    level="warn",
                    fix="استنسخ سكربت ensure-env.sh أو تجاهل الفحص "
                        "إن لم تستخدمه"),
        _file_check(p["youtube_venv"], "بيئة YouTube ‏(.venv-youtube)",
                    level="warn",
                    fix="شغّل setup.sh لإنشائها (أو تجاهلها إن لم تنشر "
                        "على يوتيوب عبر API)"),
        _queue_check(cfg),
        _jobs_registry_check(cfg),
        _stored_balance_check(cfg),
        _official_api_keys_check(),
        _config_keys_check(cfg),
        _hardware_gate_check(),
        _protect_check(cfg),
    ]
    return checks


# مساعد Gemini الآمن (مفتاح بديل عبر الـconnector).
GEMINI_HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.gemini/bin/gemini.py")


def _gemini_live_check(timeout=30):
    """فحص حي خفيف لـ Gemini: list-models عبر المساعد الآمن.

    تحذير فقط عند الفشل (Gemini ساق بديلة لا أساسية)؛ ومهلة
    30ث حتى لا يعلّق doctor.
    """
    name = "Gemini (مساعد آمن — ساق بديلة)"
    if not os.path.isfile(GEMINI_HELPER):
        return {"name": name, "ok": False, "level": "warn",
                "detail": "غير موجود: %s" % GEMINI_HELPER,
                "fix": "أعد ربط Gemini عبر الـconnector"}
    try:
        proc = subprocess.run(
            [sys.executable, GEMINI_HELPER, "list-models"],
            capture_output=True, text=True, errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return {"name": name, "ok": False, "level": "warn",
                "detail": "تعذر الاتصال (مهلة %dث)" % timeout,
                "fix": "تحقق من الشبكة وأعد المحاولة"}
    if proc.returncode == 0 and "models" in (proc.stdout or ""):
        return {"name": name, "ok": True, "level": "warn",
                "detail": "يعمل (list-models ناجح)", "fix": ""}
    return {"name": name, "ok": False, "level": "warn",
            "detail": "فشل list-models: %s"
                      % ((proc.stderr or proc.stdout or "")
                         .strip()[:200] or "بلا تفاصيل"),
            "fix": "تحقق من ربط Gemini وأعد المحاولة"}


def run_llm_checks(cfg=None):
    """فحوصات سلسلة LLM فقط (لـ `doctor --llm`): بوابة
    OmniRoute (CLI + خادم) ومساعد Gemini (ملف + حي) وGroq
    (ركن ثانٍ — مفتاح/اتصال) وOllama المحلي (ساق أخيرة —
    تحذير فقط).
    قسم منفصل بعدّاده الخاص — لا تغيّر عدد فحوصات doctor
    الأساسية (35 بعد بوابة العتاد، جولة أنماط Mimvox)."""
    return [
        _check("omniroute", "OmniRoute CLI (بوابة الذكاء)",
               level="warn"),
        _omniroute_server_check(),
        _file_check(GEMINI_HELPER,
                    "مساعد Gemini الآمن (ملف)", level="warn",
                    fix="أعد ربط Gemini عبر الـconnector"),
        _gemini_live_check(),
        _groq_check(),
        _ollama_check(cfg),
    ]


def _groq_check():
    """فحص خفيف لركن Groq الثاني (جولة v0.1.40 — يحل محل
    g4fpol): المفتاح في بيئة العملية فقط؛ غيابه تحذير لا
    خطأ (الركن يُتخطى عند فشل المصادقة بلا كسر للسلسلة).
    بلا شبكة وبلا قراءة أي قيمة سرية — الوجود فقط."""
    name = "Groq الرسمي المجاني (ركن ثانٍ — gpt-oss-120b)"
    if os.environ.get("GROQ_API_KEY", "").strip():
        return {"name": name, "ok": True, "level": "warn",
                "detail": "المفتاح مضبوط في البيئة", "fix": ""}
    return {"name": name, "ok": False, "level": "warn",
            "detail": "المفتاح GROQ_API_KEY غير مضبوط في البيئة — "
                      "الركن يُتخطى حتى إضافة اتصال المزود في "
                      "OmniRoute بالمفتاح",
            "fix": "أضف اتصال Groq في OmniRoute بمفتاح مجاني "
                   "(راجع free-keys/omniroute-combos.json)"}


def _ollama_check(cfg=None, timeout=5):
    """فحص خفيف لتوفر Ollama المحلي (ساق أخيرة في السلسلة).

    تحذير فقط عند الغياب (Ollama احتياطي دون اتصال لا أساسي)؛
    ومهلة 5ث حتى لا يعلّق doctor. بلا توليد وبلا إنفاق.
    """
    name = "Ollama المحلي (ساق أخيرة)"
    try:
        from lib import omniroute_client as _orc
        cfg_o = ((cfg or {}).get("omniroute") or {}
                 if isinstance(cfg, dict) else {})
        st = _orc.ollama_status(
            cfg_o.get("ollama_base_url"), cfg_o.get("ollama_model"),
            timeout=timeout)
    except Exception as e:
        return {"name": name, "ok": False, "level": "warn",
                "detail": "تعذر الفحص: %s" % e,
                "fix": "ollama serve"}
    if st.get("available"):
        return {"name": name, "ok": True, "level": "warn",
                "detail": "متاح — الموديل %s" % st.get("model"),
                "fix": ""}
    return {"name": name, "ok": False, "level": "warn",
            "detail": st.get("detail")
                      or "غير متاح — ثبّت Ollama وشغّل ollama serve "
                         "ثم ollama pull qwen2.5:7b",
            "fix": "ollama serve"}


def ensure_config(studio_dir=None):
    """أنشئ config.yaml من المثال إن غاب. يرجع True إن أُنشئ."""
    studio_dir = studio_dir or STUDIO_DIR
    src = os.path.join(studio_dir, "config.example.yaml")
    dst = os.path.join(studio_dir, "config.yaml")
    if os.path.isfile(dst) or not os.path.isfile(src):
        return False
    import shutil as _shutil
    _shutil.copyfile(src, dst)
    return True


def format_report(checks, host_checks=None):
    """نص التقرير + (عدد الأخطاء، عدد التحذيرات).

    سطر النتيجة يحمل عدّادًا إجماليًا حقيقيًا: عدد الناجحة /
    عدد المقيَّمة (ن8 — 2026-12-01). فحوص المضيف (شبكة،
    مساحة قرص، melt، piper) قائمة منفصلة لا تدخل `checks`
    في المسار البشري — فتُلحق هنا صراحةً: إن مُرّرت
    `host_checks` تُستخدم كما هي، وإن غابت وكان `checks` هو
    تقرير doctor الرئيسي (فيه فحص الترخيص) تُقيَّم عبر
    `run_host_checks()` لتكون «40/40» حقيقية لا ادعاءً (35
    أساسية + ترخيص + 4 مضيف، بعد بوابة العتاد)؛ أما
    قسما --accounts و--llm (بلا فحص ترخيص) فيبقيان بعدّادهما
    الخاص بلا فحوص مضيف. منطق PASS/FAIL لا يتغيّر: فحوص
    المضيف تحذيرية فقط، فلا ترفع عدد الأخطاء ولا رمز الخروج.
    """
    all_checks = list(checks or [])
    if host_checks is not None:
        all_checks += list(host_checks)
    elif any("الترخيص" in (c.get("name") or "")
             for c in all_checks):
        all_checks += run_host_checks()
    lines = []
    errors = warnings = 0
    passed = 0
    for c in all_checks:
        if c["ok"]:
            passed += 1
            lines.append("[PASS] %s — %s" % (c["name"], c["detail"]))
        elif c["level"] == "error":
            errors += 1
            line = "[FAIL] %s — %s" % (c["name"], c["detail"])
            if c.get("fix"):
                line += "  ← %s" % c["fix"]
            lines.append(line)
        else:
            warnings += 1
            line = "[WARN] %s — %s" % (c["name"], c["detail"])
            if c.get("fix"):
                line += "  ← %s" % c["fix"]
            lines.append(line)
    total = len(all_checks)
    if errors:
        lines.append("النتيجة: %d/%d فحصًا سليمًا — %d خطأ أساسي، "
                     "%d تحذير — أصلح الأخطاء قبل تشغيل التجربة"
                     % (passed, total, errors, warnings))
    elif warnings:
        lines.append("النتيجة: %d/%d فحصًا سليمًا — كل الفحوصات "
                     "الأساسية سليمة، %d تحذير (اختياري) — التجربة "
                     "جاهزة" % (passed, total, warnings))
    else:
        lines.append("النتيجة: %d/%d فحصًا سليمًا — النظام جاهز"
                     % (passed, total))
    return "\n".join(lines), errors, warnings

# ------------------------------------------------------------------
# مخرجات JSON + فحوص مضيف + وضع --fix (جولة v0.1.63، عقدا ع2 وع20)
#
# - `--json` يرجع `{"ok", "problems", "warnings", "checks":
#   [{"id", "status", "message", "fix"}]}`؛ وخروج 7 عند أي FAIL
#   (فحص بمستوى error فاشل)؛ وكل فحص FAIL يحمل `fix` غير فارغ
#   (يُملأ بإصلاح افتراضي إن غاب من الفحص نفسه).
# - `--fix` يصلح ما يمكن (config.yaml من المثال + إنشاء
#   مجلدي الفيديو والتشغيل) ثم يعيد الفحص.
# - فحوص المضيف (شبكة، مساحة قرص، أدوات خارجية melt/piper)
#   بنفس صيغة سطور الفحوصات الأساسية — قسم مستقل لا يغيّر
#   عدد الفحوصات الأساسية (29 في run_checks + فحص الترخيص
#   = 30 في `studio.py doctor`).
# ------------------------------------------------------------------

# رمز خروج doctor عند أي FAIL (ع20 — وهو رمز ع1 رقم 7).
DOCTOR_FAIL_EXIT = 7

# إصلاح افتراضي يُملأ به أي فحص FAIL بلا `fix` في مصدره.
_DEFAULT_FIX = "أصلح السبب ثم أعد `python3 studio.py doctor`"

# عنوان فحص الشبكة (طلب خفيف بمهلة قصيرة — تحذير فقط).
_HOST_NETWORK_URL = "https://pypi.org"

# مجلدات قابلة للإصلاح عبر --fix: الاسم ← مفتاح cfg.paths.
_FIXABLE_DIRS = {
    "مجلد الفيديو (قابل للكتابة)": "videos_dir",
    "مجلد التشغيل (قابل للكتابة)": "runs_dir",
}


def _check_id(name, index, used):
    """معرّف ثابت للفحص من اسمه (slug): حروف/أرقام فقط،
    والباقي `-`؛ وإن فرغ الاسم أو تكرر المعرّف يُستخدم
    `check-NN` مع لاحقة تمييز."""
    slug = "".join(ch if ch.isalnum() else "-"
                   for ch in (name or "").lower())
    slug = "-".join(part for part in slug.split("-") if part)
    if not slug:
        slug = "check-%02d" % (index + 1)
    base, n = slug, 2
    while slug in used:
        slug = "%s-%d" % (base, n)
        n += 1
    used.add(slug)
    return slug


def _status_of(check):
    """حالة JSON للفحص: pass إن ناجح، وfail إن فاشل بمستوى
    error، وwarn إن فاشل بمستوى warn (أو أي مستوى آخر)."""
    if check.get("ok"):
        return "pass"
    if check.get("level") == "error":
        return "fail"
    return "warn"


def to_json_report(checks):
    """حوّل قائمة فحوصات (صيغة run_checks) إلى تقرير JSON
    بالشكل المتفق عليه: `{"ok", "problems", "warnings",
    "checks": [{"id", "status", "message", "fix"}]}`.

    `ok` صحيحة إن لم يكن أي FAIL (تحذيرات فقط لا تُسقطها)؛
    و`problems` عدد FAIL و`warnings` عدد التحذيرات.
    دالة نقية — لا تقرأ القرص ولا الشبكة.
    """
    entries = []
    problems = warnings = 0
    used = set()
    for i, check in enumerate(checks or []):
        status = _status_of(check)
        if status == "fail":
            problems += 1
        elif status == "warn":
            warnings += 1
        fix = (check.get("fix") or "").strip()
        if status != "pass" and not fix:
            fix = _DEFAULT_FIX
        entries.append({
            "id": _check_id(check.get("name", ""), i, used),
            "status": status,
            "message": "%s — %s" % (check.get("name", ""),
                                    check.get("detail", "")),
            "fix": fix,
        })
    return {"ok": problems == 0,
            "problems": problems,
            "warnings": warnings,
            "checks": entries}


def json_exit_code(checks):
    """رمز خروج doctor لقائمة فحوصات: 0 إن لم يكن أي FAIL،
    و7 (DOCTOR_FAIL_EXIT) عند أي FAIL."""
    return 0 if to_json_report(checks)["ok"] else DOCTOR_FAIL_EXIT


def _network_check(urlopen=None, timeout=5):
    """فحص الشبكة: طلب خفيف إلى pypi.org بمهلة قصيرة.

    تحذير فقط عند الفشل (الشبكة ليست أساسية للتجربة
    المحلية). `urlopen` للحقن في الاختبارات.
    """
    name = "الشبكة (اتصال إنترنت)"
    opener = urlopen or urllib.request.urlopen
    try:
        with opener(_HOST_NETWORK_URL, timeout=timeout) as resp:
            ok = 200 <= resp.status < 500
    except Exception:
        ok = False
    return {"name": name, "ok": ok, "level": "warn",
            "detail": "يعمل" if ok else "غير متاح (مهلة %dث)" % timeout,
            "fix": "" if ok else "تحقق من اتصال الشبكة ثم أعد "
                                 "`python3 studio.py doctor`"}


# ------------------------------------------------------------------
# بوابة العتاد/الموارد (جولة أنماط Mimvox، النمطان #10 و#9، W5):
# فحص مهذب مغلق-عند-الفشل (fail-closed) لموارد الجهاز قبل أي
# بناء ثقيل — يسمّي الحد الأدنى والقيمة الفعلية بالعربية،
# وغياب GPU حقيقة لا خطأ بحد ذاته (الاستوديو يعمل على CPU).
# دالة نقية قابلة للحقن في الاختبارات (meminfo_path/disk_path).
# ------------------------------------------------------------------

# حدود الاستوديو نفسه: يعمل على CPU بلا GPU، برام 4GB و1GB
# مساحة حرة — فالفحص الموصول في run_checks تحذير لا خطأ.
STUDIO_MINIMUMS = {"min_ram_gb": 4.0, "min_disk_gb": 1.0,
                   "needs_gpu": False}

HARDWARE_GATE_NAME = "موارد الجهاز (رام/قرص)"


def _read_total_ram_gb(meminfo_path=None):
    """إجمالي الرام بالغيغابايت من /proc/meminfo (MemTotal
    بالكيلوبايت)؛ None إن تعذّرت القراءة أو غاب السطر."""
    path = meminfo_path or "/proc/meminfo"
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    return float(line.split()[1]) / (1024 ** 2)
    except (OSError, ValueError, IndexError):
        return None
    return None


def _gpu_present():
    """وجود GPU بأفضل جهد: nvidia-smi إن وُجد (ويُقبل خرجه
    غير الفارغ فقط)، وإلا /proc/driver/nvidia؛ وغيابهما معًا
    يعني «لا GPU» — حقيقة لا خطأ."""
    if shutil.which("nvidia-smi"):
        try:
            proc = subprocess.run(
                ["nvidia-smi", "--query-gpu=name",
                 "--format=csv,noheader"],
                capture_output=True, text=True, errors="replace", timeout=5)
            if proc.returncode == 0 and (proc.stdout or "").strip():
                return True
        except (OSError, subprocess.TimeoutExpired):
            pass
    return os.path.exists("/proc/driver/nvidia")


def hardware_gate(requirements, meminfo_path=None, disk_path=None):
    """بوابة موارد نقية: `requirements` قاموس فيه
    `min_ram_gb` و`min_disk_gb` و`needs_gpu` (bool).

    ترجع `{"ok", "verdict", "detail", "missing", "ram_gb",
    "disk_gb", "gpu"}`؛ و`missing` أسماء ثابتة من
    ("ram"، "disk"، "gpu"). مغلقة-عند-الفشل: أي قيمة لا
    يمكن قياسها تُعامل كمفقودة حتى يُتحقق منها — والرسالة
    عربية مهذبة تسمّي الحد الأدنى والمتاح («يحتاج X GB رام
    على الأقل — المتاح Y GB»). غياب GPU لا يُسقط البوابة
    إلا إن طُلبت GPU صراحةً (`needs_gpu=True`).
    """
    req = dict(requirements or {})
    min_ram = float(req.get("min_ram_gb", 4.0))
    min_disk = float(req.get("min_disk_gb", 1.0))
    needs_gpu = bool(req.get("needs_gpu", False))
    ram_gb = _read_total_ram_gb(meminfo_path)
    try:
        disk_gb = (shutil.disk_usage(
            os.path.expanduser(str(disk_path or STUDIO_DIR))).free
            / (1024 ** 3))
    except OSError:
        disk_gb = None
    gpu = _gpu_present()
    missing = []
    lines = []
    if ram_gb is None:
        missing.append("ram")
        lines.append("تعذّر قراءة ذاكرة الجهاز — تُعامل كغير "
                     "كافية حتى يُتحقق منها")
    elif ram_gb < min_ram:
        missing.append("ram")
        lines.append("يحتاج %.1f GB رام على الأقل — المتاح %.1f GB"
                     % (min_ram, ram_gb))
    if disk_gb is None:
        missing.append("disk")
        lines.append("تعذّر قراءة مساحة القرص الحرة — تُعامل "
                     "كغير كافية حتى يُتحقق منها")
    elif disk_gb < min_disk:
        missing.append("disk")
        lines.append("يحتاج %.1f GB مساحة حرة على الأقل — "
                     "المتاح %.1f GB" % (min_disk, disk_gb))
    if needs_gpu and not gpu:
        missing.append("gpu")
        lines.append("يحتاج بطاقة رسوميات (GPU) — لم يُعثر "
                     "على أي بطاقة")
    ok = not missing
    if ok:
        gpu_note = ("مع بطاقة رسوميات" if gpu
                    else "بلا بطاقة رسوميات (لا حاجة لها)")
        detail = ("موارد الجهاز كافية: رام %.1f GB، مساحة حرة "
                  "%.1f GB، %s" % (ram_gb, disk_gb, gpu_note))
        verdict = "pass"
    else:
        detail = "موارد الجهاز غير كافية: " + "؛ ".join(lines)
        verdict = "fail"
    return {"ok": ok, "verdict": verdict, "detail": detail,
            "missing": missing, "ram_gb": ram_gb,
            "disk_gb": disk_gb, "gpu": gpu}


def _hardware_gate_check(requirements=None, meminfo_path=None,
                         disk_path=None):
    """فحص doctor لبوابة العتاد: تحذير دائمًا لا خطأ — فضعف
    الجهاز لا يمنع `doctor` الأخضر في CI، لكنه يظهر بصدق
    على الآلات الضعيفة. `meminfo_path`/`disk_path` للحقن
    في الاختبارات."""
    gate = hardware_gate(requirements or STUDIO_MINIMUMS,
                         meminfo_path=meminfo_path,
                         disk_path=disk_path)
    return {"name": HARDWARE_GATE_NAME, "ok": gate["ok"],
            "level": "warn", "detail": gate["detail"],
            "fix": ("" if gate["ok"]
                    else "أغلق البرامج الثقيلة أو حرّر مساحة "
                         "على القرص ثم أعد `python3 studio.py "
                         "doctor`")}


def _disk_space_check(path=None, min_free_gb=1.0):
    """فحص مساحة القرص: مساحة حرة ≥ `min_free_gb` في `path`
    (الافتراضي مجلد الاستوديو). تحذير فقط عند الضيق."""
    path = os.path.expanduser(str(path or STUDIO_DIR))
    try:
        usage = shutil.disk_usage(path)
    except OSError as e:
        return {"name": "مساحة القرص", "ok": False, "level": "warn",
                "detail": "تعذر قراءة مساحة القرص في %s (%s)"
                          % (path, e),
                "fix": "تأكد من وجود المسار %s ثم أعد الفحص" % path}
    free_gb = usage.free / (1024 ** 3)
    ok = free_gb >= min_free_gb
    return {"name": "مساحة القرص", "ok": ok, "level": "warn",
            "detail": "مساحة حرة %.1f غيغابايت في %s"
                      % (free_gb, path),
            "fix": "" if ok else "حرّر مساحة على القرص (احذف مخرجات "
                                 "قديمة من runs/ أو videos/)"}


def run_host_checks(cfg=None, disk_path=None, min_free_gb=1.0,
                    urlopen=None, network_timeout=5):
    """فحوص المضيف فقط (قسم مستقل بصيغة السطور نفسها):
    شبكة، مساحة قرص، وأدوات خارجية melt/piper.

    `disk_path` و`urlopen` و`network_timeout` للحقن في
    الاختبارات (بلا شبكة حقيقية وبلا قرص حقيقي).
    """
    cfg = cfg or {}
    disk = disk_path
    if disk is None:
        disk = (cfg.get("paths") or {}).get("videos_dir")
    return [
        _network_check(urlopen=urlopen, timeout=network_timeout),
        _disk_space_check(path=disk, min_free_gb=min_free_gb),
        _check("melt", "أداة المضيف melt/MLT", level="warn"),
        _check("piper", "أداة المضيف Piper", level="warn"),
    ]


def run_all_checks(cfg=None, **host_kwargs):
    """كل الفحوصات: الأساسية (35) + المضيف. عدد الأساسية
    لا يتغيّر — فحوص المضيف قسم إضافي بعدها."""
    return run_checks(cfg) + run_host_checks(cfg, **host_kwargs)


def run_json_report(cfg=None, include_host=True, **host_kwargs):
    """شغّل الفحوصات وارجع (تقرير JSON، رمز الخروج).

    رمز الخروج 0 إن لم يكن أي FAIL، و7 عند أي FAIL.
    `include_host=False` يرجع الأساسية فقط.
    """
    checks = (run_all_checks(cfg, **host_kwargs) if include_host
              else run_checks(cfg))
    report = to_json_report(checks)
    return report, 0 if report["ok"] else DOCTOR_FAIL_EXIT


def apply_fixes(checks, cfg=None, studio_dir=None, recheck=None):
    """صلّح ما يمكن من الفحوصات الفاشلة ثم أعد الفحص.

    القابل للإصلاح هنا: إنشاء config.yaml من المثال
    (`ensure_config`)، وإنشاء مجلدي الفيديو والتشغيل.
    الباقي يُترك في `unfixed` مع سببه في الفحص نفسه.
    يرجع `{"fixed": [أسماء], "unfixed": [أسماء],
    "checks": [الفحوصات بعد إعادة الفحص]}`.
    `recheck` للحقن في الاختبارات (الافتراضي `run_checks`).
    """
    cfg = cfg or {}
    fixed = []
    unfixed = []
    for check in checks or []:
        if check.get("ok"):
            continue
        name = check.get("name", "")
        done = False
        if "config.yaml" in name:
            done = ensure_config(studio_dir)
        elif name in _FIXABLE_DIRS:
            key = _FIXABLE_DIRS[name]
            path = (cfg.get("paths") or {}).get(key)
            if not path:
                path = DEFAULT_PATHS.get(
                    "videos_dir" if key == "videos_dir" else "runs_dir")
            try:
                os.makedirs(os.path.expanduser(str(path)),
                            exist_ok=True)
                done = True
            except OSError:
                done = False
        (fixed if done else unfixed).append(name)
    runner = recheck or (lambda: run_checks(cfg))
    return {"fixed": fixed, "unfixed": unfixed,
            "checks": runner()}
