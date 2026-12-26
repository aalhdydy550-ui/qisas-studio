#!/bin/bash
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
# ensure-env.sh — حارس بيئة studio بعد إعادة تشغيل الـVM (إصلاح دائم 2026-11-21)
#
# المشكلة: بعد كل ريستارت تُمسح حزم apt في /usr (أدوات الحماية الست + قاعدة
# ClamAV) وروابط /usr/local/bin وملف خدمة systemd في /etc، بينما ينجو الـhome.
# وكان الإصلاح يدويًا (تشغيل سكربتين) أو معتمدًا على دخول تفاعلي فقط، فبقيت
# أدوات الحماية غائبة حتى بعد استعادة studio.
#
# هذا الحارس يتحقق بصمت (أقل من ثانية إن كان كل شيء سليمًا) ويصلح تلقائيًا:
#  - ملف الخدمة الغائب: يُعاد نسخه + daemon-reload + enable فورًا (سريع).
#  - خادم OmniRoute المتوقف: يُشغَّل على loopback فورًا (سريع، بلا انتظار).
#  - روابط /usr/local/bin الغائبة أو الخاطئة: تُعاد متزامنًا بـ`ln -sf`
#    فورًا (بلا خلفية وبلا apt)، وتُسجَّل إعادة الإنشاء في السجل
#    (كانت تُفحص بـ`command -v` فقط، فيراها الحارس «موجودة» ما دام
#    ثنائي الـhome على PATH رغم غياب الرابط — عيب وُجد 2026-11-22).
#  - أي إصلاح بطيء (استعادة lynis، تحديث قاعدة ClamAV، أو ما تبقى من setup-env.sh): يُطلق
#    في الخلفية منفصلًا بلا حظر للمتصل، مع قفل flock واحد يمنع إصلاحين
#    متزامنين، وانتظار قفل apt إن كان مشغولًا.
#  - مشغّل Mesa Vulkan (lavapipe) الغائب: يُستخرج الـ.deb إلى
#    ~/opt/mesa في الخلفية (بعد انتظار قفل apt حتى 20 دقيقة) —
#    بلا تثبيت نظامي، فينجو من مسح الريستارت التالي؛ وبدونه
#    يفشل تجميع Concat/MLT برسالة STUDIO-CONCAT-001.
# آمن عند الاستدعاء المتكرر (idempotent)، ولا يفشل المتصل أبدًا.
#
# الربط: ~/.bashrc و~/.profile (عند الدخول) + studio.py (عند كل تشغيل،
# بوضع --apt-only من _ensure_protection_tools) — فلا خطوة يدوية بعد أي ريستارت.
# الاستخدام:
#   bash ~/workspace/ensure-env.sh            # فحص كامل + إصلاح
#   bash ~/workspace/ensure-env.sh --apt-only # أدوات الحماية + قاعدة ClamAV فقط
#   bash ~/workspace/ensure-env.sh --dry-run  # قراءة فقط: ما الغائب وما الذي كان سيُصلح
#   bash ~/workspace/ensure-env.sh --fast     # فوري فقط: خدمة+روابط+مسارات ClamAV (بلا خادم/خلفية)
#
# (2026-12-15 — حل دائم لمسح البيئة): المسح نفسه لا يمكن منعه على
# هذه المنصة (ريستارت VM يمسح /usr/local و/etc وحزم apt بالتصميم،
# والـhome وحده ينجو) — فالحل الدائم استعادة ذاتية فورية عند أول
# طلب: الروابط ومسارات ClamAV والخدمة تُعاد أولًا في أقل من ثانية
# (كانت بعد انتظار صحة الخادم حتى 30ث، فمهلة خطاف الشل 20ث تقتل
# الحارس قبل إعادة الروابط أصلًا)، والخادم يُقلع فورًا إن لم يكن
# شيء يستمع (بلا انتظار 30ث عبثي)، ووضع --fast لاستدعاء studio.py
# عند كل أمر، ومجلدات أدوات الـhome على PATH داخل studio.py فلا
# يعتمد على روابط /usr/local أصلًا. الكرون كل 30 دقيقة شبكة أمان
# أخيرة فقط، لا خط الاستعادة الأول.
#
# (2026-12-19 — HOME مؤقت لا يكتب روابط النظام): محاكاة CI/اختبار
# بـHOME نظيف تحت /tmp كانت تعيد كتابة روابط /usr/local/bin
# ومسارات ClamAV لتشير إلى الـhome المؤقت (أُثبت حيًا: الروابط
# صارت /tmp/clean-home-push/...) فتكسر البيئة الحقيقية. عند HOME
# مؤقت الحارس فحص فقط بالنسبة للنظام: لا روابط ولا ملف خدمة ولا
# إصلاح خلفي (setup-env.sh نفسه يكتب روابط). التعريف بالمسار
# (/tmp و/var/tmp و$TMPDIR، بعد حل الروابط الرمزية) لا بـpasswd:
# التشغيل الحقيقي هنا root مع HOME=/home/hatch، فمقارنة passwd
# كانت ستكسر الإصلاح الحقيقي نفسه.
#
# --- الحل الدائم (جولة env-permanence-round، 2026-11-29) ---
# كل ما يحتاجه الاستوديو يعيش الآن في الـhome (الذي ينجو من الريستارت):
# إغلاق melt الكامل في ~/opt/mlt، وحدة piper في venv منزلي
# ~/workspace/tts-venv، محرك ClamAV وقاعدته في ~/opt/clamav، وأدوات
# الحماية الست في ~/opt/* و~/workspace/protection — فلا إعادة تثبيت
# apt بعد أي ريستارت. ما يُمسح ما زال يُمسح بالتصميم (حزم apt في /usr
# وملف الخدمة في /etc وروابط /usr/local/bin)، لكن استعادته رخيصة:
# ملف الخدمة والروابط والخادم تُعاد متزامنًا في هذا الحارس، وشبكة
# أمان apt (انتظار القفل حتى 20 دقيقة في الإصلاح الخلفي) ما زالت
# موجودة للحالات الطارئة فقط — مثل غياب أداة منزلية يستدعي بديل apt.
# وما لا يعمل أصلًا في الـVM: fail2ban وufw ثنائيا home للفحص فقط —
# netfilter ممنوع فيهما، فيبقى الفحص أخضر دون ادعاء وظيفة.
# انظر التفصيل في ~/workspace/ensure-env-README.md.
#
# (2026-11-29 — حل مشكلة بقاء الأدوات ممسوحة بعد الريستارت): الإصلاح
# الخلفي كان ينتظر قفل apt دقيقتين فقط ثم يُؤجَّل، بينما إعادة تشغيل
# النظام تحتجزه ~20 دقيقة — فكان أول إصلاح بعد كل ريستارت يُؤجَّل حتمًا
# وتبقى الأدوات غائبة حتى الاستدعاء التالي (كرون بعد 30 دقيقة أو أكثر).
# صارت المهلة 20 دقيقة (240 × 5ث) فينتظر الإصلاح تحرر القفل ويكمل
# في الاستدعاء نفسه، وعتبة تقادم قفل الإصلاح 45 دقيقة بدل 30 حتى لا
# يُحذف قفل إصلاح ما زال يعمل. ما زال المسح نفسه حتميًا بالتصميم
# (حزم apt لا تعيش في الـhome)، لكن الاستعادة صارت في استدعاء واحد.
#
# (2026-12-12 — الحل الدائم فعلًا لـMesa Vulkan): بأمر المستخدم
# «حل دائم لمشكلة المسح» صار lavapipe منزليًا: الـ.deb يُستخرج
# إلى ~/opt/mesa وICD منزلي بمسار مطلق، ونقاط الاستدعاء
# (Concat/melt عبر lib/home_vulkan.py) تضبط VK_ICD_FILENAMES
# عليه دائمًا — فلا انتظار apt بعد أي ريستارت. الفحص منزلي
# أولًا وحزمة النظام بديل مقبول، والإصلاح الخلفي يستخرج للـhome
# وتثبيت apt بديل أخير فقط إن فشل الاستخراج. الفقرة التالية
# تاريخية (حل 2026-12-07 الذي استبدله هذا).
# (حزمة mesa-vulkan-drivers) يُمسح مع كل ريستارت لأنه حزمة apt في
# /usr، وبدونه يفشل أي تجميع Concat/MLT برسالة STUDIO-CONCAT-001
# («no GPU or software renderer is available») — أُثبت حيًا في
# تقييم المستخدم الجديد 2026-12-07 (تشغيل anza فشل قبله واكتمل
# 55.9ث بعده). وهو استثناء وحيد من قاعدة «بلا إعادة تثبيت apt»:
# المشغّل نظامي (ملف ICD في /usr/share/vulkan/icd.d) ولا يعيش
# في الـhome؛ فالحارس يفحصه (الحزمة مثبّتة + ملف ICD موجود)
# ويعيد تثبيته في الخلفية عبر apt بعد انتظار قفل apt — ولا يمسه
# setup-env.sh إطلاقًا (اختبار T2: إغلاق melt مكتفٍ بذاته).
#
# إصلاحات 2026-11-22 (حل مشكلة التثبيت بعد إعادة التشغيل):
#  1) حلقة انتظار قفل apt كانت عمياء: `flock -n` على /var/lib/dpkg/lock
#     ينجح حتى مع قفل fcntl حصري ممسوك (وهو ما يستخدمه apt فعليًا) — أُثبت
#     حيًا. صارت تنتظر بمسبار fcntl حقيقي (python3)، وإن بقي القفل مشغولًا
#     بعد دقيقتين يُؤجَّل الإصلاح (يُسجَّل ويُعاد عند الاستدعاء التالي) بدل
#     تشغيل apt في وجه قفل فيفشل.
#  2) فحص روابط /usr/local/bin صراحةً (هدف كل رابط مقابل ثنائي الـhome).
#  3) فحص fc-list (fontconfig) ومكتبتي بايثون النظاميتين yaml/PIL — بلا
#     تغطية إصلاح قبل ذلك.
#  4) سجل الإصلاح الخلفي انتقل من /tmp (يُمسح مع الريستارت فتضيع كل
#     أدلة التشخيص) إلى ~/workspace/ensure-env-bg.log مع تدوير (آخر 500 سطر).
set -u

HOME_DIR="${HOME:-}"
WORKSPACE="$HOME_DIR/workspace"
UNIT_SRC="$WORKSPACE/studio-env-restore.service"
UNIT_DST="/etc/systemd/system/studio-env-restore.service"
SETUP_ENV="$WORKSPACE/setup-env.sh"
UPDATE_DB="$WORKSPACE/update-clamav-db.sh"
PROTECT_DIR="$WORKSPACE/protection"
GITLEAKS_BIN="$PROTECT_DIR/bin/gitleaks"
RESTORE_GITLEAKS="$PROTECT_DIR/restore-gitleaks.sh"
LYNIS_BIN="$PROTECT_DIR/bin/lynis/lynis"
LYNIS_DIR="$PROTECT_DIR/bin/lynis"
RESTORE_LYNIS="$PROTECT_DIR/restore-lynis.sh"
PROTECT_SCRIPTS=(integrity.py perm-audit.py clamav-scan.sh)
BASELINE_FILE="$PROTECT_DIR/baseline.json"
LOG_FILE="$WORKSPACE/ensure-env.log"
BG_LOG="$WORKSPACE/ensure-env-bg.log"
APT_LOCKS=(/var/lib/dpkg/lock /var/lib/dpkg/lock-frontend)

DRY_RUN=0
APT_ONLY=0
FAST=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
        --apt-only) APT_ONLY=1 ;;
        --fast) FAST=1 ;;
        --help|-h)
            printf '%s\n' \
                "الاستخدام: bash ensure-env.sh [--dry-run] [--apt-only] [--fast]" \
                "  بلا وسائط   فحص كامل + إصلاح" \
                "  --dry-run   قراءة فقط: ما الغائب وما الذي كان سيُصلح" \
                "  --apt-only  أدوات الحماية + قاعدة ClamAV فقط" \
                "  --fast      فوري فقط: خدمة+روابط+مسارات ClamAV (بلا خادم/خلفية)"
            exit 0 ;;
        *)
            # وسيط مجهول (أو خطأ مطبعي مثل --dryrun) كان يُتجاهل
            # صامتًا فيتحول طلب القراءة فقط إلى إصلاح كامل — ارفض
            # قبل أي أثر جانبي (تدقيق 2026-12-17).
            printf 'ensure-env: وسيط غير معروف: %s\n' "$arg" >&2
            printf '%s\n' \
                "الاستخدام: bash ensure-env.sh [--dry-run] [--apt-only] [--fast]" >&2
            exit 2 ;;
    esac
done

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo -n"; fi

# HOME مؤقت؟ (انظر ترويسة 2026-12-19) — فارغ أو تحت /tmp أو
# /var/tmp أو $TMPDIR، بالمسار كما هو وبعد حل الروابط الرمزية
# (رابط في الـhome الحقيقي يشير إلى /tmp مؤقت أيضًا).
TEMP_HOME=0
[ -z "$HOME_DIR" ] && TEMP_HOME=1
_home_real="$(cd "$HOME_DIR" 2>/dev/null && pwd -P)" || _home_real=""
_tmpdir="${TMPDIR:-}"
_tmpdir="${_tmpdir%/}"
for _candidate in "$HOME_DIR" "$_home_real"; do
    [ -n "$_candidate" ] || continue
    case "$_candidate" in
        /tmp|/tmp/*|/var/tmp|/var/tmp/*) TEMP_HOME=1 ;;
    esac
    if [ "${#_tmpdir}" -gt 1 ]; then
        case "$_candidate" in
            "$_tmpdir"|"$_tmpdir"/*) TEMP_HOME=1 ;;
        esac
    fi
done

log() { # log <msg> — يسجل في ملف الـhome فقط عند اتخاذ إجراء فعلي
    if [ "$DRY_RUN" -eq 0 ]; then
        # fail-soft: مجلد workspace قد لا يوجد أصلًا عند HOME مؤقت،
        # فلا ضجيج stderr من سجل لا مكان له.
        printf '%s %s\n' "$(date '+%F %T')" "$*" >> "$LOG_FILE" 2>/dev/null || true
    fi
}

say() { # say <msg> — للتجربة فقط
    if [ "$DRY_RUN" -eq 1 ]; then printf '%s\n' "$*"; fi
}

# تدوير السجلات (آخر 500 سطر) إن تجاوزت 1000 سطر — حتى لا تنمو بلا حد.
for _log in "$LOG_FILE" "$BG_LOG"; do
    [ "$TEMP_HOME" -eq 1 ] && break
    if [ -f "$_log" ] && [ "$(wc -l < "$_log")" -gt 1000 ]; then
        # L9: تدوير عبر mktemp — ملف .tmp متوقع في نفس المجلد كان قابلًا
        # للاستبدال برابط رمزي قبل الكتابة.
        _tmp="$(mktemp "$(dirname "$_log")/.$(basename "$_log").XXXXXX")" \
            && tail -n 500 "$_log" > "$_tmp" && mv "$_tmp" "$_log"
    fi
done
#  5) فحوصات أدوات الحماية المنزلية (جولة حماية 2026-11-22): gitleaks
#     (ثنائي في ~/workspace/protection/bin) + سكربتات الحماية الثلاثة
#     + أساس السلامة baseline.json — تُفحص في كل استدعاء؛ غياب gitleaks
#     يُصلح خلفيًا عبر restore-gitleaks.sh، وغياب سكربت أو أساس يُسجَّل
#     تحذيرًا فقط (لا يمكن توليدهما تلقائيًا من العدم).
# ترحيل لمرة واحدة: سجل الخلفية القديم في /tmp (قبل 2026-11-22) إلى موضعه
# الجديد في الـworkspace إن وُجد ولم يكن الجديد موجودًا بعد.
if [ "$TEMP_HOME" -eq 0 ] && [ ! -f "$BG_LOG" ] && [ -f /tmp/ensure-env-bg.log ] && [ ! -L /tmp/ensure-env-bg.log ]; then
    cp /tmp/ensure-env-bg.log "$BG_LOG" 2>/dev/null || true
fi

apt_lock_held() { # apt_lock_held — هل قفل apt مشغول الآن؟ (0=مشغول، 1=حر)
    # مسبار fcntl حقيقي: apt/dpkg يقفلان بـfcntl (POSIX)، لا بـflock —
    # وflock على نفس الملف لا يرى قفل fcntl إطلاقًا (أُثبت حيًا 2026-11-22).
    local f
    for f in "${APT_LOCKS[@]}"; do
        [ -e "$f" ] || continue
        if command -v python3 >/dev/null 2>&1; then
            if python3 -c 'import fcntl, sys
try:
    fh = open(sys.argv[1], "r+")
except OSError:
    fh = open(sys.argv[1], "r")
try:
    fcntl.lockf(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit(0)
sys.exit(1)' "$f" 2>/dev/null; then
                return 0
            fi
        elif command -v fuser >/dev/null 2>&1; then
            if fuser -s "$f" 2>/dev/null; then return 0; fi
        fi
    done
    return 1
}

# H2: عنوان ربط خادم OmniRoute الفعلي من /proc/net/tcp[6] — فحص ما بعد
# الإقلاع (كما يفعل studio.py). يعيد 127.0.0.1 أو ::1 أو عنوانًا آخر أو
# فارغًا إن لم يكن الخادم يستمع.
omniroute_bind_address() {
    local f line local_addr addr port ip
    for f in /proc/net/tcp /proc/net/tcp6; do
        [ -r "$f" ] || continue
        while read -r line; do
            set -- $line
            [ "$#" -ge 4 ] || continue
            local_addr="$2"
            addr="${local_addr%:*}"; port="${local_addr##*:}"
            # Skip the /proc header line (local_address) and any non-hex
            # port before the base-16 arithmetic — it would abort the
            # expansion with "value too great for base".
            case "$port" in *[!0-9A-Fa-f]*) continue ;; esac
            [ "$((16#$port))" -eq 20128 ] 2>/dev/null || continue
            [ "$4" = "0A" ] || continue
            if [ "$f" = /proc/net/tcp ]; then
                ip="$((16#${addr:6:2})).$((16#${addr:4:2})).$((16#${addr:2:2})).$((16#${addr:0:2}))"
            elif [ "$addr" = "00000000000000000000000001000000" ]; then
                ip="::1"
            else
                ip="[$addr]"
            fi
            echo "$ip"
            return 0
        done < "$f"
    done
    echo ""
}

# قفل إقلاع ذري لخادم OmniRoute (2026-12-01): إقلاعان متزامنان
# لـ`serve --daemon` عطّلا الخادم ~دقيقتين في محاكاة المسح —
# القفل (mkdir ذري في /tmp) يضمن مُقلِعًا واحدًا؛ الآخر ينتظر
# الصحة فقط ولا يُطلق ثانيًا. القفل يُمسح مع الريستارت؛ وإن مات
# صاحبه أثناء الإقلاع يُزال بعد دقيقتين (الإقلاع يستغرق ≤ ~40ث).
# يُرجع 0 إن أمسكنا القفل (نُقلع ثم نحرره)، و1 إن أمسكه مُقلِع آخر.
omniroute_start_lock_acquire() {
    if mkdir /tmp/omniroute-start.lock.d 2>/dev/null; then return 0; fi
    if [ -n "$(find /tmp/omniroute-start.lock.d -maxdepth 0 -mmin +2 2>/dev/null)" ]; then
        rm -rf /tmp/omniroute-start.lock.d 2>/dev/null || true
        mkdir /tmp/omniroute-start.lock.d 2>/dev/null && return 0
    fi
    return 1
}
omniroute_start_lock_release() { rmdir /tmp/omniroute-start.lock.d 2>/dev/null || true; }

# انتظار صحة OmniRoute بمهلة واضحة (2026-12-16): الحلقات القديمة
# `seq 1 30` مع `curl --max-time 2` + `sleep 1` كانت تنتظر حتى
# ~90ث فعليًا (30 × (2+1)) بلا موعد نهائي — نافذة صمت ~دقيقة+
# بعد كل ريستارت. الآن موعد نهائي صريح: 60ث إجمالًا (نافذة
# الإقلاع المرصودة ~دقيقة) بمسبار كل ثانية، ويُرجع 0 عند الصحة.
# عميل الاستوديو (lib/omniroute_client.py) ينتظر بدوره حتى 75ث
# قبل أول استخدام/عند فشل اتصال عابر، فلا يضيع أول طلب في
# النافذة حتى لو رجع الحارس قبل جاهزية الخادم.
OMNIROUTE_HEALTH_WAIT_SECONDS=60
omniroute_wait_health() {
    local _deadline=$((SECONDS + OMNIROUTE_HEALTH_WAIT_SECONDS))
    while [ "$SECONDS" -lt "$_deadline" ]; do
        curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1 && return 0
        sleep 1
    done
    curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1
}

HOME_TOOLS=(ffmpeg melt yt-dlp omniroute ollama piper zstd)
PROTECT_TOOLS=(lynis clamscan rkhunter chkrootkit fail2ban-client ufw)
# مسارات أدوات الحماية المنزلية (جولة الدوام 2026-11-29): كل أداة
# بمسارها المطلق في الـhome بدل اسم apt على PATH.
# lynis شجرة في ~/workspace/protection/bin/lynis (سكربتها bin/lynis/lynis)؛
# وclamscan من بادئة T4 في ~/opt/clamav؛ والباقي أغلفة/ثنائيات في ~/opt/*.
protect_tool_path() { # protect_tool_path <tool> — المسار المطلق للأداة
    case "$1" in
        lynis) echo "$LYNIS_BIN" ;;
        clamscan) echo "$HOME_DIR/opt/clamav/usr/bin/clamscan" ;;
        rkhunter) echo "$HOME_DIR/opt/rkhunter/bin/rkhunter" ;;
        chkrootkit) echo "$HOME_DIR/opt/chkrootkit/usr/sbin/chkrootkit" ;;
        fail2ban-client) echo "$HOME_DIR/opt/fail2ban/bin/fail2ban-client" ;;
        ufw) echo "$HOME_DIR/opt/ufw/bin/ufw" ;;
    esac
}
# روابط /usr/local/bin المتوقعة: الأداة -> هدفها في الـhome.
# (ffmpeg ثنائي apt في /usr/bin فلا رابط له هنا.)
LINK_TOOLS=(melt yt-dlp omniroute ollama piper zstd clamscan)

melt_home_ok() { # نسخة home موجودة وتحمّل وحداتها بلا أخطاء dlopen (كما في setup-env.sh)
    [ -x "$HOME_DIR/opt/mlt/bin/melt" ] || return 1
    [ "$TEMP_HOME" -eq 1 ] && return 0  # لا تنفيذ ثنائي من home مؤقت
    _melt_out="$("$HOME_DIR/opt/mlt/bin/melt" -version 2>&1)" || return 1
    case "$_melt_out" in
        *'failed to dlopen'*) return 1 ;;
    esac
    return 0
}

mesa_vulkan_ok() { # lavapipe منزلي (~/opt/mesa) أولًا؛ حزمة النظام بديل
    # الحل الدائم (2026-12-12): المشغّل مستخرج من الـ.deb إلى
    # ~/opt/mesa فينجو من مسح apt مع كل ريستارت، ونقاط الاستدعاء
    # (Concat/melt عبر lib/home_vulkan.py) تضبط VK_ICD_FILENAMES
    # على الـICD المنزلي. الفحص المنزلي برجلين: ملف ICD المنزلي
    # + مكتبة libvulkan_lvp.so نفسها. إن غابا قُبلت حزمة النظام
    # (dpkg + ICD نظامي) كما قبل — فآلة لم تُستخرج بعد لا تُكسر.
    # المجلد المنزلي قابل للتجاوز عبر STUDIO_MESA_HOME للاختبار،
    # ومجلد ICD النظامي عبر VULKAN_ICD_DIR للاختبار فقط.
    local _mesa_home="${STUDIO_MESA_HOME:-$HOME_DIR/opt/mesa}"
    if [ -f "$_mesa_home/lvp_icd.json" ] \
        && [ -f "$_mesa_home/usr/lib/x86_64-linux-gnu/libvulkan_lvp.so" ]; then
        return 0
    fi
    dpkg -s mesa-vulkan-drivers >/dev/null 2>&1 || return 1
    local _icd
    for _icd in "${VULKAN_ICD_DIR:-/usr/share/vulkan/icd.d}"/lvp_icd*.json; do
        [ -e "$_icd" ] && return 0
    done
    return 1
}

mesa_home_restore() { # استخرج mesa-vulkan-drivers إلى ~/opt/mesa + ICD منزلي
    # يُستدعى من الإصلاح الخلفي فقط (بعد انتظار قفل apt): تنزيل
    # الـ.deb بلا تثبيت نظامي، استخراج بـdpkg-deb -x، وكتابة ICD
    # بمسار مكتبة مطلق منزلي (api_version من ICD الحزمة نفسه).
    # يرجع 0 إن صار الفحص المنزلي أخضر بعده.
    local _mesa_home="${STUDIO_MESA_HOME:-$HOME_DIR/opt/mesa}"
    local _tmpd _deb _src_icd
    _tmpd="$(mktemp -d)" || return 1
    if ! (cd "$_tmpd" && timeout 600 apt-get download mesa-vulkan-drivers >/dev/null 2>&1); then
        rm -rf "$_tmpd"
        return 1
    fi
    _deb="$(ls "$_tmpd"/mesa-vulkan-drivers_*.deb 2>/dev/null | head -n 1)"
    if [ -z "$_deb" ] || ! mkdir -p "$_mesa_home" \
        || ! dpkg-deb -x "$_deb" "$_mesa_home" >/dev/null 2>&1; then
        rm -rf "$_tmpd"
        return 1
    fi
    rm -rf "$_tmpd"
    _src_icd="$(ls "$_mesa_home"/usr/share/vulkan/icd.d/lvp_icd*.json 2>/dev/null | head -n 1)"
    [ -n "$_src_icd" ] || return 1
    python3 - "$_src_icd" "$_mesa_home" <<'PYEOF' || return 1
import json, os, sys
src, home = sys.argv[1], sys.argv[2]
with open(src, encoding="utf-8") as f:
    data = json.load(f)
data.setdefault("ICD", {})["library_path"] = os.path.join(
    home, "usr", "lib", "x86_64-linux-gnu", "libvulkan_lvp.so")
with open(os.path.join(home, "lvp_icd.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4)
    f.write("\n")
PYEOF
    [ -f "$_mesa_home/lvp_icd.json" ] \
        && [ -f "$_mesa_home/usr/lib/x86_64-linux-gnu/libvulkan_lvp.so" ]
}

link_target() { # link_target <tool> — الهدف المتوقع لرابط الأداة
    case "$1" in
        # melt: المنزلية (~/opt/mlt، الإغلاق الكامل — جولة
        # env-permanence-round) أولًا إن عملت؛ ونسخة apt بديل إن
        # غابت المنزلية أو فشلت. (قرار المنسّق: setup-env.sh يربط
        # المنزلي أولًا، فالحارس يجب أن يتفق معه وإلا قلب الرابط
        # ذهابًا وإيابًا عند كل إصلاح.)
        melt) if melt_home_ok; then echo "$HOME_DIR/opt/mlt/bin/melt"; elif [ -x /usr/bin/melt ]; then echo "/usr/bin/melt"; else echo "$HOME_DIR/opt/mlt/bin/melt"; fi ;;
        yt-dlp) echo "$HOME_DIR/.local/bin/yt-dlp" ;;
        omniroute) echo "$HOME_DIR/.npm-global/bin/omniroute" ;;
        ollama) echo "$HOME_DIR/opt/ollama/bin/ollama" ;;
        piper) echo "$HOME_DIR/.local/bin/piper" ;;
        zstd) echo "$HOME_DIR/.local/bin/zstd" ;;
        clamscan) echo "$HOME_DIR/opt/clamav/usr/bin/clamscan" ;;
    esac
}

missing_home=()
missing_links=()
missing_clamav_paths=()
missing_protect=()
db_missing=0
unit_missing=0
server_down=0
py_missing=0
fclist_missing=0
mesa_missing=0

if [ "$APT_ONLY" -eq 0 ]; then
    # 1) ملف الخدمة
    if [ ! -f "$UNIT_DST" ] || ! cmp -s "$UNIT_SRC" "$UNIT_DST" 2>/dev/null; then
        unit_missing=1
    fi
    # 2) روابط أدوات الـhome + وجود الأدوات نفسها
    for t in "${HOME_TOOLS[@]}"; do
        command -v "$t" >/dev/null 2>&1 || missing_home+=("$t")
    done
    for t in "${LINK_TOOLS[@]}"; do
        if [ ! -L "/usr/local/bin/$t" ] \
            || [ "$(readlink "/usr/local/bin/$t" 2>/dev/null)" != "$(link_target "$t")" ]; then
            missing_links+=("$t")
        fi
    done
    # 2أ) مسارات تشغيل ClamAV — الروابط التي يحتاجها clamscan فعليًا
    # (قاعدة البيانات + شهادات توقيع CVD)؛ وجود الثنائي المنزلي وحده
    # لا يكفي (فشل 2026-12-01: الثنائي موجود و`command -v clamscan`
    # غائب و/var/lib/clamav و/etc/clamav/certs ممسوحان بعد الريستارت).
    for _cp in "/var/lib/clamav|$HOME_DIR/opt/clamav/db" "/etc/clamav/certs|$HOME_DIR/opt/clamav/etc/clamav/certs"; do
        _dst="${_cp%%|*}"; _src="${_cp#*|}"
        if [ "$(readlink "$_dst" 2>/dev/null)" = "$_src" ]; then
            continue
        fi
        # /etc/clamav/certs فقط: مجلد حقيقي من حزمة apt فيه clamav.crt
        # نفسه الذي يحتاجه المحرك يُقبل (بعد كل ريستارت تعيد حزم apt
        # إنشاءه مجلدًا حقيقيًا لا رابطًا) — أما /var/lib/clamav فلا
        # يقبل إلا الرابط إلى قاعدة الـhome؛ مجلد حقيقي هناك يعني
        # قاعدتين منفصلتين وfreshclam يحدّث عبر الرابط إلى الـhome.
        if [ "$_dst" = "/etc/clamav/certs" ] && [ -d "$_dst" ] && [ ! -L "$_dst" ] \
            && [ -f "$_dst/clamav.crt" ]; then
            continue
        fi
        missing_clamav_paths+=("$_cp")
    done
    # 2ب) fc-list (fontconfig — حزمة apt تُمسح مع الريستارت)
    command -v fc-list >/dev/null 2>&1 || fclist_missing=1
    # 2ج) مكتبتا بايثون النظاميتان PyYAML وPillow (حزمتا apt)
    python3 -c "import yaml, PIL" 2>/dev/null || py_missing=1
    # 2د) Mesa Vulkan — مشغّل lavapipe البرمجي الذي يحتاجه تجميع
    # Concat/MLT (يفشل بدونه برسالة STUDIO-CONCAT-001). منذ
    # 2026-12-12 الفحص منزلي أولًا (~/opt/mesa) وحزمة apt بديل.
    mesa_vulkan_ok || mesa_missing=1
    # 5) خادم OmniRoute — الفحص دائمًا عبر نقطة الصحة لا عبر وجود
    # الثنائي: غيابه لا يعني أن الخادم شغال، والرابط يُمسح مع الريستارت
    # والبحث في PATH يفشل في cron بمساره المختصر حتى والرابط موجود.
    curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1 \
        || server_down=1
fi

# 3) أدوات الحماية المنزلية (جولة الدوام 2026-11-29) — مسارات home
# بدل `command -v` على أسماء apt؛ الحضور (`-x`) يكفي لأن fail2ban/ufw
# للفحص فقط وchkrootkit يخرج 1 حتى عند طباعة إصداره (انظر المواصفة).
for t in "${PROTECT_TOOLS[@]}"; do
    _p="$(protect_tool_path "$t")"
    [ -x "$_p" ] || missing_protect+=("$t")
done
# lynis وحدها لها استعادة تلقائية (restore-lynis.sh) عند الحذف العرضي؛
# فتُفحص وظيفيًا لا حضورًا فقط — كبوابة gitleaks المجاورة.
# lynis لا يعمل إلا من داخل مجلده (يرفض --version بـ"can't find
# include directory" من خارجه) — فالفحص يعمل من داخل المجلد.
lynis_missing=0
if [ ! -x "$LYNIS_BIN" ] || { [ "$TEMP_HOME" -eq 0 ] && ! (cd "$LYNIS_DIR" && ./lynis --version >/dev/null 2>&1); }; then
    lynis_missing=1
fi
# 4) قاعدة بيانات ClamAV — فحص كل نمط على حدة: glob بلا مطابقات يبقى
# نصًا حرفيًا في bash، فيفشل `ls نمط1 نمط2` إن لم يطابق أحدهما (عيب
# وُجد 2026-11-21: قاعدة موجودة بصيغة .cvd فقط قُرئت «غائبة» لأن
# ‎*.cld بلا مطابقات فأفشل ls كله).
db_missing=1
for db in "$HOME_DIR/opt/clamav/db"/*.cvd "$HOME_DIR/opt/clamav/db"/*.cld; do
    [ -e "$db" ] && { db_missing=0; break; }
done
# 4ب) أدوات الحماية المنزلية (جولة حماية 2026-11-22) — فحص سريع بلا شبكة:
# الثنائي في الـhome فينجو من الريستارت أصلًا؛ الفحص هنا يكشف الحذف
# العرضي أو التلف فقط.
gitleaks_missing=0
if [ ! -x "$GITLEAKS_BIN" ] || { [ "$TEMP_HOME" -eq 0 ] && ! "$GITLEAKS_BIN" version >/dev/null 2>&1; }; then
    gitleaks_missing=1
fi
missing_protect_scripts=()
for _ps in "${PROTECT_SCRIPTS[@]}"; do
    # وجود الملف يكفي: الـ.py يُستدعى عبر python3 والـ.sh عبر bash.
    [ -f "$PROTECT_DIR/$_ps" ] || missing_protect_scripts+=("$_ps")
done
baseline_missing=0
[ -f "$BASELINE_FILE" ] || baseline_missing=1

if [ "$DRY_RUN" -eq 1 ]; then
    say "unit: $([ "$unit_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "home-tools missing: ${missing_home[*]:-none}"
    say "links missing: ${missing_links[*]:-none}"
    say "fc-list: $([ "$fclist_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "python-libs yaml/PIL: $([ "$py_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "mesa-vulkan: $([ "$mesa_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "protect-tools missing: ${missing_protect[*]:-none}"
    say "clamav-db: $([ "$db_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "clamav-paths: $([ "${#missing_clamav_paths[@]}" -eq 0 ] && echo OK || echo "MISSING: ${missing_clamav_paths[*]%%|*}")"
    say "gitleaks: $([ "$gitleaks_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "protect-scripts missing: ${missing_protect_scripts[*]:-none}"
    say "integrity-baseline: $([ "$baseline_missing" -eq 1 ] && echo MISSING || echo OK)"
    say "server: $([ "$server_down" -eq 1 ] && echo DOWN || echo OK)"
    say "temp-home: $([ "$TEMP_HOME" -eq 1 ] && echo 'YES (system link writes skipped)' || echo no)"
    [ "$TEMP_HOME" -eq 1 ] && say "WOULD: skip system link writes (temporary HOME)"
    [ "$TEMP_HOME" -eq 0 ] && [ "$unit_missing" -eq 1 ] && say "WOULD: restore unit file (sync)"
    [ "$TEMP_HOME" -eq 0 ] && { [ "${#missing_home[@]}" -gt 0 ] \
        || [ "$fclist_missing" -eq 1 ] || [ "$py_missing" -eq 1 ]; } \
        && say "WOULD: run setup-env.sh (background)"
    [ "$TEMP_HOME" -eq 0 ] && [ "$mesa_missing" -eq 1 ] && say "WOULD: restore mesa-vulkan to ~/opt/mesa (background, apt download)"
    [ "$TEMP_HOME" -eq 0 ] && [ "$lynis_missing" -eq 1 ] && say "WOULD: run restore-lynis.sh (background)"
    [ "$TEMP_HOME" -eq 0 ] && [ "$db_missing" -eq 1 ] && [ "${#missing_protect[@]}" -eq 0 ] \
        && say "WOULD: run update-clamav-db.sh (background)"
    [ "$TEMP_HOME" -eq 0 ] && [ "$gitleaks_missing" -eq 1 ] && say "WOULD: run restore-gitleaks.sh (background)"
    [ "$TEMP_HOME" -eq 0 ] && [ "$server_down" -eq 1 ] && say "WOULD: start omniroute server (sync, loopback)"
    exit 0
fi

# --- HOME مؤقت: لا كتابة روابط نظام ولا ملف خدمة (2026-12-19) ---
# الفحص أعلاه يبقى صادقًا (الروابط «غائبة/خاطئة» نسبةً إلى الـhome
# المؤقت)، لكن الإصلاح يُلغى هنا قبل أي كتابة نظامية، والإصلاح
# الخلفي مبوّب بـTEMP_HOME عند إطلاقه أدناه.
if [ "$TEMP_HOME" -eq 1 ]; then
    if [ "${#missing_links[@]}" -gt 0 ] \
        || [ "${#missing_clamav_paths[@]}" -gt 0 ] \
        || [ "$unit_missing" -eq 1 ]; then
        log "temp-home: HOME مؤقت ($HOME_DIR) — تُتخطى كتابة روابط النظام وملف الخدمة (روابط: ${missing_links[*]:-لا} | مسارات ClamAV: ${#missing_clamav_paths[@]} | خدمة غائبة: $unit_missing)"
    fi
    missing_links=()
    missing_clamav_paths=()
    unit_missing=0
fi

# --- إصلاح سريع متزامن: ملف الخدمة ---
if [ "$unit_missing" -eq 1 ] && [ -f "$UNIT_SRC" ]; then
    if $SUDO cp "$UNIT_SRC" "$UNIT_DST" 2>/dev/null; then
        $SUDO systemctl daemon-reload 2>/dev/null || true
        $SUDO systemctl enable studio-env-restore.service >/dev/null 2>&1 || true
        log "unit: أُعيد ملف الخدمة إلى /etc + enable"
    else
        log "unit: تحذير — تعذّر نسخ ملف الخدمة إلى /etc"
    fi
fi

# --- إصلاح سريع متزامن: روابط /usr/local/bin الغائبة أو الخاطئة ---
# (جولة env-permanence-round، T6): الرابط مجرد `ln -sf` فوري بلا apt
# وبلا خلفية — يُعاد هنا متزامنًا بعد إصلاح الخدمة والخادم، وتُسجَّل
# إعادة الإنشاء في السجل. غياب رابط لم يعد سببًا لإطلاق setup-env.sh.
for _lt in "${missing_links[@]}"; do
    if $SUDO ln -sf "$(link_target "$_lt")" "/usr/local/bin/$_lt" 2>/dev/null; then
        log "links: أُعيد إنشاء رابط /usr/local/bin/$_lt -> $(link_target "$_lt")"
    else
        log "links: تحذير — تعذّر إعادة إنشاء رابط /usr/local/bin/$_lt"
    fi
done

# --- إصلاح سريع متزامن: مسارات تشغيل ClamAV الغائبة أو الخاطئة ---
# (فشل 2026-12-01: بلا هذين الرابطين يفشل clamscan بلا قاعدة بيانات
# وبلا شهادات توقيع CVD رغم وجود الثنائي المنزلي وقاعدته.)
# تنظيف الرابط المتداخل الزائد حتى عندما يُقبل المجلد الحقيقي: الفحص
# يعدّ /etc/clamav/certs سليمًا إن كان مجلدًا حقيقيًا فيه clamav.crt
# فلا يدخل missing_clamav_paths، لكن الإصلاح القديم ترك فيه رابطًا
# زائدًا certs/certs (صُنع بـ`ln -sfn` على مجلد موجود) — يُحذف هنا
# (رابط فقط، لا ملفات)، ويُقبل المجلد نفسه بلا رابط.
if [ "$TEMP_HOME" -eq 0 ] && [ -d /etc/clamav/certs ] && [ ! -L /etc/clamav/certs ] \
    && [ -f /etc/clamav/certs/clamav.crt ] && [ -L /etc/clamav/certs/certs ]; then
    if $SUDO rm /etc/clamav/certs/certs 2>/dev/null; then
        log "clamav-paths: حُذف الرابط المتداخل الزائد /etc/clamav/certs/certs (المجلد الحقيقي فيه clamav.crt يُقبل بلا رابط)"
    else
        log "clamav-paths: تحذير — تعذّر حذف الرابط المتداخل الزائد /etc/clamav/certs/certs"
    fi
fi

for _cp in "${missing_clamav_paths[@]}"; do
    _dst="${_cp%%|*}"; _src="${_cp#*|}"
    $SUDO mkdir -p "$(dirname "$_dst")" 2>/dev/null || true
    # لا يُشغَّل `ln -sfn` أبدًا على وجهة موجودة كمجلد غير رابط:
    # الإصلاح القديم فعل ذلك فأنشأ رابطًا متداخلًا زائدًا
    # /etc/clamav/certs/certs بدل استبدال المجلد (فشل 2026-12-01).
    if [ -d "$_dst" ] && [ ! -L "$_dst" ]; then
        # احذف الرابط المتداخل الزائد أولًا إن وُجد (رابط فقط، لا ملفات).
        if [ -L "$_dst/certs" ]; then $SUDO rm "$_dst/certs" 2>/dev/null || true; fi
        if [ "$_dst" = "/etc/clamav/certs" ] && [ -f "$_dst/clamav.crt" ]; then
            # مجلد حزمة حقيقي فيه clamav.crt نفسه الذي يحتاجه المحرك:
            # يُقبل كما هو، بلا رابط.
            log "clamav-paths: $_dst مجلد حزمة حقيقي فيه clamav.crt — يُقبل بلا رابط"
            continue
        fi
        # مجلد حقيقي بلا clamav.crt (شهادات) أو مسار القاعدة: لا
        # يُحذف محتواه أبدًا؛ يُزال فقط إن صار فارغًا بعد تنظيف الزائد.
        if $SUDO rmdir "$_dst" 2>/dev/null; then
            : # صار فارغًا فأُزيل؛ يُنشأ الرابط أدناه
        else
            _contents="$(ls -A "$_dst" 2>/dev/null | tr '\n' ' ')"
            log "clamav-paths: تحذير — $_dst مجلد حقيقي غير فارغ فلا يُستبدل برابط؛ محتوياته: ${_contents:-لا شيء}"
            continue
        fi
    fi
    # هنا الوجهة غائبة أو رابط خاطئ أو مجلد أُزيل للتو: آمن إنشاء الرابط.
    $SUDO ln -sfn "$_src" "$_dst" 2>/dev/null || true
    if [ "$(readlink "$_dst" 2>/dev/null)" = "$_src" ]; then
        log "clamav-paths: أُعيد إنشاء رابط $_dst -> $_src"
    else
        log "clamav-paths: تحذير — تعذّر إعادة إنشاء رابط $_dst"
    fi
done

# --- إصلاح سريع متزامن: خادم OmniRoute المتوقف ---
if [ "$server_down" -eq 1 ] && [ "$FAST" -eq 0 ] && [ "$TEMP_HOME" -eq 0 ]; then
    # Race-safe (2026-12-01) + فورية (2026-12-15): الانتظار حتى 60ث بموعد نهائي (2026-12-16)
    # مبرر فقط إن كان شيء يستمع فعلًا (مُقلِع آخر يُهيِّئ والربط ظهر
    # قبل جاهزية HTTP — إطلاق ثانٍ عطّل الخادم ~دقيقتين في محاكاة
    # المسح). أما إن لم يستمع شيء فالانتظار عبثي ويؤخر الإقلاع
    # 30ث بعد كل ريستارت — فيُقلع فورًا.
    if [ -n "$(omniroute_bind_address)" ]; then
        omniroute_wait_health || true
    fi
    if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
        log "server: صار شغالًا أثناء انتظار الصحة (كان يُقلع من مُقلِع آخر)"
    elif [ -n "$(omniroute_bind_address)" ]; then
        log "server: تحذير — شيء يستمع على 20128 لكن الصحة لا ترد بعد ${OMNIROUTE_HEALTH_WAIT_SECONDS}ث؛ لا يُطلق ثانٍ"
    else
        if omniroute_start_lock_acquire; then
            # نفس أمر الإقلاع في setup-env.sh خطوة 10: loopback فقط + مفتاح إلزامي.
            # H2: المتغير الفعّال HOSTNAME (الحزمة تتجاهل OMNIROUTE_SERVER_HOST).
            # الثنائي في الـhome فينجو من الريستارت: مساره المطلق أولًا، وإلا
            # فالاسم كما يُحلّ عبر PATH (البحث في PATH يفشل في cron بمساره
            # المختصر حتى والرابط موجود، فالمسار المطلق هو الأساس).
            OMNIROUTE_BIN="$HOME_DIR/.npm-global/bin/omniroute"
            [ -x "$OMNIROUTE_BIN" ] || OMNIROUTE_BIN="omniroute"
            REQUIRE_API_KEY=true HOSTNAME=127.0.0.1 OMNIROUTE_SERVER_HOST=127.0.0.1 \
                "$OMNIROUTE_BIN" serve --no-open --daemon --port 20128 >/dev/null 2>&1 || true
            # H2: انتظر الصحة ثم أكّد الربط الفعلي — إقلاع ناجح على 0.0.0.0 كان
            # سيُسجَّل «أُعيد التشغيل» بلا أي تحذير. القفل يُحرَّر بعد
            # تأكيد الربط (لا بعد أمر الإقلاع وحده) لأن الربط قد
            # يتأخر عن رجوع أمر `serve --daemon`.
            omniroute_wait_health || true
            _bind="$(omniroute_bind_address)"
            omniroute_start_lock_release
            if [ "$_bind" = "127.0.0.1" ]; then
                log "server: أُعيد تشغيل خادم OmniRoute على 127.0.0.1:20128 (الربط مؤكد: $_bind)"
            elif [ -n "$_bind" ]; then
                log "server: تحذير — خادم OmniRoute يربط $_bind وليس loopback فقط!"
            else
                log "server: أُعيد تشغيل خادم OmniRoute (تعذّر تأكيد الربط — الخادم لا يرد؟)"
            fi
        else
            # مُقلِع آخر يُقلع الآن — انتظر صحته حتى المهلة (60ث) ولا تُطلق ثانيًا.
            omniroute_wait_health || true
            if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
                log "server: صار شغالًا (أطلقه مُقلِع آخر أثناء انتظار القفل)"
            else
                log "server: تحذير — الخادم لا يرد بعد انتظار مُقلِع آخر ${OMNIROUTE_HEALTH_WAIT_SECONDS}ث"
            fi
        fi
    fi
fi

# --- تحذيرات متزامنة: سكربت حماية أو أساس سلامة غائب (لا إصلاح تلقائي) ---
if [ "${#missing_protect_scripts[@]}" -gt 0 ]; then
    log "protect: تحذير — سكربتات حماية غائبة: ${missing_protect_scripts[*]} (لا تُولَّد تلقائيًا)"
fi
if [ "$baseline_missing" -eq 1 ]; then
    log "protect: تحذير — أساس السلامة baseline.json غائب؛ أعد بناءه بـ integrity.py update على شجرة سليمة معروفة"
fi

# --- إصلاحات بطيئة في الخلفية (مرة واحدة تحت قفل واحد) ---
NEED=()
{ [ "${#missing_home[@]}" -gt 0 ] \
    || [ "$fclist_missing" -eq 1 ] || [ "$py_missing" -eq 1 ]; } \
    && [ -f "$SETUP_ENV" ] && NEED+=("$SETUP_ENV")
[ "$lynis_missing" -eq 1 ] && [ -f "$RESTORE_LYNIS" ] && NEED+=("$RESTORE_LYNIS")
if [ "$db_missing" -eq 1 ] && [ "${#missing_protect[@]}" -eq 0 ] \
    && [ -f "$UPDATE_DB" ]; then
    NEED+=("$UPDATE_DB")
fi
[ "$gitleaks_missing" -eq 1 ] && [ -f "$RESTORE_GITLEAKS" ] && NEED+=("$RESTORE_GITLEAKS")
# Mesa Vulkan لا يُصلحه سكربت (setup-env.sh لا يثبّته عمدًا —
# اختبار T2) بل استخراج apt download إلى الـhome في الإصلاح
# الخلفي أدناه؛ فغيابه وحده يكفي لإطلاق الإصلاح الخلفي حتى مع
# NEED فارغة.
NEED_MESA=0
[ "$mesa_missing" -eq 1 ] && NEED_MESA=1

if [ "$FAST" -eq 0 ] && [ "$TEMP_HOME" -eq 0 ] && { [ "${#NEED[@]}" -gt 0 ] || [ "$NEED_MESA" -eq 1 ]; }; then
    (
        _repair_lockdir="/tmp/ensure-env.lock.d"
        if ! mkdir "$_repair_lockdir" 2>/dev/null; then
            # عتبة التقادم 45 دقيقة (لا 30): انتظار القفل حتى 20 دقيقة
            # + زمن الإصلاح قد يتجاوز 30 دقيقة إجمالًا، فلا يُحذف قفل
            # إصلاح ما زال يعمل فيُطلق إصلاح ثانٍ متزامن.
            if [ -d "$_repair_lockdir" ] && [ -n "$(find "$_repair_lockdir" -maxdepth 0 -mmin +45 2>/dev/null)" ]; then
                rmdir "$_repair_lockdir" 2>/dev/null
                mkdir "$_repair_lockdir" 2>/dev/null || exit 0
            else
                exit 0
            fi
        fi
        chmod 700 "$_repair_lockdir" 2>/dev/null || true
        trap 'rmdir "$_repair_lockdir" 2>/dev/null' EXIT
        # السجل يُكتب هنا (بعد الفوز بالقفل) حتى لا يتكرر إن استُدعي الحارس مرتين
        log "repair: إطلاق إصلاح خلفي: ${NEED[*]:-بلا سكربتات} (أدوات home غائبة: ${missing_home[*]:-لا} | روابط غائبة: ${missing_links[*]:-لا} | fc-list: $([ "$fclist_missing" -eq 1 ] && echo غائب || echo موجود) | مكتبات بايثون: $([ "$py_missing" -eq 1 ] && echo غائبة || echo موجودة) | Mesa Vulkan: $([ "$mesa_missing" -eq 1 ] && echo غائب || echo موجود) | أدوات حماية غائبة: ${missing_protect[*]:-لا} | قاعدة ClamAV: $([ "$db_missing" -eq 1 ] && echo غائبة || echo موجودة) | gitleaks: $([ "$gitleaks_missing" -eq 1 ] && echo غائب || echo موجود))"
        # انتظر قفل apt إن كان مشغولًا (حتى 20 دقيقة) — إعادة تشغيل
        # النظام تحتجزه ~20 دقيقة (os-intent replay)، فمهلة الدقيقتين
        # القديمة كانت تُؤجَّل الإصلاح دائمًا بعد الريستارت فيبقى
        # الاستوديو مكسورًا حتى الاستدعاء التالي (كرون بعد 30 دقيقة).
        # بمسبار fcntl حقيقي لا بـflock (انظر apt_lock_held). وإن بقي
        # مشغولًا بعد المهلة يُؤجَّل الإصلاح كله لهذه المرة (الاستدعاء
        # التالي يعيد المحاولة) بدل تشغيل apt في وجه قفل فيفشل.
        _waited=0
        while apt_lock_held && [ "$_waited" -lt 240 ]; do
            sleep 5
            _waited=$((_waited + 1))
        done
        if apt_lock_held; then
            log "repair: تأجيل — قفل apt ما زال مشغولًا بعد 20 دقيقة؛ سيُعاد الإصلاح عند الاستدعاء التالي"
            exit 0
        fi
        {
            echo "=== $(date '+%F %T') ensure-env background repair ==="
            # Mesa Vulkan أولًا (قبل سكربتات NEED): الحل الدائم
            # (2026-12-12) استخراج الـ.deb إلى ~/opt/mesa بلا
            # تثبيت نظامي — فينجو من مسح الريستارت التالي ولا
            # يتكرر الانتظار. apt-get update بمهلة 900ث لأن
            # التحديث استغرق ~8.5 دقائق في 7 ديسمبر 2026 فتجاوز
            # مهلة 300ث القديمة وفشل الإصلاح الخلفي قبل البدء.
            # إن فشل الاستخراج المنزلي يبقى تثبيت apt بديلًا
            # أخيرًا (600ث) كما قبل. يعاد الفحص بعد كل خطوة
            # ويُسجَّل الفشل صراحةً بدل افتراض النجاح.
            if [ "$NEED_MESA" -eq 1 ]; then
                echo "--- mesa-vulkan-drivers (apt download -> ~/opt/mesa) ---"
                if $SUDO timeout 900 apt-get update -qq \
                    && mesa_home_restore; then
                    if mesa_vulkan_ok; then
                        echo "--- mesa-vulkan: home ICD + libvulkan_lvp.so present ---"
                    else
                        echo "--- mesa-vulkan: extract exited 0 but check still fails ---"
                    fi
                elif $SUDO timeout 600 apt-get install -y mesa-vulkan-drivers; then
                    if mesa_vulkan_ok; then
                        echo "--- mesa-vulkan-drivers: installed + ICD present (fallback) ---"
                    else
                        echo "--- mesa-vulkan-drivers: install exited 0 but check still fails ---"
                    fi
                else
                    echo "--- mesa-vulkan-drivers: install FAILED ---"
                fi
            fi
            for s in "${NEED[@]}"; do
                echo "--- $s ---"
                /bin/bash "$s" >> "$BG_LOG" 2>&1
                echo "--- exit $? ---"
            done
            echo "=== $(date '+%F %T') done ==="
        } >> "$BG_LOG" 2>&1
        # تدوير سجل الخلفية بعد كل إصلاح (آخر 500 سطر) — عبر mktemp (L9).
        if [ -f "$BG_LOG" ] && [ "$(wc -l < "$BG_LOG")" -gt 1000 ]; then
            _tmp="$(mktemp "$(dirname "$BG_LOG")/.$(basename "$BG_LOG").XXXXXX")" \
                && tail -n 500 "$BG_LOG" > "$_tmp" && mv "$_tmp" "$BG_LOG"
        fi
    # تحويل stdio الخلفية عن أنابيب المستدعي (2026-12-26): بلا هذا
    # يرث الإصلاح الخلفي stdout/stderr فيعلّق تفريغ مخرجات exec
    # (output_drain_timeout في 10 تشغيلات كرون اليوم رغم EXIT=0).
    ) >>"$BG_LOG" 2>&1 </dev/null &
    disown 2>/dev/null || true
fi

exit 0
