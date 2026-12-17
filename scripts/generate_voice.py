#!/usr/bin/env python3
"""Generate natural documentary narration with Kokoro-82M ONNX.

Kokoro weights are Apache-2.0. This script downloads the quantized ONNX
runtime model and the published voice pack at render time; no model binaries
are committed to the repository.
"""
import json
import os
import urllib.request

os.makedirs("output/models", exist_ok=True)
model_path = "output/models/kokoro-v1.0.int8.onnx"
voices_path = "output/models/voices-v1.0.bin"
downloads = {
    model_path: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.int8.onnx",
    voices_path: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin",
}

def download(path, url):
    # Reuse a previously downloaded/cached model instead of fetching it each run.
    if os.path.exists(path) and os.path.getsize(path) > 1024 * 1024:
        print("Using cached Kokoro model asset:", os.path.basename(path))
        return
    request = urllib.request.Request(url, headers={"User-Agent": "CineForge-AI/1.0"})
    temporary = path + ".part"
    try:
        with urllib.request.urlopen(request, timeout=180) as response, open(temporary, "wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        if os.path.getsize(temporary) < 1024 * 1024:
            raise RuntimeError("Downloaded model asset is unexpectedly small: " + path)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)

with open("output/scene_plan.json", encoding="utf-8") as f:
    plan = json.load(f)
narration = " ".join(str(plan.get("narration", "")).split())
if not narration:
    raise RuntimeError("Director plan did not include narration")

for path, url in downloads.items():
    print("Fetching Kokoro model asset:", os.path.basename(path))
    download(path, url)

from kokoro_onnx import Kokoro
import soundfile as sf

print("Loading Kokoro-82M ONNX voice engine...")
tts = Kokoro(model_path, voices_path)
voice_name = os.getenv("KOKORO_VOICE", "bm_george")
language = "en-gb" if voice_name.startswith("b") else "en-us"
audio, sample_rate = tts.create(
    narration,
    voice=voice_name,
    speed=float(os.getenv("KOKORO_SPEED", "0.94")),
    lang=language,
)
if audio is None or len(audio) == 0:
    raise RuntimeError("Kokoro returned empty audio")
sf.write("output/narration.wav", audio, sample_rate, subtype="PCM_16")
with open("output/voice_manifest.json", "w", encoding="utf-8") as f:
    json.dump({
        "engine": "Kokoro-82M ONNX",
        "model_license": "Apache-2.0",
        "model_source": "https://huggingface.co/hexgrad/Kokoro-82M",
        "runtime_source": "https://github.com/thewh1teagle/kokoro-onnx",
        "voice": voice_name,
        "language": language,
        "sample_rate": sample_rate,
        "duration_seconds": round(len(audio) / sample_rate, 2),
        "narration": narration
    }, f, indent=2)
print("Kokoro narration ready:", round(len(audio) / sample_rate, 2), "seconds")
