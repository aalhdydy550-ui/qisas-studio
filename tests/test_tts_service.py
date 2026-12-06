#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات خدمة TTS المحلية (lib.tts_service) — النمط 6 من مسح
Mimvox (~/workspace/studio-work/mimvox-survey/REPORT-AR.md).

حتمية بلا شبكة خارجية: خادم HTTP حقيقي على منفذ مؤقت
loopback، وMCP عبر StringIO، والتوليف الحقيقي بـPiper في
اختبار حي واحد فقط (يُتخطى إن غاب ثنائي Piper) — وباقي
اختبارات HTTP/MCP ترقّع ``synthesize_speech``.
تعمل بـ `python3 -m unittest tests.test_tts_service -v`
من ~/workspace/studio/.
"""
import http.client
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import threading
import unittest
import wave
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import tts_service as ts
from lib.long_narration import PIPER_BIN

PIPER_AVAILABLE = os.path.isfile(PIPER_BIN)
FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None

_FAKE_RESULT = {"path": None, "duration": 1.25, "format": "wav",
                "chunks": 1}


def _write_tiny_wav(path):
    """ملف WAV صامت قصير (للاختبارات بلا Piper)."""
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\x00\x00" * 2205)


class _LiveServer(unittest.TestCase):
    """خادم HTTP حي على منفذ مؤقت loopback لكل اختبار."""

    def setUp(self):
        self.server = ts.create_server("127.0.0.1", 0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def _post(self, path, body, raw=False):
        conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                          timeout=30)
        if raw:
            data = body.encode("utf-8") if isinstance(body, str) \
                else body
        else:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        conn.request("POST", path, body=data,
                     headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        payload = resp.read()
        conn.close()
        return resp.status, resp.getheaders(), payload

    def _get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                          timeout=10)
        conn.request("GET", path)
        resp = conn.getresponse()
        payload = resp.read()
        conn.close()
        return resp.status, payload


class TestValidation(unittest.TestCase):
    def test_empty_text(self):
        with self.assertRaises(ts.TtsServiceError):
            ts.synthesize_speech("")
        with self.assertRaises(ts.TtsServiceError):
            ts.synthesize_speech("   ")

    def test_too_long_text(self):
        with self.assertRaises(ts.TtsServiceError):
            ts.synthesize_speech("ا" * (ts.MAX_INPUT_CHARS + 1))

    def test_bad_voice_lang_format_speed(self):
        for kwargs in ({"voice": "alloy"},
                       {"lang": "fr"},
                       {"response_format": "opus"},
                       {"speed": 0.1},
                       {"speed": 5.0},
                       {"speed": "fast"}):
            with self.assertRaises(ts.TtsServiceError, msg=kwargs):
                ts.synthesize_speech("السلام عليكم", **kwargs)

    def test_speed_bounds_accepted(self):
        with mock.patch("lib.tts_service.synthesize_long",
                        return_value={"duration": 1.0, "chunks": []}):
            with tempfile.TemporaryDirectory() as tmp:
                r = ts.synthesize_speech("السلام عليكم", speed=2.0,
                                         work_dir=tmp)
                self.assertEqual(r["format"], "wav")


class TestHttp(_LiveServer):
    def test_health(self):
        status, payload = self._get("/health")
        self.assertEqual(status, 200)
        body = json.loads(payload)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["voice"], "piper")

    def test_unknown_path_404(self):
        status, _h, payload = self._post("/v1/audio/other", {})
        self.assertEqual(status, 404)
        self.assertIn("error", json.loads(payload))

    def test_invalid_json_400(self):
        status, _h, payload = self._post("/v1/audio/speech",
                                         "{not json", raw=True)
        self.assertEqual(status, 400)

    def test_missing_input_400(self):
        status, _h, payload = self._post("/v1/audio/speech", {})
        self.assertEqual(status, 400)
        self.assertIn("input", json.loads(payload)["error"]["message"])

    def test_unknown_model_400(self):
        status, _h, _p = self._post("/v1/audio/speech",
                                    {"input": "مرحبا",
                                     "model": "whisper"})
        self.assertEqual(status, 400)

    def test_speech_mocked_returns_wav(self):
        tmp = tempfile.mkdtemp()
        wav = os.path.join(tmp, "speech.wav")
        _write_tiny_wav(wav)
        fake = dict(_FAKE_RESULT, path=wav)
        with mock.patch("lib.tts_service.synthesize_speech",
                        return_value=fake) as m:
            status, headers, payload = self._post(
                "/v1/audio/speech",
                {"input": "السلام عليكم", "model": "tts-1",
                 "voice": "kareem", "response_format": "wav"})
        shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(status, 200)
        self.assertTrue(payload.startswith(b"RIFF"))
        hdrs = dict(headers)
        self.assertEqual(hdrs.get("Content-Type"), "audio/wav")
        self.assertEqual(hdrs.get("X-Audio-Duration"), "1.250")
        m.assert_called_once()

    @unittest.skipUnless(PIPER_AVAILABLE, "ثنائي Piper غير موجود")
    def test_speech_live_piper(self):
        status, headers, payload = self._post(
            "/v1/audio/speech", {"input": "السلام عليكم"})
        self.assertEqual(status, 200)
        self.assertTrue(payload.startswith(b"RIFF"))
        self.assertGreater(len(payload), 1000)


class TestLoopbackOnly(unittest.TestCase):
    def test_non_loopback_rejected(self):
        with self.assertRaises(ValueError):
            ts.create_server("0.0.0.0", 0)
        with self.assertRaises(ValueError):
            ts.create_server("192.168.1.1", 0)

    def test_localhost_accepted(self):
        server = ts.create_server("127.0.0.1", 0)
        server.server_close()


class TestMp3Conversion(unittest.TestCase):
    @unittest.skipUnless(FFMPEG_AVAILABLE, "ffmpeg غير موجود")
    def test_wav_to_mp3(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "a.wav")
            mp3 = os.path.join(tmp, "a.mp3")
            _write_tiny_wav(wav)
            ts._convert_to_mp3(wav, mp3)
            self.assertTrue(os.path.getsize(mp3) > 0)
            with open(mp3, "rb") as f:
                head = f.read(3)
            self.assertIn(head[:2], (b"\xff\xfb", b"ID"))


class TestMcp(unittest.TestCase):
    def _run(self, lines, patch_synth=True):
        inp = io.StringIO("".join(lines))
        out = io.StringIO()
        fake = dict(_FAKE_RESULT)

        def _fake(text, **kwargs):
            tmp = kwargs.get("work_dir")
            path = os.path.join(tmp or tempfile.gettempdir(),
                                "speech.wav")
            _write_tiny_wav(path)
            return dict(fake, path=path)

        cm = (mock.patch("lib.tts_service.synthesize_speech",
                         side_effect=_fake) if patch_synth
              else mock.patch("lib.tts_service.synthesize_speech"))
        with cm:
            rc = ts.run_mcp(inp, out)
        self.assertEqual(rc, 0)
        return [json.loads(l) for l in out.getvalue().splitlines()
                if l.strip()]

    def test_initialize_and_tools_list(self):
        resps = self._run([
            json.dumps({"jsonrpc": "2.0", "id": 1,
                        "method": "initialize",
                        "params": {"protocolVersion": "2024-11-05",
                                   "capabilities": {},
                                   "clientInfo": {"name": "t",
                                                  "version": "1"}}})
            + "\n",
            json.dumps({"jsonrpc": "2.0", "method":
                        "notifications/initialized"}) + "\n",
            json.dumps({"jsonrpc": "2.0", "id": 2,
                        "method": "tools/list"}) + "\n",
        ])
        self.assertEqual(len(resps), 2)  # الإشعار بلا رد
        init = resps[0]["result"]
        self.assertEqual(init["serverInfo"]["name"], "studio-tts")
        tools = resps[1]["result"]["tools"]
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["name"], "speak")
        self.assertIn("text",
                      tools[0]["inputSchema"]["required"])

    def test_tools_call_speak(self):
        resps = self._run([
            json.dumps({"jsonrpc": "2.0", "id": 7,
                        "method": "tools/call",
                        "params": {"name": "speak",
                                   "arguments": {
                                       "text": "السلام عليكم"}}})
            + "\n",
        ])
        self.assertEqual(len(resps), 1)
        content = resps[0]["result"]["content"]
        self.assertEqual(content[0]["type"], "text")
        self.assertIn("speech.wav", content[0]["text"])
        self.assertIn("Piper", content[0]["text"])

    def test_tools_call_unknown_tool(self):
        resps = self._run([
            json.dumps({"jsonrpc": "2.0", "id": 3,
                        "method": "tools/call",
                        "params": {"name": "dance",
                                   "arguments": {}}}) + "\n",
        ])
        self.assertEqual(resps[0]["error"]["code"], -32602)

    def test_unknown_method(self):
        resps = self._run([
            json.dumps({"jsonrpc": "2.0", "id": 4,
                        "method": "resources/list"}) + "\n",
        ])
        self.assertEqual(resps[0]["error"]["code"], -32601)

    def test_bad_json_line(self):
        resps = self._run(["not json\n"])
        self.assertEqual(resps[0]["error"]["code"], -32700)

    def test_ping(self):
        resps = self._run([
            json.dumps({"jsonrpc": "2.0", "id": 9,
                        "method": "ping"}) + "\n",
        ])
        self.assertEqual(resps[0]["result"], {})


if __name__ == "__main__":
    unittest.main()
