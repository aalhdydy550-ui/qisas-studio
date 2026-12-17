#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""صوت الراوي عمر محسن — توليد محلي بـAudar من عينة التعاون.

اعتمد المستخدم 2026-12-17 صوت عمر محسن (ملف «تعاون الفيديوهات»،
الوصف المرافق: «ده الصوت المعتمد لكل حلقات القناة») صوتًا للراوي
في الفيديوهات، كما هو بلا تعديل طبقة أو إيقاع أو مستوى.

حزمة الصوت خارج المستودع (عينة بيومترية لا تُدفع أبدًا):
``~/workspace/studio-work/voice-clone/collab-omar/`` فيها
``ref.wav``/``ref-16k.wav`` (مقطع مرجعي مقصوص من العينة كما هي)
و``prompt.txt`` (نصه الحرفي) و``consent.txt`` (أول سطر
``consented`` + النطاق). بلا حزمة كاملة يرفض التوليد صراحة.

المحرك Audar-TTS-V1-Flash محليًا (أوزان في
``~/workspace/tts-models/audar-tts/`` وبيئة ``~/opt/audar-tts/venv``)
بثلاث مراحل منفصلة لتوفير الذاكرة: encode (يُحفظ رموز المرجع
مرة واحدة) ← generate ← decode. العينة لا تغادر الجهاز.
السرعة مقاسة 2026-12-17: فيديو 55ث ≈ 13 دقيقة توليد على CPU
الـVM — أبطأ من Piper، فيُنتج مسبقًا لا لحظيًا.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

PACK_DIR = os.path.expanduser(
    "~/workspace/studio-work/voice-clone/collab-omar")
MODEL_DIR = os.path.expanduser("~/workspace/tts-models/audar-tts")
GGUF = os.path.join(MODEL_DIR, "Audar-TTS-V1-Flash-Q4_K_M.gguf")
CODEC_DIR = os.path.join(MODEL_DIR, "neucodec")
AUDAR_PYTHON = os.path.expanduser("~/opt/audar-tts/venv/bin/python")
SILMA_SITE = os.path.expanduser(
    "~/opt/silma-tts/venv/lib/python3.12/site-packages")
REF_CODES = os.path.join(PACK_DIR, "ref-codes.json")
DISCLOSURE_LINE = "الصوت مولّد بالذكاء الاصطناعي بصوت الراوي المعتمد."


class OmarVoiceError(Exception):
    """خطأ في توليد صوت عمر محسن (رسالته عربية)."""


def check_pack(pack_dir=PACK_DIR):
    """تحقق من حزمة الصوت والموافقة؛ يرفع OmarVoiceError عند نقص."""
    for name in ("ref-16k.wav", "prompt.txt", "consent.txt"):
        if not os.path.isfile(os.path.join(pack_dir, name)):
            raise OmarVoiceError(
                "حزمة صوت عمر محسن ناقصة: %s غير موجود في %s"
                % (name, pack_dir))
    with open(os.path.join(pack_dir, "consent.txt"),
              encoding="utf-8") as fh:
        first = fh.readline().strip()
    if first != "consented":
        raise OmarVoiceError(
            "موافقة صوت عمر محسن غير موثقة (consent.txt أول سطر "
            "يجب أن يكون consented) — لا توليد بلا موافقة")
    if not os.path.isfile(GGUF) or not os.path.isdir(CODEC_DIR):
        raise OmarVoiceError(
            "أوزان Audar غير موجودة في %s" % MODEL_DIR)
    if not os.path.isfile(AUDAR_PYTHON):
        raise OmarVoiceError(
            "بيئة Audar غير موجودة: %s" % AUDAR_PYTHON)
    return True


def _phase_env():
    env = dict(os.environ)
    env.pop("PYTHONNOUSERSITE", None)
    env.setdefault("TMPDIR", os.path.expanduser("~/opt/audar-tts/tmp"))
    env.setdefault("HF_HOME", os.path.expanduser("~/opt/audar-tts/hf"))
    for key in ("NO_PROXY", "no_proxy"):
        if key in env:
            env[key] = ",".join(
                p for p in env[key].split(",") if "::" not in p)
    return env


def _run_phase(args, timeout=1800):
    proc = subprocess.run(
        [AUDAR_PYTHON, "-m", "lib.omar_voice"] + args,
        capture_output=True, text=True, timeout=timeout,
        env=_phase_env(),
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if proc.returncode != 0:
        raise OmarVoiceError(
            "مرحلة %s فشلت: %s"
            % (args[0], (proc.stderr or proc.stdout or "")[-500:]))
    return proc.stdout


def synthesize(text, out_path=None, timeout=1800):
    """ولّد نصًا جديدًا بصوت عمر محسن كما هو إلى WAV ‏24kHz.

    بلا أي تعديل طبقة/إيقاع/مستوى على الناتج. يرجع مسار الملف.
    """
    if not text or not str(text).strip():
        raise OmarVoiceError("نص التوليد فارغ")
    check_pack()
    out_path = out_path or tempfile.mktemp(
        prefix="omar-voice-", suffix=".wav")
    out_path = os.path.abspath(os.path.expanduser(out_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="omar-voice-") as tmp:
        codes_path = os.path.join(tmp, "out-codes.json")
        text_path = os.path.join(tmp, "target.txt")
        with open(text_path, "w", encoding="utf-8") as fh:
            fh.write(str(text).strip())
        if not os.path.isfile(REF_CODES):
            _run_phase(["encode"], timeout=timeout)
        _run_phase(["generate", text_path, codes_path],
                   timeout=timeout)
        _run_phase(["decode", codes_path, out_path],
                   timeout=timeout)
    if not os.path.isfile(out_path):
        raise OmarVoiceError("انتهى التوليد دون إنشاء %s" % out_path)
    return out_path


# ------------------------------------------------------------------
# مراحل التشغيل كعملية فرعية ببيئة Audar (ذاكرة أقل لكل مرحلة)
# ------------------------------------------------------------------
def _setup_phase():
    if os.path.isdir(SILMA_SITE) and SILMA_SITE not in sys.path:
        sys.path.insert(0, SILMA_SITE)
    os.environ.setdefault(
        "TMPDIR", os.path.expanduser("~/opt/audar-tts/tmp"))
    os.environ.setdefault(
        "HF_HOME", os.path.expanduser("~/opt/audar-tts/hf"))


def _phase_encode():
    import torch
    import soundfile as sf
    from transformers import AutoFeatureExtractor, NeuCodecModel
    torch.set_num_threads(4)
    fe = AutoFeatureExtractor.from_pretrained(CODEC_DIR)
    model = NeuCodecModel.from_pretrained(
        CODEC_DIR, dtype=torch.bfloat16).eval()
    wav, _sr = sf.read(os.path.join(PACK_DIR, "ref-16k.wav"))
    inputs = fe(audio=wav, sampling_rate=16000, return_tensors="pt")
    inputs = {k: (v.to(torch.bfloat16)
                  if v.dtype == torch.float32 else v)
              for k, v in inputs.items()}
    with torch.no_grad():
        out = model.encode(**inputs)
    codes = out.audio_codes.squeeze().tolist()
    with open(REF_CODES, "w", encoding="utf-8") as fh:
        json.dump(codes, fh)
    print("ref_codes=%d" % len(codes))


def _phase_generate(text_path, codes_path):
    from llama_cpp import Llama
    with open(os.path.join(PACK_DIR, "prompt.txt"),
              encoding="utf-8") as fh:
        ref_text = fh.read().strip()
    with open(REF_CODES, encoding="utf-8") as fh:
        ref_codes = json.load(fh)
    with open(text_path, encoding="utf-8") as fh:
        target = fh.read().strip()
    ref = "".join("<|speech_%d|>" % c for c in ref_codes)
    prompt = ("user: Convert the text to speech:"
              "<|REF_TEXT_START|>%s<|REF_TEXT_END|>"
              "<|REF_SPEECH_START|>%s<|REF_SPEECH_END|>"
              "<|TARGET_TEXT_START|>%s<|TARGET_TEXT_END|>"
              "\nassistant:<|TARGET_CODES_START|>"
              % (ref_text, ref, target))
    llm = Llama(model_path=GGUF, n_ctx=4096, n_gpu_layers=0,
                n_threads=4, verbose=False)
    end_id = llm.tokenize(b"<|TARGET_CODES_END|>", add_bos=False,
                          special=True)[0]
    toks = llm.tokenize(prompt.encode("utf-8"), add_bos=False,
                        special=True)
    ids = []
    for tid in llm.generate(toks, temp=0.7, top_k=40, top_p=0.9,
                            repeat_penalty=1.1):
        if tid == end_id or len(ids) >= 2048:
            break
        ids.append(tid)
    text = "".join(llm.detokenize([t], special=True).decode(
        "utf-8", "ignore") for t in ids)
    codes = [int(x) for x in re.findall(r"<\|speech_(\d+)\|>", text)]
    if not codes:
        raise OmarVoiceError("التوليد لم ينتج رموز صوت")
    with open(codes_path, "w", encoding="utf-8") as fh:
        json.dump(codes, fh)
    print("codes=%d" % len(codes))


def _phase_decode(codes_path, out_path):
    import torch
    import soundfile as sf
    from transformers import NeuCodecModel
    torch.set_num_threads(4)
    model = NeuCodecModel.from_pretrained(
        CODEC_DIR, dtype=torch.bfloat16).eval()
    with open(codes_path, encoding="utf-8") as fh:
        codes = json.load(fh)
    with torch.no_grad():
        out = model.decode(
            audio_codes=torch.tensor(codes)[None, None, :])
    wav = out.audio_values.float().cpu().numpy().squeeze()
    sf.write(out_path, wav, 24000)
    print("dur_s=%.2f" % (len(wav) / 24000))


def main():
    _setup_phase()
    phase = sys.argv[1] if len(sys.argv) > 1 else ""
    if phase == "encode":
        _phase_encode()
    elif phase == "generate":
        _phase_generate(sys.argv[2], sys.argv[3])
    elif phase == "decode":
        _phase_decode(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("مرحلة غير معروفة: %s" % phase)


if __name__ == "__main__":
    main()
