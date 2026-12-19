#!/bin/bash
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
# سكربت استعادة بيئة studio بعد إعادة تشغيل الـVM — إصدار 3
# كل الأدوات تعيش في الـhome؛ هذا السكربت يعيد الروابط في /usr/local/bin
# وحزم apt المفقودة فقط. آمن عند تشغيله مرتين (idempotent).
# يُشغَّل تلقائيًا عند الإقلاع عبر خدمة studio-env-restore.service،
# ويمكن تشغيله يدويًا: bash ~/workspace/setup-env.sh
# إصلاح ذاتي (v0.1.15): السكربت نفسه يعيد تثبيت ملف خدمة systemd
# من نسخة الـhome الاحتياطية إن غاب أو اختلف (خطوة 0)، وstudio.py
# يستدعي هذا السكربت تلقائيًا عند بدء التشغيل إن غابت أداة أو غاب
# ملف الخدمة، وخطاف شل خفيف في ~/.bashrc و~/.profile يعيد تثبيت
# الخدمة عند تسجيل الدخول التفاعلي — فلا خطوة يدوية أبدًا.
# (v0.1.16): خطوة 10 تتأكد أن خادم OmniRoute شغال على loopback،
# لأن أمر `chat` يحتاجه وإلا فشل بصمت.
# (2026-11-22): قفل تسلسل flock يمنع تشغيلين متزامنين؛ وإعادة محاولة
# apt؛ وضمان إعداد بروكسي apt وبديل بروكسي من /etc/environment؛ وشبكة
# أمان fontconfig وpython3-yaml وpython3-pil في الخطوة 8.
# (جولة حماية 2026-11-22): الخطوة 11 تثبّت gitleaks (ماسح أسرار، MIT)
# عبر ~/workspace/protection/restore-gitleaks.sh إن غاب ثنائيه.
set -u

# لا وسائط لهذا السكربت: --help يعرض الاستخدام، وأي وسيط آخر
# يُرفض قبل أي أثر جانبي — كان يُتجاهل صامتًا فيشغّل الاستعادة
# الكاملة (تدقيق 2026-12-17، نفس عيب ensure-env.sh).
for arg in "$@"; do
    case "$arg" in
        --help|-h)
            printf '%s\n' \
                "الاستخدام: bash setup-env.sh" \
                "  بلا وسائط: استعادة بيئة VM المالك (روابط + حزم apt المفقودة)"
            exit 0 ;;
        *)
            printf 'setup-env: وسيط غير معروف: %s\n' "$arg" >&2
            printf '%s\n' "الاستخدام: bash setup-env.sh" >&2
            exit 2 ;;
    esac
done

# حارس (ن10 — 2026-12-01): هذا السكربت خاص باستعادة VM المالك
# فقط — لا تشغّله على أي جهاز آخر؛ المثبّت هو setup.sh. يتحقق
# من ملف علامة ~/.studio-owner-vm، ويرفض بلا أي تغيير إن غاب
# (الملف موجود على VM المالك؛ ويُستدعى السكربت من ensure-env.sh).
# حارس HOME مؤقت (2026-12-20، حل دائم): محاكاة HOME نظيف
# تحت /tmp كانت تقلب روابط النظام إلى الـhome المؤقت عبر
# ensure-env.sh؛ رُقّع الحارس، ويُغلق الباب نفسه هنا صراحة
# حتى لو وُجدت علامة المالك منسوخة في الـhome المؤقت.
case "${HOME:-}" in
    ""|/tmp|/tmp/*|/var/tmp|/var/tmp/*)
        echo "setup-env: HOME مؤقت (${HOME:-فارغ}) — رفض بلا أي تغيير" >&2
        exit 2 ;;
esac
if [ ! -f "${HOME:-}/.studio-owner-vm" ]; then
    echo "هذا السكربت خاص باستعادة VM المالك فقط — لا تشغّله. المثبّت هو setup.sh"
    echo "This script restores the owner's VM only — do not run it. The installer is setup.sh"
    exit 2
fi

HOME_BIN="$HOME/.local/bin"
NPM_GLOBAL="$HOME/.npm-global"
MLT_HOME="$HOME/opt/mlt"
TTS_VENV="$HOME/workspace/tts-venv"
UNIT_SRC="$HOME/workspace/studio-env-restore.service"
UNIT_DST="/etc/systemd/system/studio-env-restore.service"
if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo -n"; fi
NEED_APT_UPDATE=0

# تسلسل التشغيلات المتزامنة: تشغيلان متزامنان (كرونان متداخلان، أو
# studio.py + خدمة الإقلاع) كانا يشغّلان هذا السكربت معًا فيتصارعان
# على قفل apt وعلى npm. القفل هنا انتظار حاجب حتى 240 ثانية (ضمن
# مهلة studio.py البالغة 300 ثانية)؛ ومن تجاوز المهلة يتخطى بهدوء —
# الإصلاح الآخر يكمل العمل.
# L9: قفل دليل mkdir ذري (لا مسار /tmp متوقع ولا symlink قابل للاتباع —
# ملف قفل mktemp جديد في كل تشغيل كان سيقفل inode مختلفًا فلا يمنع أحدًا).
# دليل قديم أكثر من 30 دقيقة يُعدّ متقادمًا (تشغيل مقتول) فيُزال.
SETUP_LOCKDIR="/tmp/setup-env.lock.d"
_lock_waited=0
while ! mkdir "$SETUP_LOCKDIR" 2>/dev/null; do
    if [ -d "$SETUP_LOCKDIR" ] && [ -n "$(find "$SETUP_LOCKDIR" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then
        rmdir "$SETUP_LOCKDIR" 2>/dev/null && continue
    fi
    if [ "$_lock_waited" -ge 240 ]; then
        echo "setup-env: إصلاح آخر قيد التشغيل منذ أكثر من 4 دقائق — يُتخطى"
        exit 0
    fi
    sleep 5
    _lock_waited=$((_lock_waited + 5))
done
chmod 700 "$SETUP_LOCKDIR" 2>/dev/null || true
trap 'rmdir "$SETUP_LOCKDIR" 2>/dev/null' EXIT

# بديل البروكسي: curl وnpm يحتاجان البروكسي، ومتغيرات البيئة قد تغيب
# في سياق خدمة systemd أو كرون. /etc/environment يحفظ البروكسي بلا
# بيانات اعتماد (يقبل الاتصال المحلي بلا مصادقة — أُثبت حيًا 2026-11-22).
if [ -z "${http_proxy:-}" ] && [ -f /etc/environment ]; then
    _env_proxy=$(sed -n 's/^\(export \)\?http_proxy=//p' /etc/environment 2>/dev/null | head -1)
    [ -n "$_env_proxy" ] || _env_proxy=$(sed -n 's/^\(export \)\?HTTP_PROXY=//p' /etc/environment 2>/dev/null | head -1)
    # L9: أزل زوج علامات اقتباس محيطة واحدًا فقط — tr -d '"' كان يحذف كل
    # علامة اقتباس داخل القيمة فيفسد كلمة سر فيها علامة اقتباس.
    case "$_env_proxy" in
        \"*) _env_proxy="${_env_proxy#\"}"; _env_proxy="${_env_proxy%\"}" ;;
        \'*) _env_proxy="${_env_proxy#\'}"; _env_proxy="${_env_proxy%\'}" ;;
    esac
    if [ -n "$_env_proxy" ]; then
        export http_proxy="$_env_proxy" https_proxy="$_env_proxy"
        export HTTP_PROXY="$_env_proxy" HTTPS_PROXY="$_env_proxy"
    fi
    unset _env_proxy
fi

link() { $SUDO ln -sf "$1" "/usr/local/bin/$2"; }

ensure_apt_proxy() { # إعداد بروكسي apt (في /etc فيُمسح مع الريستارت)
    local cfg="/etc/apt/apt.conf.d/80hatch-egress-proxy"
    if [ ! -f "$cfg" ] || ! grep -q "hatch-egress-proxy:3128" "$cfg" 2>/dev/null; then
        printf 'Acquire::http::Proxy "http://hatch-egress-proxy:3128";\nAcquire::https::Proxy "http://hatch-egress-proxy:3128";\n' \
            | $SUDO tee "$cfg" >/dev/null 2>&1 || true
    fi
}

apt_lock_held() { # مسبار fcntl حقيقي لقفل apt (كما في ensure-env.sh) — flock لا يراه.
    local f
    for f in /var/lib/dpkg/lock /var/lib/dpkg/lock-frontend; do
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

apt_install() { # apt_install pkg... (إعادة حتى 3 مرات عند فشل القفل/الشبكة)
    # انتظر قفل apt حتى 4 دقائق قبل أول apt-get — إعادة تشغيل النظام
    # تحتجزه ~20 دقيقة، وبدون الانتظار تُستهلك المحاولات الثلاث في أول
    # 30 ثانية. المهلة 4 دقائق فقط هنا (ضمن مهلة studio.py البالغة 300
    # ثانية)؛ الإصلاح الخلفي في ensure-env.sh ينتظر حتى 20 دقيقة.
    local _w=0
    while apt_lock_held && [ "$_w" -lt 48 ]; do
        sleep 5
        _w=$((_w + 1))
    done
    local attempt=1
    while [ "$attempt" -le 3 ]; do
        if [ "$NEED_APT_UPDATE" -eq 0 ]; then
            ensure_apt_proxy
            # (2026-12-01): مهلة 300ث على apt-get update — تعليق شبكي واحد
            # بلا مهلة كان يجمّد السكربت كله بلا نهاية (علق فجر 2026-12-01
            # بصفر CPU فبقي الخادم DOWN حتى 04:52). فشل المهلة يُعامل
            # كأي فشل عادي: إعادة المحاولة 3 مرات ثم الانتقال للخطوة التالية.
            $SUDO timeout 300 apt-get update -qq && NEED_APT_UPDATE=1
        fi
        # مهلة 600ث على التثبيت للسبب نفسه.
        if $SUDO timeout 600 apt-get install -y "$@"; then return 0; fi
        echo "apt_install: فشلت المحاولة $attempt/3 ($*) — إعادة بعد $((attempt * 10)) ثوانٍ" >&2
        sleep $((attempt * 10))
        attempt=$((attempt + 1))
    done
    return 1
}

# M7: تحقق من SHA256 منشور قبل استخدام أي ثنائي منزَّل — ملف المجاميع
# يُنزَّل مع الثنائي نفسه عبر TLS نفسه (يحمي من تنزيل مبتور/تالف، لا من
# خادم مخترق — وهذا هو المقصود بـ"SHA256 منشور"). أي فشل يحذف الثنائي
# فلا يُستخدم ولا يُربط، ويُعاد التنزيل عند التشغيل التالي.
verify_sha256() { # verify_sha256 <file> <sums-url> <basename-in-sums>
    local file="$1" sums_url="$2" name="$3" sums expected actual
    sums="$(mktemp)"
    if ! curl --fail --proto =https --max-redirs 3 --max-time 60 -sL -o "$sums" "$sums_url"; then
        echo "sha256    : تحذير — تعذّر تنزيل ملف المجاميع ($sums_url)؛ يُحذف الثنائي" >&2
        rm -f "$sums" "$file"
        return 1
    fi
    expected="$(awk -v n="$name" '$2 == n || $2 == "./" n {print $1; exit}' "$sums" 2>/dev/null)"
    rm -f "$sums"
    if [ -z "$expected" ]; then
        echo "sha256    : تحذير — لا توجد بصمة منشورة لـ$name؛ يُحذف الثنائي" >&2
        rm -f "$file"
        return 1
    fi
    actual="$(sha256sum "$file" 2>/dev/null | awk '{print $1}')"
    if [ "$actual" != "$expected" ]; then
        echo "sha256    : خطأ — بصمة $name لا تطابق المنشور؛ يُحذف الثنائي" >&2
        rm -f "$file"
        return 1
    fi
    return 0
}

# H2: عنوان ربط خادم OmniRoute الفعلي من /proc/net/tcp[6] (كما في
# ensure-env.sh وstudio.py).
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

# انتظار صحة OmniRoute بمهلة واضحة (2026-12-16، كما في ensure-env.sh):
# الحلقات القديمة `seq 1 30` مع `curl --max-time 2` + `sleep 1` كانت
# تنتظر حتى ~90ث فعليًا بلا موعد نهائي. الآن موعد نهائي صريح 60ث
# إجمالًا بمسبار كل ثانية، ويُرجع 0 عند الصحة.
OMNIROUTE_HEALTH_WAIT_SECONDS=60
omniroute_wait_health() {
    local _deadline=$((SECONDS + OMNIROUTE_HEALTH_WAIT_SECONDS))
    while [ "$SECONDS" -lt "$_deadline" ]; do
        curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1 && return 0
        sleep 1
    done
    curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1
}

echo "== 0) ملف خدمة systemd (إصلاح ذاتي من نسخة الـhome) =="
if [ -f "$UNIT_SRC" ]; then
    if [ ! -f "$UNIT_DST" ] || ! cmp -s "$UNIT_SRC" "$UNIT_DST"; then
        if $SUDO cp "$UNIT_SRC" "$UNIT_DST" 2>/dev/null; then
            $SUDO systemctl daemon-reload 2>/dev/null || true
            $SUDO systemctl enable studio-env-restore.service >/dev/null 2>&1 || true
            echo "unit     : أُعيد تثبيت ملف الخدمة من النسخة الاحتياطية"
        else
            echo "unit     : تحذير — تعذّر نسخ ملف الخدمة إلى /etc (بلا صلاحية؟)"
        fi
    else
        echo "unit     : موجود ومطابق للنسخة الاحتياطية"
    fi
else
    echo "unit     : تحذير — النسخة الاحتياطية غائبة ($UNIT_SRC)"
fi

echo "== 1) PATH في ~/.bashrc و~/.profile =="
for f in ~/.bashrc ~/.profile; do
    grep -q 'npm-global/bin' "$f" 2>/dev/null || \
        echo 'export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$PATH"' >> "$f"
done
export PATH="$HOME_BIN:$NPM_GLOBAL/bin:$PATH"

# إقلاع مبكر لخادم OmniRoute (جولة «حل دائم لمشكلة مسح الأدوات»، 2026-12-01):
# خطوة 8 (apt) قد تعلق — apt-get update علق فجر 2026-12-01 بصفر CPU
# فجمّد السكربت كله وبقي الخادم DOWN حتى 04:52 — فلا يجوز أن ينتظر
# الخادم apt؛ يُقلع هنا مباشرة بعد خطوة 1، وخطوة 10 تبقى تحققًا نهائيًا
# (idempotent: تعيد الإقلاع فقط إن كان الخادم متوقفًا).
# Race-safe: الحارس نفسه قد يكون قد أطلق الخادم قبل ثوانٍ وهو ما زال
# يُهيَّأ (الربط يظهر قبل جاهزية HTTP) — فانتظر الصحة حتى 60ث أولًا؛
# إطلاق نسخة ثانية حينها عطّل الخادم ~دقيقتين في محاكاة المسح.
if ! curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
    omniroute_wait_health || true
    if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
        echo "omniroute  : الخادم صار شغالًا أثناء الانتظار (كان يُقلع من الحارس)"
    elif [ -n "$(omniroute_bind_address)" ]; then
        echo "omniroute  : تحذير — شيء يستمع على 20128 لكن الصحة لا ترد بعد 60ث؛ لا يُطلق ثانٍ"
    else
        _omniroute_bin="$NPM_GLOBAL/bin/omniroute"
        [ -x "$_omniroute_bin" ] || _omniroute_bin="$(command -v omniroute 2>/dev/null || true)"
        if [ -n "$_omniroute_bin" ] && [ -x "$_omniroute_bin" ]; then
            if omniroute_start_lock_acquire; then
                REQUIRE_API_KEY=true HOSTNAME=127.0.0.1 OMNIROUTE_SERVER_HOST=127.0.0.1 "$_omniroute_bin" serve --no-open --daemon --port 20128 >/dev/null 2>&1 || true
                omniroute_wait_health || true
                if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
                    _bind="$(omniroute_bind_address)"
                    if [ "$_bind" = "127.0.0.1" ]; then
                        echo "omniroute  : الخادم شُغّل مبكرًا على 127.0.0.1:20128 (الربط مؤكد: $_bind)"
                    elif [ -n "$_bind" ]; then
                        echo "omniroute  : تحذير — الخادم شُغّل مبكرًا لكنه يربط $_bind وليس loopback فقط!"
                    else
                        echo "omniroute  : الخادم شُغّل مبكرًا على 127.0.0.1:20128 (تعذّر تأكيد الربط)"
                    fi
                else
                    echo "omniroute  : تحذير — الخادم المبكر لم يرد (ستعيد خطوة 10 المحاولة)"
                fi
                omniroute_start_lock_release
            else
                # مُقلِع آخر يُقلع الآن — انتظر صحته حتى 60ث ولا تُطلق ثانيًا.
                omniroute_wait_health || true
                if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
                    echo "omniroute  : الخادم صار شغالًا (أطلقه مُقلِع آخر أثناء انتظار القفل)"
                else
                    echo "omniroute  : تحذير — الخادم لا يرد بعد انتظار مُقلِع آخر 60ث"
                fi
            fi
            unset _omniroute_bin _bind
        fi
    fi
fi

echo "== 2) yt-dlp (ثنائي مستقل في ~/.local/bin) =="
if [ ! -x "$HOME_BIN/yt-dlp" ]; then
    # M7: --fail وhttps فقط و3 إعادة توجيه كحد أقصى ومهلة 60ث + تحقق SHA256
    if curl --fail --proto =https --max-redirs 3 --max-time 60 -L -o "$HOME_BIN/yt-dlp" \
            https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp \
        && verify_sha256 "$HOME_BIN/yt-dlp" \
            https://github.com/yt-dlp/yt-dlp/releases/latest/download/SHA2-256SUMS \
            yt-dlp; then
        chmod +x "$HOME_BIN/yt-dlp"
    else
        echo "yt-dlp   : خطأ — فشل التنزيل أو التحقق؛ سيُعاد عند التشغيل التالي" >&2
    fi
fi
[ -x "$HOME_BIN/yt-dlp" ] && link "$HOME_BIN/yt-dlp" yt-dlp

echo "== 3) zstd (ثنائي مستقل في ~/.local/bin من حزمة .deb) =="
if [ ! -x "$HOME_BIN/zstd" ]; then
    tmpd="$(mktemp -d)"
    if (cd "$tmpd" && timeout 300 apt-get download zstd >/dev/null 2>&1 \
         && dpkg-deb -x zstd_*.deb "$tmpd/x" >/dev/null 2>&1 \
         && cp "$tmpd/x/usr/bin/zstd" "$HOME_BIN/zstd"); then
        chmod +x "$HOME_BIN/zstd"
    else
        apt_install zstd
        cp /usr/bin/zstd "$HOME_BIN/zstd" 2>/dev/null || true
    fi
    rm -rf "$tmpd"
fi
link "$HOME_BIN/zstd" zstd

echo "== 4) OmniRoute (npm ببادئة ~/.npm-global — الإعداد في ~/.omniroute ينجو) =="
npm config set prefix "$NPM_GLOBAL" 2>/dev/null
if [ ! -x "$NPM_GLOBAL/bin/omniroute" ]; then
    # M7: إصدار مثبّت — المثبَّت والمختبَر 3.8.54؛ الرفع يكون بقرار صريح.
    npm install -g omniroute@3.8.54
fi
link "$NPM_GLOBAL/bin/omniroute" omniroute

echo "== 5) Ollama (ثنائي في ~/opt/ollama — الموديل في ~/.ollama ينجو) =="
if [ ! -x "$HOME/opt/ollama/bin/ollama" ] && [ ! -x "$HOME/opt/ollama/ollama" ]; then
    command -v zstd >/dev/null 2>&1 || apt_install zstd
    # M7: --fail وhttps فقط و3 إعادة توجيه كحد أقصى ومهلة 60ث + تحقق SHA256
    if curl --fail --proto =https --max-redirs 3 --max-time 60 -L -o "$HOME/opt/ollama.tar.zst" \
            "https://ollama.com/download/ollama-linux-amd64.tar.zst" \
        && verify_sha256 "$HOME/opt/ollama.tar.zst" \
            https://github.com/ollama/ollama/releases/latest/download/sha256sum.txt \
            ollama-linux-amd64.tar.zst; then
        mkdir -p "$HOME/opt/ollama"
        tar --zstd -xf "$HOME/opt/ollama.tar.zst" -C "$HOME/opt/ollama"
    else
        echo "ollama   : خطأ — فشل التنزيل أو التحقق؛ سيُعاد عند التشغيل التالي" >&2
        rm -f "$HOME/opt/ollama.tar.zst"
    fi
fi
if [ -x "$HOME/opt/ollama/bin/ollama" ]; then
    link "$HOME/opt/ollama/bin/ollama" ollama
elif [ -x "$HOME/opt/ollama/ollama" ]; then
    link "$HOME/opt/ollama/ollama" ollama
fi

echo "== 6) piper (venv منزلي في ~/workspace/tts-venv) =="
# عيب 2026-11-28/29: وحدة بايثون piper-tts كانت تعيش في /usr/local/lib
# فتُمسح مع إعادة تشغيل الـVM، بينما سكربت ~/.local/bin/piper
# ينجو — فيُعاد الربط لكن الأمر يفشل بـModuleNotFoundError.
# الحل الدائم (جولة env-permanence-round، T3): الوحدة تعيش في
# venv منزلي ~/workspace/tts-venv (ينجو من الريستارت)، وغلاف
# ~/.local/bin/piper ينفّذ بايثون الـvenv مباشرة — فلا يعتمد على
# وحدة /usr/local/lib ولا على حزم ~/.local التي يخفيها
# PYTHONNOUSERSITE=1 في بيئة تنفيذ الوكيل.
# (البروكسي مضبوط أعلى السكربت.)
write_piper_wrapper() {
    cat > "$HOME_BIN/piper" <<'PIPER_WRAPPER_EOF'
#!/bin/bash
# piper — غلاف منزلي (جولة env-permanence-round، مهمة T3، 2026-11-29)
# ينفّذ وحدة piper-tts من بيئة venv المنزلية ~/workspace/tts-venv
# (تعيش في الـhome فتنجو من إعادة تشغيل الـVM)، فلا يعتمد على:
# - وحدة /usr/local/lib/python3.12/dist-packages/piper التي تُمسح
#   مع كل ريستارت،
# - ولا على حزم ~/.local التي يخفيها PYTHONNOUSERSITE=1 في بيئة
#   تنفيذ الوكيل.
# الواجهة نفسها: نفس وسائط سطر الأوامر ونفس الإدخال/الإخراج.
exec "$HOME/workspace/tts-venv/bin/python" -m piper "$@"
PIPER_WRAPPER_EOF
    chmod +x "$HOME_BIN/piper"
}
if [ ! -x "$TTS_VENV/bin/python" ] || ! "$TTS_VENV/bin/python" -c "import piper" 2>/dev/null; then
    if [ ! -x "$TTS_VENV/bin/python" ] || [ ! -x "$TTS_VENV/bin/pip" ]; then
        python3 -m venv "$TTS_VENV" >/dev/null 2>&1 || true
    fi
    if [ -x "$TTS_VENV/bin/pip" ]; then
        if "$TTS_VENV/bin/pip" install piper-tts >/dev/null 2>&1; then
            echo "piper    : ثُبّتت وحدة piper-tts في venv المنزلي"
        else
            echo "piper    : تحذير — فشل تثبيت piper-tts في الـvenv؛ سيُعاد عند التشغيل التالي"
        fi
    fi
fi
if [ -x "$TTS_VENV/bin/python" ] && "$TTS_VENV/bin/python" -c "import piper" 2>/dev/null; then
    write_piper_wrapper
    # الغلاف ملف عادي في الـhome (لا يعيد pip كتابته في /usr/local/bin)،
    # لكن أعد الربط دائمًا كما قبل — فحص الروابط في ensure-env.sh يعتمد عليه.
    link "$HOME_BIN/piper" piper
else
    echo "piper    : غير موجود (الـvenv بلا وحدة piper-tts — ثبّتها من https://github.com/rhasspy/piper)"
fi

echo "== 7) melt (MLT 7.22.0 — الإغلاق المنزلي الكامل أساسيًا؛ apt بديل أخير) =="
# (جولة env-permanence-round، T2): الإغلاق الكامل (130 حزمة، قائمة
# MLT_CLOSURE_PKGS أدناه — مطابقة لتقرير T1 melt-closure.md §7.3)
# مستخرج في ~/opt/mlt — ينجو من إعادة تشغيل الـVM، ويثبت تقرير
# melt-ldd-report.md أن كل مكتباته إما منزلية أو في صورة النظام.
# تثبيت apt لم يعد المسار الأساسي؛ يبقى بديلًا أخيرًا فقط إن فشل
# الاستخراج (شبكة أمان موثقة لا مسار أساسي). عيب 2026-11-22
# (الغلاف القديم ذو 5 حزم يربط مكتبات نظام تُمسح) أُغلق بالاستخراج
# الكامل — لا يُعاد إنتاج الغلاف القديم.
# ملاحظة: mesa-vulkan-drivers (lavapipe) وpocketsphinx-en-us غير
# مشمولتين عمدًا — اختبار تشغيل T2 أثبت عدم حاجة melt إليهما
# (انظر melt-ldd-report.md §4)؛ فلا VK_ICD_FILENAMES في الغلاف.
MLT_CLOSURE_PKGS="gdal-data
gdal-plugins
libaec0
libarmadillo12
libarpack2t64
libavcodec60
libavdevice60
libavfilter9
libavformat60
libavutil58
libblosc1
libcaca0
libcfitsio10t64
libcharls2
libdouble-conversion3
libebur128-1
libegl-mesa0
libegl1
libevdev2
libexif12
libfreexl1
libfyba0t64
libgdal34t64
libgdcm3.0t64
libgeos-c1t64
libgeos3.12.1t64
libgeotiff5
libgif7
libgudev-1.0-0
libhdf4-0-alt
libhdf5-103-1t64
libhdf5-hl-100t64
libhwloc-plugins
libhwloc15
libimath-3-1-29t64
libinput-bin
libinput10
libkmlbase1t64
libkmldom1t64
libkmlengine1t64
liblept5
libmd4c0
libminizip1t64
libmlt++7
libmlt-data
libmlt7
libmovit8
libmtdev1t64
libmysqlclient21
libnetcdf19t64
libodbc2
libodbcinst2
libogdi4.1
libopencore-amrnb0
libopencore-amrwb0
libopencv-calib3d406t64
libopencv-contrib406t64
libopencv-core406t64
libopencv-dnn406t64
libopencv-features2d406t64
libopencv-flann406t64
libopencv-highgui406t64
libopencv-imgcodecs406t64
libopencv-imgproc406t64
libopencv-ml406t64
libopencv-objdetect406t64
libopencv-video406t64
libopenexr-3-1-30
libopengl0
libplacebo338
libpocketsphinx3
libpostproc57
libpq5
libproj25
libprotobuf32t64
libqt5core5t64
libqt5dbus5t64
libqt5gui5t64
libqt5network5t64
libqt5opengl5t64
libqt5qml5
libqt5qmlmodels5
libqt5quick5
libqt5svg5
libqt5test5t64
libqt5waylandclient5
libqt5waylandcompositor5
libqt5widgets5t64
libqt5xml5t64
librtaudio6
librttopo1
libsdl1.2debian
libsocket++1
libsox-fmt-alsa
libsox-fmt-base
libsox3
libspatialite8t64
libsphinxbase3t64
libssh-gcrypt-4
libsuperlu6
libswresample4
libswscale7
libsz2
libtbb12
libtbbbind-2-5
libtbbmalloc2
libtesseract5
liburiparser1
libwacom-common
libwacom9
libwavpack1
libxcb-icccm4
libxcb-image0
libxcb-keysyms1
libxcb-render-util0
libxcb-util1
libxcb-xinerama0
libxcb-xinput0
libxcb-xkb1
libxerces-c3.2t64
libxkbcommon-x11-0
libxnvctrl0
melt
mysql-common
proj-bin
proj-data
qt5-gtk-platformtheme
qttranslations5-l10n
qtwayland5
unixodbc-common"
write_melt_wrapper() {
    mkdir -p "$MLT_HOME/bin"
    cat > "$MLT_HOME/bin/melt" <<'WRAPPER_EOF'
#!/bin/bash
# melt منزلي — نسخة MLT 7.22.0 مستخرجة من حزم .deb إلى ~/opt/mlt (تنجو من إعادة تشغيل الـVM).
# الإغلاق الكامل (130 حزمة، T2 جولة env-permanence-round): كل مكتبة لازمة
# إما في ~/opt/mlt أو في صورة النظام — لا اعتماد على حزم apt ما بعد الصورة.
# VK_ICD_FILENAMES غير مضبوط عمدًا: اختبار التشغيل في T2 أثبت أن melt لا
# يحتاج lavapipe (mesa-vulkan-drivers) — انظر melt-ldd-report.md.
MLT_HOME="${HOME}/opt/mlt"
export LD_LIBRARY_PATH="$MLT_HOME/usr/lib/x86_64-linux-gnu:$MLT_HOME/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
# ملاحظة: libarmadillo.so.12 وحدها تسكن ‎/usr/lib (لا ‎/usr/lib/x86_64-linux-gnu)
# في حزمة libarmadillo12، فالمسار الثاني أعلاه إلزامي لها لا زائد.
export MLT_REPOSITORY="$MLT_HOME/usr/lib/x86_64-linux-gnu/mlt-7"
export MLT_DATA="$MLT_HOME/usr/share/mlt-7"
export QT_PLUGIN_PATH="$MLT_HOME/usr/lib/x86_64-linux-gnu/qt5/plugins${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
export GDAL_DATA="$MLT_HOME/usr/share/gdal"
export PROJ_LIB="$MLT_HOME/usr/share/proj"
exec "$MLT_HOME/usr/bin/melt" "$@"
WRAPPER_EOF
    chmod +x "$MLT_HOME/bin/melt"
}
melt_ok() { # نسخة apt موجودة وتحمّل وحداتها بلا أخطاء dlopen
    [ -x /usr/bin/melt ] || return 1
    _melt_out="$(/usr/bin/melt -version 2>&1)" || return 1
    case "$_melt_out" in
        *'failed to dlopen'*) return 1 ;;
    esac
    return 0
}
melt_home_ok() { # نسخة home موجودة وتحمّل وحداتها بلا أخطاء dlopen
    [ -x "$MLT_HOME/bin/melt" ] || return 1
    _melt_out="$("$MLT_HOME/bin/melt" -version 2>&1)" || return 1
    case "$_melt_out" in
        *'failed to dlopen'*) return 1 ;;
    esac
    return 0
}
extract_melt_closure() { # استخراج الإغلاق الكامل إلى $MLT_HOME (idempotent)
    # المصدر الأول: كاش apt /var/cache/apt/archives (ينجو من الريستارت)؛
    # إن نقصت حزمة عن 130 يُستكمل بـapt-get download للحزم كلها في مجلد
    # مؤقت (الاستخراج فوق الموجود لا يكسره — dpkg-deb -x يكتب الملفات نفسها).
    local pkg deb found=0 d tmpd
    for pkg in $MLT_CLOSURE_PKGS; do
        deb="$(ls /var/cache/apt/archives/"${pkg}_"*.deb 2>/dev/null | head -n 1)"
        if [ -n "$deb" ]; then
            dpkg-deb -x "$deb" "$MLT_HOME" >/dev/null 2>&1 && found=$((found + 1))
        fi
    done
    if [ "$found" -lt 130 ]; then
        tmpd="$(mktemp -d)"
        if (cd "$tmpd" && timeout 300 apt-get download $MLT_CLOSURE_PKGS >/dev/null 2>&1); then
            for d in "$tmpd"/*.deb; do dpkg-deb -x "$d" "$MLT_HOME" >/dev/null 2>&1; done
        fi
        rm -rf "$tmpd"
    fi
    [ -x "$MLT_HOME/usr/bin/melt" ]
}
# الغلاف يُكتب دائمًا أولًا (إعادة كتابته حرفيًا idempotent) حتى لو كان
# الثنائي المنزلي موجودًا — فيضمن أن إصلاحات الغلاف (مثل مسار libarmadillo
# في LD_LIBRARY_PATH) تسري على النسخ القديمة من ~/opt/mlt.
write_melt_wrapper
if melt_home_ok; then
    link "$MLT_HOME/bin/melt" melt
    echo "melt     : home (~/opt/mlt) — يعمل"
else
    extract_melt_closure || true
    write_melt_wrapper
    if melt_home_ok; then
        link "$MLT_HOME/bin/melt" melt
        echo "melt     : home (~/opt/mlt) — استُخرج الآن"
    else
        # بديل أخير موثق (شبكة أمان لا مسار أساسي): تثبيت apt.
        apt_install melt || true
        if melt_ok; then
            link /usr/bin/melt melt
            echo "melt     : apt (/usr/bin/melt) — بديل أخير (فشل الاستخراج المنزلي)"
        else
            echo "تعذّر استخراج melt المنزلي وتثبيت apt — خلفية MLT معطلة"
        fi
    fi
fi

echo "== 8) حزم apt المساندة (xvfb وffmpeg وfontconfig وpython3-yaml وpython3-pil — شبكة أمان) =="
command -v xvfb-run >/dev/null 2>&1 || apt_install xvfb
# (2026-12-01 — جولة «حل دائم لمشكلة مسح الأدوات»): mesa-vulkan-drivers
# (lavapipe) حُذفت عمدًا — melt لا يحتاج lavapipe إطلاقًا (اختبار T2
# في melt-ldd-report.md §4)، فتثبيتها كل ريستارت بلا فائدة.
command -v ffmpeg >/dev/null 2>&1 || apt_install ffmpeg
command -v fc-list >/dev/null 2>&1 || apt_install fontconfig
python3 -c "import yaml" 2>/dev/null || apt_install python3-yaml
python3 -c "import PIL" 2>/dev/null || apt_install python3-pil

echo "== 9) تحقق =="
for t in yt-dlp omniroute melt ollama ffmpeg zstd; do
    printf "%-10s: " "$t"
    if command -v "$t" >/dev/null 2>&1; then
        "$t" --version 2>&1 | head -1
    else
        echo "غير موجود"
    fi
done
if [ -x "$TTS_VENV/bin/python" ] && "$TTS_VENV/bin/python" -c "import piper" 2>/dev/null; then
    echo "piper    : موجود (وحدة الـvenv + الغلاف)"
elif [ -x "$HOME_BIN/piper" ]; then
    echo "piper    : الغلاف موجود لكن وحدة الـvenv غائبة"
else
    echo "piper    : غير موجود (ثبّته من https://github.com/rhasspy/piper)"
fi

echo "== 10) خادم OmniRoute (أمر chat يحتاجه — loopback فقط) =="
# عيب 2026-11-21: `omniroute chat` مجرد عميل HTTP للخادم على
# localhost:20128؛ وإن كان الخادم متوقفًا يفشل بصمت (exit 1 بلا رسالة).
# الخادم يُشغَّل على 127.0.0.1 فقط فلا ينكشف على الشبكة.
if command -v omniroute >/dev/null 2>&1; then
    if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
        echo "omniroute  : الخادم شغال على 127.0.0.1:20128"
    else
        # Race-safe (2026-12-01): كما في الكتلة المبكرة — انتظر الصحة
        # حتى 30ث أولًا (قد يكون مُقلِع آخر قد أطلقه قبل ثوانٍ وهو ما
        # زال يُهيَّأ)، ولا تُطلق ثانيًا إن كان شيء يستمع على المنفذ.
        omniroute_wait_health || true
        if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
            echo "omniroute  : الخادم صار شغالًا أثناء الانتظار (كان يُقلع من مُقلِع آخر)"
        elif [ -n "$(omniroute_bind_address)" ]; then
            echo "omniroute  : تحذير — شيء يستمع على 20128 لكن الصحة لا ترد بعد 60ث؛ لا يُطلق ثانٍ"
        else
            if omniroute_start_lock_acquire; then
                # H2: المتغير الفعّال HOSTNAME (الحزمة تتجاهل OMNIROUTE_SERVER_HOST).
                REQUIRE_API_KEY=true HOSTNAME=127.0.0.1 OMNIROUTE_SERVER_HOST=127.0.0.1 omniroute serve --no-open --daemon --port 20128 >/dev/null 2>&1 || true
                # إصلاح 2026-11-21 (اختبار اختراق): REQUIRE_API_KEY=true إلزامي —
                # الافتراضي في حزمة omniroute هو false، وبدونه تقبل
                # /v1/chat/completions طلبات بلا مفتاح. القيمة في ~/.omniroute/.env
                # أيضًا (تُحمَّل أولًا وتغلب على افتراضي الحزمة).
                # إصلاح 2026-11-21: إقلاع الخادم يستغرق أكثر من 5 ثوانٍ أحيانًا
                # (لوحظ بعد ريستارت VM: الخادم قام بعد انتهاء مهلة الـ5 ثوانٍ
                # فأبلغ السكربت تحذيرًا كاذبًا) — نفحص الصحة حتى 30 ثانية.
                omniroute_wait_health || true
                if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
                    # H2: أكّد الربط الفعلي بعد الإقلاع — صحة HTTP وحدها لا تثبت
                    # أن الخادم على loopback فقط.
                    _bind="$(omniroute_bind_address)"
                    if [ "$_bind" = "127.0.0.1" ]; then
                        echo "omniroute  : الخادم شُغّل على 127.0.0.1:20128 (الربط مؤكد: $_bind)"
                    elif [ -n "$_bind" ]; then
                        echo "omniroute  : تحذير — الخادم شُغّل لكنه يربط $_bind وليس loopback فقط!"
                    else
                        echo "omniroute  : الخادم شُغّل على 127.0.0.1:20128 (تعذّر تأكيد الربط)"
                    fi
                else
                    echo "omniroute  : تحذير — الخادم لم يرد (سيحاول studio تشغيله)"
                fi
                omniroute_start_lock_release
            else
                # مُقلِع آخر يُقلع الآن — انتظر صحته حتى 60ث ولا تُطلق ثانيًا.
                omniroute_wait_health || true
                if curl -sf --max-time 2 http://127.0.0.1:20128/api/health >/dev/null 2>&1; then
                    echo "omniroute  : الخادم صار شغالًا (أطلقه مُقلِع آخر أثناء انتظار القفل)"
                else
                    echo "omniroute  : تحذير — الخادم لا يرد بعد انتظار مُقلِع آخر 60ث"
                fi
            fi
        fi
    fi
fi
echo "== 11) gitleaks (ماسح أسرار — ثنائي في ~/workspace/protection/bin، MIT) =="
if [ -x "$HOME/workspace/protection/bin/gitleaks" ]; then
    echo "gitleaks : موجود ($("$HOME/workspace/protection/bin/gitleaks" version 2>/dev/null))"
elif [ -x "$HOME/workspace/protection/restore-gitleaks.sh" ]; then
    /bin/bash "$HOME/workspace/protection/restore-gitleaks.sh" \
        || echo "gitleaks : تحذير — فشل التثبيت؛ سيُعاد عند التشغيل التالي"
else
    echo "gitleaks : تحذير — سكربت الاستعادة غائب؛ ثبّته يدويًا من https://github.com/gitleaks/gitleaks"
fi

echo "تم — إن ظهر أي 'غير موجود' أعد تشغيل السكربت أو ثبّت الأداة يدويًا."
