# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة تصميم واستخراج ويب محلية — أنماط UI/UX Pro Max وScrapling من الصفر.

المصدران قُرئا قراءة عامة فقط (لا تثبيت ولا نسخ كود ولا بيانات):
من الأول نمط قائمة التسليم المقاسة (تباين 4.5:1، تركيز مرئي،
تقليل حركة، توافق RTL)، ومن الثاني نمط الاستخراج بمحددات
متعددة ونص وregex واحترام robots.txt. الأداتان مرفوضتان كأدوات.

- ``audit_html``: تدقيق تصميم/إمكانية وصول على HTML/CSS محليين:
  تباين ألوان محسوب بصيغة WCAG (إضاءة نسبية)، مقاسات خط وأهداف
  لمس بالبكسل، RTL (dir/lang وخصائص فيزيائية بدل منطقية)،
  alt للصور، viewport، ترتيب عناوين، outline التركيز، حركة.
  كل ملاحظة برقم مقاس ودليل وإصلاح عربي، ونتيجة محسوبة لا مروية.
- ``extract``: استخراج من HTML محلي/مجلوب مسبقًا فقط — لا شبكة
  هنا أبدًا. كل حقل سلسلة محددات احتياطية (CSS مصغّر من الصفر:
  وسم/صنف/معرّف/سمة/نسل/ابن، و``::text`` و``::attr(name)``،
  وبديلا ``text:`` و``regex:``)؛ أول محدد يعطي قيمة غير فارغة
  يفوز ويُسجَّل أيّها فاز وكم محاولة سبقته.
- سياسة صريحة فاشلة مغلقًا: stealth وتزوير بصمة وحلّ كابتشا
  وتجاوز حماية (Cloudflare وغيرها) وتدوير بروكسي وكوكيز/تسجيل
  دخول كلها مرفوضة بالاسم؛ صفحة تحدٍّ/كابتشا تُرفض استخراجًا؛
  رابط مصدر بلا إقرار شروط (``terms_ack``) يُرفض؛ وrobots.txt
  المُمرَّر محليًا يُحترم (أطول قاعدة مطابقة) قبل أي استخراج.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

MIN_CONTRAST = 4.5          # WCAG AA نص عادي
MIN_CONTRAST_LARGE = 3.0    # WCAG AA نص كبير
LARGE_TEXT_PX = 24.0        # أو 18.66px عريض
MIN_FONT_PX = 14.0          # حد مقروئية عملي (العربية تحتاج أكبر)
TOUCH_MIN_PX = 44.0         # هدف لمس موصى به
TOUCH_HARD_PX = 24.0        # WCAG 2.5.8 AA حد أدنى
RTL_LANGS = ("ar", "fa", "he", "ur", "ps", "sd", "yi", "dv", "ckb")

FORBIDDEN_OPTIONS = {
    "stealth": "التخفي (stealth)",
    "stealthy": "التخفي (stealth)",
    "fingerprint_spoof": "تزوير بصمة المتصفح",
    "spoof_fingerprint": "تزوير بصمة المتصفح",
    "captcha_solver": "حلّ الكابتشا آليًا",
    "solve_captcha": "حلّ الكابتشا آليًا",
    "cloudflare_bypass": "تجاوز حماية Cloudflare",
    "anti_bot_bypass": "تجاوز أنظمة مكافحة البوتات",
    "bypass_protection": "تجاوز حماية الموقع",
    "proxy_rotation": "تدوير البروكسي للتهرب من الحظر",
    "proxies": "البروكسي للتهرب من الحظر",
    "cookies": "استخدام كوكيز جلسة",
    "session_cookies": "استخدام كوكيز جلسة",
    "login": "تسجيل الدخول آليًا",
    "impersonate": "انتحال بصمة متصفح",
    "tls_impersonation": "انتحال بصمة TLS",
    "ignore_robots": "تجاهل robots.txt",
    "ignore_terms": "تجاهل شروط الموقع",
}
_CHALLENGE_MARKERS = (
    "g-recaptcha", "h-captcha", "cf-turnstile", "challenges.cloudflare",
    "verify you are human", "are you a robot", "checking your browser",
    "أثبت أنك لست روبوت", "تحقق أنك إنسان",
)
_NAMED_COLORS = {
    "black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
    "green": (0, 128, 0), "blue": (0, 0, 255), "gray": (128, 128, 128),
    "grey": (128, 128, 128), "silver": (192, 192, 192),
    "maroon": (128, 0, 0), "navy": (0, 0, 128), "teal": (0, 128, 128),
    "gold": (255, 215, 0), "orange": (255, 165, 0),
    "purple": (128, 0, 128), "pink": (255, 192, 203),
    "brown": (165, 42, 42), "yellow": (255, 255, 0),
    "transparent": None,
}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
         "link", "meta", "param", "source", "track", "wbr"}


class WebDesignError(ValueError):
    pass


class PolicyError(WebDesignError):
    """رفض سياسة: تخفٍّ/كابتشا/تجاوز حماية/robots/شروط."""


# ---------------------------------------------------------------- DOM
class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "text_parts")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag = tag
        self.attrs = dict(attrs or {})
        self.children = []
        self.parent = parent
        self.text_parts = []

    def text(self):
        parts = list(self.text_parts)
        for child in self.children:
            if child.tag not in ("script", "style"):
                parts.append(child.text())
        return _clean(" ".join(parts))

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


class _DomParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("[document]")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in _VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs, self.stack[-1]))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if data.strip():
            self.stack[-1].text_parts.append(data)


def parse_html(html):
    if not isinstance(html, str) or not html.strip():
        raise WebDesignError("HTML فارغ — مرّر نصًا محليًا/مجلوبًا مسبقًا")
    parser = _DomParser()
    parser.feed(html)
    parser.close()
    return parser.root


def _clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


# ------------------------------------------------------------- ألوان
def parse_color(value):
    """لون CSS → (r,g,b,alpha) أو None إن لم يُفهم."""
    text = str(value or "").strip().lower()
    if text in _NAMED_COLORS:
        rgb = _NAMED_COLORS[text]
        return None if rgb is None else rgb + (1.0,)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", text)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 4:
            h = "".join(c * 2 for c in h)
        if len(h) in (6, 8):
            alpha = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
            return (int(h[0:2], 16), int(h[2:4], 16),
                    int(h[4:6], 16), alpha)
        return None
    m = re.fullmatch(r"rgba?\(([^)]+)\)", text)
    if m:
        parts = [p.strip() for p in m.group(1).replace("/", ",").split(",")]
        if len(parts) in (3, 4):
            try:
                rgb = tuple(
                    round(float(p[:-1]) * 2.55) if p.endswith("%")
                    else int(float(p)) for p in parts[:3])
                alpha = float(parts[3].rstrip("%")) / (
                    100.0 if parts[3].endswith("%") else 1.0) \
                    if len(parts) == 4 else 1.0
            except ValueError:
                return None
            if all(0 <= c <= 255 for c in rgb):
                return rgb + (max(0.0, min(1.0, alpha)),)
    return None


def _luminance(rgb):
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    """نسبة تباين WCAG محسوبة بين لونين (نص CSS أو tuple)."""
    fg_c = parse_color(fg) if isinstance(fg, str) else fg
    bg_c = parse_color(bg) if isinstance(bg, str) else bg
    if not fg_c or not bg_c:
        raise WebDesignError("لون غير مفهوم: %r / %r" % (fg, bg))
    if fg_c[3] < 1.0:  # تركيب الشفافية فوق الخلفية
        a = fg_c[3]
        fg_c = tuple(round(fg_c[i] * a + bg_c[i] * (1 - a))
                     for i in range(3)) + (1.0,)
    l1, l2 = _luminance(fg_c), _luminance(bg_c)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def check_contrast(fg, bg, font_px=None, bold=False):
    ratio = contrast_ratio(fg, bg)
    large = bool(font_px and (font_px >= LARGE_TEXT_PX
                              or (bold and font_px >= 18.66)))
    required = MIN_CONTRAST_LARGE if large else MIN_CONTRAST
    return {"fg": fg, "bg": bg, "ratio": ratio, "required": required,
            "large_text": large, "ok": ratio >= required,
            "verdict_ar": "تباين كافٍ %.2f:1 (المطلوب %.1f:1)"
                          % (ratio, required) if ratio >= required else
                          "تباين ضعيف %.2f:1 (المطلوب %.1f:1 على الأقل)"
                          % (ratio, required)}


# ---------------------------------------------------------------- CSS
def parse_css(css):
    """CSS → [(selector, {prop: value})] بلا مكتبات."""
    text = re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)
    rules = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text):
        selector = _clean(selector)
        if not selector or selector.startswith("@"):
            continue
        decls = {}
        for part in body.split(";"):
            if ":" in part:
                prop, value = part.split(":", 1)
                decls[prop.strip().lower()] = value.strip()
        if decls:
            rules.append((selector, decls))
    return rules


def _px(value, root_px=16.0):
    m = re.fullmatch(r"([\d.]+)\s*(px|pt|rem|em|%)?", str(value).strip())
    if not m:
        return None
    num, unit = float(m.group(1)), m.group(2) or "px"
    return {"px": num, "pt": num * 96 / 72, "rem": num * root_px,
            "em": num * root_px, "%": num * root_px / 100}[unit]


def _finding(code, severity, message, evidence, fix):
    return {"code": code, "severity": severity, "message_ar": message,
            "evidence": evidence, "fix_ar": fix}


_PHYSICAL = {
    "margin-left": "margin-inline-start", "margin-right": "margin-inline-end",
    "padding-left": "padding-inline-start",
    "padding-right": "padding-inline-end",
    "left": "inset-inline-start", "right": "inset-inline-end",
    "border-left": "border-inline-start",
    "border-right": "border-inline-end",
}
_INTERACTIVE = re.compile(
    r"(^|[\s,>+~])(button|a|input|select|textarea)([\s,>+~.:#\[]|$)"
    r"|\[role\s*=\s*['\"]?button|\.(btn|button)\b", re.I)


def audit_html(html, css="", min_font_px=MIN_FONT_PX,
               touch_px=TOUCH_MIN_PX):
    """تدقيق محلي كامل: ملاحظات مقاسة + نتيجة 0..100 محسوبة."""
    root = parse_html(html)
    style_text = "\n".join(
        "".join(n.text_parts) for n in root.walk() if n.tag == "style")
    all_css = (style_text + "\n" + (css or "")).strip()
    rules = parse_css(all_css)
    findings = []
    html_node = next((n for n in root.walk() if n.tag == "html"), None)
    lang = (html_node.attrs.get("lang") or "") if html_node else ""
    direction = (html_node.attrs.get("dir") or "").lower() \
        if html_node else ""
    lang_base = lang.lower().split("-")[0]
    rtl_expected = lang_base in RTL_LANGS
    if not lang:
        findings.append(_finding(
            "lang-missing", "error", "لا سمة lang على <html>",
            "<html>", "أضف lang=\"ar\" (أو لغة الصفحة) لقارئات الشاشة"))
    if rtl_expected and direction != "rtl":
        findings.append(_finding(
            "rtl-dir", "error",
            "لغة RTL ‏(%s) بلا dir=\"rtl\"" % lang,
            "dir=%r" % (direction or "—"),
            "أضف dir=\"rtl\" على <html>"))
    if direction == "rtl" and not lang:
        findings.append(_finding(
            "rtl-lang", "warn", "dir=\"rtl\" بلا lang يحدد اللغة",
            "<html dir=rtl>", "أضف lang مع dir دائمًا"))
    metas = [n for n in root.walk() if n.tag == "meta"]
    if not any((m.attrs.get("name") or "").lower() == "viewport"
               for m in metas):
        findings.append(_finding(
            "viewport", "warn", "لا meta viewport — العرض على الهاتف مكسور",
            "head", "أضف viewport بعرض الجهاز"))
    if not any(n.tag == "title" and n.text() for n in root.walk()):
        findings.append(_finding(
            "title", "warn", "لا <title> نصي", "head",
            "عنوان صفحة وصفي قصير"))
    for img in (n for n in root.walk() if n.tag == "img"):
        if "alt" not in img.attrs:
            findings.append(_finding(
                "img-alt", "error", "صورة بلا alt",
                "src=%s" % (img.attrs.get("src") or "?")[:60],
                "alt وصفي، أو alt=\"\" للزخرفية فقط"))
    levels = [int(n.tag[1]) for n in root.walk()
              if re.fullmatch(r"h[1-6]", n.tag)]
    for prev, cur in zip(levels, levels[1:]):
        if cur > prev + 1:
            findings.append(_finding(
                "heading-skip", "warn",
                "قفزة عناوين h%d ثم h%d" % (prev, cur),
                "h%d>h%d" % (prev, cur), "تسلسل عناوين بلا قفزات"))
    # خلفية الجسم مرجع افتراضي معلن لأزواج بلا خلفية صريحة
    body_bg = None
    for selector, decls in rules:
        if selector == "body":
            body_bg = decls.get("background-color") or decls.get("background")
    contrast_rows = []

    def audit_pair(where, decls):
        fg = decls.get("color")
        bg = decls.get("background-color") or decls.get("background")
        assumed = False
        if fg and not bg and body_bg:
            bg, assumed = body_bg, True
        if not fg or not bg or not parse_color(fg) or not parse_color(bg):
            return
        font_px = _px(decls.get("font-size", "")) \
            if decls.get("font-size") else None
        bold = str(decls.get("font-weight", "")).lower() in (
            "bold", "bolder", "600", "700", "800", "900")
        row = check_contrast(fg, bg, font_px, bold)
        row.update({"where": where, "assumed_bg": assumed})
        contrast_rows.append(row)
        if not row["ok"]:
            findings.append(_finding(
                "contrast", "error", row["verdict_ar"],
                "%s: %s على %s%s" % (where, fg, bg,
                                      " (خلفية الجسم مفترضة)"
                                      if assumed else ""),
                "غمّق النص أو فتّح الخلفية حتى %.1f:1"
                % row["required"]))

    def audit_sizes(where, decls, interactive):
        if decls.get("font-size"):
            px = _px(decls["font-size"])
            if px is not None and px < min_font_px:
                findings.append(_finding(
                    "font-small",
                    "error" if px < 12 else "warn",
                    "خط %.1fpx أصغر من حد المقروئية %.0fpx"
                    % (px, min_font_px),
                    "%s font-size:%s" % (where, decls["font-size"]),
                    "ارفع خط الجسم إلى 16px على الأقل للعربية"))
        if interactive:
            for dim in ("width", "height", "min-width", "min-height"):
                if decls.get(dim):
                    px = _px(decls[dim])
                    if px is not None and px < touch_px:
                        findings.append(_finding(
                            "touch-small",
                            "error" if px < TOUCH_HARD_PX else "warn",
                            "هدف لمس %s=%.0fpx أصغر من %.0fpx"
                            % (dim, px, touch_px),
                            "%s %s:%s" % (where, dim, decls[dim]),
                            "كبّر منطقة اللمس إلى 44×44px على الأقل"))

    for selector, decls in rules:
        audit_pair(selector, decls)
        audit_sizes(selector, decls, bool(_INTERACTIVE.search(selector)))
        if rtl_expected or direction == "rtl":
            for prop, logical in _PHYSICAL.items():
                if prop in decls:
                    findings.append(_finding(
                        "rtl-physical", "warn",
                        "خاصية فيزيائية %s في سياق RTL" % prop,
                        "%s { %s: %s }" % (selector, prop, decls[prop]),
                        "استخدم %s المنطقية" % logical))
            if decls.get("text-align", "").lower() in ("left", "right"):
                findings.append(_finding(
                    "rtl-align", "warn",
                    "text-align:%s في سياق RTL" % decls["text-align"],
                    selector, "استخدم start/end بدل left/right"))
        if decls.get("outline", "").lower() in ("none", "0") \
                and ":focus" in selector:
            findings.append(_finding(
                "focus-outline", "error",
                "إلغاء outline عند التركيز بلا بديل ظاهر", selector,
                "أبقِ مؤشر تركيز مرئيًا للوحة المفاتيح"))
    for node in root.walk():
        style = node.attrs.get("style")
        if style:
            decls = dict(
                (p.split(":", 1)[0].strip().lower(),
                 p.split(":", 1)[1].strip())
                for p in style.split(";") if ":" in p)
            where = "<%s style>" % node.tag
            audit_pair(where, decls)
            audit_sizes(where, decls, node.tag in (
                "button", "a", "input", "select", "textarea"))
    if re.search(r"animation|transition", all_css) \
            and "prefers-reduced-motion" not in all_css:
        findings.append(_finding(
            "reduced-motion", "warn",
            "حركة/انتقالات بلا prefers-reduced-motion", "CSS",
            "أضف استعلام تقليل الحركة لمن يطلبها"))
    errors = sum(1 for f in findings if f["severity"] == "error")
    warns = len(findings) - errors
    score = max(0, 100 - 15 * errors - 5 * warns)
    return {
        "score": score, "passed": errors == 0,
        "verdict_ar": "سليم بلا أخطاء" if errors == 0 else
                      "%d خطأ يجب إصلاحه قبل التسليم" % errors,
        "lang": lang, "dir": direction, "rtl_expected": rtl_expected,
        "contrast": contrast_rows, "findings": findings,
        "counts": {"errors": errors, "warnings": warns,
                   "contrast_pairs": len(contrast_rows)},
    }


# ------------------------------------------------------------ محددات
def _split_selector(selector):
    """محدد → [(combinator, compound)] مع احترام الأقواس والاقتباس."""
    parts, buf, depth, quote, comb = [], "", 0, "", None
    i = 0
    text = selector.strip()
    while i < len(text):
        ch = text[i]
        if quote:
            buf += ch
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote, buf = ch, buf + ch
        elif ch == "[":
            depth, buf = depth + 1, buf + ch
        elif ch == "]":
            depth, buf = depth - 1, buf + ch
        elif depth == 0 and ch == ">":
            if buf.strip():
                parts.append((comb, buf.strip()))
            buf, comb = "", ">"
        elif depth == 0 and ch.isspace():
            if buf.strip():
                parts.append((comb, buf.strip()))
                buf, comb = "", " "
        else:
            buf += ch
        i += 1
    if buf.strip():
        parts.append((comb, buf.strip()))
    if not parts:
        raise WebDesignError("محدد فارغ")
    return parts


def _parse_compound(compound):
    """تفكيك مركّب والتحقق منه مسبقًا — غير المدعوم يفشل صراحة."""
    rest = compound
    tag = None
    m = re.match(r"^(\*|[a-zA-Z][\w-]*)", rest)
    if m:
        tag = m.group(1).lower()
        rest = rest[m.end():]
    pieces = re.findall(
        r"([.#])([\w-]+)|\[\s*([\w-]+)\s*(?:([*^$]?=)\s*"
        r"['\"]?([^'\]\"]*)['\"]?)?\s*\]", rest)
    leftover = re.sub(
        r"[.#][\w-]+|\[\s*[\w-]+\s*(?:[*^$]?=\s*['\"]?[^'\]\"]*['\"]?)?\s*\]",
        "", rest)
    if leftover.strip():
        raise WebDesignError(
            "جزء محدد غير مدعوم: %r (المدعوم: وسم/.صنف/#معرّف/[سمة])"
            % compound)
    return tag, pieces


def _match_compound(node, compound):
    tag, pieces = compound if isinstance(compound, tuple) \
        else _parse_compound(compound)
    if tag and tag != "*" and node.tag != tag:
        return False
    for kind, name, attr, oper, value in pieces:
        if kind == ".":
            if name not in (node.attrs.get("class") or "").split():
                return False
        elif kind == "#":
            if node.attrs.get("id") != name:
                return False
        else:
            if attr not in node.attrs:
                return False
            if oper:
                actual = node.attrs.get(attr) or ""
                if oper == "=" and actual != value:
                    return False
                if oper == "*=" and value not in actual:
                    return False
                if oper == "^=" and not actual.startswith(value):
                    return False
                if oper == "$=" and not actual.endswith(value):
                    return False
    return True


def _match_chain(node, parts, idx):
    comb, compound = parts[idx]
    if not _match_compound(node, compound):
        return False
    if idx == 0:
        return True
    if comb == ">":
        parent = node.parent
        return bool(parent and parent.tag != "[document]"
                    and _match_chain(parent, parts, idx - 1))
    ancestor = node.parent
    while ancestor and ancestor.tag != "[document]":
        if _match_chain(ancestor, parts, idx - 1):
            return True
        ancestor = ancestor.parent
    return False


def select(root, selector):
    """كل العقد المطابقة لمحدد CSS مصغّر (فواصل = بدائل)."""
    found, seen = [], set()
    for group in _split_groups(selector):
        parts = [(comb, _parse_compound(compound))
                 for comb, compound in _split_selector(group)]
        for node in root.walk():
            if node.tag == "[document]" or id(node) in seen:
                continue
            if _match_chain(node, parts, len(parts) - 1):
                seen.add(id(node))
                found.append(node)
    return found


def _split_groups(selector):
    groups, buf, depth, quote = [], "", 0, ""
    for ch in selector:
        if quote:
            buf += ch
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote, buf = ch, buf + ch
        elif ch == "[":
            depth, buf = depth + 1, buf + ch
        elif ch == "]":
            depth, buf = depth - 1, buf + ch
        elif ch == "," and depth == 0:
            groups.append(buf)
            buf = ""
        else:
            buf += ch
    groups.append(buf)
    groups = [g.strip() for g in groups if g.strip()]
    if not groups:
        raise WebDesignError("محدد فارغ")
    return groups


# -------------------------------------------------------------- سياسة
def reject_forbidden(options):
    """أي خيار تخفٍّ/كابتشا/تجاوز مفعّل يُرفض بالاسم — فشل مغلق."""
    for key, value in (options or {}).items():
        norm = str(key).strip().lower().replace("-", "_")
        if norm in FORBIDDEN_OPTIONS and value not in (
                None, False, "", 0, [], {}):
            raise PolicyError(
                "مرفوض صراحة: %s — الاستخراج هنا عام ومحلي فقط، "
                "بلا تخفٍّ ولا حل كابتشا ولا تجاوز حماية"
                % FORBIDDEN_OPTIONS[norm])
    return True


def parse_robots(text):
    """robots.txt → {agent: {allow:[], disallow:[], crawl_delay}}."""
    groups, agents, rules = {}, [], None
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = (p.strip() for p in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if rules is not None and rules["_started"]:
                agents, rules = [], None
            agents.append(value.lower())
            rules = groups.setdefault(
                value.lower(),
                {"allow": [], "disallow": [], "crawl_delay": None,
                 "_started": False})
        elif rules is not None and key in ("allow", "disallow"):
            rules["_started"] = True
            if value:
                rules[key].append(value)
        elif rules is not None and key == "crawl-delay":
            rules["_started"] = True
            try:
                rules["crawl_delay"] = float(value)
            except ValueError:
                pass
    for group in groups.values():
        group.pop("_started", None)
    return groups


def _robots_match(pattern, path):
    regex = "^" + re.escape(pattern).replace(r"\*", ".*")
    if regex.endswith(r"\$"):
        regex = regex[:-2] + "$"
    return re.match(regex, path) is not None


def robots_allows(robots_text, url, agent="*"):
    """حكم robots: أطول قاعدة مطابقة تفوز، والتعادل لصالح Allow."""
    groups = parse_robots(robots_text)
    group = groups.get(str(agent).lower()) or groups.get("*")
    parsed = urlparse(url)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    result = {"allowed": True, "rule": None, "crawl_delay": None,
              "path": path,
              "verdict_ar": "لا قاعدة تمنع هذا المسار"}
    if not group:
        return result
    result["crawl_delay"] = group["crawl_delay"]
    best_len, best_allow, best_rule = -1, True, None
    for allow, patterns in ((True, group["allow"]),
                            (False, group["disallow"])):
        for pattern in patterns:
            if _robots_match(pattern, path) and (
                    len(pattern) > best_len
                    or (len(pattern) == best_len and allow)):
                best_len, best_allow, best_rule = len(pattern), allow, pattern
    if best_rule is not None:
        result.update({
            "allowed": best_allow,
            "rule": ("Allow: " if best_allow else "Disallow: ") + best_rule,
            "verdict_ar": "مسموح بقاعدة %s" % best_rule if best_allow
                          else "ممنوع بـrobots.txt: Disallow: %s" % best_rule})
    return result


def check_policy(source_url=None, robots_text=None, terms_ack=False,
                 agent="*", **options):
    """بوابة قبل الاستخراج: خيارات ممنوعة/شروط/robots — أو رفض."""
    reject_forbidden(options)
    if source_url:
        if urlparse(source_url).scheme not in ("http", "https"):
            raise PolicyError("رابط مصدر غير ويب: %r" % source_url)
        if not terms_ack:
            raise PolicyError(
                "لا استخراج من %s بلا إقرار أن شروط الموقع تسمح "
                "(terms_ack=True بعد قراءتها)" % source_url)
        if robots_text is not None:
            verdict = robots_allows(robots_text, source_url, agent)
            if not verdict["allowed"]:
                raise PolicyError(verdict["verdict_ar"]
                                  + " — يُحترم ولا يُتجاوز")
            return {"allowed": True, "robots": verdict,
                    "verdict_ar": "مسموح: شروط مُقرة وrobots لا يمنع"}
    return {"allowed": True, "robots": None,
            "verdict_ar": "HTML محلي بلا مصدر ويب — لا بوابة شبكة"}


def _reject_challenge(html):
    lowered = html.lower()
    for marker in _CHALLENGE_MARKERS:
        if marker in lowered:
            raise PolicyError(
                "صفحة تحدٍّ/كابتشا (%s) — مرفوض حلّها أو تجاوزها؛ "
                "افتحها بنفسك في متصفحك إن كان لك حق الوصول" % marker)


# ------------------------------------------------------------ استخراج
def _field_values(root, selector):
    """قيم محدد واحد: CSS أو text: أو regex:، مع ::attr/::text."""
    selector = selector.strip()
    if selector.startswith("text:"):
        needle = selector[5:].strip().lower()
        hits = [n for n in root.walk()
                if n.tag not in ("[document]", "script", "style")
                and needle in n.text().lower()
                and not any(needle in c.text().lower()
                            for c in n.children
                            if c.tag not in ("script", "style"))]
        return [n.text() for n in hits if n.text()]
    if selector.startswith("regex:"):
        pattern = selector[6:].strip()
        try:
            return [_clean(m) for m in
                    re.findall(pattern, root.text()) if _clean(m)]
        except re.error as exc:
            raise WebDesignError("regex تالف %r: %s" % (pattern, exc))
    attr = None
    m = re.search(r"::attr\(([\w-]+)\)\s*$", selector)
    if m:
        attr, selector = m.group(1), selector[:m.start()].strip()
    elif selector.endswith("::text"):
        selector = selector[:-6].strip()
    values = []
    for node in select(root, selector):
        value = _clean(node.attrs.get(attr)) if attr else node.text()
        if value:
            values.append(value)
    return values


def extract(html, fields, source_url=None, robots_text=None,
            terms_ack=False, agent="*", **options):
    """استخراج مرن: كل حقل سلسلة محددات احتياطية، أول فائز يُسجَّل.

    fields: {اسم: [محدد، احتياطي...]} أو {اسم: {selectors, many,
    required, regex}}. لا شبكة: HTML مُمرَّر جاهزًا فقط.
    """
    policy = check_policy(source_url, robots_text, terms_ack,
                          agent=agent, **options)
    _reject_challenge(html if isinstance(html, str) else "")
    root = parse_html(html)
    if not fields:
        raise WebDesignError("حقل واحد على الأقل للاستخراج")
    out = {}
    for name, spec in fields.items():
        if isinstance(spec, str):
            spec = {"selectors": [spec]}
        elif isinstance(spec, (list, tuple)):
            spec = {"selectors": list(spec)}
        selectors = spec.get("selectors") or []
        if not selectors:
            raise WebDesignError("حقل %r بلا محددات" % name)
        attempts, values, used = [], [], None
        for selector in selectors:
            found = _field_values(root, selector)
            attempts.append({"selector": selector, "hits": len(found)})
            if found:
                values, used = found, selector
                break
        if spec.get("regex") and values:
            pattern = re.compile(spec["regex"])
            cleaned = []
            for value in values:
                m = pattern.search(value)
                if m:
                    cleaned.append(_clean(m.group(1) if m.groups()
                                          else m.group(0)))
            values = [v for v in cleaned if v]
        if not values and spec.get("required"):
            raise WebDesignError(
                "حقل مطلوب %r لم يطابق أي محدد: %s"
                % (name, " | ".join(selectors)))
        out[name] = {
            "value": values if spec.get("many") else
                     (values[0] if values else None),
            "selector_used": used, "attempts": attempts,
            "found": bool(values),
        }
    return {"fields": out, "policy_ar": policy["verdict_ar"],
            "source_url": source_url}


def extract_links(html, base_url="", same_domain=False):
    """روابط نظيفة بلا تكرار من HTML محلي (بلا جلب)."""
    _reject_challenge(html if isinstance(html, str) else "")
    root = parse_html(html)
    base_host = urlparse(base_url).netloc.lower()
    links, seen = [], set()
    for node in root.walk():
        if node.tag != "a":
            continue
        href = (node.attrs.get("href") or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:",
                                         "tel:")):
            continue
        url = urljoin(base_url, href) if base_url else href
        if same_domain and base_host \
                and urlparse(url).netloc.lower() != base_host:
            continue
        if url not in seen:
            seen.add(url)
            links.append({"url": url, "text": node.text()})
    return links


# ---------------------------------------------------------------- CLI
def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _parse_fields(items):
    fields = {}
    for item in items or []:
        if "=" not in item:
            raise WebDesignError("حقل بصيغة اسم=محدد|احتياطي: %r" % item)
        name, chain = item.split("=", 1)
        selectors = [s.strip() for s in chain.split("|") if s.strip()]
        if not name.strip() or not selectors:
            raise WebDesignError("حقل بصيغة اسم=محدد|احتياطي: %r" % item)
        fields[name.strip()] = selectors
    return fields


def _emit(result, human, as_json):
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
          if as_json else human)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="web-design-kit",
        description="تدقيق تصميم/إمكانية وصول محلي واستخراج ويب عام "
                    "مرن من HTML جاهز — بلا شبكة وبلا تخفٍّ ولا كابتشا")
    sub = ap.add_subparsers(dest="action")
    p = sub.add_parser("audit", help="تدقيق HTML/CSS محليين")
    p.add_argument("--html", required=True, help="ملف HTML محلي")
    p.add_argument("--css", default="", help="ملف CSS إضافي")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("contrast", help="نسبة تباين لونين محسوبة")
    p.add_argument("--fg", required=True, help="لون النص #rrggbb")
    p.add_argument("--bg", required=True, help="لون الخلفية")
    p.add_argument("--font-px", type=float, default=None)
    p.add_argument("--bold", action="store_true")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("extract",
                       help="استخراج بمحددات احتياطية من HTML محلي")
    p.add_argument("--html", required=True)
    p.add_argument("--field", action="append", default=[],
                   help="اسم=محدد|احتياطي — يكرر")
    p.add_argument("--url", default="",
                   help="رابط المصدر الذي جُلب منه الملف مسبقًا")
    p.add_argument("--robots", default="",
                   help="ملف robots.txt محلي يُحترم")
    p.add_argument("--terms-ack", action="store_true",
                   help="أقرّ أن شروط الموقع تسمح بهذا الاستخراج")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("robots", help="هل يسمح robots.txt بهذا الرابط؟")
    p.add_argument("--robots", required=True, help="ملف robots.txt محلي")
    p.add_argument("--url", required=True)
    p.add_argument("--agent", default="*")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not args.action:
        ap.print_help()
        return 2
    try:
        if args.action == "contrast":
            result = check_contrast(args.fg, args.bg,
                                    args.font_px, args.bold)
            _emit(result, result["verdict_ar"], args.json)
            return 0 if result["ok"] else 1
        if args.action == "audit":
            result = audit_html(_read(args.html),
                                _read(args.css) if args.css else "")
            lines = ["النتيجة %d/100 — %s"
                     % (result["score"], result["verdict_ar"])]
            for f in result["findings"]:
                lines.append("  [%s] %s (%s) — الإصلاح: %s"
                             % ("خطأ" if f["severity"] == "error"
                                else "تنبيه", f["message_ar"],
                                f["evidence"], f["fix_ar"]))
            _emit(result, "\n".join(lines), args.json)
            return 0 if result["passed"] else 1
        if args.action == "robots":
            result = robots_allows(_read(args.robots), args.url,
                                   args.agent)
            _emit(result, result["verdict_ar"], args.json)
            return 0 if result["allowed"] else 1
        result = extract(
            _read(args.html), _parse_fields(args.field),
            source_url=args.url or None,
            robots_text=_read(args.robots) if args.robots else None,
            terms_ack=args.terms_ack)
        lines = [result["policy_ar"]]
        for name, row in result["fields"].items():
            lines.append("  %s: %s (بمحدد %s)"
                         % (name, row["value"],
                            row["selector_used"] or "لا شيء"))
        _emit(result, "\n".join(lines), args.json)
        return 0
    except (WebDesignError, OSError) as exc:
        print("خطأ: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
