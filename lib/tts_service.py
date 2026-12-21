#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""خدمة TTS محلية بصوت Piper — النمط 6 من مسح Mimvox.

المسح (``~/workspace/studio-work/mimvox-survey/REPORT-AR.md`` §الأنماط
بند 6): واجهة HTTP محلية متوافقة مع OpenAI (``POST
/v1/audio/speech``) + خادم MCP، حتى تستخدم برامج ومساعدات أخرى
صوت الاستوديو بلا سحابة وبلا حساب.

بايثون خالص (المكتبة القياسية فقط — ``http.server`` + ``json`` —
بلا اعتماديات جديدة)، من الصفر. التوليف نفسه عبر
``lib.long_narration.synthesize_long`` — أي عبر ثنائي Piper
نفسه (``~/.local/bin/piper``) والموديل نفسه
(``ar_JO-kareem-medium``) اللذين يستخدمهما الاستوديو أصلًا؛
فلا محرك جديد ولا صوت جديد، والراوي الافتراضي Piper دائمًا.

نقلان فوق دالة توليف واحدة (``synthesize_speech``):
1. HTTP: ``ThreadingHTTPServer`` مربوط على ``127.0.0.1`` فقط
   (loopback — أي ربط غير محلي يرفضه ``serve`` بـValueError).
   ``POST /v1/audio/speech`` بجسم JSON متوافق مع OpenAI:
   ``{"input": "...", "model": "piper"|"tts-1", "voice":
   "piper"|"kareem", "response_format": "wav"|"mp3", "speed":
   0.5–2.0}`` — و``GET /health`` لفحص الحياة. الصيغة
   الافتراضية wav (مخرج Piper الأصلي)؛ وmp3 تحويل بـffmpeg
   (أداة الاستوديو الموجودة أصلًا).
2. MCP: حلقة JSON-RPC 2.0 على stdin/stdout (stdio) بأداة
   واحدة ``speak`` — تكتب WAV في مجلد مؤقت/محدد وتعيد مساره
   ومدته نصًا (لا تُضمَّن بايتات الصوت في JSON).

حدود موثّقة (ليست خدمة إنتاج):
- بلا مصادقة — لأن الربط loopback فقط؛ فلا تُعرَّض على شبكة.
- حد الإدخال 2000 حرف للطلب الواحد (نص أطول يُقسَّم من العميل
  أو يُركَّب عبر أمر السرد الطويل في studio.py)؛ وجسم HTTP
  الأقصى 64KB.
- صوت واحد فقط (Piper) ولغتان (ar افتراضيًا، en بموديل
  en_US-ryan-medium — ترخيصه CC BY-NC-SA 4.0 غير تجاري،
  انظر ``docs/voices.md``).
- طلب واحد يُركَّب في كل لحظة لكل خيط؛ والخادم متعدد الخيوط
  (ThreadingHTTPServer) لكن Piper نفسه عملية فرعية لكل طلب.
- الأخطاء كلها عربية (رسائل ``LongNarrationError`` نفسها +
  رسائل تحقق هذا الملف)؛ وأخطاء HTTP بجسم OpenAI الشكل
  ``{"error": {"message", "type", "code"}}``.
"""
import json
import os
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from lib.long_narration import LongNarrationError, synthesize_long

__all__ = [
    "MAX_BODY_BYTES",
    "MAX_INPUT_CHARS",
    "MCP_PROTOCOL_VERSION",
    "TtsServiceError",
    "create_server",
    "main",
    "run_mcp",
    "serve",
    "synthesize_speech",
]

#: أقصى حروف نص في طلب توليف واحد.
MAX_INPUT_CHARS = 2000
#: أقصى بايتات جسم طلب HTTP.
MAX_BODY_BYTES = 65536
#: سرعة atempo المسموحة (حدّ ffmpeg نفسه في long_narration).
MIN_SPEED = 0.5
MAX_SPEED = 2.0
#: نسخة بروتوكول MCP المعلنة في initialize.
MCP_PROTOCOL_VERSION = "2024-11-05"
#: الأصوات/الموديلات المقبولة (أسماء OpenAI المقبولة كبدائل).
ACCEPTED_MODELS = ("piper", "tts-1")
ACCEPTED_VOICES = ("piper", "kareem")
ACCEPTED_FORMATS = ("wav", "mp3")
ACCEPTED_LANGS = ("ar", "en")

#: عناوين loopback الوحيدة المسموح الربط عليها.
_LOOPBACK_HOSTS = ("127.0.0.1", "::1", "localhost")


class TtsServiceError(Exception):
    """خطأ في خدمة TTS (رسالته عربية)."""


# ------------------------------------------------------------------
# التوليف (مشترك بين النقلين)
# ------------------------------------------------------------------
def _validate_speech_args(text, voice, lang, response_format, speed):
    """تحقق من وسائط التوليف؛ يرفع TtsServiceError برسالة عربية."""
    if not isinstance(text, str) or not text.strip():
        raise TtsServiceError("نص الإدخال (input) فارغ أو مفقود")
    if len(text) > MAX_INPUT_CHARS:
        raise TtsServiceError(
            "نص الإدخال أطول من الحد (%d حرفًا؛ وصل %d) — قسّمه "
            "إلى طلبات أصغر" % (MAX_INPUT_CHARS, len(text)))
    if voice not in ACCEPTED_VOICES:
        raise TtsServiceError(
            "صوت غير معروف: %s (المسموح: %s)"
            % (voice, " أو ".join(ACCEPTED_VOICES)))
    if lang not in ACCEPTED_LANGS:
        raise TtsServiceError(
            "لغة غير معروفة: %s (المسموح: ar أو en)" % lang)
    if response_format not in ACCEPTED_FORMATS:
        raise TtsServiceError(
            "صيغة غير معروفة: %s (المسموح: wav أو mp3)"
            % response_format)
    if type(speed) not in (int, float) or isinstance(speed, bool):
        raise TtsServiceError("السرعة (speed) يجب أن تكون رقمًا")
    if not MIN_SPEED <= float(speed) <= MAX_SPEED:
        raise TtsServiceError(
            "السرعة يجب أن تكون بين %s و%s (وصلت: %s)"
            % (MIN_SPEED, MAX_SPEED, speed))


def _convert_to_mp3(wav_path, mp3_path):
    """حوّل WAV إلى MP3 بـffmpeg (أداة الاستوديو الموجودة)."""
    try:
        proc = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", wav_path,
             "-codec:a", "libmp3lame", "-q:a", "4", mp3_path],
            capture_output=True, text=True, errors="replace", timeout=120)
    except FileNotFoundError:
        raise TtsServiceError("أداة ffmpeg غير موجودة — صيغة mp3 "
                              "غير متاحة؛ استخدم wav")
    except subprocess.TimeoutExpired:
        raise TtsServiceError("انتهت مهلة تحويل MP3")
    if proc.returncode != 0:
        raise TtsServiceError(
            "فشل تحويل MP3 (رمز الخروج %d): %s"
            % (proc.returncode,
               (proc.stderr or proc.stdout or "").strip()[-300:]))
    return mp3_path


def synthesize_speech(text, voice="piper", lang="ar",
                      response_format="wav", speed=1.0,
                      work_dir=None):
    """ركّب نصًا بصوت Piper وارجع ملف الصوت ومدته.

    يرجع ``{"path": مسار الملف، "duration": المدة بالثواني،
    "format": "wav"|"mp3", "chunks": عدد المقاطع}``. الملف في
    ``work_dir`` إن أُعطي (وإلا في مجلد مؤقت جديد يملكه المتصل
    — لا يُحذف هنا لأن المتصل يقرأه بعد الإرجاع). يرفع
    ``TtsServiceError`` عند تحقق فاشل، و``LongNarrationError``
    عند فشل Piper نفسه.
    """
    _validate_speech_args(text, voice, lang, response_format, speed)
    tmp = work_dir or tempfile.mkdtemp(prefix="studio-tts-")
    os.makedirs(tmp, exist_ok=True)
    wav_path = os.path.join(tmp, "speech.wav")
    result = synthesize_long(text, wav_path, voice="piper",
                             lang=lang, atempo=float(speed),
                             work_dir=tmp)
    if response_format == "mp3":
        mp3_path = os.path.join(tmp, "speech.mp3")
        _convert_to_mp3(wav_path, mp3_path)
        try:
            os.remove(wav_path)
        except OSError:
            pass
        return {"path": mp3_path, "duration": result["duration"],
                "format": "mp3",
                "chunks": len(result["chunks"])}
    return {"path": wav_path, "duration": result["duration"],
            "format": "wav", "chunks": len(result["chunks"])}


# ------------------------------------------------------------------
# HTTP (متوافق مع OpenAI)
# ------------------------------------------------------------------
def _error_body(message, code="invalid_request_error"):
    return {"error": {"message": message, "type": code, "code": code}}


class _TtsHandler(BaseHTTPRequestHandler):
    """معالج HTTP: POST /v1/audio/speech + GET /health فقط."""
    protocol_version = "HTTP/1.1"
    server_version = "StudioTTS/0.1"
    timeout = 30  # مهلة مقبس ضد slowloris (تدقيق 2026-12-20)

    def log_message(self, fmt, *args):  # noqa: A003 — صمت افتراضي
        sys.stderr.write("tts-service: %s\n" % (fmt % args))

    # -- أدوات رد --------------------------------------------------
    def _send_json(self, status, obj):
        body = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type",
                         "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status, message, code="invalid_request_error"):
        self._send_json(status, _error_body(message, code))

    def _send_audio(self, path, fmt, duration):
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header(
            "Content-Type",
            "audio/wav" if fmt == "wav" else "audio/mpeg")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Audio-Duration", "%.3f" % duration)
        self.end_headers()
        self.wfile.write(data)

    # -- المسارات ---------------------------------------------------
    def do_GET(self):
        if urlsplit(self.path).path == "/health":
            self._send_json(200, {"status": "ok", "voice": "piper",
                                  "model": "ar_JO-kareem-medium"})
            return
        self._send_error(404, "المسار غير موجود: %s" % self.path,
                         code="not_found")

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            self._send_error(400, "ترويسة Content-Length غير صالحة")
            return
        if length <= 0:
            self._send_error(400, "جسم الطلب فارغ")
            return
        if length > MAX_BODY_BYTES:
            # رفض فوري بلا قراءة الجسم (تدقيق 2026-12-20:
            # قراءته كاملة هزمت السقف وعلّقت الخيط).
            self.close_connection = True
            self._send_error(413, "جسم الطلب أكبر من الحد (%d بايت)"
                             % MAX_BODY_BYTES)
            return
        # يُقرأ الجسم أولًا دائمًا — حتى عند 404 — حتى لا يُفسَّر
        # بقاياه كطلب تالٍ على الاتصال نفسه.
        raw = self.rfile.read(length)
        if urlsplit(self.path).path != "/v1/audio/speech":
            self._send_error(404, "المسار غير موجود: %s" % self.path,
                             code="not_found")
            return
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_error(400, "جسم الطلب ليس JSON صالحًا")
            return
        if not isinstance(body, dict):
            self._send_error(400, "جسم الطلب يجب أن يكون كائن JSON")
            return
        model = body.get("model", "piper")
        if model not in ACCEPTED_MODELS:
            self._send_error(
                400, "موديل غير معروف: %s (المسموح: %s)"
                % (model, " أو ".join(ACCEPTED_MODELS)))
            return
        tmp = tempfile.mkdtemp(prefix="studio-tts-req-")
        try:
            result = synthesize_speech(
                body.get("input"),
                voice=body.get("voice", "piper"),
                lang=body.get("lang", "ar"),
                response_format=body.get("response_format", "wav"),
                speed=body.get("speed", 1.0),
                work_dir=tmp)
        except (TtsServiceError, LongNarrationError) as exc:
            self._send_error(400, str(exc))
            return
        except Exception as exc:  # noqa: BLE001 — لا تسريب تفاصيل
            self._send_error(500, "خطأ داخلي في التوليف: %s" % exc,
                             code="internal_error")
            return
        try:
            self._send_audio(result["path"], result["format"],
                             result["duration"])
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    def do_PUT(self):
        self._send_error(405, "الطريقة غير مسموحة على هذا المسار",
                         code="method_not_allowed")

    do_DELETE = do_PUT
    do_PATCH = do_PUT


def create_server(host="127.0.0.1", port=0):
    """أنشئ خادم HTTP (بلا تشغيل) — يرفض أي ربط غير loopback."""
    if host not in _LOOPBACK_HOSTS:
        raise ValueError(
            "خدمة TTS محلية فقط — الربط مسموح على loopback "
            "(127.0.0.1) لا على %s" % host)
    return ThreadingHTTPServer((host, port), _TtsHandler)


def serve(host="127.0.0.1", port=8000):
    """شغّل خدمة HTTP حتى Ctrl-C. يرجع 0 عند الإيقاف الطبيعي."""
    server = create_server(host, port)
    print("خدمة TTS تعمل على http://%s:%d (محلية فقط — Piper)"
          % (host, server.server_address[1]), file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("أُوقفت خدمة TTS.", file=sys.stderr)
    finally:
        server.server_close()
    return 0


# ------------------------------------------------------------------
# MCP (JSON-RPC 2.0 على stdio — أداة speak واحدة)
# ------------------------------------------------------------------
def _speak_tool_spec():
    return {
        "name": "speak",
        "description": "ركّب نصًا عربيًا (أو إنجليزيًا) بصوت "
                       "Piper الراوي (ar_JO-kareem-medium) إلى "
                       "ملف WAV/MP3 محلي ويعيد مساره ومدته.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string",
                         "description": "النص المراد نطقه "
                                        "(حتى 2000 حرف)"},
                "voice": {"type": "string", "enum": ["piper",
                                                     "kareem"],
                          "default": "piper"},
                "lang": {"type": "string", "enum": ["ar", "en"],
                         "default": "ar"},
                "format": {"type": "string",
                           "enum": ["wav", "mp3"], "default": "wav"},
                "speed": {"type": "number", "default": 1.0,
                          "minimum": 0.5, "maximum": 2.0},
                "out_dir": {"type": "string",
                            "description": "مجلد الإخراج "
                                           "(افتراضي: مؤقت)"},
            },
            "required": ["text"],
        },
    }


def _mcp_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _mcp_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id,
            "error": {"code": code, "message": message}}


def handle_mcp_request(req):
    """عالج طلب JSON-RPC واحدًا وارجع الرد (أو None للإشعارات)."""
    if not isinstance(req, dict) or "method" not in req:
        return _mcp_error(req.get("id") if isinstance(req, dict)
                          else None, -32600,
                          "طلب JSON-RPC غير صالح")
    method = req["method"]
    req_id = req.get("id")
    is_notification = "id" not in req
    if method.startswith("notifications/"):
        return None
    if method == "initialize":
        params = req.get("params") or {}
        return _mcp_result(req_id, {
            "protocolVersion": params.get(
                "protocolVersion", MCP_PROTOCOL_VERSION),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "studio-tts",
                           "version": "0.1"}})
    if method == "ping":
        return _mcp_result(req_id, {})
    if method == "tools/list":
        return _mcp_result(req_id, {"tools": [_speak_tool_spec()]})
    if method == "tools/call":
        params = req.get("params") or {}
        if params.get("name") != "speak":
            return _mcp_error(req_id, -32602,
                              "أداة غير معروفة: %s"
                              % params.get("name"))
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            return _mcp_error(req_id, -32602,
                              "وسائط الأداة يجب أن تكون كائنًا")
        out_dir = args.get("out_dir")
        tmp = out_dir or tempfile.mkdtemp(prefix="studio-tts-mcp-")
        try:
            os.makedirs(tmp, exist_ok=True)
            result = synthesize_speech(
                args.get("text"),
                voice=args.get("voice", "piper"),
                lang=args.get("lang", "ar"),
                response_format=args.get("format", "wav"),
                speed=args.get("speed", 1.0),
                work_dir=tmp)
        except (TtsServiceError, LongNarrationError) as exc:
            return _mcp_error(req_id, -32602, str(exc))
        except OSError as exc:
            return _mcp_error(req_id, -32602,
                              "تعذّر إنشاء مجلد الإخراج: %s" % exc)
        text = ("تم التوليف بصوت Piper: %s (المدة %.2f ثانية، "
                "الصيغة %s، %d مقاطع)"
                % (result["path"], result["duration"],
                   result["format"], result["chunks"]))
        return _mcp_result(req_id, {"content": [
            {"type": "text", "text": text}]})
    if is_notification:
        return None
    return _mcp_error(req_id, -32601,
                      "طريقة غير معروفة: %s" % method)


def run_mcp(in_stream=None, out_stream=None):
    """حلقة MCP على stdio: سطر JSON لكل طلب، سطر JSON لكل رد.

    ``in_stream``/``out_stream`` للاختبارات (افتراضيًا stdin/
    stdout). تنتهي عند EOF وترجع 0.
    """
    in_stream = in_stream if in_stream is not None else sys.stdin
    out_stream = out_stream if out_stream is not None else sys.stdout
    for line in in_stream:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            resp = _mcp_error(None, -32700,
                              "سطر الإدخال ليس JSON صالحًا")
            out_stream.write(json.dumps(resp, ensure_ascii=False, allow_nan=False)
                             + "\n")
            out_stream.flush()
            continue
        resp = handle_mcp_request(req)
        if resp is not None:
            out_stream.write(json.dumps(resp, ensure_ascii=False, allow_nan=False)
                             + "\n")
            out_stream.flush()
    return 0


# ------------------------------------------------------------------
# سطر الأوامر
# ------------------------------------------------------------------
def main(argv=None):
    """سطر الأوامر: `serve [--port N] [--host 127.0.0.1]` أو `mcp`.

    يرجع 0 عند النجاح؛ و2 عند ربط غير loopback أو وسائط خاطئة.
    """
    import argparse
    ap = argparse.ArgumentParser(
        description="خدمة TTS محلية بصوت Piper (HTTP + MCP).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("serve", help="شغّل خادم HTTP المحلي")
    p.add_argument("--port", type=int, default=8000,
                   help="المنفذ (افتراضي 8000)")
    p.add_argument("--host", default="127.0.0.1",
                   help="المضيف (loopback فقط — افتراضي 127.0.0.1)")
    sub.add_parser("mcp", help="شغّل خادم MCP على stdio")
    args = ap.parse_args(argv)
    if args.cmd == "mcp":
        return run_mcp()
    try:
        return serve(host=args.host, port=args.port)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
