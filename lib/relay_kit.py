#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدة الترحيل الآمن — ``relay-kit``.

الأنماط (من مسح xsser/agx، 2026-12-14، قراءة ساكنة فقط ومن
الصفر بلا نسخ كود): الأداة نفسها مرفوضة — تمسح كوكيز جلسات
جوجل من المتصفحات وتضاعف الحصة عبر مجمّع ويب، وهذا يتعارض
مع قاعدة الاستوديو (بلا أدوات كوكيز/جلسات على حساب جوجل
الواحد، وبلا التفاف على الحصص). المأخوذ أنماط مشروعة عامة
تصلح لتعريض لوحة/خادم MCP محلي بأمان ولإدارة مهام طويلة:

- توكنات HMAC قصيرة العمر مقيدة النطاق (readonly/write)
  ومربوطة اختياريًا بشبكة CIDR، قابلة للإلغاء بالمعرّف،
  والمفتاح الرئيسي ممنوع في الروابط أبدًا.
- حارس أصل (Origin) ضد CSRF/إعادة ربط DNS + حظر مؤقت
  بعد محاولات فاشلة متكررة (fail2ban بمنطق نقي).
- آلة حالات مهمة غير متزامنة: start/status/needs_approval/
  reply — والرد بعد طلب موافقة لا يمر إلا بتأكيد بشري صريح.
- خطة استطلاع مرحّلة: الاستطلاع المتكرر يذهب لنموذج رخيص
  أو بلا نموذج أصلًا بتراجع أسي، بدل حرق حصة النموذج الرئيسي.
- توسعة ``@file`` محلية فقط بجذور مسموحة وسقف حجم،
  وممنوعة تمامًا في وضع بعيد/MCP.
- دمج آمن في إعداد ``mcpServers`` مع الحفاظ على بقية
  الإعداد وإزالة نظيفة (undo) — معاينة افتراضيًا.
- استخراج كتلة الكود رقم N من رد، وترجمة حقول طلب بين
  بروتوكولات OpenAI/Anthropic/Gemini كجدول تعيين نقي.

لا شبكة ولا تنفيذ أوامر ولا قراءة كوكيز في هذا الملف.
"""
import argparse
import base64
import hashlib
import hmac
import ipaddress
import json
import math
import os
import re
import secrets
import sys
import time

__all__ = [
    "RelayError", "mint_token", "verify_token", "origin_decision",
    "FailBan", "task_transition", "poll_plan", "expand_at_files",
    "merge_mcp_config", "remove_mcp_config", "code_block",
    "translate_request", "main",
]

SCOPES = ("readonly", "write")
MAX_TTL = 24 * 3600


class RelayError(ValueError):
    """خطأ استخدام صريح برسالة عربية."""


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def mint_token(secret, scope="readonly", ttl=1800, cidr=None,
               now=None, jti=None):
    """توكن ``rk1.<payload>.<hmac>`` مقيد النطاق والعمر والشبكة."""
    if not isinstance(secret, str) or not secret:
        raise RelayError("سر التوقيع فارغ — مرّره من متغير بيئة أو ملف")
    if scope not in SCOPES:
        raise RelayError("النطاق يجب أن يكون readonly أو write")
    # bool فرع من int في بايثون: ttl=True كان يمر كثانية واحدة.
    if isinstance(ttl, bool) or type(ttl) not in (int, float) \
            or not math.isfinite(ttl) or not 0 < ttl <= MAX_TTL:
        raise RelayError("العمر بين ثانية و24 ساعة كحد أقصى")
    if cidr:
        ipaddress.ip_network(cidr, strict=False)  # يرفع عند الخطأ
    now = int(time.time() if now is None else now)
    payload = {"scope": scope, "iat": now, "exp": now + ttl,
               "jti": jti or secrets.token_hex(8)}
    if cidr:
        payload["cidr"] = cidr
    body = _b64(json.dumps(payload, sort_keys=True, allow_nan=False).encode())
    sig = hmac.new(secret.encode(), body.encode(),
                   hashlib.sha256).digest()
    return "rk1." + body + "." + _b64(sig), payload


def verify_token(secret, token, need="readonly", client_ip=None,
                 revoked=(), now=None, in_url=False):
    """تحقق كامل: توقيع، عمر، نطاق، شبكة، إلغاء، ومكان التوكن.

    التوكن في رابط مسموح فقط إن كان مقيدًا قصير العمر؛
    المفتاح الرئيسي (السر نفسه) في رابط مرفوض دائمًا.
    سر فارغ/غير نصي مرفوض دائمًا: بلا سر يستطيع أي طرف تزوير
    توكن موقّع بالمفتاح الفارغ نفسه.
    """
    if not isinstance(secret, str) or not secret:
        return {"ok": False, "reason": "سر التوقيع فارغ — التحقق مرفوض"}
    if in_url and token == secret:
        return {"ok": False, "reason": "المفتاح الرئيسي ممنوع في الروابط"}
    parts = (token or "").split(".")
    if len(parts) != 3 or parts[0] != "rk1":
        return {"ok": False, "reason": "صيغة توكن غير معروفة"}
    body, sig = parts[1], parts[2]
    expect = hmac.new(secret.encode(), body.encode(),
                      hashlib.sha256).digest()
    try:
        given = _unb64(sig)
        payload = json.loads(_unb64(body))
    except Exception:
        return {"ok": False, "reason": "توكن تالف"}
    if not hmac.compare_digest(expect, given):
        return {"ok": False, "reason": "توقيع غير صحيح"}
    if not isinstance(payload, dict):
        return {"ok": False, "reason": "توكن تالف"}
    # exp يجب أن يكون عددًا منتهيًا: NaN يجعل مقارنة الانتهاء
    # كاذبة دائمًا (توكن لا ينتهي أبدًا)، وinf/bool/نص مثله.
    exp = payload.get("exp")
    if isinstance(exp, bool) or type(exp) not in (int, float) \
            or not math.isfinite(exp):
        return {"ok": False, "reason": "توكن تالف: exp غير صالح"}
    now = int(time.time() if now is None else now)
    if exp <= now:
        return {"ok": False, "reason": "توكن منتهي العمر"}
    if payload.get("jti") in set(revoked or ()):
        return {"ok": False, "reason": "توكن ملغي"}
    if need == "write" and payload.get("scope") != "write":
        return {"ok": False, "reason": "النطاق readonly لا يكفي للكتابة"}
    cidr = payload.get("cidr")
    if cidr:
        if not client_ip:
            return {"ok": False, "reason": "التوكن مربوط بشبكة ولا IP عميل"}
        if ipaddress.ip_address(client_ip) not in \
                ipaddress.ip_network(cidr, strict=False):
            return {"ok": False, "reason": "IP العميل خارج الشبكة المربوطة"}
    return {"ok": True, "payload": payload}


def origin_decision(origin, allowed_hosts=()):
    """حارس أصل: بلا Origin (عميل غير متصفح) يمر؛ أصل غريب يُرفض."""
    if not origin:
        return {"ok": True, "reason": "بلا Origin — عميل غير متصفح"}
    host = re.sub(r"^https?://", "", origin).split("/")[0]
    host = host.split(":")[0].lower()
    allowed = {h.lower() for h in allowed_hosts} | {
        "localhost", "127.0.0.1"}
    if host in allowed or host.endswith(".ts.net"):
        return {"ok": True, "reason": "أصل مسموح: " + host}
    return {"ok": False, "reason": "أصل غريب مرفوض: " + host}


class FailBan:
    """حظر مؤقت بعد فشل متكرر — منطق نقي بساعة قابلة للحقن."""

    def __init__(self, limit=5, ban_seconds=900):
        self.limit = limit
        self.ban_seconds = ban_seconds
        self._fails = {}
        self._banned_until = {}

    def record_failure(self, ip, now=None):
        now = time.time() if now is None else now
        count = self._fails.get(ip, 0) + 1
        self._fails[ip] = count
        if count >= self.limit:
            self._banned_until[ip] = now + self.ban_seconds
            self._fails[ip] = 0
            return {"banned": True, "until": self._banned_until[ip]}
        return {"banned": False, "fails": count}

    def record_success(self, ip):
        self._fails.pop(ip, None)

    def is_banned(self, ip, now=None):
        now = time.time() if now is None else now
        return self._banned_until.get(ip, 0) > now


_TASK_FLOW = {
    "queued": {"running", "cancelled"},
    "running": {"needs_approval", "done", "failed", "cancelled"},
    "needs_approval": {"running", "cancelled"},
    "done": set(), "failed": set(), "cancelled": set(),
}


def task_transition(state, event, user_confirmed=False):
    """انتقال حالة مهمة؛ الخروج من needs_approval بتأكيد بشري فقط."""
    targets = {"start": "running", "ask": "needs_approval",
               "approve": "running", "finish": "done",
               "fail": "failed", "cancel": "cancelled"}
    if state not in _TASK_FLOW:
        raise RelayError("حالة غير معروفة: " + str(state))
    if event not in targets:
        raise RelayError("حدث غير معروف: " + str(event))
    target = targets[event]
    if state == "needs_approval" and event == "approve" \
            and not user_confirmed:
        raise RelayError(
            "الموافقة تحتاج تأكيدًا بشريًا صريحًا user_confirmed")
    if target not in _TASK_FLOW[state]:
        raise RelayError(
            "انتقال غير مسموح: %s --%s--> %s" % (state, event, target))
    return target


def poll_plan(minutes=30, first_interval=5, max_interval=60,
              main_tokens_per_poll=2000, relay_tokens_per_poll=0):
    """جدول استطلاع بتراجع أسي وتكلفة مقارنة رئيسي/مرحّل.

    الافتراضي: المرحّل بلا نموذج (0 توكن) — الاستطلاع فحص
    حالة لا يحتاج ذكاء؛ النموذج الرئيسي يُستدعى عند النتيجة.
    """
    if minutes <= 0 or first_interval <= 0 or max_interval < first_interval:
        raise RelayError("قيم خطة الاستطلاع غير صالحة")
    horizon = minutes * 60
    schedule, t, interval = [], 0, first_interval
    while t < horizon:
        schedule.append(t)
        t += interval
        interval = min(interval * 2, max_interval)
    polls = len(schedule)
    return {
        "minutes": minutes, "polls": polls, "schedule_seconds": schedule,
        "main_tokens": polls * main_tokens_per_poll,
        "relay_tokens": polls * relay_tokens_per_poll,
        "saved_tokens": polls * (main_tokens_per_poll
                                 - relay_tokens_per_poll),
        "rule": "الاستطلاع للمرحّل الرخيص/بلا نموذج، والرئيسي للنتيجة فقط",
    }


_AT_FILE = re.compile(r"@([\w./\-]+)")


def expand_at_files(text, roots=(".",), remote=False, max_bytes=65536):
    """توسعة @file محليًا فقط داخل جذور مسموحة وبسقف حجم."""
    if remote:
        if _AT_FILE.search(text or ""):
            raise RelayError("توسعة @file ممنوعة في الوضع البعيد/MCP")
        return text
    roots_abs = [os.path.realpath(r) for r in roots]

    def repl(match):
        path = os.path.realpath(match.group(1))
        if not any(path == r or path.startswith(r + os.sep)
                   for r in roots_abs):
            raise RelayError("ملف خارج الجذور المسموحة: " + match.group(1))
        if not os.path.isfile(path):
            raise RelayError("ملف غير موجود: " + match.group(1))
        if os.path.getsize(path) > max_bytes:
            raise RelayError("ملف أكبر من السقف: " + match.group(1))
        with open(path, encoding="utf-8", errors="replace") as fh:
            return "\n```\n" + fh.read() + "\n```\n"

    return _AT_FILE.sub(repl, text or "")


def merge_mcp_config(config, name, entry):
    """دمج خادم MCP مع الحفاظ على بقية الإعداد — بلا تعديل الأصل."""
    if not isinstance(config, dict):
        raise RelayError("الإعداد يجب أن يكون كائن JSON")
    merged = json.loads(json.dumps(config, allow_nan=False))
    servers = merged.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise RelayError("mcpServers ليست كائنًا — لا ألمسها")
    replaced = name in servers
    servers[name] = entry
    return merged, replaced


def remove_mcp_config(config, name):
    """إزالة نظيفة (undo) لخادم MCP أُضيف بالدمج."""
    if not isinstance(config, dict):
        raise RelayError("الإعداد يجب أن يكون كائن JSON")
    cleaned = json.loads(json.dumps(config, allow_nan=False))
    servers = cleaned.get("mcpServers") or {}
    existed = name in servers
    servers.pop(name, None)
    return cleaned, existed


def code_block(text, index=1):
    """كتلة الكود رقم N (من 1) من رد ماركداون."""
    blocks = re.findall(r"```[^\n]*\n(.*?)```", text or "", re.S)
    if not 1 <= index <= len(blocks):
        raise RelayError(
            "لا كتلة رقم %d — الموجود %d" % (index, len(blocks)))
    return blocks[index - 1].rstrip("\n")


# تعيين حقول بين البروتوكولات الثلاثة — جدول نقي بلا شبكة.
_FIELD_MAP = {
    ("openai", "anthropic"): {
        "model": "model", "messages": "messages",
        "max_tokens": "max_tokens", "temperature": "temperature",
        "tools": "tools", "tool_calls": "tool_use",
        "reasoning_content": "thinking"},
    ("anthropic", "openai"): {
        "model": "model", "messages": "messages",
        "max_tokens": "max_tokens", "temperature": "temperature",
        "tools": "tools", "tool_use": "tool_calls",
        "thinking": "reasoning_content"},
    ("openai", "gemini"): {
        "model": "model", "messages": "contents",
        "max_tokens": "maxOutputTokens", "temperature": "temperature",
        "tools": "tools", "tool_calls": "functionCall",
        "reasoning_content": "thought"},
    ("gemini", "openai"): {
        "model": "model", "contents": "messages",
        "maxOutputTokens": "max_tokens", "temperature": "temperature",
        "tools": "tools", "functionCall": "tool_calls",
        "thought": "reasoning_content"},
    ("anthropic", "gemini"): {
        "model": "model", "messages": "contents",
        "max_tokens": "maxOutputTokens", "temperature": "temperature",
        "tools": "tools", "tool_use": "functionCall",
        "thinking": "thought"},
    ("gemini", "anthropic"): {
        "model": "model", "contents": "messages",
        "maxOutputTokens": "max_tokens", "temperature": "temperature",
        "tools": "tools", "functionCall": "tool_use",
        "thought": "thinking"},
}
PROTOCOLS = ("openai", "anthropic", "gemini")


def translate_request(request, source, target):
    """ترجمة أسماء حقول طلب بين بروتوكولين؛ المجهول يمر كما هو
    مع ذكره في ``_unmapped`` حتى لا يضيع بصمت."""
    if source not in PROTOCOLS or target not in PROTOCOLS:
        raise RelayError("بروتوكول غير معروف: %s -> %s" % (source, target))
    if source == target:
        return dict(request), []
    mapping = _FIELD_MAP[(source, target)]
    out, unmapped = {}, []
    for key, value in (request or {}).items():
        if key in mapping:
            out[mapping[key]] = value
        else:
            out[key] = value
            unmapped.append(key)
    return out, unmapped


def _secret(args):
    if getattr(args, "secret_file", None):
        with open(args.secret_file, encoding="utf-8") as fh:
            return fh.read().strip()
    return os.environ.get("QISAS_RELAY_SECRET", "")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="relay-kit",
        description="عدة ترحيل آمن: توكنات مقيدة وحارس أصل وبوابة "
                    "موافقة مهام وخطة استطلاع ودمج إعداد MCP")
    sub = parser.add_subparsers(dest="action", required=True)

    p = sub.add_parser("token-mint", help="إصدار توكن مقيد قصير العمر")
    p.add_argument("--scope", choices=SCOPES, default="readonly")
    p.add_argument("--ttl", type=int, default=1800)
    p.add_argument("--cidr")
    p.add_argument("--secret-file")
    p.add_argument("--json", action="store_true", dest="json_out")

    p = sub.add_parser("token-verify", help="التحقق من توكن")
    p.add_argument("token")
    p.add_argument("--need", choices=SCOPES, default="readonly")
    p.add_argument("--client-ip")
    p.add_argument("--revoked", action="append", default=[])
    p.add_argument("--secret-file")
    p.add_argument("--json", action="store_true", dest="json_out")

    p = sub.add_parser("origin-check", help="حارس أصل ضد CSRF")
    p.add_argument("origin", nargs="?", default="")
    p.add_argument("--allow", action="append", default=[])

    p = sub.add_parser("poll-plan", help="خطة استطلاع مرحّلة بتراجع أسي")
    p.add_argument("--minutes", type=int, default=30)
    p.add_argument("--json", action="store_true", dest="json_out")

    p = sub.add_parser("task-state", help="انتقال حالة مهمة ببوابة موافقة")
    p.add_argument("state")
    p.add_argument("event")
    p.add_argument("--user-confirmed", action="store_true")

    p = sub.add_parser("config-merge",
                       help="دمج خادم MCP في إعداد (معاينة افتراضيًا)")
    p.add_argument("file")
    p.add_argument("--name", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--arg", action="append", default=[])
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true",
                   help="إزالة الخادم بدل إضافته (undo)")

    p = sub.add_parser("code-block", help="استخراج كتلة كود رقم N من ملف")
    p.add_argument("file")
    p.add_argument("--index", type=int, default=1)

    p = sub.add_parser("translate",
                       help="ترجمة حقول طلب بين بروتوكولات النماذج")
    p.add_argument("file", help="ملف JSON للطلب")
    p.add_argument("--from", dest="source", required=True,
                   choices=PROTOCOLS)
    p.add_argument("--to", dest="target", required=True,
                   choices=PROTOCOLS)

    args = parser.parse_args(argv)
    try:
        if args.action == "token-mint":
            token, payload = mint_token(
                _secret(args), scope=args.scope, ttl=args.ttl,
                cidr=args.cidr)
            if args.json_out:
                print(json.dumps({"token": token, "payload": payload},
                                 ensure_ascii=False, allow_nan=False))
            else:
                print(token)
                print("النطاق %s — ينتهي بعد %d ثانية — المعرّف %s"
                      % (payload["scope"], args.ttl, payload["jti"]))
            return 0
        if args.action == "token-verify":
            result = verify_token(
                _secret(args), args.token, need=args.need,
                client_ip=args.client_ip, revoked=args.revoked)
            print(json.dumps(result, ensure_ascii=False, allow_nan=False)
                  if args.json_out else
                  ("صالح ✅" if result["ok"]
                   else "مرفوض ❌ " + result["reason"]))
            return 0 if result["ok"] else 1
        if args.action == "origin-check":
            result = origin_decision(args.origin, args.allow)
            print(("مسموح ✅ " if result["ok"] else "مرفوض ❌ ")
                  + result["reason"])
            return 0 if result["ok"] else 1
        if args.action == "poll-plan":
            plan = poll_plan(minutes=args.minutes)
            if args.json_out:
                print(json.dumps(plan, ensure_ascii=False, allow_nan=False))
            else:
                print("استطلاعات %d في %d دقيقة — رئيسي %d توكن، "
                      "مرحّل %d، موفَّر %d"
                      % (plan["polls"], plan["minutes"],
                         plan["main_tokens"], plan["relay_tokens"],
                         plan["saved_tokens"]))
                print(plan["rule"])
            return 0
        if args.action == "task-state":
            print(task_transition(args.state, args.event,
                                  user_confirmed=args.user_confirmed))
            return 0
        if args.action == "config-merge":
            config = {}
            if os.path.exists(args.file):
                with open(args.file, encoding="utf-8") as fh:
                    config = json.load(fh)
            if args.remove:
                out, changed = remove_mcp_config(config, args.name)
                verb = "أُزيل" if changed else "غير موجود أصلًا"
            else:
                entry = {"command": args.command, "args": args.arg}
                out, replaced = merge_mcp_config(
                    config, args.name, entry)
                verb = "استُبدل" if replaced else "أُضيف"
            if args.write:
                tmp = args.file + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(out, fh, ensure_ascii=False, indent=2, allow_nan=False)
                os.chmod(tmp, 0o600)
                os.replace(tmp, args.file)
                print("%s %s وكُتب %s بصلاحية 600"
                      % (verb, args.name, args.file))
            else:
                print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
                print("معاينة فقط — أضف --write للكتابة")
            return 0
        if args.action == "code-block":
            with open(args.file, encoding="utf-8") as fh:
                print(code_block(fh.read(), args.index))
            return 0
        if args.action == "translate":
            with open(args.file, encoding="utf-8") as fh:
                request = json.load(fh)
            out, unmapped = translate_request(
                request, args.source, args.target)
            print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
            if unmapped:
                print("حقول بلا تعيين مرّت كما هي: "
                      + ", ".join(unmapped), file=sys.stderr)
            return 0
    except RelayError as exc:
        print("خطأ: " + str(exc), file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())


RELAY_TOKEN_RULES = (
    "token_shown_once_stored_hashed",
    "single_owner_adds_revokes_rotates",
    "revocation_does_not_delete_delivered_copy",
    "sync_is_not_backup",
)


def relay_token_rules():
    """قواعد توكن الترحيل الصياغية (23 ديسمبر 2026).

    من رفض AgentRelay كاملًا (التفاف منطقة بتنفيذي غير موقع):
    توكن يُعرض مرة ويُخزن مهشمًا، مالك واحد للإضافة والإلغاء
    والتدوير، الإلغاء لا يمسح نسخة سُلّمت قبله، والمزامنة
    ليست نسخة احتياطية. قواعد داخل الموجود بلا أمر جديد.
    """
    return {"ok": True, "rules": list(RELAY_TOKEN_RULES),
            "region_bypass": False, "unsigned_binary": False}
