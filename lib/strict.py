# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مساعدات تحقق صارمة fail-closed — lib/strict.py.

حل دائم لفئات عيوب تكررت في جولات 19–20 ديسمبر 2026:
- truthiness: النص "false" أو 1 أو "yes" يُقرأ موافقة.
- NaN/Inf/bool تتسلل إلى الحقول الرقمية (bool وريث int في بايثون،
  وNaN يجعل كل مقارنات الحدود False فيمرّ fail-open).
- أسطح/خيارات مجهولة تُقبل بدل رفضها.
- كتابة ذرية بأسماء مؤقتة متوقعة (‎.tmp ثابت) قابلة للتنبؤ/السباق.
- مسارات تخرج من مجلدها (‎../ أو مطلق أو symlink هارب).
- JSON يقبل NaN/Infinity فينتج ملفًا غير صالح قياسيًا.

كل دالة هنا fail-closed: أي قيمة غير مطابقة حرفيًا تُرفض بـ
ValueError برسالة عربية واضحة تسمّي الحقل، ولا يوجد أي مسار
افتراضي صامت. لا شبكة، ولا أمر CLI — مكتبة فقط، والمستهلكون
القائمون لا يُهاجَرون إليها إلا بقرار منسّق لاحق.
"""

from __future__ import annotations

import ipaddress
import json
import math
import os
import re
import tempfile
import unicodedata
import urllib.parse
from pathlib import Path

__all__ = [
    "require_true",
    "require_number",
    "require_int",
    "require_choice",
    "atomic_write_json",
    "atomic_write_text",
    "safe_join",
    "normalize_host",
    "parse_ip_literal",
    "is_public_ip",
    "embedded_ipv4",
]


def _field(name: object) -> str:
    """اسم الحقل للرسائل: نص غير فارغ وإلا اسم عام (لا يخفي الخطأ)."""
    if isinstance(name, str) and name.strip():
        return name.strip()
    return "الحقل"


def require_true(value: object, name: str) -> bool:
    """لا يقبل إلا True حرفيًا (``value is True``).

    "false"/"true"/1/1.0/"yes"/[True] كلها مرفوضة: الموافقة لا
    تُستنتج من truthiness أبدًا. يرجع True عند القبول.
    """
    if value is not True:
        raise ValueError(
            f"{_field(name)}: يلزم True حرفيًا، ووصل {value!r} "
            f"({type(value).__name__}) — لا تُقرأ الموافقة من truthiness"
        )
    return True


def _check_bound(bound: object, name: str, label: str) -> float | None:
    """الحد نفسه يُتحقق منه: حد NaN/bool يجعل المقارنة fail-open."""
    if bound is None:
        return None
    if isinstance(bound, bool) or type(bound) not in (int, float):
        raise ValueError(
            f"{_field(name)}: حد {label} غير رقمي صالح: {bound!r}"
        )
    bound_f = float(bound)
    if not math.isfinite(bound_f):
        raise ValueError(
            f"{_field(name)}: حد {label} غير منتهٍ (NaN/Inf): {bound!r}"
        )
    return bound_f


def require_number(
    value: object,
    name: str,
    min: float | None = None,
    max: float | None = None,
) -> float:
    """رقم حقيقي منتهٍ فقط، ويرجع float.

    يرفض: bool (رغم أنه وريث int)، NaN، ‎+Inf/-Inf، النصوص
    الرقمية ("5")، None، وأي نوع غير int/float. الحدود شاملة
    (min ≤ value ≤ max) والحدود نفسها تُتحقق (لا حد NaN).
    """
    lo = _check_bound(min, name, "الأدنى")
    hi = _check_bound(max, name, "الأقصى")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError(
            f"{_field(name)}: الحد الأدنى {lo} أكبر من الحد الأقصى {hi}"
        )
    if isinstance(value, bool) or type(value) not in (int, float):
        raise ValueError(
            f"{_field(name)}: يلزم رقم، ووصل {value!r} "
            f"({type(value).__name__})"
        )
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(
            f"{_field(name)}: رقم غير منتهٍ مرفوض (NaN/Inf): {value!r}"
        )
    if lo is not None and number < lo:
        raise ValueError(f"{_field(name)}: {number} أقل من الحد الأدنى {lo}")
    if hi is not None and number > hi:
        raise ValueError(f"{_field(name)}: {number} أكبر من الحد الأقصى {hi}")
    return number


def require_int(
    value: object,
    name: str,
    min: int | None = None,
    max: int | None = None,
) -> int:
    """عدد صحيح فقط، ويرجع int.

    يقبل int، ويقبل float صحيح القيمة فقط (3.0) لأنه يصل من JSON
    أحيانًا؛ ويرفض bool، وfloat غير الصحيح (3.5)، وNaN/Inf،
    والنصوص الرقمية. الحدود شاملة وتُتحقق هي نفسها.
    """
    lo = _check_bound(min, name, "الأدنى")
    hi = _check_bound(max, name, "الأقصى")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError(
            f"{_field(name)}: الحد الأدنى {lo} أكبر من الحد الأقصى {hi}"
        )
    if isinstance(value, bool) or type(value) not in (int, float):
        raise ValueError(
            f"{_field(name)}: يلزم عدد صحيح، ووصل {value!r} "
            f"({type(value).__name__})"
        )
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError(
                f"{_field(name)}: عدد غير منتهٍ مرفوض (NaN/Inf): {value!r}"
            )
        if not value.is_integer():
            raise ValueError(
                f"{_field(name)}: يلزم عدد صحيح، ووصل كسري {value!r}"
            )
    number = int(value)
    if lo is not None and number < lo:
        raise ValueError(f"{_field(name)}: {number} أقل من الحد الأدنى {int(lo)}")
    if hi is not None and number > hi:
        raise ValueError(f"{_field(name)}: {number} أكبر من الحد الأقصى {int(hi)}")
    return number


def require_choice(value: object, allowed: object, name: str) -> str:
    """قائمة سماح صريحة: المجهول مرفوض دائمًا (لا افتراضي صامت).

    التطبيع الموثّق الوحيد: strip + lower للنصوص — يُطبَّق على
    القيمة وعلى عناصر القائمة معًا، ويُرجَع عنصر القائمة كما
    كُتب فيها (الصيغة القانونية). القائمة نفسها تُتحقق: غير
    فارغة، عناصرها نصوص غير فارغة، وبلا تكرار بعد التطبيع
    (تكرار = خطأ إعداد يُرفض fail-closed لا يُخمَّن).
    """
    field = _field(name)
    if isinstance(allowed, (str, bytes)) or not hasattr(allowed, "__iter__"):
        raise ValueError(f"{field}: قائمة السماح ليست مجموعة خيارات صالحة")
    canonical: dict[str, str] = {}
    for entry in allowed:
        if not isinstance(entry, str) or not entry.strip():
            raise ValueError(
                f"{field}: عنصر غير صالح في قائمة السماح: {entry!r}"
            )
        key = entry.strip().lower()
        if key in canonical:
            raise ValueError(
                f"{field}: خيار مكرر بعد التطبيع في قائمة السماح: {entry!r}"
            )
        canonical[key] = entry
    if not canonical:
        raise ValueError(f"{field}: قائمة السماح فارغة — لا خيار مقبول")
    if not isinstance(value, str):
        raise ValueError(
            f"{field}: يلزم نص من قائمة السماح، ووصل {value!r} "
            f"({type(value).__name__})"
        )
    key = value.strip().lower()
    if key not in canonical:
        raise ValueError(
            f"{field}: خيار مجهول مرفوض {value!r} — "
            f"المسموح فقط: {sorted(canonical.values())}"
        )
    return canonical[key]


def _atomic_write_bytes(path: Path, payload: bytes) -> Path:
    """كتابة ذرية: mkstemp بنفس المجلد + fsync + os.replace.

    الاسم المؤقت عشوائي من mkstemp (لا ‎.tmp متوقع)، والصلاحيات
    600 صراحة قبل الاستبدال، وعند أي فشل يُحذف المؤقت ولا يُمس
    الملف الأصلي. المجلد الأب يجب أن يوجد — غيابه خطأ صريح
    (FileNotFoundError) لا إنشاء صامت لمسارات.
    """
    parent = path.parent
    fd, tmp_name = tempfile.mkstemp(
        dir=str(parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    # fsync للمجلد حتى يثبت الاستبدال نفسه بعد انقطاع كهرباء.
    dir_fd = os.open(parent, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)
    return path


def atomic_write_json(path: str | os.PathLike, data: object) -> Path:
    """JSON ذري صارم: allow_nan=False فلا NaN/Infinity في الملف أبدًا.

    التسلسل يحدث قبل لمس القرص أصلًا: فشل التسلسل (NaN، نوع غير
    قابل، مرجع دائري) يرفع ValueError/خطأ التسلسل ولا يمس الملف
    الأصلي ولا يترك مؤقتًا. عربي بلا هروب (ensure_ascii=False)،
    مسافة بادئة 2، وسطر أخير. يرجع Path الهدف.
    """
    target = Path(path)
    try:
        text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    except ValueError as exc:
        raise ValueError(
            f"تسلسل JSON مرفوض لـ {target.name}: {exc} "
            f"(NaN/Infinity غير مسموحة)"
        ) from exc
    return _atomic_write_bytes(target, (text + "\n").encode("utf-8"))


def atomic_write_text(path: str | os.PathLike, text: str) -> Path:
    """نص ذري بنفس ضمانات atomic_write_json، ترميز UTF-8.

    يرفض غير النص (bytes/None/رقم) بـ ValueError بدل تحويل صامت.
    يرجع Path الهدف.
    """
    if not isinstance(text, str):
        raise ValueError(
            f"النص: يلزم str، ووصل {text!r} ({type(text).__name__})"
        )
    return _atomic_write_bytes(Path(path), text.encode("utf-8"))


def safe_join(base: str | os.PathLike, *parts: str | os.PathLike) -> Path:
    """ضمّ مسار داخل base فقط، ويرجع المسار المحلول (resolved).

    يرفض fail-closed: جزء مطلق، خروج بـ ‎../، symlink داخل base
    يشير لخارجها (الحلّ يكشفه)، جزء فارغ، وبايت NUL. بلا أجزاء
    يرجع base المحلولة نفسها. لا يشترط وجود المسار النهائي.
    """
    if isinstance(base, (str, os.PathLike)) and str(base).strip():
        base_resolved = Path(base).resolve()
    else:
        raise ValueError(f"المجلد الأساس: مسار غير صالح {base!r}")
    candidate = base_resolved
    for part in parts:
        if not isinstance(part, (str, os.PathLike)):
            raise ValueError(f"جزء مسار غير صالح: {part!r}")
        part_str = str(part)
        if not part_str.strip() or "\x00" in part_str:
            raise ValueError(f"جزء مسار فارغ أو فيه NUL: {part!r}")
        if Path(part_str).is_absolute():
            raise ValueError(f"جزء مسار مطلق مرفوض داخل {base_resolved}: {part!r}")
        candidate = candidate / part_str
    resolved = candidate.resolve()
    if resolved != base_resolved and base_resolved not in resolved.parents:
        raise ValueError(
            f"المسار يخرج من مجلده الأساس {base_resolved}: {resolved}"
        )
    return resolved


# ------------------------------------------------------------------
# عناوين IP بأشكالها البديلة — حارس SSRF/حدود (عيب مؤجل 3،
# 2026-12-20): ipaddress وحده يرفض 0x7f000001 و2130706433 و
# 0177.0.0.1 و127.1 فيُعاملها الحارس أسماءَ DNS تمرّ، بينما
# inet_aton/المتصفحات تحلّها 127.0.0.1. المحلّل هنا يفهم قواعد
# inet_aton كلها (1–4 مقاطع، hex/octal/decimal، آخر مقطع يبتلع
# البايتات الباقية) ويفشل مغلقًا على المحاولة الرقمية الفاسدة.
# ------------------------------------------------------------------

_NUMERIC_LABEL = re.compile(r"0[xX][0-9a-fA-F]+|[0-9]+")
# بادئات ترجمة IPv6 تضمّن IPv4 في آخر 32 بت ويقول عنها
# ipaddress ‏is_global=True حتى لو المضمّن خاص (NAT64 المشهورة
# وSIIT) — يُحكم على المضمّن نفسه لا على البادئة.
_EMBEDDING_NETS = (
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("::ffff:0:0:0/96"),
)


def normalize_host(host: object) -> str:
    """تطبيع مضيف للفحص الأمني فقط: NFKC وفكّ percent ونقطة أخيرة.

    ‏１２７.0.0.1 و%31%32%37.0.0.1 و127.0.0.1. وlocalhost.
    كلها أشكال يقرأها محلّل/متصفح كالأصل — الفحص على المطبّع،
    ولا يُستخدم المطبّع عنوانَ اتصال. غير النص يرفع ValueError.
    """
    if not isinstance(host, str):
        raise ValueError(
            f"المضيف: يلزم نص، ووصل {host!r} ({type(host).__name__})")
    text = unicodedata.normalize("NFKC", host).strip().lower()
    text = urllib.parse.unquote(text)
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    return text.strip(".")


def parse_ip_literal(host: object):
    """عنوان IP حرفي بأي شكل مقبول شبكيًا، أو None لاسم DNS.

    يفهم القانوني (ipaddress) والبديل inet_aton: ‏0x7f000001،
    ‏2130706433، ‏0177.0.0.1، ‏127.1، ‏0، ونقطة أخيرة ومعرّف
    منطقة (fe80::1%eth0). محاولة رقمية فاسدة (256.0.0.1،
    ‏08.0.0.1 ثماني فاسد، فيض 4294967296، خمسة مقاطع) ترفع
    ValueError — fail-closed لا تمريرها اسمًا لDNS.
    """
    name = normalize_host(host)
    if not name:
        return None
    base = name.split("%", 1)[0]
    try:
        return ipaddress.ip_address(base)
    except ValueError:
        pass  # ليس قانونيًا — جرّب قواعد inet_aton أدناه
    labels = base.split(".")
    if not all(_NUMERIC_LABEL.fullmatch(label) for label in labels):
        return None  # اسم DNS حقيقي، لا محاولة عنوان
    if len(labels) > 4:
        raise ValueError(f"عنوان رقمي فاسد (أكثر من 4 مقاطع): {host!r}")
    values = []
    for label in labels:
        if label.lower().startswith("0x"):
            values.append(int(label, 16))
        elif len(label) > 1 and label.startswith("0"):
            if "8" in label or "9" in label:
                raise ValueError(
                    f"عنوان رقمي فاسد (ثماني فيه 8/9): {host!r}")
            values.append(int(label, 8))
        else:
            values.append(int(label, 10))
    for value in values[:-1]:
        if value > 255:
            raise ValueError(f"عنوان رقمي فاسد (مقطع > 255): {host!r}")
    if values[-1] >= 256 ** (5 - len(values)):
        raise ValueError(f"عنوان رقمي فاسد (فيض آخر مقطع): {host!r}")
    addr = values[-1]
    for index, value in enumerate(values[:-1]):
        addr |= value << (8 * (3 - index))
    return ipaddress.IPv4Address(addr)


def is_public_ip(ip: object) -> bool:
    """هل العنوان عام فعلًا؟ خاص/حلقي/رابط-محلي/CGNAT/محجوز/
    متعدد-بث/غير-محدد كلها False، والمضمّن داخل mapped/NAT64/
    SIIT يُحكم عليه بنفسه. غير العنوان يرفع ValueError."""
    if isinstance(ip, str):
        parsed = parse_ip_literal(ip)
        if parsed is None:
            raise ValueError(f"ليس عنوان IP حرفيًا: {ip!r}")
        ip = parsed
    if not isinstance(ip, (ipaddress.IPv4Address,
                           ipaddress.IPv6Address)):
        raise ValueError(f"ليس عنوان IP: {ip!r}")
    embedded = embedded_ipv4(ip)
    if embedded is not None and not is_public_ip(embedded):
        return False
    return bool(ip.is_global and not ip.is_multicast
                and not ip.is_unspecified)


def embedded_ipv4(ip: object):
    """IPv4 المضمّن داخل IPv6 مترجم (mapped/NAT64/SIIT/6to4/
    Teredo) أو None — الحكم الأمني على المضمّن لا البادئة."""
    if isinstance(ip, str):
        try:
            ip = parse_ip_literal(ip)
        except ValueError:
            return None
    if not isinstance(ip, ipaddress.IPv6Address):
        return None
    if ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    if any(ip in net for net in _EMBEDDING_NETS):
        return ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    if ip.sixtofour is not None:
        return ip.sixtofour
    if ip.teredo is not None:
        return ip.teredo[1]
    return None
