#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبار دخان يومي للخط كله (تحسينات 2026-12-13 «كلها» جولة 2).

ينتج فيديو تجريبيًا صغيرًا حقيقيًا قبل مواعيد النشر:
مشهد بالبديل المحلي (`lib.local_scene` 1080×1920) + سرد
Piper رجل (ar_JO-kareem-medium) + دمج ffmpeg + فحص
مقاس/مدة بـffprobe + فحص صوت (`lib.audio_qc`). كل خطوة
تُسجَّل نجاحًا/فشلًا بسبب عربي، ولا يرفع استثناءً أبدًا —
النتيجة قاموس فيه ``ok`` وقائمة خطوات، والسكربت يخرج 1
عند أي فشل حتى يبلّغ الكرون عند الفشل فقط. لا نشر ولا
شبكة ولا حصة توليد.
"""
import json
import os
import subprocess

SMOKE_TEXT = "اختبار دخان يومي لخط إنتاج قصص وعبر."
DEFAULT_MODEL = os.path.join(os.path.expanduser("~"), "workspace",
                             "tts-models",
                             "ar_JO-kareem-medium.onnx")
VIDEO_WIDTH, VIDEO_HEIGHT = 540, 960


def _run(argv, timeout=180, stdin_text=None):
    proc = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                          timeout=timeout, input=stdin_text)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def run_smoke(out_dir, model=None, runner=None, qc=None):
    """شغّل الدخان في out_dir؛ يرجع {ok, steps, video, ...}.

    runner/qc قابلان للحقن للاختبار (نفس توقيع _run و
    audio_qc.measure_audio_qc).
    """
    runner = runner or _run
    model = model or DEFAULT_MODEL
    steps = []

    def step(name, fn):
        try:
            detail = fn()
        except Exception as e:  # فشل مسمّى لا انهيار
            steps.append({"name": name, "ok": False,
                          "detail": "%s: %s" % (type(e).__name__, e)})
            return None
        steps.append({"name": name, "ok": True,
                      "detail": str(detail or "")})
        return detail

    os.makedirs(out_dir, exist_ok=True)
    image = os.path.join(out_dir, "smoke-scene.jpg")
    wav = os.path.join(out_dir, "smoke-narration.wav")
    video = os.path.join(out_dir, "smoke.mp4")

    def _scene():
        from lib import local_scene
        info = local_scene.render_scene_image(
            SMOKE_TEXT, image, seed="smoke-test", index=0)
        if (info.get("width"), info.get("height")) != (1080, 1920):
            raise ValueError("مقاس المشهد %sx%s لا 1080x1920"
                             % (info.get("width"), info.get("height")))
        return "مشهد محلي 1080x1920 (%s)" % info.get("palette")

    def _piper():
        if not os.path.isfile(model):
            raise ValueError("نموذج Piper غير موجود: %s" % model)
        code, _out, err = runner(
            ["piper", "--model", model, "--output_file", wav],
            stdin_text=SMOKE_TEXT)
        if code != 0 or not os.path.isfile(wav) \
                or os.path.getsize(wav) < 1000:
            raise ValueError("Piper خرج بـ%d: %s"
                             % (code, err.strip()[-200:]))
        return "سرد Piper %d بايت" % os.path.getsize(wav)

    def _merge():
        code, _out, err = runner([
            "ffmpeg", "-y", "-loop", "1", "-i", image, "-i", wav,
            "-vf", "scale=%d:%d" % (VIDEO_WIDTH, VIDEO_HEIGHT),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
            "-c:a", "aac", "-shortest", video])
        if code != 0 or not os.path.isfile(video):
            raise ValueError("ffmpeg خرج بـ%d: %s"
                             % (code, err.strip()[-200:]))
        return "فيديو %d بايت" % os.path.getsize(video)

    probe = {}

    def _probe():
        code, out, err = runner([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height:format=duration",
            "-of", "json", video])
        if code != 0:
            raise ValueError("ffprobe خرج بـ%d: %s"
                             % (code, err.strip()[-200:]))
        data = json.loads(out)
        stream = (data.get("streams") or [{}])[0]
        probe["width"] = stream.get("width")
        probe["height"] = stream.get("height")
        probe["duration"] = float(
            (data.get("format") or {}).get("duration") or 0)
        if (probe["width"], probe["height"]) != (VIDEO_WIDTH,
                                                  VIDEO_HEIGHT):
            raise ValueError("مقاس الفيديو %sx%s لا %dx%d"
                             % (probe["width"], probe["height"],
                                VIDEO_WIDTH, VIDEO_HEIGHT))
        if not 0.5 <= probe["duration"] <= 30:
            raise ValueError("مدة الفيديو %.1fث خارج 0.5–30"
                             % probe["duration"])
        return "مقاس %dx%d، مدة %.1fث" % (
            probe["width"], probe["height"], probe["duration"])

    def _qc():
        measure = qc
        if measure is None:
            from lib import audio_qc
            measure = audio_qc.measure_audio_qc
        result = measure(video)
        if result.get("ok") is False:
            bad = [c["detail"] for c in result.get("checks") or []
                   if c.get("severity") == "reject"]
            raise ValueError("فحص الصوت رفض: %s" % "؛ ".join(bad))
        return "صوت %s (%s LUFS)" % (result.get("level"),
                                      result.get("loudness_lufs"))

    step("مشهد محلي", _scene)
    step("سرد Piper", _piper)
    if all(s["ok"] for s in steps):
        step("دمج ffmpeg", _merge)
    if steps[-1]["ok"] and steps[-1]["name"] == "دمج ffmpeg":
        step("مقاس ومدة", _probe)
        step("فحص صوت", _qc)
    ok = all(s["ok"] for s in steps) and len(steps) == 5
    return {"ok": ok, "steps": steps, "video": video,
            "image": image, "wav": wav, "probe": probe}


def format_smoke(result):
    lines = ["اختبار الدخان اليومي: %s"
             % ("نجاح ✓" if result.get("ok") else "فشل ✗")]
    for s in result.get("steps") or []:
        lines.append("- %s %s: %s" % ("✓" if s["ok"] else "✗",
                                      s["name"], s["detail"]))
    if result.get("ok"):
        lines.append("- الفيديو التجريبي: %s" % result.get("video"))
    return "\n".join(lines)
