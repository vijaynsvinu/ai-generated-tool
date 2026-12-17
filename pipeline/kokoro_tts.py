"""Kokoro text-to-speech worker. Runs in its OWN virtualenv (.venv-kokoro) because it needs different packages than the main one.
pipeline.voice starts it once per narration and talks to it over stdin/stdout, one JSON object per line:

    in : {"text": "...", "voice": "am_michael", "speed": 1.0, "lang": "en-us", "out": "C:/.../beat.wav"}
    out: {"ok": true, "sr": 24000, "seconds": 7.4}   (the wav is written to "out")

Kokoro-82M, Apache-2.0 weights, ONNX int8 build (models/kokoro/, see docs/voices.md). No network access: the code only reads the two model files."""
import json, sys, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main():
    from kokoro_onnx import Kokoro
    k = Kokoro(str(ROOT / "models" / "kokoro" / "kokoro-v1.0.int8.onnx"), str(ROOT / "models" / "kokoro" / "voices-v1.0.bin"))
    print(json.dumps({"ready": True, "voices": sorted(k.get_voices())}), flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try:
            j = json.loads(line)
            x, sr = k.create(j["text"], voice=j["voice"], speed=float(j.get("speed", 1.0)), lang=j.get("lang", "en-us"))
            pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
            with wave.open(j["out"], "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
            print(json.dumps({"ok": True, "sr": int(sr), "seconds": round(len(pcm) / sr, 3)}), flush=True)
        except Exception as e:                                  # report and keep serving: one bad beat must not kill the narration
            print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}), flush=True)


if __name__ == "__main__":
    main()
